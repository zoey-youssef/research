"""The look test's marks on made-up lives: a planted cost is mostly found, and rarely one where none was planted."""

import numpy as np

import lives as L

KIND = "planted effect"
WHAT = "the look test mostly names a planted cost of the look, and rarely one where none was planted"


def made_up(halve, games=40, draws=3, seed=0):
    """Lives like the real ones: about three of four ships are lost after some 2 seconds, the others last 14 on average."""
    rng = np.random.default_rng(seed)
    out = {}
    for when in (L.MAIN, L.SECOND):
        for arm, times in (("weak look", 1), ("strong look", halve), ("weak look, fast bullets", 0.8)):
            soon = rng.random((games, draws)) < 0.75
            out["%s: %s" % (when, arm)] = np.minimum(60, np.where(soon, rng.uniform(1.4, 2.8, (games, draws)), 3 + rng.exponential(11, (games, draws)))) * times
    return out


def run(smoke=False):
    tests = 100
    says = {halve: [L.look_test(made_up(halve, seed=s))["B at the boss"] for s in range(tests)] for halve in (0.55, 1.0)}
    found, false = says[0.55].count(L.YES), says[1.0].count(L.YES)
    if found < 80 or false > 10:
        raise AssertionError("planted: %d of %d named; none planted: %d named" % (found, tests, false))
    return "of %d made-up tests with a planted cost of 45%% %d name it; of %d with none %d wrongly do" % (tests, found, tests, false)


if __name__ == "__main__":
    print(run())
