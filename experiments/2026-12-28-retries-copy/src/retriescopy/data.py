"""The first two stages (plan.md, "Order"): the plain games played again with their buttons, the playback check, and the free check. One job a process, since a process can hold one emulator core."""

from __future__ import annotations

import json
import os

import numpy as np

from . import setup, stored
from .emulator import FRAMES, Emulator

WRONG_DRAWS = 20
"""Wrong draws planted in one game of each kind."""


def write(path, record, **arrays):
    """``path``.npz, then ``path``.json: a game counts once its .json is there."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".npz.tmp", "wb") as f:
        np.savez_compressed(f, **arrays)
    os.replace(path + ".npz.tmp", path + ".npz")
    save(path + ".json", record)


def save(path, record):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8", newline="\n") as f:
        json.dump(record, f, indent=1)
    os.replace(path + ".tmp", path)


def read(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def plain_path(work, game, seed):
    return os.path.join(work, "plain", game, str(seed))


def plain(work, game, seeds):
    return [stored.load(plain_path(work, game, s), game, "plain", s) for s in seeds]


def not_stored(says, old):
    """Where a game played again isn't the stored test game: its totals, and every counter that both have."""
    bad = [k for k in ("decisions", "frames", "score", "stage", "truncated") if says[k] != old[k]]
    return bad + [k for k, v in says["terms"].items() if k in old["terms"] and old["terms"][k] != v]


def replay_plain(places, work, game, seeds):
    """The agent plays its stored test games again, to have their buttons."""
    import torch

    from . import player

    torch.set_num_threads(1)
    todo = [s for s in seeds if not os.path.exists(plain_path(work, game, s) + ".json")]
    if not todo:
        return
    e = Emulator(game, places)
    state, gap = player.agent_state(game, places)
    net = player.Net(e.spec, state)
    folder = os.path.join(places.stored, setup.GAMES[game].plain)
    for s in todo:
        acts, masks, rows, says = player.play(e, net, s)
        old = read(os.path.join(folder, "%d.json" % s))
        bad = not_stored(says, old)
        buttons = os.path.join(folder, "%d.npz" % s)
        if os.path.exists(buttons) and not np.array_equal(np.load(buttons)["decisions"], acts):
            bad.append("buttons")
        if bad or old["snapshot_id"] != setup.GAMES[game].snapshot:
            raise stored.PlaybackDiffers("%s: the agent's game %d isn't the stored one: %s" % (game, s, bad))
        write(plain_path(work, game, s), {**says, "snapshot_id": old["snapshot_id"], "load_gap": gap, "buttons_compared": os.path.exists(buttons)}, acts=acts, masks=masks, rows=rows, columns=np.array(e.about.columns))
        print("%s plain %d: as stored, %d decisions" % (game, s, len(acts)), flush=True)
    e.close()


def through(e, g):
    """Plays ``g`` back to its end."""
    p = stored.Playback(e, g)
    while not p.done:
        p.step()


def says_same(spec, g):
    """The stored score and counters against those counted from the played-back rows (which `Playback` found equal, one by one)."""
    from . import player

    frames = [len(g.of(k)) for k in range(len(g))]
    c = player.counts(spec, g.acts.tolist(), g.rows.tolist(), frames)
    bad = [k for k, v in c.items() if k in g.says["terms"] and g.says["terms"][k] != v]
    score = int(g.rows[-1][g.columns.index("score")])
    return bad + (["score"] if score != g.says["score"] else [])


def planted(e, g, n=WRONG_DRAWS):
    """One wrong draw at a time, ``n`` times: at a frame where the sticky rule had a choice, the other button. Returns how many decisions passed until the playback noticed, None where it never did."""
    import dataclasses

    # the first frame after a change of the chosen action: the rule gave the old buttons or the new ones, and the other of the two is wrong
    want = np.array([e.buttons[a] for a in g.acts])
    spots = []
    for k in np.flatnonzero(want[1:] != want[:-1]) + 1:
        at = int(k) * FRAMES
        before = int(g.masks[at - 1])
        if before != want[k] and at + FRAMES < len(g.masks):
            spots.append((int(k), at, int(want[k]) if g.masks[at] == before else before))
    rng = np.random.default_rng(g.seed)
    out = []
    for i in sorted(rng.choice(len(spots), n, replace=False).tolist()):
        k, at, wrong = spots[i]
        masks = g.masks.copy()
        masks[at] = wrong
        try:
            through(e, dataclasses.replace(g, masks=masks))
            out.append(None)
        except stored.PlaybackDiffers as x:
            out.append(int(str(x).split("after decision ")[1].split(" of ")[0]) - k - 1 if "after decision" in str(x) else 0)
    return out


def check_playback(places, work, game, kinds, seeds, again, wrong=WRONG_DRAWS):
    """Plays the stored games with retries back from their stored sticky draws (`Playback` compares every counter after every decision), counts score and ships anew, plants wrong draws in the first game of each
    kind, and lets the agent play ``again`` games of each kind once more with the same random numbers."""
    import torch

    from . import player

    torch.set_num_threads(1)
    for kind in kinds:
        path = os.path.join(work, "playback", "%s-%s.json" % (game, kind))
        if os.path.exists(path):
            continue
        e = Emulator(game, places)
        net = player.Net(e.spec, player.agent_state(game, places)[0])
        games = stored.retries(game, places, (kind,), seeds)
        for g in games:
            through(e, g)
            bad = says_same(e.spec, g)
            if bad:
                raise stored.PlaybackDiffers("%s %s: counted anew, these differ from the stored: %s" % (game, g.name, bad))
        caught = planted(e, games[0], wrong)
        first = {g.name: player.play_kept(e, net, g) for g in games[:again]}
        if any(v is not None for v in first.values()):
            raise stored.PlaybackDiffers("%s: the agent doesn't play its kept games again: %s" % (game, first))
        if caught.count(None) == len(caught):
            raise RuntimeError("%s %s: no planted wrong draw was caught" % (game, kind))
        save(path, {"games": len(games), "decisions": sum(map(len, games)), "ships": sum(sum(v for k, v in g.says["terms"].items() if k in ("ships_before", "ships_at", "ships_after")) for g in games), "wrong_draws": caught, "agent_again": sorted(first)})
        print("%s %s: %d games played back, every counter equal; wrong draws noticed %d of %d; the agent played %d again" % (game, kind, len(games), len(caught) - caught.count(None), len(caught), len(first)), flush=True)
        e.close()


def free_check(places, work, game, plain_seeds, seeds, least):
    """Points a minute and the shot on the same stretch, games with retries against plain ones."""
    from . import counting
    from .emulator import spec_of

    path = os.path.join(work, "free", game + ".json")
    if os.path.exists(path):
        return
    spec = spec_of(game, places)
    fps, bit = spec.about.fps, counting.shot_bit(spec)
    tells = {"plain": plain(work, game, plain_seeds), **{k: stored.retries(game, places, (k,), seeds) for k in setup.KINDS}}
    tells = {k: [counting.tell(spec, game, g.acts, g.masks, g.rows, bit) for g in v] for k, v in tells.items()}
    out = {"stretch": setup.GAMES[game].stretch}
    for where, inside in (("stretch", True), ("whole", False)):
        s = {k: [counting.summary(t, fps, inside) for t in v] for k, v in tells.items()}
        s["retries"] = s["own"] + s["pushed"]
        out["on_" + where] = {k: {"games": len(v), "minutes": sum(x["minutes"] for x in v), **counting.rates(v)} for k, v in s.items()}
        for k in ("own", "pushed", "retries"):
            out["on_" + where][k]["times_plain"] = {n: [counting.rates(s[k])[n] / counting.rates(s["plain"])[n], *counting.ratio_range(s[k], s["plain"], n)] for n in counting.RATES if n != "ships_per_min"}
    p = {k: [counting.by_place(t, fps) for t in v] for k, v in {**tells, "retries": tells["own"] + tells["pushed"]}.items()}
    out["points_same_places"] = {k: counting.same_places(p[k], p["plain"], least) for k in ("own", "pushed", "retries")}
    save(path, out)
