"""plan.md's rule as pure functions of the runs' numbers. Standard library only."""

from __future__ import annotations

import itertools

CLEARLY_FARTHER, CLEARLY_LESS, NOT_SETTLED = "clearly farther", "clearly less far", "not settled"
CELLS = ("stack", "lstm", "stack-kick", "lstm-kick")
PAIRS = {
    "history_wins": (("lstm", "stack"), ("lstm-kick", "stack-kick")),
    "kickstart_wins": (("stack-kick", "stack"), ("lstm-kick", "lstm")),
}
"""The cells whose runs are compared, the first one's wins counted."""


def wins(a, b):
    """How many of the pairs of a run of ``a`` and one of ``b`` the first wins, a tie being half."""
    return sum(1.0 if x > y else 0.5 if x == y else 0.0 for x, y in itertools.product(a, b))


def reading(won, of):
    """plan.md's table for 18 pairs: 16 or more, 2 or fewer. (The smoke has fewer runs, and the
    same shares of them.)"""
    if 18 * won >= 16 * of:
        return CLEARLY_FARTHER
    return CLEARLY_LESS if 18 * won <= 2 * of else NOT_SETTLED


def choices(distance):
    """{"history_wins": (wins, pairs, reading), "kickstart_wins": ...} from each cell's runs'
    ``distance_mean``."""
    out = {}
    for name, compared in PAIRS.items():
        won = sum(wins(distance[a], distance[b]) for a, b in compared)
        of = sum(len(distance[a]) * len(distance[b]) for a, b in compared)
        out[name] = (won, of, reading(won, of))
    return out


def mean(xs):
    return sum(xs) / len(xs)


def outcome(runs, random_high):
    """plan.md's second table, first match wins.

    Args:
        runs: {cell: [{"distance_mean", "past_stage1_rate", "score_mean"} per run]}.
        random_high: the upper end of random play's 95% interval of ``distance_mean``.

    Returns {"outcome": "no winner" | "winner" | "close", "best", "second", "wins", "of",
    "suggested"}. ``suggested`` is the winner, or of a close pair the one with the higher
    ``past_stage1_rate``, then the higher ``score_mean``, else the best.
    """
    if set(runs) != set(CELLS):
        raise ValueError("the rule needs the four cells, not %s" % sorted(runs))
    distance = {c: [r["distance_mean"] for r in rs] for c, rs in runs.items()}
    best, second = sorted(CELLS, key=lambda c: -mean(distance[c]))[:2]
    won, of = wins(distance[best], distance[second]), len(distance[best]) * len(distance[second])
    out = {"best": best, "second": second, "wins": won, "of": of}
    if not mean(distance[best]) > random_high:
        return {"outcome": "no winner", "suggested": None, **out}
    if 9 * won >= 8 * of:
        return {"outcome": "winner", "suggested": best, **out}
    side = lambda c: tuple(mean([r[k] for r in runs[c]]) for k in ("past_stage1_rate", "score_mean"))  # noqa: E731
    return {"outcome": "close", "suggested": second if side(second) > side(best) else best, **out}


FOLLOWS = {
    "no winner": "don't train on; rethink with the user",
    "winner": "propose training it further",
    "close": "the user chooses",
}
