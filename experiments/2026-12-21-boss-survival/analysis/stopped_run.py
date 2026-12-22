"""Writes results.json and the tables of results.md for the run that was stopped after two of six pairs.

    <the experiment's venv>/bin/python -I -B -X utf8 analysis/stopped_run.py <copy of the run's state folder>

The stopped run never reached its own results writer (`src/main.py`, `write_b`), which needs finished runs. This reads
the same files with the same measures (`src/boss/measures.py`). The copy holds status.json, env.json (the machine's Python,
packages and card, noted when the files were copied) and runs/<run>/ with curve.jsonl, episodes.jsonl, snapshots/*.json
and games/. Tables go between the `<!-- table: ... -->` marks of results.md; the text around them is written by hand."""

import glob
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
EXP = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(EXP, "src"), os.path.join(EXP, "..", "..", "lib")]

from boss import measures, settings  # noqa: E402

RAN = "196685a6"
"""The commit the runs trained at."""
RUNS = [(arm, pair) for pair in (1, 2) for arm in settings.ARMS]
STEPS = (5_000_000, 10_000_000)
SPANS = ((0, 0.5), (0.5, 0.75), (0.75, 1), (1, 1.5), (1.5, 2), (2, 5), (5, 8), (8, 10.1))
NAMES = {"starts": "`starts`", "starts+hold": "`starts+hold`"}


def read(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def lines(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f]


def git(*a):
    return subprocess.run(["git", "-C", EXP, *a], check=True, capture_output=True, text=True).stdout.strip()


def load(folder):
    out = {}
    for arm, pair in RUNS:
        rd = os.path.join(folder, "runs", settings.run_name(arm, pair))
        games = {}
        for nominal in STEPS:
            side = os.path.join(rd, "snapshots", "%d.json" % nominal)
            if not os.path.exists(side):
                continue
            sid = read(side)["snapshot_id"]
            got = [read(p) for p in sorted(glob.glob(os.path.join(rd, "games", "%d-final" % nominal, "*.json")))]
            got = [g for g in got if g.get("snapshot_id") == sid and "failed" not in g]
            if len(got) != len(settings.FULL.final_seeds):
                raise SystemExit("%s at %d: %d games, not %d" % (rd, nominal, len(got), len(settings.FULL.final_seeds)))
            games[nominal] = got
        curve = lines(os.path.join(rd, "curve.jsonl"))
        held = [read(p) for p in sorted(glob.glob(os.path.join(rd, "games", "%d-held" % STEPS[-1], "*.json")))]
        if held and (len(held) != len(settings.games_of(settings.FULL, "held")) or any(g.get("snapshot_id") != sid or "failed" in g for g in held)):
            raise SystemExit("%s: the held-out games aren't all there, or are another snapshot's" % rd)
        out[arm, pair] = {"held": held, "games": games, "curve": curve, "episodes": lines(os.path.join(rd, "episodes.jsonl")), "done": os.path.exists(os.path.join(rd, "done.json"))}
    return out


def table(head, rows):
    return ["| %s |" % " | ".join(head), "|---" * len(head) + "|"] + ["| %s |" % " | ".join(map(str, r)) for r in rows]


def full_games(runs):
    rows, metrics = [], {}
    for (arm, pair), r in runs.items():
        for nominal, games in r["games"].items():
            m, name = measures.of_run(games), "%s@%d" % (settings.run_name(arm, pair), nominal)
            lost = sum(g.get("ships_at_boss", 0) < 3 for g in games)  # a game that never got there lost them all
            waits = sum(g["how"] == measures.LEFT for g in games)
            rows.append([NAMES[arm], pair, "%dM" % (nominal // 10**6), len(games), m["at_boss"], lost, "%.2f" % m["ships_at_boss"], m["kills"], waits, "%.0f" % m["distance"], "%.0f" % m["boss_seconds"]])
            for key, value, unit in (("clear_rate", m["clear_rate"], "share of games"), ("kills", m["kills"], "games"), ("lost_ship_before_boss", lost, "games"), ("distance", m["distance"], "frames"), ("ships_at_boss", m["ships_at_boss"], "ships"), ("reached_boss", m["at_boss"], "games"), ("outlasted", waits, "games"), ("boss_seconds", m["boss_seconds"], "s")):
                metrics["%s[%s]" % (key, name)] = {"value": round(float(value), 4), "unit": unit, "n": m["at_boss"] if key in ("ships_at_boss", "boss_seconds") else len(games)}
    return table(["Arm", "Pair", "Steps", "Games", "Reached the boss", "Lost a ship before it, or never got there", "Ships at the boss", "Kills", "Outlasted", "Mean distance", "Seconds at the boss"], rows), metrics


def practice(runs):
    rows, metrics = [], {}
    for a, b in SPANS:
        row = ["%g to %gM" % (a, min(b, 10))]
        for (arm, pair), r in runs.items():
            late = [e["terms"] for e in r["episodes"] if e["terms"]["late"] and a * 1e6 < e["global_step"] <= b * 1e6]
            kills, waits = (sum(t[k] for t in late) for k in ("first_kill", "first_wait"))
            row.append("%d: %d, %d" % (len(late), kills, waits) if late else "-")
            if late:
                name = "%s@%g-%gM" % (settings.run_name(arm, pair), a, min(b, 10))
                metrics["practice_kills[%s]" % name] = {"value": round(kills / len(late), 4), "unit": "share of games", "n": len(late)}
                metrics["practice_outlasted[%s]" % name] = {"value": round(waits / len(late), 4), "unit": "share of games", "n": len(late)}
        rows.append(row)
    return table(["Steps"] + ["%s, pair %d" % (NAMES[a], p) for a, p in runs], rows), metrics


def held_out(runs):
    """The games from the three wins that nothing trained from, at the last evaluation."""
    rows, metrics = [], {}
    for place, (what, s) in enumerate(settings.FULL.held_places):
        row = ["%g s before %s" % (s, "the clear" if what == "clear" else "the boss")]
        for (arm, pair), r in runs.items():
            if r["held"]:
                games = [g for g in r["held"] if g["start"].endswith("-%d" % place)]
                kills, waits = (sum(g["how"] == how for g in games) for how in (measures.KILLED, measures.LEFT))
                row.append("%d: %d, %d" % (len(games), kills, waits))
                for key, n in (("held_out_kills", kills), ("held_out_outlasted", waits)):
                    metrics["%s[%s@%g s before the %s]" % (key, settings.run_name(arm, pair), s, what)] = {"value": n, "unit": "games", "n": len(games)}
        rows.append(row)
    return table(["Start"] + ["%s, pair %d" % (NAMES[a], p) for (a, p), r in runs.items() if r["held"]], rows), metrics


WAY = ((0, 0.5), (0.5, 1), (1, 2), (2, 5), (5, 10.1))


def way(runs):
    """The training games from the normal start: how many lost a ship before the boss. Until 0.5M steps the policy is the starting agent's."""
    rows, metrics = [], {}
    for a, b in WAY:
        row = ["%g to %gM" % (a, min(b, 10))]
        for (arm, pair), r in runs.items():
            games = [e["terms"] for e in r["episodes"] if not e["terms"]["late"] and a * 1e6 < e["global_step"] <= b * 1e6]
            share = sum(t["lost"] > t["lost_at_boss"] for t in games) / len(games)
            row.append("%.0f%% of %d" % (100 * share, len(games)))
            metrics["training_lost_ship_before_boss[%s@%g-%gM]" % (settings.run_name(arm, pair), a, min(b, 10))] = {"value": round(share, 4), "unit": "share of games", "n": len(games)}
        rows.append(row)
    return table(["Steps"] + ["%s, pair %d" % (NAMES[a], p) for a, p in runs], rows), metrics


def windows(runs):
    rows, metrics = [], {}
    for (arm, pair), r in runs.items():
        at = lambda step: [c for c in r["curve"] if c["global_step"] <= step][-1]["levels"]  # noqa: E731
        early, last = sum(at(500_000)), r["curve"][-1]["levels"]
        rows.append([NAMES[arm], pair, early, sum(at(1_000_000)), sum(last), ", ".join(map(str, last)), "%.2fM" % (r["curve"][-1]["global_step"] / 1e6)])
        metrics["window_moves_before_release[%s]" % settings.run_name(arm, pair)] = {"value": early, "unit": "moves", "n": 10}
        metrics["window_moves[%s]" % settings.run_name(arm, pair)] = {"value": sum(last), "unit": "moves", "n": 10}
        metrics["window_moves_by_1M[%s]" % settings.run_name(arm, pair)] = {"value": sum(at(1_000_000)), "unit": "moves", "n": 10}
        metrics["trained_steps[%s]" % settings.run_name(arm, pair)] = {"value": r["curve"][-1]["global_step"], "unit": "steps", "n": 1}
        for i, n in enumerate(last):
            metrics["window_level[%s, win %d]" % (settings.run_name(arm, pair), i + 1)] = {"value": n, "unit": "level", "n": 1}
    return table(["Arm", "Pair", "Moves by 0.5M", "by 1M", "at the end", "Level of each window at the end", "Trained to"], rows), metrics


def main(folder):
    runs, env = load(folder), read(os.path.join(folder, "env.json"))
    tables, metrics = {}, {}
    for name, make in (("full games", full_games), ("way", way), ("held out", held_out), ("practice", practice), ("windows", windows)):
        tables[name], more = make(runs)
        metrics.update(more)
    a = read(os.path.join(EXP, "stage-a.json"))
    rel = git("rev-parse", "--show-prefix")
    tree = lambda p: git("rev-parse", "%s:%s" % (RAN, p))  # noqa: E731
    results = {
        "schema": 1, "experiment": os.path.basename(EXP), "date": "2026-12-22",
        "commits": [{"repo": "research", "sha": git("rev-parse", RAN), "dirty": False}, {"repo": "game-transformer-harness", "sha": env.pop("harness"), "dirty": False}],
        "inputs": {**{k: tree(rel + k) for k in ("src", "run.sh", "requirements.txt")}, "lib": {k: tree("lib/" + k) for k in ("gthrl", "gthrun")}},
        "exploratory": True, "tests": [], "verdicts": {}, "metrics": {**a["metrics"], **metrics}, "seeds": [1, 2],
        "wall_clock_s": env.pop("wall_clock_s"), "env": env,
        "stage_b": {"outcome": "stopped by the user after two of six pairs", "rules_applied": False, "practice_steps_m": [list(s) for s in SPANS]},
    }
    with open(os.path.join(EXP, "results.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(results, indent=2) + "\n")
    path = os.path.join(EXP, "results.md")
    with open(path, encoding="utf-8") as f:
        text = f.read()
    for name, rows in tables.items():
        text, n = re.subn(r"(<!-- table: %s -->\n).*?(<!-- end -->)" % re.escape(name), lambda m: m[1] + "\n" + "\n".join(rows) + "\n\n" + m[2], text, flags=re.S)
        if n != 1:
            raise SystemExit("results.md has %d places for the table %r" % (n, name))
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


if __name__ == "__main__":
    main(sys.argv[1])
