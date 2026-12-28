"""Makes games.csv, curves.json and facts.json, beside this file, from the files of both pairs. Run once, on the Mac, after the last test game; reading.py and figures.py need nothing else.

    <the run's venv>/bin/python -B collect.py where.json

where.json names the folders: "taught", "untaught_10M", "untaught" and "early" (those of `--stage games`: the taught pair's, this run's of the untaught pair, the untaught pair's own, and the 5M networks' that the
plan doesn't have), "taught_state" and "untaught_state" (copied from the PC), "runs" (the folder of the runs' folders, for the stored games of the agents alone), and the files "look", "compared" and "speed"."""

import csv
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path[:0] = [os.path.join(REPO, "lib"), os.path.join(os.path.dirname(HERE), "src"), HERE]
import play  # noqa: E402
from boss import reward, shared  # noqa: E402
from gthrun import results as RES  # noqa: E402

M, RUNS, GAMES = 1_000_000, ("four-seed1", "four-seed2"), ("gunbird", "gunhed")
SETS = (("taught", "early", "10M", "5M"), ("taught", "taught", "20M", "10M"), ("taught", "taught", "40M", "20M"), ("untaught", "untaught_10M", "20M", "10M"), ("untaught", "untaught", "40M", "20M"))
"""Pair, folder, the mark in frames of both games together (a file's name), and in frames of one game (every number here)."""
TERMS = ("minis_reached", "minis_passed", "bosses_reached", "clears", "ships_before", "ships_at", "ships_after", "ships_stage1", "frames_stage1", "bombs_used")
COLUMNS = ("pair", "game", "run", "mark", "seed", "return", "score", "distance", "frames", "truncated", *TERMS)
ALONE = {
    "gunbird": {"20M": "power-habit/checkout/runs/2026-12-26-power-habit/games-4/games", "80M": "color-timing/checkout/runs/2026-12-25-color-timing/games/games"},
    "gunhed": {"10M": "gunhed-color/checkout/runs/2026-12-26-gunhed-color/games-4/games", "20M": "gunhed-color/checkout/runs/2026-12-26-gunhed-color/games-4/games", "80M": "gunhed-longer/checkout/runs/2026-12-27-gunhed-longer/games-4/games"},
}
"""The stored test games of the agents that learned one game alone. Those at 80M are the teachers."""
EDGES = [k * M // 2 for k in range(41)]
"""The curves' windows: half a million frames of a game."""
END = 8 * M
"""The pull is 0 from here on, in frames of a game, and the learner no longer measures the distance to the teacher."""


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(name, x):
    with open(os.path.join(HERE, name), "w", encoding="utf-8", newline="\n") as f:
        f.write(x)


def private(x, at=""):
    """The places in ``x`` that hold somebody's own words: the repo is public."""
    if isinstance(x, dict):
        return [p for k, v in x.items() for p in ([at + "/" + k] if "by" in x and k in ("words", "seen") else private(v, at + "/" + k))]
    return [p for k, v in enumerate(x) for p in private(v, "%s/%d" % (at, k))] if isinstance(x, list) else []


def hundred(folder, what):
    xs = [load(p) for p in sorted(glob.glob(os.path.join(folder, "[0-9]*.json")))]
    if [x["seed"] for x in xs] != list(range(1000, 1100)):
        raise SystemExit("%s: not the 100 starts" % what)
    return xs


def lost(game, xs):
    """Ships lost a minute as the game's mark counts them: Gunbird's in stage 1, Gunhed's in all of the play."""
    add = lambda *ks: sum(x["terms"].get(k, 0) for x in xs for k in ks)  # noqa: E731
    ships, frames = (add("ships_stage1"), add("frames_stage1")) if game == "gunbird" else (add("ships_before", "ships_at", "ships_after"), sum(x["frames"] for x in xs))
    return ships / (frames / shared.FPS[game] / 60)


def window(feed, g, a, b):
    """The training log of one game between ``a`` and ``b`` frames of it. The rates are of games that a policy played while it changed."""
    rows = [r["by_game"][g] for r in feed if 2 * a < r["frames"] <= 2 * b]
    s, own = (lambda k: sum(r["counted"].get(k, 0) for r in rows)), (lambda k: sum(r["games"][k] for r in rows))
    mean = lambda k: (lambda v: sum(v) / len(v) if v else None)([r[k] for r in rows if r.get(k) is not None])  # noqa: E731
    parts = ("before", "at", "after")
    minutes, weight = {p: s("frames_" + p) / shared.FPS[g] / 60 for p in parts}, reward.weights()
    total, stage1, games = sum(minutes.values()), s("frames_stage1") / shared.FPS[g] / 60, own("games")
    ended = {k: sum(r["games"]["terms"].get(k, 0) for r in rows) for k in weight}
    d, even = mean("pull_distance"), mean("pull_even")
    share = d / even if d is not None and even else None
    # The log's row that ends just after END still has a distance: the mean of its few iterations from before END. It isn't one of this window.
    late = a >= END
    return {
        "x": b, "weight": mean("pull_weight") or 0.0, "distance": None if late else d, "even": None if late else even, "share": None if late else share, "share_just_before_the_end": share if late else None, "minutes": total, "games": games,
        "ships": (s("ships_stage1") / stage1) if g == "gunbird" else s("lost") / total, "ships_before": s("ships_before") / minutes["before"], "ships_at": s("ships_at") / minutes["at"] if minutes["at"] >= 5 else None, "time_at": minutes["at"] / total,
        "return": own("return") / games if games else None, "minutes_a_game": 4 * own("length") / shared.FPS[g] / 60 / games if games else None, "pay_a_minute": {k: weight[k] * s(k) / total for k in weight}, "pay_a_game": {k: weight[k] * ended[k] / games for k in weight} if games else None,
        **{k: mean(k) for k in ("entropy_move_shot", "entropy_bomb", "shot_share", "bomb_share", "commonest_action", "grad_policy", "grad_critic", "grad_pull", "explained_variance")},
    }


def feeds(state):
    out = {}
    for run in RUNS:
        with open(os.path.join(state, "runs", run, "feed.jsonl"), encoding="utf-8") as f:
            out[run] = [json.loads(x) for x in f]
    return out


def main(where):
    w = load(where)
    rows, about = [], set()
    for pair, folder, both, own in SETS:
        for g in GAMES:
            for run in RUNS:
                name = "%s-%s" % (run, both)
                made = load(os.path.join(w[folder], g, "measured", name + ".json"))
                about.add((pair, folder, json.dumps(made["about"]["inputs"], sort_keys=True)))
                xs = hundred(os.path.join(w[folder], g, "games", name), "%s %s %s" % (folder, g, name))
                if {x["snapshot_id"] for x in xs} != {made["snapshot_id"]} or abs(lost(g, xs) - made[shared.OF[g]]) > 1e-6:
                    raise SystemExit("%s %s %s: the games aren't the summary's" % (folder, g, name))
                rows += [[pair, g, run, own, x["seed"], round(x["return"], 3), x["score"], x["distance"], x["frames"], int(x["truncated"]), *(x["terms"].get(k, 0) for k in TERMS)] for x in xs]
    if len({i for p, f, i in about if f != "untaught"}) != 1:
        raise SystemExit("the test games were played by different code")
    with open(os.path.join(HERE, "games.csv"), "w", encoding="utf-8", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(COLUMNS)
        out.writerows(rows)
    logs = {"taught": feeds(w["taught_state"]), "untaught": feeds(w["untaught_state"])}
    curves = {g: {"%s %s" % (pair, run[-1]): [window(feed, g, a, b) for a, b in zip(EDGES, EDGES[1:])] for pair, runs in logs.items() for run, feed in runs.items()} for g in GAMES}
    save("curves.json", re.sub(r'(\{"x": )', r"\n\1", json.dumps(curves)) + "\n")  # a point a line
    # Around the end of the pull, in wider windows, for the tables.
    fade = {g: {"%s %s" % (pair, run[-1]): [{"from": a, **window(feed, g, a, b)} for a, b in ((4 * M, 6 * M), (6 * M, 7 * M), (7 * M, 8 * M), (8 * M, 9 * M), (9 * M, 10 * M), (10 * M, 12 * M))] for pair, runs in logs.items() for run, feed in runs.items()} for g in GAMES}
    alone = {g: {mark: [(lambda xs: {"ships": round(lost(g, xs), 4), "return": round(sum(x["return"] for x in xs) / 100, 2), "score": round(sum(x["score"] for x in xs) / 100), "from": folder.split("/runs/")[1].split("/")[0]})(hundred(os.path.join(w["runs"], folder, "%s-%s" % (run, mark)), "%s %s alone" % (g, mark))) for run in RUNS]
        for mark, folder in marks.items()} for g, marks in ALONE.items()}
    # How they play Gunhed: the question about agent 2, asked after the results.
    sets = {"%s %s, %s" % (pair, run[-1], own): os.path.join(w[folder], "gunhed", "games", "%s-%s" % (run, both)) for pair, folder, both, own in SETS for run in RUNS}
    sets.update({"alone %s, %s" % (run[-1], mark): os.path.join(w["runs"], ALONE["gunhed"][mark], "%s-%s" % (run, mark)) for mark in ("10M", "80M") for run in RUNS})
    looked, status = load(w["look"]), load(os.path.join(w["taught_state"], "status.json"))
    facts = {
        "status": {k: status[k] for k in ("stage", "t", "worked_min", "gpu_peak_gb", "paused")}, "frames": {r["run"]: r["frames"] for r in status["runs"]}, "halted": [r["halted"] for r in status["runs"]], "speed": load(w["speed"]),
        "early_look": {run: load(os.path.join(w["taught_state"], "runs", run, "taught.json")) for run in RUNS}, "compared": load(w["compared"]), "untaught_stretches": {g: shared.curves(w["untaught_state"], g) for g in GAMES}, "alone": alone, "fade": fade, "play": {k: play.one(f) for k, f in sets.items()},
        "look": {"commits": looked["commits"], "inputs": looked["inputs"], "exploratory": looked["exploratory"], "wall_clock_s": looked["wall_clock_s"], "metrics": looked["metrics"], **{k: looked["look"][k] for k in ("passed", "why", "control", "stored")}},
        "env": RES.env_block("cpu", None, RES.pip_freeze(sys.executable)),
    }
    facts["env"]["packages"] = [re.sub(r"file:\S*?([^/\\\s]+)[/\\]*(?=$|\s)", r"builds/\1", x) for x in facts["env"]["packages"]]
    with open(os.path.join(os.path.dirname(w["look"]), "results.md"), encoding="utf-8") as f:
        facts["checks"] = [x for x in f.read().split("## Checks")[1].split("\n## ")[0].splitlines() if x.startswith("- checks.")]
    text = json.dumps(facts, indent=1) + "\n"
    if private(facts) or private(curves):
        raise SystemExit("somebody's own words are in %s" % (private(facts) + private(curves)))
    if os.path.expanduser("~") in text:
        raise SystemExit("a folder of this machine is in facts.json: %s" % text[max(0, text.index(os.path.expanduser("~")) - 80):][:200])
    save("facts.json", text)


if __name__ == "__main__":
    main(*sys.argv[1:2])
