"""The boss slot on health curves that heal."""

import numpy as np
from hypothesis import given, settings
from hypothesis import strategies as st

from scoring import candidates

KIND = "Hypothesis"
WHAT = "the boss slot pays each level of health once, at most 1 a fight, through healing and unknown values"

SHARE = st.one_of(st.floats(-0.2, 1.2), st.just(float("nan")))


def run(smoke):
    examples = 200 if smoke else 1000

    @settings(max_examples=examples, deadline=None, derandomize=True)
    @given(st.lists(SHARE, min_size=1, max_size=40), st.lists(SHARE, min_size=1, max_size=40))
    def pays_once(first, second):
        paid = candidates.boss_paid([float("nan"), *first], [0] + [1] * len(first))
        lows = [min(1, max(0, s)) for s in first if s == s]
        assert (paid >= 0).all() and paid.sum() <= 1 + 1e-12
        assert abs(paid.sum() - (1 - min(lows, default=1))) < 1e-9
        low = 1.0  # a level that was reached before pays nothing again
        for s, p in zip(first, paid[1:]):
            s = min(1, max(0, s)) if s == s else 1.0
            assert abs(p - max(0.0, low - s)) < 1e-12
            low = min(low, s)
        # A second fight pays anew, and what the byte says between fights pays nothing.
        both = candidates.boss_paid([float("nan"), *first, float("nan"), 0.0, *second], [0] + [1] * len(first) + [0, 0] + [1] * len(second))
        assert np.allclose(both[: len(first) + 1], paid) and both[len(first) + 1 : len(first) + 3].sum() == 0
        assert np.allclose(both[len(first) + 3 :], candidates.boss_paid([float("nan"), *second], [0] + [1] * len(second))[1:])

    pays_once()
    return "%d examples" % examples
