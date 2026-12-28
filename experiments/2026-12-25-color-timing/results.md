# color-timing - in full colour, does a Gunbird agent that decides every 2 frames beat one that decides every 4?: results

**At 80M frames 4 frames is enough by the plan's marks: in two training runs of each kind, with settings made for 4 frames, the 2-frame agents didn't lose fewer ships.**

Experiment `2026-12-25-color-timing`, trained from 2026-12-25 to 2026-12-26 at research `1ca2665fe2e6` (code id `inputs.src` `5afc5c33a8e7`), exploratory. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json). Written by `analysis/reading.py` from [games.csv](games.csv), [training.json](training.json) and [added.json](added.json).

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

## Added later: dodging and clearing the screen

Measured from the same stored games after the reading, and used by no mark. A threat is a bullet that would hit within about half a second if the ship stood still. In brackets: the share if every threat whose end can't be told had hit, and if none had. Definitions and limits: [analysis/dodge/README.md](analysis/dodge/README.md).

| Player | Frames | Dodged at the boss, 30 to 60 s in | After 60 s | Enemies shot down before the boss |
|---|---|---|---|---|
| 4 frames, seed 1 | 20M | 79% (62% to 84%) | 68% (42% to 80%) | 65% |
| 4 frames, seed 1 | 40M | 93% (87% to 94%) | 82% (64% to 86%) | 65% |
| 4 frames, seed 1 | 80M | 90% (79% to 91%) | 94% (88% to 95%) | 66% |
| 4 frames, seed 2 | 20M | 78% (56% to 85%) | 66% (46% to 76%) | 53% |
| 4 frames, seed 2 | 40M | 94% (88% to 95%) | 76% (52% to 83%) | 58% |
| 4 frames, seed 2 | 80M | 95% (87% to 95%) | 81% (63% to 86%) | 60% |
| 2 frames, seed 1 | 20M | 83% (62% to 87%) | 72% (53% to 79%) | 45% |
| 2 frames, seed 1 | 40M | 89% (78% to 90%) | 82% (65% to 86%) | 49% |
| 2 frames, seed 1 | 80M | 92% (83% to 93%) | 91% (80% to 92%) | 49% |
| 2 frames, seed 2 | 20M | 72% (48% to 82%) | 67% (48% to 76%) | 52% |
| 2 frames, seed 2 | 40M | 96% (92% to 96%) | 77% (58% to 83%) | 54% |
| 2 frames, seed 2 | 80M | 96% (92% to 96%) | 87% (73% to 89%) | 56% |
| Zoey, 16 recordings |  | 97% (96% to 97%) | 96% (91% to 96%) | 79% |
| random play |  | 63% (43% to 74%) | too few games | 37% |

- **The window of 30 to 60 s was chosen after seeing the numbers.** From 15 to 30 s these agents dodge 88% to 94% already at 20M frames, and Zoey 95%.
- **30 to 60 s in:** from 20M to 40M frames the share rises whatever became of the unclear threats in 3 of 4 (4 frames, seed 1; 4 frames, seed 2; 2 frames, seed 2), from 40M to 80M in 0 of 4.
- **After 60 s,** three of the four agents improve from 40M to 80M by 9 to 12 points, the fourth (4 frames, seed 2) by 6. The rise holds whatever became of the unclear threats in 1 of 4 (4 frames, seed 1). Only games that last so long count, and they are other games at each mark.
- **These counts** allow for the unclear threats only; luck in the games is not included.
- **Not a fair race with Zoey:** they bring a mean shot level of 2.4 to the boss, the agents at 80M 0.1 to 1.1.
- **Random play** has only 32 threats in that window.
- **Ships lost** in the agents' 1,200 games: 3,059 to a threat, 327 to a bullet at the edge of being one, 99 flown into a harmless bullet, 114 unclear.

## Added later: how sure the agents are where they've rarely been

The entropy of move and shot at 80M frames; lower is surer, and 2.89 is pure chance. The reading, fixed before the numbers: the idea has a case if the agents are at least as sure in stage 2 as in stage 1, although they've been there far less. It has little if they're clearly less sure there. Details: [analysis/certainty/README.md](analysis/certainty/README.md).

| Agent | Stage 1, before the boss | Stage 1, at the boss | Stage 2, before its boss | Stage 2 less stage 1, same games | Games in stage 2 | Trained in stage 2 | Ships lost a minute in stage 2 |
|---|---|---|---|---|---|---|---|
| 4 frames, seed 1 | 2.24 | 2.07 | 0.59 | -1.33 (-1.50 to -1.21) | 27 | 92 of 22,417 min | 5.6 (33 ships) |
| 4 frames, seed 2 | 1.96 | 1.95 | 1.94 | +0.12 (+0.08 to +0.16) | 13 | 30 of 22,430 min | 8.6 (13 ships) |
| 2 frames, seed 1 | 2.55 | 2.33 | 0.94 | -1.26 (-1.45 to -1.11) | 20 | 141 of 22,388 min | 2.6 (23 ships) |
| 2 frames, seed 2 | 2.09 | 1.69 | 2.05 | +0.40 (+0.24 to +0.46) | 4 | 11 of 22,451 min | 5.9 (5 ships) |

- **What the fixed reading gives:** at least as sure in 2 of the 4 agents (4 frames, seed 1 and 2 frames, seed 1), clearly less sure in the other 2. The last two are about as sure as on the way through stage 1, and less sure than at its boss.
- **This doesn't show that agents are sure where they've rarely been.** The two sure ones are the two that practised there the most: 92 and 141 minutes in training, the other two 30 and 11.
- **And they are surest where every visit begins:** entropy 0.34 and 0.14 in the first 10 seconds of stage 2, 0.92 and 1.13 from 10 to 20 s, 1.21 and 1.60 from 20 to 40 s. Being sure of an opening they have practised fits these numbers at least as well. Four agents can't decide between the two.
- **What remains:** later in stage 2 the two are still surer than in stage 1, and even 141 of 22,388 minutes is little practice. Few games get that far.
- **No sign of harm, but weak evidence:** the two sure agents lose fewer ships a minute in stage 2 than the other two, who lost only 13 and 5 ships there.
- **The critic's error** in stage 2 is 2.7 to 6.4 times that on the way through stage 1, but only 1.3 to 1.6 times that at its boss in three of the four agents, and 3.2 times in the fourth (4 games).
- **Limits:** one agent per row, and 4 to 27 games in stage 2. The two stages are compared within the games that got there. The columns for stage 1 are over all games; those that get past the boss are surer at it than the rest.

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
| dodged_15_to_30_s_at_the_boss[four-seed1, 20M] | 0.9417 | share of the threats whose end is clear | 343 | [0.9149, 0.9655] at 0.95 |
| dodged_30_to_60_s_at_the_boss[four-seed1, 20M] | 0.7943 | share of the threats whose end is clear | 627 | [0.7563, 0.8246] at 0.95 |
| dodged_after_60_s_at_the_boss[four-seed1, 20M] | 0.6757 | share of the threats whose end is clear | 37 | [0.423, 0.829] at 0.95 |
| shot_down_before_the_boss[four-seed1, 20M] | 0.6468 | share of the enemies shot down before they leave | 4066 | [0.6203, 0.6731] at 0.95 |
| dodged_15_to_30_s_at_the_boss[four-seed2, 20M] | 0.9277 | share of the threats whose end is clear | 249 | [0.8925, 0.9577] at 0.95 |
| dodged_30_to_60_s_at_the_boss[four-seed2, 20M] | 0.7825 | share of the threats whose end is clear | 561 | [0.7407, 0.8176] at 0.95 |
| dodged_after_60_s_at_the_boss[four-seed2, 20M] | 0.661 | share of the threats whose end is clear | 118 | [0.5532, 0.7394] at 0.95 |
| shot_down_before_the_boss[four-seed2, 20M] | 0.5289 | share of the enemies shot down before they leave | 4434 | [0.5067, 0.5521] at 0.95 |
| dodged_15_to_30_s_at_the_boss[two-seed1, 20M] | 0.9218 | share of the threats whose end is clear | 358 | [0.8895, 0.9499] at 0.95 |
| dodged_30_to_60_s_at_the_boss[two-seed1, 20M] | 0.8303 | share of the threats whose end is clear | 778 | [0.8051, 0.8524] at 0.95 |
| dodged_after_60_s_at_the_boss[two-seed1, 20M] | 0.7176 | share of the threats whose end is clear | 216 | [0.6387, 0.7729] at 0.95 |
| shot_down_before_the_boss[two-seed1, 20M] | 0.4495 | share of the enemies shot down before they leave | 4534 | [0.432, 0.4653] at 0.95 |
| dodged_15_to_30_s_at_the_boss[two-seed2, 20M] | 0.8843 | share of the threats whose end is clear | 216 | [0.8358, 0.9252] at 0.95 |
| dodged_30_to_60_s_at_the_boss[two-seed2, 20M] | 0.7246 | share of the threats whose end is clear | 501 | [0.6845, 0.7563] at 0.95 |
| dodged_after_60_s_at_the_boss[two-seed2, 20M] | 0.6667 | share of the threats whose end is clear | 33 | [0.2777, 0.7931] at 0.95 |
| shot_down_before_the_boss[two-seed2, 20M] | 0.519 | share of the enemies shot down before they leave | 4245 | [0.4993, 0.5383] at 0.95 |
| dodged_15_to_30_s_at_the_boss[four-seed1, 40M] | 0.9749 | share of the threats whose end is clear | 399 | [0.9591, 0.9877] at 0.95 |
| dodged_30_to_60_s_at_the_boss[four-seed1, 40M] | 0.9332 | share of the threats whose end is clear | 838 | [0.9133, 0.9496] at 0.95 |
| dodged_after_60_s_at_the_boss[four-seed1, 40M] | 0.824 | share of the threats whose end is clear | 551 | [0.7985, 0.8458] at 0.95 |
| shot_down_before_the_boss[four-seed1, 40M] | 0.6513 | share of the enemies shot down before they leave | 4198 | [0.6272, 0.6753] at 0.95 |
| dodged_15_to_30_s_at_the_boss[four-seed2, 40M] | 0.9375 | share of the threats whose end is clear | 144 | [0.8986, 0.9726] at 0.95 |
| dodged_30_to_60_s_at_the_boss[four-seed2, 40M] | 0.9429 | share of the threats whose end is clear | 998 | [0.9278, 0.9563] at 0.95 |
| dodged_after_60_s_at_the_boss[four-seed2, 40M] | 0.7567 | share of the threats whose end is clear | 637 | [0.7247, 0.7841] at 0.95 |
| shot_down_before_the_boss[four-seed2, 40M] | 0.5779 | share of the enemies shot down before they leave | 4750 | [0.5617, 0.5937] at 0.95 |
| dodged_15_to_30_s_at_the_boss[two-seed1, 40M] | 0.9702 | share of the threats whose end is clear | 336 | [0.9486, 0.9881] at 0.95 |
| dodged_30_to_60_s_at_the_boss[two-seed1, 40M] | 0.8871 | share of the threats whose end is clear | 788 | [0.8612, 0.908] at 0.95 |
| dodged_after_60_s_at_the_boss[two-seed1, 40M] | 0.8174 | share of the threats whose end is clear | 438 | [0.7786, 0.8492] at 0.95 |
| shot_down_before_the_boss[two-seed1, 40M] | 0.4939 | share of the enemies shot down before they leave | 4205 | [0.4722, 0.5142] at 0.95 |
| dodged_15_to_30_s_at_the_boss[two-seed2, 40M] | 0.9625 | share of the threats whose end is clear | 267 | [0.9387, 0.9829] at 0.95 |
| dodged_30_to_60_s_at_the_boss[two-seed2, 40M] | 0.9571 | share of the threats whose end is clear | 536 | [0.9375, 0.9738] at 0.95 |
| dodged_after_60_s_at_the_boss[two-seed2, 40M] | 0.7747 | share of the threats whose end is clear | 546 | [0.7367, 0.8042] at 0.95 |
| shot_down_before_the_boss[two-seed2, 40M] | 0.5355 | share of the enemies shot down before they leave | 4237 | [0.5178, 0.5512] at 0.95 |
| dodged_15_to_30_s_at_the_boss[four-seed1, 80M] | 0.9241 | share of the threats whose end is clear | 382 | [0.8978, 0.9487] at 0.95 |
| dodged_30_to_60_s_at_the_boss[four-seed1, 80M] | 0.8957 | share of the threats whose end is clear | 719 | [0.8704, 0.9168] at 0.95 |
| dodged_after_60_s_at_the_boss[four-seed1, 80M] | 0.9413 | share of the threats whose end is clear | 886 | [0.9251, 0.9548] at 0.95 |
| shot_down_before_the_boss[four-seed1, 80M] | 0.6635 | share of the enemies shot down before they leave | 4377 | [0.6363, 0.6901] at 0.95 |
| dodged_15_to_30_s_at_the_boss[four-seed2, 80M] | 0.9511 | share of the threats whose end is clear | 307 | [0.9233, 0.9745] at 0.95 |
| dodged_30_to_60_s_at_the_boss[four-seed2, 80M] | 0.9487 | share of the threats whose end is clear | 1267 | [0.9344, 0.9604] at 0.95 |
| dodged_after_60_s_at_the_boss[four-seed2, 80M] | 0.8143 | share of the threats whose end is clear | 754 | [0.7877, 0.8362] at 0.95 |
| shot_down_before_the_boss[four-seed2, 80M] | 0.5976 | share of the enemies shot down before they leave | 4898 | [0.5845, 0.6114] at 0.95 |
| dodged_15_to_30_s_at_the_boss[two-seed1, 80M] | 0.9503 | share of the threats whose end is clear | 382 | [0.9254, 0.9724] at 0.95 |
| dodged_30_to_60_s_at_the_boss[two-seed1, 80M] | 0.9239 | share of the threats whose end is clear | 841 | [0.9, 0.9433] at 0.95 |
| dodged_after_60_s_at_the_boss[two-seed1, 80M] | 0.9128 | share of the threats whose end is clear | 1044 | [0.8953, 0.9279] at 0.95 |
| shot_down_before_the_boss[two-seed1, 80M] | 0.4908 | share of the enemies shot down before they leave | 4531 | [0.4775, 0.5043] at 0.95 |
| dodged_15_to_30_s_at_the_boss[two-seed2, 80M] | 0.9453 | share of the threats whose end is clear | 256 | [0.917, 0.9705] at 0.95 |
| dodged_30_to_60_s_at_the_boss[two-seed2, 80M] | 0.9594 | share of the threats whose end is clear | 665 | [0.9426, 0.974] at 0.95 |
| dodged_after_60_s_at_the_boss[two-seed2, 80M] | 0.8695 | share of the threats whose end is clear | 1088 | [0.8488, 0.8881] at 0.95 |
| shot_down_before_the_boss[two-seed2, 80M] | 0.5641 | share of the enemies shot down before they leave | 4524 | [0.5488, 0.5798] at 0.95 |
| dodged_15_to_30_s_at_the_boss[Zoey] | 0.95 | share of the threats whose end is clear | 100 | [0.8953, 0.9832] at 0.95 |
| dodged_30_to_60_s_at_the_boss[Zoey] | 0.9728 | share of the threats whose end is clear | 184 | [0.9461, 0.9946] at 0.95 |
| dodged_after_60_s_at_the_boss[Zoey] | 0.9609 | share of the threats whose end is clear | 256 | [0.9286, 0.9854] at 0.95 |
| shot_down_before_the_boss[Zoey] | 0.7854 | share of the enemies shot down before they leave | 932 | [0.7532, 0.8169] at 0.95 |
| dodged_15_to_30_s_at_the_boss[random play] | 0.4938 | share of the threats whose end is clear | 160 | [0.391, 0.5904] at 0.95 |
| dodged_30_to_60_s_at_the_boss[random play] | 0.625 | share of the threats whose end is clear | 32 | [0.4443, 0.7419] at 0.95 |
| shot_down_before_the_boss[random play] | 0.3701 | share of the enemies shot down before they leave | 3502 | [0.3509, 0.3897] at 0.95 |
| entropy_move_shot[four-seed1, 80M, stage 1 before the boss] | 2.244 | nats; n is games | 40 | [2.235, 2.255] at 0.95 |
| entropy_move_shot[four-seed1, 80M, stage 1 boss] | 2.073 | nats; n is games | 40 | [1.998, 2.167] at 0.95 |
| entropy_move_shot[four-seed1, 80M, stage 2 before the boss] | 0.585 | nats; n is games | 27 | [0.409, 0.715] at 0.95 |
| entropy_move_shot[four-seed2, 80M, stage 1 before the boss] | 1.964 | nats; n is games | 45 | [1.955, 1.973] at 0.95 |
| entropy_move_shot[four-seed2, 80M, stage 1 boss] | 1.951 | nats; n is games | 45 | [1.91, 1.994] at 0.95 |
| entropy_move_shot[four-seed2, 80M, stage 2 before the boss] | 1.943 | nats; n is games | 13 | [1.906, 1.984] at 0.95 |
| entropy_move_shot[two-seed1, 80M, stage 1 before the boss] | 2.554 | nats; n is games | 45 | [2.543, 2.564] at 0.95 |
| entropy_move_shot[two-seed1, 80M, stage 1 boss] | 2.329 | nats; n is games | 43 | [2.27, 2.39] at 0.95 |
| entropy_move_shot[two-seed1, 80M, stage 2 before the boss] | 0.94 | nats; n is games | 20 | [0.753, 1.088] at 0.95 |
| entropy_move_shot[two-seed2, 80M, stage 1 before the boss] | 2.093 | nats; n is games | 45 | [2.078, 2.108] at 0.95 |
| entropy_move_shot[two-seed2, 80M, stage 1 boss] | 1.689 | nats; n is games | 45 | [1.657, 1.725] at 0.95 |
| entropy_move_shot[two-seed2, 80M, stage 2 before the boss] | 2.054 | nats; n is games | 4 | [1.876, 2.142] at 0.95 |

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
- **Dodging, clearing the screen and certainty by place** aren't in the plan. They were added after the reading, from the stored games and snapshots, and no mark uses them.

## Figures

- none

## Reproduce

```sh
python3 experiments/2026-12-25-color-timing/analysis/reading.py
```

That writes this page and results.json again from the numbers kept beside it, in seconds. The training isn't repeated (plan.md, "Tolerances"). The checks on real frames are: `./run.sh --stage look --data-dir <the harness's data folder> --rom-dir <the ROMs>`, about 2.5 minutes, with `same_game_differences` 0 and `blink_misses` 0.

## Notes

- **What follows:** Zoey goes on with 4 frames. Deciding faster may matter more for an agent that dodges better than these do; that is untested.
- The wall clock is the whole training job, both pairs and the 4M frames after the 2-frame runs' 80M included.
