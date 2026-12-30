"""plan.md's marks: the trial's rule, the stop after the first start, the reading and what it leads to. Distances closed go in, {start: {game: closed}} for a network. Standard library only."""

from __future__ import annotations

import math

from . import plan

T, T1 = plan.T, plan.T1
SLACK = 1e-9
"""A number that is a limit but for rounding is at the limit."""

KEEP_BY = 0.05
"""The trial: the new rate must be so much better than the stored one to be taken."""
BACK, GONE = 0.07, 0.05
"""How far the copy of three games is behind the one of Gunhed alone, in Gunhed."""
SURE_BACK, SURE_GONE = 0.16, -0.03
"""After the first start: a gap from which two more starts could hardly lead to another reading (plan.md, "The stop after start 1")."""
WORSE = 0.02
"""So much under the stored copies counts as worse."""

IS_BACK, IS_GONE, OPEN = "the gap is back", "the gap is gone", "open"
GONE_WORSE, GONE_COSTS = "the gap is gone, but Gunhed alone is copied worse than before", "the gap is gone, but another game is copied worse than before"
LEADS_TO = {
    IS_BACK: "the learning rate isn't what holds Gunhed back. Sharing with the two other games costs it something: back to the talk about a small own part for each game, or a larger network",
    IS_GONE: "at this rate today's network holds all three games. Copy at this rate from now on, and no other network is needed for the copying. How it plays is another question",
    GONE_WORSE: "nothing is gained: the two are alike because the copy of Gunhed alone got worse. Zoey's decision",
    GONE_COSTS: "Gunhed's gap has moved to another game. Zoey's decision",
    OPEN: "Zoey's decision: three more starts, or leave it",
}

T975 = (12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228)
"""Student's t at 97.5%, for 1 to 10 degrees of freedom."""


def finite(*values):
    if not all(math.isfinite(x) for x in values):
        raise ValueError("a number that isn't finite: %s" % (values,))


def trial(new, old=plan.STORED_TRIAL["closed"]):
    """What the trial decides. ``new``: the distance closed at `plan.NEW_RATE`, None when its numbers stopped being finite; ``old``: the stored one."""
    if new is not None:
        finite(new)
    taken = new is not None and new - old >= KEEP_BY - SLACK
    return {"new": new, "old": old, "rate": plan.NEW_RATE if taken else plan.STORED_TRIAL["rate"]}


def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs)


def of(found, game):
    return [found[k][game] for k in sorted(found)]


def gap(starts, game=plan.JUDGE):
    """{"behind", "low", "high", "by_start", "word"}: how far T is behind T1. The 95% range takes the spread between starts of both networks together."""
    if sorted(starts[T]) != sorted(starts[T1]):
        raise ValueError("starts %s of one network and %s of the other" % (sorted(starts[T]), sorted(starts[T1])))
    a, b = of(starts[T1], game), of(starts[T], game)
    finite(*a, *b)
    behind, n = mean(a) - mean(b), len(a)
    half = None if n == 1 else T975[2 * (n - 1) - 1] * math.sqrt(sum((x - mean(g)) ** 2 for g in (a, b) for x in g) / (2 * (n - 1)) * 2 / n)
    word = IS_BACK if behind >= BACK - SLACK else IS_GONE if behind <= GONE + SLACK else OPEN
    return {"behind": behind, "low": None if half is None else behind - half, "high": None if half is None else behind + half, "by_start": [x - y for x, y in zip(a, b)], "word": word}


def stops(starts):
    """Whether it ends after the first start."""
    x = gap(starts)
    return len(x["by_start"]) == 1 and (x["behind"] >= SURE_BACK - SLACK or x["behind"] <= SURE_GONE + SLACK)


def read(starts):
    """{"gap", "beside", "outcome", "leads_to"}. "beside": {network: {game: how much better than the stored copy}}."""
    x = gap(starts)
    beside = {n: {g: mean(of(starts[n], g)) - was for g, was in plan.STORED_COPIES[n].items()} for n in (T, T1)}
    finite(*(v for by in beside.values() for v in by.values()))
    worse = lambda v: v < -WORSE - SLACK  # noqa: E731
    outcome = x["word"]
    if outcome == IS_GONE and worse(beside[T1][plan.JUDGE]):
        outcome = GONE_WORSE
    elif outcome == IS_GONE and any(worse(v) for g, v in beside[T].items() if g != plan.JUDGE):
        outcome = GONE_COSTS
    return {"gap": x, "beside": beside, "outcome": outcome, "leads_to": LEADS_TO[outcome]}
