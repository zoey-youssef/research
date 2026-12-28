"""The test games: whole games on new starts without retries, by the networks, the agent, random play and the blind player."""

from __future__ import annotations

import os

import numpy as np

from . import data, setup, stream, train
from .deal import NOOPS, SIDES, shares
from .emulator import Emulator, Split, spec_of

AGENT, RANDOM, BLIND = "agent", "random", "blind"


def folder(work, game, who):
    return os.path.join(work, "test", game, who)


def players(game, rounds):
    """Who plays, in the order in which they are due."""
    return ["%s-%d" % (s, r) for r in rounds for s in SIDES] + [AGENT, RANDOM] + ([BLIND] if game == "gunhed" else [])


def make(places, work, game, who, seeds, spec):
    """``seeds``: {side: the starts of its stored games}, for the blind player's shares."""
    import torch

    from . import player

    can = player.allowed(spec)
    if who == RANDOM:
        return player.Mix(can)
    if who == BLIND:
        games = stream.load_games(places, work, game, seeds)
        return player.Mix(can, shares(games["retry"], stream.dealt(games, 1)["retry"], can))
    if who == AGENT:
        return player.Net(spec, player.agent_state(game, places)[0])
    side, round_ = who.rsplit("-", 1)
    return player.Net(spec, torch.load(train.net_path(work, game, side, int(round_)) + ".pt", map_location="cpu", weights_only=True))


def play(places, work, game, who, starts, seeds):
    import torch

    from . import counting, player

    torch.set_num_threads(1)
    out = folder(work, game, who)
    todo = [s for s in starts if not os.path.exists(os.path.join(out, "%d.json" % s))]
    if not todo:
        return
    p = make(places, work, game, who, seeds, spec_of(game, places))
    bit = counting.shot_bit(spec_of(game, places))
    e = Emulator(game, places)
    fps = e.about.fps
    for s in todo:
        acts, masks, rows, says = player.play(e, p, s)
        t = counting.tell(e.spec, game, acts, masks, rows, bit)
        data.write(os.path.join(out, str(s)), {**says, "who": who, "whole": counting.summary(t, fps, False), "stretch": counting.summary(t, fps, True), "places": counting.by_place(t, fps)}, acts=acts, masks=masks, rows=rows, columns=np.array(e.about.columns))
    print("%s %s: %d games from %d" % (game, who, len(todo), todo[0]), flush=True)
    e.close()


def load(work, game, who, starts):
    return [data.read(os.path.join(folder(work, game, who), "%d.json" % s)) for s in starts]


def table(work, game, who, starts):
    """What a player's games say together."""
    from . import counting

    g = load(work, game, who, starts)
    whole, stretch = counting.rates([x["whole"] for x in g]), counting.rates([x["stretch"] for x in g])
    return {
        "games": len(g), "ships_per_min": whole["ships_per_min"], "points_per_min_stretch": stretch["points_per_min"], "ships_per_min_stretch": stretch["ships_per_min"], "shot_held_share_stretch": stretch["shot_held_share"],
        "shot_down_share_stretch": stretch["shot_down_share"], "presses_per_min_stretch": stretch["presses_per_min"], "score": sum(x["score"] for x in g) / len(g), "minutes": sum(x["whole"]["minutes"] for x in g) / len(g),
        "past_stretch": sum(any(x["terms"].get(k, 0) for k in (("frames_stage2",) if game == "gunbird" else ("frames_at", "frames_after"))) for x in g) / len(g), "cut": sum(x["truncated"] for x in g),
    }


def side_times(work, game, rounds, starts, where, name, n=4000, seed=2):
    """The retry side's rate over the plain side's, each the mean over its rounds, with its 95% range: whole games redrawn in every network, so luck between games only."""
    from . import counting

    top, low = counting.RATES[name]
    rng = np.random.default_rng(seed)

    def rate(side, redraw):
        v = []
        for r in rounds:
            x = np.array([[g[where][top], g[where][low]] for g in load(work, game, "%s-%d" % (side, r), starts)], float)
            x = x[rng.integers(len(x), size=(n, len(x)))].sum(1) if redraw else x.sum(0)
            v.append(x[..., 0] / x[..., 1])
        return np.mean(v, 0)

    with np.errstate(divide="ignore", invalid="ignore"):
        one, q = rate("retry", False) / rate("plain", False), rate("retry", True) / rate("plain", True)
    return [float(one), *(float(v) for v in np.percentile(q[np.isfinite(q)], [2.5, 97.5]))] if np.isfinite(q).any() else [float(one)] * 3


def points_same_places(work, game, rounds, starts, least):
    """The mark's points: all games of a side's networks together."""
    from . import counting

    return counting.same_places(*([g["places"] for r in rounds for g in load(work, game, "%s-%d" % (s, r), starts)] for s in SIDES), least)


def known_starts(starts):
    """The test games whose start waits as long as one of the games with retries', and the others. A start differs from another in that wait only."""
    wait = lambda s: Split(int(s)).below(NOOPS)
    seen = {wait(s) for s in setup.RETRY_SEEDS}
    return [s for s in starts if wait(s) in seen], [s for s in starts if wait(s) not in seen]
