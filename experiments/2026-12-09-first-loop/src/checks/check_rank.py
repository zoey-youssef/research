"""plan.md, "Correctness checks": `depth_u` and `history_u` (criteria.u_count) against a
brute-force count."""

import itertools

from hypothesis import given, settings
from hypothesis import strategies as st

import criteria

KIND = "Hypothesis"
WHAT = "U counts against brute force; swapping the arms gives 9 - U; a tie counts 0.5; a rising transform of a key field leaves U unchanged; the key compares left to right"

summary = st.builds(
    lambda c, s, p: {"clear_rate": c, "stage_mean": s, "score_mean": p},
    st.sampled_from([0.0, 0.1, 0.5]), st.sampled_from([0.0, 1.0, 2.5]), st.integers(0, 5).map(float),
)
arm = st.lists(summary, min_size=3, max_size=3)


def brute(a, b):
    total = 0.0
    for x, y in itertools.product(a, b):
        kx = (x["clear_rate"], x["stage_mean"], x["score_mean"])
        ky = (y["clear_rate"], y["stage_mean"], y["score_mean"])
        for u, v in zip(kx, ky):
            if u != v:
                total += 1.0 if u > v else 0.0
                break
        else:
            total += 0.5
    return total


def run(smoke):
    n = [0]

    @settings(derandomize=True, max_examples=500 if not smoke else 150, database=None, deadline=None)
    @given(arm, arm, st.sampled_from(["clear_rate", "stage_mean", "score_mean"]))
    def prop(a, b, field):
        u = criteria.u_count(a, b)
        assert u == brute(a, b), (a, b)
        assert criteria.u_count(b, a) == 9 - u
        t = lambda xs: [dict(x, **{field: 3 * x[field] + 7}) for x in xs]
        assert criteria.u_count(t(a), t(b)) == u
        n[0] += 1

    prop()
    s = {"clear_rate": 0.1, "stage_mean": 1.0, "score_mean": 5.0}
    assert criteria.u_count([s] * 3, [s] * 3) == 4.5
    # left to right: a higher clear_rate wins over any stage or score
    hi = {"clear_rate": 0.2, "stage_mean": 0.0, "score_mean": 0.0}
    lo = {"clear_rate": 0.1, "stage_mean": 9.0, "score_mean": 1e9}
    assert criteria.u_count([hi] * 3, [lo] * 3) == 9
    return "%d examples" % n[0]
