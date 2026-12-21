"""The three rules, on and beside each boundary."""

from scoring import rules

KIND = "hand-worked"
WHAT = "every outcome of the ranking, bonus and resource rules, on and beside each boundary"


def m(low, high):
    return {"value": (low + high) / 2, "ci": (low, high, 0.95), "n": 100, "most": 0.25}


GOOD = {"agree_agent": m(0.8, 0.9), "agree_cross": m(0.8, 0.9), "disc_agent": m(0.8, 0.9), "agree_boss": m(0.8, 0.9), "boss_gap": 0.5, "loss_share": 0.2}


def run(smoke):
    n = 0

    def ranks(want, unclear=(), few=(), **change):
        nonlocal n
        n += 1
        got = rules.ranking({**GOOD, **change})
        assert got == (want, list(unclear), list(few)), (change, got)

    ranks(rules.PASSED)
    for k in ("agree_agent", "agree_cross", "disc_agent"):
        ranks(rules.WRONG, **{k: m(0.6, 0.7499)})
        ranks(rules.PASSED, [k], **{k: m(0.6, 0.75)})
        ranks(rules.PASSED, [k], **{k: m(0.75, 0.9)})
        ranks(rules.PASSED, **{k: m(0.7501, 0.9)})
    ranks(rules.DELAY, loss_share=0.5001)
    ranks(rules.PASSED, loss_share=0.5)
    ranks(rules.BLIND, agree_boss=m(0.1, 0.7499))
    ranks(rules.PASSED, ["agree_boss"], agree_boss=m(0.1, 0.75))
    ranks(rules.BLIND, boss_gap=0.0999)
    ranks(rules.PASSED, boss_gap=0.1)
    ranks(rules.BLIND, boss_gap=-3.0)
    # The first match wins.
    ranks(rules.WRONG, agree_agent=m(0.1, 0.2), loss_share=0.9, boss_gap=0.0)
    ranks(rules.DELAY, loss_share=0.9, boss_gap=0.0)
    # Too few pairs: the metric neither rejects nor passes, and the other outcomes still come first.
    for k in rules.ORDER:
        for bad in (None, {**m(0.1, 0.2), "ci": None}, {**m(0.1, 0.2), "n": 99}, {**m(0.1, 0.2), "most": 0.2501}):
            ranks(rules.NO_PAIRS, few=[k], **{k: bad})
        ranks(rules.DELAY, few=[k], **{k: None}, loss_share=0.9)
        ranks(rules.BLIND, few=[k], **{k: None}, boss_gap=0.0)
    ranks(rules.WRONG, few=["agree_agent"], agree_agent=None, disc_agent=m(0.1, 0.2))
    try:
        rules.ranking({**GOOD, "agree_boss": None})
        raise AssertionError("a missing metric passed the rule")
    except ValueError:
        pass

    for want, low, high in ((rules.BOMBS, 0.3, 0.4999), (rules.UNCLEAR, 0.3, 0.5), (rules.UNCLEAR, 0.5, 0.6), (rules.PASSED, 0.5001, 0.6)):
        n += 1
        assert rules.bonus(m(low, high)) == want

    up, flat, down = m(1, 2), m(-1, 1), m(-2, -1)
    cases = [
        (up, up, up, rules.POTENTIAL), (up, up, flat, rules.POTENTIAL), (up, flat, up, rules.POTENTIAL), (up, up, down, rules.MARKER), (up, flat, flat, rules.MARKER),
        (up, down, down, rules.MARKER), (up, m(0, 2), flat, rules.MARKER), (up, up, m(-2, 0), rules.POTENTIAL), (m(0, 1), up, up, rules.NOTHING), (flat, up, up, rules.NOTHING), (down, up, up, rules.NOTHING),
    ]
    for predicts, one, two, want in cases:
        n += 1
        assert rules.resource(predicts, [one, two]) == want, (predicts, one, two)

    assert rules.too_weak({"first": rules.BLIND, "score": rules.PASSED}, ("first", "score"))
    assert not rules.too_weak({"first": rules.DELAY, "score": rules.PASSED}, ("first", "score"))
    return "%d cases" % n
