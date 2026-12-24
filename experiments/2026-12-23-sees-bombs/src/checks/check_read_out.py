"""The read-out finds what is there and only that, and agrees with a ridge solved directly."""

import looks
import numpy as np

KIND = "made-up data"
WHAT = "the read-out reads a planted label on unseen groups, stays at chance without one, and its scores equal the ridge's direct solution"


def run(smoke):
    rng = np.random.default_rng(0)
    n = 400
    label, group = np.arange(n) % 4, np.repeat(np.arange(10), n // 10)
    noise = rng.normal(size=(n, 60))
    planted = noise + np.eye(4)[label] @ rng.normal(size=(4, 60)) * 2
    good, chance = (looks.read_out(x @ x.T, label, group).mean() for x in (planted, noise))
    assert good > 0.9 and abs(chance - 0.25) < 0.09, (good, chance)
    x, fit, Y, penalty = planted, np.arange(250), np.eye(4)[label], 0.1
    m = x[fit].mean(0)
    a = (x[fit] - m).T @ (x[fit] - m)
    scale = np.trace(a) / len(fit)
    direct = (x - m) @ np.linalg.solve(a + penalty * scale * np.eye(60), (x[fit] - m).T @ (Y[fit] - Y[fit].mean(0))) + Y[fit].mean(0)
    gap = abs(looks._fit(x @ x.T, Y, fit, [penalty])[0] - direct).max()
    assert gap < 1e-8, gap
    return "%.0f%% right with a label, %.0f%% without; largest gap to the direct solution %.1g" % (100 * good, 100 * chance, gap)
