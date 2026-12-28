"""How often each reading comes out for a given true effect (plan.md, "The odds"): `python odds.py <the stored folder>`.

Every network's 100 test games are drawn from the agent's 100 stored plain games, with the time between lost ships stretched by the true effect. Trainings alike differ by a spread that nobody has measured, so
three are tried. The plain side is as good as the agent here, so the guard never bites; the blind player always loses more. Points at the same places are taken as noisy as points a minute over whole games."""

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "src")]
from retriescopy import marks, setup  # noqa: E402

N = 4000
FPS = {"gunbird": 59.29, "gunhed": 59.82}


def stored(root):
    """{game: [ships, minutes, points] of every stored plain game}."""
    out = {}
    for g, a in setup.GAMES.items():
        rows = []
        for s in setup.PLAIN_SEEDS:
            with open(os.path.join(root, a.plain, "%d.json" % s), encoding="utf-8") as f:
                j = json.load(f)
            add = lambda w: sum(j["terms"][w + p] for p in ("before", "at", "after"))
            rows.append((add("ships_"), add("frames_") / FPS[g] / 60, j["score"]))
        out[g] = np.array(rows, float)
    return out


def odds(games, ships, points, spread, rng):
    """The share of each reading. ``ships``, ``points``: the true retry side over the plain side, per game."""
    seen = {}
    for _ in range(N):
        drawn = {}
        for i, (g, x) in enumerate(games.items()):
            v = {"ships": {}, "points": {}}
            for side in ("retry", "plain"):
                rate = []
                for _ in range(marks.ROUNDS):
                    s, m, p = x[rng.integers(len(x), size=len(x))].sum(0)
                    a, b = np.exp(rng.normal(0, spread, 2))
                    rate.append((s / m * a * (ships[i] if side == "retry" else 1), p / m * b * (points[i] if side == "retry" else 1)))
                v["ships"][side], v["points"][side] = [r[0] for r in rate], [r[1] for r in rate]
            s, m, _ = x[rng.integers(len(x), size=len(x))].sum(0)
            drawn[g] = v, s / m
        for rounds in (1, 2):
            cut = lambda d: {k: r[:rounds] for k, r in d.items()}
            said = marks.reading({g: marks.game(cut(v["ships"]), marks.mean(v["points"]["retry"][:rounds]) / marks.mean(v["points"]["plain"][:rounds]), agent, 1e9, 1e9) for g, (v, agent) in drawn.items()})
            if said != marks.GO_ON:
                break
        seen[said] = seen.get(said, 0) + 1
        seen["stopped after round one"] = seen.get("stopped after round one", 0) + (rounds == 1)
    return {k: v / N for k, v in seen.items()}


def main():
    games, rng = stored(sys.argv[1]), np.random.default_rng(0)
    heads = [marks.IMPROVE, marks.HIDE, marks.NO_USE, marks.UNCLEAR, "stopped after round one"]
    print("| True ships, times plain | True points, times plain | Spread between trainings | " + " | ".join(heads) + " |\n|" + "---|" * (len(heads) + 3))
    for ships, points in (((1.0, 1.0), 1.0), ((0.9, 0.9), 1.0), ((0.85, 0.85), 1.0), ((0.8, 0.8), 1.0), ((0.75, 0.75), 1.0), ((0.7, 0.7), 1.0), ((0.6, 0.6), 1.0), ((0.7, 0.7), 0.9), ((0.7, 0.7), 0.8), ((0.7, 1.0), 1.0), ((1.1, 1.1), 1.0)):
        for spread in (0.03, 0.06, 0.1):
            o = odds(games, ships, (points, points), spread, rng)
            print("| %s | %.1f | %.0f%% | %s |" % (" and ".join("%.2f" % s for s in ships) if len(set(ships)) > 1 else "%.2f in both" % ships[0], points, 100 * spread, " | ".join("%.0f%%" % (100 * o.get(h, 0)) for h in heads)), flush=True)


if __name__ == "__main__":
    main()
