"""Makes games.csv, curves.json and facts.json, beside this file, from the run's own files. Run once, on the Mac, after the last test game; reading.py and figures.py need nothing else.

    <the run's venv>/bin/python collect.py <games-4 folder> <the page's data.json> <the page's alone.json> <a folder with measured-4.json, status.json, checks.json, pause-made-up.json and
        pause-live.json from the PC> <the results.json of `--stage look`> <gunhed-longer's analysis/training.json>
        <the folder of the runs' folders, for the stored games of the agents alone>"""

import csv
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path[:0] = [os.path.join(REPO, "lib"), os.path.join(os.path.dirname(HERE), "src")]
from boss import shared  # noqa: E402
from gthrun import results as RES  # noqa: E402

RUNS, MARKS, GAMES = ("four-seed1", "four-seed2"), ("40M", "80M"), ("gunbird", "gunhed")
TERMS = ("minis_reached", "minis_passed", "bosses_reached", "clears", "ships_before", "ships_at", "ships_after", "ships_stage1", "frames_stage1", "bombs_used")
COLUMNS = ("game", "run", "mark", "seed", "return", "score", "distance", "frames", "truncated", *TERMS)


ALONE = {
    "gunbird": {"20M": "power-habit/checkout/runs/2026-12-26-power-habit/games-4/games", "40M": "power-habit/checkout/runs/2026-12-26-power-habit/games-4/games", "80M": "color-timing/checkout/runs/2026-12-25-color-timing/games/games"},
    "gunhed": {"20M": "gunhed-color/checkout/runs/2026-12-26-gunhed-color/games-4/games", "40M": "gunhed-color/checkout/runs/2026-12-26-gunhed-color/games-4/games", "60M": "gunhed-longer/checkout/runs/2026-12-27-gunhed-longer/games-4/games", "80M": "gunhed-longer/checkout/runs/2026-12-27-gunhed-longer/games-4/games"},
}
"""The stored test games of the agents that learned one game alone, by game and frames, below the folder that holds the runs' folders."""


def alone_games(runs):
    """{game: {mark: [a summary of each agent's 100 games]}}, counted from the games themselves. ``ships``: lost a minute, as the game's mark counts them (Gunbird: in stage 1)."""
    out = {}
    for g, marks in ALONE.items():
        for mark, folder in marks.items():
            for run in RUNS:
                xs = [load(p) for p in sorted(glob.glob(os.path.join(runs, folder, "%s-%s" % (run, mark), "[0-9]*.json")))]
                if [x["seed"] for x in xs] != list(range(1000, 1100)):
                    raise SystemExit("%s, %s-%s alone: not the 100 seeds" % (g, run, mark))
                add = lambda *ks, xs=xs: sum(x["terms"].get(k, 0) for x in xs for k in ks)  # noqa: E731
                lost, frames = (add("ships_stage1"), add("frames_stage1")) if g == "gunbird" else (add("ships_before", "ships_at", "ships_after"), sum(x["frames"] for x in xs))
                some = lambda k, xs=xs: sum(x["terms"].get(k, 0) > 0 for x in xs)  # noqa: E731
                out.setdefault(g, {}).setdefault(mark, []).append({"ships": round(lost / (frames / shared.FPS[g] / 60), 4), "return": round(sum(x["return"] for x in xs) / 100, 2), "score": round(sum(x["score"] for x in xs) / 100), "reached": some("minis_reached"), "past": some("minis_passed"), "past_stage_1": some("clears"), "from": folder.split("/runs/")[1].split("/")[0]})
    return out


def private(x, at=""):
    """The places in ``x`` that hold somebody's own words, which a record of who did something may have: the repo is public."""
    if isinstance(x, dict):
        return [p for k, v in x.items() for p in ([at + "/" + k] if "by" in x and k in ("words", "seen") else private(v, at + "/" + k))]
    return [p for k, v in enumerate(x) for p in private(v, "%s/%d" % (at, k))] if isinstance(x, list) else []


def who_and_when(live):
    """The pause test that was put off, without the message that did it."""
    return {"passed": live["passed"], "put_off": {k: live["put_off"][k] for k in ("by", "when")}}


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(name, x):
    with open(os.path.join(HERE, name), "w", encoding="utf-8", newline="\n") as f:
        f.write(x)


def main(games, data, alone, pc, look, longer, runs):
    rows, read, about = [], {}, set()
    for g in GAMES:
        for run in RUNS:
            for mark in MARKS:
                files = sorted(glob.glob(os.path.join(games, g, "games", "%s-%s" % (run, mark), "[0-9]*.json")))
                if len(files) != 100:
                    raise SystemExit("%s, %s-%s has %d games" % (g, run, mark, len(files)))
                for x in map(load, files):
                    rows.append([g, run, mark, x["seed"], round(x["return"], 3), x["score"], x["distance"], x["frames"], int(x["truncated"]), *(x["terms"].get(k, 0) for k in TERMS)])
                about.add(json.dumps(load(os.path.join(games, g, "measured", "%s-%s.json" % (run, mark)))["about"], sort_keys=True))
        read[g] = {mark: load(os.path.join(games, g, "read", "four-%s.json" % mark)) for mark in MARKS}
    if len(about) != 1:
        raise SystemExit("the test games were played by different code")
    with open(os.path.join(HERE, "games.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(COLUMNS)
        w.writerows(rows)
    d, a = load(data), load(alone)
    late = [(g, r) for g in GAMES for r in RUNS if [t["mark"] for t in d["games"][g]["runs"][r]["tests"]] != list(MARKS)]
    if late:
        raise SystemExit("the page's data was built before the last test games: %s" % late)
    curves = {
        "both": {r: d["runs"][r]["both"] for r in RUNS},
        "games": {g: {**{r: d["games"][g]["runs"][r] for r in RUNS}, **{"alone%d" % (k + 1): a[g][k] for k in (0, 1)}} for g in GAMES},
        "refs": {g: d["games"][g].get("refs") for g in GAMES}, "marks": {g: d["games"][g]["marks"] for g in GAMES},
    }
    save("curves.json", re.sub(r'(\{"x": )', r"\n\1", json.dumps(curves)) + "\n")  # a point a line
    looked = load(look)
    status, speed = load(os.path.join(pc, "status.json")), load(os.path.join(pc, "measured-4.json"))
    speed["live_pause_test"] = who_and_when(speed["live_pause_test"])
    facts = {
        "speed": speed, "status": {k: status[k] for k in ("stage", "t", "worked_min", "gpu_peak_gb")}, "frames": {r["run"]: r["frames"] for r in status["runs"]}, "pauses": d["pauses"], "deaths": {r: d["runs"][r]["deaths"] for r in RUNS},
        "pause_made_up": load(os.path.join(pc, "pause-made-up.json")), "pause_live": who_and_when(load(os.path.join(pc, "pause-live.json"))), "alone": alone_games(runs), "checks": load(os.path.join(pc, "checks.json")), "games_about": json.loads(about.pop()), "read": read,
        "look": {"commits": looked["commits"], "inputs": looked["inputs"], "exploratory": looked["exploratory"], "wall_clock_s": looked["wall_clock_s"], "metrics": looked["metrics"], **{k: looked["look"][k] for k in ("passed", "why", "control", "stored", "gunhed", "together", "alike")}},
        "gunhed_alone_80M": [[{"to": int(k) * 1_000_000, "ships": v["ships"]} for k, v in x.items()] for x in load(longer)["by_4M"].values()],
        "env": RES.env_block("cpu", None, RES.pip_freeze(sys.executable)),
    }
    facts["env"]["packages"] = [re.sub(r"file:\S*?([^/\\\s]+)[/\\]*(?=$|\s)", r"builds/\1", x) for x in facts["env"]["packages"]]
    if private(facts) or private(curves):
        raise SystemExit("somebody's own words are in %s" % (private(facts) + private(curves)))
    save("facts.json", json.dumps(facts, indent=1) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:8])
