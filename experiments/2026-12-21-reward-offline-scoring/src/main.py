"""The entry point behind run.sh for the experiment in plan.md: scores candidate rewards, two
bonuses and three resources on stored games. No agent is trained.

`measure` runs the stages (`scoring.experiment`) and the analysis (`scoring.report`); the smoke
does the same on a made-up game (`scoring.toy`), and also stops, resumes and breaks it (`smoke`).
Everything about the real game is in `scoring.game`, `scoring.sets` and `scoring.players.OldRun`.
"""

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

from scoring import candidates, experiment, report, sets, stages  # noqa: E402

SCAFFOLD = False
GAME = "gunbird"
SEEDS = list(experiment.FIT_SEEDS)  # the networks'; the games' seeds are in scoring.sets
DEVICE = "cpu"
EXPECTED_WALL_S = 100 * 60  # from trial.py's rates; plan.md allows 255 min
SHARE_S = 300 * 60  # this run's share of the budget
NO_CHECKS_WHY = "src/checks/ has some"

DEVIATIONS = [
    "The run starts with %.1f GB of disk free, not 5.5: the supervisor's brief for the run sets that. It still stops at %.1f GB." % (stages.START_FREE_GB, stages.STOP_FREE_GB),
    "`<r>_predicts` leaves out the held-out rows at stage places that no fitted credit reached. Chosen after the trial; Zoey approved it on 2026-12-21 provided that those rows are only noise (section C reports both ways).",
    "A changed value that is gone a step later, by a hit or a pick-up in that very step, is counted and doesn't stop the run. An arm with more than 10% of them, and at least two, is not scored. The plan has only the read-back; the limit is the experimenter's.",
]

AFTER_THE_TRIAL = """Before the code review, src/trial.py ran every stage on 17 agent games, 3 of random play and 4 human credits, so those games' numbers were seen before the full run. What changed after its first run: (1) whole credits are judged by `reach`, approved by Zoey; (2) the outcome "no pairs" is new, and its limits are the experimenter's; (3) `<r>_predicts` leaves out rows at places no fitted credit reached, which Zoey approved on the condition given under "Deviations from the plan", and its two further tests, outside the rule, do the same; (4) the frames an agent's recording holds before its first observation no longer count as a step; (5) the timer set along with full power is not part of the read-back, since it runs down by itself; (6) recordings are replayed on a newer harness, which captures sound. After the code review: a failed savestate arm is "not scored" instead of stopping the run, and the read-back is a step after the change, as planned, not a frame. The weights, the bars and the tolerances are as first approved."""


def full(work, *, spent, beat, cut=lambda chosen: chosen):
    """Builds the two harnesses and the old code, then runs every stage on the real game. Returns
    (the finished run, the CSV of other games' totals). ``cut``: takes games away (trial.py)."""
    watchdog = stages.Watchdog(work, spent=spent, limit_s=2 * SHARE_S)
    watchdog.before_start()
    st = stages.Stages(work, watchdog, beat=beat)
    w = sets.where()
    repo = os.path.dirname(_LIB)
    old_folder = "experiments/2026-12-12-gunbird-2x2/src"
    old = st.old_code(repo, sets.OLD_RESEARCH, ["lib", old_folder])
    play_harness = st.harness(w["harness"], sets.OLD_HARNESS)
    read_harness = st.harness(w["harness"], sets.REPLAY_HARNESS)
    python = lambda clone: os.path.join(clone, "python")  # noqa: E731
    chosen = cut(sets.SETS[GAME](os.path.join(work, "recordings")))
    out = experiment.Experiment(
        st, chosen,
        play=([_SRC, os.path.join(old, old_folder), os.path.join(old, "lib"), python(play_harness)], w),
        read=([_SRC, _LIB, python(read_harness)], {**{k: w[k] for k in ("core", "rom", "system")}, "games": os.path.join(read_harness, "games")}),
    ).run()
    totals = os.path.join(repo, chosen.totals) if chosen.totals else None
    return out, totals


def measure(run, args):
    """(the finished run, its analysis, results.json's metrics, the watchdog)."""
    if run.smoke:
        import smoke

        out, totals, most = *smoke.run(run, _SRC, _LIB), 400
    else:
        out, totals = full(run.work, spent=run.invocations.total_s, beat=run.invocations.beat)
        most = None
    a = report.everything(out, totals=totals, most=most)
    agent = sum(g["kind"] == "agent" for g in out.ranked)
    return out, a, report.metrics(a, out.game, RES.metric, agent)


def main():
    p = entry.parser("Scores candidate rewards on stored games (run.sh's header lists the modes).")
    args = p.parse_args()
    run = entry.Run(__file__, args)
    checks = entry.run_checks(run)
    entry.seed_all(SEEDS[0])
    if run.smoke or not args.resume:
        experiment.clear(run.work)
    out, a, metrics = measure(run, args)
    deviations = list(DEVIATIONS)
    if not out.sound:
        deviations.append("The sound bonus is not scored: the harness this run replays on can't capture sound from Python.")
    failed = a["resources"]["failed_arms"]
    if failed:
        deviations.append("Savestate arms that failed, whose resource is not scored: %s." % "; ".join("%s (%s)" % kv for kv in failed.items()))
    if out.game.health is None:
        deviations.append("The boss term is not scored: no address of the boss's health has been merged. The user chose to start without it.")
    if not run.smoke:
        checks.append("- in the run: %d stored games played again exactly; %d recordings replayed without a desync, each with the totals its player reported and `current` equal to `gthrl.rewards.ScoreRiseReward` at every step; every savestate change read back at once, with nothing else changed, and again a step later (section C)" % (len(out.exact), len(out.read_out)))
    notes = [
        "Peak memory of the run and its workers: %.1f GB." % out.stages.watchdog.peak,
        "Nothing here approves a reward: stored games hold none of the tricks a reward would teach (plan.md).",
        AFTER_THE_TRIAL,
        "Seeds: networks %s, bootstrap %d." % (", ".join(map(str, SEEDS)), experiment.SEED),
    ]
    res = run.write(
        verdicts={}, metrics=metrics, seeds=SEEDS, device=DEVICE, checks=checks, expected_wall_s=EXPECTED_WALL_S, deviations=deviations, notes=notes,
        sections=report.sections(a, out), extra=report.extra(a, out),
        reproduce_extra=["The Mac's folders are found from `REWARD_SCORING_HOME` (default: the home folder): `src/scoring/sets.py`."],
    )
    report.put_first(os.path.join(run.out_dir, "results.md"), report.opening(a, candidates.KNOWN_BAD, out.game))
    print("%s: results in %s (%.1f s over %d invocation(s))" % (run.id, run.out_dir, res["wall_clock_s"], len(res["invocations"])))


if __name__ == "__main__":
    main()
