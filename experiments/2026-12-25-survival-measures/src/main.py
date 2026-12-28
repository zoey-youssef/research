"""The entry point behind run.sh for the experiment in plan.md. The full run needs the folders below, none of which is in the repo; the smoke makes up its games and needs none."""

# lib/gthrun bootstrap: before importing torch, gthrun or anything from src/
import os
import sys

if not os.environ.get("CUBLAS_WORKSPACE_CONFIG"):  # unset or empty
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"  # gthrun.resume.CUBLAS_WORKSPACE
_SRC = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [_SRC, os.path.normpath(os.path.join(_SRC, "..", "..", "..", "lib"))]

from gthrun import entry  # noqa: E402

SEEDS = [0]  # of the ranges; the games' own are in survival.run
DEVICE = "cpu"
EXPECTED_WALL_S = 150 * 60
FOLDERS = {
    "data_dir": "the harness's data folder: the cores",
    "rom_dir": "the ROMs' folder",
    "games_dir": "the harness's games folder: the games' settings",
    "recordings": "the folder of the recorded wins",
    "starts": "the long run's start points, whose starts.json names the wins",
    "snapshots": "a copy of the long run's runs, with <run>/snapshots/",
    "start_agents": "the folder with start-<agent>.pt",
    "probe": "the long run's probe.npy: the frames that every snapshot's stored outputs are for",
    "stored": "a copy of the long run's game files, with <player>/games/full/",
}


def log(text):
    import time

    print(time.strftime("%H:%M:%S ") + text, flush=True)


def main():
    p = entry.parser("Do the long run's agents dodge the first boss, and why are they worse in stage 2? (run.sh's header lists the modes.)")
    for name, what in FOLDERS.items():
        p.add_argument("--" + name.replace("_", "-"), help=what)
    p.add_argument("--only", choices=["starts"], help="stop once the stage 2 starts are cut; writes no results")
    p.add_argument("--games-min", type=float, help="with --resume, after the time for games was over: the new limit, over all calls (default: plan.md's 180)")
    args = p.parse_args()
    missing = [n for n in FOLDERS if not args.smoke and getattr(args, n) is None]
    if missing:
        p.error("the full run needs " + ", ".join("--" + n.replace("_", "-") for n in missing))
    from survival import report

    if args.only:
        work = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(_SRC))), "runs", os.path.basename(os.path.dirname(_SRC)))
        log("%d starts" % len(report.cut_starts(args, work, log)))
        return
    run = entry.Run(__file__, args)
    checks = entry.run_checks(run)
    entry.seed_all(SEEDS[0])
    if run.smoke:
        report.smoke(run, checks, log, SEEDS, DEVICE, EXPECTED_WALL_S)
        return
    report.full(run, args, checks, log, SEEDS, DEVICE, EXPECTED_WALL_S)


if __name__ == "__main__":
    main()
