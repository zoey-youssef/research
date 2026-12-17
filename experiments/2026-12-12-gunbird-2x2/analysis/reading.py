"""Adds the Reading, the deviations and the notes to the results.md the run wrote.

    python3 analysis/reading.py <the run's own results.md>

writes results.md beside plan.md. The run's own file is on TheaterPC, in the clone that ran:
D:\\research\\gunbird-2x2\\run-0d8a456\\experiments\\2026-12-12-gunbird-2x2\\results.md.

Every measured number in the text comes from results.json, games.csv, extend/summary.json or the run's results.md;
the asserts hold the sentences to them. What isn't in those files (minutes spent outside the
run's ledger, what happened when, the replays of the late bosses) is from plan.md, the run's log
and the notes made after the run."""

from __future__ import annotations

import json
import os
import sys

import numpy as np

import numbers_2x2 as N
from numbers_2x2 import rule


def critics(text):
    """{run: (critic's error, a constant's)} from the run's own table."""
    rows = text.split("| Run | Critic's error |")[1].split("\n\n")[0].splitlines()[2:]
    return {c[1].strip(" `"): (float(c[2]), float(c[3])) for c in (r.split("|") for r in rows)}


def main(raw):
    res, finals = N.load()
    runs = N.check(res, finals)
    with open(raw, encoding="utf-8") as f:
        text = f.read()
    command = " --ram-cap-gb 26 --exploratory`"  # src/main.py's text lacks a flag that it requires
    assert text.count(command) == 1
    text = text.replace(command, " --ram-cap-gb 26 --exploratory --lstm-norm yes`")
    cut = "\n## Deviations from the plan\n\n- none\n", "\n## Notes\n\n- none\n", "\n## The four cells\n"
    assert all(text.count(c) == 1 for c in cut), "not the run's own results.md"

    d = {c: [r["distance_mean"] for r in runs[c]] for c in rule.CELLS}
    mean = {c: rule.mean(v) for c, v in d.items()}
    score = {c: rule.mean([r["score_mean"] for r in runs[c]]) for c in rule.CELLS}
    ship = N.ships(finals)
    first = {run: round(100 * share[0]) for run, (_, share) in ship.items()}
    again, crit, out = N.replayed(finals), critics(text), res["rule"]
    total, base = sum(len(g) for g in finals.values()), res["metrics"]
    by = lambda c: ", ".join(str(first["%s-seed%d" % (c, s)]) for s in N.SEEDS)  # noqa: E731
    kicked, plain = (sum(v for k, v in first.items() if ("-kick-" in k) == w) for w in (True, False))
    share2, share3 = (min(s[i] for _, s in ship.values()) for i in (1, 2))
    closest = d["lstm-kick"][0] - d["lstm"][0]
    crits = lambda c: ", ".join("%.1f" % crit["%s-seed%d" % (c, s)][0] for s in N.SEEDS)  # noqa: E731
    clears = sum(int(g["stages_cleared"]) for rows in finals.values() for g in rows)
    two = rule.mean(d["lstm-kick"][:2])
    games = N.everyone()
    late, met = N.late_bosses(games), [g for g in games if int(g["bosses"])]
    met_plain = [g for g in met if "-kick-" not in g["player"]]
    late_final = [g for g in late if g["evaluation"] == "final"]
    flat = N.capped(finals)
    flat_d = {c: [flat["%s-seed%d" % (c, s)] for s in N.SEEDS] for c in rule.CELLS}
    old = [g for g in games if g["player"].startswith("pilot")]
    old_first = sum(g["ships_at_first_boss"] == "3" for g in old)
    best = sorted(first.values())[-2:]
    firsts = [clock[0] for clock, _ in ship.values()]
    others = [x for clock, _ in ship.values() for x in clock[1:]]

    assert len(late_final) == 1 and late_final[0]["player"] == "lstm-kick-seed2" and all("-kick-" in g["player"] for g in late)
    assert {k: v[0] for k, v in rule.choices(flat_d).items()} == {k: v["wins"] for k, v in out["choices"].items()}
    assert rule.wins(flat_d["lstm-kick"], flat_d["stack-kick"]) == out["wins"]
    assert best == [first["stack-kick-seed2"], first["lstm-kick-seed3"]] and sum(v > 100 * old_first / len(old) for v in first.values()) == 1
    ledger = res["wall_clock_s"] / 60

    assert out["outcome"] == "close" and (out["best"], out["second"]) == ("lstm-kick", "stack-kick") and clears == 0
    assert out["choices"]["kickstart_wins"]["wins"] == 16 and 0 < closest < 3 and two < mean["stack-kick"] < mean["lstm-kick"]
    assert score["stack-kick"] > score["lstm-kick"] and share3 == 1.0
    assert first["lstm-kick-seed3"] > 2 * max(v for k, v in first.items() if k != "lstm-kick-seed3")

    boss = N.ships_at_boss(finals)
    order = sorted(rule.CELLS, key=lambda c: -boss[c]["mean"])
    assert order == ["lstm-kick", "stack-kick", "lstm", "stack"] and not any(b["games"][0] for b in boss.values())
    assert [(c, s) for c in rule.CELLS for s, m in zip(N.SEEDS, boss[c]["medians"]) if m == 3] == [("lstm-kick", 3)]

    reading = [
        "",
        "## Reading",
        "",
        "Made after the runs. The rule above doesn't use any of it.",
        "",
        "### Ships left at the first boss",
        "",
        "| Cell | Mean | Median | Mean by seed | Games with 1 / 2 / 3 ships |",
        "|---|---|---|---|---|",
        *("| `%s` | %.2f | %g | %s | %s |" % (c, boss[c]["mean"], boss[c]["median"], " / ".join("%.2f" % m for m in boss[c]["seeds"]), " / ".join(str(n) for n in boss[c]["games"][1:])) for c in order),
        "",
        "How many of its 3 ships a game still has when the first boss enters, over each cell's 300 final games. This measure was chosen after the runs, because it separates the cells well, and isn't part of the plan's rule.",
        "",
        "Each kickstarted cell's lead comes from one seed. Without its best seed `lstm-kick` averages %.3f and `stack-kick` %.3f, close to the %.2f of `lstm` and the %.2f of `stack`. Only `lstm-kick` seed 3 reaches the boss with all 3 ships in most of its games." % (boss["lstm-kick"]["without_best"], boss["stack-kick"]["without_best"], boss["lstm"]["mean"], boss["stack"]["mean"]),
        "",
        "### What else the runs show",
        "",
        "- **The kickstart reads \"clearly farther\", but the evidence is thin.** It wins %d of 18 pairs, and 16 is the least that counts as clear. One of the 16 is `lstm-kick` seed 1 over `lstm` seed 1, by %.1f frames. With each run's 100 games drawn again at random, the count reaches 16 in only %.0f%% of %s tries. The average gain is %.0f frames with 4 frames and %.0f with the LSTM, and much of the second is `lstm-kick` seed 3." % (out["choices"]["kickstart_wins"]["wins"], closest, 100 * again["kickstart_wins", rule.CLEARLY_FARTHER], "{:,}".format(N.BOOT_N), mean["stack-kick"] - mean["stack"], mean["lstm-kick"] - mean["lstm"]),
        "- **`lstm-kick` leads because of one run.** Its seed 3 gets to %s, the farthest of all 12. Its other two average %s, below `stack-kick`'s %s. Three seeds can't say whether seed 3 was luck." % tuple("{:,.0f}".format(x) for x in (d["lstm-kick"][2], two, mean["stack-kick"])),
        "- **LSTM or 4 frames: still open.** Without the kickstart the LSTM's average is %.0f frames behind, with it %.0f ahead." % (mean["stack"] - mean["lstm"], mean["lstm-kick"] - mean["stack-kick"]),
        "- **That comparison isn't only about the network.** `lstm-kick` has a longer, gentler phase 1 and less PPO, and the LSTM cells have a LayerNorm. The critics that phase 1 handed to PPO differed too: squared error %s for `lstm-kick` and %s for `stack-kick` (seeds 1 to 3), where always guessing the mean return gives %.1f." % (crits("lstm-kick"), crits("stack-kick"), crit["lstm-kick-seed1"][1]),
        "- **The boss stops every agent.** All {:,} final games reach the first boss and none beats it. The boss nearly always enters at about {:,} on the distance clock, so without a clear a game's distance hardly passes that. In {} of the {:,} evaluated games that met it, it entered later (Deviations).".format(total, N.BOSS_CLOCK, len(late), len(met)),
        "- **Only the first ship still has much room to improve.** The runs' second and third ships average {:,.0f} to {:,.0f}, near the {:,} limit. Their first ships average {:,.0f} to {:,.0f}, and most of the difference between runs is there.".format(min(others), max(others), N.BOSS_CLOCK, min(firsts), max(firsts)),
        "- **First ships that reach the boss,** out of 100 games, seeds 1 to 3: `stack` %s; `lstm` %s; `stack-kick` %s; `lstm-kick` %s. That is %d of 600 with the kickstart and %d of 600 without, but two runs give %d of the %d. The other four kickstarted runs give %d of 400." % (*(by(c) for c in rule.CELLS), kicked, plain, sum(best), kicked, kicked - sum(best)),
        "- **The kickstart isn't the only way to get the first ship there.** The first pilot had no kickstart and the old reward, and its first ship reached the boss in %d of %d games (one run). That is a higher share than in 11 of these 12 runs." % (old_first, len(old)),
        "- **The old reward's pilot got about as far.** Its 10M checkpoint reaches %s [%s, %s] in 30 games, but scores only %s. The new runs score about three times that." % tuple("{:,.0f}".format(x) for x in (*pilot(base, "distance_mean"), pilot(base, "score_mean")[0])),
        "",
        "### The choice for the user",
        "",
        "| | `stack-kick` | `lstm-kick` |",
        "|---|---|---|",
        "| Distance | {:,.0f} | {:,.0f} |".format(mean["stack-kick"], mean["lstm-kick"]),
        "| Distance by seed | %s | %s |" % tuple(", ".join("{:,.0f}".format(x) for x in d[c]) for c in ("stack-kick", "lstm-kick")),
        "| Score | {:,.0f} | {:,.0f} |".format(score["stack-kick"], score["lstm-kick"]),
        "| Games past stage 1 | 0 of 300 | 0 of 300 |",
        "| Training speed | about 500 steps/s | about 390 steps/s |",
        "| Phase 1 | passed every time | needed a longer one after 2 of 3 failed |",
        "",
        "The plan's tie-breaker picks `stack-kick`, on score alone.",
    ]
    deviations = [
        "**Premise P9 doesn't always hold: the first boss can enter late.** The plan assumes that it enters at the same clock value in every game, and stops the run if the baselines show otherwise. They didn't, and nothing checked the trained agents' games. In {} of the {:,} evaluated games that met the boss, it entered {} to {} frames late. All {} are from kickstarted runs, {} of them played by networks that had only imitated. None of the {:,} games of the plain runs and the baselines shows it.".format(len(late), len(met), min(max(N.clocks(g)) for g in late) - N.BOSS_CLOCK, max(max(N.clocks(g)) for g in late) - N.BOSS_CLOCK, len(late), sum(g["evaluation"] == "imitation" for g in late), len(met_plain)),
        "**Why the boss enters late: a bomb is still going off when the stage's scroll ends.** The scroll itself ends on time, at clock 2,321 to 2,324. The game then holds the boss back until the bomb is over. All 21 late games were replayed after the run, and each ended exactly as stored. With the same inputs, but without the bombs pressed near the scroll's end, the boss enters on time in 21 of 21.",
        "**What a late boss does to the distance:** the fault is in our clock, not in the game. The clock counts until the boss enters, also while the stage stands still. So a late bomb can add up to about 128 frames to each ship that reaches the boss, without it getting any farther. Only one final game is affected: `lstm-kick` seed 2, game seed {}, where the boss entered at {:,} and the distance is {:,.0f}. With every clock held to {:,}, that game loses {:.0f} frames and the run's mean {:.1f}. No run pair changes sides, so the rule gives the same result.".format(late_final[0]["seed"], max(N.clocks(late_final[0])), float(late_final[0]["distance"]), N.BOSS_CLOCK, float(late_final[0]["distance"]) - np.mean(np.minimum(N.clocks(late_final[0]), N.BOSS_CLOCK)), d["lstm-kick"][1] - flat["lstm-kick-seed2"]),
        "**The plan was changed during the run, each time before the runs it affects** (plan.md, \"Plan changes\"): phase 1's check; phase 1's critic, which no longer shapes the features the network learns, in both kickstarted cells; the LayerNorm in the LSTM cells; `lstm-kick`'s longer phase 1; the order of the runs; and the budget, from 5,000 to 5,760 minutes. The hypothesis, the rule and the metrics didn't change.",
        "**`lstm-kick` got a second attempt at its settings; the other cells didn't.** Its first phase 1 failed the check on 2 of 3 seeds. The new one was chosen on phase 1's check, before any `lstm-kick` run had played PPO. All three first phase 1s were dropped, the one that passed included.",
        "**The runs used two versions of the code.** `stack`, `lstm` and `stack-kick` seed 1 ran at `a5081b9`, the other nine at `0d8a456`, which changes only `lstm-kick`'s phase 1 and the reporting. In small CPU runs the other three cells end with the same weights under both. `run_code` in results.json gives each run's version.",
        "**The run was started six times.** The first job was stopped on purpose to let the LSTM cells in. The second crashed at once: the projection had no speed for the LSTM. Renaming one state file (`parallel.json`) got past that. The third stopped at a wrong projection, the fourth and fifth at planned pauses. `stack-kick` seed 1 was resumed from a checkpoint at 606,208 steps, with new games in its environments.",
        "**One number in the run's state was corrected by hand, with the supervisor's OK.** The projection counted finished training twice and gave 5,773 minutes, over the 5,760 ceiling. It was set to 5,321 in `measure.json`, which keeps the old value and the reason. No result depends on it.",
        "**`lstm-kick`'s pilot was started by accident beside `stack-kick` seed 1** and stopped after about 2 minutes. That run trained more slowly from 4.70M to 4.74M steps. Nothing else in it was touched.",
        "**Time outside the run's clock.** `wall_clock_s` is %s minutes. The pilot for `lstm-kick` and a GPU smoke add 116, which makes %s of the 5,760. Two short phase 1 pilots before the run took another 58, and the GPU checks before it weren't added up. Downloads weren't measured." % ("{:,.0f}".format(ledger), "{:,.0f}".format(ledger + 116.1)),
        "**results.json says `dirty: true` for the code, but the code was clean.** All six starts recorded a clean tree. At the end the run's own `games.csv` and `training.csv` were there, and the check counts them as changes.",
    ]
    assert len(res["invocations"]) == 6 and not any(i["dirty"] for i in res["invocations"])
    with open(os.path.join(N.HERE, "extend", "summary.json"), encoding="utf-8") as f:
        further = [r for r in json.load(f) if r["kind"] == "final"]
    assert [r["snapshot"] for r in further] == [10_000_000, 15_000_000, 20_000_000, 24_999_936] and not any(r["cleared_stage1"] for r in further)
    assert further[0]["first_ship_reached_boss"] == first["lstm-kick-seed3"]
    notes = [
        "**One evaluation worker died,** at 12:49 ET on 2026-12-15, with exit code 3, while playing `stack-seed3`'s recorded game at 9M steps. A new worker played it again and it finished on the second try, so no game is missing. The cause is unknown: its log was empty, Windows logged nothing we could read, and running out of memory would have given code 77. The run was using 12.4 GB of its 26 GB cap.",
        "**The luck of the games hardly touches the outcome.** With each run's games drawn again, it stays \"close\" in %.1f%% of tries. The luck of training is the larger unknown, and 3 seeds measure it poorly." % (100 * again["outcome", "close"]),
        "**One run went on to 25M steps, and still never clears stage 1.** `lstm-kick` seed 3, picked by Zoey after these results, gives 0 clears in 100 games at 15M, 20M and 25M. By the plan's table it \"lasts longer but doesn't win\": a ship lasts a little longer at the boss than at 10M, only just past the table's line. Its first ship does get there in %d of 100 games, up from %d. It is outside the 2x2's comparison: [extend/results.md](extend/results.md)." % (further[-1]["first_ship_reached_boss"], first["lstm-kick-seed3"]),
        "**Known faults in the frozen code,** none of which changes a result: the projection counts finished training twice after a resume, and crashes when a held network is let in; `--accept-projection` removes the time ceiling altogether; some comments still call the LayerNorm a proposal; and the command it writes under Reproduce lacked `--lstm-norm yes`, which the run requires (corrected above).",
        "**Per-game data:** [games.csv](games.csv) has every evaluated game and [training.csv](training.csv) the training curves. `analysis/numbers_2x2.py` recomputes the rule and the Reading's numbers from them, and `analysis/reading.py` adds this text to the run's own results.md, which is kept in the clone that ran, `D:\\research\\gunbird-2x2\\run-0d8a456`, on TheaterPC.",
        "**Dates:** the date at the top is the day the run ended. It began on {}.".format(res["invocations"][0]["start"][:10]),
        "**For later experiments:** this distance needs a clock that counts only while the scroll moves. Until it has one, report late bosses in the trained agents' games beside it.",
        "**Where the files are:** the run folder (evaluations, recordings, clips, logs, snapshots; 4,298 files) is copied to `D:\\research\\checkpoints\\gunbird-2x2\\run-folder-0d8a456` on TheaterPC, the final checkpoints to `runs\\` beside it and the recorded 10M games to `games\\`. Every copy equals its source by SHA-256.",
    ]
    bullets = lambda xs: "\n".join("- " + x for x in xs) + "\n"  # noqa: E731
    text = text.replace(cut[2], "\n".join(reading) + "\n" + cut[2])
    text = text.replace(cut[0], "\n## Deviations from the plan\n\n" + bullets(deviations))
    text = text.replace(cut[1], "\n## Notes\n\n" + bullets(notes))
    with open(os.path.join(N.HERE, "results.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def pilot(metrics, key):
    """(value, low, high) of the first pilot's 10M checkpoint."""
    names = [k for k in metrics if "pilot" in k and k.endswith("." + key)]
    assert len(names) == 1, names
    m = metrics[names[0]]
    return m["value"], m["ci"]["low"], m["ci"]["high"]


if __name__ == "__main__":
    main(sys.argv[1])
