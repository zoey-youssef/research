# boss-longer - whether the two whole-fight practice runs get further into Gunbird's first boss fight when they train on from 2M to 6M steps at a held learning rate: results

**Training on to 6M steps at a held learning rate: not shown. Neither agent meets its bars: more steps of this kind don't show a gain by 6M. A true gain of about 6 points could still have been missed.**

Experiment `2026-12-24-boss-longer`, run on 2026-12-24 at research `77c54eaf7db5` (code id `inputs.src` `5bcc5488bc11`), exploratory. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json).

## Reading the result

Looked at after the games. The verdict comes from the plan's rules, not from here. Differences are in points on the same places, with 95% ranges for luck in the games over the ten wins. **There is one run per agent, so luck in training is in none of the ranges.**

- **The check at 4M wasn't answered while the runs trained, so it stopped nothing. It would have stopped `whole-pair2`:** its 4M snapshot reached the last form in 47 of 300 games, and more than 52 were needed. The cause was a mistake in the script that looked for new snapshots on TheaterPC. It joined two `if exist ... else ...` commands with `&`, and Windows' command line counts everything after the first `else` as part of it. With the first file there, the second was never looked at, so the script never reported a snapshot. The games were played after the training had ended. By the plan a stopped run counts as failed. `whole-pair2` also fails at 6M, so the verdict is the same either way. Its numbers at 5M and 6M exist only because the answer never came.
- **Reach goes up and down without a trend.** At 2M, 3M, 4M, 5M and 6M, of 300: `whole-pair1` 54, 58, 45, 61, 44; `whole-pair2` 38, 37, 47, 37, 56. The agents end on opposite sides: against its starting agent `whole-pair1` is at -6.0 (-10.7 to -1.7) and `whole-pair2` at +1.3 (-4.7 to +7.7), both together at -2.3 (-6.3 to +1.7). Against 2M, both together: +1.3 (-2.0 to +5.5). The last snapshot of `whole-pair2` is its best, but one snapshot after such swings doesn't show a rise.
- **Only `whole-pair2` lasts longer in the fight from the middle,** in seconds against the starting agents: `whole-pair1` -0.2 (-1.5 to +1.0), `whole-pair2` +5.4 (+3.6 to +7.2). That wasn't a bar.
- **In the late games both agents kill the boss less often than at 2M, and outlast it more often.** Outlasting makes up for only part of the lost kills.

| Late games, of 1,052 (C, LR) | Killed | Outlasted | Killed or outlasted |
|---|---|---|---|
| Starting agents | 257 and 282 | 18 and 8 | 275 and 290 |
| At 2M | 307 and 311 | 5 and 12 | 312 and 323 |
| At 6M | 197 and 246 | 51 and 55 | 248 and 301 |
| 6M against the starting agents, both | -4.6 (-7.0 to -2.3) | +3.8 (+1.9 to +6.0) | -0.8 (-3.4 to +1.6) |
| 6M against 2M, both | -8.3 (-12.5 to -4.4) | +4.2 (+2.5 to +6.2) | -4.1 (-8.1 to -0.5) |

- **Full training games did get shorter and then longer again,** as in the earlier runs that this test was built on. `whole-pair1` went from 1433 steps in the first 0.5M to 1318 at its shortest and 1428 in the last, `whole-pair2` from 1382 to 1190 and 1311. So the length of full games came back, fully for one and partly for the other, without both agents getting further into the boss fight.
- **Without bombs no agent reaches the last form, before or after the training.** This was asked for after the training and isn't in the plan. The scores of all actions with the bomb were lowered by 1000, so that it was never pressed, and the same 300 places were played once (`C-seed1` for the boss-imitation test, before this one ended). Games that reach the last form, and the median fight:

| Without bombs | Starting agent | At 6M |
|---|---|---|
| `whole-pair1` (C-seed1) | 0 of 300, 16.9 s | 0 of 300, 16.7 s |
| `whole-pair2` (LR-seed1) | 0 of 300, 17.2 s | 0 of 300, 19.6 s |

  With bombs the 6M agents' median fights last 39.0 and 40.5 s. Against its starting agent, both without bombs, the fight changes by +0.3 (-0.9 to +1.5) s on average for `whole-pair1` and +2.7 (+1.6 to +3.9) s for `whole-pair2`. So `whole-pair2` stays alive a little longer without bombs too, which the longer training may have taught it, and `whole-pair1` doesn't. With one run per agent that isn't settled. The agents were trained with bombs, and one that had learned without them could do better. The games are in [no-bomb-games.csv](no-bomb-games.csv); the script that played them isn't in the repo.

## Verdicts

| Claim | Verdict | Evidence |
|---|---|---|

## Metrics

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| reach[whole-pair1-2M] | 0.18 | share of games from 70 to 100 s before the clear that reach the last form | 300 | [0.1407, 0.2274] at 0.95 |
| bomb_share[whole-pair1-2M] | 0.5127 | share of steps in the fight | 164563 |  |
| reach[whole-pair1-3M] | 0.1933 | share of games from 70 to 100 s before the clear that reach the last form | 300 | [0.1526, 0.2418] at 0.95 |
| bomb_share[whole-pair1-3M] | 0.4773 | share of steps in the fight | 174173 |  |
| reach[whole-pair1-4M] | 0.15 | share of games from 70 to 100 s before the clear that reach the last form | 300 | [0.114, 0.1948] at 0.95 |
| bomb_share[whole-pair1-4M] | 0.505 | share of steps in the fight | 171330 |  |
| reach[whole-pair1-5M] | 0.2033 | share of games from 70 to 100 s before the clear that reach the last form | 300 | [0.1617, 0.2525] at 0.95 |
| bomb_share[whole-pair1-5M] | 0.4794 | share of steps in the fight | 189174 |  |
| reach[whole-pair1-6M] | 0.1467 | share of games from 70 to 100 s before the clear that reach the last form | 300 | [0.1111, 0.1912] at 0.95 |
| bomb_share[whole-pair1-6M] | 0.4747 | share of steps in the fight | 172339 |  |
| reach[whole-pair2-2M] | 0.1267 | share of games from 70 to 100 s before the clear that reach the last form | 300 | [0.09369, 0.1691] at 0.95 |
| bomb_share[whole-pair2-2M] | 0.5155 | share of steps in the fight | 155960 |  |
| reach[whole-pair2-3M] | 0.1233 | share of games from 70 to 100 s before the clear that reach the last form | 300 | [0.09082, 0.1654] at 0.95 |
| bomb_share[whole-pair2-3M] | 0.4819 | share of steps in the fight | 162515 |  |
| reach[whole-pair2-4M] | 0.1567 | share of games from 70 to 100 s before the clear that reach the last form | 300 | [0.1199, 0.2021] at 0.95 |
| bomb_share[whole-pair2-4M] | 0.4705 | share of steps in the fight | 168675 |  |
| reach[whole-pair2-5M] | 0.1233 | share of games from 70 to 100 s before the clear that reach the last form | 300 | [0.09082, 0.1654] at 0.95 |
| bomb_share[whole-pair2-5M] | 0.5678 | share of steps in the fight | 157498 |  |
| reach[whole-pair2-6M] | 0.1867 | share of games from 70 to 100 s before the clear that reach the last form | 300 | [0.1466, 0.2346] at 0.95 |
| bomb_share[whole-pair2-6M] | 0.517 | share of steps in the fight | 183500 |  |
| late_kills[whole-pair1-6M] | 0.1873 | share of the fixed games | 1052 | [0.1648, 0.212] at 0.95 |
| late_outlasted[whole-pair1-6M] | 0.04848 | share of the fixed games | 1052 | [0.03706, 0.06318] at 0.95 |
| iteration_s[whole-pair1] | 2.097 | s | 1953 |  |
| late_kills[whole-pair2-6M] | 0.2338 | share of the fixed games | 1052 | [0.2093, 0.2604] at 0.95 |
| late_outlasted[whole-pair2-6M] | 0.05228 | share of the fixed games | 1052 | [0.04039, 0.06744] at 0.95 |
| iteration_s[whole-pair2] | 2.097 | s | 1953 |  |

## The verdict

| Run | Reached the last form | Its starting agent | Bar | Late kills | At 2M | Bar | The check at 4M | Meets the bars |
|---|---|---|---|---|---|---|---|---|
| `whole-pair1` (C-seed1) | 44 of 300 (15%) | 62 | 80: no | 197 of 1052 (19%) | 307 | 236: no | - | no |
| `whole-pair2` (LR-seed1) | 56 of 300 (19%) | 52 | 70: no | 246 of 1052 (23%) | 311 | 253: no | no answer before the end | no |

It works when both agents meet both bars. **Not shown.** Neither agent meets its bars: more steps of this kind don't show a gain by 6M. A true gain of about 6 points could still have been missed.
The starting agents' numbers and the late kills at 2M are 2026-12-23-boss-coupling's.

## The games from the middle of the fight

| Snapshot | Step | Reached the last form | From 70 to 80 s, 80 to 90 s, 90 to 100 s before the clear | Killed | Outlasted | Bomb pressed |
|---|---|---|---|---|---|---|
| `whole-pair1-2M` | 2000896 | 54 of 300 (18%) | 32, 14, 8 | 0 | 0 | 51.3% |
| `whole-pair1-3M` | 3000320 | 58 of 300 (19%) | 34, 14, 10 | 0 | 0 | 47.7% |
| `whole-pair1-4M` | 4001792 | 45 of 300 (15%) | 30, 9, 6 | 0 | 0 | 50.5% |
| `whole-pair1-5M` | 5001216 | 61 of 300 (20%) | 32, 15, 14 | 1 | 0 | 47.9% |
| `whole-pair1-6M` | 6000640 | 44 of 300 (15%) | 27, 13, 4 | 0 | 0 | 47.5% |
| `whole-pair2-2M` | 2000896 | 38 of 300 (13%) | 27, 9, 2 | 0 | 0 | 51.5% |
| `whole-pair2-3M` | 3000320 | 37 of 300 (12%) | 25, 10, 2 | 0 | 0 | 48.2% |
| `whole-pair2-4M` | 4001792 | 47 of 300 (16%) | 25, 19, 3 | 0 | 0 | 47.0% |
| `whole-pair2-5M` | 5001216 | 37 of 300 (12%) | 25, 9, 3 | 0 | 0 | 56.8% |
| `whole-pair2-6M` | 6000640 | 56 of 300 (19%) | 29, 20, 7 | 0 | 0 | 51.7% |

## The late games

The 1052 games from the end of the fight, by the last snapshot.

| Run | Killed | Outlasted | Lost |
|---|---|---|---|
| `whole-pair1-6M` | 197 | 51 | 804 |
| `whole-pair2-6M` | 246 | 55 | 751 |

## How long the full games last

Full games of the training, from the stage's start, by the steps in which they ended; +- is one standard error. Up to 2M steps they are the stored runs'. There the games began anew, so the short ones come first after it.

| Run | Steps | Full games | Mean length in steps | Learning rate at the end |
|---|---|---|---|---|
| `whole-pair1` | 0 to 500000 | 170 | 1433 +- 17 | 0.000119 |
| `whole-pair1` | 500000 to 1000000 | 177 | 1424 +- 14 | 0.000113 |
| `whole-pair1` | 1000000 to 1500000 | 177 | 1401 +- 16 | 0.000106 |
| `whole-pair1` | 1500000 to 2000000 | 188 | 1336 +- 16 | 0.0001 |
| `whole-pair1` | 2000000 to 2500000 | 178 | 1362 +- 19 | 0.0001 |
| `whole-pair1` | 2500000 to 3000000 | 186 | 1352 +- 18 | 0.0001 |
| `whole-pair1` | 3000000 to 3500000 | 189 | 1318 +- 19 | 0.0001 |
| `whole-pair1` | 3500000 to 4000000 | 185 | 1363 +- 21 | 0.0001 |
| `whole-pair1` | 4000000 to 4500000 | 181 | 1366 +- 21 | 0.0001 |
| `whole-pair1` | 4500000 to 5000000 | 175 | 1414 +- 20 | 0.0001 |
| `whole-pair1` | 5000000 to 5500000 | 180 | 1411 +- 23 | 0.0001 |
| `whole-pair1` | 5500000 to 6000640 | 176 | 1428 +- 22 | 0.0001 |
| `whole-pair2` | 0 to 500000 | 176 | 1382 +- 14 | 0.000119 |
| `whole-pair2` | 500000 to 1000000 | 183 | 1372 +- 13 | 0.000113 |
| `whole-pair2` | 1000000 to 1500000 | 183 | 1360 +- 15 | 0.000106 |
| `whole-pair2` | 1500000 to 2000000 | 198 | 1264 +- 15 | 0.0001 |
| `whole-pair2` | 2000000 to 2500000 | 202 | 1199 +- 16 | 0.0001 |
| `whole-pair2` | 2500000 to 3000000 | 211 | 1196 +- 16 | 0.0001 |
| `whole-pair2` | 3000000 to 3500000 | 209 | 1190 +- 14 | 0.0001 |
| `whole-pair2` | 3500000 to 4000000 | 205 | 1220 +- 16 | 0.0001 |
| `whole-pair2` | 4000000 to 4500000 | 210 | 1203 +- 15 | 0.0001 |
| `whole-pair2` | 4500000 to 5000000 | 206 | 1204 +- 18 | 0.0001 |
| `whole-pair2` | 5000000 to 5500000 | 196 | 1280 +- 18 | 0.0001 |
| `whole-pair2` | 5500000 to 6000640 | 190 | 1311 +- 19 | 0.0001 |

## Practice

| Run | Steps | Practice games | Begun, s before the clear | Killed | Outlasted | Lost | Kills of those begun 10 to 40 s before | Bomb pressed | Entropy |
|---|---|---|---|---|---|---|---|---|---|
| `whole-pair1` | 0 to 500000 | 464 | 63.0 | 67 | 7 | 390 | 65 of 137 (47%) | 50.1% | 2.74 |
| `whole-pair1` | 500000 to 1000000 | 471 | 64.2 | 57 | 9 | 405 | 57 of 126 (45%) | 50.1% | 2.75 |
| `whole-pair1` | 1000000 to 1500000 | 456 | 62.9 | 77 | 4 | 375 | 73 of 139 (53%) | 49.9% | 2.77 |
| `whole-pair1` | 1500000 to 2000000 | 464 | 66.5 | 70 | 5 | 389 | 65 of 130 (50%) | 50.6% | 2.85 |
| `whole-pair1` | 2000000 to 2500000 | 451 | 65.4 | 66 | 5 | 380 | 61 of 127 (48%) | 49.1% | 2.85 |
| `whole-pair1` | 2500000 to 3000000 | 455 | 64.1 | 72 | 6 | 377 | 71 of 129 (55%) | 49.3% | 2.88 |
| `whole-pair1` | 3000000 to 3500000 | 454 | 64.9 | 60 | 3 | 391 | 58 of 126 (46%) | 50.7% | 2.89 |
| `whole-pair1` | 3500000 to 4000000 | 436 | 61.3 | 69 | 6 | 361 | 64 of 142 (45%) | 51.2% | 2.92 |
| `whole-pair1` | 4000000 to 4500000 | 414 | 64.4 | 54 | 7 | 353 | 52 of 116 (45%) | 48.4% | 2.90 |
| `whole-pair1` | 4500000 to 5000000 | 421 | 64.1 | 75 | 5 | 341 | 69 of 129 (53%) | 48.8% | 2.91 |
| `whole-pair1` | 5000000 to 5500000 | 412 | 64.9 | 63 | 5 | 344 | 58 of 118 (49%) | 46.0% | 2.90 |
| `whole-pair1` | 5500000 to 6000640 | 430 | 63.0 | 64 | 11 | 355 | 61 of 133 (46%) | 47.3% | 2.92 |
| `whole-pair2` | 0 to 500000 | 477 | 65.8 | 68 | 4 | 405 | 64 of 133 (48%) | 52.0% | 2.58 |
| `whole-pair2` | 500000 to 1000000 | 455 | 65.9 | 64 | 4 | 387 | 62 of 124 (50%) | 51.7% | 2.60 |
| `whole-pair2` | 1000000 to 1500000 | 465 | 63.4 | 77 | 6 | 382 | 75 of 142 (53%) | 52.3% | 2.65 |
| `whole-pair2` | 1500000 to 2000000 | 459 | 62.4 | 74 | 7 | 378 | 72 of 146 (49%) | 49.9% | 2.77 |
| `whole-pair2` | 2000000 to 2500000 | 440 | 65.8 | 60 | 4 | 376 | 59 of 128 (46%) | 50.2% | 2.86 |
| `whole-pair2` | 2500000 to 3000000 | 455 | 64.0 | 75 | 5 | 375 | 68 of 135 (50%) | 45.6% | 2.88 |
| `whole-pair2` | 3000000 to 3500000 | 450 | 65.4 | 53 | 11 | 386 | 52 of 131 (40%) | 45.9% | 2.88 |
| `whole-pair2` | 3500000 to 4000000 | 434 | 65.6 | 55 | 13 | 366 | 51 of 118 (43%) | 45.1% | 2.83 |
| `whole-pair2` | 4000000 to 4500000 | 428 | 65.8 | 64 | 9 | 355 | 63 of 121 (52%) | 49.3% | 2.87 |
| `whole-pair2` | 4500000 to 5000000 | 428 | 65.0 | 64 | 13 | 351 | 60 of 124 (48%) | 53.8% | 2.86 |
| `whole-pair2` | 5000000 to 5500000 | 421 | 67.2 | 50 | 13 | 358 | 49 of 102 (48%) | 51.6% | 2.87 |
| `whole-pair2` | 5500000 to 6000640 | 437 | 64.5 | 64 | 6 | 367 | 61 of 114 (54%) | 48.3% | 2.89 |

## Full games

40 full games per run, by the last snapshot. Too few for a verdict.

| Run | At the boss | Ships there | Killed | Outlasted | Seconds there | Distance |
|---|---|---|---|---|---|---|
| `whole-pair1` | 40 | 2.1 | 0 | 0 | 52.6 | 2049 |
| `whole-pair2` | 40 | 2.0 | 0 | 0 | 44.0 | 2065 |

Every game that the plan asks for is in [training-games.csv](training-games.csv), the ones without bombs in [no-bomb-games.csv](no-bomb-games.csv).

## Where the time went

Per iteration, from the trainers' always-on log.

| Run | Seconds | Waiting for the games | Acting | Update | Rest | Card idle |
|---|---|---|---|---|---|---|
| `whole-pair1` | 2.097 | 18% | 23% | 58% | 2% | 28% |
| `whole-pair2` | 2.097 | 18% | 23% | 58% | 2% | 28% |

## Checks

- checks.check_arms (assertion): the learner's settings, the lengths, the snapshots on the way, the runs and the games are plan.md's; the shake-down goes on from the same checkpoints with the same settings; 18 settings of the learner; 3 snapshots on the way; 12 spans
- checks.check_as_before (identity): without a hold the learner has the weights of boss-coupling's learner after 8 iterations, bit for bit; its practice games, their pay and the pull's steps are the same step by step, and the windows move alike; the settings that both have are the same; the test games start from the same places with the same seeds; 23 copied files; 8 iterations; 25 practice games, 1991 steps; 27 settings; 1352 places
- checks.check_bomb (reference, gradient, identity): the entropies of "bomb or not" and of the rest add up to the whole entropy, and so do the two parts of the pull, against sums over the actions one by one; moving all bomb scores together changes neither the bonus nor the pull in the learner's own loss, and changes both without the bomb's change; every other score still feels them as it should; the constant keeps the choice beside the bomb and gives 5% of presses on the steps it was measured on; 100 policies within 3e-15; along all bomb scores the bonus slopes by -7e-09 and the pull by -4e-09, before the change by 0.13 and 0.072; presses 50.6% to 5.00%, 52.8% to 5.00%
- checks.check_bomb_use (hand-worked): a usable bomb's steps from the fight's start, after a bomb and after a lost ship, with a bomb dropped at once or sooner than usual counted as 0; the known waits of made-up players who press at random come back; a fall of the count without a press, a fight's end, and the Kaplan-Meier median against a second way to compute it; 14 fights, 54 medians; players who press at random, our wait for the true one: 50%: 1 for 1, 5%: 13 for 12, 2%: 32 for 31
- checks.check_continue (identity): a learner loaded from a finished run's checkpoint has the losses, rates and weights, bit for bit, of the one that went on in the same process; with the rate held, those of one whose optimizer was given the held rate by hand; the full run holds the rate its stored runs used last, and Adam's steps go on counting; on cpu a run that is loaded goes on as the one that stayed: bit for bit with the falling rate, bit for bit with the held one; 36 tensors of Adam's; the held rate is 0.00010002
- checks.check_critic_first (reference): the critic-first iterations leave the policy as it was, bit for bit; a saved and loaded learner goes on as the saved one; a step that isn't pulled adds nothing to the loss, one that is counts as much as when all are; the critic's error near a clear; as before: on cpu: 2 critic-first iterations left the policy as it was, bit for bit; a saved and loaded learner went on within 1.9e-06 (losses) and 3e-06 (weights); the bomb left alone: on cpu: 2 critic-first iterations left the policy as it was, bit for bit; a saved and loaded learner went on within 2.9e-06 (losses) and 8.2e-06 (weights); on cpu a run that is loaded goes on as the one that stayed: bit for bit with the falling rate, bit for bit with the held one; 22 of 64 steps pulled
- checks.check_discount (Hypothesis): discounted returns from a step equal the direct sum and the recursion; 500 examples
- checks.check_hold (Hypothesis, hand-worked): a stop never pays more than the limit; a clear after 10 s or more brings it to exactly the limit; a game over forfeits the rest; pauses pay nothing and use nothing up; a jerking stage collects once; 400 examples against a second implementation, 400 of single stops, 14 by hand
- checks.check_kill (hand-worked): killed, outlasted, lost and no boss on made-up fights; ships and bombs lost and left; the payments of the rest, with where; the limit of paid scoring steps; the game's return; and a run's numbers from its games; 7 games, 1 run
- checks.check_paths (hand-worked): a package built from a folder is listed by the folder's name, on macOS, Linux and Windows, and a folder left in the results is found; 5 lines, 6 folders
- checks.check_pull (hand-worked, identity): every step in play in stage 1 is pulled, as the training is set, or only those while the stage moves without a boss, as boss-practice's other arms were; none is pulled in stage 2 or out of play; with the pull at 0 two learners that would pull opposite steps stay the same bit for bit, and at 0.5 they don't; of the same 12 games' steps in stage 1 640 are pulled on the way and 1583 on the whole stage; none of 5144 in stage 2
- checks.check_release (hand-worked, simulation): no window moves before the release, and a game that began before it never counts, however it ends; the release is written at the first iteration past the critic's steps and no earlier; a resume at any iteration, before, at and after the release, gives the levels the run had there; an environment says in its game's terms what the file said when the game began; 20 simulated runs with 553 moves, resumed at 820 places; 3 games in the environment
- checks.check_resume_stop (reference): from any step of a made-up win, a late start pays what the whole game's reward pays from there on: the time and the scoring steps already used count, and the wait before the first observation counts and pays nothing; 210 late starts in made-up wins, 111 inside a stop, 111 with scoring steps used
- checks.check_rewards (hand-worked, reference): candidate rewards, the scroll clock, credits and progress; 13 candidates, 9 steps each; 500 random steps against ScoreRiseReward and ShipClock
- checks.check_rules (hand-worked): whether an agent meets its bars, one game on either side of each; what the two agents come to; the check at 4M stops at 52 games and not at 53; 17 cases
- checks.check_same_reward (reference): on made-up games the training reward is ten times what the scorer pays, step by step; the logged clears, kills and lost ships are the scorer's fights'; 24 games, 2473 steps, 6 stages cleared, 4 of them by a kill
- checks.check_schedule (identity): a learner that stops after 3 of 8 iterations has the losses, learning rates and pull of one that trains all 8, bit for bit, and the same weights there; continued, it keeps the long run's learning rates and pull, with new games as after any resume; the full runs' learning rate and pull at their marks; 8 iterations; the last falling learning rate of a full run is 0.0001
- checks.check_scored (Hypothesis, hand-worked): a step in play that scores is paid once, whatever the points; one stop pays for at most 100; no limit outside; a new stop starts a new count; a late start carries the old one on; 14 cases by hand, 300 examples against a second implementation, 7 versions on a table
- checks.check_sooner (SymPy): clearing a step later changes the return by -(1 - g)(R + S - r) g^n with the rest and by (r - (1 - g) S) g^n without it, and `Hold` gives those numbers; three formulas and both bars; 72 differences by the code
- checks.check_starts (hand-worked, Monte Carlo): each win's window is where plan.md says at every level; it moves on kills only, counted at its present place; lagging windows get more games; held-out wins are never used; 8 environments start late, 4 in each group; ten windows can reach the whole fight in a run's late games, and luck doesn't move them there; with the whole fight every win and point is drawn evenly and nothing moves; the reach games are where plan.md says; 6 windows, 9 moves; the whole fight's 77 points drawn evenly over 30,000 games; 300 reach games; over 6,000 late games ten windows go 0%, 4% and 100% of their way at a kill in 2%, 5% and 30% of games
- checks.check_stops (hand-worked): each stop's rows, length, pay, end and cause; each fight's rows and result; the kill's points on and beside the 12 s; a lost fight made longer; 15 stops, 4 fights, 12 markers, 6 stretches

## Deviations from the plan

- The runs end at 6,000,640 steps, the first whole iteration past 6M; the snapshots are from 3,000,320, 4,001,792 and 5,001,216 steps.
- The check at 4M wasn't answered while the runs trained, so `whole-pair2` went on to the end instead of stopping. Why, and what the check would have said: "Reading the result".
- Not in the plan: games without bombs, 300 for each 6M agent and each starting agent, looked at after the training. They decide nothing ("Reading the result").

## Figures

- none

## Reproduce

```sh
./run.sh
```

Only the games of the stored runs at 2M steps are reproduced: `./run.sh --stage before`. The rest, with the arguments that `src/main.py` lists: `--stage shake` and `--stage train --exploratory --gates-clear` on TheaterPC, `--stage along` on the Mac while it trains, and `--stage grade --exploratory` there with the copied results.

Expected wall clock: about 13 min.
Tolerances (plan.md): `reach[whole-pair1-2M]: 0`; `reach[whole-pair2-2M]: 0`.
A rerun reproduces when every criterion's verdict is unchanged and each toleranced metric is within its tolerance.

## Notes

- Three stages: the games of the stored runs at 2M steps (the Mac, 11 min), the training with its full games (Windows 10.0.26200 AMD64, NVIDIA GeForce RTX 3080, driver 621.01, CUDA 12.8 via torch 2.10.0+cu128, 77 min), and this one, the later snapshots' games (the Mac; all of them were played after the training had ended). results.json's wall clock and `env` are this one's, except `env.gpu`, which is the training's.
- The training ran at research `77c54eaf7db5`, harness `50c952898609`.
