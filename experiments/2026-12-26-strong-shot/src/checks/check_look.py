"""The look test's marks on made-up lives: a planted cost is found, and none where none was planted."""

import numpy as np

import lives as L

KIND = "planted effect"
WHAT = "the look test names a planted cost of the look, and says it doesn't cost much where none was planted"


def made_up(halve, games=40, draws=3, seed=0):
    rng = np.random.default_rng(seed)
    out = {}
    for when in (L.MAIN, L.SECOND):
        base = 15 * np.exp(0.4 * rng.normal(size=(games, 1)))
        for arm, times in (("weak look", 1), ("strong look", halve), ("weak look, fast bullets", 0.6)):
            out["%s: %s" % (when, arm)] = np.minimum(60, base * np.exp(0.5 * rng.normal(size=(games, draws))) * times)
    return out


def run(smoke=False):
    says = {halve: [L.look_test(made_up(halve, seed=s))["B at the boss"] for s in range(20)] for halve in (0.55, 1.0)}
    found, false, no = says[0.55].count(L.YES), says[1.0].count(L.YES), says[1.0].count(L.NO)
    if found < 19 or false > 1 or no < 15:
        raise AssertionError("planted: %s; none planted: %s" % (says[0.55], says[1.0]))
    return "of 20 made-up tests with a planted cost of 45%% %d name it; of 20 with none %d say no and %d wrongly yes" % (found, no, false)


if __name__ == "__main__":
    print(run())
