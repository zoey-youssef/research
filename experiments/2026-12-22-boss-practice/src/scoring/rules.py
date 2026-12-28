"""plan.md's three rules, fixed before the run. ``interval``s are (low, high, level)."""

from __future__ import annotations

BAR = 0.75
LOSS_LIMIT = 0.5
GAP = 0.1
COIN = 0.5

WRONG = "rejected: wrong order"
DELAY = "rejected: teaches delay"
BLIND = "blind at the boss"
PASSED = "not rejected"
NOT_SCORED = "not scored"
NO_PAIRS = "no pairs"
MIN_PAIRS = 100
MOST_OF_ONE_GAME = 0.25
"""Fewer pairs, or one game in a larger share of them, are too few to judge."""
ORDER = ("agree_agent", "agree_cross", "disc_agent")

BOMBS = "rejected: farms bombs"
UNCLEAR = "unclear"

POTENTIAL = "goes on to a potential"
MARKER = "marker only"
NOTHING = "nothing shown"

TOO_WEAK = "The test is too weak: it rejects neither of the two rewards known to be bad, so \"not rejected\" below is no information."


def _below(m, bar):
    return m["ci"][1] < bar


def _above(m, bar):
    return m["ci"][0] > bar


def too_few(m):
    """Whether a share of pairs rests on too few to judge. ``m``: None (not one pair), or {"ci",
    "n" (pairs), "most" (the largest share of them that one game is in)}."""
    return m is None or m["ci"] is None or m["n"] < MIN_PAIRS or m["most"] > MOST_OF_ONE_GAME


def ranking(m):
    """(outcome, [metrics to read as "unclear"], [metrics with too few pairs]) of a candidate.
    ``m``: {"agree_agent", "agree_cross", "disc_agent", "agree_boss": {"value", "ci", "n", "most"},
    "boss_gap", "loss_share": number}."""
    if m["agree_boss"] is None or m["agree_boss"]["ci"] is None:
        raise ValueError("no pairs for agree_boss: the rule can't be applied")
    few = [k for k in ORDER if too_few(m[k])]
    judged = [k for k in ORDER if k not in few]
    unclear = [k for k in judged + ["agree_boss"] if m[k]["ci"][0] <= BAR <= m[k]["ci"][1]]
    if any(_below(m[k], BAR) for k in judged):
        return WRONG, unclear, few
    if m["loss_share"] > LOSS_LIMIT:
        return DELAY, unclear, few
    if _below(m["agree_boss"], BAR) or m["boss_gap"] < GAP:
        return BLIND, unclear, few
    return (NO_PAIRS if few else PASSED), unclear, few


def rejected(outcome):
    return outcome in (WRONG, DELAY)


def too_weak(outcomes, known_bad):
    """Whether the rule rejects none of the rewards known to be bad."""
    return not any(rejected(outcomes[k]) for k in known_bad)


def bonus(m):
    if _below(m, COIN):
        return BOMBS
    return PASSED if _above(m, COIN) else UNCLEAR


def resource(predicts, effects):
    """``effects``: the two stages' {"value", "ci"}, or None for one that an arm failed in."""
    if any(e is None for e in effects):
        return NOT_SCORED
    if not _above(predicts, 0):
        return NOTHING
    if any(_above(e, 0) for e in effects) and not any(_below(e, 0) for e in effects):
        return POTENTIAL
    return MARKER
