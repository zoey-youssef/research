"""Makes games.csv, curves.json and facts.json, beside this file, from the run's own files. Run once, on the Mac, after the last test game; reading.py and figures.py need nothing else.

    <the run's venv>/bin/python collect.py <the folder that holds games-b and games-a> <chain-b> <chain-a> <a folder with the PC's status-<pair>.json, measured-<pair>.json, pauses-<pair>.jsonl,
        pause-made-up.json, pause-live.json and smoke.md, its smoke's results.md> <the results.json of `--stage look`> <the folder of the runs' folders, for the stored test games>"""

import csv
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path[:0] = [os.path.join(REPO, "lib"), os.path.join(os.path.dirname(HERE), "src")]
from boss import records, shared, start  # noqa: E402
from gthrun import results as RES  # noqa: E402

RUNS, MARKS = ("four-seed1", "four-seed2"), ("10M", "20M")
TERMS = ("minis_reached", "minis_passed", "bosses_reached", "clears", "ships_before", "ships_at", "ships_after", "bombs_used")
COLUMNS = ("game", "who", "kind", "run", "mark", "seed", "return", "score", "distance", "frames", "decisions", "with_shot", "truncated", *TERMS)
STORED = {("gunbird", "20M"): "power-habit/checkout/runs/2026-12-26-power-habit/games-4/games", ("gunhed", "10M"): "gunhed-color/checkout/runs/2026-12-26-gunhed-color/games-4/games", ("gunhed", "20M"): "gunhed-color/checkout/runs/2026-12-26-gunhed-color/games-4/games"}
"""The test games of the agents that learned a game from nothing, below the folder that holds the runs' folders. Gunbird has none at 10M frames."""


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def lines(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def save(name, x):
    with open(os.path.join(HERE, name), "w", encoding="utf-8", newline="\n") as f:
        f.write(x)


def games(folder, *what):
    xs = [load(p) for p in sorted(glob.glob(os.path.join(folder, "[0-9]*.json")))]
    if [x["seed"] for x in xs] != list(range(1000, 1100)):
        raise SystemExit("%s: not the 100 seeds" % folder)
    return [[*what, x["seed"], round(x["return"], 3), x["score"], x["distance"], x["frames"], x["decisions"], x.get("with_shot"), int(x["truncated"]), *(x["terms"].get(k, 0) for k in TERMS)] for x in xs]


def main(played, chain_b, chain_a, pc, look, runs):
    rows, about, facts, curves = [], set(), {"pairs": {}}, {}
    alone = load(os.path.join(chain_b, "page", "alone.json"))
    for pair, chain in (("b", chain_b), ("a", chain_a)):
        g = start.PAIRS[pair].learns
        at, more = os.path.join(played, "games-" + pair, g), g in shared.MORE
        for run in RUNS:
            for mark in MARKS:
                rows += games(os.path.join(at, "games", "%s-%s" % (run, mark)), g, "new", "normal", run, mark)
                about.add(json.dumps(load(os.path.join(at, "measured", "%s-%s.json" % (run, mark)))["about"], sort_keys=True))
                if (g, mark) in STORED:
                    rows += games(os.path.join(runs, STORED[g, mark], "%s-%s" % (run, mark)), g, "stored", "normal", run, mark)
            for who, folder in (("new", at), ("stored", os.path.join(at, "stored"))) if more else ():
                rows += games(os.path.join(folder, "games", "%s-10M-held" % run), g, who, "shot held", run, "10M")
        d, status, speed = load(os.path.join(chain, "page", "data-%s.json" % pair)), load(os.path.join(pc, "status-%s.json" % pair)), load(os.path.join(pc, "measured-%s.json" % pair))
        late = [r for r in RUNS if [t["mark"] for t in d["runs"][r]["tests"]] != list(MARKS)]
        if late or status["pair"] != pair or status["stage"] != "done" or d["game"] != g:
            raise SystemExit("pair %s isn't over, or its page was built before the last test games: %s" % (pair, late))
        speed["live_pause_test"] = records.who_and_when(speed["live_pause_test"])
        curves[g] = {"new": {r: {k: d["runs"][r][k] for k in ("curve", "tests", "pace")} for r in RUNS}, "stored": {r: alone[g][k] for k, r in enumerate(RUNS)}, "marks": d["marks"]}
        again = [load(os.path.join(at, "stored", "held", r + "-10M.json"))["again"] for r in RUNS] if more else None
        shots = {who: [load(os.path.join(folder, "held", r + "-10M.json"))["chose_shot"] for r in RUNS] for who, folder in (("new", at), ("stored", os.path.join(at, "stored")))} if more else None
        facts["pairs"][pair] = {
            "game": g, "speed": speed, "status": {k: status[k] for k in ("t", "worked_min", "gpu_peak_gb", "begun_from")}, "frames": {r["run"]: r["frames"] for r in status["runs"]}, "deaths": {r: d["runs"][r]["deaths"] for r in RUNS},
            "pauses": [{k: p[k] for k in ("t", "what", "why") if k in p} for p in lines(os.path.join(pc, "pauses-%s.jsonl" % pair))], "read": {m: load(os.path.join(at, "read", "four-%s.json" % m)) for m in MARKS}, "stored_again": again, "chose_shot": shots}
    if len(about) != 1:
        raise SystemExit("the test games were played by different code")
    with open(os.path.join(HERE, "games.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(COLUMNS)
        w.writerows(rows)
    save("curves.json", re.sub(r'(\{"x": )', r"\n\1", json.dumps(curves)) + "\n")  # a point a line
    looked = load(look)
    with open(os.path.join(pc, "smoke.md"), encoding="utf-8") as f:
        checks = [x.rstrip("\n") for x in f if x.startswith("- checks.")]
    facts.update({
        "pause_made_up": load(os.path.join(pc, "pause-made-up.json")), "pause_live": records.who_and_when(load(os.path.join(pc, "pause-live.json"))), "checks": checks, "games_about": json.loads(about.pop()),
        "look": {"commits": looked["commits"], "inputs": looked["inputs"], "exploratory": looked["exploratory"], "wall_clock_s": looked["wall_clock_s"], "metrics": looked["metrics"], **{k: looked["look"][k] for k in ("passed", "why", "control", "begins")}},
        "env": RES.env_block("cpu", None, RES.pip_freeze(sys.executable))})
    facts["env"]["packages"] = [re.sub(r"file:\S*?([^/\\\s]+)[/\\]*(?=$|\s)", r"builds/\1", x) for x in facts["env"]["packages"]]
    if not checks or records.private(facts) or records.private(curves):
        raise SystemExit("no checks, or somebody's own words are in %s" % (records.private(facts) + records.private(curves)))
    save("facts.json", json.dumps(facts, indent=1) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:7])
