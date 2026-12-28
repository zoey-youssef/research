"""Gathers what reading.py and figures.py need out of the runs' folders, which aren't in git: python3 analysis/collect.py <the Mac's games folder of the game> <the copied state folder of the training> <the PC's status.json> <the look stage's results.json> <folder with the games on fresh starts> <folder of the other experiments' files>.
Writes games.csv (every test game), fresh.csv (the 30M networks on other starts), curves.json (the training logs) and facts.json. Only its output is needed afterwards."""

import csv
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
sys.dont_write_bytecode = True
from boss import shared  # noqa: E402

M, P, RUNS = 1_000_000, ("before", "at", "after"), ("four-seed1", "four-seed2")
KEEP = ("lr", "entropy", "explained_variance", "v_loss", "approx_kl", "clipfrac", "grad_norm", "sps", "shot_share", "bomb_share", "rollout_s", "update_s")
FIELDS = ["run", "mark", "seed", "frames", "return", "score", "distance", "ships", "ships_before", "frames_before", "ships_at", "frames_at", "ships_after", "frames_after", "ships_stage1", "frames_stage1", "bombs", "reached_boss", "stages", "kills", "truncated", "with_shot", "decisions"]
OTHERS = [  # the other games' stored agents, each trained alone from nothing: game, name (Gunbird's say how its three pairs were set up), log, test games
    ("gunbird", "Gunbird, as Batsugun", "color-timing/chain/trained/runs/four-seed%d", "power-habit/checkout/runs/2026-12-26-power-habit/games-4", "four-seed%d"),
    ("gunbird", "Gunbird, 2 frames", "color-timing/chain/trained/runs/two-seed%d", "color-timing/checkout/runs/2026-12-25-color-timing/games", "two-seed%d"),
    ("gunbird", "Gunbird, stronger shots", "power-habit/chain/trained/runs/levels4-seed%d", "power-habit/checkout/runs/2026-12-26-power-habit/games-4", "levels4-seed%d"),
    ("gunhed", "Gunhed", "gunhed-longer/chain/trained/runs/four-seed%d", "gunhed-color/checkout/runs/2026-12-26-gunhed-color/games-4", "four-seed%d"),
    ("gunhed", "Gunhed", "gunhed-longer/chain/trained/runs/four-seed%d", "gunhed-longer/checkout/runs/2026-12-27-gunhed-longer/games-4", "four-seed%d"),
]


def rows(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def read(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def row(run, mark, g):
    t = g["terms"]
    n = lambda k: t.get(k, 0)  # noqa: E731
    return {"run": run, "mark": mark, "seed": g["seed"], "frames": sum(n("frames_" + p) for p in P), "return": round(g["return"], 3), "score": g["score"], "distance": g["distance"], "ships": sum(n("ships_" + p) for p in P),
            **{k + p: n(k + p) for p in (*P, "stage1") for k in ("ships_", "frames_")}, "bombs": n("bombs_used"), "reached_boss": int(n("bosses_reached") > 0), "stages": g["stage"], "kills": n("kills"), "truncated": int(g["truncated"]), "with_shot": g["with_shot"], "decisions": g["decisions"]}


def table(path, found):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(found)


def side(log, tests, mark):
    """A log's part of 1M frames on either side of a mark, or of the last 2M where it ends there, as [ships, frames] a line; and the test games', a game."""
    at, end = mark * M, log[-1]["frames"]
    span = (at - M, at + M) if end > at + 0.9 * M else (at - 2 * M, at)
    lines = [[sum(r["counted"].get(k + p, 0) for p in P) for k in ("ships_", "frames_")] for r in log if span[0] < r["frames"] <= span[1]]
    return {"log": lines, "tests": [[sum(g["terms"].get(k + p, 0) for p in P) for k in ("ships_", "frames_")] for g in tests], "reached": sum(g["terms"].get("frames_at", 0) > 0 or g["terms"].get("bosses_reached", 0) > 0 for g in tests), "clears": sum(g["terms"].get("stage", g["terms"].get("clears", 0)) > 0 for g in tests)}


def main(games, trained, status, look, fresh, others):
    found, beside = [], []
    for run in RUNS:
        log = rows(os.path.join(trained, "runs", run, "feed.jsonl"))
        for mark in (10, 20, 30, 40):
            tests = [read(os.path.join(games, "games", "%s-%dM" % (run, mark), "%d.json" % s)) for s in range(1000, 1100)]
            found += [row(run, "%dM" % mark, g) for g in tests]
            beside.append({"game": "batsugunsp", "agent": "Batsugun " + run[-1], "mark": mark, **side(log, tests, mark)})
    table(os.path.join(HERE, "games.csv"), found)
    table(os.path.join(HERE, "fresh.csv"), [row("four-seed%d" % k, "30M", read(os.path.join(fresh, "%d-30M" % k, "%d.json" % s))) for k in (1, 2) for s in range(1100, 1200)])
    for game, name, log, folder, run in OTHERS:
        for k in (1, 2):
            lines = rows(os.path.join(others, log % k, "feed.jsonl"))
            for mark in (10, 20, 30, 40, 60, 80):
                tests = [read(p) for p in glob.glob(os.path.join(others, folder, "games", "%s-%dM" % (run % k, mark), "*.json"))]
                tests = sorted((g for g in tests if 1000 <= g["seed"] < 1100), key=lambda g: g["seed"])
                if len(tests) == 100:
                    beside.append({"game": game, "agent": "%s %d" % (name, k), "mark": mark, **side(lines, tests, mark)})
    curves = {}
    for run in RUNS:
        log = rows(os.path.join(trained, "runs", run, "feed.jsonl"))
        curves[run] = {"lines": [{"frames": r["frames"], **{k: r[k] for k in KEEP}, "ships": sum(r["counted"].get("ships_" + p, 0) for p in P), "played": sum(r["counted"].get("frames_" + p, 0) for p in P), "games": r["games"]["games"], "return": r["games"]["return"], "score": r["games"]["score"],
                                  "stages": r["counted"]["stage"], "kills": r["counted"]["kills"], "reached": r["counted"]["bosses_reached"], "bombs": r["counted"]["bombs_used"]} for r in log],
                       "stretches": shared.stretches(shared.progress.of_game(log, "batsugunsp"), shared.FPS["batsugunsp"])}
    for name, x in (("curves.json", curves), ("facts.json", {"status": read(status), "look": read(look), "read": {m: read(os.path.join(games, "read", "four-%s.json" % m)) for m in ("10M", "20M", "30M", "40M")}, "beside": beside})):
        with open(os.path.join(HERE, name), "w", encoding="utf-8") as f:
            json.dump(x, f, separators=(",", ":"), sort_keys=True)
            f.write("\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
