"""The entry point behind run.sh for the experiment in plan.md (run.sh's header lists the modes). Every finished game and training is on disk under runs/<id>/, so `--resume` goes on where a run stopped."""

# lib/gthrun bootstrap: before importing torch, gthrun or anything from src/
import os
import sys

if not os.environ.get("CUBLAS_WORKSPACE_CONFIG"):  # unset or empty
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"  # gthrun.resume.CUBLAS_WORKSPACE
_SRC = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [_SRC, os.path.normpath(os.path.join(_SRC, "..", "..", "..", "lib"))]

import dataclasses  # noqa: E402

from gthrun import entry  # noqa: E402

SEEDS = [1, 2]  # one a round
EXPECTED_WALL_S = 6.5 * 3600
FAULTY = 9
"""The round of the smoke's training that must fail."""
WORK = ("playback", "plain", "free", "aside", "nets", "test")
"""What a run leaves under its folder."""


@dataclasses.dataclass(frozen=True)
class Size:
    retry: tuple
    plain: tuple
    test: tuple
    again: int
    """Games of each kind that the agent plays once more."""
    wrong: int
    recipe: object
    least: float
    """Minutes that each side needs at a place (`counting.same_places`)."""
    always_two: bool
    """Both rounds, whatever the first says: for the smoke."""

    @property
    def seeds(self):
        return {"retry": self.retry, "plain": self.plain}


def full():
    from retriescopy import counting, data, setup, train

    return Size(setup.RETRY_SEEDS, setup.PLAIN_SEEDS, setup.TEST_SEEDS, len(setup.RETRY_SEEDS), data.WRONG_DRAWS, train.FULL, counting.LEAST_MIN, False)


def small():
    from retriescopy import games, setup, train

    known, other = games.known_starts(setup.TEST_SEEDS)
    return Size(setup.RETRY_SEEDS[:2], setup.PLAIN_SEEDS[:3], (known[0], other[0]), 1, 3, train.SMALL, 0.01, True)


def parts(seq, n):
    return [seq[i::n] for i in range(n) if seq[i::n]]


def data_stage(places, work, size):
    from retriescopy import data, jobs, setup

    jobs.disk(work, 0.2)
    todo = [("playback %s %s" % (g, k), data.check_playback, (places, work, g, (k,), size.retry, size.again, size.wrong)) for g in setup.GAMES for k in setup.KINDS]
    todo += [("plain %s %d" % (g, i), data.replay_plain, (places, work, g, p)) for g in setup.GAMES for i, p in enumerate(parts(size.plain, 4))]
    jobs.run(todo)
    jobs.run([("free check " + g, data.free_check, (places, work, g, size.plain, size.retry, size.least)) for g in setup.GAMES])


def train_stage(places, work, size, round_, device):
    """Returns whether anything was trained."""
    from retriescopy import jobs, setup, train

    due = [g for g in setup.GAMES if not train.trained(work, g, round_)]
    for g in due:  # one at a time: each has two playback processes of its own
        jobs.disk(work, 0.5)
        jobs.run([("aside " + g, train.aside_pictures, (places, work, g, round_, size.seeds, size.recipe))])
        jobs.run([("training %s %d" % (g, round_), train.train, (places, work, g, round_, size.seeds, size.recipe, device))], at_once=1)
    return bool(due)


def test_stage(places, work, size, rounds):
    from retriescopy import games, jobs, setup

    jobs.disk(work, 0.2)
    jobs.run([("%s %s %d" % (g, who, i), games.play, (places, work, g, who, p, size.seeds)) for g in setup.GAMES for who in games.players(g, rounds) for i, p in enumerate(parts(size.test, 4))])


def faults(places, work, size, device):
    """The smoke only: a playback process that dies and a training that isn't finite must stop the run."""
    from retriescopy import jobs, train

    jobs.run([("aside", train.aside_pictures, (places, work, "gunhed", FAULTY, size.seeds, size.recipe))])
    jobs.run([("a dead playback", train.dead_worker, (places, work, "gunhed", size.seeds, size.recipe))], at_once=1)
    jobs.run([("a training that isn't finite", train.blown_up, (places, work, "gunhed", FAULTY, size.seeds, size.recipe, device))], at_once=1)


def main():
    p = entry.parser("The experiment in plan.md (run.sh's header lists the modes).")
    p.add_argument("--stored", required=True, help="the folder that holds retry-search/, color-timing/ and gunhed-color/: the stored games and the agents")
    p.add_argument("--data-dir", required=True, help="the harness's data folder (its cores/)")
    p.add_argument("--rom-dir", required=True, help="the folder with gunbird.zip and Gunhed (Japan) (En).pce")
    p.add_argument("--device", choices=("cpu", "mps"), help="where the networks learn (default: mps, in a smoke cpu). mps needs the Mac's GPU slot")
    p.add_argument("--until", choices=("data", "train", "all"), default="all", help="data: stop after the free check. train: stop after the next training, so that the card is free while the test games run. Go on with --resume")
    args = p.parse_args()
    from retriescopy import jobs, report, setup

    jobs.stop_on_term()
    here = os.path.realpath(os.path.join(_SRC, ".."))
    work = os.path.join(os.path.realpath(os.path.join(here, "..", "..")), "runs", os.path.basename(here), *(["smoke"] if args.smoke else []))
    jobs.begin(work, WORK, args.resume, args.smoke)  # before entry.Run, which starts a new list of invocations
    run = entry.Run(__file__, args)
    if os.path.realpath(run.work) != os.path.realpath(work):
        raise RuntimeError("the run works in %s, not in %s" % (run.work, work))
    setup.check_frozen()
    checks = entry.run_checks(run)
    entry.seed_all(SEEDS[0])
    device = args.device or ("cpu" if run.smoke else "mps")
    places = setup.Places(*(os.path.realpath(d) for d in (args.stored, args.data_dir, args.rom_dir)))
    size = small() if run.smoke else full()

    def stop(why):
        run.invocations.end()
        print("%s: stopped %s. Go on with --resume" % (run.id, why), flush=True)

    data_stage(places, run.work, size)
    print(report.free_text(run.work), flush=True)
    if args.until == "data":
        return stop("after the free check")
    for rounds in ([1], [1, 2]):
        if train_stage(places, run.work, size, rounds[-1], device) and args.until == "train":
            return stop("after round %d's training" % rounds[-1])
        test_stage(places, run.work, size, rounds)
        said = report.read(run.work, rounds, size.test, size.least)
        print("after round %d: %s" % (rounds[-1], said["reading"]), flush=True)
        if said["reading"] != report.marks.GO_ON and not (size.always_two and len(rounds) == 1):
            break
    if run.smoke:
        faults(places, run.work, size, device)
    metrics, sections, notes = report.results(run.work, said, size.test)
    res = run.write(verdicts={}, metrics=metrics, seeds=SEEDS[: len(rounds)], device=device, checks=checks + report.data_checks(run.work), expected_wall_s=EXPECTED_WALL_S, sections=sections, notes=notes, extra={"reading": said["reading"]}, reproduce_extra=("- needs `--stored`, `--data-dir` and `--rom-dir` (run.sh's header), and the Mac's graphics card for the training",))
    print("%s: results in %s (%.1f s over %d invocation(s))" % (run.id, run.out_dir, res["wall_clock_s"], len(res["invocations"])))


if __name__ == "__main__":
    main()
