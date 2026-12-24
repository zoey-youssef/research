# boss-coupling - whether practice over the whole fight, a bomb that nothing pays for pressing, or both together get agents to the last form of Gunbird's first boss: results

**`whole`: not shown; `bomb`: not shown; `both`: not shown. Not shown at 2M steps. The runs may train on once, to 4M. If they still miss, the next step is a teacher from recorded wins.**

**Are the two changes coupled? No coupling was seen.**

Experiment `2026-12-23-boss-coupling`, run on 2026-12-23 at research `bf46bc73fdb8` (code id `inputs.src` `82d0aac1887c`), exploratory. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json).

## Reading the result

Looked at after the games. The verdicts come from the plan's rules, not from here. Differences are in points on the same places, both agents together, with 95% ranges for luck in the games over these ten wins. **Each arm has one run per agent, so luck in training is in none of the ranges.**

- **No arm gets further into the fight: no gain, and if anything a small loss.** Change in reach against the stored runs: `whole` -2.0 (-5.2 to +1.0), `bomb` -0.8 (-3.3 to +1.5), `both` -2.2 (-5.2 to +1.3). Against the starting agents: `whole` -3.7 (-8.7 to +0.7), `bomb` -2.5 (-6.7 to +1.2), `both` -3.8 (-8.3 to +0.5). The bar was +6 against both. In these games the fight is also a little shorter than the stored runs', in seconds: `whole` -1.8 (-3.0 to -0.6), `bomb` -1.8 (-2.7 to -0.8), `both` -1.1 (-2.0 to -0.2).
- **Nobody survives from the middle.** All 3000 games from 70 to 100 s before the clear, of all ten agents, were lost. None even outlasted the boss.
- **`whole` kills more in the late games, but mostly where the stored runs outlast the boss.** That wasn't a bar, and it was picked out afterwards. Against the starting agents it does clear more often.

| Late games, of 1,052 | Killed (C, LR) | Outlasted (C, LR) |
|---|---|---|
| Starting agents | 257 and 282 | 18 and 8 |
| Stored runs | 271 and 265 | 47 and 31 |
| `whole` | 307 and 311 | 5 and 12 |
| `bomb` | 178 and 256 | 117 and 51 |
| `both` | 210 and 259 | 20 and 30 |

| Difference | Killed | Outlasted | Killed or outlasted |
|---|---|---|---|
| `whole` against the stored runs | +3.9 (+1.8 to +6.3) | -2.9 (-4.5 to -1.5) | +1.0 (-1.5 to +3.5) |
| `whole` against the starting agents | +3.8 (+1.6 to +6.1) | -0.4 (-0.9 to +0.0) | +3.3 (+1.2 to +5.7) |
| `bomb` against the stored runs | -4.8 (-8.2 to -1.8) | +4.3 (+2.4 to +6.3) | -0.6 (-3.0 to +1.6) |
| `both` against the stored runs | -3.2 (-6.0 to -1.0) | -1.3 (-2.5 to -0.2) | -4.5 (-8.0 to -1.7) |

- **`bomb` outlasts the boss more often instead of killing it.** Its missing kills are about matched by games in which it outlasts the boss, and outlasting still earns the bonus in this test. `both` simply loses more often.
- **In three of the four runs the bomb presses rise again.** `bomb-pair1` and `both-pair1` tripled, and `bomb-pair1` was still climbing at the end. Only `bomb-pair2` stays near 5%. By eighth of the run, in %: `bomb-pair1` 5.0, 5.0, 6.5, 5.8, 6.8, 7.9, 11.3, 14.7; `bomb-pair2` 4.1, 4.1, 4.6, 5.9, 6.7, 5.9, 6.3, 5.6; `both-pair1` 5.1, 5.1, 7.2, 10.4, 11.5, 13.6, 14.5, 15.4; `both-pair2` 4.4, 4.4, 4.7, 5.9, 7.1, 7.3, 8.4, 9.3. The change kept them under 25% up to 2M steps; for longer nothing is known. `whole`, with the bonus and the pull on the bomb, presses on 51% and 52% of steps in the games from the middle. Which of the change's three parts matters can't be told.
- **Nothing shows that the agents save bombs.** Median steps that a usable bomb is kept, and what random presses at the same rate would give: `bomb-pair1` 5 for 4.0; `bomb-pair2` 17 for 16.5; `both-pair1` 5 for 4.5; `both-pair2` 9 for 6.1. `both-pair2` keeps one longer than chance, but so do the starting agents when they are merely lowered to 5% presses, without any training: 15 and 18 steps for 13. All four are below the bar of 25.
- **An opinion on the plan's option to train on to 4M steps: not worth it.** Reach rose in no arm.

## Verdicts

| Claim | Verdict | Evidence |
|---|---|---|

## Metrics

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| reach[start-C-seed1] | 0.2067 | share of games from 70 to 100 s before the clear that reach the last form | 300 | [0.1647, 0.2561] at 0.95 |
| bomb_share[start-C-seed1] | 0.5193 | share of steps in the fight | 173321 |  |
| bomb_kept[start-C-seed1] | 1 | steps, median | 300 |  |
| reach[start-LR-seed1] | 0.1733 | share of games from 70 to 100 s before the clear that reach the last form | 300 | [0.1347, 0.2202] at 0.95 |
| bomb_share[start-LR-seed1] | 0.5336 | share of steps in the fight | 159602 |  |
| bomb_kept[start-LR-seed1] | 2 | steps, median | 300 |  |
| reach[neither-C-seed1] | 0.2067 | share of games from 70 to 100 s before the clear that reach the last form | 300 | [0.1647, 0.2561] at 0.95 |
| bomb_share[neither-C-seed1] | 0.5039 | share of steps in the fight | 171020 |  |
| bomb_kept[neither-C-seed1] | 2 | steps, median | 300 |  |
| reach[neither-LR-seed1] | 0.14 | share of games from 70 to 100 s before the clear that reach the last form | 300 | [0.1053, 0.1838] at 0.95 |
| bomb_share[neither-LR-seed1] | 0.4729 | share of steps in the fight | 165527 |  |
| bomb_kept[neither-LR-seed1] | 2 | steps, median | 300 |  |
| reach[whole-pair1] | 0.18 | share of games from 70 to 100 s before the clear that reach the last form | 300 | [0.1407, 0.2274] at 0.95 |
| bomb_share[whole-pair1] | 0.5127 | share of steps in the fight | 164563 |  |
| bomb_kept[whole-pair1] | 1 | steps, median | 300 |  |
| reach[bomb-pair1] | 0.1967 | share of games from 70 to 100 s before the clear that reach the last form | 300 | [0.1556, 0.2454] at 0.95 |
| bomb_share[bomb-pair1] | 0.1607 | share of steps in the fight | 162281 |  |
| bomb_kept[bomb-pair1] | 5 | steps, median | 300 |  |
| reach[both-pair1] | 0.14 | share of games from 70 to 100 s before the clear that reach the last form | 300 | [0.1053, 0.1838] at 0.95 |
| bomb_share[both-pair1] | 0.1433 | share of steps in the fight | 159579 |  |
| bomb_kept[both-pair1] | 5 | steps, median | 300 |  |
| reach[whole-pair2] | 0.1267 | share of games from 70 to 100 s before the clear that reach the last form | 300 | [0.09369, 0.1691] at 0.95 |
| bomb_share[whole-pair2] | 0.5155 | share of steps in the fight | 155960 |  |
| bomb_kept[whole-pair2] | 2 | steps, median | 300 |  |
| reach[bomb-pair2] | 0.1333 | share of games from 70 to 100 s before the clear that reach the last form | 300 | [0.09947, 0.1765] at 0.95 |
| bomb_share[bomb-pair2] | 0.04111 | share of steps in the fight | 158135 |  |
| bomb_kept[bomb-pair2] | 17 | steps, median | 300 |  |
| reach[both-pair2] | 0.1633 | share of games from 70 to 100 s before the clear that reach the last form | 300 | [0.1258, 0.2094] at 0.95 |
| bomb_share[both-pair2] | 0.1076 | share of steps in the fight | 167070 |  |
| bomb_kept[both-pair2] | 9 | steps, median | 300 |  |
| late_kills[whole-pair1] | 0.2918 | share of the fixed games | 1052 | [0.2652, 0.32] at 0.95 |
| iteration_s[whole-pair1] | 2.227 | s | 977 |  |
| late_kills[bomb-pair1] | 0.1692 | share of the fixed games | 1052 | [0.1478, 0.1931] at 0.95 |
| iteration_s[bomb-pair1] | 2.226 | s | 977 |  |
| late_kills[both-pair1] | 0.1996 | share of the fixed games | 1052 | [0.1766, 0.2248] at 0.95 |
| iteration_s[both-pair1] | 2.229 | s | 977 |  |
| late_kills[whole-pair2] | 0.2956 | share of the fixed games | 1052 | [0.2688, 0.3239] at 0.95 |
| iteration_s[whole-pair2] | 2.228 | s | 977 |  |
| late_kills[bomb-pair2] | 0.2433 | share of the fixed games | 1052 | [0.2184, 0.2702] at 0.95 |
| iteration_s[bomb-pair2] | 2.282 | s | 977 |  |
| late_kills[both-pair2] | 0.2462 | share of the fixed games | 1052 | [0.2211, 0.2731] at 0.95 |
| iteration_s[both-pair2] | 2.282 | s | 977 |  |

## The verdict

| Run | Reach, against its starting agent and its stored run | At least 6 points more | Late kills | Bar | Presses at the end | Looked at on the way | Meets the bars |
|---|---|---|---|---|---|---|---|
| `whole-pair1` (C-seed1) | 54 against 62 and 62 | no | 307 | 236: yes | - | - | no |
| `bomb-pair1` (C-seed1) | 59 against 62 and 62 | no | 178 | 236: no | stayed rare | - | no |
| `both-pair1` (C-seed1) | 42 against 62 and 62 | no | 210 | 236: no | stayed rare | - | no |
| `whole-pair2` (LR-seed1) | 38 against 52 and 42 | no | 311 | 253: yes | - | went on | no |
| `bomb-pair2` (LR-seed1) | 40 against 52 and 42 | no | 256 | 253: yes | stayed rare | went on | no |
| `both-pair2` (LR-seed1) | 49 against 52 and 42 | no | 259 | 253: yes | stayed rare | went on | no |

An arm works when both agents meet every bar. `whole`: not shown; `bomb`: not shown; `both`: not shown. Not shown at 2M steps. The runs may train on once, to 4M. If they still miss, the next step is a teacher from recorded wins.

## The games from the middle of the fight

| Agent | Reached the last form | From 70 to 80 s, 80 to 90 s, 90 to 100 s before the clear | Killed | Outlasted | Bomb pressed | A usable bomb is kept (steps) | With random presses as rare | Bombs dropped a game |
|---|---|---|---|---|---|---|---|---|
| `start-C-seed1` | 62 of 300 (21%) | 35, 16, 11 | 0 | 0 | 51.9% | 1 | 1 | 5.3 |
| `start-LR-seed1` | 52 of 300 (17%) | 32, 14, 6 | 0 | 0 | 53.4% | 2 | 1 | 5.4 |
| `neither-C-seed1` | 62 of 300 (21%) | 34, 23, 5 | 0 | 0 | 50.4% | 2 | 1 | 5.4 |
| `neither-LR-seed1` | 42 of 300 (14%) | 26, 9, 7 | 0 | 0 | 47.3% | 2 | 1 | 5.4 |
| `whole-pair1` | 54 of 300 (18%) | 32, 14, 8 | 0 | 0 | 51.3% | 1 | 1 | 5.4 |
| `bomb-pair1` | 59 of 300 (20%) | 36, 13, 10 | 0 | 0 | 16.1% | 5 | 4 | 5.2 |
| `both-pair1` | 42 of 300 (14%) | 25, 17, 0 | 0 | 0 | 14.3% | 5 | 4 | 5.1 |
| `whole-pair2` | 38 of 300 (13%) | 27, 9, 2 | 0 | 0 | 51.5% | 2 | 1 | 5.4 |
| `bomb-pair2` | 40 of 300 (13%) | 25, 9, 6 | 0 | 0 | 4.1% | 17 | 17 | 4.4 |
| `both-pair2` | 49 of 300 (16%) | 33, 12, 4 | 0 | 0 | 10.8% | 9 | 6 | 5.0 |

In the bomb arms a usable bomb should be kept for at least 25 steps, median: `bomb-pair1` no; `both-pair1` no; `bomb-pair2` no; `both-pair2` no.
An agent that presses at random keeps a bomb the longer the rarer it presses. Only a wait well above that column says that it chooses its moment.

## Are the two changes coupled?

(`both` - `whole`) - (`bomb` - `neither`), in points of reach: C-seed1 -3.0, LR-seed1 +4.3. **No coupling was seen.** It takes 10 points on average, with both agents on one side, and for help `both` must be the best of each agent's four.
One run per agent can't tell luck in training from an effect: analysis/power.py says how often this rule is fooled.

## Practice

| Run | Steps | Practice games | Begun, s before the clear | Killed | Outlasted | Lost | Kills of those begun 10 to 40 s before |
|---|---|---|---|---|---|---|---|
| `whole-pair1` | 0 to 500000 | 464 | 63.0 | 67 | 7 | 390 | 65 of 137 (47%) |
| `whole-pair1` | 500000 to 1000000 | 471 | 64.2 | 57 | 9 | 405 | 57 of 126 (45%) |
| `whole-pair1` | 1000000 to 1500000 | 456 | 62.9 | 77 | 4 | 375 | 73 of 139 (53%) |
| `whole-pair1` | 1500000 to 2000896 | 467 | 66.5 | 70 | 5 | 392 | 65 of 130 (50%) |
| `bomb-pair1` | 0 to 500000 | 553 | 15.9 | 310 | 37 | 206 | 310 of 553 (56%) |
| `bomb-pair1` | 500000 to 1000000 | 577 | 23.0 | 208 | 44 | 325 | 208 of 577 (36%) |
| `bomb-pair1` | 1000000 to 1500000 | 688 | 32.1 | 49 | 27 | 612 | 44 of 582 (8%) |
| `bomb-pair1` | 1500000 to 2000896 | 620 | 34.4 | 21 | 48 | 551 | 15 of 451 (3%) |
| `both-pair1` | 0 to 500000 | 504 | 63.0 | 42 | 7 | 455 | 40 of 147 (27%) |
| `both-pair1` | 500000 to 1000000 | 474 | 64.7 | 46 | 13 | 415 | 45 of 129 (35%) |
| `both-pair1` | 1000000 to 1500000 | 461 | 63.1 | 56 | 10 | 395 | 55 of 134 (41%) |
| `both-pair1` | 1500000 to 2000896 | 479 | 66.0 | 54 | 11 | 414 | 53 of 137 (39%) |
| `whole-pair2` | 0 to 500000 | 477 | 65.8 | 68 | 4 | 405 | 64 of 133 (48%) |
| `whole-pair2` | 500000 to 1000000 | 455 | 65.9 | 64 | 4 | 387 | 62 of 124 (50%) |
| `whole-pair2` | 1000000 to 1500000 | 465 | 63.4 | 77 | 6 | 382 | 75 of 142 (53%) |
| `whole-pair2` | 1500000 to 2000896 | 460 | 62.4 | 74 | 7 | 379 | 72 of 146 (49%) |
| `bomb-pair2` | 0 to 500000 | 525 | 16.0 | 355 | 21 | 149 | 355 of 525 (68%) |
| `bomb-pair2` | 500000 to 1000000 | 579 | 26.1 | 251 | 13 | 315 | 251 of 564 (45%) |
| `bomb-pair2` | 1000000 to 1500000 | 714 | 34.8 | 49 | 10 | 655 | 39 of 504 (8%) |
| `bomb-pair2` | 1500000 to 2000896 | 652 | 36.4 | 29 | 20 | 603 | 16 of 402 (4%) |
| `both-pair2` | 0 to 500000 | 524 | 65.1 | 65 | 3 | 456 | 62 of 149 (42%) |
| `both-pair2` | 500000 to 1000000 | 501 | 65.8 | 66 | 9 | 426 | 63 of 136 (46%) |
| `both-pair2` | 1000000 to 1500000 | 481 | 64.1 | 62 | 4 | 415 | 58 of 145 (40%) |
| `both-pair2` | 1500000 to 2000896 | 488 | 62.6 | 78 | 7 | 403 | 75 of 156 (48%) |

**The last column can't be compared over time or between arms where windows move, as in `bomb`.** A window moves back once its win is mastered, so late in the run the games begun 10 to 25 s before the clear come almost only from wins that no agent finishes. Matched to each run's own late test games (the same win, the same 5 s), the last quarter's games should have given `bomb` 24 and 21 kills. They gave 15 of 420 and 15 of 362: a little fewer, not a collapse. For `whole` and `both` together it is 141 kills where 151 were expected.

## The bomb while training

| Run | Bomb pressed, by quarter of the run | Entropy | Of "bomb or not" | Of the rest |
|---|---|---|---|---|
| `whole-pair1` | 50.1%, 50.1%, 49.9%, 50.6% | 2.74, 2.75, 2.77, 2.85 | -, -, -, - | -, -, -, - |
| `bomb-pair1` | 5.0%, 6.1%, 7.3%, 13.0% | 2.38, 2.46, 2.48, 2.59 | -, 0.22, 0.25, 0.36 | -, 2.24, 2.23, 2.23 |
| `both-pair1` | 5.1%, 8.8%, 12.6%, 14.9% | 2.33, 2.41, 2.51, 2.65 | -, 0.28, 0.35, 0.39 | -, 2.14, 2.15, 2.26 |
| `whole-pair2` | 52.0%, 51.7%, 52.3%, 49.9% | 2.58, 2.60, 2.65, 2.77 | -, -, -, - | -, -, -, - |
| `bomb-pair2` | 4.1%, 5.3%, 6.3%, 5.9% | 2.34, 2.40, 2.39, 2.29 | -, 0.19, 0.22, 0.20 | -, 2.21, 2.17, 2.09 |
| `both-pair2` | 4.4%, 5.3%, 7.2%, 8.8% | 2.24, 2.27, 2.32, 2.39 | -, 0.18, 0.22, 0.26 | -, 2.09, 2.09, 2.13 |

## Full games

40 full games per run. Too few for a verdict.

| Run | At the boss | Ships there | Killed | Outlasted | Seconds there | Distance |
|---|---|---|---|---|---|---|
| `whole-pair1` | 40 | 2.5 | 0 | 0 | 49.6 | 2188 |
| `bomb-pair1` | 40 | 2.2 | 0 | 0 | 45.9 | 2079 |
| `both-pair1` | 40 | 2.5 | 0 | 0 | 47.9 | 2193 |
| `whole-pair2` | 40 | 2.3 | 0 | 0 | 45.0 | 2098 |
| `bomb-pair2` | 38 | 2.6 | 0 | 0 | 50.7 | 2147 |
| `both-pair2` | 40 | 2.4 | 0 | 0 | 48.0 | 2152 |

Every game is in [training-games.csv](training-games.csv).

## Where the time went

Per iteration, from the trainers' always-on log.

| Run | Seconds | Waiting for the games | Acting | Update | Rest | Card idle |
|---|---|---|---|---|---|---|
| `whole-pair1` | 2.227 | 18% | 33% | 48% | 1% | 27% |
| `bomb-pair1` | 2.226 | 18% | 34% | 47% | 2% | 24% |
| `both-pair1` | 2.229 | 18% | 34% | 47% | 2% | 24% |
| `whole-pair2` | 2.228 | 19% | 33% | 47% | 2% | 27% |
| `bomb-pair2` | 2.282 | 19% | 33% | 47% | 2% | 27% |
| `both-pair2` | 2.282 | 18% | 33% | 48% | 2% | 27% |

## Checks

- checks.check_arms (assertion): `whole` and `bomb` each differ from `neither` in one setting, `both` in the two, and nothing else knows an arm; the learner's settings, the lengths, the order of the runs and the games are plan.md's; the shake-down is a scaled copy of the full run; 4 arms, 2 settings; 18 settings of the learner
- checks.check_as_before (identity): with both changes off the learner has the weights of boss-practice's learner after 8 iterations, bit for bit; its practice games, their pay and the pull's steps are the same step by step, and the windows move alike; the settings that both have are the same; the fixed games start from the same places with the same seeds; 9 copied files; 8 iterations; 25 practice games, 1991 steps; 27 settings; 1052 places
- checks.check_bomb (reference, gradient, identity): the entropies of "bomb or not" and of the rest add up to the whole entropy, and so do the two parts of the pull, against sums over the actions one by one; moving all bomb scores together changes neither the bonus nor the pull in the learner's own loss, and changes both without the bomb's change; every other score still feels them as it should; the constant keeps the choice beside the bomb and gives 5% of presses on the steps it was measured on; 100 policies within 3e-15; along all bomb scores the bonus slopes by -7e-09 and the pull by -4e-09, before the change by 0.13 and 0.072; presses 50.6% to 5.00%, 52.8% to 5.00%
- checks.check_bomb_use (hand-worked): a usable bomb's steps from the fight's start, after a bomb and after a lost ship, with a bomb dropped at once or sooner than usual counted as 0; the known waits of made-up players who press at random come back; a fall of the count without a press, a fight's end, and the Kaplan-Meier median against a second way to compute it; 14 fights, 54 medians; players who press at random, our wait for the true one: 50%: 1 for 1, 5%: 13 for 12, 2%: 32 for 31
- checks.check_critic_first (reference): the critic-first iterations leave the policy as it was, bit for bit; a saved and loaded learner goes on as the saved one; a step that isn't pulled adds nothing to the loss, one that is counts as much as when all are; the critic's error near a clear; as before: on cpu: 2 critic-first iterations left the policy as it was, bit for bit; a saved and loaded learner went on within 1.9e-06 (losses) and 3e-06 (weights); the bomb left alone: on cpu: 2 critic-first iterations left the policy as it was, bit for bit; a saved and loaded learner went on within 2.9e-06 (losses) and 8.2e-06 (weights); 22 of 64 steps pulled
- checks.check_discount (Hypothesis): discounted returns from a step equal the direct sum and the recursion; 500 examples
- checks.check_hold (Hypothesis, hand-worked): a stop never pays more than the limit; a clear after 10 s or more brings it to exactly the limit; a game over forfeits the rest; pauses pay nothing and use nothing up; a jerking stage collects once; 400 examples against a second implementation, 400 of single stops, 14 by hand
- checks.check_kill (hand-worked): killed, outlasted, lost and no boss on made-up fights; ships and bombs lost and left; the payments of the rest, with where; the limit of paid scoring steps; the game's return; and a run's numbers from its games; 7 games, 1 run
- checks.check_paths (hand-worked): a package built from a folder is listed by the folder's name, on macOS, Linux and Windows, and a folder left in the results is found; 5 lines, 6 folders
- checks.check_pull (hand-worked, identity): every step in play in stage 1 is pulled, as the training is set, or only those while the stage moves without a boss, as boss-practice's other arms were; none is pulled in stage 2 or out of play; with the pull at 0 two learners that would pull opposite steps stay the same bit for bit, and at 0.5 they don't; of the same 12 games' steps in stage 1 640 are pulled on the way and 1583 on the whole stage; none of 5144 in stage 2
- checks.check_release (hand-worked, simulation): no window moves before the release, and a game that began before it never counts, however it ends; the release is written at the first iteration past the critic's steps and no earlier; a resume at any iteration, before, at and after the release, gives the levels the run had there; an environment says in its game's terms what the file said when the game began; 20 simulated runs with 553 moves, resumed at 820 places; 3 games in the environment
- checks.check_resume_stop (reference): from any step of a made-up win, a late start pays what the whole game's reward pays from there on: the time and the scoring steps already used count, and the wait before the first observation counts and pays nothing; 210 late starts in made-up wins, 111 inside a stop, 111 with scoring steps used
- checks.check_rewards (hand-worked, reference): candidate rewards, the scroll clock, credits and progress; 13 candidates, 9 steps each; 500 random steps against ScoreRiseReward and ShipClock
- checks.check_rules (hand-worked): what an agent, an arm and the coupling come to, one game on either side of every bar; every pattern of arms has its meaning, and the arm to keep is the one with the higher reach; harms that overlap aren't called help, and a stopped run leaves the coupling unsaid; the look at 1M steps stops on too few kills near the clear or too few presses, only where the arm has that change, and says nothing on too few games; 46 cases
- checks.check_same_reward (reference): on made-up games the training reward is ten times what the scorer pays, step by step; the logged clears, kills and lost ships are the scorer's fights'; 24 games, 2473 steps, 6 stages cleared, 4 of them by a kill
- checks.check_schedule (identity): a learner that stops after 3 of 8 iterations has the losses, learning rates and pull of one that trains all 8, bit for bit, and the same weights there; continued, it keeps the long run's learning rates and pull, with new games as after any resume; the full runs' learning rate and pull at their marks; 8 iterations; the last learning rate of a full run is 0.0001
- checks.check_scored (Hypothesis, hand-worked): a step in play that scores is paid once, whatever the points; one stop pays for at most 100; no limit outside; a new stop starts a new count; a late start carries the old one on; 14 cases by hand, 300 examples against a second implementation, 7 versions on a table
- checks.check_sooner (SymPy): clearing a step later changes the return by -(1 - g)(R + S - r) g^n with the rest and by (r - (1 - g) S) g^n without it, and `Hold` gives those numbers; three formulas and both bars; 72 differences by the code
- checks.check_starts (hand-worked, Monte Carlo): each win's window is where plan.md says at every level; it moves on kills only, counted at its present place; lagging windows get more games; held-out wins are never used; 8 environments start late, 4 in each group; ten windows can reach the whole fight in a run's late games, and luck doesn't move them there; with the whole fight every win and point is drawn evenly and nothing moves; the reach games are where plan.md says; 6 windows, 9 moves; the whole fight's 77 points drawn evenly over 30,000 games; 300 reach games; over 6,000 late games ten windows go 0%, 4% and 100% of their way at a kill in 2%, 5% and 30% of games
- checks.check_stops (hand-worked): each stop's rows, length, pay, end and cause; each fight's rows and result; the kill's points on and beside the 12 s; a lost fight made longer; 15 stops, 4 fights, 12 markers, 6 stretches

## Deviations from the plan

- The release takes effect at the end of the first iteration that reaches 500,000 steps (501,760), and the look at 1M steps comes after the first one that reaches it (1,001,472).
- The wait after a late start counts for the stop that is on, and pays nothing.
- A free slot takes the next run in the plan's order; it doesn't wait for the run beside it to end.
- In `bomb`, a practice game that outlasts the boss counts neither for nor against moving its window back, as in the stored runs.
- If two runs don't fit in memory together, they go on one after the other.

## Figures

- none

## Reproduce

```sh
./run.sh
```

Only the stored agents' games are reproduced: `./run.sh --stage before`. The rest, with the arguments that `src/main.py` lists: `--stage shake` and `--stage train --exploratory --gates-clear` on TheaterPC, and `--stage grade --exploratory` on the Mac with the copied results.

Expected wall clock: about 30 min.
Tolerances (plan.md): `reach[start-C-seed1]: 0`; `reach[start-LR-seed1]: 0`; `reach[neither-C-seed1]: 0`; `reach[neither-LR-seed1]: 0`.
A rerun reproduces when every criterion's verdict is unchanged and each toleranced metric is within its tolerance.

## Notes

- Three stages: the stored agents' games (the Mac, 25 min), the training with its full games (Windows 10.0.26200 AMD64, NVIDIA GeForce RTX 3080, driver 621.01, CUDA 12.8 via torch 2.10.0+cu128, 118 min), and this one, the trained agents' games (the Mac). results.json's wall clock and `env` are this one's, except `env.gpu`, which is the training's.
- The training ran at research `bf46bc73fdb8`, harness `50c952898609`.
