"""Pair agreement against a brute-force count, and its symmetries."""

import numpy as np
from hypothesis import given, settings
from hypothesis import strategies as st

from scoring import rank

KIND = "Hypothesis"
WHAT = "agreement, its bootstrap, the owner sums and the AUC equal brute-force counts"

GAMES = st.lists(st.tuples(st.integers(0, 60), st.integers(-4, 4), st.integers(0, 3)), min_size=2, max_size=12)


def brute(items, tie, ok):
    right = n = 0
    for i in range(len(items)):
        for j in range(i):
            d, r = items[i][0] - items[j][0], items[i][1] - items[j][1]
            if ok(i, j) and abs(d) > tie:
                n += 1
                right += 0.5 if r == 0 else (d > 0) == (r > 0)
    return None if n == 0 else right / n


def value(m):
    return None if m is None else m["value"]


def same(a, b):
    return (a is None) == (b is None) and (a is None or abs(a - b) < 1e-12)


def run(smoke):
    examples = 100 if smoke else 500
    how = lambda: {"rng": np.random.default_rng(0), "n": 50}  # noqa: E731

    @settings(max_examples=examples, deadline=None, derandomize=True)
    @given(GAMES, st.integers(0, 15), st.floats(0.01, 100))
    def agreement(items, tie, scale):
        far, paid = np.array([i[0] for i in items]), np.array([i[1] for i in items], dtype=float)
        owner = np.array([i[2] for i in items])
        n = len(items)
        got = rank.agreement(far, paid, tie=tie, groups=np.zeros(n), **how())
        assert same(value(got), brute(items, tie, lambda i, j: True))
        if got is not None:
            with_one = [sum(abs(a[0] - b[0]) > tie for b in items) for a in items]
            assert got["n"] == sum(with_one) // 2 and np.isclose(got["most"], max(with_one) / got["n"])
        assert same(value(rank.agreement(far, paid * scale, tie=tie, groups=np.zeros(n), **how())), value(got))
        back = value(rank.agreement(far, -paid, tie=tie, groups=np.zeros(n), **how()))
        assert same(back, None if got is None else 1 - got["value"])
        half = value(rank.agreement(far, paid * 0, tie=tie, groups=np.zeros(n), **how()))
        assert half in (None, 0.5)
        side = owner % 2 == 0
        crossed = rank.agreement(far, paid, tie=tie, groups=side, allowed=rank.across(side, ~side), **how())
        assert same(value(crossed), brute(items, tie, lambda i, j: side[i] != side[j]))
        owned = rank.agreement(far, paid, tie=tie, groups=np.zeros(4), owner=owner, **how())
        assert same(value(owned), value(got))
        # A drawn sample's ratio is the count over the sample itself.
        w = rank.draws(np.zeros(n), np.random.default_rng(1), 3)
        right, count = rank.pairs(far, paid, tie, np.ones((n, n), bool))
        for d, r in zip(w, rank.ratio_draws(right, count, w)):
            drawn = [items[i] for i in range(n) for _ in range(int(d[i]))]
            assert same(None if np.isnan(r) else r, brute(drawn, tie, lambda i, j: True))
        wrong = rank.worst(far, paid, tie, np.ones((n, n), bool))
        assert all(far[i] - far[j] > tie and np.isclose(paid[j] - paid[i], g) and g > 0 for i, j, g in wrong)
        assert [g for *_, g in wrong] == sorted((g for *_, g in wrong), reverse=True)

    @settings(max_examples=examples, deadline=None, derandomize=True)
    @given(st.lists(st.tuples(st.integers(0, 3), st.integers(0, 5)), min_size=1, max_size=15), st.lists(st.tuples(st.integers(0, 3), st.integers(0, 5)), min_size=1, max_size=15))
    def larger(a, b):
        top, bottom = rank.chance_larger([x[0] for x in a], [x[1] for x in a], [x[0] for x in b], [x[1] for x in b], 4)
        want = np.mean([1.0 if x[1] > y[1] else 0.5 if x[1] == y[1] else 0.0 for x in a for y in b])
        assert abs(top.sum() / bottom.sum() - want) < 1e-12

    agreement()
    larger()
    # The interval covers: 200 samples of 40 games whose true agreement is known.
    rng = np.random.default_rng(2)
    noisy = lambda n: (lambda p: (p, p + rng.normal(size=n)))(rng.normal(size=n))  # noqa: E731
    true = rank.agreement(*noisy(3000), tie=0, groups=np.zeros(3000), rng=rng, n=2)["value"]
    inside = 0
    for _ in range(200):
        m = rank.agreement(*noisy(40), tie=0, groups=np.zeros(40), rng=rng, n=300)
        inside += m["ci"][0] <= true <= m["ci"][1]
    assert 0.88 <= inside / 200 <= 0.99, inside
    return "%d examples of each; a 95%% interval held the true value in %d of 200 samples" % (examples, inside)
