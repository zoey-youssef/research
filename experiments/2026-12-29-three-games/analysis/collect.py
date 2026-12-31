"""Makes games.csv, lost.csv, played.json, curves.json and facts.json, beside this file, from the run's files. Run once, on the Mac, after the last test game; reading.py and figures.py need nothing else.

    <the run's venv>/bin/python -B collect.py where.json

where.json names the folders "games" (of `--stage games`), "state" (this training's, copied from the PC) and "batsugun_teachers" (the test games of Batsugun's 80M agents), and the files "look" (results.json of `--stage look`),
"read" (of `--stage read`), "copy" (of the copy test), "speed" (measured.json), "buttons" (the trial of the pause buttons), "pc_games" (for each game the comparison of a set from the PC with the same from the Mac), "pc_trial" (its pauses) and "jobs" (the PC's hours)."""

import csv
import glob
import json
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path[:0] = [os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "lib"), os.path.join(os.path.dirname(HERE), "src")]
from boss import env, marks, settings, shared  # noqa: E402
from gthrun import results as RES  # noqa: E402
from powerups.layout import COLUMNS  # noqa: E402

M, GAMES, AGENTS = 1_000_000, ("gunbird", "gunhed", "batsugunsp"), (1, 2)
MARKS = {"30M": "10M", "57M": "19M", "58500000": "19.5M", "60M": "20M"}
"""{a file's mark, in frames of all three games: in frames of one, as every number here}."""
TERMS = ("minis_reached", "minis_passed", "bosses_reached", "clears", "ships_before", "ships_at", "ships_after", "ships_stage1", "frames_stage1", "ships_stage2", "frames_stage2", "frames_mini", "frames_boss", "bombs_used")
ENDS = [k * M // 2 for k in range(1, 41)]
"""Stretches of half a million frames of a game."""
BIN = 600
"""Frames of a stage's way in one bin of played.json: 10 seconds."""
LATE = (16 * M, 20 * M)
"""The practice that is set beside the places where ships are lost."""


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


def way(steps, about):
    """Per row of a trace (4 frames): the stage, whether a boss or mini-boss is there, whether a ship plays, and how far into the stage it is, in frames in which the stage moves. In a game that sets a ship back, the place where
    it is now, as the frames of new ground at which the game first came there."""
    at = {c: steps[:, i] for i, c in enumerate(COLUMNS)}
    stage, boss, play = at["stage"].astype(int), at["boss"] > 0, (at["playing"] > 0) & (at["lives"] > 0)
    if about.set_back:
        best = np.maximum.accumulate(np.where(at["playing"] > 0, at["place"], 0))
        far = 4 * np.cumsum((np.diff(best, prepend=best[:1]) > 0) & ~boss)
        where = far[np.minimum(np.searchsorted(best, at["place"]), len(far) - 1)]
    else:
        where = np.zeros(len(steps), int)
        for s in np.unique(stage):
            mine = stage == s
            where[mine] = 4 * np.cumsum(((at["playing"] > 0) & ~boss)[mine])
    return stage, boss, play, where, at["lives"]


def places(steps, about):
    """([(stage, at a boss, how far into the stage, whether a boss or mini-boss had been reached in this game by then)] of every lost ship, {the same, the way in bins: [frames played, 1]})."""
    stage, boss, play, where, lives = way(steps, about)
    met, lost, played = np.maximum.accumulate(boss), [], {}
    for i in range(1, len(steps)):
        now = i - 1  # where the ship was when it was hit
        if play[now] and lives[i] < lives[now]:
            lost += [(int(stage[now]) + 1, int(boss[now]), int(where[now]), int(met[now]))] * int(lives[now] - lives[i])
    for i in np.flatnonzero(play):
        key = (int(stage[i]) + 1, int(boss[i]), 0 if boss[i] else int(where[i]) // BIN)
        played[key] = played.get(key, 0) + 4
    return lost, played


def window(feed, g, a, b):
    """The training's own games of ``g`` between ``a`` and ``b`` frames of it, or None unless the log covers most of that: they are played while the agent changes, so this isn't a test."""
    rows = [r["by_game"][g] for r in feed if 3 * a < r["frames"] <= 3 * b]
    if sum(r["of"] for r in rows) * settings.GAME < 0.75 * (b - a):
        return None
    add = lambda k: sum(r["counted"].get(k, 0) for r in rows)  # noqa: E731
    first = "_stage1" if g == "gunbird" else None
    frames = add("frames_stage1") if first else sum(add("frames_" + p) for p in shared.PARTS)
    games = sum(r["games"]["games"] for r in rows)
    return {
        "to": b, "ships": add("ships_stage1" if first else "lost") / (frames / shared.FPS[g] / 60), "return": sum(r["games"]["return"] for r in rows) / games, "games": games,
        "pull": rows[-1]["pull_weight"], "distance": sum(r["pull_distance"] for r in rows) / sum(r["pull_even"] for r in rows),
    }


def practice(feed, g):
    """What the practice games of `LATE` were made of: frames and lost ships by stage, and those at a boss or mini-boss."""
    rows = [r["counted"] for r in marks.progress.of_game(feed, g) if LATE[0] < r["frames"] <= LATE[1]]
    add = lambda k: sum(r.get(k, 0) for r in rows)  # noqa: E731
    return {"frames": sum(add("frames_stage%d" % s) for s in (1, 2, 3, 4)), "lost": sum(add("ships_stage%d" % s) for s in (1, 2, 3, 4)), **{k: add(k) for k in ("frames_stage1", "frames_stage2", "ships_stage1", "ships_stage2", "frames_mini", "frames_boss", "lost_at_boss")}}


def main(where):
    w, rows, inputs, lost, played = load(where), [], set(), [], {}
    row = lambda g, who, mark, x: [g, who, mark, x["seed"], round(x["return"], 3), x["score"], x["distance"], x["frames"], int(x["truncated"]), *(x["terms"].get(k, 0) for k in TERMS)]  # noqa: E731
    hundred = lambda folder: [load(p) for p in sorted(glob.glob(os.path.join(folder, "[0-9]*.json")))]  # noqa: E731
    abouts = {g: env.Spec.of(g, settings.PROTOCOL, ".", ".").about for g in GAMES}
    for g in GAMES:
        for a in AGENTS:
            for all_, own in MARKS.items():
                name = "%s-%s" % (settings.run_name("four", a), all_)
                made, folder = load(os.path.join(w["games"], g, "measured", name + ".json")), os.path.join(w["games"], g, "games", name)
                xs = hundred(folder)
                inputs.add(json.dumps(made["about"]["inputs"], sort_keys=True))
                if [x["seed"] for x in xs] != list(range(1000, 1100)) or {x["snapshot_id"] for x in xs} != {made["snapshot_id"]}:
                    raise SystemExit("%s %s: not the 100 starts of the summary's network" % (g, name))
                rows += [row(g, "agent %d" % a, own, x) for x in xs]
                if own == "10M":
                    continue
                for x in xs:
                    with np.load(os.path.join(folder, "%d.npz" % x["seed"])) as z:
                        ships, bins = places(z["steps"], abouts[g])
                    if len(ships) != sum(x["terms"].get("ships_" + p, 0) for p in shared.PARTS):
                        raise SystemExit("%s %s, seed %d: %d lost ships in the trace, others in the count" % (g, name, x["seed"], len(ships)))
                    lost += [(g, a, own, x["seed"], *s) for s in ships]
                    for (stage, boss, k), n in bins.items():
                        at = played.setdefault("%s %d" % (g, a), {}).setdefault("%d %s %d" % (stage, "boss" if boss else "way", k), [0, 0])
                        at[0], at[1] = at[0] + n, at[1] + 1
    for a in AGENTS:
        rows += [row("batsugunsp", "teacher %d" % a, "80M", x) for x in hundred(os.path.join(w["batsugun_teachers"], "four-seed%d-80M" % a))]
    looked, status, read = load(w["look"]), load(os.path.join(w["state"], "status.json")), load(w["read"])
    if inputs != {json.dumps(looked["inputs"], sort_keys=True)} or read["inputs"] != looked["inputs"]:
        raise SystemExit("the test games, the reading and the checks on the real games are of different code")
    for name, head, xs in (("games.csv", ("game", "who", "mark", "seed", "return", "score", "distance", "frames", "truncated", *TERMS), rows), ("lost.csv", ("game", "agent", "mark", "seed", "stage", "at_boss", "way", "boss_met"), lost)):
        with open(os.path.join(HERE, name), "w", encoding="utf-8", newline="") as f:
            csv.writer(f, lineterminator="\n").writerows([head, *xs])
    save("played.json", re.sub(r'("\w+ \d": \{)', r"\n\1", json.dumps(played)) + "\n")
    feeds = {a: lines(os.path.join(w["state"], "runs", settings.run_name("four", a), "feed.jsonl")) for a in AGENTS}
    curves = {g: {"agent %d" % a: [x for x in (window(feeds[a], g, b - M // 2, b) for b in ENDS) if x] for a in AGENTS} for g in GAMES}
    save("curves.json", re.sub(r'(\{"to": )', r"\n\1", json.dumps(curves)) + "\n")
    speed, copy = load(w["speed"])["arms"]["four"], load(w["copy"])
    with open(os.path.join(os.path.dirname(w["look"]), "results.md"), encoding="utf-8") as f:
        checks = [x for x in f.read().split("## Checks")[1].split("\n## ")[0].splitlines() if x.startswith("- checks.")]
    facts = {
        "status": {k: status.get(k) for k in ("stage", "t", "worked_min", "gpu_peak_gb", "paused")}, "frames": {r["run"]: r["frames"] for r in status["runs"]}, "jobs": load(w["jobs"]),
        "speed": {k: speed[k] for k in ("decisions_per_s", "frames_per_s", "gpu_gb", "ram_gb", "hours")}, "buttons": {k: load(w["buttons"])[k] for k in ("pause_s", "tries")},
        "pc_games": {g: {k: load(path)[k] for k in ("games", "identical", "odds_apart")} for g, path in w["pc_games"].items()}, "pc_trial": load(w["pc_trial"]), "copy": {k: copy[k] for k in ("reading", "joint", "rounds")},
        "practice": {g: {"agent %d" % a: practice(feeds[a], g) for a in AGENTS} for g in GAMES}, "read": {k: v for k, v in read.items() if k != "inputs"},
        "look": {"commits": looked["commits"], "inputs": looked["inputs"], "wall_clock_s": looked["wall_clock_s"], "metrics": looked["metrics"], **{k: looked["look"][k] for k in ("passed", "control", "stored", "older_harness")}},
        "checks": checks, "env": RES.env_block("cpu", None, RES.pip_freeze(sys.executable)),
    }
    facts["env"]["packages"] = [re.sub(r"file:\S*?([^/\\\s]+)[/\\]*(?=$|\s)", r"builds/\1", x) for x in facts["env"]["packages"]]
    save("facts.json", json.dumps(facts, indent=1) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:2])
