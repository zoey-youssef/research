"""Makes games.csv, curves.json and facts.json, beside this file, from the run's files. Run once, on the Mac, after the last test game; reading.py and figures.py need nothing else.

    <the run's venv>/bin/python -B collect.py where.json

where.json names the folders "games" (of `--stage games`), "state" (this training's, copied from the PC) and "stored_state" (2026-12-28-two-games-pull-stays's), and the files "look" (results.json of `--stage look`), "read" (of
`--stage read`), "speed" (measured.json) and "first" (the first update of every start of the agents, copied from the PC's logs)."""

import csv
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path[:0] = [os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "lib"), os.path.join(os.path.dirname(HERE), "src")]
from boss import settings, shared  # noqa: E402
from gthrun import results as RES  # noqa: E402

M, GAMES, SEEDS = 1_000_000, ("gunhed", "gunbird"), (1, 2)
MARKS = {"58M": "29M", "59M": "29.5M"}
"""{a file's mark, in frames of both games: in frames of one, as every number here}."""
TERMS = ("minis_reached", "minis_passed", "bosses_reached", "clears", "ships_before", "ships_at", "ships_after", "ships_stage1", "frames_stage1", "bombs_used")
ENDS = [k * M // 2 for k in range(30, 60)]
"""Stretches of half a million frames of the game, from 15M on; 59M in all is 29.5M of each."""


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def lines(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f]


def save(name, text):
    if os.path.expanduser("~") in text:
        raise SystemExit("a folder of this machine is in %s" % name)
    with open(os.path.join(HERE, name), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def window(feed, g, a, b):
    """The training's own games of ``g`` between ``a`` and ``b`` frames of it, or None unless the log covers most of that: they are played while the agent changes, so this isn't a test."""
    rows = [r["by_game"][g] for r in feed if 2 * a < r["frames"] <= 2 * b]
    if sum(r["of"] for r in rows) * settings.PER < 0.75 * 2 * (b - a):
        return None
    add = lambda k: sum(r["counted"].get(k, 0) for r in rows)  # noqa: E731
    frames = add("frames_stage1") if g == "gunbird" else sum(add("frames_" + p) for p in shared.PARTS)
    games = sum(r["games"]["games"] for r in rows)
    far = [(r["teacher_distance"], r["teacher_even"]) if r.get("teacher_distance") is not None else (r["pull_distance"], r["pull_even"]) for r in rows]
    return {
        "to": b, "ships": add("ships_stage1" if g == "gunbird" else "lost") / (frames / shared.FPS[g] / 60), "return": sum(r["games"]["return"] for r in rows) / games, "games": games,
        "pull": rows[-1]["pull_weight"], "distance": sum(d for d, _ in far) / sum(e for _, e in far),
    }


def main(where):
    w, rows, inputs = load(where), [], set()
    for g in GAMES:
        for side, seed in settings.FULL.runs:
            run = settings.run_name(side, seed)
            for both, own in MARKS.items():
                name = "%s-%s" % (run, both)
                made, xs = load(os.path.join(w["games"], g, "measured", name + ".json")), [load(p) for p in sorted(glob.glob(os.path.join(w["games"], g, "games", name, "[0-9]*.json")))]
                inputs.add(json.dumps(made["about"]["inputs"], sort_keys=True))
                if [x["seed"] for x in xs] != list(range(1000, 1100)) or {x["snapshot_id"] for x in xs} != {made["snapshot_id"]}:
                    raise SystemExit("%s %s: not the 100 starts of the summary's network" % (g, name))
                rows += [[g, side, seed, own, x["seed"], round(x["return"], 3), x["score"], x["distance"], x["frames"], int(x["truncated"]), *(x["terms"].get(k, 0) for k in TERMS)] for x in xs]
    looked, status, read = load(w["look"]), load(os.path.join(w["state"], "status.json")), load(w["read"])
    if inputs != {json.dumps(looked["inputs"], sort_keys=True)} or read["inputs"] != looked["inputs"]:
        raise SystemExit("the test games, the reading and the checks on the real games are of different code")
    with open(os.path.join(HERE, "games.csv"), "w", encoding="utf-8", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerows([("game", "side", "agent", "mark", "seed", "return", "score", "distance", "frames", "truncated", *TERMS), *rows])
    feeds = {"%s %d" % (side, n): lines(os.path.join(w["stored_state" if side == "before" else "state"], "runs", "%s-seed%d" % ("four" if side == "before" else side, n), "feed.jsonl")) for side in ("before", "let-go", "kept") for n in SEEDS}
    curves = {g: {who: [x for x in (window(feed, g, b - M // 2, b) for b in ENDS if (b <= 20 * M) == who.startswith("before")) if x] for who, feed in feeds.items()} for g in GAMES}
    save("curves.json", re.sub(r'(\{"to": )', r"\n\1", json.dumps(curves)) + "\n")
    speed = load(w["speed"])
    with open(os.path.join(os.path.dirname(w["look"]), "results.md"), encoding="utf-8") as f:
        checks = [x for x in f.read().split("## Checks")[1].split("\n## ")[0].splitlines() if x.startswith("- checks.")]
    facts = {
        "status": {k: status[k] for k in ("stage", "t", "worked_min", "gpu_peak_gb", "paused")}, "frames": {r["run"]: r["frames"] for r in status["runs"]}, "halted": [r["halted"] for r in status["runs"]], "hours": load(w["hours"]), "speed": {k: speed["arms"]["let-go"][k] for k in ("decisions_per_s", "gpu_gb", "ram_gb")},
        "first_update": load(w["first"]), "read": {k: v for k, v in read.items() if k != "inputs"},
        "look": {"commits": looked["commits"], "inputs": looked["inputs"], "wall_clock_s": looked["wall_clock_s"], "metrics": looked["metrics"], **{k: looked["look"][k] for k in ("passed", "control", "stored", "older_harness")}},
        "checks": checks, "env": RES.env_block("cpu", None, RES.pip_freeze(sys.executable)),
    }
    facts["env"]["packages"] = [re.sub(r"file:\S*?([^/\\\s]+)[/\\]*(?=$|\s)", r"builds/\1", x) for x in facts["env"]["packages"]]
    save("facts.json", json.dumps(facts, indent=1) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:2])
