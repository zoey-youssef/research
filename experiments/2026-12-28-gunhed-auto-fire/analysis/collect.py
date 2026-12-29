"""Makes games.csv, curves.json and facts.json, beside this file, from the run's own files. Run once, on the Mac, after the last test game; reading.py and figures.py need nothing else.

    <the run's venv>/bin/python collect.py <games-held> <the chain's folder> <a folder with the PC's status-held.json, measured-held.json, pauses-held.jsonl, pause-made-up.json, pause-live.json
        and smoke.md, its smoke's results.md> <the results.json of `--stage look`> <the folder of the runs' folders, for the stored agents' test games>"""

import csv
import glob
import json
import os
import re
import sys
import types

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path[:0] = [os.path.join(REPO, "lib"), os.path.join(os.path.dirname(HERE), "src")]
from boss import env, parking, records, settings  # noqa: E402
from gthrun import results as RES  # noqa: E402

NEW, OLD, MARKS = ["four-seed%d" % k for k in (1, 2, 3, 4)], ["four-seed1", "four-seed2"], ("10M", "20M")
TERMS = ("minis_reached", "minis_passed", "bosses_reached", "clears", "ships_before", "ships_at", "ships_after", "bombs_used")
COLUMNS = ("who", "kind", "run", "mark", "seed", "return", "score", "distance", "frames", "decisions", "with_shot", "truncated", *TERMS)
COLOR, LONGER = "gunhed-color/checkout/runs/2026-12-26-gunhed-color/games-4/games", "gunhed-longer/checkout/runs/2026-12-27-gunhed-longer/games-4/games"
STORED = (("normal", "10M", COLOR, ""), ("normal", "20M", COLOR, ""), ("normal", "80M", LONGER, ""),
    ("shot held", "10M", "second-game/checkout/runs/2026-12-28-second-game/games-a/gunhed/stored/games", "-held"), ("shot held", "20M", "gunhed-auto-fire/held20/games", "-held"), ("shot held", "80M", "gunhed-auto-fire/held80/games", "-held"))
"""The test games of the agents that had to learn to fire, below the folder that holds the runs' folders: (how they were played, after how many frames, where, the end of their folder's name)."""


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(name, x):
    with open(os.path.join(HERE, name), "w", encoding="utf-8", newline="\n") as f:
        f.write(x)


def games(folder, *what):
    xs = [load(p) for p in sorted(glob.glob(os.path.join(folder, "[0-9]*.json")))]
    if [x["seed"] for x in xs] != list(range(1000, 1100)):
        raise SystemExit("%s: not the 100 seeds" % folder)
    return [[*what, x["seed"], round(x["return"], 3), x["score"], x["distance"], x["frames"], x["decisions"], x.get("with_shot"), int(x["truncated"]), *(x["terms"].get(k, 0) for k in TERMS)] for x in xs]


def main(played, chain, pc, look, runs):
    rows, about, at = [], set(), os.path.join(played, "gunhed")
    for run in NEW:
        for mark in MARKS:
            rows += games(os.path.join(at, "games", "%s-%s" % (run, mark)), "new", "normal", run, mark)
            about.add(json.dumps(load(os.path.join(at, "measured", "%s-%s.json" % (run, mark)))["about"], sort_keys=True))
    for kind, mark, where, end in STORED:
        for run in OLD:
            rows += games(os.path.join(runs, where, "%s-%s%s" % (run, mark, end)), "stored", kind, run, mark)
    if len(about) != 1:
        raise SystemExit("the test games were played by different code")
    d, alone, status, speed = load(os.path.join(chain, "page", "data-held.json")), load(os.path.join(chain, "page", "alone.json")), load(os.path.join(pc, "status-held.json")), load(os.path.join(pc, "measured-held.json"))
    late = [r for r in NEW if [t["mark"] for t in d["runs"][r]["tests"]] != list(MARKS)]
    if late or status["pair"] != "held" or status["stage"] != "done" or status["fire"] != "held" or sorted(d["runs"]) != NEW:
        raise SystemExit("the run isn't over, or its page was built before the last test games: %s" % late)
    # The older summaries lack what tells parking: it is counted from their traces, by the code that counted the new agents'.
    lists = env.directions(types.SimpleNamespace(about=types.SimpleNamespace(backend="fbneo"), game="gunhed", fire=settings.AGENT))
    for run, x in zip(OLD, alone["gunhed"]):
        for t in x["tests"]:
            p = parking.summary(os.path.join(runs, COLOR, "%s-%s" % (run, t["mark"])), lists)
            t.update({k: float("%.4g" % p[k]) for k in ("still", "places", "most_used")})
    speed["live_pause_test"] = records.who_and_when(speed["live_pause_test"])
    curves = {"new": {r: {k: d["runs"][r][k] for k in ("curve", "tests", "pace")} for r in NEW}, "stored": {r: alone["gunhed"][k] for k, r in enumerate(OLD)}, "marks": d["marks"], "refs": d["refs"]}
    with open(os.path.join(HERE, "games.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(COLUMNS)
        w.writerows(rows)
    save("curves.json", re.sub(r'(\{"x": )', r"\n\1", json.dumps(curves)) + "\n")  # a point a line
    looked = load(look)
    with open(os.path.join(pc, "smoke.md"), encoding="utf-8") as f:
        checks = [x.rstrip("\n") for x in f if x.startswith("- checks.")]
    with open(os.path.join(pc, "pauses-held.jsonl"), encoding="utf-8") as f:
        pauses = [{k: p[k] for k in ("t", "what", "why", "paused_s") if k in p} for p in map(json.loads, f)]
    facts = {
        "speed": speed, "status": {k: status[k] for k in ("t", "worked_min", "gpu_peak_gb", "begun_from")}, "frames": {r["run"]: r["frames"] for r in status["runs"]}, "deaths": {r: d["runs"][r]["deaths"] for r in NEW}, "pauses": pauses,
        "read": {m: load(os.path.join(at, "read", "four-%s.json" % m)) for m in MARKS}, "stop": load(os.path.join(at, "stop", "four.json")),
        "pause_made_up": load(os.path.join(pc, "pause-made-up.json")), "pause_live": records.who_and_when(load(os.path.join(pc, "pause-live.json"))), "checks": checks, "games_about": json.loads(about.pop()),
        "look": {**{k: looked[k] for k in ("commits", "inputs", "exploratory", "wall_clock_s", "metrics")}, "passed": looked["look"]["passed"], "why": looked["look"]["why"]},
        "env": RES.env_block("cpu", None, RES.pip_freeze(sys.executable))}
    facts["env"]["packages"] = [re.sub(r"file:\S*?([^/\\\s]+)[/\\]*(?=$|\s)", r"builds/\1", x) for x in facts["env"]["packages"]]
    if not checks or records.private(facts) or records.private(curves):
        raise SystemExit("no checks, or somebody's own words are in %s" % (records.private(facts) + records.private(curves)))
    save("facts.json", json.dumps(facts, indent=1) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:6])
