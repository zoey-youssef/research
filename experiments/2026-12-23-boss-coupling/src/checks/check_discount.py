"""Returns from a place equal the direct sum."""

import numpy as np
from hypothesis import given, settings
from hypothesis import strategies as st

from scoring import candidates

KIND = "Hypothesis"
WHAT = "discounted returns from a step equal the direct sum and the recursion"


def run(smoke):
    examples = 100 if smoke else 500

    @settings(max_examples=examples, deadline=None, derandomize=True)
    @given(st.lists(st.floats(-5, 5), min_size=1, max_size=60), st.data(), st.sampled_from([0.5, 0.995, 0.999, 1.0]))
    def direct(reward, data, gamma):
        start = data.draw(st.integers(0, len(reward) - 1))
        got = candidates.discounted(np.array(reward), start, gamma)
        assert abs(got - sum(gamma ** (k - start) * reward[k] for k in range(start, len(reward)))) < 1e-9
        later = candidates.discounted(np.array(reward), start + 1, gamma)
        assert abs(got - (reward[start] + gamma * later)) < 1e-9

    direct()
    return "%d examples" % examples
