"""Average precision with weights, by hand and against repeated moments, and the outcomes of plan.md."""

import numpy as np
from hypothesis import given
from hypothesis import settings as hs
from hypothesis import strategies as st
from score import average_precision, compare, gate, reading, rises

KIND = "Hypothesis"
WHAT = "weighted average precision equals a hand-worked case, repeated moments and chance for equal scores; draws are weighted to the true sizes; the readings follow plan.md's table"


def run(smoke):
    from data import draw

    # Ranked hit, miss, hit with weights 1, 2, 1: (1/1 + 2/4) / 2.
    assert abs(average_precision([3, 2, 1], [1, 0, 1], [1, 2, 1]) - 0.75) < 1e-12
    n = 30 if smoke else 300

    @hs(max_examples=n, derandomize=True, deadline=None)
    @given(st.lists(st.tuples(st.integers(0, 5), st.booleans(), st.integers(1, 4)), min_size=2, max_size=30).filter(lambda x: any(y for _, y, _ in x)))
    def repeats(x):
        s, y, w = (np.array(c, float) for c in zip(*x))
        k = np.repeat(np.arange(len(x)), w.astype(int))
        assert abs(average_precision(s, y, w) - average_precision(s[k], y[k], np.ones(len(k)))) < 1e-9
        assert abs(average_precision(np.zeros(len(x)), y, w) - (w * y).sum() / w.sum()) < 1e-9

    repeats()
    which, w = draw(np.repeat([0, 1, 2], [5, 50, 500]), (10, 10, 20), np.random.default_rng(0))
    assert len(which) == len(set(which)) == 35 and np.allclose([w[which < 5].sum(), w[(which >= 5) & (which < 55)].sum(), w[which >= 55].sum()], (5, 50, 500))
    rng = np.random.default_rng(0)
    y = (rng.random(400) < 0.3).astype(float)
    good, bad = [y + rng.normal(0, 0.5, 400) for _ in range(3)], [rng.normal(0, 1, 400) for _ in range(3)]
    sets = rng.integers(0, 2, 400)
    one, r = compare({"x": good, "z": bad}, y, np.ones(400), rng.integers(0, 20, 400), sets, (("x", "z"), ("z", "z")), 100, 0)
    assert r["x", "z"][1] > 1.15 and r["z", "z"] == (1.0, 1.0, 1.0)
    assert abs(one["x"][0] - np.mean([average_precision(g[sets == k], y[sets == k], np.ones((sets == k).sum())) for g in good for k in (0, 1)])) < 1e-12
    one, r = compare({"x": good, "z": []}, y, np.ones(400), rng.integers(0, 20, 400), sets, (("x", "z"),), 10, 0)
    assert np.isnan(r["x", "z"]).all() and np.isnan(one["z"]).all() and one["x"][0] > 0
    assert rises([1, 1.1, 1.2]) is True and rises([1, 1.2, 1.1]) is False and rises([1, np.nan, 1.2]) is None
    up, no, open_ = (1.3, 1.1, 1.5), (1.0, 0.9, 1.1), (1.1, 0.9, 1.3)

    def case(b, c, cp=open_, ap=open_, stops=(), rising=False):
        return reading({("b", "a"): b[0], ("b", "a+"): b[1], ("c", "a"): c[0], ("c", "a+"): c[1], ("c", "a+place"): c[2], ("c", "b+place"): cp, ("a+place", "a+"): ap}, stops, rising, 1.15)

    none, some = (no, open_), (up, up, no)
    assert case((up, up), some) == "attention sees danger better here"
    assert case(none, (up, up, up), cp=up) == "attention with ship-relative positions sees danger better here; and the relative positions are why"
    assert case(none, some) == "no useful gain from attention at this size and with this much data"
    assert case(none, some, rising=True).startswith("can't say: b's ratio") and case((up, up), some, stops=["x"]) == "can't say: x"
    gone = (np.nan,) * 3
    assert case(none, some, rising=None).startswith("can't say: the learning") and case((up, gone), (up, gone, up)) == "unclear"
    assert case(none, some, ap=up).endswith("; the ship-place target helps today's kind of network")
    assert case((up, open_), (open_,) * 3) == case(none, (open_,) * 3) == "unclear"
    r = {(k, y): (1.5, 1.2, 1.9) for k in ("a", "b") for y in ("bullets", "place")}
    assert gate(r, {"a": 0.5, "b": 0.9}, ("bullets", "place"), 0.5) == []
    assert len(gate({**r, ("b", "place"): (1.5, 0.99, 2)}, {"a": 0.4, "b": 0.9}, ("bullets", "place"), 0.5)) == 2
    assert len(gate({**r, ("a", "bullets"): gone, ("a", "place"): gone}, {"a": np.nan, "b": 0.9}, ("bullets", "place"), 0.5)) == 3
    return "%d examples" % n
