"""Live games: an agent or a copy, random play, and the blind player. And the proof that a stored game with retries is the agent's: the agent plays it again."""

from __future__ import annotations

import glob
import os

import numpy as np
import torch

from . import setup
from .emulator import Split, Sticky

setup.use_frozen()

from boss import env, meters, model, settings  # noqa: E402
from gthrun import resume  # noqa: E402

AFTER_S, DIRECTIONS = 3, 9
"""Of the retry search: how long a try had to live past the old hit, and the directions that a pushed try can hold."""


def allowed(spec):
    """The 36 actions that a network can take."""
    return np.flatnonzero(env.allowed(spec))


def network(spec):
    return model.make_policy((*settings.PROTOCOL["obs_size"], 3), env.allowed(spec), spec.game)


def agent_state(game, places):
    """The agent's weights, after the snapshot's own load check. Returns (state dict, the check's largest difference)."""
    from .emulator import spec_of

    about = setup.GAMES[game]
    folder = os.path.join(places.stored, about.trained)
    (path,) = glob.glob(os.path.join(folder, "runs", setup.RUN, "snapshots", about.mark + "-*.pt"))
    ck = resume.load_ckpt(path)
    if ck["snapshot_id"] != about.snapshot or ck["arm"] != "four":
        raise ValueError("%s isn't the agent %s" % (path, about.snapshot))
    net = network(spec_of(game, places))
    net.load_state_dict(ck["policy"])
    net.eval()
    gap = model.load_check(net, model.probe_batch(np.load(os.path.join(folder, "probe.npy")), ck["ref_logits"].shape[0]), ck["ref_logits"])
    return ck["policy"], gap


class Net:
    """A network that draws its actions, as `gthrl.evaluate.play_game` does."""

    def __init__(self, spec, state):
        self.net = network(spec)
        self.net.load_state_dict(state)
        self.net.eval()

    def begin(self, seed):
        self.gen = torch.Generator().manual_seed(int(seed))

    @torch.no_grad()
    def act(self, x):
        t = torch.from_numpy(np.ascontiguousarray(x.transpose(2, 0, 1)))[None]
        logits = self.net(t, None, torch.zeros(1), torch.zeros(1, dtype=torch.long))[0]
        return int(torch.multinomial(torch.softmax(logits, -1), 1, generator=self.gen))


class Mix:
    """Never looks: draws from fixed shares of the actions. Equal shares are random play."""

    def __init__(self, actions, shares=None):
        self.actions, self.shares = actions, shares

    def begin(self, seed):
        self.rng = np.random.default_rng([int(seed), 58])

    def act(self, x):
        return int(self.rng.choice(self.actions, p=self.shares))


def counts(spec, acts, rows, frames):
    """The stored games' own counters (`boss.meters`) over a game."""
    m = meters.Meters(spec.about, env.holds(spec, settings.SHOT_SLOT), env.holds(spec, settings.BOMB_SLOT))
    m.begin(rows[0])
    out = {}
    for a, row, f in zip(acts, rows[1:], frames):
        m.decided(a)
        for k, v in m.step(row, f).items():
            out[k] = out.get(k, 0) + int(v)
    return out


def play(e, player, seed):
    """One game without retries: (acts, masks, rows, what the stored games say of theirs)."""
    split = e.start(seed)
    sticky = Sticky(split)
    player.begin(seed)
    acts, masks, rows, frames = [], [], [e.row], []
    while not e.ended:
        a = player.act(e.x)
        m = sticky.frames(e.buttons[a], e.left)
        e.step(m)
        acts.append(a)
        masks += m
        rows.append(e.row)
        frames.append(len(m))
    last = dict(zip(e.about.columns, rows[-1]))
    says = {"seed": int(seed), "decisions": len(acts), "frames": len(masks), "truncated": bool(e.cut), "score": int(last["score"]), "stage": int(last["stage"]), "terms": counts(e.spec, acts, rows, frames)}
    return np.array(acts, np.int16), np.array(masks, np.uint16), np.array(rows, np.int64), says


def switches(g, per_s):
    """{decision: (the try's key, its held direction or None)}: where the kept line of a game with retries took up a try's fresh random numbers (`retry.play` and `tries.attempt` of the retry search)."""
    out = {}
    tries = {}
    first = 0
    for s, n in g.says["rungs"]:
        tries[s] = first
        first += n
    for i, spot in enumerate(g.says["spots"], 1):
        if spot["back"] is None:
            continue
        at = spot["hit"] - spot["really"]
        key = (g.seed, i, spot["loss"], round(10 * spot["back"]), spot["tries"] - tries[spot["back"]] - 1)
        held = None
        if spot["forced"]:
            rng = np.random.default_rng([*key, 7])
            a = int(rng.integers(0, max(1, spot["really"] // 2) + 1))
            held = (at + a, at + a + int(rng.integers(round(per_s / 4), round(per_s) + 1)), int(rng.integers(DIRECTIONS)))
        out = {k: v for k, v in out.items() if k < at}  # what this try replaced
        out[at] = (key, held)
    return out


def play_kept(e, player, g):
    """The agent plays a stored game with retries once more, seeing its pictures and drawing the same random numbers: every action and every frame's buttons must be the stored ones. Returns the first
    decision that isn't, or None."""
    turns = switches(g, e.about.fps / 4)
    split = e.start(g.seed)
    sticky, held = Sticky(split), None
    player.begin(g.seed)
    for k in range(len(g)):
        if e.ended:
            return k
        if k in turns:
            key, held = turns[k]
            a, b = np.random.SeedSequence([int(x) for x in key]).generate_state(2, np.uint64)
            sticky = Sticky(Split(int(a)), sticky.last)
            player.begin(int(b) >> 1)
        act = player.act(e.x)
        if held and held[0] <= k < held[1]:
            act = e.config.encode(held[2], e.config.decode(act)[1])
        m = sticky.frames(e.buttons[act], e.left)
        if act != g.acts[k] or m != g.of(k).tolist():
            return k
        e.step(m)
    return None if e.ended else len(g)
