"""The odds in plan.md: how often each reading comes out if the agents are truly like this. Standard library only: python3 odds.py.

An agent's ships lost a minute are its true level times its own draw around 1 (the spread), which stays with it, times each network's swing and the luck of 100 games. The early stop looks at the same agents in training,
with a wobble of its own at every look."""

import random

N, SHARE = 40_000, 1.2
KEPT = {"gunhed": (1.035, 45), "gunbird": (1.37, 18)}
"""Ships lost a minute, and of 100 games those that get far enough, with the pull kept."""
LOST = {"gunhed": (1.50, 6), "gunbird": (1.80, 0)}
"""The same after the pull had ended."""
NEED = {"gunhed": 30, "gunbird": 8}
MOVES = {"gunhed": 8, "gunbird": 4}
"""Assumed: how far an agent's own count of such games moves beyond luck, of 100."""
SWING, LUCK, WOBBLE = .045, .033, .05
STOP, LOOKS = 1.25, 3
READINGS = ("stays", "stays in Gunhed only", "goes", "unclear")


def far(rng, game, true):
    p = min(1, max(0, (true + rng.gauss(0, MOVES[game])) / 100))
    return rng.gauss(100 * p, 100 * (p * (1 - p) / 200) ** .5)


def ships(rng, level):
    return sum(level * rng.gauss(1, SWING) * rng.gauss(1, LUCK) for _ in "12") / 2


def game(rng, g, part, spread, better=1.0):
    """(the game's reading, whether letting go is better, the levels of the agents that were let go)"""
    (k, kt), (gone, gt) = KEPT[g], LOST[g]
    levels = [better * (k + part * (gone - k)) * rng.gauss(1, spread) for _ in "12"]
    kept, let = [ships(rng, k * rng.gauss(1, spread)) for _ in "12"], [ships(rng, x) for x in levels]
    there = [far(rng, g, kt + part * (gt - kt)) >= NEED[g] for _ in "12"]
    less = sum(let) < SHARE * sum(kept)
    return "stays" if less and all(there) else "goes" if not less and not any(there) else "unclear", sum(let) <= .85 * sum(kept) and max(let) < min(kept), levels


def stops(rng, levels):
    """The look at which the early stop fires, 1 to `LOOKS`, or 0."""
    return next((n for n in range(1, LOOKS + 1) if min(x * rng.gauss(1, WOBBLE) for x in levels) >= STOP), 0)


def whole(hed, bird, stopped):
    if "goes" in (hed, bird):
        return "goes"
    if hed != "stays" or stopped:
        return "unclear"
    return "stays" if bird == "stays" else "stays in Gunhed only"


def main():
    for spread in (.07, .11, .14, .17):
        rng = random.Random(5)
        print("spread", spread)
        for name, hed, bird in (("nothing lost", 0, 0), ("a quarter", .25, .25), ("half", .5, .5), ("as before", 1, 1), ("only Gunbird, half", 0, .5), ("only Gunbird, all", 0, 1), ("only Gunhed, half", .5, 0), ("only Gunhed, all", 1, 0)):
            count, fired = dict.fromkeys(READINGS, 0), 0
            for _ in range(N):
                a, _, levels = game(rng, "gunhed", hed, spread)
                stop = stops(rng, levels)
                count[whole(a, game(rng, "gunbird", bird, spread)[0], stop)] += 1
                fired += stop > 0
            print("  %-20s" % name, {k: round(100 * v / N) for k, v in count.items()}, "stopped", round(100 * fired / N, 1))
        print("  better, truly by 0/15/25%:", {g: [round(100 * sum(game(rng, g, 0, spread, b)[1] for _ in range(N)) / N) for b in (1, .85, .75)] for g in KEPT})


if __name__ == "__main__":
    main()
