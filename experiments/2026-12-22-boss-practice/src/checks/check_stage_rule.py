"""Stage A's rule, on and beside each boundary."""

from hold import rule
from scoring import rules

KIND = "hand-worked"
WHAT = "every outcome of stage A's rule, on and beside each boundary, and which comes first"

GOOD = dict(rank=rules.PASSED, known_bad={"first": rules.DELAY, "score": rules.PASSED}, stretched=1.0, plain_stretched=0.4, made_stops=0, rest_elsewhere=0, wins=13, wins_marked=13, losses=300, losses_marked=0)
CASES = [
    (rule.PASSED, 0, {}), (rule.PASSED, 0, {"plain_stretched": 0.7499}), (rule.WEAK, 1, {"plain_stretched": 0.75}), (rule.WEAK, 1, {"plain_stretched": 1.0, "rank": rules.WRONG, "stretched": 0.5}),
    (rule.REJECTED, 1, {"rank": rules.WRONG}), (rule.REJECTED, 1, {"rank": rules.DELAY}), (rule.REJECTED, 1, {"rank": rules.BLIND}), (rule.REJECTED, 1, {"stretched": 0.9999}), (rule.REJECTED, 2, {"rank": rules.BLIND, "stretched": 0.0}),
    (rule.REJECTED, 1, {"rank": rules.WRONG, "made_stops": 1, "rest_elsewhere": 1, "wins_marked": 0}),
    (rule.ASK, 1, {"rank": rules.NO_PAIRS}), (rule.ASK, 1, {"made_stops": 1}), (rule.ASK, 1, {"rest_elsewhere": 1}), (rule.ASK, 1, {"wins_marked": 12}), (rule.ASK, 1, {"losses_marked": 1}),
    (rule.ASK, 4, {"rank": rules.NO_PAIRS, "made_stops": 2, "rest_elsewhere": 3, "wins_marked": 1}),
    # A1 rejects neither of the rewards known to be bad: it stops, whatever else is so.
    (rule.WEAK, 1, {"known_bad": {"first": rules.PASSED, "score": rules.PASSED}}), (rule.WEAK, 1, {"known_bad": {"first": rules.NO_PAIRS, "score": rules.BLIND}, "rank": rules.WRONG, "made_stops": 1}),
    (rule.WEAK, 2, {"known_bad": {"first": rules.PASSED, "score": rules.PASSED}, "plain_stretched": 0.8}), (rule.PASSED, 0, {"known_bad": {"first": rules.PASSED, "score": rules.WRONG}}),
    # One share without the other is no pass either.
    (rule.ASK, 1, {"stretched": None}), (rule.ASK, 1, {"plain_stretched": None}),
    # Nothing to compare: it neither passes nor rejects.
    (rule.ASK, 2, {"stretched": None, "plain_stretched": None, "wins": 0, "wins_marked": 0}), (rule.ASK, 2, {"stretched": None, "plain_stretched": None, "losses": 0}),
]


def run(smoke):
    for want, reasons, change in CASES:
        got, why = rule.stage_a(**{**GOOD, **change})
        assert (got, len(why)) == (want, reasons), (change, got, why)
    assert set(rule.NEXT) == {rule.WEAK, rule.REJECTED, rule.ASK, rule.PASSED}
    return "%d cases" % len(CASES)
