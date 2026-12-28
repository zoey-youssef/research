# gunhed-longer - are the two Gunhed agents still learning between 40M and 80M frames, with nothing changed?: results

**By the plan's mark the reading is "still learning": in the training log both agents were clearly better at 72M to 80M frames than at 32M to 40M. Agent 1's log has been level since about 56M. In the test games neither gets past the first mini-boss often enough: 3 and 3 of 100 games, against a mark of 10. Two agents, and one saved network of each in the test games: a lead, not a finding.**

| | What it decides, by the plan | What it says |
|---|---|---|
| **The training log** | Whether they are still learning. "The training log decides." | **Still learning:** ships lost a minute 0.85 and 0.76 times those of 32M to 40M, return 1.45 and 1.37 times |
| **The test games** | Three questions beside it, which "don't change the reading": past the mini-boss, gems, the corner | **No, three times.** Past the mini-boss in 3 and 3 of 100 games |

**The one to beat is still a ship that never moves and only shoots ("the still ship").** It reaches the first mini-boss in 74 of 100 games and passes it in 0. It earns 79.9 a game and loses 1.00 ships a minute. At 80M frames Agent 1 is about level with it, and Agent 2 is behind. Agent 2's test return is also the same as at 40M within luck.

Experiment `2026-12-27-gunhed-longer`, two agents (seeds 1 and 2), trained on from 40M to 80M frames on 2026-12-27 at research `b129e011456d` (the tag `gunhed-longer-trained`), exploratory. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json). Written by `analysis/reading.py` from [games.csv](analysis/games.csv), [training.json](analysis/training.json) and [corner_lost.json](analysis/corner_lost.json); the 40M games are [gunhed-color's](../2026-12-26-gunhed-color/results.md).

## Are they still learning?

Means over 8M frames of the training's own games.

| Measure | Agent | 32M to 40M | 72M to 80M | Change | Mark for clearly better |
|---|---|---|---|---|---|
| Ships lost a minute | Agent 1 | 1.24 | 1.05 | 0.845 times | at most 0.95 times |
| Ships lost a minute | Agent 2 | 1.24 | 0.94 | 0.760 times | at most 0.95 times |
| Return of a game | Agent 1 | 48.2 | 69.9 | 1.450 times | at least 1.15 times |
| Return of a game | Agent 2 | 55.8 | 76.7 | 1.374 times | at least 1.15 times |

**The reading is "still learning", as both measures are clearly better in both agents.** What has to stand beside it. The first two points were seen after the results; no mark reads them:

- **Agent 1's log has been level since about 56M frames** (table below). Shorter level stretches came before and ended: Agent 1's from 16M to 24M, Agent 2's from 48M to 56M. This one is 24M frames long.
- **Agent 2's last stretch is its best,** a return of 76.7 after 66.8. One good stretch can be luck.
- **All practice games began anew at 40M frames.** What that does by itself can't be separated from the training.

| Up to | Agent 1: return | Agent 1: ships lost a minute | Agent 1: games | Agent 2: return | Agent 2: ships lost a minute | Agent 2: games |
|---|---|---|---|---|---|---|
| 8M | 21.4 | 1.68 | 1196 | 20.7 | 1.67 | 1192 |
| 16M | 32.5 | 1.49 | 1054 | 26.1 | 1.53 | 1142 |
| 24M | 33.2 | 1.47 | 980 | 29.3 | 1.45 | 1020 |
| 32M | 40.0 | 1.35 | 887 | 35.2 | 1.42 | 996 |
| 40M | 48.2 | 1.24 | 726 | 55.8 | 1.24 | 687 |
| 48M | 54.7 | 1.15 | 658 | 61.3 | 1.16 | 633 |
| 56M | 61.1 | 1.11 | 564 | 59.9 | 1.16 | 620 |
| 64M | 69.7 | 1.04 | 507 | 66.0 | 1.11 | 611 |
| 72M | 69.0 | 1.05 | 490 | 66.8 | 1.10 | 568 |
| 80M | 69.9 | 1.05 | 515 | 76.7 | 0.94 | 494 |

## The test games

100 games of each snapshot, on the same 100 seeds. Ranges are 95%, for luck in the games alone. One snapshot is one network, which can be a lucky or an unlucky one.

| Player | Frames | At the mini-boss | Past it | Return | Score | New ground | Ships lost a minute |
|---|---|---|---|---|---|---|---|
| Agent 1 | 40M | 6 | 0 | 48.3 (43.8 to 52.9) | 32,401 (27,404 to 37,716) | 4,753 (4,371 to 5,158) | 1.22 (1.17 to 1.27) |
| Agent 1 | 60M | 42 | 1 | 74.1 (71.1 to 76.8) | 80,694 (72,659 to 88,289) | 6,967 (6,715 to 7,203) | 1.01 (0.98 to 1.04) |
| Agent 1 | 80M | 54 | 3 | 78.2 (76.3 to 79.9) | 89,565 (83,247 to 95,501) | 7,337 (7,159 to 7,492) | 0.93 (0.91 to 0.95) |
| Agent 2 | 40M | 25 | 0 | 61.2 (56.5 to 65.8) | 47,888 (41,389 to 54,544) | 5,780 (5,383 to 6,181) | 1.18 (1.14 to 1.24) |
| Agent 2 | 60M | 53 | 6 | 66.3 (61.0 to 71.4) | 48,158 (42,222 to 54,301) | 6,202 (5,759 to 6,645) | 1.10 (1.05 to 1.15) |
| Agent 2 | 80M | 55 | 3 | 64.8 (59.5 to 69.9) | 36,775 (32,441 to 41,218) | 6,168 (5,709 to 6,606) | 1.01 (0.96 to 1.06) |
| Still ship | – | 74 | 0 | 79.9 | 80,560 | 7,297 | 1.00 |
| Random play | – | 5 | 0 | 21.3 | 11,110 | 2,452 | 2.35 |

- **They get to the mini-boss far more often than at 40M frames** (54 and 55 games, from 6 and 25), **but hardly past it.** Area 1's boss was never reached.
- **Agent 1's network at 80M did better here than the one at 60M:** it lost fewer ships by more than luck in the games explains (1.01, then 0.93). Its log shows no gain over those frames, so this may be the one network. Against the still ship its return is the same within luck, and it loses fewer ships.
- **Agent 2 looks weaker here than in the training log.** It loses fewer ships than at 40M, but its return is the same within luck (61.2, then 64.8) and its score fell from 47,888 to 36,775. The training log has 76.7 for its last 8M frames. The 10-minute limit hardly explains it: no test game reached it. One network against many may. Which of the two is closer to the truth isn't settled. The reading stays the log's, as planned.

## The three questions beside it

| Question | Mark | Agent 1 | Agent 2 | Met |
|---|---|---|---|---|
| Past the first mini-boss at 80M? | at least 10 of 100 games, in both | 3 | 3 | **no** |
| Do they go for gems? | at least 8 points above staying put, in both | 4.4 points (1.0 at 60M, 7.7 at 80M) | -5.2 points at 80M | **no** |
| Does Agent 1 leave the corner? | under 50% of its play, 60M and 80M together | 82% | 29% (no mark) | **no** |

- **Gems:** Agent 1's difference at 80M lay between 4 and 12 points, so its 60M games were counted too and the mean decides, as planned. Agent 2 meets fewer gems than a ship that stays put would.
- **What staying put means:** a ship is imagined that stays where the agent's ship was when a gem appeared.

## The corner: a guess, and a count beside it

**This wasn't in the plan and no mark reads it.** The guess was that Agent 1 got level with the still ship by playing more like one: sitting in the bottom right corner and shooting. The count takes all play before the first mini-boss in the test games. "Same mix" compares the corner and the rest of the picture over the same mix of stretches of the area.

| Agent | Frames | Play in the corner, minutes | Elsewhere, minutes | Ships lost a minute in the corner | Elsewhere | Same mix: corner less elsewhere |
|---|---|---|---|---|---|---|
| Agent 1 | 40M | 216.7 | 55.9 | 1.22 | 1.57 | -2.04 (-2.91 to -1.28) |
| Agent 1 | 60M | 278.8 | 77.7 | 0.74 | 1.46 | -2.05 (-2.60 to -1.52) |
| Agent 1 | 80M | 340.4 | 52.4 | 0.75 | 1.03 | -0.79 (-1.25 to -0.35) |
| Agent 2 | 40M | 102.7 | 183.2 | 0.91 | 1.27 | +1.21 (+0.87 to +1.59) |
| Agent 2 | 60M | 70.8 | 175.8 | 0.90 | 0.77 | +0.77 (+0.41 to +1.13) |
| Agent 2 | 80M | 84.3 | 170.1 | 0.77 | 0.81 | +0.53 (+0.19 to +0.88) |

- **Whether the corner is safer in itself can't be told.** Over the same mix of stretches Agent 1 loses fewer ships there than elsewhere. Agent 2 loses more, but that comes from one stretch of the area, the third of six, where it was in the corner for only 3 to 5 minutes. Without it the difference is -0.70 (-0.94 to -0.40) at 40M, -0.07 (-0.27 to +0.14) at 60M and +0.21 (-0.03 to +0.46) at 80M.
- **Agent 1's sign holds without any one stretch,** though at 80M without the fourth the range touches 0 (-0.28, -0.66 to +0.04). The table's ranges are for luck in the games only and don't show how much one stretch weighs.
- **Agent 1 got better inside the corner:** 1.22 ships lost a minute there at 40M frames, 0.74 at 60M and 0.75 at 80M. Its share of play there hardly changed from 40M to 60M (80% and 77%). So sitting there more isn't what brought that gain.
- **Still only a guess:** whether it plays like a still ship within the corner. A test would play Agent 1's games again with the ship held where it is once it has reached the corner. If it does as well, its moves there add nothing. That needs new games and wasn't run.

## What the plan expected

- About 50% "still learning", 35% split, 15% flat: **it is "still learning".**
- "More slowly": **it depends on the measure, which the plan didn't fix.** Per doubling of the training Agent 1 gained about as much as before in the log, and more in the test games (table). Within these 40M frames its log rose until about 56M and then stayed level. Agent 2 gives no clear answer either.
- About 10% that both get past the mini-boss often enough: **neither did.**

| Ships lost a minute, times the earlier value | Agent 1 | Agent 2 |
|---|---|---|
| Test games, 20M to 40M (the plan's) | 0.85 | 0.80 |
| Test games, 40M to 80M | 0.76 | 0.85 |
| Log, 16M-24M to 32M-40M | 0.844 (return 1.45) | 0.856 (return 1.90) |
| Log, 32M-40M to 72M-80M | 0.845 (return 1.45) | 0.760 (return 1.37) |

## What follows

**The plan's proposal for this reading is to go on to 160M frames, as a new decision for Zoey,** at about 6.3 hours of the PC. It hasn't been started. Against it speak Agent 1's level log since about 56M, Agent 2's test return, which is the same within luck as at 40M while its score fell, and that more frames alone haven't got either agent past the mini-boss often enough.

## What this can't say

- **Two agents are a lead, not a finding.** The ranges cover luck in the test games, not luck in the training.
- Whether more time beats a change to the setup: none is compared here.
- Anything past 80M frames.
- How the still ship would do on other games' luck: its numbers are from one set of 100 games.

## Verdicts

| Claim | Verdict | Evidence |
|---|---|---|

No claim is under test.

## Metrics

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| training_ships_per_min[agent 1, 32M to 40M] | 1.24 | lost ships a minute of play, training log | 726 |  |
| training_ships_per_min[agent 1, 72M to 80M] | 1.048 | lost ships a minute of play, training log | 515 |  |
| training_ships_per_min_ratio[agent 1] | 0.845 | 72M to 80M over 32M to 40M | 515 |  |
| training_return[agent 1, 32M to 40M] | 48.23 | reward of a game, training log | 726 |  |
| training_return[agent 1, 72M to 80M] | 69.95 | reward of a game, training log | 515 |  |
| training_return_ratio[agent 1] | 1.45 | 72M to 80M over 32M to 40M | 515 |  |
| training_ships_per_min[agent 2, 32M to 40M] | 1.243 | lost ships a minute of play, training log | 687 |  |
| training_ships_per_min[agent 2, 72M to 80M] | 0.9446 | lost ships a minute of play, training log | 494 |  |
| training_ships_per_min_ratio[agent 2] | 0.7597 | 72M to 80M over 32M to 40M | 494 |  |
| training_return[agent 2, 32M to 40M] | 55.82 | reward of a game, training log | 687 |  |
| training_return[agent 2, 72M to 80M] | 76.72 | reward of a game, training log | 494 |  |
| training_return_ratio[agent 2] | 1.374 | 72M to 80M over 32M to 40M | 494 |  |
| past_mini_boss[agent 1, 40M] | 0 | games | 100 |  |
| reached_mini_boss[agent 1, 40M] | 6 | games | 100 |  |
| reached_area1_boss[agent 1, 40M] | 0 | games | 100 |  |
| past_area1_boss[agent 1, 40M] | 0 | games | 100 |  |
| cut_off[agent 1, 40M] | 0 | games | 100 |  |
| test_return[agent 1, 40M] | 48.3 | reward of a game | 100 | [43.82, 52.89] at 0.95 |
| score[agent 1, 40M] | 3.24e+04 | points a game | 100 | [2.74e+04, 3.772e+04] at 0.95 |
| new_ground[agent 1, 40M] | 4753 | frames of scrolling a game | 100 | [4371, 5158] at 0.95 |
| bombs[agent 1, 40M] | 11.62 | a game | 100 | [11.04, 12.19] at 0.95 |
| ships_per_min[agent 1, 40M] | 1.219 | lost ships a minute of play | 100 | [1.174, 1.269] at 0.95 |
| shot_level_before_the_mini_boss[agent 1, 40M] | 0.4807 | 0 to 6 | 100 |  |
| play_at_mini_boss[agent 1, 40M] | 0.0016 | share of the play | 100 |  |
| past_mini_boss[agent 1, 60M] | 1 | games | 100 |  |
| reached_mini_boss[agent 1, 60M] | 42 | games | 100 |  |
| reached_area1_boss[agent 1, 60M] | 0 | games | 100 |  |
| past_area1_boss[agent 1, 60M] | 0 | games | 100 |  |
| cut_off[agent 1, 60M] | 0 | games | 100 |  |
| test_return[agent 1, 60M] | 74.11 | reward of a game | 100 | [71.1, 76.79] at 0.95 |
| score[agent 1, 60M] | 8.069e+04 | points a game | 100 | [7.266e+04, 8.829e+04] at 0.95 |
| new_ground[agent 1, 60M] | 6967 | frames of scrolling a game | 100 | [6715, 7203] at 0.95 |
| bombs[agent 1, 60M] | 15.94 | a game | 100 | [15.27, 16.61] at 0.95 |
| ships_per_min[agent 1, 60M] | 1.007 | lost ships a minute of play | 100 | [0.9785, 1.038] at 0.95 |
| shot_level_before_the_mini_boss[agent 1, 60M] | 0.6729 | 0 to 6 | 100 |  |
| play_at_mini_boss[agent 1, 60M] | 0.0138 | share of the play | 100 |  |
| past_mini_boss[agent 1, 80M] | 3 | games | 100 |  |
| reached_mini_boss[agent 1, 80M] | 54 | games | 100 |  |
| reached_area1_boss[agent 1, 80M] | 0 | games | 100 |  |
| past_area1_boss[agent 1, 80M] | 0 | games | 100 |  |
| cut_off[agent 1, 80M] | 0 | games | 100 |  |
| test_return[agent 1, 80M] | 78.22 | reward of a game | 100 | [76.25, 79.92] at 0.95 |
| score[agent 1, 80M] | 8.956e+04 | points a game | 100 | [8.325e+04, 9.55e+04] at 0.95 |
| new_ground[agent 1, 80M] | 7337 | frames of scrolling a game | 100 | [7159, 7492] at 0.95 |
| bombs[agent 1, 80M] | 16.87 | a game | 100 | [16.35, 17.37] at 0.95 |
| ships_per_min[agent 1, 80M] | 0.9285 | lost ships a minute of play | 100 | [0.9071, 0.9509] at 0.95 |
| shot_level_before_the_mini_boss[agent 1, 80M] | 0.7134 | 0 to 6 | 100 |  |
| play_at_mini_boss[agent 1, 80M] | 0.0129 | share of the play | 100 |  |
| past_mini_boss[agent 2, 40M] | 0 | games | 100 |  |
| reached_mini_boss[agent 2, 40M] | 25 | games | 100 |  |
| reached_area1_boss[agent 2, 40M] | 0 | games | 100 |  |
| past_area1_boss[agent 2, 40M] | 0 | games | 100 |  |
| cut_off[agent 2, 40M] | 0 | games | 100 |  |
| test_return[agent 2, 40M] | 61.19 | reward of a game | 100 | [56.52, 65.8] at 0.95 |
| score[agent 2, 40M] | 4.789e+04 | points a game | 100 | [4.139e+04, 5.454e+04] at 0.95 |
| new_ground[agent 2, 40M] | 5780 | frames of scrolling a game | 100 | [5383, 6181] at 0.95 |
| bombs[agent 2, 40M] | 13.62 | a game | 100 | [12.89, 14.33] at 0.95 |
| ships_per_min[agent 2, 40M] | 1.183 | lost ships a minute of play | 100 | [1.137, 1.238] at 0.95 |
| shot_level_before_the_mini_boss[agent 2, 40M] | 0.7382 | 0 to 6 | 100 |  |
| play_at_mini_boss[agent 2, 40M] | 0.0106 | share of the play | 100 |  |
| past_mini_boss[agent 2, 60M] | 6 | games | 100 |  |
| reached_mini_boss[agent 2, 60M] | 53 | games | 100 |  |
| reached_area1_boss[agent 2, 60M] | 0 | games | 100 |  |
| past_area1_boss[agent 2, 60M] | 0 | games | 100 |  |
| cut_off[agent 2, 60M] | 0 | games | 100 |  |
| test_return[agent 2, 60M] | 66.26 | reward of a game | 100 | [61.01, 71.38] at 0.95 |
| score[agent 2, 60M] | 4.816e+04 | points a game | 100 | [4.222e+04, 5.43e+04] at 0.95 |
| new_ground[agent 2, 60M] | 6202 | frames of scrolling a game | 100 | [5759, 6645] at 0.95 |
| bombs[agent 2, 60M] | 14.48 | a game | 100 | [13.66, 15.34] at 0.95 |
| ships_per_min[agent 2, 60M] | 1.099 | lost ships a minute of play | 100 | [1.054, 1.149] at 0.95 |
| shot_level_before_the_mini_boss[agent 2, 60M] | 0.8382 | 0 to 6 | 100 |  |
| play_at_mini_boss[agent 2, 60M] | 0.0268 | share of the play | 100 |  |
| past_mini_boss[agent 2, 80M] | 3 | games | 100 |  |
| reached_mini_boss[agent 2, 80M] | 55 | games | 100 |  |
| reached_area1_boss[agent 2, 80M] | 0 | games | 100 |  |
| past_area1_boss[agent 2, 80M] | 0 | games | 100 |  |
| cut_off[agent 2, 80M] | 0 | games | 100 |  |
| test_return[agent 2, 80M] | 64.83 | reward of a game | 100 | [59.5, 69.89] at 0.95 |
| score[agent 2, 80M] | 3.678e+04 | points a game | 100 | [3.244e+04, 4.122e+04] at 0.95 |
| new_ground[agent 2, 80M] | 6168 | frames of scrolling a game | 100 | [5709, 6606] at 0.95 |
| bombs[agent 2, 80M] | 13.25 | a game | 100 | [12.56, 13.95] at 0.95 |
| ships_per_min[agent 2, 80M] | 1.005 | lost ships a minute of play | 100 | [0.9576, 1.06] at 0.95 |
| shot_level_before_the_mini_boss[agent 2, 80M] | 0.6968 | 0 to 6 | 100 |  |
| play_at_mini_boss[agent 2, 80M] | 0.0275 | share of the play | 100 |  |
| corner[agent 1, 40M] | 0.7973 | share of the play | 100 |  |
| corner[agent 1, 60M] | 0.766 | share of the play | 100 |  |
| corner[agent 1, 60M+80M] | 0.8168 | share of the play | 200 |  |
| corner[agent 1, 80M] | 0.8611 | share of the play | 100 |  |
| corner[agent 2, 40M] | 0.35 | share of the play | 100 |  |
| corner[agent 2, 60M] | 0.2876 | share of the play | 100 |  |
| corner[agent 2, 60M+80M] | 0.2949 | share of the play | 200 |  |
| corner[agent 2, 80M] | 0.302 | share of the play | 100 |  |
| gems_met_own[agent 1, 40M] | 0.4558 | share of the gems | 985 |  |
| gems_met_still[agent 1, 40M] | 0.4264 | share of the gems | 985 |  |
| gems_difference[agent 1, 40M] | 0.0294 | share of the gems, own path less staying put | 100 | [-0.0031, 0.0618] at 0.95 |
| gems_met_own[agent 1, 60M] | 0.3751 | share of the gems | 1669 |  |
| gems_met_still[agent 1, 60M] | 0.3649 | share of the gems | 1669 |  |
| gems_difference[agent 1, 60M] | 0.0102 | share of the gems, own path less staying put | 100 | [-0.012, 0.0315] at 0.95 |
| gems_met_own[agent 1, 80M] | 0.4711 | share of the gems | 1885 |  |
| gems_met_still[agent 1, 80M] | 0.3942 | share of the gems | 1885 |  |
| gems_difference[agent 1, 80M] | 0.0769 | share of the gems, own path less staying put | 100 | [0.0537, 0.0998] at 0.95 |
| gems_met_own[agent 2, 40M] | 0.4723 | share of the gems | 1262 |  |
| gems_met_still[agent 2, 40M] | 0.4842 | share of the gems | 1262 |  |
| gems_difference[agent 2, 40M] | -0.0119 | share of the gems, own path less staying put | 100 | [-0.0408, 0.0148] at 0.95 |
| gems_met_own[agent 2, 80M] | 0.3656 | share of the gems | 1053 |  |
| gems_met_still[agent 2, 80M] | 0.4179 | share of the gems | 1053 |  |
| gems_difference[agent 2, 80M] | -0.0522 | share of the gems, own path less staying put | 100 | [-0.0837, -0.0195] at 0.95 |
| changed_settings | 0 | settings that shape the training and differ from gunhed-color's | 1 |  |
| gunbird_reward_differences | 0 | values | 1040 |  |
| pay_on_covered_ground | 0 | steps | 47830 |  |

## Checks

- checks.check_arms (reference, planted fault): the same buttons through both arms give the same memory, pictures, pay and counts after every 4 frames of whole made-up games; another button in one arm is noticed; the trainer's stack holds the pictures of now and 2, 4 and 6 frames ago, oldest first, and a game's first picture fills it; a last ship lost inside 4 frames still gets all 4 played and counted, in both arms; 8 games and 872 comparisons without a difference; 183 stacks picture by picture; 10 of 12 games lost inside 4 frames
- checks.check_blind (reference, planted fault): the shuffled one chooses every button as often as the agent did; the displaced one plays stretches of the agent's other games in their order, never of the same one; and in a made-up test that only looking can solve, an agent that looks gets more than 500 further than both versions of itself, and one that only has habits doesn't; new ground with and without looking: 5981 and [161, 184] for the one that looks, 153 and [150, 174] for the one that doesn't
- checks.check_control (reference, planted fault): whole random games and a short training of both frame rates, by this code and by theirs: the same pictures, pay, counts, losses and weights, bit for bit; 8 games and 8 iterations without a difference
- checks.check_course (hand-worked): the learning rate at the start, half way, at 80M frames and long after; a bonus that falls by the same factor every frame, a second change inside the first; what a pause's command refuses; whose turn it is, from the start to runs without an end; 15 values, 10 refusals and 6 line-ups
- checks.check_games (hand-worked): ships lost a minute from games of different lengths, by part and stage; the games that reach and pass the mini-boss and area 1's boss, the share of play there and the games cut off; which snapshots are played, the normal games of all before those without looking; a snapshot that was made again is played again; the places of a game's lost ships on the way to its furthest point; the sums, 3 snapshots in order, and without looking only when asked for, 2 videos, the places of 3 lost ships
- checks.check_ground (reference, hand-worked, planted fault): whole games of the made-up game that sets ships back: the pay of every step is what the rule gives for the stored game, nothing is paid on covered ground, a stop never pays more than its best try scored, nor over 100 steps; a ship lost while the stage moves, half-way in the mini-boss, at its end and after it; a better try is paid for what it adds; a ship that comes back in place goes on; a rule without the furthest point is noticed; 6 made-up cases, 1268 steps of whole games, 548 of them on covered ground, 18 stops
- checks.check_learner (reference, planted fault): a minibatch in two halves has the gradient of one piece, and halves normalised by themselves don't; a saved and loaded run goes on bit for bit in both arms; the learning rate and the bonus are the plan's at every iteration, and a change of course begins at its frame; what is only measured changes nothing; the arms' settings are equal per frame of play; on cpu: a minibatch in two halves has the gradient of one piece within 5e-07 of its length; a loaded run goes on as the one that stayed: bit for bit, bit for bit; a change of course begins at its frame; measuring the entropy's and the gradient's parts left the weights as they were, bit for bit
- checks.check_longer (reference, hand-worked, planted fault): every setting equals 2026-12-26-gunhed-color's but the saves, the end and the test games' marks, and a changed one is noticed; the readings on both sides of each mark; the stretches of a made-up log; the copy of the agents, which refuses other frames, a fault, a second copy; 0 changed settings, 11 readings, 4 refused copies
- checks.check_meters (hand-worked): presses, bombs, power-ups and lost ships of a made-up game as counted by hand, by part and by stage; a bomb without its button isn't a bomb used, a new ship's stock isn't a bomb found; the reward pays every clear 10, also after a boss that wasn't killed, and distance and scoring after it; a game of 12 units and one of 58
- checks.check_reading (hand-worked, planted fault): the 20M rule stops random play and lets one good agent go on; every reading on both sides of its marks, the still ship's among them; the return of the training games before a snapshot; hiding, in the test games and in training; a pair is read only at the end, once both agents' games are there; a stop reaches the scheduler, and only the stopped pair ends; levels, power-ups, ships and bombs of a made-up trace as counted by hand; 40 cases of the marks, a stop on its way, a made-up trace
- checks.check_tail (reference): the last rows, and a log cut back to an iteration, against reading the whole file, at every block size, with a torn last line, empty and missing files, rows longer than a block, several rows an iteration and headers without one; a cut log goes on without a gap or a repeat; 1202 cases
- checks.check_truth (reference, hand-worked): the returns against the sum written out; made-up games cut into rollouts anywhere give the score computed on whole games, and that of their steps on covered ground apart; a perfect critic scores 1, one off by a constant scores 1 with that bias, one that says the mean scores 0; an unfinished game counts for nothing; the learner hands over its own rollouts; 35 games in 15 rollouts
- **The start on the PC:** both agents loaded exactly at 40,001,536 frames, with nothing lost, and went on with the next iteration.
- **The pause, with a made-up watcher on the PC's card:** passed. **With the PC's own watcher and a real full screen it hasn't passed:** Zoey put that test off on 2026-12-27. Seen live that day: both runs left the card 2 seconds after the watcher said busy. Never seen live: their return after 5 idle minutes. The run's own records say the same.
- **On real games** (`--stage look`, run after the training on the code of `694b0d31`): 0 differences to `power-habit`'s pay in stored and new Gunbird games, and 0 steps paid on covered ground in Gunhed.
- **Gems:** the 300 games were played again from their stored decisions, and each ended as stored.
- **games.csv against the games' own summaries:** `analysis/reading.py` stops if the counts or the ships lost a minute differ.

## Deviations from the plan

- **The live test of the pause was put off,** and the training began without it. The check before the training got one exception for that, which must name who put it off, when, in which words and what had been seen.
- **The wall clock went past the plan's 360 minutes,** to 7 h 21 min from the pause check at 15:38 to the last count at 22:59. About half an hour of it was another experiment's checks on the PC. The Mac was busy with other work (a load of 36 on its cores), so the four sets of test games took 47, 96, 99 and 24 minutes instead of 12 to 18. That changes when the games end, not how. The supervisor had no objection.
- **Trained on another commit than the branch's.** The training ran at `b129e011`, tagged `gunhed-longer-trained`; its twin on the branch is `cd4ebf2d`. The test games were played on the twin under its name before a rebase, `694b0d31`. They differ in three things: the code of the test games, the checks, and the corrected reading of items (each item's place has a second byte). The trainer reads no items: only the test games and their notes do.
- **The checks on real games ran with this experiment's code only after the training.** Before it, they had run on gunhed-color's code, from which it was copied.
- **The count of lost ships in the corner** was added after the results. `analysis/corner_lost.py` has no check in `src/checks`; a reviewer's rerun gave the same numbers.
- **results.json is marked exploratory,** since the training isn't repeated (plan.md, "Tolerances"). Its `inputs` are those of the commit that trained. `env` lists the Mac's packages, where the test games ran; the PC's come from the same requirements.txt.

## Figures

- none (the live page has the curves)

## Reproduce

```sh
python3 experiments/2026-12-27-gunhed-longer/analysis/reading.py
```

That writes this page and results.json again from the numbers kept beside it, in seconds. The training isn't repeated. The checks are `./run.sh --smoke`, about 8 to 11 minutes on the Mac, and `./run.sh --stage look --data-dir <the harness's data folder> --rom-dir <the ROMs>`, 3 to 5 minutes, with the plan's tolerances: `changed_settings` 0, `gunbird_reward_differences` 0 and `pay_on_covered_ground` 0.

## Notes

- **Training:** 3.2 hours for the pair, one pause of a minute before it began (a try of the buttons) and none while it trained, no fault. Peak on the card 7.9 GB. No downloads.
- **Speed test before it:** 6,967 frames a second for the pair, over only 18 seconds side by side.
