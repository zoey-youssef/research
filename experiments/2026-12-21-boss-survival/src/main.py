"""The entry point behind run.sh for the experiment in plan.md. `--stage a` scores the reward `hold+scored`
on stored games (`hold.replays`, `hold.measures`, `hold.report`); the smoke does the same on a
made-up game (`smoke`). `scoring/` is copied from another experiment (`hold.pins`)."""

# lib/gthrun bootstrap: before importing torch, gthrun or anything from src/
import os
import sys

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
GAME = "gunbird"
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


def main():
    p = entry.parser("Scores the reward `hold+scored` on stored games (run.sh's header lists the modes).")
    p.add_argument("--stage", choices=["a"], default="a", help="a: the check on stored games")
    args = p.parse_args()
    run = entry.Run(__file__, args)
    checks = entry.run_checks(run)
    entry.seed_all(SEEDS[0])
    if run.smoke or not args.resume:
        experiment.clear(run.work)
    if run.smoke:
        import smoke

        out, a = smoke.run(run, _SRC, _LIB)
    else:
        out = stage_a(run.work, spent=run.invocations.total_s, beat=run.invocations.beat)
        a = measures.everything(out)
        checks.append("- in the run: %d stored games played again exactly; %d recordings replayed without a desync, each with the totals its player reported" % (len(out.exact), len(out.read_out)))
    res = run.write(
        verdicts={}, metrics=report.metrics(a, RES.metric), seeds=SEEDS, device=DEVICE, checks=checks, expected_wall_s=EXPECTED_WALL_S, deviations=DEVIATIONS,
        notes=[*([] if run.smoke else NOTES), "Peak memory of the run and its workers: %.1f GB." % out.stages.watchdog.peak, "`src/scoring/` is copied from `2026-12-21-reward-offline-scoring` at %s." % pins.SCORER_COMMIT[:7]],
        sections=report.sections(a, out), extra=report.extra(a, out),
        reproduce_extra=["Stage A alone is `./run.sh --stage a`. The Mac's folders are found from `REWARD_SCORING_HOME` (default: the home folder): `src/scoring/sets.py`."],
    )
    put_first(os.path.join(run.out_dir, "results.md"), report.opening(a))
    print("%s: %s; results in %s (%.1f s over %d invocation(s))" % (run.id, a["outcome"], run.out_dir, res["wall_clock_s"], len(res["invocations"])))


if __name__ == "__main__":
    main()
