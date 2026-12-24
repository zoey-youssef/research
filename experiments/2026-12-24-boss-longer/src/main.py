"""The entry point behind run.sh for the experiment in plan.md: `--stage before`, `shake`, `train`, `along` (while it trains) and `grade`, in this order (`boss.stage`).
`before` is what is reproduced. The smoke does all of it on a made-up game. The code is copied from 2026-12-23-boss-coupling."""

# lib/gthrun bootstrap: before importing torch, gthrun or anything from src/
import argparse
import json
import os
import re
import subprocess
import sys
import types

if not os.environ.get("CUBLAS_WORKSPACE_CONFIG"):  # unset or empty
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"  # gthrun.resume.CUBLAS_WORKSPACE
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
_SRC = os.path.dirname(os.path.abspath(__file__))
_LIB = os.path.normpath(os.path.join(_SRC, "..", "..", "..", "lib"))
sys.path[:0] = [_SRC, _LIB]

from gthrun import entry  # noqa: E402
from gthrun import results as RES  # noqa: E402

SCAFFOLD = False
_freeze = RES.pip_freeze
RES.pip_freeze = lambda python: [no_folder(x) for x in _freeze(python)]
REPO = os.path.dirname(_LIB)
RUNS = os.path.join(REPO, "runs", os.path.basename(os.path.dirname(_SRC)))
SEEDS = [0]  # the games' own seeds are in boss.games
DEVICE = "cpu"
EXPECTED_WALL_S = 13 * 60  # of `before`, which is what is reproduced
NO_CHECKS_WHY = "src/checks/ has some"


def no_folder(line):
    """A `pip freeze` line without this machine's folders: a package built from a folder keeps the folder's name only."""
    return re.sub(r"file:\S*?([^/\\\s]+)[/\\]*(?=$|\s)", r"builds/\1", line)


def local_paths(folder, names=("results.json", "results.md")):
    """The places in the results' files that name a folder of this machine, which the repo may not have."""
    out, here = [], [p for p in (os.path.expanduser("~"), REPO) if len(p) > 3]
    for name in names:
        with open(os.path.join(folder, name), encoding="utf-8") as f:
            text = f.read().replace("\\\\", "/").replace("\\", "/")
        found = re.findall(r"(?:file:|(?<![\w.])/(?:Users|home|private)/|\b[A-Za-z]:/)[^\s\"')`]*", text) + [p for p in here if p.replace("\\", "/") in text]
        out += ["%s: %s" % (name, x) for x in found]
    return out


def tell_paths(run, names):
    """Fails a smoke, and warns after a full run: its numbers are worth more than the line that needs an edit."""
    found = local_paths(run.out_dir, names)
    if found and run.smoke:
        raise AssertionError("the results name this machine's folders: %s" % found[:5])
    if found:
        print("WARNING: the results name this machine's folders, which CI refuses: %s" % found[:5], flush=True)


def run_checks(run):
    """The checks, in a process of their own: the training's scheduler stays in this one, without torch."""
    out = os.path.join(run.work, "checks.json")
    if os.path.exists(out):
        os.remove(out)
    code = subprocess.run([sys.executable, "-I", "-B", "-u", "-X", "utf8", os.path.abspath(__file__), "--checks", out] + (["--smoke"] if run.smoke else [])).returncode
    if code or not os.path.exists(out):
        sys.exit("the correctness checks failed (exit code %d)" % code)
    with open(out, encoding="utf-8") as f:
        return json.load(f)


def put_first(path, paragraphs):
    """Puts paragraphs under results.md's title."""
    with open(path, encoding="utf-8") as f:
        title, rest = f.read().split("\n", 1)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("%s\n\n%s\n%s" % (title, "\n\n".join("**%s**" % p for p in paragraphs), rest))


REPRODUCE = ["Only the games of the stored runs at 2M steps are reproduced: `./run.sh --stage before`. The rest, with the arguments that `src/main.py` lists: `--stage shake` and `--stage train --exploratory --gates-clear` on TheaterPC, `--stage along` on the Mac while it trains, and `--stage grade --exploratory` there with the copied results."]


def write_before(run, reach, checks):
    """The results of `before`: how often the stored runs reach the last form at 2M steps."""
    from boss import report as R

    unchanged = R.stored(reach, [n[: -len("-2M")] for n in reach])
    res = run.write(verdicts={}, metrics=R.metrics({}, RES.metric, unchanged), seeds=SEEDS, device=DEVICE, checks=checks, expected_wall_s=EXPECTED_WALL_S, sections=[("The games from the middle of the fight", R.reach_table(unchanged))], extra={"before": unchanged}, other_commits=[harness_commit()], reproduce_extra=REPRODUCE)
    put_first(os.path.join(run.out_dir, "results.md"), ["The two stored runs have played from their 2M snapshots, and nothing has trained yet."])
    tell_paths(run, ("results.json", "results.md"))
    print("%s: %s; results in %s (%.1f s)" % (run.id, {n: r["reached"] for n, r in unchanged.items()}, run.out_dir, res["wall_clock_s"]))


def write_training(run, ctx, found, before, trained, checks, places):
    """The whole experiment's results. ``ctx``: over the state folder the training left; ``found``: `games.after`'s; ``before`` and ``trained``: the files of the
    two stages before; ``places``: {kind: `games.places_of`'s}."""
    from boss import games, settings
    from boss import report as R

    runs = R.gather(ctx, found)
    judged = R.judge(runs)
    res = run.write(
        verdicts={}, metrics=R.metrics(runs, RES.metric), seeds=sorted({pair for _, pair in ctx.runs}), device=DEVICE, checks=checks, expected_wall_s=EXPECTED_WALL_S, deviations=settings.DEVIATIONS, notes=R.where(trained, before),
        sections=R.sections(ctx, runs, judged), extra=R.extra(runs, judged, before, trained), other_commits=[harness_commit()], reproduce_extra=REPRODUCE,
    )
    # The card belongs to the training, which ran elsewhere; `run.write` only knows this machine, which has none.
    res["env"]["gpu"] = trained["env"]["gpu"] and "%s (the training's machine)" % trained["env"]["gpu"]
    RES.save_json(os.path.join(run.out_dir, "results.json"), res)
    put_first(os.path.join(run.out_dir, "results.md"), R.opening(judged))
    R.write_games(os.path.join(run.out_dir, R.GAMES_CSV), runs, places)
    tell_paths(run, ("results.json", "results.md", R.GAMES_CSV))
    print("%s: %s; results in %s (%.1f s)" % (run.id, judged["result"], run.out_dir, res["wall_clock_s"]))
    return runs, judged


def harness_dir():
    return os.environ.get("GTHRL_HARNESS_DIR") or os.path.join(REPO, "runs", "gthrl", "harness")


def harness_commit():
    """The harness that lib/gthrl/check.sh built."""
    git = lambda *a: subprocess.run(["git", "-C", harness_dir(), *a], capture_output=True, text=True, check=True).stdout.strip()  # noqa: E731
    return {"repo": "game-transformer-harness", "sha": git("rev-parse", "HEAD"), "dirty": bool(git("status", "--porcelain"))}


def training(args):
    """`--stage shake` and `--stage train`, on TheaterPC."""
    from boss import settings, stage

    exp_dir = os.path.dirname(_SRC)
    os.makedirs(RUNS, exist_ok=True)
    if args.stage == "shake":
        if stage.run_main("--checks", os.path.join(RUNS, "shake-checks.json")):
            sys.exit("the correctness checks failed")
        sys.exit(stage.shake(args, exp_dir, RUNS, harness_commit()))
    stage.refuse(args, exp_dir, RUNS, harness_commit())
    run = entry.Run(__file__, args)
    checks = run_checks(run)
    d = stage.context_dict(args, os.path.join(run.work, "state"), "full", settings.BUDGET_MIN)
    sched, _, code, _, memory = stage.schedule(d, run.invocations.total_s, run.invocations.beat)
    run.invocations.end()
    if code:
        sys.exit(code)
    finish_training(run, sched.ctx, memory, checks)


def finish_training(run, ctx, memory, checks):
    """What the Mac needs to grade the runs, beside the state folder."""
    from boss import stage

    env = RES.env_block(ctx.d["device"], memory, RES.pip_freeze(sys.executable))
    stage.pack(ctx, prov=run.invocations.records()[0]["prov"], env=env, invocations=run.invocations.summary(), checks=checks, harness=harness_commit(), out=os.path.dirname(ctx.state))
    print("trained: copy %s and the state folder beside it to the Mac, for --stage grade" % stage.TRAINING, flush=True)


def before(args, run, checks):
    """`--stage before`, on the Mac."""
    from boss import stage

    code, reach = stage.before(args, os.path.dirname(_SRC), RUNS, harness_commit())
    if code:
        run.invocations.end()
        sys.exit(code)
    checks.append("- in the run: the stored runs' 2M snapshots reached the last form in as many of the 300 games as in 2026-12-23-boss-coupling (54 and 38)")
    write_before(run, reach, checks)


def grade(args):
    """`--stage grade`, on the Mac: the trained agents' games, and the results of the whole experiment."""
    from boss import context, games, stage

    found, trained = stage.before_grading(args, os.path.dirname(_SRC), RUNS, harness_commit())
    run = entry.Run(__file__, args)
    checks = run_checks(run)
    try:
        of, played = stage.grade(args, RUNS, trained, spent=run.invocations.total_s, beat=run.invocations.beat)
    except games.Stop as e:
        run.invocations.end()
        print("stopped: %s" % e, flush=True)
        sys.exit(e.code)
    ctx = context.Context(stage.context_dict(args, os.path.join(RUNS, "games"), "full", 0))
    write_training(run, of, played, found, trained, checks, {k: games.places_of(ctx, k) for k in (games.REACH, games.FIXED)})


def main():
    p = entry.parser("The two whole-fight practice runs, trained on to 6M steps at a held learning rate (run.sh's header lists the modes).")
    p.add_argument("--stage", choices=["before", "shake", "train", "along", "grade"], default="before", help="before: the games of the stored runs at 2M steps (the Mac); shake: the shake-down, and train: the runs (TheaterPC); along: the games of the snapshots so far, while it trains, and grade: all the rest and the results (the Mac)")
    p.add_argument("--device", choices=("cpu", "cuda", "mps"), help="where it trains (shake, train)")
    p.add_argument("--data-dir", help="the harness's data folder: the cores")
    p.add_argument("--rom-dir", help="the ROMs' folder")
    p.add_argument("--agents", help="the gamma run's runs, with <agent>/checkpoint.pt")
    p.add_argument("--stored", help="the state folder of 2026-12-23-boss-coupling's training, which is only read: the runs' checkpoints and logs (shake, train), or their snapshots and probe.npy (the Mac's stages)")
    p.add_argument("--form", help="the picture of the boss's last form, a .npy outside the repo (the Mac's stages)")
    p.add_argument("--starts", help="the start points' folder, outside the repo: they hold the game's memory")
    p.add_argument("--before", help="the folder with before.json, from the Mac's runs/<id>/games/ (shake, train)")
    p.add_argument("--trained", help="the folder with the training's training.json and state/, copied from TheaterPC's runs/<id>/ (grade); for along the state/ alone, with probe.npy and the snapshots so far")
    p.add_argument("--ram-cap-gb", type=float, help="the most private memory all processes may take (shake, train; 24 on TheaterPC)")
    p.add_argument("--gates-clear", action="store_true", help="the supervisor has said that every gate before the runs is clear (train)")
    for hidden in ("--trainer", "--checks", "--device-check", "--scenario"):
        p.add_argument(hidden, help=argparse.SUPPRESS)
    args = p.parse_args()
    if args.trainer:
        from boss import trainer

        sys.exit(trainer.main(args.trainer))
    if args.checks:
        with open(args.checks + ".part", "w", encoding="utf-8") as f:
            json.dump(entry.run_checks(types.SimpleNamespace(src=_SRC, smoke=args.smoke)), f)
        os.replace(args.checks + ".part", args.checks)
        return
    if args.device_check:
        from boss import device

        print("device check: %s" % device.run(args.device_check), flush=True)
        return
    if args.scenario:
        from boss import smoke as boss_smoke

        sys.exit(boss_smoke.scenario_process(args.scenario))
    always = ("data_dir", "rom_dir", "starts", "agents")
    always = (*always, "stored")
    pc, mac = ("device", *always, "before", "ram_cap_gb"), (*always, "form")
    needs = {"before": mac, "shake": pc, "train": pc, "along": (*mac, "trained"), "grade": (*mac, "trained")}
    missing = [n for n in needs[args.stage] if not args.smoke and getattr(args, n) is None]
    if missing:
        p.error("--stage %s needs %s" % (args.stage, ", ".join("--" + n.replace("_", "-") for n in missing)))
    if not args.smoke and args.stage != "before":
        if args.stage == "along":
            from boss import stage

            sys.exit(stage.along(args, os.path.dirname(_SRC), RUNS, harness_commit()))
        if args.stage in ("train", "grade") and not args.exploratory:
            p.error("--stage %s needs --exploratory: it isn't reproduced (plan.md, \"Tolerances\")" % args.stage)
        {"grade": grade}.get(args.stage, training)(args)
        return
    run = entry.Run(__file__, args)
    checks = run_checks(run)
    entry.seed_all(SEEDS[0])
    if run.smoke:
        from boss import smoke as boss_smoke

        boss_smoke.run(run, checks, write_before, finish_training, write_training)
        return
    before(args, run, checks)


if __name__ == "__main__":
    main()
