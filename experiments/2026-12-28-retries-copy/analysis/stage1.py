"""What 0.8 times the ships over whole games asks of Gunbird's stage 1 (plan.md, "What the marks can show"): `python stage1.py`. Three ships, a constant loss rate in stage 1 and another after it."""

import numpy as np

RATE1, RATE2, MINUTES1 = 1.32, 4.8, 2.9
"""Plain play's ships a minute in stage 1 and in stage 2 (retry search, 2026-12-27), and the minutes with a ship in play that stage 1 takes (58 in 20 games with retries that all pass it)."""


def play(times, rng, n=400_000):
    """(ships a minute over whole games, the share past stage 1). ``times``: stage 1's losses over plain play's."""
    lost = np.cumsum(rng.exponential(1 / (RATE1 * times), (n, 3)), 1)
    in1 = (lost < MINUTES1).sum(1)
    after = rng.gamma(np.maximum(3 - in1, 1e-9), 1 / RATE2)
    minutes = np.where(in1 == 3, lost[:, 2], MINUTES1 + after)
    return 3 * n / minutes.sum(), (in1 < 3).mean()


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    base, past = play(1.0, rng)
    print("plain: %.2f ships a minute, %.0f%% past stage 1 (stored: 1.44, 27%%)" % (base, 100 * past))
    for t in (0.9, 0.8, 0.7, 0.65, 0.6, 0.5):
        r, past = play(t, rng)
        print("stage 1 losses times %.2f: whole games times %.2f, %.0f%% past stage 1" % (t, r / base, 100 * past))
