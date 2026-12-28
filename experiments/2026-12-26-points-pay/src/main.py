"""The entry point behind run.sh for the experiment in plan.md: plays and replays what is missing, asks plan.md's questions and writes the results."""

# lib/gthrun bootstrap: before importing torch, gthrun or anything from src/
import os
import sys

if not os.environ.get("CUBLAS_WORKSPACE_CONFIG"):  # unset or empty
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"  # gthrun.resume.CUBLAS_WORKSPACE
_SRC = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [_SRC, os.path.normpath(os.path.join(_SRC, "..", "..", "..", "lib"))]

import json  # noqa: E402
import re  # noqa: E402
import subprocess  # noqa: E402

from gthrun import entry  # noqa: E402

import ask  # noqa: E402
import others  # noqa: E402
import report  # noqa: E402
import seeker  # noqa: E402
import work  # noqa: E402

SEEDS = [0]
"""Of the ranges' draws. The games' own seeds are in `first`, `seeker` and `others`."""
EXPECTED_WALL_S = 3600
FIRST_GAMES, LEVELS = 20, (0, 3)
REPRODUCE = ["The full run needs `./run.sh --where <file.json>`, a file that names the folders of the recordings, emulators, ROMs, agents and stored games on this machine; they aren't in the repo. `./run.sh --stored --where <file.json>` answers the questions again from games already played. `./run.sh --smoke` runs the checks alone and needs none of that."]
DEVIATIONS = [
    "The first ship's games were started by hand a few minutes before the code was committed; `first.py` was committed as it ran. They were played beside the rest, not after it.",
    "The number of stage clears with either shot was added after seeing the first pairs. No mark uses it.",
    "The points-seeker that should never kill the boss always shoots, and killed it in most of its fights. A second one that can hold its fire was added after seeing that, under the same rule of question 4; the first stays in the table under a name that says so. The table of where the pay comes from was added with it.",
    "Question 1's third set of pairs (the shot set at the game's first step) and its tables per agent were added after the plan and after the first answers. No mark uses them.",
    "After review 1, from the same games and without a mark: the time to the next lost ship and how the stage ended, the seekers' lead with its range and by how the fight ended, question 5 by which ship was lost, and the count of short recordings.",
    "The games weren't all made by the commit named at the top, which only answered the questions: the other games and the first points-seeker come from 4d856930, the second seeker from a814aafb. What changed between them leaves the first seeker's play as it was.",
]


def first_ship(where, where_path, folder):
    """Plays the first ship's pairs (`first`), in the color agents' own environment."""
    for level in LEVELS:
        for agent in ask.AGENTS:
            subprocess.run([where["color"]["python"], "-B", "-X", "utf8", os.path.join(_SRC, "first.py"), os.path.abspath(where_path), folder, agent, str(level), str(FIRST_GAMES)], check=True)


def without_folders(path):
    """`gthrun` lists an editable package with its folder on this machine; results.json is public."""
    with open(path, encoding="utf-8") as f:
        text = f.read()
    with open(path, "w", encoding="utf-8") as f:
        f.write(re.sub(r'"-e file://[^"]*"', '"-e <the harness checkout of lib/gthrl/check.sh>"', text))


def main():
    p = entry.parser("The points check in plan.md. The games, the ROM and the snapshots aren't in the repo: --where names their folders.")
    p.add_argument("--where", help="a JSON file with the folders of the recordings, emulators, agents and stored games")
    p.add_argument("--stored", action="store_true", help="play and replay nothing: ask the questions of the games that are already in the run's folder")
    args = p.parse_args()
    run = entry.Run(__file__, args)
    checks = entry.run_checks(run)
    if run.smoke:  # the checks are the smoke: everything else needs the ROM and the recordings
        run.write(verdicts={}, metrics={}, seeds=SEEDS, device="cpu", checks=checks, expected_wall_s=EXPECTED_WALL_S)
        return
    with open(args.where, encoding="utf-8") as f:
        where = json.load(f)
    entry.seed_all(SEEDS[0])
    at = lambda name: os.path.join(run.work, name)  # noqa: E731
    m = ask.random_sets(where)[0]
    steps = [(others.jobs(where, at("others")), others.play), (seeker.jobs(where, os.path.join(where["reward_check"], "replays"), at("seeker"), m), seeker.play)]
    for jobs, play in steps:
        for j in jobs:
            os.makedirs(os.path.dirname(j["out"]), exist_ok=True)
        if not args.stored and (missing := work.run_all(jobs, play)):
            raise RuntimeError("%d games are missing" % missing)
        work.require(jobs)
    if not args.stored:
        first_ship(where, args.where, at("first"))
    a = ask.ask(where, run.work)
    with open(at("answers.json"), "w", encoding="utf-8") as f:
        json.dump(a, f, indent=1, default=float)
    run.write(verdicts={}, metrics=report.metrics(a), seeds=SEEDS, device="cpu", checks=checks, expected_wall_s=EXPECTED_WALL_S, deviations=DEVIATIONS, reproduce_extra=REPRODUCE, sections=report.sections(a), extra={"answers": json.loads(json.dumps(a, default=float))})
    without_folders(os.path.join(run.exp_dir, "results.json"))


if __name__ == "__main__":
    main()
