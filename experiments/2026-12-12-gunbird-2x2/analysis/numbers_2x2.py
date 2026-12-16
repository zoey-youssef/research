"""Numbers for results.md's Reading, all made after the runs: the plan fixed none of them, and its
rule doesn't use them. Reads results.json and games.csv beside plan.md. Standard library and numpy."""

from __future__ import annotations

import csv
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "src"))
import rule  # noqa: E402

SEEDS, BOOT_N, BOOT_SEED = (1, 2, 3), 10_000, 0
BOSS_CLOCK, SPREAD = 2324, 4
"""The latest clock at which the baselines' first boss enters, and the frames two games may differ
by (one agent step, src/baselines.py's bar)."""


def load():
    with open(os.path.join(HERE, "results.json"), encoding="utf-8") as f:
        res = json.load(f)
    finals = {"%s-seed%d" % (c, s): [] for c in rule.CELLS for s in SEEDS}
    with open(os.path.join(HERE, "games.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["evaluation"] == "final":
                finals[r["player"]].append(r)
    return res, finals


def check(res, finals):
    """The csv must give the rule's own numbers again."""
    for run, rows in finals.items():
        assert len(rows) == 100, (run, len(rows))
        assert abs(np.mean([float(r["distance"]) for r in rows]) - res["metrics"][run + ".distance_mean"]["value"]) < 0.01, run
    runs = {c: [{k: res["metrics"]["%s-seed%d.%s" % (c, s, k)]["value"] for k in ("distance_mean", "past_stage1_rate", "score_mean")} for s in SEEDS] for c in rule.CELLS}
    again = rule.choices({c: [r["distance_mean"] for r in rs] for c, rs in runs.items()})
    for k, (won, of, reading) in again.items():
        assert res["rule"]["choices"][k] == {"wins": won, "of": of, "reading": reading}, k
    out = rule.outcome(runs, res["rule"]["random_high"])
    assert all(res["rule"][k] == v for k, v in out.items()), out
    return runs


def ships(finals):
    """Per run: (mean clock of ships 1 to 3, the share of games in which ships 1 to 3 reach the boss)."""
    out = {}
    for run, rows in finals.items():
        clock = np.array([[float(r["ship%d" % k]) for k in SEEDS] for r in rows])
        left = np.array([int(r["ships_at_first_boss"] or 0) for r in rows])
        out[run] = clock.mean(0), [float(np.mean(left >= n)) for n in (3, 2, 1)]
    return out


def ships_at_boss(finals):
    """{cell: {"mean", "median", "seeds" (each run's mean), "games" (how many reach the first boss with
    0, 1, 2 and 3 ships), "without_best" (the mean of the two runs left without the cell's best),
    "medians" (each run's)}}: the ships a game has left, the one in play included, as the first boss enters."""
    out = {}
    for c in rule.CELLS:
        runs = [np.array([int(g["ships_at_first_boss"] or 0) for g in finals["%s-seed%d" % (c, s)]]) for s in SEEDS]
        seeds, every = [float(r.mean()) for r in runs], np.concatenate(runs)
        out[c] = {"mean": float(every.mean()), "median": float(np.median(every)), "seeds": seeds, "games": [int(np.sum(every == n)) for n in range(4)], "without_best": (sum(seeds) - max(seeds)) / 2, "medians": [float(np.median(r)) for r in runs]}
    return out


def everyone():
    """Every evaluated game of games.csv, baselines included."""
    with open(os.path.join(HERE, "games.csv"), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def clocks(g):
    return [int(x) for k in ("ship1", "ship2", "ship3", "extra_ships") for x in g[k].split()]


def late_bosses(games):
    """The games whose boss entered late: no stage was cleared, so a ship's clock past the usual
    entrance shows it (in the raw files the same 21 games have a late boss clock)."""
    assert not any(int(g["stages_cleared"]) for g in games)
    return [g for g in games if int(g["bosses"]) and max(clocks(g)) > BOSS_CLOCK + SPREAD]


def capped(finals):
    """Each run's distance_mean with every ship's clock held to the usual entrance."""
    return {run: float(np.mean([np.mean(np.minimum(clocks(g), BOSS_CLOCK)) for g in rows])) for run, rows in finals.items()}


def replayed(finals):
    """The rule on resampled final games (each run's 100 drawn again, with replacement): how often
    each choice gets each reading, each cell is best, and the outcome is each. The luck of the
    games only, not of training."""
    rng = np.random.default_rng(BOOT_SEED)
    boot = {}
    for run, rows in finals.items():
        x = np.array([float(r["distance"]) for r in rows])
        boot[run] = x[rng.integers(0, len(x), (BOOT_N, len(x)))].mean(1)
    tally = {}
    for i in range(BOOT_N):
        d = {c: [boot["%s-seed%d" % (c, s)][i] for s in SEEDS] for c in rule.CELLS}
        for k, (_, _, reading) in rule.choices(d).items():
            tally[k, reading] = tally.get((k, reading), 0) + 1
        a, b = sorted(rule.CELLS, key=lambda c: -rule.mean(d[c]))[:2]
        won = rule.wins(d[a], d[b])
        for key in (("best", a), ("outcome", "winner" if won >= 8 else "close")):
            tally[key] = tally.get(key, 0) + 1
    return {k: v / BOOT_N for k, v in sorted(tally.items())}


if __name__ == "__main__":
    res, finals = load()
    runs = check(res, finals)
    print(json.dumps(res["rule"], indent=1))
    for run, (clock, share) in ships(finals).items():
        print("%-17s distance %.1f  ships %s  reach the boss %s  score %.0f" % (run, res["metrics"][run + ".distance_mean"]["value"], clock.round(), share, res["metrics"][run + ".score_mean"]["value"]))
    for c, v in ships_at_boss(finals).items():
        print("ships at the boss: %-11s %s" % (c, v))
    for c in rule.CELLS:
        v = [r["distance_mean"] for r in runs[c]]
        print("%-11s mean %.1f  sd over seeds %.1f  score %.0f" % (c, np.mean(v), np.std(v, ddof=1), np.mean([r["score_mean"] for r in runs[c]])))
    for k, v in replayed(finals).items():
        print(*k, v)
    for g in late_bosses(everyone()):
        print("late boss:", g["player"], g["step"], g["evaluation"], g["seed"], max(clocks(g)))
