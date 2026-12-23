"""The intervals hold the truth about as often as they say, with groups that differ."""

import looks
import numpy as np

KIND = "simulation"
WHAT = "95% intervals over 13 groups cover the true mean in 85% to 99% of made-up samples (few groups make them a little short)"


def run(smoke):
    rng, n, hit = np.random.default_rng(1), 60 if smoke else 400, 0
    group = np.repeat(np.arange(13), 30)
    g = looks.Groups(group, n=2000)
    for _ in range(n):
        x = rng.normal(size=13)[group] + rng.normal(size=len(group))
        _, low, high = g.mean(x)
        hit += low < 0 < high
    assert 0.85 <= hit / n <= 0.99, hit / n
    return "%.0f%% of %d" % (100 * hit / n, n)
