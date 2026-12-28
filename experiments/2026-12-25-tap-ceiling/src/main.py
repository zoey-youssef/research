"""The entry point behind run.sh for the experiment in plan.md: the fights of every arm, two at a time, one line of fights.jsonl each, and the results. `--resume` goes on from the lines that are there."""

# lib/gthrun bootstrap: before importing torch, gthrun or anything from src/
import os
import sys

if not os.environ.get("CUBLAS_WORKSPACE_CONFIG"):  # unset or empty
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"  # gthrun.resume.CUBLAS_WORKSPACE
_SRC = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [_SRC, os.path.normpath(os.path.join(_SRC, "..", "..", "..", "lib"))]

import json  # noqa: E402
import multiprocessing  # noqa: E402
import pickle  # noqa: E402
import subprocess  # noqa: E402
from concurrent.futures import ProcessPoolExecutor, as_completed  # noqa: E402

import numpy as np  # noqa: E402

import firing  # noqa: E402
import player  # noqa: E402
import wins  # noqa: E402
from gthrun import entry  # noqa: E402
from gthrun import results as RES  # noqa: E402

SEEDS = [0, 1, 2]
DEVICE = "cpu"
WORKERS = 2
EXPECTED_WALL_S = 1500
RESAMPLES = 10_000
RARE, OFTEN = 0.10, 0.50
"""plan.md's reading: `flip48` under the first and `turns15` over the second, or `flip48` over the second."""
FPS = player.GAME.fps

_worker = {}


def _start(states):
    with open(states, "rb") as f:
        _worker["wins"] = pickle.load(f)
    _worker["core"] = wins.harness().core()
    _worker["agents"] = firing.agents()
    _worker["keys"] = player.learn_keys(_worker["core"], next(iter(_worker["wins"].values()))["state"])


def _fight(job):
    arm, start, i, seed = job
    name = list(_worker["wins"])[i]
    f = firing.make(arm, i, seed, _worker["agents"])
    wait = firing.wait(i, seed)
    got = player.fight(_worker["core"], _worker["wins"][name]["state"], f["shots"], keys=_worker["keys"], path=f["path"], start=start, wait=wait)
    n = got["frames"] - wait
    s = n / FPS
    return {"arm": arm, "start": start, "win": i, "seed": seed, **got, "chosen_per_s": firing.rises(f["chosen"][: n // f["every"]]) / s, "seen_per_s": firing.rises(f["shots"][:n]) / s, "down": float(np.mean(f["chosen"][: n // f["every"]]))}


def fights(run):
    """Every fight's row, those already on disk included."""
    states = os.path.join(run.work, "wins.pkl")
    if not os.path.exists(states):
        found = wins.cut_all(wins.harness(), 1 if run.smoke else None)
        with open(states + ".part", "wb") as f:
            pickle.dump(found, f)
        os.replace(states + ".part", states)
    with open(states, "rb") as f:
        n = len(pickle.load(f))
    seeds = SEEDS[:1] if run.smoke else SEEDS
    jobs = [(arm, start, i, seed) for seed in seeds for i in range(n) for arm in firing.ARMS for start in player.STARTS if arm != "never" or seed == SEEDS[0]]
    path, rows = os.path.join(run.work, "fights.jsonl"), {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for r in map(json.loads, f):
                rows[r["arm"], r["start"], r["win"], r["seed"]] = r
    todo = [j for j in jobs if j not in rows]
    print("%d wins, %d fights, %d to play" % (n, len(jobs), len(todo)), flush=True)
    with ProcessPoolExecutor(WORKERS, mp_context=multiprocessing.get_context("spawn"), initializer=_start, initargs=(states,)) as pool, open(path, "a", encoding="utf-8") as f:
        for k, done in enumerate(as_completed([pool.submit(_fight, j) for j in todo]), 1):
            r = done.result()
            rows[r["arm"], r["start"], r["win"], r["seed"]] = r
            f.write(json.dumps(r) + "\n")
            f.flush()
            if k % 100 == 0:
                print("%d of %d" % (k, len(todo)), flush=True)
    return [rows[j] for j in jobs]


def ranged(rows, value):
    """(mean of ``value`` over the rows, its 95% range drawing whole recordings), or None without rows."""
    by = {}
    for r in rows:
        v = value(r)
        if v is not None:
            by.setdefault(r["win"], []).append(float(v))
    if not by:
        return None
    sums, counts = (np.array([f(v) for v in by.values()]) for f in (sum, len))
    draw = np.random.default_rng(0).integers(len(by), size=(RESAMPLES, len(by)))
    means = sums[draw].sum(1) / counts[draw].sum(1)
    return float(sums.sum() / counts.sum()), float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5)), int(counts.sum())


VALUES = {
    "killed": (lambda r: r["how"] == "killed", "share"), "kill_s": (lambda r: r["killed_at"] and r["killed_at"] / FPS, "s"), "parts": (lambda r: r["parts"], "parts of 3"), "points": (lambda r: r["points"], "points"),
    "last_form_left": (lambda r: 1.0 if r["last_form_left"] is None else r["last_form_left"], "share"), "by_lost_ships": (lambda r: r["by_lost_ships"], "share"), "ships_lost": (lambda r: r["ships_lost"], "ships"),
    "chosen_per_s": (lambda r: r["chosen_per_s"], "1/s"), "seen_per_s": (lambda r: r["seen_per_s"], "1/s"), "under": (lambda r: r["under"], "share"),
}


def measure(rows):
    out = {}
    for arm in firing.ARMS:
        for start in (None, *player.STARTS):
            mine = [r for r in rows if r["arm"] == arm and start in (None, r["start"])]
            for name, (value, unit) in VALUES.items():
                got = ranged(mine, value)
                if got is not None:
                    out["%s[%s%s]" % (name, arm, "" if start is None else "," + start)] = RES.metric(got[0], unit, got[3], (got[1], got[2], 0.95))
    return out


def reading(flip, turns):
    if flip < RARE and turns > OFTEN:
        return "The controls or the firing are the limit: a fire action that taps by itself comes first."
    if flip > OFTEN:
        return "Firing isn't the limit: look at position."
    return "In between: no reading, only the numbers."


def show(metrics):
    get = lambda name, arm: metrics.get("%s[%s]" % (name, arm), {}).get("value")  # noqa: E731
    pct = lambda v: "-" if v is None else "%.0f%%" % (100 * v)  # noqa: E731
    num = lambda v, form: "-" if v is None else form % v  # noqa: E731
    lines = ["| Arm | Killed in time | Range | Full power | Fresh ship | Time to the kill | Last form's health left | Of it, taken by lost ships | Ships lost | Big parts of 3 | Points | New presses a second: chosen | As the game saw them |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for arm in firing.ARMS:
        ci = metrics["killed[%s]" % arm]["ci"]
        lines.append("| `%s` | %s | %s to %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            arm, pct(get("killed", arm)), pct(ci["low"]), pct(ci["high"]), pct(get("killed", arm + ",full")), pct(get("killed", arm + ",fresh")), num(get("kill_s", arm), "%.0f s"), pct(get("last_form_left", arm)), pct(get("by_lost_ships", arm)),
            num(get("ships_lost", arm), "%.1f"), num(get("parts", arm), "%.1f"), num(get("points", arm), "%.0f"), num(get("chosen_per_s", arm), "%.1f"), num(get("seen_per_s", arm), "%.1f")))
    return lines


def main():
    args = entry.parser("The experiment in plan.md (run.sh's header lists the modes).").parse_args()
    run = entry.Run(__file__, args)
    if not args.resume:
        for name in ("fights.jsonl", "wins.pkl"):
            if os.path.exists(os.path.join(run.work, name)):
                os.remove(os.path.join(run.work, name))
    checks = entry.run_checks(run)
    entry.seed_all(SEEDS[0])
    rows = fights(run)
    if any(r["how"] == "killed" for r in rows if r["arm"] == "never"):
        raise SystemExit("a player that never fires killed the boss: the kill or the lost ships are counted wrongly")
    if any(r["how"] in ("lost", "cap") for r in rows):
        raise SystemExit("a fight ended without a kill or the boss leaving")
    metrics = measure(rows)
    reads = {s or "both": reading(*(metrics["killed[%s%s]" % (a, "," + s if s else "")]["value"] for a in (firing.FLIP48, firing.TURNS15))) for s in (None, *player.STARTS)}
    where = os.environ["TAP_CEILING_HARNESS"]
    git = lambda *a: subprocess.run(["git", "-C", where, *a], capture_output=True, text=True, check=True).stdout.strip()  # noqa: E731
    run.write(
        verdicts={}, metrics=metrics, seeds=SEEDS, device=DEVICE, checks=checks + ["- `never`: %d fights without a shot, 0 kills" % sum(r["arm"] == "never" for r in rows)], expected_wall_s=EXPECTED_WALL_S,
        other_commits=[{"repo": "game-transformer-harness", "sha": git("rev-parse", "HEAD"), "dirty": bool(git("status", "--porcelain", "--untracked-files=no"))}],
        extra={"reading": reads}, sections=[("The arms", show(metrics)), ("Reading", ["- %s: %s" % ({"both": "Both starts", "full": "Full power", "fresh": "Fresh ship"}[k], v) for k, v in reads.items()])],
    )
    print("\n".join(show(metrics)), json.dumps(reads, indent=1), sep="\n")


if __name__ == "__main__":
    main()
