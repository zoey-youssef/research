"""The odds in plan.md: how often each reading comes up, by the spread between agents trained alike and by the true effect. Standard library only; the same numbers at every run.

The stored pair is two agents as well: nobody knows its true level better than they tell, so that luck is drawn too. `python3 odds.py` prints both designs' tables."""

import random

DRAWS = 40_000
SPREADS = (0.055, 0.114, 0.14, 0.166)
GAINS = (0.0, 0.08, 0.15, 0.20, 0.25, 0.40)


def each_most(xs, mark):
    return max(xs) <= mark


def each_least(xs, mark):
    return min(xs) >= mark


def mean_most(xs, mark):
    return sum(xs) / len(xs) <= mark


def mean_least(xs, mark):
    return sum(xs) / len(xs) >= mark


DESIGNS = {
    "two agents to 40M frames, each against the marks": dict(level=1.2013, agents=2, helps=(each_most, 1.02), not_worth=(each_least, 1.09), stop=None),
    "four agents to 20M frames, their mean against the marks": dict(level=1.4518, agents=4, helps=(mean_most, 1.18), not_worth=(mean_least, 1.34), stop=(mean_least, 1.40)),
}
"""``stop``: read on the first two agents at the same frames, before the other two train."""


def odds(level, agents, helps, not_worth, stop, spread, gain, seed=1):
    """{"helps", "not worth it", "unclear", "stopped after the first two", "at most 0.85"}: shares of the draws. A run that stops can't help any more."""
    r, n = random.Random(seed), dict.fromkeys(("helps", "not worth it", "unclear", "stopped", "beats"), 0)
    for _ in range(DRAWS):
        true = level * (1 + r.gauss(0, spread / 2**0.5)) * (1 - gain)
        xs = [true * (1 + r.gauss(0, spread)) for _ in range(agents)]
        if stop and stop[0](xs[:2], stop[1]):
            n["stopped"] += 1
            continue
        n["helps" if helps[0](xs, helps[1]) else "not worth it" if not_worth[0](xs, not_worth[1]) else "unclear"] += 1
        n["beats"] += helps[0](xs, 0.85)
    return {k: v / DRAWS for k, v in n.items()}


if __name__ == "__main__":
    for name, d in DESIGNS.items():
        print("%s\n  true gain: helps / not worth it / unclear / stopped (better than the ship that never moves), in 100 runs" % name)
        for gain in GAINS:
            print("  %3.0f%%  " % (100 * gain) + "   ".join("%.1f%%: %.0f / %.0f / %.0f / %.0f (%.0f)" % (100 * s, *(100 * v for v in odds(spread=s, gain=gain, **d).values())) for s in SPREADS))
