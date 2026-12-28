"""The running scale doesn't look ahead."""

import numpy as np

import terms

KIND = "property"
WHAT = "the running scale of a step stays the same when later steps change, is a plain median of the steps before its last renewal, and moves when the play scores more"


def scales(points):
    s = terms.Scale()
    return np.array([s.at(p) for p in points])


def run(smoke):
    rng = np.random.default_rng(0)
    a = rng.integers(1, 1000, 12_000) * 10
    b = a.copy()
    b[3000:] *= 50
    sa, sb = scales(a), scales(b)
    assert np.array_equal(sa[:3000], sb[:3000]) and sb[-1] > 2 * sa[-1]
    assert np.array_equal(sa[: terms.WARM], a[: terms.WARM])
    assert sa[terms.WARM] == np.median(a[: terms.WARM]) and sa[2500] == np.median(a[:2000])
    assert np.array_equal(scales([0, 0, 50, 0]), [1.0, 1.0, 50.0, 1.0])
    return "12,000 steps"
