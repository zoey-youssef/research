# `lstm-kick` seed 3 from 10M to 25M steps: results

An exploratory extension of the 2x2, outside its comparison. The plan, with the outcome table fixed before the start, is in [../plan.md](../plan.md), "Plan changes", 2026-12-15 and 2026-12-16. `results.py` writes this file.

## Outcome: it lasts longer at the boss but doesn't win, just over the line

**"It lasts longer but doesn't win"**, by the plan's table. It cleared stage 1 in 0 of 100 games at 15M, 0 of 100 at 20M and 0 of 100 at 25M. A ship lasts 274.6 agent steps at the boss at 25M against 255.8 at 10M. That is 18.8 more, and the table asks for more than 17.3 (2 standard errors of the difference).

**The gain is small and only just passes.** It is 7%, about 1.3 seconds of play a ship. At 15M the number was below 10M's. Worked out after the run, and not part of the table: with each set's 100 games drawn again at random, the 25M set passes the line in 60% of 10,000 tries. In the rest the label would be "No progress". The standard errors and this 60% cover only the luck of the games, not the luck of training, which one run can't measure.

The plan's reading of this row: tuning gamma and lambda matters more.

**On the way to the boss the run improved clearly:** its first ship reaches it in 97 of 100 games, up from 64.

## The four 100-game sets

Means over 100 games (seeds 1000 to 1099), with the standard error in brackets. "25M" is step 24,999,936, the last whole rollout.

| | 10M | 15M | 20M | 25M |
|---|---|---|---|---|
| Games that clear stage 1 | 0 | 0 | 0 | 0 |
| Ships left at the boss | 2.62 (0.05) | 2.88 (0.03) | 2.90 (0.03) | 2.97 (0.02) |
| Games with 1 / 2 / 3 ships there | 2 / 34 / 64 | 0 / 12 / 88 | 0 / 10 / 90 | 0 / 3 / 97 |
| How far the first ship gets | 2,068 (36) | 2,226 (30) | 2,245 (27) | 2,288 (22) |
| Games whose first ship reaches the boss | 64 | 88 | 90 | 97 |
| Agent steps a ship lasts at the boss | 255.8 (6.7) | 243.7 (4.3) | 266.4 (5.7) | 274.6 (5.4) |
| Longest any ship lasts there | 744 | 580 | 588 | 615 |
| Points a game makes at the boss | 22,206 (658) | 25,342 (449) | 27,254 (469) | 28,578 (285) |
| Distance | 2,234 (13) | 2,291 (10) | 2,297 (9) | 2,311 (7) |
| Score | 50,664 (768) | 55,064 (504) | 57,458 (518) | 58,759 (345) |
| Games with a late boss | 0 | 1 | 0 | 0 |

## Reading

Made after the run. The outcome table doesn't use it.

- **Distance has almost no room left.** The boss enters at about 2,324 on the distance clock, and without a clear a game's distance hardly passes that. The 25M games average 2,311. So distance can hardly show more progress, and it says nothing about the boss fight.
- **More ships reach the boss, and each lasts a little longer there.** 297 ships are lost at the boss in the 100 games at 25M, against 262 at 10M (+13%). Points made there rise by 29%.
- **The gain isn't only that more games bring all 3 ships.** In the games that do, a ship lasts 271.0 steps (4.9) at 25M against 248.3 (5.7) at 10M.
- **First and later ships can't be compared by these steps.** In all 400 games no first ship is lost at the boss before step 304, so every first ship's count holds the same long opening. Later ships are lost from step 51 on. Each can only be compared with its own kind at another snapshot.
- **Nearly all of the gain is in the later ships.** Worked out after the run, from the same replay (mean over games, standard error in brackets; 98, 100, 100, 100 games lose a second ship there):

  | Agent steps a ship lasts at the boss | 10M | 15M | 20M | 25M |
  |---|---|---|---|---|
  | The first ship there, opening included | 360.7 (7.1) | 349.6 (5.2) | 363.6 (4.8) | 370.1 (5.4) |
  | The later ships | 178.8 (6.2) | 185.7 (5.6) | 213.2 (8.0) | 226.0 (7.1) |

  From 10M to 25M the first ship gains 9.4 steps (1.1 standard errors), the later ones 47.2 (5.0 standard errors, +26%). So the 7% above averages a part that hardly moved with one that did.
- **Zoey saw in the recorded game** that the agent plays well while powered up, but doesn't pick up power-ups once it has lost its power. That isn't measured yet.
- **The learning rate falls on a line to 0 at 25M,** so the last few million steps change the policy little. This run can't tell whether a higher rate would have got further.
- **One run, picked by hand.** It is the best of the 2x2's 12 runs, chosen after their results. The outcome is about this run, not about the recipe, and a failure to clear doesn't show that the recipe can't.

## How it ran

- **The smaller evaluations agree:** 0 clears in the 120 games (10 each) at the other snapshots from 11M to 24M, and 0 in the 24 recorded games of the whole run. The plan doesn't count these.
- **The boss replay ran on the Mac, not on TheaterPC.** The steps and points at the boss come from playing the 400 games again with `bossfight.py`. On TheaterPC its process pool crashed twice, with 8 workers both times. The same script, unchanged, then ran on the Mac's CPU with 4 workers and the same FBNeo version (59f8620), from copies of the snapshots checked by SHA-256. All 400 games end with the stored score, frames, ships, boss clocks and stage. The 10M set gives the same 255.8367 (SE 6.7246) as the Mac's replay from before the run.
- **One evaluation worker died** during the 25M games (access violation, while loading the emulator for game seed 1091). A new worker played that game, so none is missing. The crashes are followed up in ZOE-182.
- **Late bosses:** a bomb still going off can hold the boss back while the distance clock runs on (../results.md, "Deviations"). Counted again from the stored games, as summary.json has it: 1 of these 400 games, at 15M (seed 1096, boss at 2,442). It adds about 79 frames to that game and 0.8 to the 15M mean.
- **The clock:** this run keeps the 2x2's `StageClock`, so its distances compare with the 12 runs'. The newer `ScrollClock` in lib/gthrl, which leaves out such frames, came later.
- **The code:** training, evaluations and the replays used src/ and lib/ at research `0d8a456`, the 2x2's own, through `extend.py` and `bossfight.py`.
- **Training** went from step 10,000,384 to 24,999,936 in one start, without a crash of the trainer. It took 643 minutes with its evaluations, of the 900 allowed. With the GPU test, the copy and both failed replays TheaterPC was used for 659 minutes, which makes 5,303 of the 5,760 with the 2x2's 4,644.

## Files

- `summary.json`: a row per snapshot, written by the run. `bossfight.json`: the replay, with every ship's steps at the boss. `games.csv`: each evaluated game from 10M on. `run.json`: minutes, late bosses, the worker's death.
- `collect.py` gathers these from the run's folder and checks them against each other and the stored games. `results.py` writes this file.
- The whole run (908 files; checkpoint, snapshots, evaluations, recordings) is in `D:\research\checkpoints\gunbird-2x2\extend-25M` on TheaterPC, checked by SHA-256.
