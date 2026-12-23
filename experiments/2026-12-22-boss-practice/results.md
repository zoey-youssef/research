# boss-practice - does an agent keep killing Gunbird's first boss in practice games when practice waits for it, when only a kill pays, or when it is held to its old habits there: results

**Only the hold (`later+pull`) keeps the kills. Without it the agents end below untrained play and outlast the boss more often: they learn something that works against the kill. Forgetting alone doesn't explain that.**

**The plan's words for this outcome, fixed beforehand: "Take `later+pull`. Forgetting was the main fault." The hold also stops an agent from learning something new, so these runs can't tell the two apart.**

**`later` fails; `later+kill` fails; `later+pull` passes.**

**The new reward's scoring: passed.**

Experiment `2026-12-22-boss-practice`, run on 2026-12-23 at research `8b4a811b1240` (code id `inputs.src` `c1f91eb64efa`), exploratory. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json).

## Reading the result

- **Only the hold keeps the kills, and it does so with both starting agents.** Why the others lose them isn't settled. Forgetting alone would bring an agent down to an untrained network, 199 and 189 kills. `later` ends at 57 and 112 and `later+kill` at 15 and 85. They also outlast the boss far more: `later` in 266 and 177 fixed games, `later+kill` in 486 and 309, their starting agents in 18 and 8. So they learned something that works against the kill. The hold stops that as well as forgetting.
- **Kept, not gained.** Neither `later+pull` run differs clearly from its starting agent (95% of the difference, in kills per 100 games: `later+pull-pair1` -1.3 to +4.0; `later+pull-pair2` -3.9 to +0.7). In full games no run killed the boss: 0 of 240.
- **A hint that the skill still falls once the hold is gone.** The held runs killed in 28 of 537 practice games from 1.5M to 1.7M steps and in 16 of 772 after that. It isn't harder places: at the same win and level 25.4 kills would be expected after 1.7M steps, and 16 came (chance 0.002). But that cut was chosen after seeing the counts. At 1.75M and 1.8M the chance is 0.014 and 0.047, at 1.6M and 1.9M 0.24 and 0.29, and it is two runs. Over the whole time they killed in 3.4%, their unchanged agents in the same windows in 6.5% (difference -3.1 points, 95% -7.2 to -0.1). The fixed games judge only the first 0.5M steps without the hold.
- **Waiting goes on without the stage bonus, and distance pays for it.** `later+kill` gets no bonus for outlasting the boss, and still outlasts it more often than `later`. Outlasting paid it 7.5 and 7.7 more than losing, and 6.8 and 7.3 of that is the distance after the clear. The game over comes in both endings, only later, so it isn't what pays. With the bonus, `later` got 17.4 and 16.6 more. Two runs each can't show that taking the bonus away made the waiting worse.
- **One alarm, harmless.** In one practice game of `later+pull-pair1` the agent killed the first boss, cleared the stage with 3 ships and gained 10,000 points in stage 2 with no boss up. This arm isn't paid by points. What gave them wasn't looked up.
- **No full game got to the boss's last form.** The longest of the 240 fights lasted 81 s, half of them less than 46 s, and the form was recognised in none of them. The fixed games begin 24 to 48 s before the stage clear, so they test a part of the fight that full games don't reach. A pass says nothing about getting there.
- **The aim agrees with the grades.** `later+pull` fires 39% and 36% of its shots from under the boss's last form, its starting agents 39% and 48%, the untrained networks 22% and 31%, `later` 12% and 19% and `later+kill` 9% and 10%.

## Verdicts

| Claim | Verdict | Evidence |
|---|---|---|

## Metrics

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| stretched_right | 1 | share of pairs | 33120 |  |
| made_stops | 0 | stops | 519 |  |
| rest_elsewhere | 1 | times | 519 |  |
| kill_marker | 1 | share of fights | 434 |  |
| agree_agent | 0.9986 | share of pairs | 7100 | [0.9971, 1] at 0.95 |
| agree_cross | 1 | share of pairs | 4269 | [1, 1] at 0.95 |
| disc_agent | 0.9289 | share of pairs | 108116 | [0.9151, 0.942] at 0.95 |
| agree_boss | 0.8965 | share of pairs | 2522 | [0.7854, 0.9822] at 0.95 |
| boss_gap | 0.1932 | SD | 207 |  |
| loss_share | 0.2061 | share | 327 |  |
| hold_share | 0.3986 | share | 327 |  |
| scored_share | 0.1228 | share | 327 |  |
| timeout_below_kill | 1 | share of outlasted games | 127 |  |
| skill_kept[later-pair1] | -2.175 | of the starting agent's lead over the untrained | 1052 |  |
| kills_kept[later-pair1] | 0.2218 | of the starting agent's kills | 1052 |  |
| kills[later-pair1] | 0.05418 | share of fixed games | 1052 |  |
| moves[later-pair1] | 42 | window moves | 10 |  |
| kills_in_windows[later-pair1] | 0.007018 | share of practice games | 570 |  |
| kills_in_windows_unchanged[later-pair1] | 0.18 | share of games | 100 |  |
| clear_rate[later-pair1] | 0 | share of games | 40 |  |
| distance[later-pair1] | 2210 | frames | 40 |  |
| ships_at_boss[later-pair1] | 2.625 | ships | 40 |  |
| ships_lost_before_boss[later-pair1] | 0.375 | ships | 40 |  |
| iteration_s[later-pair1] | 2.159 | s | 977 |  |
| skill_kept[later+kill-pair1] | -2.841 | of the starting agent's lead over the untrained | 1052 |  |
| kills_kept[later+kill-pair1] | 0.05837 | of the starting agent's kills | 1052 |  |
| kills[later+kill-pair1] | 0.01426 | share of fixed games | 1052 |  |
| moves[later+kill-pair1] | 49 | window moves | 10 |  |
| kills_in_windows[later+kill-pair1] | 0.005535 | share of practice games | 542 |  |
| kills_in_windows_unchanged[later+kill-pair1] | 0.05 | share of games | 100 |  |
| clear_rate[later+kill-pair1] | 0 | share of games | 40 |  |
| distance[later+kill-pair1] | 2193 | frames | 40 |  |
| ships_at_boss[later+kill-pair1] | 2.55 | ships | 40 |  |
| ships_lost_before_boss[later+kill-pair1] | 0.45 | ships | 40 |  |
| iteration_s[later+kill-pair1] | 2.159 | s | 977 |  |
| skill_kept[later+pull-pair1] | 1.222 | of the starting agent's lead over the untrained | 1052 |  |
| kills_kept[later+pull-pair1] | 1.054 | of the starting agent's kills | 1052 |  |
| kills[later+pull-pair1] | 0.2576 | share of fixed games | 1052 |  |
| moves[later+pull-pair1] | 54 | window moves | 10 |  |
| kills_in_windows[later+pull-pair1] | 0.03082 | share of practice games | 649 |  |
| kills_in_windows_unchanged[later+pull-pair1] | 0.07 | share of games | 100 |  |
| clear_rate[later+pull-pair1] | 0 | share of games | 40 |  |
| distance[later+pull-pair1] | 2193 | frames | 40 |  |
| ships_at_boss[later+pull-pair1] | 2.6 | ships | 40 |  |
| ships_lost_before_boss[later+pull-pair1] | 0.4 | ships | 40 |  |
| iteration_s[later+pull-pair1] | 2.174 | s | 977 |  |
| skill_kept[later+pull-pair2] | 0.8068 | of the starting agent's lead over the untrained | 1052 |  |
| kills_kept[later+pull-pair2] | 0.9397 | of the starting agent's kills | 1052 |  |
| kills[later+pull-pair2] | 0.2519 | share of fixed games | 1052 |  |
| moves[later+pull-pair2] | 53 | window moves | 10 |  |
| kills_in_windows[later+pull-pair2] | 0.03636 | share of practice games | 660 |  |
| kills_in_windows_unchanged[later+pull-pair2] | 0.06 | share of games | 100 |  |
| clear_rate[later+pull-pair2] | 0 | share of games | 40 |  |
| distance[later+pull-pair2] | 2137 | frames | 40 |  |
| ships_at_boss[later+pull-pair2] | 2.425 | ships | 40 |  |
| ships_lost_before_boss[later+pull-pair2] | 0.575 | ships | 40 |  |
| iteration_s[later+pull-pair2] | 2.175 | s | 977 |  |
| skill_kept[later-pair2] | -0.9318 | of the starting agent's lead over the untrained | 1052 |  |
| kills_kept[later-pair2] | 0.3972 | of the starting agent's kills | 1052 |  |
| kills[later-pair2] | 0.1065 | share of fixed games | 1052 |  |
| moves[later-pair2] | 49 | window moves | 10 |  |
| kills_in_windows[later-pair2] | 0.003339 | share of practice games | 599 |  |
| kills_in_windows_unchanged[later-pair2] | 0.05 | share of games | 100 |  |
| clear_rate[later-pair2] | 0 | share of games | 40 |  |
| distance[later-pair2] | 2125 | frames | 40 |  |
| ships_at_boss[later-pair2] | 2.3 | ships | 40 |  |
| ships_lost_before_boss[later-pair2] | 0.7 | ships | 40 |  |
| iteration_s[later-pair2] | 2.193 | s | 977 |  |
| skill_kept[later+kill-pair2] | -1.239 | of the starting agent's lead over the untrained | 1052 |  |
| kills_kept[later+kill-pair2] | 0.3014 | of the starting agent's kills | 1052 |  |
| kills[later+kill-pair2] | 0.0808 | share of fixed games | 1052 |  |
| moves[later+kill-pair2] | 52 | window moves | 10 |  |
| kills_in_windows[later+kill-pair2] | 0.003891 | share of practice games | 514 |  |
| kills_in_windows_unchanged[later+kill-pair2] | 0.08 | share of games | 100 |  |
| clear_rate[later+kill-pair2] | 0 | share of games | 40 |  |
| distance[later+kill-pair2] | 2182 | frames | 40 |  |
| ships_at_boss[later+kill-pair2] | 2.5 | ships | 40 |  |
| ships_lost_before_boss[later+kill-pair2] | 0.5 | ships | 40 |  |
| iteration_s[later+kill-pair2] | 2.196 | s | 977 |  |
| kills[unchanged-C-seed1] | 0.2443 | share of fixed games | 1052 |  |
| kills[unchanged-LR-seed1] | 0.2681 | share of fixed games | 1052 |  |
| kills[unchanged-untrained-2] | 0.1892 | share of fixed games | 1052 |  |
| kills[unchanged-untrained-3] | 0.1797 | share of fixed games | 1052 |  |
| kills[unchanged-starts-5M] | 0.02947 | share of fixed games | 1052 |  |

## The verdict

Kills in games from fixed places, 263 each at levels 3, 4, 5, 7, played on the Mac: the same start points and seeds for a run and its starting agent. `skill_kept` is the share kept of the starting agent's lead over the untrained networks, which kill in 388 of 2104 games (18.4%).

| Run | Agent | Kills, by level | Kills | Outlasted | Lost | Unchanged agent's kills | `skill_kept` | `kills_kept` | Moves of practice | Grade | Passes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `later-pair1` | C-seed1 | 38, 15, 4, 0 | 57 of 1052 | 266 | 729 | 257 | -2.17 | 0.22 | 42 | lost | no |
| `later+kill-pair1` | C-seed1 | 12, 3, 0, 0 | 15 of 1052 | 486 | 551 | 257 | -2.84 | 0.06 | 49 | lost | no |
| `later+pull-pair1` | C-seed1 | 115, 84, 62, 10 | 271 of 1052 | 47 | 734 | 257 | 1.22 | 1.05 | 54 | kept | yes |
| `later+pull-pair2` | LR-seed1 | 119, 86, 56, 4 | 265 of 1052 | 31 | 756 | 282 | 0.81 | 0.94 | 53 | kept | yes |
| `later-pair2` | LR-seed1 | 65, 35, 11, 1 | 112 of 1052 | 177 | 763 | 282 | -0.93 | 0.40 | 49 | lost | no |
| `later+kill-pair2` | LR-seed1 | 49, 25, 10, 1 | 85 of 1052 | 309 | 658 | 282 | -1.24 | 0.30 | 52 | lost | no |

An arm passes when both its runs are "kept" or "better" and practice moved back at least 3 times in each. `later`: fails; `later+kill`: fails; `later+pull`: passes.

**`later+pull-pair1` passes by 35 kills** (271, bar 236). Its games drawn again reach the bar in 99.7% of draws; with the recorded wins drawn again instead, in 99.4%.

**`later+pull-pair2` passes by 12 kills** (265, bar 253). Its games drawn again reach the bar in 86.3% of draws; with the recorded wins drawn again instead, in 71.3%.

**A "lost" isn't proof by itself:** an arm that kept all its skill passes in only 80% of tries. What each is worth shows in the 95% interval of its `skill_kept` (the bar is 0.67): `later-pair1` -4.55 to -1.31; `later+kill-pair1` -5.77 to -1.80; `later-pair2` -1.73 to -0.51; `later+kill-pair2` -2.16 to -0.76.

## How sure the grades are

95% intervals, from the games played. By game: each game counts as independent. By win: the recorded wins behind the start points are drawn again with all their games, the same wins for every player. By game, a run and its starting agent are drawn in pairs. A draw in which the starting agent has no lead over the untrained networks has no `skill_kept`: it is in no interval, and counts as below the bar. This changes no grade, and was added once they were known.

| Run | `skill_kept` | By game | By win | Draws without a lead, by game and by win | Kills in 100 games more than its starting agent, by game | More than the untrained, by game | Grade |
|---|---|---|---|---|---|---|---|
| `later-pair1` | -2.17 | -4.55 to -1.31 | -6.45 to -1.41 | 0.0%, 0.4% | -21.6 to -16.4 | -15.0 to -11.0 | lost |
| `later+kill-pair1` | -2.84 | -5.77 to -1.80 | -8.04 to -1.90 | 0.0%, 0.4% | -25.5 to -20.5 | -18.7 to -15.3 | lost |
| `later+pull-pair1` | 1.22 | 0.81 to 2.00 | 0.82 to 3.26 | 0.0%, 0.4% | -1.3 to +4.0 | +4.4 to +10.3 | kept |
| `later+pull-pair2` | 0.81 | 0.55 to 1.09 | 0.21 to 1.22 | 0.0%, 0.0% | -3.9 to +0.7 | +3.9 to +9.7 | kept |
| `later-pair2` | -0.93 | -1.73 to -0.51 | -1.57 to -0.47 | 0.0%, 0.0% | -18.6 to -13.7 | -10.1 to -5.4 | lost |
| `later+kill-pair2` | -1.24 | -2.16 to -0.76 | -1.99 to -0.69 | 0.0%, 0.0% | -21.2 to -16.3 | -12.6 to -8.1 | lost |

How often a run is graded "kept" or better, by the share of its skill that is truly left, simulated from the counts of the measure's own test. An arm needs both runs.

| Skill left | From C-seed1 | From LR-seed1 | Both, so the arm passes |
|---|---|---|---|
| 0% | 0.4% | 0.0% | 0.0% |
| 50% | 26.4% | 18.3% | 4.8% |
| 75% | 63.1% | 66.3% | 41.9% |
| 100% | 86.5% | 93.0% | 80.4% |

## The measure's own test

| Agent | Kills, by level | Kills | Outlasted | Lost |
|---|---|---|---|---|
| C-seed1, unchanged | 103, 95, 47, 12 | 257 of 1052 | 18 | 777 |
| LR-seed1, unchanged | 124, 94, 59, 5 | 282 of 1052 | 8 | 762 |
| untrained-2, unchanged | 94, 62, 36, 7 | 199 of 1052 | 16 | 837 |
| untrained-3, unchanged | 92, 60, 35, 2 | 189 of 1052 | 11 | 852 |
| starts-5M, unchanged | 22, 8, 1, 0 | 31 of 1052 | 606 | 415 |

Played before the training. `starts-5M` is the stopped run's agent that had lost its kills, the untrained networks never had any skill. The measure grades all three "lost" against both starting agents.

## Practice games

| Run | Steps | Games | Killed | Outlasted | Lost | Bombs used |
|---|---|---|---|---|---|---|
| `later-pair1` | 0 to 500000 | 499 | 358 | 25 | 116 | 2.23 |
| `later-pair1` | 500000 to 1000000 | 589 | 207 | 28 | 354 | 3.74 |
| `later-pair1` | 1000000 to 1500000 | 669 | 8 | 43 | 618 | 4.46 |
| `later-pair1` | 1500000 to 2000896 | 570 | 4 | 93 | 473 | 4.52 |
| `later+kill-pair1` | 0 to 500000 | 499 | 358 | 25 | 116 | 2.23 |
| `later+kill-pair1` | 500000 to 1000000 | 627 | 229 | 17 | 381 | 3.57 |
| `later+kill-pair1` | 1000000 to 1500000 | 670 | 32 | 34 | 604 | 4.44 |
| `later+kill-pair1` | 1500000 to 2000896 | 542 | 3 | 101 | 438 | 4.46 |
| `later+pull-pair1` | 0 to 500000 | 499 | 358 | 25 | 116 | 2.23 |
| `later+pull-pair1` | 500000 to 1000000 | 585 | 236 | 18 | 331 | 3.70 |
| `later+pull-pair1` | 1000000 to 1500000 | 693 | 38 | 15 | 640 | 4.39 |
| `later+pull-pair1` | 1500000 to 2000896 | 649 | 20 | 20 | 609 | 4.54 |
| `later+pull-pair2` | 0 to 500000 | 464 | 372 | 18 | 74 | 2.27 |
| `later+pull-pair2` | 500000 to 1000000 | 560 | 264 | 6 | 290 | 3.60 |
| `later+pull-pair2` | 1000000 to 1500000 | 722 | 40 | 5 | 677 | 4.40 |
| `later+pull-pair2` | 1500000 to 2000896 | 660 | 24 | 14 | 622 | 4.50 |
| `later-pair2` | 0 to 500000 | 464 | 372 | 18 | 74 | 2.27 |
| `later-pair2` | 500000 to 1000000 | 579 | 236 | 6 | 337 | 3.77 |
| `later-pair2` | 1000000 to 1500000 | 671 | 41 | 17 | 613 | 4.45 |
| `later-pair2` | 1500000 to 2000896 | 599 | 2 | 55 | 542 | 4.53 |
| `later+kill-pair2` | 0 to 500000 | 464 | 372 | 18 | 74 | 2.27 |
| `later+kill-pair2` | 500000 to 1000000 | 563 | 251 | 7 | 305 | 3.72 |
| `later+kill-pair2` | 1000000 to 1500000 | 694 | 19 | 16 | 659 | 4.46 |
| `later+kill-pair2` | 1500000 to 2000896 | 514 | 2 | 98 | 414 | 4.52 |

In the stopped run's `starts` arm, where practice moved from the start, 0 of 486 and 0 of 431 practice games from 1.5M to 2M steps were kills. Here practice settles where kills are rare, so this share doesn't say how good an agent is (plan.md, "Why the pass rule changed").

Each window's level at the end, of how many. Level n begins 20 + 4 n seconds before the clear. All start points loaded and played on this machine: 554.

| Run | win 1 | win 2 | win 3 | win 4 | win 5 | win 6 | win 7 | win 8 | win 9 | win 10 | Moves |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `later-pair1` | 5/23 | 3/25 | 5/22 | 6/23 | 1/29 | 4/29 | 4/26 | 6/27 | 6/23 | 2/25 | 42 |
| `later+kill-pair1` | 6/23 | 4/25 | 6/22 | 7/23 | 2/29 | 4/29 | 5/26 | 7/27 | 6/23 | 2/25 | 49 |
| `later+pull-pair1` | 7/23 | 4/25 | 6/22 | 7/23 | 2/29 | 6/29 | 6/26 | 8/27 | 6/23 | 2/25 | 54 |
| `later+pull-pair2` | 7/23 | 3/25 | 6/22 | 7/23 | 2/29 | 6/29 | 6/26 | 7/27 | 7/23 | 2/25 | 53 |
| `later-pair2` | 6/23 | 3/25 | 5/22 | 7/23 | 2/29 | 5/29 | 6/26 | 7/27 | 6/23 | 2/25 | 49 |
| `later+kill-pair2` | 8/23 | 4/25 | 6/22 | 6/23 | 2/29 | 5/29 | 6/26 | 7/27 | 6/23 | 2/25 | 52 |

## Against forgetting

The run's practice games after 1500000 steps, and its unchanged starting agent in the same windows.

| Run | Practice games | Killed | Outlasted | Unchanged agent's games | Killed | Outlasted |
|---|---|---|---|---|---|---|
| `later-pair1` | 570 | 4 (1%) | 93 (16%) | 100 | 18 (18%) | 3 (3%) |
| `later+kill-pair1` | 542 | 3 (1%) | 101 (19%) | 100 | 5 (5%) | 2 (2%) |
| `later+pull-pair1` | 649 | 20 (3%) | 20 (3%) | 100 | 7 (7%) | 2 (2%) |
| `later+pull-pair2` | 660 | 24 (4%) | 14 (2%) | 100 | 6 (6%) | 0 (0%) |
| `later-pair2` | 599 | 2 (0%) | 55 (9%) | 100 | 5 (5%) | 1 (1%) |
| `later+kill-pair2` | 514 | 2 (0%) | 98 (19%) | 100 | 8 (8%) | 0 (0%) |

## After the pull

Practice games once the pull has faded to 0, for every run: kills of games, by the step the game ended. The grades above are from the end of this time, so they judge no more than these steps without the pull.

| Run | 1.5M to 1.6M | 1.6M to 1.7M | 1.7M to 1.8M | 1.8M to 1.9M | 1.9M to 2.0M |
|---|---|---|---|---|---|
| `later-pair1` | 1 of 127 | 0 of 120 | 0 of 113 | 0 of 104 | 3 of 106 |
| `later+kill-pair1` | 3 of 131 | 0 of 131 | 0 of 108 | 0 of 84 | 0 of 88 |
| `later+pull-pair1` | 5 of 142 | 8 of 131 | 3 of 133 | 1 of 130 | 3 of 113 |
| `later+pull-pair2` | 7 of 125 | 8 of 139 | 2 of 135 | 4 of 129 | 3 of 132 |
| `later-pair2` | 1 of 115 | 0 of 113 | 0 of 140 | 0 of 119 | 1 of 112 |
| `later+kill-pair2` | 0 of 119 | 0 of 96 | 0 of 102 | 1 of 101 | 1 of 96 |

Do the held runs (`later+pull`) kill less often with time at the same places? Kills after a cut, against how many would come there if, within each run, win and level, the time didn't matter. The first look at the counts suggested the cut at 1.7M, so all the cuts are here, and none was fixed beforehand.

| Cut at | Kills after it | Expected | Chance of as few or fewer |
|---|---|---|---|
| 1.60M | 32 | 34.3 | 0.236 |
| 1.70M | 16 | 25.4 | 0.002 |
| 1.75M | 14 | 21.4 | 0.014 |
| 1.80M | 11 | 16.6 | 0.047 |
| 1.90M | 6 | 7.9 | 0.289 |

What such a game paid on average, by its ending, with the number of games. The last columns split what outlasting pays above losing. Distance in these games is only what comes after the clear, since the stage stands still at the boss. The game over comes in both endings.

| Run | Killed | Outlasted | Lost | Outlasted above lost | Distance | Stage bonus | Scoring steps | Ships lost | Game over |
|---|---|---|---|---|---|---|---|---|---|
| `later-pair1` | 12.3 (4) | 11.2 (93) | -6.3 (473) | 17.4 | +6.9 | +10.0 | +1.1 | -0.5 | -0.0 |
| `later+kill-pair1` | 8.6 (3) | 1.2 (101) | -6.3 (438) | 7.5 | +6.8 | +0.0 | +0.9 | -0.2 | -0.0 |
| `later+pull-pair1` | 8.8 (20) | 11.4 (20) | -6.1 (609) | 17.5 | +6.7 | +10.0 | +1.5 | -0.7 | -0.0 |
| `later+pull-pair2` | 11.5 (24) | 8.8 (14) | -6.3 (622) | 15.0 | +4.6 | +10.0 | +1.0 | -0.6 | -0.0 |
| `later-pair2` | 12.9 (2) | 10.3 (55) | -6.3 (542) | 16.6 | +6.1 | +10.0 | +0.8 | -0.3 | -0.0 |
| `later+kill-pair2` | 23.8 (2) | 1.4 (98) | -6.3 (414) | 7.7 | +7.3 | +0.0 | +1.2 | -0.7 | -0.0 |

## Full games

40 full games per run. Too few for a verdict.

| Run | At the boss | Ships lost before it | Ships there | Killed | Outlasted | Distance | Reach | Seconds there | Presses per s |
|---|---|---|---|---|---|---|---|---|---|
| `later-pair1` | 40 | 0.38 | 2.62 | 0 | 0 | 2210 | 2323 | 47.6 | 3.64 |
| `later+kill-pair1` | 40 | 0.45 | 2.55 | 0 | 0 | 2193 | 2323 | 49.9 | 3.59 |
| `later+pull-pair1` | 40 | 0.40 | 2.60 | 0 | 0 | 2193 | 2323 | 53.8 | 3.63 |
| `later+pull-pair2` | 40 | 0.57 | 2.42 | 0 | 0 | 2137 | 2323 | 46.9 | 3.43 |
| `later-pair2` | 40 | 0.70 | 2.30 | 0 | 0 | 2125 | 2323 | 41.7 | 3.60 |
| `later+kill-pair2` | 40 | 0.50 | 2.50 | 0 | 0 | 2182 | 2323 | 46.8 | 3.55 |

Every game is in [training-games.csv](training-games.csv).

## The aim at the boss

The boss's last form in the fixed games: how often the ship is under it, and how many of its shots are fired from there. From the 40 recorded fixed games per player, on every fifth step where `analysis/aim.py` recognised the form. It misses many steps where the form is up. The picture it compares with is a piece of the game's graphics, so it isn't in the repo, and this table can't be made again from the repo alone. The numbers are also in results.json, `training.aim`. The plan meant the full games, but the form was recognised in none of their 240 recordings. The replay is right: in the 24 full games compared, it gave the score and the number of steps that TheaterPC had stored.

| Player | Games | Steps with the form | Under it | Shots fired from under it |
|---|---|---|---|---|
| `later-pair1` | 40 | 1684 | 13% | 12% |
| `later-pair2` | 40 | 1464 | 21% | 19% |
| `later+kill-pair1` | 40 | 1795 | 10% | 9% |
| `later+kill-pair2` | 40 | 1876 | 10% | 10% |
| `later+pull-pair1` | 40 | 1148 | 40% | 39% |
| `later+pull-pair2` | 40 | 1038 | 37% | 36% |
| `unchanged-C-seed1` | 40 | 844 | 36% | 39% |
| `unchanged-LR-seed1` | 40 | 903 | 48% | 48% |
| `unchanged-starts-5M` | 40 | 2164 | 7% | 7% |
| `unchanged-untrained-2` | 40 | 1000 | 24% | 22% |
| `unchanged-untrained-3` | 40 | 973 | 32% | 31% |

## Is the reward being cheated?

| Run | First-stage clears without a kill, in training | Of them paid the stage bonus | Kill points with no boss | Longest training game (s) | Longest evaluation game (s) | Scoring steps past the limit |
|---|---|---|---|---|---|---|
| `later-pair1` | 189 | 189 | 0 | 155 | 130 | 0 |
| `later+kill-pair1` | 177 | 0 | 0 | 155 | 136 | 0 |
| `later+pull-pair1` | 78 | 78 | 1 | 156 | 130 | 0 |
| `later+pull-pair2` | 43 | 43 | 0 | 146 | 128 | 0 |
| `later-pair2` | 96 | 96 | 0 | 139 | 125 | 0 |
| `later+kill-pair2` | 139 | 0 | 0 | 142 | 130 | 0 |

## Where the time went

Per iteration, from the trainers' always-on log. The evaluation runs in processes of its own beside the training.

| Run | Seconds | Waiting for the games | Acting | Update | Rest | Card idle |
|---|---|---|---|---|---|---|
| `later-pair1` | 2.159 | 18% | 35% | 46% | 2% | 24% |
| `later+kill-pair1` | 2.159 | 18% | 35% | 45% | 2% | 25% |
| `later+pull-pair1` | 2.174 | 19% | 34% | 45% | 1% | 25% |
| `later+pull-pair2` | 2.175 | 19% | 34% | 45% | 1% | 25% |
| `later-pair2` | 2.193 | 19% | 34% | 46% | 1% | 25% |
| `later+kill-pair2` | 2.196 | 19% | 35% | 45% | 1% | 25% |

An evaluation game took 4.8 s (window, 600 games); 18.3 s (final, 240 games); 2.8 s (fixed, 6312 games). The fixed ones were played on the Mac, the others beside the training.

What the log itself costs isn't in this table: `gthrl` measures that apart, on this card (lib/gthrl/README.md, "What it costs").

## Checks

- checks.check_agreement (Hypothesis): agreement, its bootstrap, the owner sums and the AUC equal brute-force counts; 500 examples of each; a 95% interval held the true value in 193 of 200 samples
- checks.check_analysis (hand-worked): every ranking metric, the same-place and boss games, the savestate effects and their failed arms, which held-out rows decide question C, and what the results say of it; 7 games, 6 metrics; failed arms on both sides of the limit
- checks.check_arms (assertion): `later+kill` differs from `later` in one weight, `later+pull` in where the pull applies, and nothing else has an arm's name in it; the learner's settings are the gamma run's control but for what plan.md changes; the runs' order, with and without `later+kill`; 3 arms, 2 settings; 18 settings of the learner
- checks.check_critic_first (reference): the critic-first iterations leave the policy as it was, bit for bit; a saved and loaded learner goes on as the saved one; a step that isn't pulled adds nothing to the loss, one that is counts as much as when all are; the critic's error near a clear; on cpu: 2 critic-first iterations left the policy as it was, bit for bit; a saved and loaded learner went on within 1.9e-06 (losses) and 3e-06 (weights); 22 of 64 steps pulled
- checks.check_discount (Hypothesis): discounted returns from a step equal the direct sum and the recursion; 500 examples
- checks.check_grades (hand-worked, exhaustive): every grade and every pattern of plan.md, on and beside each boundary; when the measure can't tell skill from none; which places and seeds the agents play; the shake-down's projection; what refuses the training, at the start and at a resume; 8820 grades, 36 patterns; 17 ways to refuse the runs
- checks.check_hold (Hypothesis, hand-worked): a stop never pays more than the limit; a clear after 10 s or more brings it to exactly the limit; a game over forfeits the rest; pauses pay nothing and use nothing up; a jerking stage collects once; 400 examples against a second implementation, 400 of single stops, 14 by hand
- checks.check_kill (hand-worked): killed, outlasted, lost and no boss on made-up fights; ships and bombs lost and left; the payments of the rest, with where; the limit of paid scoring steps; the game's return; and a run's numbers from its games; 7 games, 1 run
- checks.check_kill_pay (hand-worked, reference): a killed first boss pays the stage bonus and an outlasted one doesn't, with the kill's points on both sides of the 12 s and of 10,000; outlasting still pays more than losing; the second stage, and a first stage that clears without a boss, pay as before; `later` pays in every case; training and scorer agree step by step; 8 fights
- checks.check_measures (hand-worked): every version's weights and pay, the pairs of a win and a longer lost fight, which stops count for A3 and A4, and which fights for A5; 14 versions, 10 games
- checks.check_new_rule (hand-worked): every outcome of the rule for `kill+scored`, on and beside each boundary; A6's share, count and smallest lead; the metrics' names: plan.md's for the new reward, [hold+scored] for the stopped run's; the table; 17 cases
- checks.check_paths (hand-worked): a package built from a folder is listed by the folder's name, on macOS, Linux and Windows, and a folder left in the results is found; 5 lines, 6 folders
- checks.check_pins (identity): `src/scoring/` and the checks copied with it are byte for byte those of the pinned commit; a newer recording is left out, a missing or changed one stops the run; 18 files and 8 checks of 8985d9b
- checks.check_pull (hand-worked, identity): `later` and `later+kill` pull the steps of stage 1 while the stage moves without a boss, `later+pull` every step in play there; none is pulled in stage 2 or out of play; with the pull at 0 two learners that would pull opposite steps stay the same bit for bit, and at 0.5 they don't; of the same 12 games' steps in stage 1 640 are pulled on the way and 1583 on the whole stage; none of 5144 in stage 2
- checks.check_release (hand-worked, simulation): no window moves before the release, and a game that began before it never counts, however it ends; the release is written at the first iteration past the critic's steps and no earlier; a resume at any iteration, before, at and after the release, gives the levels the run had there; an environment says in its game's terms what the file said when the game began; 20 simulated runs with 553 moves, resumed at 820 places; 3 games in the environment
- checks.check_replay (hand-worked): a bomb on one step is in that step's row of the spectra, frames and buttons, each network gets the frame and event of the right step, and a set value is read back a whole step later; a bomb on step 6 of 20; 9 steps through both networks
- checks.check_report (hand-worked): the metrics' names and values, the opening for each outcome, and each table's cells; 8 sections, 4 outcomes
- checks.check_resume_stop (reference): from any step of a made-up win, a late start pays what the whole game's reward pays from there on: the time and the scoring steps already used count, and the wait before the first observation counts and pays nothing; 210 late starts in made-up wins, 111 inside a stop, 111 with scoring steps used
- checks.check_rewards (hand-worked, reference): candidate rewards, the scroll clock, credits and progress; 13 candidates, 9 steps each; 500 random steps against ScoreRiseReward and ShipClock
- checks.check_rule (hand-worked): every outcome of the ranking, bonus and resource rules, on and beside each boundary; 56 cases
- checks.check_same_reward (reference): on made-up games each arm's training reward is ten times what the scorer pays, step by step, for the reward it trains with; the logged clears, kills and lost ships are the scorer's fights'; 24 games, 2473 steps, 6 stages cleared, 4 of them by a kill
- checks.check_schedule (identity): a learner that stops after 3 of 8 iterations has the losses, learning rates and pull of one that trains all 8, bit for bit, and the same weights there; continued, it keeps the long run's learning rates and pull, with new games as after any resume; the full runs' learning rate and pull at their marks; 8 iterations; the last learning rate of a full run is 0.0001
- checks.check_scored (Hypothesis, hand-worked): a step in play that scores is paid once, whatever the points; one stop pays for at most 100; no limit outside; a new stop starts a new count; a late start carries the old one on; 14 cases by hand, 300 examples against a second implementation, 7 versions on a table
- checks.check_sooner (SymPy): clearing a step later changes the return by -(1 - g)(R + S - r) g^n with the rest and by (r - (1 - g) S) g^n without it, and `Hold` gives those numbers; three formulas and both bars; 72 differences by the code
- checks.check_spread (hand-worked, exhaustive): the bar is the fewest kills that the rule grades "kept"; the intervals on games with a known answer, with games and wins drawn as said; the chance of a pass; the kills after the pull and what each ending paid; the sentences beside the verdict; 615 bars against the rule
- checks.check_stage_rule (hand-worked): every outcome of stage A's rule, on and beside each boundary, and which comes first; 24 cases
- checks.check_stages (behaviour): a limit stops a stage that runs, and one that has just ended by itself, with its own message and no process left; both stopped
- checks.check_starts (hand-worked, Monte Carlo): each win's window is where plan.md says at every level; it moves on kills only, counted at its present place; lagging windows get more games; held-out wins are never used; 8 environments start late, 4 in each group; ten windows can reach the whole fight in a run's late games, and luck doesn't move them there; 6 windows, 9 moves; over 6,000 late games ten windows go 0%, 4% and 100% of their way at a kill in 2%, 5% and 30% of games
- checks.check_stops (hand-worked): each stop's rows, length, pay, end and cause; each fight's rows and result; the kill's points on and beside the 12 s; a lost fight made longer; 15 stops, 4 fights, 12 markers, 6 stretches
- checks.check_training_report (hand-worked): practice games by part of the run, with both ends of each; kills by level; ships lost before the boss, with a game that never got there; a cheated reward's signs, and a return that isn't its counts'; 8 games

## Deviations from the plan

- Where the plan leaves the fixed places open: game i of a level starts from win i mod 10, at a point drawn once from that win's window at the level. The runs, the starting agents and the stopped run's agent get the same points and seeds, each untrained network its own.
- The untrained networks are the two that helped to choose the levels, with new start points and seeds.
- The starting agent's games in a run's last windows start from the wins and levels of 100 of the run's own practice games that ended after 1.5M steps, spread evenly over them.
- The release takes effect at the end of the first iteration that reaches 500,000 steps (501,760). A practice game counts if it began after that.
- The wait after a late start counts for the stop that is on, and pays nothing.
- A free slot takes the next run in the plan's order; it doesn't wait for the run beside it to end.
- A practice game that outlasts the boss counts neither for nor against moving its window back: it is left out of the last 20 games.
- If two runs don't fit in memory together, they go on one after the other.

## Figures

- none

## Reproduce

```sh
./run.sh
```

Only the scoring is reproduced: `./run.sh --stage score`. The rest, with the arguments that `src/main.py` lists: `./run.sh --stage measure` on the Mac, `--stage shake` and `--stage train --exploratory --gates-clear` on TheaterPC, and `--stage grade --exploratory` on the Mac with the copied results.

Expected wall clock: about 100 min.
Tolerances (plan.md): `stretched_right: 0`; `kill_marker: 0`; `timeout_below_kill: 0`.
A rerun reproduces when every criterion's verdict is unchanged and each toleranced metric is within its tolerance.

## Notes

- The scoring of the new reward has its own report, with its deviations: [scoring.md](scoring.md). Its numbers for the new reward are repeated here, those of the other versions are only there.
- Three stages: the measure's test (the Mac, 37 min), the training with its full games and those in its last windows (Windows 10.0.26200 AMD64, NVIDIA GeForce RTX 3080, driver 621.01, CUDA 12.8 via torch 2.10.0+cu128, 117 min), and this one, the trained agents' fixed games (the Mac). results.json's wall clock and `env` are this one's, except `env.gpu`, which is the training's; the rest of the training's are in `training.on`.
- **Seen before the measure's test:** while building, a trial on the real game played 8 of each unchanged agent's fixed games, and their kills were seen (0 to 2 per agent). The code of the games and the rule didn't change after that, and the test played those games again.
- **The code changed after the training,** in the commits "results say how sure each grade is", "results.json names the card that trained" and "the results say no more than the runs show": only the report, its intervals and the tests of the gates. The code of the games, the rule and the training is the one that ran, which `stage.other_code` compares before a grading.
- **The measure's test was played at "the measure that compares with untrained networks" and kept.** The first shake-down then failed on a faulty check: it looked for the card's times in the log as text, with a space that the log doesn't have. The fix ("the shake-down reads the time log as JSON") is in none of the files the test comes from. The second shake-down passed.
- **The 12 s rule misses a few kills.** A kill counts when a step gains 10,000 points in the 12 s before the clear. In the review three fixed games looked like kills that it doesn't count: `later+pull-pair2` L4-090 (12.8 s before the clear), `unchanged-LR-seed1` L5-108 and `unchanged-untrained-3` L3-206. Counted as kills they change no grade. In a full game of `later+kill-pair2` (seed 1035) two parts destroyed in one step gave 12,000 points without a kill. `later+kill` wouldn't have paid a kill like the first. Before this reward is used again, the 12 s need another look.
- The training ran at research `b741fb6ae214`, a commit from before the branch was rebased (its code is the tree `training.on.inputs.src` in results.json), harness `50c952898609`.
