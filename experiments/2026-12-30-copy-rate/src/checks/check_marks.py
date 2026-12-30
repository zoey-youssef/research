"""plan.md's marks, row by row and on both sides of every limit: the guard on the higher rate, the gap with its ratio, whether the rate shrinks it, the ranges."""

import math

KIND = "hand-worked"
WHAT = "every row of the marks at each limit and beside it, in their order; the ranges by hand; Student's t against its integral; what is refused"


def near(a, b, tol=1e-9):
    assert abs(a - b) <= tol, (a, b)


def student(marks):
    """The table's t leaves 2.5% above it, by Simpson's rule."""
    for df in range(1, 11):
        c = math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(df * math.pi)
        t, n = marks.T975[df - 1], 4000
        f = lambda x, df=df, c=c: c * (1 + x * x / df) ** (-(df + 1) / 2)
        inside = sum(f(t * i / n) * (1 if i in (0, n) else 4 if i % 2 else 2) for i in range(n + 1)) * t / n / 3
        near(inside, 0.475, 3e-5)


def starts(high, low=(0.80, 0.89), others=(0.0, 0.0), n=3):
    """The same numbers in each start. ``high``, ``low``: Gunhed's (T, T1) at the two rates; ``others``: how much better T is in Gunbird and Batsugun at the higher rate."""
    out = {}
    for rate, (shared, alone), more in (("0.0003", low, (0.0, 0.0)), ("0.001", high, others)):
        out["T-" + rate] = {k: {"gunbird": 0.78 + more[0], "gunhed": shared, "batsugunsp": 0.92 + more[1]} for k in range(1, n + 1)}
        out["T1-" + rate] = {k: {"gunhed": alone} for k in range(1, n + 1)}
    return out


def gaps(marks):
    word = lambda *a, **kw: marks.read(starts(*a, **kw))["gap_word"]  # noqa: E731
    assert [word((0.93 - x, 0.93)) for x in (0.07, 0.0699, 0.0501)] == [marks.REMAINS, marks.OPEN, marks.OPEN]
    assert word((0.80, 0.85), low=(0.80, 0.85)) == marks.IS_GONE and word((0.90, 0.95)) == marks.SMALL  # 0.05 behind: 1.33 and 2 times as much undone
    assert [word((1 - 0.1 * r, 0.9)) for r in (1.4, 1.41)] == [marks.IS_GONE, marks.SMALL]
    assert word((0.95, 0.90)) == marks.IS_GONE  # ahead
    assert word((0.899, 0.945)) == marks.SMALL  # the stored handicap, 1.83, at a rate that lifts both
    near(marks.read(starts((0.80, 0.89)))["gaps"]["0.001"]["ratio"], 0.2 / 0.11)
    assert marks.gap(starts((0.98, 1.0)), 1e-3)["ratio"] == math.inf


def guard(marks):
    """A copy that is worse at the higher rate comes before every reading of the gap."""
    word = lambda *a, **kw: marks.read(starts(*a, **kw))["gap_word"]  # noqa: E731
    big, none = (0.80, 0.95), (0.93, 0.93)
    for high, else_ in ((big, marks.REMAINS), (none, marks.IS_GONE)):
        for k in (0, 1):
            others = lambda x, k=k: tuple(x if i == k else 0.0 for i in (0, 1))  # noqa: E731
            assert word(high, others=others(-0.03)) == else_ and word(high, others=others(-0.0301)) == marks.UNSUITED
    assert word((0.77, 0.89)) == marks.REMAINS and word((0.7699, 0.89)) == marks.UNSUITED  # T in Gunhed
    assert word((0.86, 0.86)) == marks.IS_GONE and word((0.8599, 0.8599)) == marks.UNSUITED  # Gunhed alone
    x = marks.read(starts((0.85, 0.93), others=(0.01, -0.02)))["gains"]
    near(x["T"]["gunbird"], 0.01), near(x["T"]["gunhed"], 0.05), near(x["T"]["batsugunsp"], -0.02), near(x["T1"]["gunhed"], 0.04)


def shrinks(marks):
    word = lambda high, **kw: marks.read(starts(high, **kw))["rate_word"]  # noqa: E731
    # 0.09 behind at the lower rate, and 0.2 / 0.11 = 1.818 times as much undone
    assert [word((0.80 + x, 0.89)) for x in (0.045, 0.0449, 0.0201, 0.02, -0.03)] == [marks.DOES, marks.UNCLEAR, marks.UNCLEAR, marks.DOESNT, marks.DOESNT]
    for less, says in ((0.2, marks.DOES), (0.199, marks.LIFTED), (0.0, marks.LIFTED), (-0.05, marks.LIFTED)):
        assert word((1 - 0.05 * (0.2 / 0.11 - less), 0.95)) == says, less
    assert word((0.90, 0.946), low=(0.797, 0.889)) == marks.LIFTED  # from the stored numbers: 1.83 times, then 1.85
    assert word((0.85, 0.8899)) == marks.FELL and word((0.85, 0.89)) == marks.DOES
    assert word((0.80, 0.84)) == marks.UNREAD and word((0.93, 0.93), others=(-0.04, 0.0)) == marks.UNREAD  # and the other: a copy got worse


def ranges(marks):
    s = starts((0.90, 0.95))
    for k, x in ((1, -0.02), (3, 0.02)):  # one of the four copies spreads: a variance of 0.0004, of the four together 0.0001
        s["T-0.001"][k]["gunhed"] += x
    out = marks.read(s)
    now, then, less = out["gaps"]["0.001"], out["gaps"]["0.0003"], out["shrinks"]
    near(now["mean"], 0.05), near(now["high"] - now["mean"], 2.306 * math.sqrt(0.0001 * 2 / 3)), near(now["low"] + now["high"], 0.1)
    near(then["high"] - then["mean"], now["high"] - now["mean"]), near(less["mean"], 0.04), near(less["mean"] - less["low"], 2.306 * math.sqrt(0.0001 * 4 / 3))
    assert [round(x, 9) for x in now["by_start"]] == [0.07, 0.05, 0.03] and [round(x, 9) for x in less["by_start"]] == [0.02, 0.04, 0.06]
    one = marks.read(starts((0.90, 0.95), n=1))
    assert one["shrinks"]["low"] is None and one["gaps"]["0.001"]["high"] is None


def refused(marks):
    def raises(s):
        try:
            marks.read(s)
        except ValueError:
            return
        raise AssertionError("accepted %s" % s)

    for spoil in (lambda s: s["T1-0.001"].pop(3), lambda s: s.pop("T-0.0003"), lambda s: s["T-0.001"][2].update(gunbird=math.nan)):
        s = starts((0.9, 0.95))
        spoil(s)
        raises(s)


def run(smoke):
    from copying import marks

    student(marks)
    gaps(marks)
    guard(marks)
    shrinks(marks)
    ranges(marks)
    refused(marks)
    assert set(marks.LEADS_TO) == {marks.UNSUITED, marks.REMAINS, marks.SMALL, marks.IS_GONE, marks.OPEN}
    return "all rows"
