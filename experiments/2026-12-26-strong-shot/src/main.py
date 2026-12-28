"""The entry point behind run.sh for the experiment in plan.md: checks the rig, plays the branches that are missing, asks plan.md's questions and writes the results."""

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

import lives  # noqa: E402
import pool  # noqa: E402
import report  # noqa: E402

SEEDS = [1000, 1099]
"""The first and the last game seed; a branch's seed is 100,000 + 100 times the game's + the draw."""
WAIT, LIFE_S = 280, 60
"""plan.md: the change comes so many decisions after the boss enters; a life counts up to so many seconds."""
EXPECTED_WALL_S = 2 * 3600
REPRODUCE = ["The full run needs `./run.sh --where <file.json>`, a file that names the folders of the emulator, the ROM, the agents and their stored games on this machine; they aren't in the repo. With `--games <folder>` it asks the questions of games already played there and plays none. `./run.sh --smoke` runs the checks that need no game."]
DEVIATIONS = [
    "The brief asked for plan and run in one, so the code wasn't reviewed before the games were played.",
    "Before the boss the two bullet arms were replaced before any scored game there was played (plan.md, \"Changed before the games before the boss\").",
    "The boss games were started from commit caabe928. The later commits add the arm before the boss and the analysis, and leave the boss arms as they were: the first boss game of each agent, played again with the later code, is equal in every array.",
    "plan.md said at 09:20 that faster bullets can't matter before the boss. That was wrong: the strong ship collects power-ups there and reaches level 3. No arm tests it, so D before the boss is open.",
    "The rig's check that weak with fast bullets has the strong shot's bullets failed under two earlier measures (a count of bullets, then the largest distance). The third passes: at most 2% of the bullets on screen may have no partner within 2 pixels (it gives 1.1%, and unchanged games 90%). plan.md says only \"within 2 pixels\".",
    "After the first review, without new games: the look and the suddenness are read as open and not shown, though the marks say no; the ships' levels before the change are shown. plan.md's marks are as they were.",
    "The look test was added after the first review, at the supervisor's request, with marks committed before its scored games and its analysis committed before their lives were looked at (its rig check had shown a few lives on seeds that aren't scored). Its main moment is one part left instead of the second form that was first proposed.",
    "The look test's marks say that the look costs much for seed 1. It is read as open all the same, for reasons found after the games: without one game the cost falls below the mark, its median game is equally long in both looks, and most ships are lost within 3 seconds.",
    "In the look test only the boss's parts have their health held, so small enemies still die, and faster to the strong look. plan.md calls the damage the same.",
    "Two of seed 1's games never have exactly one part left at the end of a decision, so 35 of its 37 count at that moment.",
    "The reading and \"Looked at after the games\" were written after the results were seen. They have no marks.",
    "Of four-seed1 only a few games at 20M and 40M reach the moment at the boss with the first ship, so those rows say little.",
]


def without_folders(path):
    """`gthrun` lists an editable package with its folder on this machine; results.json is public."""
    with open(path, encoding="utf-8") as f:
        text = f.read()
    with open(path, "w", encoding="utf-8") as f:
        f.write(re.sub(r'"-e file://[^"]*"', '"-e <the harness checkout of lib/gthrl/check.sh>"', text))


def hard(python, where, folder):
    """Plays the look test's missing games, two processes at a time. Raises if one fails."""
    jobs = [(a, "look", str(k), "2") for a in pool.AGENTS for k in range(2)] + [("four-seed1", "level0", str(k), "2") for k in range(2)]
    for i in range(0, len(jobs), 2):
        on = [subprocess.Popen([python, "-B", "-X", "utf8", os.path.join(_SRC, "hard.py"), where, folder, *j]) for j in jobs[i : i + 2]]
        if any([p.wait() for p in on]):
            raise RuntimeError("the look test failed: %s" % (jobs[i : i + 2],))


def rig_checks(where, python):
    """Runs `rigcheck` for each agent; its lines for results.md. Raises if one fails."""
    out = []
    for agent, script in [(a, s) for a in pool.AGENTS for s in (["rigcheck.py", where, a], ["hard.py", where, "-", a, "check", "0", "1"])]:
        got = subprocess.run([python, "-B", "-X", "utf8", os.path.join(_SRC, script[0]), *script[1:]], capture_output=True, text=True)
        lines = [x for x in got.stdout.splitlines() if x.startswith(("ok", "FAIL"))]
        print("\n".join(lines), flush=True)
        if got.returncode or not lines:
            raise RuntimeError("the rig's checks failed for %s: %s" % (agent, got.stderr[-2000:]))
        out += ["- rigcheck, %s: %s" % (agent, x[5:]) for x in lines]
    return out


def main():
    p = entry.parser("The branches in plan.md. The game, the agents and their stored games aren't in the repo: --where names their folders.")
    p.add_argument("--where", help="a JSON file with the folders of the emulator, the ROM, the agents and their stored games")
    p.add_argument("--games", help="a folder of games already played by pool.py: play none")
    args = p.parse_args()
    run = entry.Run(__file__, args)
    checks = entry.run_checks(run)
    if run.smoke:  # everything else needs the ROM and the agents
        run.write(verdicts={}, metrics={}, seeds=SEEDS, device="cpu", checks=checks, expected_wall_s=EXPECTED_WALL_S)
        return
    where = os.path.abspath(args.where)
    with open(where, encoding="utf-8") as f:
        folders = json.load(f)
    python = folders["color"]["python"]
    checks += rig_checks(where, python)
    folder = os.path.abspath(args.games) if args.games else os.path.join(run.work, "games")
    if not args.games and pool.main(python, where, folder, []):
        raise RuntimeError("some games are missing: see %s" % os.path.join(folder, "log.txt"))
    if not args.games:
        hard(python, where, folder)
    got = {}
    for mark, place, _, games, draws in pool.SETS:
        for agent in pool.AGENTS:
            here = os.path.join(folder, "%s-%s-%s" % (agent, mark, place))
            lives.complete(here, games, pool.FEWER.get((agent, mark, place)))
            d = lives.load(here)
            for a, v in d["arms"].items():
                if v["life"].shape[1] != draws:
                    raise ValueError("%s %s %s %s: %s draws" % (agent, mark, place, a, v["life"].shape))
            more = lives.after(here, d["arms"]) if mark == "80M" else {}
            if mark == "80M" and place == "boss":
                more["level before the change"] = lives.before_change(d, lives.as_stored(os.path.join(folders["color"]["traces"], agent, "as-played"), d["games"], WAIT, LIFE_S))
            got[agent, mark, place] = {"after": more, **lives.judge({a: v["life"] for a, v in d["arms"].items()}, lives.START if place == "start" else None), "data": d}
    looks = {}
    for agent in pool.AGENTS:
        here = os.path.join(folder, "%s-80M-look" % agent)
        lives.complete(here, 40, pool.FEWER.get((agent, "80M", "boss")))
        life, seen = lives.look_lives(here)
        looks[agent] = {**lives.look_test(life), "seen": seen, "after": lives.look_after(life)}
    here = os.path.join(folder, "four-seed1-80M-level0")
    lives.complete(here, 200, seeds=200)
    d = lives.load(here)
    if len(d["games"]) and set(d["level"]) != {0}:
        raise ValueError("a new game isn't at level 0")
    zero = lives.judge({a: v["life"] for a, v in d["arms"].items()}, {"B": lives.CAUSES["B. The look of a strong ship and its shot"]})
    run.write(verdicts={}, metrics={**report.metrics(got), **report.look_metrics(looks, zero)}, seeds=SEEDS, device="cpu", checks=checks, expected_wall_s=EXPECTED_WALL_S, deviations=DEVIATIONS, reproduce_extra=REPRODUCE, sections=report.reading(got, report.zoey(run.exp_dir), looks, zero) + report.look_section(looks, zero) + report.sections(got) + report.after(got), extra={"answers": report.plain(got), "look test": looks, "seed 1 at level 0": zero})
    without_folders(os.path.join(run.exp_dir, "results.json"))


if __name__ == "__main__":
    main()
