"""The plan's marks (plan.md, "Success criteria"), on the summaries of the test games. Nothing here plays or stops anything: `boss.games` writes what `early` says, the chain takes it to the PC,
and the scheduler there stops the pair. Standard library only."""

from __future__ import annotations

RANDOM = {4: 3000, 2: 3600}
"""{frames per decision: the mean new ground that random play doesn't reach}: the stop's mark."""
LEARNS = {4: 28, 2: 37}
"""{frames per decision: the mean return of a training game that random play doesn't reach}: 3.0 and 3.3 standard errors of 100 games above its own."""
PAST = 10
"""Of 100 games, those that must get past the first mini-boss."""
STILL = {"return": 79.9, "score": 80_560, "distance": 7297, "ships": 1.00}
RANDOMS = {4: {"return": 21.3, "score": 11_110, "distance": 2452, "ships": 2.35}, 2: {"return": 28.7, "score": 15_916, "distance": 3047, "ships": 1.88}}
"""Means a game, and ships lost a minute, of the ship that never moves and holds the shot, and of random play: 100 games each. Lines in the graphs."""
REACHED, CUT, SHARE = 50, 10, 1 / 3
"""Hiding: an agent reaches the mini-boss in so many of 100 games, and has so many cut off at the limit or spends more than this share of its play there."""
WINDOW = 2_000_000
"""Frames of training over which the alarm looks at that share, and `returned` at the return. A feed has a line every 50 iterations, so it is about so many."""
GETS_PAST, LEARNS_ONLY, NONE, MIXED = "gets past the mini-boss", "learns, but doesn't get past the mini-boss", "doesn't learn", "mixed"
UNKNOWN = "not both get past the mini-boss, and whether both learn is unknown"


def two(found):
    if len(found) != 2 or any(x is None for x in found):
        raise ValueError("two agents are needed")


def of_100(x, k):
    return 100 * x[k] / x["games"]


def early(pair, every):
    """At the scale's `stop`: {"stop": whether, "why"}. ``pair``: the summaries of the two agents' normal games."""
    two(pair)
    bar, far = RANDOM[every], [x["distance"] for x in pair]
    stop = all(x < bar for x in far)
    return {"stop": stop, "why": "%s mean new ground reaches %s frames (%s), which random play doesn't" % ("neither agent's" if stop else "an agent's", format(bar, ","), " and ".join(format(round(x), ",") for x in far))}


def returned(feed, frames):
    """{"return": the mean return of the training games that ended in the `WINDOW` frames before ``frames``, or None when none did, "games": how many, "before": None, or then the last games that did end:
    {"return", "games", "frames": by which frame}}, from the rows of a run's feed.jsonl."""
    ended = [(r["frames"], r["games"]["games"], r["games"]["return"]) for r in feed if r["frames"] <= frames and r["games"]["games"]]
    rows = [r for r in ended if r[0] > frames - WINDOW]
    n = sum(r[1] for r in rows)
    before = {"return": ended[-1][2] / ended[-1][1], "games": ended[-1][1], "frames": ended[-1][0]} if ended and not rows else None
    return {"return": sum(r[2] for r in rows) / n if n else None, "games": n, "before": before}


def late(pair, returns, every):
    """At the end: {"reading": what fits both agents, "past", "learns": whether each agent meets the mark, "hides": whether each hides at the mini-boss}. ``returns``: the mean return of each. One that
    is None leaves open whether that agent learns, and nothing else."""
    two(pair)
    if len(returns) != 2:
        raise ValueError("two agents are needed")
    past, learns = [of_100(x, "past_mini") >= PAST for x in pair], [None if r is None else r >= LEARNS[every] for r in returns]
    reading = GETS_PAST if all(past) else UNKNOWN if None in learns else LEARNS_ONLY if all(learns) else NONE if not any(past + learns) else MIXED
    return {"reading": reading, "past": past, "learns": learns, "hides": list(map(hides, pair))}


def hides(x):
    return of_100(x, "reached_mini") >= REACHED and of_100(x, "past_mini") < PAST and (of_100(x, "truncated") >= CUT or (x["share_mini"] or 0) > SHARE)


def share_at_mini(feed):
    """The share of its play that a run spent at a mini-boss over its last `WINDOW` frames, from the rows of its feed.jsonl; None before it has played so many."""
    if not feed or feed[-1]["frames"] < WINDOW:
        return None
    rows = [r["counted"] for r in feed if r["frames"] > feed[-1]["frames"] - WINDOW]
    add = lambda *ks: sum(r.get(k, 0) for r in rows for k in ks)  # noqa: E731
    play = add("frames_before", "frames_at", "frames_after")
    return add("frames_mini") / play if play else None
