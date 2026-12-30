"""The entry point behind run.sh for the experiment in plan.md: the whole plan in its order (the default), a speed test of it, and more starts after its end. `copying.chain` does the steps."""

# lib/gthrun bootstrap: before importing torch, gthrun or anything from src/
import argparse
import dataclasses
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
EXPECTED_WALL_S = 23.5 * 3600
RAM_CAP_GB = 7.5
FOUND = "found.json"
"""What the run found, in its folder: `--stage more` goes on from it."""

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


def write(run, out, device, checks):
    """results.json and results.md, from what `chain` found."""
    from copying import chain, marks, plan

    metrics = {}
    for n, starts in out["starts"].items():
        for g in next(iter(starts.values())):
            metrics["closed_%s_%s" % (n, g)] = RES.metric(marks.mean(x[g] for x in starts.values()), "1", len(starts))
    read = out["read"]
    for name, key in (("lead_C_T", "main"), ("lead_B_T", "B"), ("lead_C_B", "helps")):
        if key in read:
            x = read[key]
            n = sum(len(out["starts"][k]) for k in name.split("_")[1:])
            metrics[name] = RES.metric(x["lead"], "1", n, None if x["low"] is None else (x["low"], x["high"], 0.95))
    metrics["trial_behind"] = RES.metric(out["trial"]["behind"], "1", 1)
    if "gap" in read:
        metrics["gap_T_T1"] = RES.metric(read["gap"]["behind"], "1", len(out["starts"][plan.T]) + len(out["starts"][plan.T1]))
    seeds = sorted({plan.TRIAL_START, plan.MEMORY_START, *(k for v in out["starts"].values() for k in v)})
    told = chain.told_read(read)
    rows = ["| Start | %s |" % " | ".join("%s %s" % (n, chain.NAMES[g]) for n in out["starts"] for g in plan.NETWORKS[n].games)]
    rows.append("|---" * (rows[0].count("|") - 1) + "|")
    for k in sorted({k for v in out["starts"].values() for k in v}):
        rows.append("| %d | %s |" % (k, " | ".join("%.3f" % out["starts"][n][k][g] if k in out["starts"][n] else "" for n in out["starts"] for g in plan.NETWORKS[n].games)))
    sections = [("Distance closed, by start", rows)] if out["starts"] else []
    reproduce = ["With `--device mps --teachers GAME=STATE ... --data-dir <the harness's data folder> --rom-dir <the ROMs>`, and the stored games under `runs/%s/games/`. No second run is planned (plan.md, \"Tolerances\")." % run.id]
    run.write(verdicts={}, metrics=metrics, seeds=seeds, device=device, checks=checks, expected_wall_s=EXPECTED_WALL_S, extra={"copying": chain.dumps(out)}, other_commits=[harness_commit()], sections=sections, reproduce_extra=reproduce)
    put_first(os.path.join(run.out_dir, "results.md"), told)
    here = [name for name in ("results.json", "results.md") for text in [open(os.path.join(run.out_dir, name), encoding="utf-8").read()] if os.path.expanduser("~") in text or REPO in text]  # noqa: SIM115
    if here:
        message = "%s name this machine's folders" % here
        if run.smoke:
            raise AssertionError(message)
        print("WARNING: %s, which CI refuses" % message, flush=True)
    print(told, flush=True)


def real(args):
    """The plan, its speed test, or more starts, on the real games."""
    from boss import progress
    from copying import chain, child, marks, plan

    speed, more, rehearsal = args.stage == "speed", args.stage == "more", args.rehearse
    name = "speed" if speed else "rehearsal" if rehearsal else "full"
    prov = RES.provenance(os.path.dirname(_SRC))
    runs = os.path.join(REPO, "runs", os.path.basename(os.path.dirname(_SRC)))
    root = os.path.join(runs, name)
    if prov[1] and name == "full":
        raise SystemExit("the run may not begin: there are uncommitted changes: %s" % "; ".join(prov[3][:5]))
    scale = plan.SCALES[name]
    if more and not os.path.exists(os.path.join(root, FOUND)):
        raise SystemExit("--stage more goes on from a run that has ended, and there is none")
    args.smoke = rehearsal  # its results stay with the smoke's
    ledger = os.path.join(runs, *(["smoke"] if rehearsal else []), "invocations.jsonl")
    if rehearsal and not os.path.exists(root) and os.path.exists(ledger):
        os.remove(ledger)  # the smoke's
    log = child.logger(os.path.join(root, "log.txt"))
    r = chain.Runner(runs, root, os.path.join(runs, "data"), job_of(args, name, prov, args.games or os.path.join(runs, "games")), command("--child"), log)
    r.listen()
    why, code = "done", 0
    try:
        checks = entry.run_checks(argparse.Namespace(src=_SRC, smoke=False)) if not speed else []
        if rehearsal:  # it goes on whatever so few updates give
            marks.STOP_AT, marks.TOO_FAR = {}, float("inf")
        if speed:
            r.prepared()
            rates = {"today": plan.RATE, "squares": plan.RATE}
            steps = [plan.start_step(scale, plan.SPEED_START, (plan.T, plan.C, plan.T1), rates, "speed"), plan.trial_step(scale, plan.T1), plan.trial_step(scale, plan.B1)]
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
        if more:
            out = chain.further(scale, chain.loads(progress.read_json(r.at(FOUND))), args.networks, args.starts, r.do, r.say)
        else:
            out = chain.whole(scale, r.do, r.say, args.ram_cap_gb)
            if os.path.exists(r.at(FOUND)):
                out = chain.with_further(scale, out, progress.read_json(r.at(FOUND)), r.do, r.say)
        progress.write_json(r.at(FOUND), chain.dumps(out))
        write(run, out, args.device, checks)
        why = "the outcome: %s" % out["read"]["outcome"]
        r.say("outcome", chain.told_read(out["read"]))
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
    write(run, out, "cpu", checks)
    print("the smoke passed: %s" % whole.told(out), flush=True)


def main():
    if len(sys.argv) == 3 and sys.argv[1] in ("--child", "--smoke-child"):
        from copying import child
        from copying import smoke as whole

        sys.exit((child.main if sys.argv[1] == "--child" else whole.child_main)(sys.argv[2]))
    p = entry.parser("Whether a transformer that is told its game copies three teachers better than today's network (run.sh's header lists the modes).")
    p.add_argument("--stage", choices=["all", "speed", "more"], default="all", help="all: the plan, from where it stopped; speed: 60 updates of each kind of step; more: further starts of --networks after its end")
    p.add_argument("--rehearse", action="store_true", help="the same with a few updates: every step of the real thing in some minutes, its results only under runs/<id>/")
    p.add_argument("--networks", nargs="+", choices=["B", "B1", "T1"], help="which (more)")
    p.add_argument("--starts", nargs="+", type=int, help="which starts of them (more)")
    p.add_argument("--teachers", nargs="*", metavar="GAME=STATE", help="for each game the state folder of the training that made its teacher")
    p.add_argument("--games", metavar="FOLDER", help="the teachers' stored games, a folder for each game (default: runs/<id>/games)")
    p.add_argument("--device", choices=("cpu", "mps"), help="where it trains")
    p.add_argument("--data-dir", help="the harness's data folder: the cores")
    p.add_argument("--rom-dir", help="the ROMs' folder")
    p.add_argument("--ram-cap-gb", type=float, default=RAM_CAP_GB, help="the most private memory all its processes may take (default: %(default)s)")
    args = p.parse_args()
    if args.smoke:
        return smoke(args)
    needs = ("teachers", "device", "data_dir", "rom_dir") + (("networks", "starts") if args.stage == "more" else ())
    missing = [n for n in needs if not getattr(args, n)]
    if missing:
        p.error("it needs %s" % ", ".join("--" + n.replace("_", "-") for n in missing))
    sys.exit(real(args))


if __name__ == "__main__":
    main()
