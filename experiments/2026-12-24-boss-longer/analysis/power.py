"""How often luck decides, by simulation (plan.md, "What the rules can see"). Standard library and numpy.

    python analysis/power.py

An agent plays 300 games from 70 to 100 s before the clear. Its true chance to reach the last form is a base plus the gain given, plus the luck of its
one training run: a normal draw with the given spread, which nothing here measures. The base is what was counted once in 300 games: of the starting agent, or of
the run itself at 2M steps."""

import numpy as np

GAMES, TRIES = 300, 400_000
START, AT_2M = {"C-seed1": 62, "LR-seed1": 52}, {"C-seed1": 54, "LR-seed1": 38}
BAR, STOP_AT_MOST = {"C-seed1": 80, "LR-seed1": 70}, 52
GAINS, SPREADS = (0, 6, 10, 15), (0.0, 0.04)


def reached(rng, base, gain, spread):
    """Games of 300 that reach the last form, in many tries."""
    p = base / GAMES + gain / 100 + (rng.normal(0, spread, TRIES) if spread else np.zeros(TRIES))
    return rng.binomial(GAMES, np.clip(p, 0.001, 0.999))


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    for what, base in (("the starting agent", START), ("the run at 2M steps", AT_2M)):
        print("\n| True gain over %s | LR-seed1 is stopped at 4M | LR-seed1 meets its reach bar | C-seed1 meets its | both |\n|---|---|---|---|---|" % what)
        for g in GAINS:
            cells = []
            for s in SPREADS:
                a, b = (reached(rng, base[x], g, s) for x in ("LR-seed1", "C-seed1"))
                stop, one, two = (a <= STOP_AT_MOST).mean(), (a >= BAR["LR-seed1"]).mean(), (b >= BAR["C-seed1"]).mean()
                cells.append((stop, one, two, one * two))
            print("| %d points | %s |" % (g, " | ".join("%.1f%% / %.1f%%" % (100 * x, 100 * y) for x, y in zip(*cells))))
    print("\nEach cell: luck in the games only / with 4 points of luck in training.")
