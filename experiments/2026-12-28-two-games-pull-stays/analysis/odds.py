"""The odds in plan.md: how often each reading comes out if the agents are truly like this. Standard library only: python3 analysis/odds.py.

One agent's ships lost a minute are its true level times a normal draw around 1 (the spread). The games in which it reaches or passes the mini-boss are 100 draws, apart from the ships: luck in the games only, not
between agents, since eight stored numbers can't give that one."""

import random

N = 100_000
STORED = {"gunhed": ((1.47, 1.92), (1.51, 1.29)), "gunbird": ((1.66, 2.18), (1.69, 1.78))}
"""The stored pair, whose pull ended: ships lost a minute at 10M and 20M frames of the game."""
TEACHERS = {"gunhed": (.93, 1.01), "gunbird": (1.32, 1.33)}
HELD = {"gunhed": 1.035, "gunbird": 1.57}
"""The stored pair at 5M, while it was taught."""
REACH = {"holds": (45, 45), "half": (27, 24), "as before": (10, 3)}
"""Of 100 games, those that reach Gunhed's first mini-boss at 10M and 20M: as at 5M (46 and 43), half-way, and as in the stored run (20 and 0; 5 and 0)."""
SPREADS = (.114, .14, .166)
"""From the four pairs at 20M, all eight, and the four at 10M."""


def lower(a, b):
    return sum(a) <= .85 * sum(b) and max(a) < min(b)


def main():
    for spread in SPREADS:
        rng = random.Random(5)
        pair = lambda: (rng.gauss(1, spread), rng.gauss(1, spread))  # noqa: B023, E731
        games = lambda share: sum(rng.random() < share / 100 for _ in range(100))  # noqa: B023, E731
        luck = [(pair(), pair()) for _ in range(N)]
        odds = lambda hit: round(100 * sum(map(hit, luck)) / N, 1)  # noqa: B023, E731
        print("spread %.3f" % spread)
        for game, marks in STORED.items():
            for mark, stored in zip(("10M", "20M"), marks):
                now = sum(stored) / 2
                print("  %s %s lower:" % (game, mark), {n: odds(lambda z: lower([t * x for x in z[0]], stored)) for n, t in (("holds", HELD[game]), ("half", (HELD[game] + now) / 2), ("as before", now))})  # noqa: B023
        for name, part in (("holds", 0), ("half", .5), ("as before", 1)):
            level = [HELD["gunhed"] + part * (sum(s) / 2 - HELD["gunhed"]) for s in STORED["gunhed"]]
            for same in (True, False):
                count = {}
                for z in luck[:20_000]:
                    said = []
                    for k in (0, 1):
                        low = lower([level[k] * x for x in z[0 if same else k]], STORED["gunhed"][k])
                        far = [games(REACH[name][k]) >= 30 for _ in "12"]
                        said.append("held" if low and all(far) else "lost" if not low and not any(far) else "?")
                    read = {("held", "held"): "stays away", ("held", "lost"): "comes later", ("lost", "lost"): "comes anyway"}.get(tuple(said), "not readable")
                    for key in (read, "10M " + said[0]):
                        count[key] = count.get(key, 0) + 1
                print("  gunhed, %s, %s luck at both marks:" % (name, "the same" if same else "new"), {k: round(v / 200, 1) for k, v in sorted(count.items())})
        for level in (1.45, 1.35):
            print("  no effect, true level %.2f, ships alone:" % level, odds(lambda z: lower([level * x for x in z[0]], (1.47, 1.92))), "at 10M,", odds(lambda z: all(lower([level * x for x in z[0]], s) for s in STORED["gunhed"])), "at both")  # noqa: B023
        for game, stored in TEACHERS.items():
            mean = sum(stored) / 2
            print("  %s against the teachers, better:" % game, {r: odds(lambda z: lower([r * mean * x for x in z[0]], stored)) for r in (1, .85, .8, .75)}, "worse at 1.2:", odds(lambda z: lower(stored, [1.2 * mean * x for x in z[0]])))  # noqa: B023
        print("  gunhed 20% fewer ships and past the mini-boss:", {p: round(sum(lower([.8 * .97 * x for x in z[0]], TEACHERS["gunhed"]) and games(p) >= 10 and games(p) >= 10 for z in luck[:20_000]) / 200, 1) for p in (3, 10, 15)})
        print("  early stop:", {t: odds(lambda z: min(z[0]) * t >= 1.35) for t in (1.035, 1.2, 1.55)})  # noqa: B023
    print("both agents reach the mini-boss in 30 games or more:", {p: round(sum(games(p) >= 30 and games(p) >= 30 for _ in range(20_000)) / 200, 1) for p in (45, 35, 27, 20, 10)})


if __name__ == "__main__":
    main()
