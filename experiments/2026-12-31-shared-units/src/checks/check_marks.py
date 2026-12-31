"""plan.md's marks by hand: every row of both measures' tables on both sides of each limit, how a network and a kind read, the instrument test's three rows, and the rule between the rankings."""

KIND = "hand-worked"
WHAT = "every row of the marks of both measures at each limit and beside it, the count of pairs, the agents' agreement, the three rows of the instrument test, and the rule between the two rankings"


def run(smoke):
    from units import instrument, measure, plan, readout

    assert (plan.FIFTH, plan.SHARED, plan.NOTHING, plan.SURELY, plan.AHEAD, plan.READABLE, plan.ACROSS, plan.DRAWS) == (0.2, 0.5, 0.2, 0.8, 30, 0.6, 0.5, 200) and measure.count(256, plan.FIFTH) == 51 and measure.count(32, plan.FIFTH) == 6
    floor = {"low": 0.1, "high": 0.3}
    m = measure.mark
    assert m(0.5, floor, 0.4) == "shared" and m(0.499, floor, 0.4) == "between" and m(0.6, floor, 0.6) == "between" and m(0.6, floor, 0.59) == "shared"
    assert m(0.3, floor, 0.0) == "side by side" and m(0.05, floor, 0.0) == "side by side" and m(0.31, floor, 0.0) == "between" and m(None, floor, 0.0) == "between"
    assert m(0.9, {"low": 0.5, "high": 0.9}, 0.0) == "side by side" and m(0.7, floor, None) == "between"
    s, b, x = "shared", "side by side", "between"
    assert measure.of_most([s] * 4 + [x] * 2) == s and measure.of_most([s] * 3 + [x] * 3) == "mixed" and measure.of_most([b] * 4 + [s] * 2) == b and measure.of_most([s, s]) == s and measure.of_most([s, x]) == "mixed"
    assert measure.of_kind([s, s]) == s and measure.of_kind([s, b]) == "the agents differ"
    r = readout.mark
    assert r(0.599, 0.9, [0.1, 0.2], 0.3) == "can't be read" and r(0.6, 0.5, [0.1, 0.2], 0.01) == "reads across" and r(0.6, 0.499, [0.1, 0.2], 0.01) == "a little"
    assert r(0.7, 0.6, [0.1, 0.6], 0.01) == "no more than the floors" and r(0.7, 0.6, [0.1, 0.2], 0.0) == "no more than the floors" and r(0.7, 0.3, [0.1, 0.2], -0.1) == "no more than the floors"
    a, l, f, c = "reads across", "a little", "no more than the floors", "can't be read"
    assert readout.of_most([a] * 4 + [l] * 2) == a and readout.of_most([a] * 3 + [l] * 3) == "mixed" and readout.of_most([f, f]) == f and readout.of_most([c, f]) == "mixed"
    t = measure.together
    assert t(s, a).startswith("The same units, and one read-out") and t(s, l).startswith("The same units, but no") and t(s, f).startswith("The same units, but no") and t(b, a) == "Side by side." == t(b, c)
    assert t(s, c).startswith("In between") and t("mixed", a).startswith("In between") and t("the agents differ", f).startswith("In between") and t(s, "mixed").startswith("In between")

    # The instrument test's rows.
    good = ({"a to b": 0.2, "b to a": 0.0}, {"a to b": [0.2, 0.3, 0.4, 0.45, 0.5], "b to a": [0.0, 0.1, 0.5, 0.9, 1.3]}, {"n": {"a": [0.8, 1.0], "b": [0.95, 0.8]}})
    rows, why = instrument.judge(*good)
    assert all(rows.values()) and not why and len(rows) == 3
    cases = (
        (0, {"a to b": 0.201, "b to a": 0.0}, "nothing shared"), (0, {"a to b": None, "b to a": 0.0}, "nothing shared"),
        (1, {"a to b": [0.201, 0.3, 0.4, 0.45, 0.5]}, "shared by a known share"), (1, {"a to b": [0.2, 0.3, 0.4, 0.45, 0.499]}, "shared by a known share"), (1, {"a to b": [0.1, 0.3, 0.249, 0.45, 0.6]}, "shared by a known share"),
        (1, {"a to b": [0.0, 0.3, 0.6, 0.96, 0.9]}, "shared by a known share"), (1, {"a to b": [0.1, None, 0.2, 0.45, 0.6]}, "shared by a known share"),
        (2, {"n": {"a": [0.799, 1.0]}}, "surely shared"), (2, {"n": {"a": [0.9, None]}}, "surely shared"),
    )
    for at, bad, row in cases:
        rows, why = instrument.judge(*[bad if k == at else g for k, g in enumerate(good)])
        assert not rows[row] and sum(rows.values()) == 2 and len(why) == 1 and why[0].startswith(row), (bad, rows, why)
    for fine in ([0.1, 0.3, 0.3, 0.45, 0.6], [0.0, 0.09, 0.55, 0.91, 0.88], [0.0, 0.3, 0.25, 0.45, 0.5], [0.2, 0.15, 0.5, 0.5, 0.5]):  # a step may stay, or fall by 0.05 and no more
        assert all(instrument.judge(good[0], {"a to b": fine}, good[2])[0].values()), fine
    numbers = {"nothing": good[0], "known": good[1], "surely": good[2], "silenced": {"a to b": 0.0}}
    assert instrument.judged(numbers)["passed"] and not instrument.judged({**numbers, "silenced": {"a to b": 0.1}})["passed"] and plan.FALL == 0.05
    like = measure.share_like
    curve = [0.0, 0.1, 0.5, 0.9, 0.85]
    assert like(curve, 0.0) == 0 and like(curve, -1) == 0 and abs(like(curve, 0.05) - 0.125) < 1e-12 and abs(like(curve, 0.3) - 0.375) < 1e-12 and like(curve, 0.9) == 1 and like(curve, 2) == 1
    assert like(curve, None) is None and like([0.0, None, 0.5, 0.9, 1.0], 0.3) is None and like([0.2, 0.2, 0.2, 0.2, 0.2], 0.2) == 0
    yes, no = {"passed": True}, {"passed": False}
    choose = lambda a, o: instrument.choose({plan.ACTIVITY: a, plan.OWN: o})  # noqa: E731
    assert plan.READ_WITH == plan.OWN and choose(yes, yes) == plan.OWN and choose(yes, no) is None and choose(no, yes) == plan.OWN and choose(no, no) is None

    # A network's reading counts only the pairs of the games it was trained on, against the larger untrained index.
    n = {p: {"index": v, "floor": floor} for p, v in (("a to b", 0.7), ("b to a", 0.6), ("a to c", 0.0), ("c to a", 0.0), ("b to c", 0.0), ("c to b", 0.0))}
    u = lambda v: {p: {"index": v} for p in n}  # noqa: E731
    assert instrument.read(n, [u(0.1), u(0.2)], ["a", "b"]) == {"pairs": {"a to b": "shared", "b to a": "shared"}, "reading": "shared", "no_untrained_floor": []}
    assert instrument.read(n, [u(None), u(None)], ["a", "b"]) == {"pairs": {"a to b": "between", "b to a": "between"}, "reading": "mixed", "no_untrained_floor": ["a to b", "b to a"]}
    assert instrument.read(n, [u(0.1), u(0.65)], ["a", "b"])["reading"] == "mixed" and instrument.read(n, [u(0.1), u(0.2)], ["a", "b", "c"])["reading"] == "side by side"
    return "%d failing cases of the instrument test, each failing its own row alone; all rows of both tables" % len(cases)
