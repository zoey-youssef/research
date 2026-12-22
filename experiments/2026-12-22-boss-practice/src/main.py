"""The entry point behind run.sh for the experiment in plan.md. `--stage score` scores the reward of `later+kill` on stored
games (`hold.replays`, `hold.measures`) and on practice games (`boss.practice`), by the rule in `hold.kill`. `--stage shake` and `train` are
the training's (`boss.stage`). The smoke does all of it on a made-up game. The code is copied from 2026-12-21-boss-survival at 4ffe9b5d;
`scoring/` is from another experiment (`hold.pins`)."""

# lib/gthrun bootstrap: before importing torch, gthrun or anything from src/
import argparse
import json
import os
import re
import shutil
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

from hold import kill, measures, pins, replays  # noqa: E402

SCAFFOLD = False
_freeze = RES.pip_freeze
RES.pip_freeze = lambda python: [no_folder(x) for x in _freeze(python)]
GAME = "gunbird"
REPO = os.path.dirname(_LIB)
RUNS = os.path.join(REPO, "runs", os.path.basename(os.path.dirname(_SRC)))
SEEDS = [experiment.SEED]  # the bootstraps'; the games' seeds are in scoring.sets
DEVICE = "cpu"
EXPECTED_WALL_S = 100 * 60  # of the scoring, which is what is reproduced: 85 min measured for the stored games, 15 for A6
SHARE_S = 100 * 60  # plan.md, "Budget"
NO_CHECKS_WHY = "src/checks/ has some"
stages.START_FREE_GB = stages.STOP_FREE_GB = 4.0  # plan.md, "When it stops"

DEVIATIONS = [
    "A1 also fails if the ranking rule rejects neither of the two rewards known to be bad: it says nothing then. The plan's table has no line for that; the old rule had.",
    "A game in A6 ends at its first clear. The recorded kill is counted from the same row of the recording by the same counter as training's.",
    "Recordings made after 2026-12-21 are left out: the folders they come from still grow, and a rerun must score the same games (`src/hold/recordings.json`).",
    "Recordings are replayed on the harness the agents' games were made with (%s). A6's practice games run on the harness that trains." % pins.HARNESS[:7],
    "The run stops when less than %.0f GB of disk is free." % stages.STOP_FREE_GB,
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
    """The checks, in a process of their own: the training's scheduler stays in this one, without torch."""
    out = os.path.join(run.work, "checks.json")
    if os.path.exists(out):
        os.remove(out)
    code = subprocess.run([sys.executable, "-I", "-B", "-u", "-X", "utf8", os.path.abspath(__file__), "--checks", out] + (["--smoke"] if run.smoke else [])).returncode
    if code or not os.path.exists(out):
        sys.exit("the correctness checks failed (exit code %d)" % code)
    with open(out, encoding="utf-8") as f:
        return json.load(f)


def practice_games(d, work, lost, tables, *, watchdog, beat, **how):
    """A6's games: [`boss.practice.run`'s]. ``lost``: {agent: the file with the windows it had reached}, with `settings.LOST_WINDOWS`' hashes."""
    from boss import practice, settings

    os.makedirs(os.path.join(work, "windows"), exist_ok=True)
    windows = {a: practice.levels_file(path, settings.LOST_WINDOWS[a], os.path.join(work, "windows", a + ".json")) for a, path in lost.items()}
    return practice.run(d, windows, tables, watchdog=watchdog, beat=beat, **how)


def write_score(run, out, a, games, checks):
    """The scoring's results, and its outcome."""
    a6 = kill.compare(games)
    outcome, why = kill.judge(a, a6)
    more = kill.extra(a, a6, games, outcome, why, out)
    if run.smoke:
        more["scoring"]["smoke"] = True
    res = run.write(
        verdicts={}, metrics=kill.metrics(a, a6, RES.metric), seeds=SEEDS, device=DEVICE, checks=checks, expected_wall_s=EXPECTED_WALL_S, deviations=DEVIATIONS,
        notes=["Peak memory of the run and its workers: %.1f GB." % out.stages.watchdog.peak, "`src/scoring/` is copied from `2026-12-21-reward-offline-scoring` at %s." % pins.SCORER_COMMIT[:7]],
        sections=kill.sections(a, a6, games, out), extra=more, other_commits=[harness_commit()],
        reproduce_extra=["The scoring alone is reproduced: `./run.sh --stage score` with the folders that `src/main.py` lists. The Mac's other folders are found from `REWARD_SCORING_HOME` (default: the home folder): `src/scoring/sets.py`."],
    )
    put_first(os.path.join(run.out_dir, "results.md"), kill.opening(a, a6, outcome, why))
    tell_paths(run, ("results.json", "results.md"))
    print("%s: %s; results in %s (%.1f s over %d invocation(s))" % (run.id, outcome, run.out_dir, res["wall_clock_s"], len(res["invocations"])))
    return outcome, why


def write_training(run, sched, memory, checks, device, score_folder):
    """The whole experiment's results: ``score_folder`` holds the scoring's, kept beside them as scoring.json and scoring.md."""
    from boss import progress, settings
    from boss import report as R

    ctx = sched.ctx
    score = progress.read_json(os.path.join(score_folder, "results.json"))
    runs, unchanged = R.gather(ctx)
    judged, measure = R.judge(ctx, runs), progress.read_json(ctx.path("measure.json"))
    res = run.write(
        verdicts={}, metrics={**{k: v for k, v in score["metrics"].items() if "[" not in k}, **R.metrics(runs, unchanged, RES.metric)}, seeds=sorted({pair for _, pair in ctx.runs}), device=device, checks=checks, expected_wall_s=EXPECTED_WALL_S, memory=memory,
        deviations=settings.DEVIATIONS, notes=["The scoring of the new reward has its own report, with its deviations: [scoring.md](scoring.md). Its numbers for the new reward are repeated here, those of the other versions are only there."],
        sections=R.sections(ctx, runs, unchanged, judged, progress.read_json(ctx.path("starts-ok.json")), measure), extra={"scoring": {**score["scoring"], "user_allows_kill": ctx.d["decision"]}, **R.extra(runs, unchanged, judged, measure)}, other_commits=[harness_commit()],
        reproduce_extra=["Only the scoring is reproduced: `./run.sh --stage score`. The training: `./run.sh --stage shake`, then `--stage train --exploratory --gates-clear`, on TheaterPC with the arguments that `src/main.py` lists."],
    )
    put_first(os.path.join(run.out_dir, "results.md"), R.opening(judged) + ["The new reward's scoring: %s." % score["scoring"]["outcome"] + (" `later+kill` trained all the same, by the user's decision: %s" % ctx.d["decision"] if ctx.d["decision"] else "")])
    for name in ("results.json", "results.md"):
        shutil.copyfile(os.path.join(score_folder, name), os.path.join(run.out_dir, "scoring" + os.path.splitext(name)[1]))
    R.write_games(os.path.join(run.out_dir, R.GAMES_CSV), runs, unchanged)
    tell_paths(run, ("results.json", "results.md", R.GAMES_CSV))
    print("%s: %s; results in %s (%.1f s)" % (run.id, judged["pattern"]["text"], run.out_dir, res["wall_clock_s"]))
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
    held = stage.refuse(args, exp_dir, RUNS, harness_commit())
    run = entry.Run(__file__, args)
    checks = run_checks(run)
    d = stage.context_dict(args, os.path.join(run.work, "state"), "full", settings.BUDGET_MIN, held)
    sched, _, code, _, memory = stage.schedule(d, run.invocations.total_s, run.invocations.beat)
    if code:
        run.invocations.end()
        sys.exit(code)
    write_training(run, sched, memory, checks, args.device, args.score)


def score(args, run, checks):
    """`--stage score`, on the Mac."""
    from boss import settings, stage

    out = stage_a(run.work, spent=run.invocations.total_s, beat=run.invocations.beat)
    checks.append("- in the run: %d stored games played again exactly; %d recordings replayed without a desync, each with the totals its player reported" % (len(out.exact), len(out.read_out)))
    d = stage.context_dict(args, os.path.join(run.work, "a6"), "full", settings.SCORE_MIN)
    got = progress_sha(os.path.join(d["starts"], "starts.json"))
    if got != d["starts_sha256"]:
        sys.exit("the start points' manifest has SHA-256 %s, not %s" % (got, d["starts_sha256"]))
    lost = {a: os.path.splitext(p)[0] + ".json" for a, p in d["lost"].items()}
    games = practice_games(d, run.work, lost, {g["id"]: g["table"] for g in out.games if g["kind"] == "human"}, watchdog=out.stages.watchdog, beat=run.invocations.beat)
    write_score(run, out, measures.everything(out), games, checks)


def progress_sha(path):
    from boss import progress

    return progress.sha256(path)


def main():
    p = entry.parser("The reward of `later+kill` on stored and practice games, and the training of the three arms (run.sh's header lists the modes).")
    p.add_argument("--stage", choices=["score", "shake", "train"], default="score", help="score: the new reward, on the Mac; shake: the shake-down, and train: the measure's test and the runs (TheaterPC)")
    p.add_argument("--device", choices=("cpu", "cuda", "mps"), help="where it trains (shake, train)")
    p.add_argument("--data-dir", help="the harness's data folder: the cores that train")
    p.add_argument("--rom-dir", help="the ROMs' folder")
    p.add_argument("--agents", help="the gamma run's runs, with <agent>/checkpoint.pt (shake, train)")
    p.add_argument("--lost", help="the folder with the stopped run's agents at 5M steps: starts-5M.pt, starts+hold-5M.pt, and for the scoring their .json")
    p.add_argument("--starts", help="the start points' folder, outside the repo: they hold the game's memory")
    p.add_argument("--score", help="the folder with the scoring's results.json and results.md (shake, train)")
    p.add_argument("--ram-cap-gb", type=float, help="the most private memory all processes may take (shake, train; 24 on TheaterPC)")
    p.add_argument("--user-allows-kill", metavar="DECISION", help="the user's decision, with its date, that `later+kill` trains although the scoring held it back; recorded in results.json (shake, train: the same words)")
    p.add_argument("--gates-clear", action="store_true", help="the supervisor has said that every gate before the runs is clear (train)")
    for hidden in ("--trainer", "--checks", "--device-check", "--scenario"):
        p.add_argument(hidden, help=argparse.SUPPRESS)
    args = p.parse_args()
    if args.trainer:
        from boss import trainer

        sys.exit(trainer.main(args.trainer))
    if args.checks:
        if os.name == "nt":
            from checks import check_stages  # a copy, which `hold.pins` keeps as it is

            check_stages.run = lambda smoke: "skipped on Windows: the scoring's limits kill a process group, and the scoring runs on the Mac only"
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
    always = ("data_dir", "rom_dir", "lost", "starts")
    needs = {"score": always, "shake": ("device", *always, "agents", "score", "ram_cap_gb"), "train": ("device", *always, "agents", "score", "ram_cap_gb")}
    missing = [n for n in needs[args.stage] if not args.smoke and getattr(args, n) is None]
    if missing:
        p.error("--stage %s needs %s" % (args.stage, ", ".join("--" + n.replace("_", "-") for n in missing)))
    if not args.smoke and args.stage != "score":
        if args.stage == "train" and not args.exploratory:
            p.error("--stage train needs --exploratory: it isn't reproduced (plan.md, \"Tolerances\")")
        training(args)
        return
    run = entry.Run(__file__, args)
    checks = run_checks(run)
    entry.seed_all(SEEDS[0])
    if run.smoke or not args.resume:
        experiment.clear(run.work)
        shutil.rmtree(os.path.join(run.work, "a6"), ignore_errors=True)
    if run.smoke:
        import smoke
        from boss import smoke as boss_smoke

        out, a = smoke.run(run, _SRC, _LIB)
        boss_smoke.run(run, out, a, checks, write_score, write_training)
        return
    score(args, run, checks)


if __name__ == "__main__":
    main()
