"""One test game of a snapshot, in a worker (`boss.games`)."""

from __future__ import annotations

import os
import time

import numpy as np
import torch
from gthrl.evaluate import DEVICE, FrameStack, play_game
from gthrun import resume

from scoring import game as G

from . import blind, env, meters, model, pay, reward, settings, trace

KEPT = (*meters.NAMES, "clears", "over", "scroll", "scroll_again", "scored-steps", "scored_again", "unpaid")
SPLIT = ("ship_", "weapon_")
"""Counts whose names begin like this are kept too: one for every level, weapon and part."""
_loaded = {"key": None}


def policy_of(job):
    """The job's snapshot, kept for the next job of the same one. It must give its reference logits again here. Returns (policy, its arm, the largest difference)."""
    key = (job["snapshot"], job["snapshot_id"])
    if _loaded["key"] != key:
        ck = resume.load_ckpt(job["snapshot"])
        if ck["snapshot_id"] != job["snapshot_id"]:
            raise model.LoadCheckFailed("%s holds snapshot %s, not %s" % (job["snapshot"], ck["snapshot_id"], job["snapshot_id"]))
        policy = model.make_policy(tuple(job["picture_hwc"]), tuple(job["mask"]), job["spec"].game)
        policy.load_state_dict(ck["policy"])
        policy.eval()
        _loaded.update(key=key, policy=policy, arm=ck["arm"], gap=model.load_check(policy, model.probe_batch(np.load(job["probe"]), ck["ref_logits"].shape[0]), ck["ref_logits"]))
    return _loaded["policy"], _loaded["arm"], _loaded["gap"]


class Watched(env.Training):
    """The training's own environment, so everything is counted as it is there. ``trace``: a `trace.Trace`, or None; ``values``: the critic's, a number per decision so far, which the player appends to.
    ``give``: None, or per action the one that goes to the game in its place."""

    def __init__(self, *a, trace=None, values=(), give=None):
        super().__init__(*a)
        self.trace, self.values, self.give = trace, values, give

    def step(self, action):
        if self.give is not None:
            self.trace.chosen.append(int(action))
            action = self.give[int(action)]
        self.action = int(action)
        if self.trace is not None:
            self.trace.decisions.append(self.action)
        return super().step(action)

    def begin(self, row, word):
        super().begin(row, word)
        self.total = dict.fromkeys(KEPT, 0)

    def counted(self, row, word, frames):
        before, paid = dict(self.terms), self.paid
        super().counted(row, word, frames)
        for k, v in self.terms.items():
            if k in KEPT or k.startswith(SPLIT):
                self.total[k] = self.total.get(k, 0) + v - before.get(k, 0)
        if self.trace is not None:
            # The value is from the first decision of these 4 frames: what the critic expected before them.
            self.trace.add(self.unwrapped.memory(G.SYSTEM_RAM), reward=self.paid - paid, value=self.values[-(settings.UNIT // (self.held * settings.PIECE)) :][0], action=self.action)


def watched(spec, arm, **how):
    return Watched(env.base(spec), spec.about, settings.ARMS[arm], reward.weights(), env.holds(spec, settings.SHOT_SLOT), env.holds(spec, settings.BOMB_SLOT), getattr(pay, settings.RULES), **how)


def found(e, job, arm, out, t0):
    """A game's totals. ``distance``: the frames of new ground."""
    last = e.counter.row
    return {
        "seed": int(job["seed"]), "return": out["return"], "decisions": out["length"], "frames": e.frame - e.began, "truncated": out["truncated"], "distance": e.total["scroll"], "best": e.counter.ground.best, "score": int(last["score"]),
        "stage": int(last["stage"]), "terms": e.total, "arm": arm, "snapshot_id": job["snapshot_id"], "seconds": time.time() - t0,
    }


def play(job):
    """Plays one full game: {"spec", "picture_hwc", "mask", "snapshot", "snapshot_id", "probe", "seed", "arm", "held": whether the shot is held for the policy (left out: no), "blind": None for the policy as it was trained, its actions drawn by chance, or one of
    `blind`'s, "own": the folder of its normal games and their seeds, "trace": the file to keep the rows in, "die": a hook of the smoke}."""
    t0 = time.time()
    if job["die"] == "always" or job["die"] and not os.path.exists(job["die"]):
        if job["die"] != "always":
            open(job["die"], "w").close()
        os._exit(9)
    spec = job["spec"]
    if job["blind"]:
        e, buttons = watched(spec, job["arm"]), blind.player(job["blind"], blind.decisions(*job["own"], job["snapshot_id"]), int(job["seed"]))
        try:
            e.reset(seed=int(job["seed"]))
            out = {"return": 0.0, "length": 0, "truncated": False}
            for action in buttons:
                _, paid, over, out["truncated"], _ = e.step(action)
                out["return"] += paid
                out["length"] += 1
                if over or out["truncated"]:
                    return found(e, job, job["arm"], out, t0)
        finally:
            e.close()
    policy, arm, gap = policy_of(job)
    values, kept, forward = [], trace.Trace(spec.about), policy.forward
    e = watched(spec, arm, trace=kept, values=values, give=env.with_shot(spec) if job.get("held") else None)

    can = np.flatnonzero(job["mask"])

    def valued(*args, **kw):
        out = forward(*args, **kw)
        values.append(float(out[1]))
        kept.odds.append(torch.softmax(out[0], -1)[0].numpy()[can])  # what `play_game` draws from
        return out

    policy.forward = valued
    try:
        out = play_game(policy, e, game=0, frame_stack=settings.ARMS[arm].stack, life_loss_ends_episode=False, greedy=False, seed=int(job["seed"]))
        kept.save(job["trace"], job["mask"])
        shot = env.holds(spec, settings.SHOT_SLOT)
        return {**found(e, job, arm, out, t0), "load_gap": gap, "with_shot": int(shot[kept.decisions].sum()), "chose_shot": int(shot[kept.chosen or kept.decisions].sum())}
    finally:
        del policy.forward
        e.close()


@torch.no_grad()
def odds_again(job):
    """Plays a kept game again from its decisions alone and asks the network about the pictures: {"decisions", "different": decisions whose stored odds aren't what it says now, to the bit, "ended": the game's
    score and frames}. ``job``: `play`'s. One thread, as in the workers."""
    threads = torch.get_num_threads()
    torch.set_num_threads(1)
    policy, arm, _ = policy_of(job)
    with np.load(job["trace"]) as z:
        decisions, odds, of = z["decisions"].tolist(), z["odds"], z["odds_of"]
    e, different = watched(job["spec"], arm), 0
    try:
        obs, _ = e.reset(seed=int(job["seed"]))
        stack, first, none = FrameStack(1, settings.ARMS[arm].stack, obs.shape, DEVICE), torch.ones(1, dtype=torch.bool), torch.zeros(1)
        state, head = policy.initial_state(1, DEVICE), torch.zeros(1, dtype=torch.long)
        for k, action in enumerate(decisions):
            x = stack.push(torch.from_numpy(np.ascontiguousarray(obs)).permute(2, 0, 1).unsqueeze(0), first)
            logits, _, state = policy(x, state, none, head)
            different += not np.array_equal(torch.softmax(logits, -1)[0].numpy()[of], odds[k])
            first = torch.zeros(1, dtype=torch.bool)
            obs, _, over, cut, _ = e.step(action)
        return {"decisions": len(decisions), "different": int(different), "over": bool(over or cut), "score": int(e.counter.row["score"]), "frames": e.frame - e.began}
    finally:
        e.close()
        torch.set_num_threads(threads)


def odds_checked(job, folder):
    """`odds_again` of a kept game as it is, and of a copy in ``folder`` whose stored odds are wrong in one decision, and in one whose rows are one decision late: (as it is, [the planted ones])."""
    with np.load(job["trace"]) as z:
        kept = dict(z)
    one, late = kept["odds"].copy(), np.roll(kept["odds"], 1, axis=0)
    one[len(one) // 2, 0] = np.nextafter(one[len(one) // 2, 0], np.float32(2))
    planted = []
    for name, odds in (("one", one), ("late", late)):
        path = os.path.join(folder, name + ".npz")
        np.savez_compressed(path, **{**kept, "odds": odds})
        planted.append(odds_again({**job, "trace": path}))
    return odds_again(job), planted
