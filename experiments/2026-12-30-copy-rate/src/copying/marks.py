"""plan.md's marks: the gap at each rate, whether the better rate shrinks it, and what the two readings lead to. Distances closed go in, {copy: {start: {game: closed}}}, a copy being a network at a rate
(`plan.copy`). Standard library only."""

from __future__ import annotations

import math

from . import plan

T, T1, LOW, HIGH = plan.T, plan.T1, plan.LOW, plan.HIGH
SLACK = 1e-9
"""A number that is a limit but for rounding is at the limit."""

BACK, GONE = 0.07, 0.05
"""How far the copy of three games is behind the one of Gunhed alone, in Gunhed."""
RATIO = 1.4
"""Gone needs this too: the copy of three games leaves at most so many times as much undone in Gunhed. The stored copies: 1.83."""
SHRINKS, STAYS = 0.045, 0.02
"""How much smaller the gap is at the better rate: from the first on it shrinks, up to the second there is no sign of it."""
FALLS = 0.2
"""And how much the ratio must fall for that: a gap also shrinks when both copies are lifted alike."""
WORSE = 0.03
"""A copy that is more than this worse at the better rate, in any of its games, hasn't learned properly at it."""

UNSUITED, REMAINS, SMALL, IS_GONE, OPEN = "the higher rate doesn't suit", "a gap remains", "small, but the handicap is still there", "the gap is gone", "open"
LEADS_TO = {
    UNSUITED: "at 0.001 a copy came out worse than at 0.0003, so its gap says nothing about sharing. Zoey's decision",
    REMAINS: "at the better rate too, holding three games costs Gunhed something. Back to the talk about a small own part for each game, or a larger network",
    SMALL: "in absolute terms the gap is small enough, but three games in one network still leave clearly more undone. Zoey's choice whether that is enough",
    IS_GONE: "at 0.001 today's network holds all three games. Copy at this rate from now on; no other network is needed for the copying",
    OPEN: "Zoey's decision: more starts, which need a small change of the code, or leave it",
}
DOES, DOESNT, UNCLEAR = "the better rate shrinks the gap", "no sign that the rate shrinks the gap", "open whether the rate shrinks the gap"
LIFTED = "the gap is smaller, but three games still leave about as many times more undone: the rate lifted both copies"
FELL = "the gap is smaller, but Gunhed alone got worse at the higher rate"
UNREAD = "whether the rate shrinks the gap can't be read: a copy came out worse at the higher one"

T975 = (12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228)
"""Student's t at 97.5%, for 1 to 10 degrees of freedom."""


def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs)


def of(starts, network, rate, game=plan.JUDGE):
    found = starts[plan.copy(network, rate)]
    return [found[k][game] for k in sorted(found)]


def whole(starts):
    """Raises unless all four copies have the same starts and finite numbers."""
    if set(starts) != {plan.copy(n, r) for n in (T, T1) for r in (LOW, HIGH)} or len({tuple(sorted(x)) for x in starts.values()}) != 1:
        raise ValueError("starts are missing: %s" % {n: sorted(x) for n, x in starts.items()})
    if not all(math.isfinite(x) for found in starts.values() for by in found.values() for x in by.values()):
        raise ValueError("a number that isn't finite: %s" % starts)


def ranged(values, copies, starts):
    """The mean of ``values``, a difference of ``copies`` copies for each start, with its 95% range: from the spread of all four copies between their starts, together."""
    groups = [of(starts, n, r) for n in (T, T1) for r in (LOW, HIGH)]
    n, x = len(values), mean(values)
    if n == 1:
        return {"mean": x, "low": None, "high": None, "by_start": values}
    var = sum((v - mean(g)) ** 2 for g in groups for v in g) / (len(groups) * (n - 1))
    half = T975[len(groups) * (n - 1) - 1] * math.sqrt(var * copies / n)
    return {"mean": x, "low": x - half, "high": x + half, "by_start": values}


def gap(starts, rate):
    """How far T is behind T1 at ``rate``: `ranged`'s, and "ratio": how many times as much T leaves undone."""
    alone, shared = of(starts, T1, rate), of(starts, T, rate)
    left = 1 - mean(alone)
    return {**ranged([a - b for a, b in zip(alone, shared)], 2, starts), "ratio": (1 - mean(shared)) / left if left > 0 else math.inf}


def gains(starts):
    """{network: {game: how much better it is at the higher rate}}."""
    return {n: {g: mean(of(starts, n, HIGH, g)) - mean(of(starts, n, LOW, g)) for g in plan.NETWORKS[n].games} for n in (T, T1)}


def read(starts):
    """{"gaps": {rate: `gap`'s}, "shrinks": `ranged`'s, "gains", "gap_word", "rate_word", "leads_to"}."""
    whole(starts)
    gaps, better = {r: gap(starts, r) for r in (LOW, HIGH)}, gains(starts)
    shrinks = ranged([a - b for a, b in zip(gaps[LOW]["by_start"], gaps[HIGH]["by_start"])], 4, starts)
    now = gaps[HIGH]
    if any(x < -WORSE - SLACK for by in better.values() for x in by.values()):
        word = UNSUITED
    elif now["mean"] >= BACK - SLACK:
        word = REMAINS
    elif now["mean"] > GONE + SLACK:
        word = OPEN
    else:
        word = IS_GONE if now["ratio"] <= RATIO + SLACK else SMALL
    x = shrinks["mean"]
    if word == UNSUITED:
        rate_word = UNREAD
    elif x < SHRINKS - SLACK:
        rate_word = DOESNT if x <= STAYS + SLACK else UNCLEAR
    elif better[T1][plan.JUDGE] < -SLACK:
        rate_word = FELL
    else:
        rate_word = DOES if gaps[LOW]["ratio"] - now["ratio"] >= FALLS - SLACK else LIFTED
    return {"gaps": {plan.label(r): v for r, v in gaps.items()}, "shrinks": shrinks, "gains": better, "gap_word": word, "rate_word": rate_word, "leads_to": LEADS_TO[word]}
