"""The plan's marks (plan.md, "Success criteria"), on the summaries of the test games. Nothing here plays or stops anything: `boss.games` writes what `early` says, the chain takes it to the PC,
and the scheduler there stops the pair. Standard library only."""

from __future__ import annotations

RANDOM = {4: 3000, 2: 3600}
"""{frames per decision: the mean new ground that random play doesn't reach}."""
FURTHER = 500
"""Frames of new ground that an agent must get further than both of its versions that don't look."""
PAST = 10
"""Of 100 games, those that must get past the first mini-boss."""
STILL, RANDOMS = 7297, {4: 2452, 2: 3047}
"""New ground of the ship that never moves and holds the shot, and of random play: they stand beside every reading."""
REACHED, CUT, SHARE = 50, 10, 1 / 3
"""Hiding: an agent reaches the mini-boss in so many of 100 games, and has so many cut off at the limit or spends more than this share of its play there."""
WINDOW = 2_000_000
"""Frames of training over which the alarm looks at that share."""
GETS_PAST, SEES, BETTER, NONE, MIXED = "gets past the mini-boss", "plays by what it sees", "better than random play, no sign that it looks", "no better than random play", "mixed"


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


def marks(x, blind, every):
    """{mark: whether one agent meets it}. ``blind``: the summaries of its two versions that don't look."""
    if len(blind) != 2:
        raise ValueError("two versions that don't look are needed")
    return {"past": of_100(x, "past_mini") >= PAST, "random": x["distance"] >= RANDOM[every], "sees": x["distance"] >= FURTHER + max(b["distance"] for b in blind)}


def late(pair, blinds, every):
    """At the end: {"reading": the first that fits both agents, "marks": [each agent's], "hides": [whether each hides at the mini-boss], "under_still": [whether each is worse than holding the shot]}."""
    two(pair)
    met = [marks(x, b, every) for x, b in zip(pair, blinds)]
    rows = (GETS_PAST, lambda m: m["past"]), (SEES, lambda m: m["random"] and m["sees"]), (BETTER, lambda m: m["random"] and not m["sees"]), (NONE, lambda m: not m["random"])
    return {"reading": next((name for name, fits in rows if all(map(fits, met))), MIXED), "marks": met, "hides": list(map(hides, pair)), "under_still": [x["distance"] < STILL for x in pair]}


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
