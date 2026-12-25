"""The entry point behind run.sh for the experiment in plan.md. The full run needs the folders below, none of which is in the repo; the smoke makes up its frames and needs none."""

# lib/gthrun bootstrap: before importing torch, gthrun or anything from src/
import os
import sys

if not os.environ.get("CUBLAS_WORKSPACE_CONFIG"):  # unset or empty
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"  # gthrun.resume.CUBLAS_WORKSPACE
_SRC = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [_SRC, os.path.normpath(os.path.join(_SRC, "..", "..", "..", "lib"))]

from gthrun import entry  # noqa: E402
from gthrun import results as RES  # noqa: E402

SEEDS = [0]
DEVICE = "cpu"
EXPECTED_WALL_S = 40 * 60


def log(text):
    import time

    print(time.strftime("%H:%M:%S ") + text, flush=True)


def main():
    p = entry.parser("Can the long run's agents see bullets in stage 2? (run.sh's header lists the modes.)")
    p.add_argument("--data-dir", help="the harness's data folder: the cores")
    p.add_argument("--rom-dir", help="the ROMs' folder")
    p.add_argument("--starts", help="the long run's start points")
    p.add_argument("--snapshots", help="the copy of the long run's runs, with <run>/snapshots/")
    p.add_argument("--start-agents", help="the folder with start-<agent>.pt")
    p.add_argument("--stored", help="the long run's probe-frames.npz")
    p.add_argument("--only", choices=["games"], help="stop once the games are played and labelled, for the check by eye; writes no results")
    args = p.parse_args()
    missing = [n for n in ("data_dir", "rom_dir", "starts", "snapshots", "start_agents", "stored") if not args.smoke and getattr(args, n) is None]
    if missing:
        p.error("the full run needs " + ", ".join("--" + n.replace("_", "-") for n in missing))
    from bullets import report, run as R

    if args.only:
        work = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(_SRC))), "runs", os.path.basename(os.path.dirname(_SRC)))
        found = R.games(args, work, log)
        log("%s" % R.save_labels(found, os.path.join(work, "labels.json")))
        R.as_before(args, log)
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
