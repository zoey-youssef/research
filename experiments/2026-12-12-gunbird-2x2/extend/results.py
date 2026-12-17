"""Writes results.md beside this file from summary.json, bossfight.json, games.csv and run.json (collect.py).

    python3 extend/results.py

Applies plan.md's outcome table ("Plan changes", 2026-12-15) as written. The asserts hold the sentences to the
numbers. Standard library only."""

import csv
import json
import math
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
SETS = (10_000_000, 15_000_000, 20_000_000, 24_999_936)
OUTSIDE_MIN = 4644
"""The 2x2's minutes, of 5,760 (../results.md, "Deviations")."""
DRAWS = 10_000
JOB_MIN, RERUN_MIN = 651, 8
"""Minutes of the two jobs on TheaterPC, from the launcher's log: the run with its test, copy and failed replay
(00:48 to 11:38 UTC, 2026-12-17), and the second replay (11:42 to 11:49)."""


def read(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return json.load(f)


def stat(v):
    m = sum(v) / len(v)
    return m, math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1) / len(v))


def outcome(cleared, a, b):
    """plan.md's table, first match wins. ``cleared``: clears at 15M, 20M and 25M; ``a``, ``b``: (steps a ship,
    standard error) at 10M and 25M."""
    if cleared[-1] >= 5:
        return "It clears reliably enough to measure"
    if sum(cleared) >= 1:
        return "It can clear, but rarely"
    if b[0] - a[0] > 2 * math.hypot(a[1], b[1]):
        return "It lasts longer but doesn't win"
    return "No progress"


def main():
    summary, boss, run = {r["snapshot"]: r for r in read("summary.json")}, read("bossfight.json"), read("run.json")
    with open(os.path.join(HERE, "games.csv"), encoding="utf-8", newline="") as f:
        games = list(csv.DictReader(f))
    col, steps = {}, {}
    for n in SETS:
        g, b, s = [r for r in games if int(r["step"]) == n and r["evaluation"] == "final"], boss["games"][str(n)], summary[n]
        assert len(g) == len(b) == s["games"] == 100 and all(r["score_at_boss"] is not None for r in b), n
        per = stat([sum(r["ships_at_boss"]) / len(r["ships_at_boss"]) for r in b if r["ships_at_boss"]])
        assert all(abs(x - y) < 1e-9 for x, y in zip(per, boss["steps_a_ship"][str(n)].values())), n
        left = [int(r["ships_at_first_boss"]) for r in g]
        steps[n] = per
        col[n] = {
            "clears": s["cleared_stage1"], "left": stat(left), "by": " / ".join(str(left.count(k)) for k in (1, 2, 3)), "first": stat([int(r["ship1"]) for r in g]), "reach": s["first_ship_reached_boss"],
            "points": stat([r["score_at_boss"] for r in b]), "steps": per, "longest": max(x for r in b for x in r["ships_at_boss"]), "ships": sum(len(r["ships_at_boss"]) for r in b),
            "distance": (s["distance"]["mean"], s["distance"]["se"]), "score": (s["score"]["mean"], s["score"]["se"]), "late": s["late_boss"],
        }
    a, z = col[SETS[0]], col[SETS[-1]]
    label = outcome([col[n]["clears"] for n in SETS[1:]], steps[SETS[0]], steps[SETS[-1]])
    diff, bar = steps[SETS[-1]][0] - steps[SETS[0]][0], 2 * math.hypot(steps[SETS[0]][1], steps[SETS[-1]][1])
    each = {n: [sum(r["ships_at_boss"]) / len(r["ships_at_boss"]) for r in boss["games"][str(n)]] for n in SETS}
    rng, again = random.Random(0), 0
    for _ in range(DRAWS):
        x, y = (stat(rng.choices(each[n], k=100)) for n in (SETS[0], SETS[-1]))
        again += outcome([0, 0, 0], x, y) == label
    full = {n: [r["ships_at_boss"] for r in boss["games"][str(n)] if len(r["ships_at_boss"]) == 3] for n in SETS}
    same = [stat([sum(g) / 3 for g in full[n]]) for n in (SETS[0], SETS[-1])]
    # A game's first loss at the boss, and the mean of its later ones (games that lose more than one ship there).
    firsts = {n: [r["ships_at_boss"][0] for r in boss["games"][str(n)]] for n in SETS}
    later = {n: [sum(r["ships_at_boss"][1:]) / len(r["ships_at_boss"][1:]) for r in boss["games"][str(n)] if len(r["ships_at_boss"]) > 1] for n in SETS}
    opening = min(x for v in firsts.values() for x in v)
    soonest = min(x for n in SETS for r in boss["games"][str(n)] for x in r["ships_at_boss"][1:])
    gain = [(stat(v[SETS[-1]])[0] - stat(v[SETS[0]])[0], math.hypot(stat(v[SETS[0]])[1], stat(v[SETS[-1]])[1])) for v in (firsts, later)]
    assert soonest < opening / 5 and gain[0][0] < 1.5 * gain[0][1] and gain[1][0] > 4 * gain[1][1]
    assert bar < diff < 1.2 * bar and steps[SETS[1]][0] < steps[SETS[0]][0] and same[1][0] - same[0][0] > 2 * math.hypot(same[0][1], same[1][1])
    small = [r for r in summary.values() if r["kind"] == "eval" and r["snapshot"] > SETS[0]]
    assert label == "It lasts longer but doesn't win" and not any(c["clears"] for c in col.values()) and not any(r["cleared_stage1"] for r in summary.values()) and not run["recorded_cleared"]
    late = [x for x in run["late"] if x["step"] in SETS]
    assert len(late) == 1 and late[0]["step"] == SETS[1] and len(run["worker_deaths"]) == 1 and run["starts"] == 1
    over = sum(max(0, x - 2324) for x in late[0]["ships"]) / len(late[0]["ships"])
    pm = lambda v, d=0: "{:,.{d}f} ({:,.{d}f})".format(*v, d=d)  # noqa: E731
    row = lambda name, f: "| %s | %s |" % (name, " | ".join(str(f(col[n])) for n in SETS))  # noqa: E731
    minutes = JOB_MIN + RERUN_MIN
    text = [
        "# `lstm-kick` seed 3 from 10M to 25M steps: results",
        "",
        "An exploratory extension of the 2x2, outside its comparison. The plan, with the outcome table fixed before the start, is in [../plan.md](../plan.md), \"Plan changes\", 2026-12-15 and 2026-12-16. `results.py` writes this file.",
        "",
        "## Outcome: it lasts longer at the boss but doesn't win, just over the line",
        "",
        "**\"%s\"**, by the plan's table. It cleared stage 1 in 0 of 100 games at 15M, 0 of 100 at 20M and 0 of 100 at 25M. A ship lasts %.1f agent steps at the boss at 25M against %.1f at 10M. That is %.1f more, and the table asks for more than %.1f (2 standard errors of the difference)." % (label, steps[SETS[-1]][0], steps[SETS[0]][0], diff, bar),
        "",
        "**The gain is small and only just passes.** It is %.0f%%, about %.1f seconds of play a ship. At 15M the number was below 10M's. Worked out after the run, and not part of the table: with each set's 100 games drawn again at random, the 25M set passes the line in %.0f%% of %s tries. In the rest the label would be \"No progress\". The standard errors and this %.0f%% cover only the luck of the games, not the luck of training, which one run can't measure." % (100 * diff / steps[SETS[0]][0], diff * 4 / 60, 100 * again / DRAWS, "{:,}".format(DRAWS), 100 * again / DRAWS),
        "",
        "The plan's reading of this row: tuning gamma and lambda matters more.",
        "",
        "**On the way to the boss the run improved clearly:** its first ship reaches it in %d of 100 games, up from %d." % (z["reach"], a["reach"]),
        "",
        "## The four 100-game sets",
        "",
        "Means over 100 games (seeds 1000 to 1099), with the standard error in brackets. \"25M\" is step 24,999,936, the last whole rollout.",
        "",
        "| | 10M | 15M | 20M | 25M |",
        "|---|---|---|---|---|",
        row("Games that clear stage 1", lambda c: c["clears"]),
        row("Ships left at the boss", lambda c: pm(c["left"], 2)),
        row("Games with 1 / 2 / 3 ships there", lambda c: c["by"]),
        row("How far the first ship gets", lambda c: pm(c["first"])),
        row("Games whose first ship reaches the boss", lambda c: c["reach"]),
        row("Agent steps a ship lasts at the boss", lambda c: pm(c["steps"], 1)),
        row("Longest any ship lasts there", lambda c: c["longest"]),
        row("Points a game makes at the boss", lambda c: pm(c["points"])),
        row("Distance", lambda c: pm(c["distance"])),
        row("Score", lambda c: pm(c["score"])),
        row("Games with a late boss", lambda c: c["late"]),
        "",
        "## Reading",
        "",
        "Made after the run. The outcome table doesn't use it.",
        "",
        "- **Distance has almost no room left.** The boss enters at about 2,324 on the distance clock, and without a clear a game's distance hardly passes that. The 25M games average {:,.0f}. So distance can hardly show more progress, and it says nothing about the boss fight.".format(z["distance"][0]),
        "- **More ships reach the boss, and each lasts a little longer there.** {} ships are lost at the boss in the 100 games at 25M, against {} at 10M ({:+.0f}%). Points made there rise by {:.0f}%.".format(z["ships"], a["ships"], 100 * (z["ships"] / a["ships"] - 1), 100 * (z["points"][0] / a["points"][0] - 1)),
        "- **The gain isn't only that more games bring all 3 ships.** In the games that do, a ship lasts %.1f steps (%.1f) at 25M against %.1f (%.1f) at 10M." % (*same[1], *same[0]),
        "- **First and later ships can't be compared by these steps.** In all 400 games no first ship is lost at the boss before step %d, so every first ship's count holds the same long opening. Later ships are lost from step %d on. Each can only be compared with its own kind at another snapshot." % (opening, soonest),
        "- **Nearly all of the gain is in the later ships.** Worked out after the run, from the same replay (mean over games, standard error in brackets; %s games lose a second ship there):" % ", ".join(str(len(later[n])) for n in SETS),
        "",
        "  | Agent steps a ship lasts at the boss | 10M | 15M | 20M | 25M |",
        "  |---|---|---|---|---|",
        "  | The first ship there, opening included | %s |" % " | ".join(pm(stat(firsts[n]), 1) for n in SETS),
        "  | The later ships | %s |" % " | ".join(pm(stat(later[n]), 1) for n in SETS),
        "",
        "  From 10M to 25M the first ship gains %.1f steps (%.1f standard errors), the later ones %.1f (%.1f standard errors, %+.0f%%). So the %.0f%% above averages a part that hardly moved with one that did." % (gain[0][0], gain[0][0] / gain[0][1], gain[1][0], gain[1][0] / gain[1][1], 100 * gain[1][0] / stat(later[SETS[0]])[0], 100 * diff / steps[SETS[0]][0]),
        "- **Zoey saw in the recorded game** that the agent plays well while powered up, but doesn't pick up power-ups once it has lost its power. That isn't measured yet.",
        "- **The learning rate falls on a line to 0 at 25M,** so the last few million steps change the policy little. This run can't tell whether a higher rate would have got further.",
        "- **One run, picked by hand.** It is the best of the 2x2's 12 runs, chosen after their results. The outcome is about this run, not about the recipe, and a failure to clear doesn't show that the recipe can't.",
        "",
        "## How it ran",
        "",
        "- **The smaller evaluations agree:** 0 clears in the %d games (10 each) at the other snapshots from 11M to 24M, and 0 in the %d recorded games of the whole run. The plan doesn't count these." % (sum(r["games"] for r in small), run["recorded_games"]),
        "- **The boss replay ran on the Mac, not on TheaterPC.** The steps and points at the boss come from playing the 400 games again with `bossfight.py`. On TheaterPC its process pool crashed twice, with 8 workers both times. The same script, unchanged, then ran on the Mac's CPU with 4 workers and the same FBNeo version (59f8620), from copies of the snapshots checked by SHA-256. All 400 games end with the stored score, frames, ships, boss clocks and stage. The 10M set gives the same {:.4f} (SE {:.4f}) as the Mac's replay from before the run.".format(*steps[SETS[0]]),
        "- **One evaluation worker died** during the 25M games (access violation, while loading the emulator for game seed %d). A new worker played that game, so none is missing. The crashes are followed up in ZOE-182." % run["worker_deaths"][0]["task"][3],
        "- **Late bosses:** a bomb still going off can hold the boss back while the distance clock runs on (../results.md, \"Deviations\"). Counted again from the stored games, as summary.json has it: 1 of these 400 games, at 15M (seed {}, boss at {:,}). It adds about {:.0f} frames to that game and {:.1f} to the 15M mean.".format(late[0]["seed"], late[0]["clock"], over, over / 100),
        "- **The clock:** this run keeps the 2x2's `StageClock`, so its distances compare with the 12 runs'. The newer `ScrollClock` in lib/gthrl, which leaves out such frames, came later.",
        "- **The code:** training, evaluations and the replays used src/ and lib/ at research `0d8a456`, the 2x2's own, through `extend.py` and `bossfight.py`.",
        "- **Training** went from step 10,000,384 to {:,} in one start, without a crash of the trainer. It took {:.0f} minutes with its evaluations, of the 900 allowed. With the GPU test, the copy and both failed replays TheaterPC was used for {:,} minutes, which makes {:,} of the 5,760 with the 2x2's {:,}.".format(run["end"]["global_step"], run["minutes"], minutes, OUTSIDE_MIN + minutes, OUTSIDE_MIN),
        "",
        "## Files",
        "",
        "- `summary.json`: a row per snapshot, written by the run. `bossfight.json`: the replay, with every ship's steps at the boss. `games.csv`: each evaluated game from 10M on. `run.json`: minutes, late bosses, the worker's death.",
        "- `collect.py` gathers these from the run's folder and checks them against each other and the stored games. `results.py` writes this file.",
        "- The whole run (908 files; checkpoint, snapshots, evaluations, recordings) is in `D:\\research\\checkpoints\\gunbird-2x2\\extend-25M` on TheaterPC, checked by SHA-256.",
        "",
    ]
    with open(os.path.join(HERE, "results.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(text))


if __name__ == "__main__":
    main()
