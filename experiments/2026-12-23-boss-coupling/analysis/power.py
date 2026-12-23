"""How often the plan's rules give each answer, by simulation (plan.md, "What the rules can see"). Standard library and numpy.

    python analysis/power.py

An agent plays 300 games from 70 to 100 s before the clear. Its true chance to reach the last form is 19% (measured for the starting agents)
plus the gains given, plus the luck of its one training run: a normal draw with the given spread, which nothing here measures."""

import numpy as np

GAMES, BASE, TRIES = 300, 0.19, 200_000


def draw(rng, gain, spread):
    p = np.clip(BASE + gain + rng.normal(0, spread, (TRIES, 2)) if spread else np.full((TRIES, 2), BASE + gain), 0.005, 0.995)
    return rng.binomial(GAMES, p) / GAMES


def works(rng, gain, spread):
    """Both agents at least 6 points above their starting agent and their stored run; the late kills are left out."""
    start, stored, run = draw(rng, 0, 0), draw(rng, 0, spread), draw(rng, gain, spread)
    return float((run - np.maximum(start, stored) >= 0.06 - 1e-9).all(1).mean())


def coupled(rng, whole, bomb, extra, spread):
    """(the changes help each other, they get in each other's way): both agents on one side, and at least 10 points on average."""
    n, w, b, both = (draw(rng, g, spread) for g in (0, whole, bomb, whole + bomb + extra))
    each = (both - w) - (b - n)
    mean = each.mean(1)
    return float(((each > 0).all(1) & (mean >= 0.10 - 1e-9)).mean()), float(((each < 0).all(1) & (mean <= -0.10 + 1e-9)).mean())


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    print("| True gain of an arm | works, no luck in training | spread 4 points |\n|---|---|---|")
    for g in (0, 0.05, 0.10, 0.15, 0.20):
        print("| %d points | %.1f%% | %.1f%% |" % (100 * g, *(100 * works(rng, g, s) for s in (0, 0.04))))
    print("\n| Whole alone, bomb alone, extra when together | help each other / in the way, no luck | spread 4 points |\n|---|---|---|")
    for w, b, x in ((0, 0, 0), (0.1, 0, 0), (0.1, 0.1, 0), (0, 0, 0.05), (0, 0, 0.10), (0, 0, 0.15), (0, 0, 0.20), (0.1, 0, 0.1), (0.1, 0, 0.15), (0.1, 0.1, -0.1), (0.15, 0.15, -0.15)):
        cells = [coupled(rng, w, b, x, s) for s in (0, 0.04)]
        print("| +%d, +%d, %+d | %.1f%% / %.1f%% | %.1f%% / %.1f%% |" % (*(round(100 * v) for v in (w, b, x)), *(100 * v for c in cells for v in c)))
