# color-timing - in full colour, does a Gunbird agent that decides every 2 frames beat one that decides every 4?: results

**At 80M frames 4 frames is enough by the plan's marks: in two training runs of each kind, with settings made for 4 frames, the 2-frame agents didn't lose fewer ships.**

Experiment `2026-12-25-color-timing`, trained from 2026-12-25 to 2026-12-26 at research `1ca2665fe2e6` (code id `inputs.src` `5afc5c33a8e7`), exploratory. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json). Written by `analysis/reading.py` from [games.csv](games.csv) and [training.json](training.json).

## Reading at 80M frames

100 full games per agent, on the same 100 seeds. The ranges are 95%, for luck in the games alone.

| Agent | Ships lost a minute | Mean distance | Past stage 1 | Bombs a game | Side figure: farthest point | Side figure: shot level before the boss |
|---|---|---|---|---|---|---|
| 4 frames, seed 1 | 1.44 (1.34 to 1.54) | 2,194 | 27 of 100 | 6.8 | 2,561 | 0.98 |
| 4 frames, seed 2 | 1.38 (1.33 to 1.44) | 2,270 | 13 of 100 | 6.6 | 2,389 | 0.10 |
| 2 frames, seed 1 | 1.39 (1.30 to 1.49) | 2,153 | 20 of 100 | 6.0 | 2,648 | 0.04 |
| 2 frames, seed 2 | 1.43 (1.37 to 1.50) | 2,055 | 4 of 100 | 6.2 | 2,358 | 0.12 |

- **Mean distance** is the mean place at which a game's ships were lost, in frames of scrolling. It isn't how far the game got: that is the farthest point.
- **The two side figures** decide nothing. The shot level goes from 0 to 3; it was added after the games.
- **By the plan's marks: 4 is enough.** The 2-frame agents' mean is 1.00 times the 4-frame agents' (0.94 to 1.06); from 0.90 on, 4 is enough.
- **"2 wins" was far off.** It needed both 2-frame agents at 1.04 or less, and neither behind both 4-frame agents on distance. They are at 1.39 and 1.43, and both are behind on mean distance.
- **What it can't show:** there are two training runs per kind, and luck in training is in none of the ranges. A small difference in either direction could be missed. It says nothing about more than 80M frames.
- **In all of stage 1** the kinds are as close: 1.32 and 1.33 ships lost a minute with 4 frames, 1.34 and 1.41 with 2.
- **By part of stage 1,** ships lost a minute before the boss: 1.08 and 0.29 with 4 frames, 1.18 and 1.16 with 2. At the boss: 1.43 and 1.78 with 4 frames, 1.41 and 1.53 with 2. The two 4-frame agents differ more from each other before the boss than the kinds do.

### What was equal, and what wasn't

- **Equal:** the frames trained, the 100 seeds, the test code, the reward, the look ahead in seconds. Every game ran to its end.
- **Not equal: the settings were made for 4 frames.** Bonus, learning rate and clip come from our earlier runs, which all decided every 4 frames. The 2-frame runs got them unchanged, and the rest converted; nothing was tuned for them.
- **Not equal: sticky buttons swallow more of the 2-frame agents' presses.** They swallow a press that lasts one decision in 6% of cases, against 0.4% with 4 frames (plan.md, "Shot button"). And the 2-frame agents press anew more often: 6.9 and 6.4 times a second in the test games, against 3.4 and 3.4.
- **The randomness of move and shot** differs between agents more than between kinds, from 70M to 80M: 1.99 and 1.80 with 4 frames, 2.28 and 1.78 with 2.
- **So this shows** that 2 frames didn't help with settings made for 4. It doesn't show that 2 frames can't help.

### At equal hours

The 4-frame pair took 6.3 h to 80M frames, the 2-frame pair 12.2 h. At equal hours the partner of 4 frames at 80M is 2 frames at 40M. A side figure: the marks compare at equal frames.

| Agent | Ships lost a minute | Mean distance | Past stage 1 |
|---|---|---|---|
| 4 frames, seed 1, at 80M | 1.44 (1.34 to 1.54) | 2,194 | 27 of 100 |
| 4 frames, seed 2, at 80M | 1.38 (1.33 to 1.44) | 2,270 | 13 of 100 |
| 2 frames, seed 1, at 40M | 1.73 (1.67 to 1.80) | 2,019 | 0 of 100 |
| 2 frames, seed 2, at 40M | 1.62 (1.57 to 1.68) | 1,812 | 0 of 100 |

### With a dead bomb button

The same agents and seeds; only the bomb button is let go before the game gets it. A side figure that no mark uses. It doesn't show how an agent would play that had learned without bombs.

| Agent | Past stage 1: normal / dead button | Ships lost a minute: normal / dead button |
|---|---|---|
| 4 frames, seed 1 | 27 / 5 | 1.44 / 2.44 |
| 4 frames, seed 2 | 13 / 0 | 1.38 / 1.95 |
| 2 frames, seed 1 | 20 / 0 | 1.39 / 2.90 |
| 2 frames, seed 2 | 4 / 1 | 1.43 / 2.14 |

### The mark at 20M frames

Every run was expected at a mean distance of 1,900 or more: 4 frames, seed 1 2,037, 4 frames, seed 2 2,040, 2 frames, seed 1 2,142, 2 frames, seed 2 1,986. All passed.

## Verdicts

| Claim | Verdict | Evidence |
|---|---|---|

No claim is under test.

## Metrics

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| ships_per_min[four-seed1, 20M] | 2.024 | lost ships a minute of play | 100 | [1.974, 2.074] at 0.95 |
| distance[four-seed1, 20M] | 2037 | mean place at which a game's ships were lost, in frames of scrolling | 100 | [2001, 2072] at 0.95 |
| farthest[four-seed1, 20M] | 2323 | mean place at the game's end, in frames of scrolling | 100 |  |
| ships_per_min_stage1[four-seed1, 20M] | 2.024 | lost ships a minute of play | 100 |  |
| presses_per_s[four-seed1, 20M] | 3.172 | new shot presses chosen a second of play | 100 |  |
| past_stage1[four-seed1, 20M] | 0 | games | 100 |  |
| bombs[four-seed1, 20M] | 6.75 | a game | 100 |  |
| ships_per_min_before_the_boss[four-seed1, 20M] | 1.589 | lost ships a minute of play | 100 |  |
| ships_per_min_at_the_boss[four-seed1, 20M] | 2.361 | lost ships a minute of play | 100 |  |
| ships_per_min[four-seed1, 80M] | 1.436 | lost ships a minute of play | 100 | [1.339, 1.543] at 0.95 |
| distance[four-seed1, 80M] | 2194 | mean place at which a game's ships were lost, in frames of scrolling | 100 | [2122, 2267] at 0.95 |
| farthest[four-seed1, 80M] | 2561 | mean place at the game's end, in frames of scrolling | 100 |  |
| ships_per_min_stage1[four-seed1, 80M] | 1.321 | lost ships a minute of play | 100 |  |
| presses_per_s[four-seed1, 80M] | 3.407 | new shot presses chosen a second of play | 100 |  |
| past_stage1[four-seed1, 80M] | 27 | games | 100 |  |
| bombs[four-seed1, 80M] | 6.82 | a game | 100 |  |
| ships_per_min_before_the_boss[four-seed1, 80M] | 1.082 | lost ships a minute of play | 100 |  |
| ships_per_min_at_the_boss[four-seed1, 80M] | 1.433 | lost ships a minute of play | 100 |  |
| ships_per_min[four-seed1, 80M, dead bomb button] | 2.441 | lost ships a minute of play | 100 | [2.198, 2.712] at 0.95 |
| distance[four-seed1, 80M, dead bomb button] | 1406 | mean place at which a game's ships were lost, in frames of scrolling | 100 | [1335, 1474] at 0.95 |
| farthest[four-seed1, 80M, dead bomb button] | 2148 | mean place at the game's end, in frames of scrolling | 100 |  |
| ships_per_min_stage1[four-seed1, 80M, dead bomb button] | 2.411 | lost ships a minute of play | 100 |  |
| presses_per_s[four-seed1, 80M, dead bomb button] | 3.537 | new shot presses chosen a second of play | 100 |  |
| past_stage1[four-seed1, 80M, dead bomb button] | 5 | games | 100 |  |
| bombs[four-seed1, 80M, dead bomb button] | 0 | a game | 100 |  |
| ships_per_min_before_the_boss[four-seed1, 80M, dead bomb button] | 3.308 | lost ships a minute of play | 100 |  |
| ships_per_min_at_the_boss[four-seed1, 80M, dead bomb button] | 1.572 | lost ships a minute of play | 100 |  |
| ships_per_min[four-seed2, 20M] | 1.903 | lost ships a minute of play | 100 | [1.845, 1.966] at 0.95 |
| distance[four-seed2, 20M] | 2040 | mean place at which a game's ships were lost, in frames of scrolling | 100 | [1978, 2099] at 0.95 |
| farthest[four-seed2, 20M] | 2323 | mean place at the game's end, in frames of scrolling | 100 |  |
| ships_per_min_stage1[four-seed2, 20M] | 1.903 | lost ships a minute of play | 100 |  |
| presses_per_s[four-seed2, 20M] | 3.065 | new shot presses chosen a second of play | 100 |  |
| past_stage1[four-seed2, 20M] | 0 | games | 100 |  |
| bombs[four-seed2, 20M] | 6.7 | a game | 100 |  |
| ships_per_min_before_the_boss[four-seed2, 20M] | 0.9101 | lost ships a minute of play | 100 |  |
| ships_per_min_at_the_boss[four-seed2, 20M] | 2.596 | lost ships a minute of play | 100 |  |
| ships_per_min[four-seed2, 80M] | 1.381 | lost ships a minute of play | 100 | [1.327, 1.44] at 0.95 |
| distance[four-seed2, 80M] | 2270 | mean place at which a game's ships were lost, in frames of scrolling | 100 | [2231, 2306] at 0.95 |
| farthest[four-seed2, 80M] | 2389 | mean place at the game's end, in frames of scrolling | 100 |  |
| ships_per_min_stage1[four-seed2, 80M] | 1.332 | lost ships a minute of play | 100 |  |
| presses_per_s[four-seed2, 80M] | 3.382 | new shot presses chosen a second of play | 100 |  |
| past_stage1[four-seed2, 80M] | 13 | games | 100 |  |
| bombs[four-seed2, 80M] | 6.57 | a game | 100 |  |
| ships_per_min_before_the_boss[four-seed2, 80M] | 0.2932 | lost ships a minute of play | 100 |  |
| ships_per_min_at_the_boss[four-seed2, 80M] | 1.779 | lost ships a minute of play | 100 |  |
| ships_per_min[four-seed2, 80M, dead bomb button] | 1.946 | lost ships a minute of play | 100 | [1.865, 2.033] at 0.95 |
| distance[four-seed2, 80M, dead bomb button] | 1981 | mean place at which a game's ships were lost, in frames of scrolling | 100 | [1917, 2042] at 0.95 |
| farthest[four-seed2, 80M, dead bomb button] | 2323 | mean place at the game's end, in frames of scrolling | 100 |  |
| ships_per_min_stage1[four-seed2, 80M, dead bomb button] | 1.946 | lost ships a minute of play | 100 |  |
| presses_per_s[four-seed2, 80M, dead bomb button] | 3.464 | new shot presses chosen a second of play | 100 |  |
| past_stage1[four-seed2, 80M, dead bomb button] | 0 | games | 100 |  |
| bombs[four-seed2, 80M, dead bomb button] | 0 | a game | 100 |  |
| ships_per_min_before_the_boss[four-seed2, 80M, dead bomb button] | 1.126 | lost ships a minute of play | 100 |  |
| ships_per_min_at_the_boss[four-seed2, 80M, dead bomb button] | 2.54 | lost ships a minute of play | 100 |  |
| ships_per_min[two-seed1, 20M] | 1.802 | lost ships a minute of play | 100 | [1.745, 1.862] at 0.95 |
| distance[two-seed1, 20M] | 2142 | mean place at which a game's ships were lost, in frames of scrolling | 100 | [2095, 2187] at 0.95 |
| farthest[two-seed1, 20M] | 2323 | mean place at the game's end, in frames of scrolling | 100 |  |
| ships_per_min_stage1[two-seed1, 20M] | 1.802 | lost ships a minute of play | 100 |  |
| presses_per_s[two-seed1, 20M] | 6.891 | new shot presses chosen a second of play | 100 |  |
| past_stage1[two-seed1, 20M] | 0 | games | 100 |  |
| bombs[two-seed1, 20M] | 6.04 | a game | 100 |  |
| ships_per_min_before_the_boss[two-seed1, 20M] | 0.8177 | lost ships a minute of play | 100 |  |
| ships_per_min_at_the_boss[two-seed1, 20M] | 2.429 | lost ships a minute of play | 100 |  |
| ships_per_min[two-seed1, 40M] | 1.731 | lost ships a minute of play | 100 | [1.67, 1.796] at 0.95 |
| distance[two-seed1, 40M] | 2019 | mean place at which a game's ships were lost, in frames of scrolling | 100 | [1969, 2064] at 0.95 |
| farthest[two-seed1, 40M] | 2323 | mean place at the game's end, in frames of scrolling | 100 |  |
| ships_per_min_stage1[two-seed1, 40M] | 1.731 | lost ships a minute of play | 100 |  |
| presses_per_s[two-seed1, 40M] | 6.451 | new shot presses chosen a second of play | 100 |  |
| past_stage1[two-seed1, 40M] | 0 | games | 100 |  |
| bombs[two-seed1, 40M] | 6.24 | a game | 100 |  |
| ships_per_min_before_the_boss[two-seed1, 40M] | 1.358 | lost ships a minute of play | 100 |  |
| ships_per_min_at_the_boss[two-seed1, 40M] | 1.954 | lost ships a minute of play | 100 |  |
| ships_per_min[two-seed1, 80M] | 1.386 | lost ships a minute of play | 100 | [1.298, 1.486] at 0.95 |
| distance[two-seed1, 80M] | 2153 | mean place at which a game's ships were lost, in frames of scrolling | 100 | [2055, 2259] at 0.95 |
| farthest[two-seed1, 80M] | 2648 | mean place at the game's end, in frames of scrolling | 100 |  |
| ships_per_min_stage1[two-seed1, 80M] | 1.339 | lost ships a minute of play | 100 |  |
| presses_per_s[two-seed1, 80M] | 6.89 | new shot presses chosen a second of play | 100 |  |
| past_stage1[two-seed1, 80M] | 20 | games | 100 |  |
| bombs[two-seed1, 80M] | 6.04 | a game | 100 |  |
| ships_per_min_before_the_boss[two-seed1, 80M] | 1.178 | lost ships a minute of play | 100 |  |
| ships_per_min_at_the_boss[two-seed1, 80M] | 1.412 | lost ships a minute of play | 100 |  |
| ships_per_min[two-seed1, 80M, dead bomb button] | 2.901 | lost ships a minute of play | 100 | [2.663, 3.188] at 0.95 |
| distance[two-seed1, 80M, dead bomb button] | 1417 | mean place at which a game's ships were lost, in frames of scrolling | 100 | [1338, 1495] at 0.95 |
| farthest[two-seed1, 80M, dead bomb button] | 2092 | mean place at the game's end, in frames of scrolling | 100 |  |
| ships_per_min_stage1[two-seed1, 80M, dead bomb button] | 2.901 | lost ships a minute of play | 100 |  |
| presses_per_s[two-seed1, 80M, dead bomb button] | 6.982 | new shot presses chosen a second of play | 100 |  |
| past_stage1[two-seed1, 80M, dead bomb button] | 0 | games | 100 |  |
| bombs[two-seed1, 80M, dead bomb button] | 0 | a game | 100 |  |
| ships_per_min_before_the_boss[two-seed1, 80M, dead bomb button] | 3.36 | lost ships a minute of play | 100 |  |
| ships_per_min_at_the_boss[two-seed1, 80M, dead bomb button] | 2.307 | lost ships a minute of play | 100 |  |
| ships_per_min[two-seed2, 20M] | 2.066 | lost ships a minute of play | 100 | [2.017, 2.12] at 0.95 |
| distance[two-seed2, 20M] | 1986 | mean place at which a game's ships were lost, in frames of scrolling | 100 | [1928, 2040] at 0.95 |
| farthest[two-seed2, 20M] | 2323 | mean place at the game's end, in frames of scrolling | 100 |  |
| ships_per_min_stage1[two-seed2, 20M] | 2.066 | lost ships a minute of play | 100 |  |
| presses_per_s[two-seed2, 20M] | 6.798 | new shot presses chosen a second of play | 100 |  |
| past_stage1[two-seed2, 20M] | 0 | games | 100 |  |
| bombs[two-seed2, 20M] | 6.37 | a game | 100 |  |
| ships_per_min_before_the_boss[two-seed2, 20M] | 1.45 | lost ships a minute of play | 100 |  |
| ships_per_min_at_the_boss[two-seed2, 20M] | 2.562 | lost ships a minute of play | 100 |  |
| ships_per_min[two-seed2, 40M] | 1.624 | lost ships a minute of play | 100 | [1.574, 1.677] at 0.95 |
| distance[two-seed2, 40M] | 1812 | mean place at which a game's ships were lost, in frames of scrolling | 100 | [1765, 1862] at 0.95 |
| farthest[two-seed2, 40M] | 2323 | mean place at the game's end, in frames of scrolling | 100 |  |
| ships_per_min_stage1[two-seed2, 40M] | 1.624 | lost ships a minute of play | 100 |  |
| presses_per_s[two-seed2, 40M] | 6.457 | new shot presses chosen a second of play | 100 |  |
| past_stage1[two-seed2, 40M] | 0 | games | 100 |  |
| bombs[two-seed2, 40M] | 6.27 | a game | 100 |  |
| ships_per_min_before_the_boss[two-seed2, 40M] | 1.713 | lost ships a minute of play | 100 |  |
| ships_per_min_at_the_boss[two-seed2, 40M] | 1.576 | lost ships a minute of play | 100 |  |
| ships_per_min[two-seed2, 80M] | 1.43 | lost ships a minute of play | 100 | [1.368, 1.496] at 0.95 |
| distance[two-seed2, 80M] | 2055 | mean place at which a game's ships were lost, in frames of scrolling | 100 | [1994, 2117] at 0.95 |
| farthest[two-seed2, 80M] | 2358 | mean place at the game's end, in frames of scrolling | 100 |  |
| ships_per_min_stage1[two-seed2, 80M] | 1.413 | lost ships a minute of play | 100 |  |
| presses_per_s[two-seed2, 80M] | 6.38 | new shot presses chosen a second of play | 100 |  |
| past_stage1[two-seed2, 80M] | 4 | games | 100 |  |
| bombs[two-seed2, 80M] | 6.25 | a game | 100 |  |
| ships_per_min_before_the_boss[two-seed2, 80M] | 1.157 | lost ships a minute of play | 100 |  |
| ships_per_min_at_the_boss[two-seed2, 80M] | 1.528 | lost ships a minute of play | 100 |  |
| ships_per_min[two-seed2, 80M, dead bomb button] | 2.143 | lost ships a minute of play | 100 | [2.021, 2.279] at 0.95 |
| distance[two-seed2, 80M, dead bomb button] | 1755 | mean place at which a game's ships were lost, in frames of scrolling | 100 | [1671, 1836] at 0.95 |
| farthest[two-seed2, 80M, dead bomb button] | 2261 | mean place at the game's end, in frames of scrolling | 100 |  |
| ships_per_min_stage1[two-seed2, 80M, dead bomb button] | 2.138 | lost ships a minute of play | 100 |  |
| presses_per_s[two-seed2, 80M, dead bomb button] | 6.744 | new shot presses chosen a second of play | 100 |  |
| past_stage1[two-seed2, 80M, dead bomb button] | 1 | games | 100 |  |
| bombs[two-seed2, 80M, dead bomb button] | 0 | a game | 100 |  |
| ships_per_min_before_the_boss[two-seed2, 80M, dead bomb button] | 2.003 | lost ships a minute of play | 100 |  |
| ships_per_min_at_the_boss[two-seed2, 80M, dead bomb button] | 2.249 | lost ships a minute of play | 100 |  |
| ships_ratio_2_to_4 | 0.9999 | the 2-frame runs' mean over the 4-frame runs' | 400 | [0.9441, 1.059] at 0.95 |
| shot_level_before_the_boss[four-seed1, 80M] | 0.979 | 0 to 3, mean over the time in play | 100 |  |
| shot_level_at_the_boss_entrance[four-seed1, 80M] | 1.11 | 0 to 3 | 100 |  |
| shot_level_before_the_boss[four-seed2, 80M] | 0.099 | 0 to 3, mean over the time in play | 100 |  |
| shot_level_at_the_boss_entrance[four-seed2, 80M] | 0.17 | 0 to 3 | 100 |  |
| shot_level_before_the_boss[two-seed1, 80M] | 0.038 | 0 to 3, mean over the time in play | 100 |  |
| shot_level_at_the_boss_entrance[two-seed1, 80M] | 0.12 | 0 to 3 | 100 |  |
| shot_level_before_the_boss[two-seed2, 80M] | 0.125 | 0 to 3, mean over the time in play | 100 |  |
| shot_level_at_the_boss_entrance[two-seed2, 80M] | 0.43 | 0 to 3 | 100 |  |
| hours_to_80M[four-seed1] | 6.29 | h, two runs side by side | 1 |  |
| entropy_move_shot_70_to_80M[four-seed1] | 1.99 | nats | 1 |  |
| hours_to_80M[four-seed2] | 6.29 | h, two runs side by side | 1 |  |
| entropy_move_shot_70_to_80M[four-seed2] | 1.8 | nats | 1 |  |
| hours_to_80M[two-seed1] | 12.25 | h, two runs side by side | 1 |  |
| entropy_move_shot_70_to_80M[two-seed1] | 2.28 | nats | 1 |  |
| hours_to_80M[two-seed2] | 12.25 | h, two runs side by side | 1 |  |
| entropy_move_shot_70_to_80M[two-seed2] | 1.778 | nats | 1 |  |

## Checks

- checks.check_arms (reference, planted fault): the same buttons through both arms give the same memory, pictures, pay and counts after every 4 frames of whole made-up games; another button in one arm is noticed; the trainer's stack holds the pictures of now and 2, 4 and 6 frames ago, oldest first, and a game's first picture fills it; a last ship lost inside 4 frames still gets all 4 played and counted, in both arms; 24 games and 2488 comparisons without a difference; 183 stacks picture by picture; 17 of 40 games lost inside 4 frames
- checks.check_course (hand-worked): the learning rate at the start, half way, at 80M frames and long after; a bonus that falls by the same factor every frame, a second change inside the first; what a pause's command refuses; whose turn it is, from the start to runs without an end; 15 values, 10 refusals and 6 line-ups
- checks.check_games (hand-worked): ships lost a minute from games of different lengths, by part and stage; which snapshots are played; '2 wins', '4 is enough' and 'not settled' on each side of their limits, and the second reading at 160M frames; 7 cases of the marks
- checks.check_learner (reference, planted fault): a minibatch in two halves has the gradient of one piece, and halves normalised by themselves don't; a saved and loaded run goes on bit for bit in both arms; the learning rate and the bonus are the plan's at every iteration, and a change of course begins at its frame; what is only measured changes nothing; the arms' settings are equal per frame of play; on cpu: a minibatch in two halves has the gradient of one piece within 5e-07 of its length; a loaded run goes on as the one that stayed: bit for bit, bit for bit, bit for bit, bit for bit; a change of course begins at its frame; measuring the entropy's and the gradient's parts left the weights as they were, bit for bit
- checks.check_meters (hand-worked): presses, bombs, power-ups and lost ships of a made-up game as counted by hand, by part and by stage; a bomb without its button isn't a bomb used, a new ship's stock isn't a bomb found; the reward pays every clear 10, also after a boss that wasn't killed, and distance and scoring after it; a game of 29 units and one of 58
- checks.check_tail (reference): the last rows, and a log cut back to an iteration, against reading the whole file, at every block size, with a torn last line, empty and missing files, rows longer than a block, several rows an iteration and headers without one; a cut log goes on without a gap or a repeat; 1202 cases
- checks.check_truth (reference, hand-worked): the returns against the sum written out; made-up games cut into rollouts anywhere give the score computed on whole games, late and full ones apart; a perfect critic scores 1, one off by a constant scores 1 with that bias, one that says the mean scores 0; an unfinished game counts for nothing; the learner hands over its own rollouts; 35 games in 15 rollouts

## Deviations from the plan

- **The 2-frame runs were stopped at 84M frames.** The plan lets them go on until Zoey picks. They picked 4 frames on 2026-12-26, about 40 minutes after the pair had passed 80M. Both runs are saved and can go on. Nothing after 80M counts here.
- **Games with a dead bomb button** were added after the training had started (plan.md, "Added after the start").
- **The test games ran with later code than the training:** research `a01e21ef`, against `1ca2665f` for the training. In `src/` only the files of the test games and the smoke differ, and all test games ran with the same code.
- **The shot level** isn't in the plan's list. It comes from replaying the stored games with a tracing script outside the repo, so this page can't be made anew from the runs' code alone.

## Figures

- none

## Reproduce

```sh
python3 experiments/2026-12-25-color-timing/analysis/reading.py
```

That writes this page and results.json again from the stored games, in seconds. The training isn't repeated (plan.md, "Tolerances"). The checks on real frames are: `./run.sh --stage look --data-dir <the harness's data folder> --rom-dir <the ROMs>`, about 2.5 minutes, with `same_game_differences` 0 and `blink_misses` 0.

## Notes

- **What follows:** Zoey goes on with 4 frames. Deciding faster may matter more for an agent that dodges better than these do; that is untested.
- The wall clock is the whole training job, both pairs and the 4M frames after the 2-frame runs' 80M included.
