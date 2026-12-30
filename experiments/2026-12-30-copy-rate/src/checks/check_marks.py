"""plan.md's marks, row by row and on both sides of every limit: the trial's rule, the stop after the first start, the reading, the outcomes."""

import math

KIND = "hand-worked"
WHAT = "every row of the marks, the trial's rule, the stop after the first start and the outcomes, at each limit and beside it; Student's t against its integral"


def near(a, b, tol=1e-9):
    assert abs(a - b) <= tol, (a, b)


def raises(f, *a):
    try:
        f(*a)
    except ValueError:
        return
    raise AssertionError("accepted %s" % (a,))


def student(marks):
    """The table's t leaves 2.5% above it, by Simpson's rule."""
    for df in range(1, 11):
        c = math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(df * math.pi)
        t, n = marks.T975[df - 1], 4000
        f = lambda x, df=df, c=c: c * (1 + x * x / df) ** (-(df + 1) / 2)
        inside = sum(f(t * i / n) * (1 if i in (0, n) else 4 if i % 2 else 2) for i in range(n + 1)) * t / n / 3
        near(inside, 0.475, 3e-5)


def trial(marks, plan):
    rate = lambda new: marks.trial(new, 0.86)["rate"]  # noqa: E731
    assert [rate(0.91), rate(0.9099), rate(0.5), rate(None)] == [3e-3, 1e-3, 1e-3, 1e-3]
    assert abs(plan.STORED_TRIAL["closed"] - 0.864) < 5e-4 and marks.trial(0.9142)["rate"] == 3e-3 and marks.trial(0.914)["rate"] == 1e-3
    raises(marks.trial, math.nan)


def starts(behind, alone=(0.9, 0.9, 0.9), gunbird=0.79, batsugun=0.93):
    return {"T": {k + 1: {"gunbird": gunbird, "gunhed": x - y, "batsugunsp": batsugun} for k, (x, y) in enumerate(zip(alone, behind))}, "T1": {k + 1: {"gunhed": x} for k, (x, _) in enumerate(zip(alone, behind))}}


def readings(marks):
    word = lambda x: marks.gap(starts([x] * 3))["word"]  # noqa: E731
    assert [word(0.07), word(0.0699), word(0.0501), word(0.05), word(-0.1)] == [marks.IS_BACK, marks.OPEN, marks.OPEN, marks.IS_GONE, marks.IS_GONE]
    x = marks.gap(starts([0.05, 0.07, 0.09], alone=[0.88, 0.9, 0.92]))  # Gunhed alone spreads by 0.02, three games not at all: 0.83 each time
    near(x["behind"], 0.07), near(x["high"] - x["behind"], 2.776 * math.sqrt(0.0008 / 4 * 2 / 3)), near(x["low"] + x["high"], 0.14)
    assert [round(y, 9) for y in x["by_start"]] == [0.05, 0.07, 0.09]
    assert marks.gap(starts([0.05]))["low"] is None
    stop = lambda *x: marks.stops(starts(x))  # noqa: E731
    assert [stop(0.16), stop(0.1599), stop(-0.0299), stop(-0.03), stop(0.2, 0.2), stop(-0.1, -0.1, -0.1)] == [True, False, False, True, False, False]
    raises(marks.gap, starts([math.nan] * 3))
    odd = starts([0.05] * 3)
    del odd["T1"][3]
    raises(marks.gap, odd)


def outcomes(marks, plan):
    says = lambda *a, **kw: marks.read(starts(*a, **kw))["outcome"]  # noqa: E731
    was, one = plan.STORED_COPIES["T"], [0.0] * 3
    low = plan.STORED_COPIES["T1"]["gunhed"] - 0.02
    assert [round(x, 3) for x in (was["gunbird"], was["gunhed"], was["batsugunsp"], low + 0.02)] == [0.782, 0.797, 0.926, 0.889]
    assert says(one) == marks.IS_GONE and says([0.06] * 3) == marks.OPEN and says([0.08] * 3) == marks.IS_BACK
    assert says(one, alone=[low] * 3) == marks.IS_GONE and says(one, alone=[low - 1e-4] * 3) == marks.GONE_WORSE
    assert says(one, gunbird=was["gunbird"] - 0.02) == marks.IS_GONE and says(one, gunbird=was["gunbird"] - 0.0201) == marks.GONE_COSTS and says(one, batsugun=was["batsugunsp"] - 0.0201) == marks.GONE_COSTS
    assert says(one, alone=[0.5] * 3, gunbird=0.5) == marks.GONE_WORSE and says([0.08] * 3, gunbird=0.5) == marks.IS_BACK  # the first that fits
    near(marks.read(starts(one))["beside"]["T"]["gunhed"], 0.9 - was["gunhed"])
    assert set(marks.LEADS_TO) == {marks.IS_BACK, marks.IS_GONE, marks.OPEN, marks.GONE_WORSE, marks.GONE_COSTS}


def run(smoke):
    from copying import marks, plan

    student(marks)
    trial(marks, plan)
    readings(marks)
    outcomes(marks, plan)
    return "all rows"
