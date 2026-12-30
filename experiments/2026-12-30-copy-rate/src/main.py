"""The entry point behind run.sh for the experiment in plan.md: the whole plan in its order (the default), and a speed test of it. `copying.chain` does the steps."""

# lib/gthrun bootstrap: before importing torch, gthrun or anything from src/
import argparse
import csv
import dataclasses
import glob
import json
import os
import re
import subprocess
import sys

if not os.environ.get("CUBLAS_WORKSPACE_CONFIG"):  # unset or empty
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"  # gthrun.resume.CUBLAS_WORKSPACE
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
_SRC = os.path.dirname(os.path.realpath(__file__))
_LIB = os.path.normpath(os.path.join(_SRC, "..", "..", "..", "lib"))
sys.path[:0] = [_SRC, _LIB]

from gthrun import entry  # noqa: E402
from gthrun import results as RES  # noqa: E402

SCAFFOLD = False
REPO = os.path.dirname(_LIB)
RAM_CAP_GB = 7.5

_freeze = RES.pip_freeze
RES.pip_freeze = lambda python: [re.sub(r"file:\S*?([^/\\\s]+)[/\\]*(?=$|\s)", r"builds/\1", x) for x in _freeze(python)]  # without this machine's folders


def harness_commit():
    """The harness that lib/gthrl/check.sh built."""
    folder = os.environ.get("GTHRL_HARNESS_DIR") or os.path.join(REPO, "runs", "gthrl", "harness")
    git = lambda *a: subprocess.run(["git", "-C", folder, *a], capture_output=True, text=True, check=True).stdout.strip()  # noqa: E731
    return {"repo": "game-transformer-harness", "sha": git("rev-parse", "HEAD"), "dirty": bool(git("status", "--porcelain"))}


def command(what):
    return [sys.executable, "-I", "-B", "-u", "-X", "utf8", os.path.realpath(__file__), what]


def pairs(items):
    """{game: folder} of "game=folder" arguments, one for every game of the plan."""
    from copying import plan

    out = dict(x.split("=", 1) for x in items or [])
    if set(out) != set(plan.GAMES) or not all(map(os.path.isdir, out.values())):
        raise SystemExit("--teachers: one game=folder for each of %s, and the folders must be there" % ", ".join(plan.GAMES))
    return {g: os.path.abspath(p) for g, p in out.items()}


def job_of(args, scale, prov, games):
    """What the steps' processes need (`copying.child`)."""
    from boss import env, settings
    from copying import plan

    folders = {g: os.path.join(os.path.abspath(games), g) for g in plan.GAMES}
    specs = {g: env.Spec.of(g, settings.PROTOCOL, os.path.abspath(args.data_dir), os.path.abspath(args.rom_dir)) for g in plan.GAMES}
    return {
        "scale": scale, "device": args.device, "threads": 0, "ram_cap_gb": args.ram_cap_gb, "specs": {g: {**dataclasses.asdict(s), "protocol": dict(s.protocol)} for g, s in specs.items()}, "folders": folders,
        "binding": {"inputs": prov[2], "dirty": prov[1], "device": args.device}, "teachers": pairs(args.teachers), "taught": plan.TEACHERS, "stored": plan.STORED, "yardstick": plan.YARDSTICK,
    }


def put_first(path, text):
    """Puts the outcome under results.md's title."""
    with open(path, encoding="utf-8") as f:
        title, rest = f.read().split("\n", 1)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("%s\n\n%s\n%s" % (title, text.replace("\n", "\n\n"), rest))


def curves(steps, path):
    """Every look of every step under the folder ``steps``, as a small table beside the results: the runs' folder isn't kept."""
    rows = []
    for name in sorted(glob.glob(os.path.join(steps, "*", "reading.json"))):
        with open(name, encoding="utf-8") as f:
            nets = json.load(f)["networks"]
        with open(os.path.join(os.path.dirname(name), "curve.jsonl"), encoding="utf-8") as f:
            for x in map(json.loads, f):
                rows += [[os.path.basename(os.path.dirname(name)), nets[k]["network"], "%g" % nets[k]["rate"], x["update"], g, x["distance"][k][g], c] for k, by in x["closed"].items() for g, c in by.items()]
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["step", "network", "learning_rate", "updates", "game", "distance", "closed"])
        w.writerows(rows)
    return len(rows)


def write(run, out, device, checks, steps):
    """results.json, results.md and curves.csv, from what `chain` found. ``steps``: the folder of its steps."""
    from copying import chain, marks, plan

    metrics, read, name = {}, out["read"], lambda label: label.replace("-0.", "_r")
    for n, starts in out["starts"].items():
        for g in next(iter(starts.values())):
            metrics["closed_%s_%s" % (name(n), g)] = RES.metric(marks.mean(x[g] for x in starts.values()), "1", len(starts))
    ranged = lambda x: RES.metric(x["mean"], "1", len(x["by_start"]), None if x["low"] is None else (x["low"], x["high"], 0.95))  # noqa: E731
    for r, x in read["gaps"].items():
        metrics[name("gap-" + r)], metrics[name("left_ratio-" + r)] = ranged(x), RES.metric(x["ratio"], "1", len(x["by_start"]))
    metrics["gap_shrinks"] = ranged(read["shrinks"])
    seeds = sorted({plan.MEMORY_START, *(k for v in out["starts"].values() for k in v)})
    told = chain.told_out(out)
    games = [(n, g) for n, v in out["starts"].items() for g in next(iter(v.values()))]
    rows = ["| Start | %s |" % " | ".join("%s, %s" % (n, chain.NAMES[g]) for n, g in games), "|---" * (len(games) + 1) + "|"]
    rows += ["| %d | %s |" % (k, " | ".join("%.3f" % out["starts"][n][k][g] for n, g in games)) for k in sorted(next(iter(out["starts"].values())))]
    sections = [("Distance closed, by start", rows)] if out["starts"] else []
    took = []
    for name in glob.glob(os.path.join(steps, "*", "reading.json")):
        with open(name, encoding="utf-8") as f:
            took.append(json.load(f)["seconds"])
    sections.append(("Curves", ["Every look of every step is in curves.csv: %d rows." % curves(steps, os.path.join(run.out_dir, "curves.csv"))]))
    reproduce = ["With `--device mps --teachers GAME=STATE ... --data-dir <the harness's data folder> --rom-dir <the ROMs>`, and the stored games under `runs/%s/games/`. No second run is planned (plan.md, \"Tolerances\")." % run.id]
    run.write(verdicts={}, metrics=metrics, seeds=seeds, device=device, checks=checks, deviations=[out["late"]] if out["late"] else [], expected_wall_s=round(sum(took)), extra={"copying": chain.dumps(out)}, other_commits=[harness_commit()], sections=sections, reproduce_extra=reproduce)
    put_first(os.path.join(run.out_dir, "results.md"), told)
    here = [name for name in ("results.json", "results.md") for text in [open(os.path.join(run.out_dir, name), encoding="utf-8").read()] if os.path.expanduser("~") in text or REPO in text]  # noqa: SIM115
    if here:
        message = "%s name this machine's folders" % here
        if run.smoke:
            raise AssertionError(message)
        print("WARNING: %s, which CI refuses" % message, flush=True)
    print(told, flush=True)


def real(args):
    """The plan, or its speed test, on the real games."""
    from boss import progress
    from copying import chain, child, plan

    speed, rehearsal = args.stage == "speed", args.rehearse
    name = "speed" if speed else "rehearsal" if rehearsal else "full"
    prov = RES.provenance(os.path.dirname(_SRC))
    runs = os.path.join(REPO, "runs", os.path.basename(os.path.dirname(_SRC)))
    root = os.path.join(runs, name)
    with open(os.path.join(os.path.dirname(_SRC), "plan.md"), encoding="utf-8") as f:
        if name == "full" and not re.search(r"(?m)^approved: *\S", f.read().split("\n---", 1)[0]):
            raise SystemExit("the run may not begin: plan.md isn't approved")
    if prov[1] and name == "full":
        raise SystemExit("the run may not begin: there are uncommitted changes: %s" % "; ".join(prov[3][:5]))
    scale = plan.SCALES[name]
    args.smoke = rehearsal  # its results stay with the smoke's
    ledger = os.path.join(runs, *(["smoke"] if rehearsal else []), "invocations.jsonl")
    if rehearsal and not os.path.exists(root) and os.path.exists(ledger):
        os.remove(ledger)  # the smoke's
    log = child.logger(os.path.join(root, "log.txt"))
    r = chain.Runner(runs, root, os.path.join(runs, "data"), job_of(args, name, prov, args.games or os.path.join(runs, "games")), command("--child"), log, None if speed or rehearsal else plan.LIMIT_H * 3600)
    r.listen()
    why, code = "done", 0
    try:
        checks = entry.run_checks(argparse.Namespace(src=_SRC, smoke=False)) if not speed else []
        if speed:
            r.prepared()
            steps = plan.start_steps(scale, plan.SPEED_START, prefix="speed")
            for s in steps:
                out = r.do(s)
                log("%s: %.1f s for %d updates; peak %.2f GB" % (s.name, out["seconds"], out["updates"], out["memory_gb"]["peak"]))
            return 0
        args.resume = os.path.exists(ledger)
        run = entry.Run(__file__, args)
        last = [0.0]

        def beat():
            now = os.stat(r.at("beat")).st_mtime if os.path.exists(r.at("beat")) else 0.0
            if now - last[0] > 300:
                last[0] = now
                run.invocations.beat()

        r.waited = beat
        r.prepared()
        fits = r.at("together.json")
        out = chain.whole(scale, r.do, r.say, args.ram_cap_gb, progress.read_json(fits) if os.path.exists(fits) else None, lambda together: progress.write_json(fits, together))
        progress.write_json(r.at("found.json"), chain.dumps(out))
        write(run, out, args.device, checks, r.at("steps"))
        why, code = "%sthe outcome: %s; %s" % (out["late"] + " " if out["late"] else "", out["read"]["gap_word"], out["read"]["rate_word"]), 1 if out["late"] else 0
        r.say("outcome", chain.told_out(out))
    except chain.Over as e:
        why, code = str(e), 0 if e.by_hand else 1
    except BaseException as e:
        why, code = "%s: %s" % (type(e).__name__, e), 1
        raise
    finally:
        r.over(why, code)
    return code


def smoke(args):
    from copying import smoke as whole

    run = entry.Run(__file__, args)
    checks = entry.run_checks(run)
    out = whole.run(os.path.join(run.work, "copying"), command("--smoke-child"))
    write(run, out, "cpu", checks, os.path.join(run.work, "copying", "run", "steps"))
    print("the smoke passed: %s" % whole.told(out), flush=True)


def main():
    if len(sys.argv) == 3 and sys.argv[1] in ("--child", "--smoke-child"):
        from copying import child
        from copying import smoke as whole

        sys.exit((child.main if sys.argv[1] == "--child" else whole.child_main)(sys.argv[2]))
    p = entry.parser("Whether a better learning rate shrinks Gunhed's gap (run.sh's header lists the modes).")
    p.add_argument("--stage", choices=["all", "speed"], default="all", help="all: the plan, from where it stopped; speed: 60 updates of a start")
    p.add_argument("--rehearse", action="store_true", help="the same with a few updates: every step of the real thing in some minutes, its results only under runs/<id>/")
    p.add_argument("--teachers", nargs="*", metavar="GAME=STATE", help="for each game the state folder of the training that made its teacher")
    p.add_argument("--games", metavar="FOLDER", help="the teachers' stored games, a folder for each game (default: runs/<id>/games)")
    p.add_argument("--device", choices=("cpu", "mps"), help="where it trains")
    p.add_argument("--data-dir", help="the harness's data folder: the cores")
    p.add_argument("--rom-dir", help="the ROMs' folder")
    p.add_argument("--ram-cap-gb", type=float, default=RAM_CAP_GB, help="the most private memory all its processes may take (default: %(default)s)")
    args = p.parse_args()
    if args.smoke:
        return smoke(args)
    needs = ("teachers", "device", "data_dir", "rom_dir")
    missing = [n for n in needs if not getattr(args, n)]
    if missing:
        p.error("it needs %s" % ", ".join("--" + n.replace("_", "-") for n in missing))
    sys.exit(real(args))


if __name__ == "__main__":
    main()
