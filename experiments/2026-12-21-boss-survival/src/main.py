"""The entry point behind run.sh for the experiment in plan.md. `--stage a` scores the reward `hold+scored`
on stored games (`hold.replays`, `hold.measures`, `hold.report`); the smoke does the same on a
made-up game (`smoke`). `--stage starts`, `shake` and `b` are stage B's (`boss.stage`). `scoring/` is copied from another experiment (`hold.pins`)."""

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

from scoring import experiment, sets, stages  # noqa: E402
from scoring.report import put_first  # noqa: E402

from hold import measures, pins, replays, report, reward, rule  # noqa: E402

SCAFFOLD = False
_freeze = RES.pip_freeze
RES.pip_freeze = lambda python: [no_folder(x) for x in _freeze(python)]
GAME = "gunbird"
REPO = os.path.dirname(_LIB)
RUNS = os.path.join(REPO, "runs", os.path.basename(os.path.dirname(_SRC)))
SEEDS = [experiment.SEED]  # the bootstraps'; the games' seeds are in scoring.sets
DEVICE = "cpu"
EXPECTED_WALL_S = 75 * 60  # from trial.py's rates; plan.md allows 90 min
SHARE_S = 90 * 60  # one run of stage A, plan.md "Budget"
NO_CHECKS_WHY = "src/checks/ has some"
stages.START_FREE_GB = stages.STOP_FREE_GB = 4.0  # plan.md, "Budget"; the brief keeps 4 GB free throughout

DEVIATIONS = [
    "Where the plan leaves the reward open: a stop ends when the clock has run %d frames without a still step between them, not %d in all since the stop began, so a stage that jerks along can't collect twice." % (reward.MOVED_ON, reward.MOVED_ON),
    "A2 and A5 count the fights at the first boss, the one the plan's figures are about. Section A2 also gives the share over every boss, and section A5 lists every fight. A boss that enters on the step that takes the last ship is not a fight.",
    "If no recorded win or no lost fight is found, A2 and A5 can't be judged, and the outcome is \"ask\" unless an earlier line applies. The plan has no line for that.",
    "If the ranking rule (A1) rejects neither of the two rewards known to be bad, the outcome is \"%s\": the plan's table has no line for that, but its text says that this experiment stops then." % rule.WEAK,
    "Stage 6 has no boss byte (`lib/gthrl/README.md`), so A3 doesn't know its boss: a stop there after a bomb or a lost ship counts for A3 even if its boss made it. Its fights are missing from every table, A2's \"every boss\" included. The first boss's numbers aren't affected.",
    "The plan also ends a stop when the whole game is cleared. Here only a rise of the stage count does: the last boss's kill at the end of loop 2 raises nothing, so its rest would be lost. I assume that no stored game gets that far.",
    "Recordings made after 2026-12-21 are left out: the folders they come from still grow, and a rerun must score the same games (`src/hold/recordings.json`).",
    "Recordings are replayed on the harness the agents' games were made with (%s), not on the scoring experiment's newer one, which only adds sound." % pins.HARNESS[:7],
    "The run stops when less than %.0f GB of disk is free." % stages.STOP_FREE_GB,
]

NOTES = [
    "Known before the run: a stage-6 stop of 16.9 s in one earlier recording ends by moving on, so A4 can't be 0. The user, before the run, on whether that alone holds stage B back: \"I don't think we need to fix the stage 6 pause right away. ... maybe we need to find a way to detect those, but I don't think it blocks the run.\" The rule and its outcome stay as they are. Any other case of A4 goes back to the user.",
    "The code's reviewer saw the length, cause and end of the stops in 18 of the games before the run, which is what A3 and A4 count. The fixes that followed changed no criterion.",
    "The pay for scoring steps and its limit were set after arithmetic on A2 had shown that no limit would fail it, and after a look at scoring steps and fight lengths in the trial's 23 credits (plan.md, \"Amendment 1\"). A2's worst case is therefore passed by design.",
]


def stage_a(work, *, spent, beat, cut=lambda chosen: chosen):
    """Builds the harness and the old code, then plays and replays the real games. ``cut``: takes
    games away (trial.py)."""
    watchdog = stages.Watchdog(work, spent=spent, limit_s=2 * SHARE_S)
    watchdog.before_start()
    st = stages.Stages(work, watchdog, beat=beat)
    w = sets.where()
    old_folder = "experiments/2026-12-12-gunbird-2x2/src"
    old = st.old_code(os.path.dirname(_LIB), sets.OLD_RESEARCH, ["lib", old_folder])
    harness = st.harness(w["harness"], pins.HARNESS)
    python = os.path.join(harness, "python")
    chosen = sets.SETS[GAME](os.path.join(work, "recordings"))
    chosen.recordings = pins.pinned(chosen.recordings)
    return replays.Replays(
        st, cut(chosen),
        play=([_SRC, os.path.join(old, old_folder), os.path.join(old, "lib"), python], w),
        read=([_SRC, _LIB, python], {**{k: w[k] for k in ("core", "rom", "system")}, "games": os.path.join(harness, "games")}),
    ).run()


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
    """The checks, in a process of their own: stage B's scheduler stays in this one for a day, without torch."""
    out = os.path.join(run.work, "checks.json")
    if os.path.exists(out):
        os.remove(out)
    code = subprocess.run([sys.executable, "-I", "-B", "-u", "-X", "utf8", os.path.abspath(__file__), "--checks", out] + (["--smoke"] if run.smoke else [])).returncode
    if code or not os.path.exists(out):
        sys.exit("the correctness checks failed (exit code %d)" % code)
    with open(out, encoding="utf-8") as f:
        return json.load(f)


def write_a(run, out, a, checks):
    """Stage A's results."""
    res = run.write(
        verdicts={}, metrics=report.metrics(a, RES.metric), seeds=SEEDS, device=DEVICE, checks=checks, expected_wall_s=EXPECTED_WALL_S, deviations=DEVIATIONS,
        notes=[*([] if run.smoke else NOTES), "Peak memory of the run and its workers: %.1f GB." % out.stages.watchdog.peak, "`src/scoring/` is copied from `2026-12-21-reward-offline-scoring` at %s." % pins.SCORER_COMMIT[:7]],
        sections=report.sections(a, out), extra=report.extra(a, out),
        reproduce_extra=["Stage A alone is `./run.sh --stage a`. The Mac's folders are found from `REWARD_SCORING_HOME` (default: the home folder): `src/scoring/sets.py`."],
    )
    put_first(os.path.join(run.out_dir, "results.md"), report.opening(a))
    tell_paths(run, ("results.json", "results.md"))
    print("%s: %s; results in %s (%.1f s over %d invocation(s))" % (run.id, a["outcome"], run.out_dir, res["wall_clock_s"], len(res["invocations"])))


def write_b(run, sched, outcome, why, memory, checks, device, a_folder):
    """Both stages' results: ``a_folder`` holds stage A's, kept beside them as stage-a.json and stage-a.md."""
    from boss import progress, scheduler, settings, stage
    from boss import report as R

    ctx = sched.ctx
    a = progress.read_json(os.path.join(a_folder, "results.json"))
    runs = R.gather(ctx)
    judged = R.judge(runs) if outcome == scheduler.DONE else None
    res = run.write(
        verdicts={}, metrics={**a["metrics"], **R.metrics(ctx, runs, judged, RES.metric)}, seeds=list(range(1, ctx.scale.pairs + 1)), device=device, checks=checks, expected_wall_s=settings.BUDGET_MIN * 60, memory=memory,
        deviations=settings.DEVIATIONS, notes=["Stage A's own report, with its deviations, is [stage-a.md](stage-a.md); its numbers are repeated in results.json."], sections=R.sections(ctx, runs, judged, progress.read_json(ctx.path("starts-ok.json"))),
        extra={"stage_a": a["stage_a"], **R.extra(runs, judged, outcome, why)}, other_commits=[harness_commit()],
        reproduce_extra=["Stage A alone is `./run.sh --stage a`, and only it is reproduced. Stage B: `./run.sh --stage starts --starts <folder>` on the Mac, then `--stage shake` and `--stage b` on TheaterPC with the arguments that `src/main.py` lists."],
    )
    first = ["Stage A: %s.%s" % (a["stage_a"]["outcome"], " Why: %s." % "; ".join(a["stage_a"]["why"]) if a["stage_a"]["why"] else "")]
    put_first(os.path.join(run.out_dir, "results.md"), first + R.opening(judged, why))
    stage.copy_stage_a(a_folder, run.out_dir)
    R.write_games(os.path.join(run.out_dir, R.GAMES_CSV), runs)
    tell_paths(run, ("results.json", "results.md", R.GAMES_CSV))
    print("%s: %s; results in %s (%.1f s)" % (run.id, outcome, run.out_dir, res["wall_clock_s"]))
    return runs, judged


def harness_dir():
    return os.environ.get("GTHRL_HARNESS_DIR") or os.path.join(REPO, "runs", "gthrl", "harness")


def harness_commit():
    """The harness that lib/gthrl/check.sh built."""
    git = lambda *a: subprocess.run(["git", "-C", harness_dir(), *a], capture_output=True, text=True, check=True).stdout.strip()  # noqa: E731
    return {"repo": "game-transformer-harness", "sha": git("rev-parse", "HEAD"), "dirty": bool(git("status", "--porcelain"))}


def stage_b(args):
    """`--stage shake` and `--stage b`, on TheaterPC."""
    from boss import settings, stage

    exp_dir = os.path.dirname(_SRC)
    os.makedirs(RUNS, exist_ok=True)
    if args.stage == "b":
        stage.refuse(args, exp_dir, RUNS, harness_commit())
    if args.stage == "shake":
        lines = os.path.join(RUNS, "shake-checks.json")
        if stage.run_main("--checks", lines):
            sys.exit("the correctness checks failed")
        sys.exit(stage.shake(args, exp_dir, RUNS, harness_commit()))
    run = entry.Run(__file__, args)
    checks = run_checks(run)
    d = stage.context_dict(args, os.path.join(run.work, "state"), "full", settings.BUDGET_MIN)
    sched, outcome, code, why, memory = stage.schedule(d, run.invocations.total_s, run.invocations.beat)
    if code:
        run.invocations.end()
        sys.exit(code)
    write_b(run, sched, outcome, why, memory, checks, args.device, args.stage_a)


def main():
    p = entry.parser("The reward `hold+scored` on stored games, and in training (run.sh's header lists the modes).")
    p.add_argument("--stage", choices=["a", "starts", "shake", "b"], default="a", help="a: the check on stored games; starts: cut the late starts (the Mac); shake: the shake-down, and b: the 12 runs (TheaterPC)")
    p.add_argument("--device", choices=("cpu", "cuda", "mps"), help="where stage B trains (shake, b)")
    p.add_argument("--data-dir", help="the harness's data folder (shake, b; starts: whose core cuts them)")
    p.add_argument("--rom-dir", help="the ROMs' folder (shake, b)")
    p.add_argument("--agents", help="the gamma run's runs, with <agent>/checkpoint.pt (shake, b)")
    p.add_argument("--starts", help="the start points' folder, outside the repo: they hold the game's memory (starts, shake, b)")
    p.add_argument("--stage-a", help="the folder with stage A's results.json and results.md (b)")
    p.add_argument("--ram-cap-gb", type=float, help="the most private memory all processes may take (shake, b; 24 on TheaterPC)")
    p.add_argument("--gates-clear", action="store_true", help="the supervisor has said that every gate before the 12 runs is clear (b)")
    for hidden in ("--trainer", "--checks", "--device-check", "--scenario"):
        p.add_argument(hidden, help=argparse.SUPPRESS)
    args = p.parse_args()
    if args.trainer:
        from boss import trainer

        sys.exit(trainer.main(args.trainer))
    if args.checks:
        if os.name == "nt":
            from checks import check_stages  # a copy, which `hold.pins` keeps as it is

            check_stages.run = lambda smoke: "skipped on Windows: stage A's limits kill a process group, and stage A runs on the Mac only"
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
    needs = {"starts": ("starts",), "shake": ("device", "data_dir", "rom_dir", "agents", "starts", "ram_cap_gb"), "b": ("device", "data_dir", "rom_dir", "agents", "starts", "stage_a", "ram_cap_gb")}
    missing = [n for n in needs.get(args.stage, ()) if not args.smoke and getattr(args, n) is None]
    if missing:
        p.error("--stage %s needs %s" % (args.stage, ", ".join("--" + n.replace("_", "-") for n in missing)))
    if not args.smoke and args.stage == "starts":
        from boss import stage

        stage.make_starts(os.path.abspath(args.starts), harness_dir(), args.data_dir and os.path.abspath(args.data_dir))
        return
    if not args.smoke and args.stage in ("shake", "b"):
        if args.stage == "b" and not args.exploratory:
            p.error("--stage b needs --exploratory: it isn't reproduced (plan.md, \"Budget\")")
        stage_b(args)
        return
    run = entry.Run(__file__, args)
    checks = run_checks(run)
    entry.seed_all(SEEDS[0])
    if run.smoke or not args.resume:
        experiment.clear(run.work)
    if run.smoke:
        import smoke

        out, a = smoke.run(run, _SRC, _LIB)
        write_a(run, out, a, checks)
        from boss import smoke as boss_smoke

        boss_smoke.run(run, checks, write_b)
        return
    out = stage_a(run.work, spent=run.invocations.total_s, beat=run.invocations.beat)
    checks.append("- in the run: %d stored games played again exactly; %d recordings replayed without a desync, each with the totals its player reported" % (len(out.exact), len(out.read_out)))
    write_a(run, out, measures.everything(out), checks)


if __name__ == "__main__":
    main()
