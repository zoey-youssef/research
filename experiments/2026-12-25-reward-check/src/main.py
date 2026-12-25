"""The entry point behind run.sh for the experiment in plan.md: plays and replays what is missing, asks plan.md's questions and writes the results."""

# lib/gthrun bootstrap: before importing torch, gthrun or anything from src/
import os
import sys

if not os.environ.get("CUBLAS_WORKSPACE_CONFIG"):  # unset or empty
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"  # gthrun.resume.CUBLAS_WORKSPACE
_SRC = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [_SRC, os.path.normpath(os.path.join(_SRC, "..", "..", "..", "lib"))]

import json  # noqa: E402

import numpy as np  # noqa: E402
from gthrun import entry  # noqa: E402

import again  # noqa: E402
import answers  # noqa: E402
import replays  # noqa: E402
import report  # noqa: E402
import tricks  # noqa: E402
import work  # noqa: E402

SEEDS = [0]
"""Of the ranges' draws. The games' own seeds are in `again` and `tricks`."""
EXPECTED_WALL_S = 1500
GAMES = 25
"""Of each of the long run's players."""
DEVIATIONS = [
    "The rule for a decision every 2 frames missed its mark as first written (it ended a window at the game over). The second one, whose window is played to its end, was added after seeing that; both are in the table.",
    "The column \"Zoey's pay in the same first seconds\" was added after seeing the first results. No mark uses it.",
    "The plan's made-up cheating reward isn't given a number there; it pays 20 for a lost ship. A first try with 5 wasn't caught on the made-up game, since three lost ships then paid less than a clear.",
    "The long run's games were played before the code was committed; each equals the totals the long run stored. The recordings and tricks were played again from the committed code.",
]


def ask(where, folder):
    rng = np.random.default_rng(SEEDS[0])
    games = answers.whole_games(where, folder)
    print("%d whole games" % len(games), flush=True)
    cheats = answers.cheated(folder)
    verdict = lambda r: [(s, t, x["beats_per_minute"], x["fail"]) for s, v in cheats[r].items() for t, x in v["tricks"].items()]  # noqa: E731
    return {"same": answers.same_reward(games), "unpaid": answers.left_unpaid(games), "better": answers.better_earns_more(games, rng), "cheats": cheats, "same_answers": verdict("simple") == verdict("now"), "forever": answers.forever(folder), "boss": answers.at_boss(games, rng),
            "later": answers.later_stages(folder), "rates": answers.both_rates(folder)}


def main():
    p = entry.parser("The reward check in plan.md. The games, the ROM and the snapshots aren't in the repo: --where names their folders.")
    p.add_argument("--where", help="a JSON file with the folders that `replays.jobs` and `again.players` read")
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
    missing = work.run_all(replays.jobs(where, at("replays")), replays.play)
    missing += work.run_all(tricks.jobs(where, at("replays"), at("tricks")), tricks.play)
    missing += work.run_all(again.jobs(where, at("games"), GAMES), again.play)
    if missing:
        raise RuntimeError("%d games are missing" % missing)
    a = ask(where, run.work)
    with open(at("answers.json"), "w", encoding="utf-8") as f:
        json.dump(a, f, indent=1, default=float)
    run.write(verdicts={}, metrics=report.metrics(a), seeds=SEEDS, device="cpu", checks=checks, expected_wall_s=EXPECTED_WALL_S, deviations=DEVIATIONS, sections=report.sections(a), extra={"answers": json.loads(json.dumps(a, default=float))})


if __name__ == "__main__":
    main()
