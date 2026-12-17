"""Gathers what results.md needs from the 25M run's folder: the files beside this one, none copied by hand.

    python3 extend/collect.py <the extend-25M folder> <the replay's bossfight.json>

Checks first, and writes nothing if one fails: every evaluation has all its games, played by that step's snapshot;
summary.json is what the stored games give; the replay has the same games. Then writes summary.json and
bossfight.json as they are, games.csv (every game of the evaluations after 10M, and the 10M final games,
in ../games.csv's columns) and run.json (minutes, late bosses, worker deaths, the last update). The boss replay
checks itself that every game ends as stored. Standard library only."""

import csv
import json
import math
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RUN, BOSS_CLOCK = "lstm-kick-seed3", 2328
"""A boss that enters after this is late, as in extend.py."""
MAC_10M = (255.83666666666667, 6.724644350343615)
"""Steps a ship at 10M and its standard error, from the replay on the Mac before the run started."""


def read(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def lines(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def close(a, b):
    return a == b or (a is not None and b is not None and math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-9))


def main(folder, replay):
    rd, summary, boss = os.path.join(folder, "state", "runs", RUN), read(os.path.join(folder, "summary.json")), read(replay)
    with open(os.path.join(HERE, "..", "games.csv"), encoding="utf-8", newline="") as f:
        known = list(csv.DictReader(f))
    rows, late = [], []
    for s in summary:
        step, kind = s["snapshot"], s["kind"]
        d, sid = os.path.join(rd, "evals", "%d-%s" % (step, kind)), read(os.path.join(rd, "snapshots", "%d.json" % step))["snapshot_id"]
        games = [read(os.path.join(d, f)) for f in sorted(os.listdir(d), key=lambda f: int(f.split(".")[0]))]
        want = list(range(1000, 1100 if kind == "final" else 1010))
        assert [g["seed"] for g in games] == want and all(g["snapshot_id"] == sid for g in games), (step, "games")
        first = [next((b for b in g["bosses"] if b["stage"] == 0), None) for g in games]
        assert s["games"] == len(games) and s["cleared_stage1"] == sum(g["stage"] >= 1 for g in games), step
        for k in ("distance", "score"):
            assert close(s[k]["mean"], sum(g[k] for g in games) / len(games)), (step, k)
        there = [b["ships_left"] for b in first if b]
        assert close(s["ships_left_at_boss"], sum(there) / len(there)), step
        # No test of extend.py has a late boss, so they are counted again here.
        mine = [{"step": step, "seed": g["seed"], "clock": b["clock"], "ships": g["ships"]} for g, b in zip(games, first) if b and b["clock"] > BOSS_CLOCK]
        assert len(mine) == s["late_boss"], (step, "late bosses", mine)
        late += mine
        made = [[RUN, step, kind, g["seed"], round(g["distance"], 2), *g["ships"][:3], " ".join(str(x) for x in g["ships"][3:]), len(g["bosses"]), g["bosses"][0]["ships_left"] if g["bosses"] else "", g["score"], g["stage"], g["frames"], g["length"], g["lives_lost"]] for g in games]
        if step <= 10_000_000:  # the 2x2's own games: the same as it recorded
            assert [[str(x) for x in r] for r in made] == [list(g.values()) for g in known if (g["player"], g["step"], g["evaluation"]) == (RUN, str(step), kind)], (step, "differs from ../games.csv")
        if step >= 10_000_000:
            rows += made
        if kind == "final":
            replayed = boss["games"][str(step)]
            assert [g["seed"] for g in replayed] == want, (step, "replay")
            assert all(len(r["ships_at_boss"]) == (b["ships_left"] if b else 0) + len(g["ships"][3:]) or g["stage"] for r, g, b in zip(replayed, games, first)), (step, "ships at the boss")
    assert boss["run"] == RUN and set(boss["games"]) == {str(s["snapshot"]) for s in summary if s["kind"] == "final"}
    got = boss["steps_a_ship"]["10000000"]
    assert abs(got["mean"] - MAC_10M[0]) < 1e-9 and abs(got["se"] - MAC_10M[1]) < 1e-9, ("10M isn't the Mac's replay", got)
    other = [e for d in os.listdir(os.path.join(rd, "evals")) if d.endswith(("-clip", "-record")) for f in os.listdir(os.path.join(rd, "evals", d)) if f.endswith(".json") for e in [read(os.path.join(rd, "evals", d, f))]]
    starts = {}
    for x in lines(os.path.join(folder, "invocations.jsonl")):
        starts.setdefault(x["id"], [x["start"], 0])[1] = x["end"]
    curve = lines(os.path.join(rd, "curve.jsonl"))
    info = {
        "minutes": sum(b - a for a, b in starts.values()) / 60, "starts": len(starts), "late": late,
        "recorded_games": len(other), "recorded_cleared": sum(g["stage"] >= 1 for g in other),
        "worker_deaths": [{k: x[k] for k in ("time", "exit_code", "task", "try")} for x in lines(os.path.join(folder, "state", "evaluator", "deaths.jsonl"))],
        "end": {k: curve[-1][k] for k in ("iteration", "global_step", "lr", "entropy", "explained_variance")},
    }
    for a, b in ((os.path.join(folder, "summary.json"), "summary.json"), (replay, "bossfight.json")):
        shutil.copyfile(a, os.path.join(HERE, b))
    with open(os.path.join(HERE, "games.csv"), "w", encoding="utf-8", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows([list(known[0]), *rows])
    with open(os.path.join(HERE, "run.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(info, f, indent=1)
        f.write("\n")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
