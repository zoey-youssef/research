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


def coupled(rng, whole, bomb, both, spread):
    """Shares of the plan's answers (help each other, the losses don't add up, in each other's way):
    both agents on one side, at least 10 points on average, and for help `both` the best of each agent's four."""
    n, w, b, x = (draw(rng, g, spread) for g in (0, whole, bomb, both))
    each = (x - w) - (b - n)
    mean = each.mean(1)
    up, best = (each > 1e-9).all(1) & (mean >= 0.10 - 1e-9), (x > np.maximum(np.maximum(n, w), b) + 1e-9).all(1)
    return [float(v.mean()) for v in (up & best, up & ~best, (each < -1e-9).all(1) & (mean <= -0.10 + 1e-9))]


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    print("| True gain of an arm | works, no luck in training | spread 4 points |\n|---|---|---|")
    for g in (0, 0.05, 0.10, 0.15, 0.20):
        print("| %d points | %.1f%% | %.1f%% |" % (100 * g, *(100 * works(rng, g, s) for s in (0, 0.04))))
    print("\n| True gain of whole, bomb, both | coupling | help / losses don't add up / in the way, no luck | spread 4 points |\n|---|---|---|---|")
    for w, b, x in ((0, 0, 0), (10, 0, 10), (10, 10, 20), (0, 0, 5), (0, 0, 10), (0, 0, 15), (0, 0, 20), (10, 0, 20), (10, 0, 25), (10, 10, 10), (15, 15, 15), (-10, -12, -12), (12, -12, 10), (0, -10, 0), (0, -10, 10), (10, -10, 20)):
        cells = [coupled(rng, w / 100, b / 100, x / 100, s) for s in (0, 0.04)]
        print("| %+d, %+d, %+d | %+d | %s |" % (w, b, x, x - w - b, " | ".join(" / ".join("%.1f%%" % (100 * v) for v in c) for c in cells)))
