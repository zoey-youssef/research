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


def ranking(m):
    """(outcome, [metrics to read as "unclear"]) of a candidate. ``m``: {"agree_agent",
    "agree_cross", "disc_agent", "agree_boss": {"value", "ci"}, "boss_gap", "loss_share": number}."""
    order = ("agree_agent", "agree_cross", "disc_agent")
    missing = [k for k in order + ("agree_boss",) if m[k] is None or m[k]["ci"] is None]
    if missing:
        raise ValueError("no pairs for %s: the rule can't be applied" % ", ".join(missing))
    unclear = [k for k in order + ("agree_boss",) if m[k]["ci"][0] <= BAR <= m[k]["ci"][1]]
    if any(_below(m[k], BAR) for k in order):
        return WRONG, unclear
    if m["loss_share"] > LOSS_LIMIT:
        return DELAY, unclear
    if _below(m["agree_boss"], BAR) or m["boss_gap"] < GAP:
        return BLIND, unclear
    return PASSED, unclear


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
    """``effects``: the two stages' {"value", "ci"}."""
    if not _above(predicts, 0):
        return NOTHING
    if any(_above(e, 0) for e in effects) and not any(_below(e, 0) for e in effects):
        return POTENTIAL
    return MARKER
