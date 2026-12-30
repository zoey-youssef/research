"""plan.md's marks, row by row and on both sides of every limit: the trial's rules, the early stop, the readings, the outcomes."""

import math

KIND = "hand-worked"
WHAT = "every row of the marks, the trial's rules, the early stop and the outcomes, at each limit and beside it; Student's t against its integral"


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
    for df in range(1, 31):
        c = math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(df * math.pi)
        t, n = marks.T975[df - 1], 4000
        f = lambda x, df=df, c=c: c * (1 + x * x / df) ** (-(df + 1) / 2)
        inside = sum(f(t * i / n) * (1 if i in (0, n) else 4 if i % 2 else 2) for i in range(n + 1)) * t / n / 3
        near(inside, 0.475, 3e-5)


def trial(marks):
    today = lambda a, b, c: marks.today_rate({1e-4: a, 3e-4: b, 1e-3: c})  # noqa: E731
    assert [today(0.80, 0.80, 0.80), today(0.8499, 0.80, 0.7), today(0.85, 0.80, 0.7), today(0.86, 0.80, 0.87), today(None, 0.8, None), today(0.5, None, 0.4)] == [3e-4, 3e-4, 1e-4, 1e-3, 3e-4, 1e-4]
    squares = lambda a, b, c, **more: marks.squares_rate({1e-4: a, 3e-4: b, 1e-3: c, **{float(k[1:].replace("_", "-")): v for k, v in more.items()}})  # noqa: E731
    assert [squares(0.81, 0.80, 0.7), squares(0.811, 0.80, 0.7), squares(0.7, 0.80, 0.9), squares(0.8, 0.8, 0.8), squares(0.7, 0.8, None), squares(0.7, 0.8, 0.9, r3e_3=0.91)] == [3e-4, 1e-4, 1e-3, 3e-4, 3e-4, 3e-3]
    more = lambda a, b, c: marks.beyond({1e-4: a, 3e-4: b, 1e-3: c})  # noqa: E731
    assert [more(0.9, 0.8, 0.7), more(0.7, 0.8, 0.9), more(0.7, 0.8, 0.75), more(0.809, 0.8, 0.7)] == [3e-5, 3e-3, None, 3e-5]
    assert marks.beyond({1e-4: 0.7, 3e-4: 0.8, 1e-3: 0.9, 3e-3: 0.85}) is None  # one more, never two
    of = lambda t, s: marks.trial({1e-4: 0.1, 3e-4: t, 1e-3: 0.1}, {1e-4: 0.1, 3e-4: s, 1e-3: 0.1})  # noqa: E731
    assert of(0.80, 0.65)["stop"] and not of(0.80, 0.651)["stop"] and not of(0.8, 0.9)["stop"]
    near(of(0.80, 0.65)["behind"], 0.15)
    raises(marks.best, {1e-4: None})
    raises(marks.best, {1e-4: math.nan, 3e-4: 0.5})


def starts(t, c, others=0.0, **more):
    """{network: {start: {game: closed}}} with Gunhed as given, and the transformer ``others`` better in the other two."""
    out = {n: {k + 1: {"gunbird": 0.8 + add, "gunhed": x, "batsugunsp": 0.9 + add} for k, x in enumerate(v)} for n, v, add in (("T", t, 0.0), ("C", c, others))}
    for n, v in more.items():
        out[n] = {k + 1: {"gunhed": x} if n == "T1" else {"gunbird": 0.8, "gunhed": x, "batsugunsp": 0.9} for k, x in enumerate(v)}
    return out


def readings(marks):
    t = [0.79, 0.81, 0.79, 0.81, 0.79, 0.81]  # variance 0.00012
    up = lambda by, xs=t: [x + by for x in xs]  # noqa: E731
    x = marks.better("C", "T", starts(t, up(0.05)))
    h = 2.228 * math.sqrt(0.00012 / 3)  # 10 degrees of freedom, 6 starts each
    near(x["lead"], 0.05), near(x["low"], 0.05 - h), near(x["high"], 0.05 + h)
    word = lambda by, others=0.0, base=t: marks.better("C", "T", starts(base, up(by, base), others))["word"]  # noqa: E731
    assert [word(0.03), word(0.0299), word(0.05, -0.02), word(0.05, -0.021), word(0.0), word(-0.1)] == [marks.BETTER, marks.NONE, marks.BETTER, marks.UNCLEAR, marks.NONE, marks.NONE]
    near(h, 0.014091, 1e-6)
    near(x["high"] - 0.02, 0.03 + h)
    loose = [0.77, 0.83] * 3  # half the range is 0.0423
    assert [word(0.0026, base=loose), word(0.0028, base=loose), word(0.043, base=loose), word(0.0422, base=loose)] == [marks.NONE, marks.UNCLEAR, marks.BETTER, marks.UNCLEAR]
    wide = [0.74, 0.86] * 3
    assert word(0.05, base=wide) == marks.UNCLEAR and word(0.0, base=wide) == marks.UNCLEAR  # the range holds 0, and reaches past 0.045
    assert marks.better("C", "T", starts([0.8], [0.9]))["word"] == marks.UNCLEAR  # one start has no range
    one = starts(t, up(0.05))  # a loss in one other game is enough
    for k in one["C"]:
        one["C"][k]["batsugunsp"] = 0.87
    assert marks.better("C", "T", one)["word"] == marks.UNCLEAR
    near(marks.better("C", "T", one)["worse"]["batsugunsp"], 0.03)

    behind = lambda x, n=1: marks.gap(starts(t, t, T1=[0.8 + x] * n))["word"]  # noqa: E731
    assert [behind(0.07), behind(0.0699), behind(0.0501), behind(0.05), behind(-0.1), behind(0.09, 3)] == [marks.IS_BACK, marks.OPEN, marks.OPEN, marks.IS_GONE, marks.IS_GONE, marks.IS_BACK]

    c = up(0.05)
    b = lambda by: [x - by for x in c[:3]]  # noqa: E731
    main = marks.better("C", "T", starts(t, c))
    three = starts(t, c, B=b(0.03))
    both = marks.better("C", "T", three)  # B's spread counts in the main reading too
    near(both["lead"], main["lead"]), near(both["lead"] - both["low"], 2.179 * math.sqrt((10 * 0.00012 + 2 * (4 / 30000)) / 12 / 3))
    assert both["low"] != main["low"]
    near(marks.helps(three)["lead"], marks.mean(c) - marks.mean(b(0.03)))
    ss = 5 * 0.00012 * 2 + 2 * (4 / 30000)
    near(marks.helps(three)["lead"] - marks.helps(three)["low"], 2.179 * math.sqrt(ss / 12 * (1 / 6 + 1 / 3)))
    assert marks.helps(three)["word"] == marks.HELPS and marks.helps(starts(t, c, B=b(0.01)))["word"] == marks.NOT_SHOWN
    small = [0.8, 0.802] * 3  # little spread: the limit of 0.02 itself decides
    at = lambda by: marks.helps(starts(small, up(0.05, small), B=[marks.mean(up(0.05, small)) - by] * 3))["word"]  # noqa: E731
    assert [at(0.02), at(0.0199)] == [marks.HELPS, marks.NOT_SHOWN]
    raises(marks.better, "C", "T", starts(t, [math.nan] * 6))


def stops(marks):
    lead = lambda *by: marks.stops(starts([0.8] * len(by), [0.8 + x for x in by]))  # noqa: E731
    assert [lead(0.0), lead(0.001), lead(-0.1), lead(0.0, 0.02), lead(0.0, 0.021), lead(0.0, 0.0, 0.045), lead(0.0, 0.0, 0.046)] == [True, False, True, True, False, True, False]
    assert not lead(0, 0, 0, 0) and not lead(-1, -1, -1, -1, -1)  # after start 3 it goes on to the end
    odd = starts([0.8], [0.9, 0.9])
    raises(marks.stops, odd)
    right = {"gunbird": 0.8, "gunhed": 0.7}
    felt = marks.used(right, {"both": {"gunbird": {"gunhed": 0.76}, "gunhed": {"gunbird": 0.65}}, "token": {"gunbird": {"gunhed": 0.79}, "gunhed": {"gunbird": 0.651}}, "scales": {"gunbird": {"gunhed": 0.9}, "gunhed": {"gunbird": 0.7}}})
    assert [felt[w]["used"] for w in ("both", "token", "scales")] == [True, False, False]
    near(felt["token"]["worst"], 0.049)


def outcomes(marks):
    t, wide = [0.79, 0.81] * 3, [0.74, 0.86] * 3
    up = lambda by, xs=t: [x + by for x in xs]  # noqa: E731
    says = lambda s, **kw: marks.read(s, **kw)["outcome"]  # noqa: E731
    far, close = [0.9], [0.83]
    assert says({}, trial_stop=True) == marks.STOP_TRIAL
    assert says(starts([0.8], [0.8], T1=far), early=True) == marks.STOP_EARLY
    assert says(starts(t, up(0.05), T1=far)) == marks.GAIN and says(starts(t, up(0.05), T1=close)) == marks.GAIN  # it goes before "the gap is gone"
    assert says(starts(t, up(0.05), T1=far, B=up(0.0)[:3])) == marks.TOKEN
    assert says(starts(t, up(0.05), T1=far, B=up(0.05)[:3])) == marks.ALONE
    assert says(starts(t, up(0.032), T1=far, B=up(0.02)[:3])) == marks.CAUSE_OPEN
    assert says(starts(t, t, T1=close)) == marks.NO_GAP and says(starts(wide, wide, T1=close)) == marks.NO_GAP  # before "no useful gain" and "unclear"
    assert says(starts(t, t, T1=far)) == marks.NO_GAIN and says(starts(t, t, T1=[0.86])) == marks.NO_GAIN
    assert says(starts(wide, up(0.03, wide), T1=far)) == marks.OPEN_END
    assert set(marks.LEADS_TO) == {marks.STOP_TRIAL, marks.STOP_EARLY, marks.GAIN, marks.TOKEN, marks.ALONE, marks.CAUSE_OPEN, marks.NO_GAP, marks.NO_GAIN, marks.OPEN_END}


def run(smoke):
    from copying import marks

    for f in (student, trial, readings, stops, outcomes):
        f(marks)
    return "all rows"
