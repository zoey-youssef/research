# second-game - does an agent that knows one shooter learn the other in fewer frames?: results

**Unclear in both directions. Neither pair is far enough from the agents that learned from nothing to say that the start helps or hurts, and in the training logs both are level with them by 20M frames.** Two agents a side show only large effects.

Ships lost a minute in the training logs, from 8M to 10M frames. Lower is better.

| Learns | Began with the other game, agents 1 and 2 | From nothing | Helps: both at most | Hurts: both at least | Reading |
|---|---|---|---|---|---|
| Gunbird | **2.31, 2.34** | 2.44, 2.62 | 2.15 | 2.91 | **Unclear** |
| Gunhed | **1.66, 1.52** | 1.47, 1.58 | 1.30 | 1.75 | **Unclear** |

- **Gunbird:** at 8M to 10M both new agents lost fewer ships than both old ones, 8% on average. In the logs of 18M to 20M they were level, and in the test games at 20M both were a little behind (2.07 and 2.06 against 2.02 and 1.90).
- **Gunhed:** at 8M to 10M the new agents lost 4% more on average, one of them more than both old ones. In the test games at 10M both lost more than both old ones, 10% on average (1.77 and 1.54 against 1.52 and 1.48), and as much with the shot held for all. In the logs of 18M to 20M they were level. In the test games at 20M their return and score were higher (return 39.3 and 36.3 against 30.3 and 29.7), at 10M one's return was the lowest of the four.
- **Luck alone** puts both new agents ahead of both old ones in 1 of 6 runs, and behind both in another 1 of 6, for each game and each number looked at. Here are two games and several numbers.

Experiment `2026-12-28-second-game`, two agents a pair (seeds 1 and 2), 20M frames each, trained on 2026-12-28 at research `408c15a0`, exploratory. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json). Written by [analysis/reading.py](analysis/reading.py).

![Ships lost a minute in both games, in training and in the test games](figures/answer.png)

## How much two agents can show

How often the main mark reads "helps" / "hurts", in 100 runs, by how far one agent spreads. The plan's column was fixed with the marks; the other two were added after them.

| True effect on ships lost | Spread 5.5% (the plan) | Spread 11% (added later) | Spread 17% (added later) |
|---|---|---|---|
| 25% fewer | 95 / 0 | 72 / 0 | 58 / 0 |
| 20% fewer | 70 / 0 | 50 / 0 | 43 / 1 |
| 15% fewer | 30 / 0 | 30 / 0 | 30 / 2 |
| 10% fewer | 7 / 0 | 15 / 1 | 20 / 3 |
| none | 0 / 0 | 3 / 4 | 7 / 11 |
| 15% more | 0 / 31 | 0 / 31 | 1 / 31 |

- **By the plan's odds a true gain of 15% reads "helps" only 30 times in 100,** and one of 20% 70 times. So "unclear" is the likeliest answer for a true gain up to about 15%, and it doesn't show that nothing carries over.
- **With the wider spreads, added after the marks,** it is the likeliest up to about 20%.
- **Where the wider ones come from:** pairs that were trained alike lie 2.5 to 27% apart in Gunhed's test games, 10% on average, over 11 sets of games in four experiments (gunhed-color, gunhed-longer, two-games, two-games-taught; several sets are the same agents at other frames). That is a spread of about 9% an agent. Over both games' pairs at one number of frames it was 11 to 17%. The marks are read from training logs, where the spread may be another.

## Every stretch

| Game | Frames | Began with the other game | From nothing | As good as from nothing after |
|---|---|---|---|---|
| Gunbird | 4M to 6M | 2.31, 2.53 | 2.52, 2.76 | 10M to 14M frames; with twice the luck 6M to 18M frames, which shows no saving |
| Gunbird | 8M to 10M (main) | 2.31, 2.34 | 2.44, 2.62 | 12M to 16M frames; with twice the luck 10M to 20M frames, which shows no saving |
| Gunbird | 18M to 20M | 2.00, 2.08 | 2.10, 1.91 | 18M to 24M frames, which shows no saving; with twice the luck 14M to 26M frames, which shows no saving |
| Gunhed | 4M to 6M | 1.68, 1.56 | 1.56, 1.57 | 6M to 10M frames, which shows no saving; with twice the luck 4M to 20M frames, which shows no saving |
| Gunhed | 8M to 10M (main) | 1.66, 1.52 | 1.47, 1.58 | 6M to 12M frames, which shows no saving; with twice the luck 4M to 28M frames, which shows no saving |
| Gunhed | 18M to 20M | 1.42, 1.48 | 1.45, 1.43 | 10M to 30M frames, which shows no saving; with twice the luck 6M to 34M frames, which shows no saving |

- **With no effect at all** the rule would say, at 10M frames: Gunbird 6M to 12M frames, which shows no saving, Gunhed 6M to 20M frames, which shows no saving.
- **Gunhed's frames aren't used for planning,** as planned: its stored curve is too flat.

## The test games

100 games of each network, on the same starts. In brackets: 95%, for luck in the games alone, by drawing whole games again. The shading in the figures counts every lost ship by itself and is wider.

| Game, frames | Agents | Ships lost a minute, agent 1 | Agent 2 | Return | Score |
|---|---|---|---|---|---|
| Gunbird, 10M | began with the other game | 2.28 (2.23 to 2.33) | 2.43 (2.37 to 2.50) | 20.4, 19.6 | 34,975, 26,157 |
| Gunbird, 20M | began with the other game | 2.07 (2.01 to 2.14) | 2.06 (2.02 to 2.11) | 20.6, 20.5 | 28,949, 33,350 |
| Gunbird, 20M | from nothing | 2.02 (1.97 to 2.07) | 1.90 (1.85 to 1.97) | 21.0, 20.6 | 36,140, 27,157 |
| Gunhed, 10M | began with the other game | 1.77 (1.70 to 1.83) | 1.54 (1.47 to 1.62) | 19.1, 30.7 | 6,622, 14,761 |
| Gunhed, 10M | from nothing | 1.52 (1.46 to 1.58) | 1.48 (1.43 to 1.53) | 37.1, 25.2 | 15,884, 10,646 |
| Gunhed, 20M | began with the other game | 1.48 (1.41 to 1.55) | 1.44 (1.38 to 1.50) | 39.3, 36.3 | 22,224, 18,789 |
| Gunhed, 20M | from nothing | 1.43 (1.38 to 1.49) | 1.47 (1.42 to 1.52) | 30.3, 29.7 | 16,504, 10,249 |

- **Gunbird has no stored test games at 10M frames.**
- **Gunhed with the shot held for both sides, at 10M:** 1.63, 1.48 against 1.41, 1.42 from nothing.
- **What else the plan reads in Gunhed at 10M,** which decides nothing since the logs didn't say "helps": the new agents took 10% and 16% of their decisions without a direction (parking: 24% or more), and their places spread by 32 and 64 points (parking: 24 or less). Left to themselves in the games with the shot held, they chose it in 48% and 55% of their decisions, the old ones in 49% and 56%.
- **Gunhed's first mini-boss** was reached in 9 and 5 of 100 games at 20M frames, from nothing in 1 and 2. A ship that never moves and only shoots reaches it in 74 and loses 1.00 ships a minute.
- **No agent got past stage 1 or area 1.**

## How they begin

| Entropy of the choices in the first 0.4M frames | Began with the other game | From nothing |
|---|---|---|
| Gunbird | 3.35, 3.39 | 3.48, 3.51 |
| Gunhed | 1.79, 3.05 | 3.47, 3.52 |

Pure chance is 3.58. **The agents that began with the other game were surer of their choices from the first frames on, and Gunbird's agent 1 in Gunhed by far the most.** It was also the worse of its pair up to 10M frames. One agent; whether the one caused the other can't be said.

## What the plan expected, and what follows

- **Expected:** a head start in at least one direction, too small or too short to be sure of. The marks show none.
- **What follows,** by the plan's table for "unclear": new games start from scratch, the simpler way. The start counts as a help only if it helps in one game and doesn't hurt in the other, and it did neither.
- **Neither default is a finding.** A third game, less alike or not, could go either way.

## What this can't say

- **Anything sure about an effect under about 20%.** The pairs' means at 8M to 10M frames lie -8% (Gunbird) and +4% (Gunhed) from the stored pairs', inside that.
- **Why:** seeing, dodging, firing habits, or a start that is too sure of itself.
- **Whether the first game is remembered.** It wasn't tested.
- **Two games that are less alike.**
- **Gunbird's stored agents were trained by older code** on an older version of the game harness. By the commit that changed it nothing of a Gunbird run differs, but no check of ours compares the two versions.

## Verdicts

| Claim | Verdict | Evidence |
|---|---|---|

No claim is under test.

## Metrics

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| training_ships_per_min[gunbird, agent 1, to 6M] | 2.308 | lost ships a minute, in the 2M frames before | 1 |  |
| training_ships_per_min[gunbird, agent 2, to 6M] | 2.529 | lost ships a minute, in the 2M frames before | 1 |  |
| training_ships_per_min[gunbird, agent 1, to 10M] | 2.31 | lost ships a minute, in the 2M frames before | 1 |  |
| training_ships_per_min[gunbird, agent 2, to 10M] | 2.338 | lost ships a minute, in the 2M frames before | 1 |  |
| training_ships_per_min[gunbird, agent 1, to 20M] | 1.996 | lost ships a minute, in the 2M frames before | 1 |  |
| training_ships_per_min[gunbird, agent 2, to 20M] | 2.084 | lost ships a minute, in the 2M frames before | 1 |  |
| ships_per_min[gunbird, agent 1, 10M] | 2.284 | lost ships a minute of play | 100 | [2.234, 2.332] at 0.95 |
| return[gunbird, agent 1, 10M] | 20.41 | reward of a game | 100 | [20.3, 20.54] at 0.95 |
| score[gunbird, agent 1, 10M] | 3.498e+04 | points a game | 100 | [3.354e+04, 3.64e+04] at 0.95 |
| past_area_1[gunbird, agent 1, 10M] | 0 | games | 100 |  |
| cut_off[gunbird, agent 1, 10M] | 0 | games | 100 |  |
| ships_per_min[gunbird, agent 2, 10M] | 2.431 | lost ships a minute of play | 100 | [2.368, 2.496] at 0.95 |
| return[gunbird, agent 2, 10M] | 19.63 | reward of a game | 100 | [19.53, 19.72] at 0.95 |
| score[gunbird, agent 2, 10M] | 2.616e+04 | points a game | 100 | [2.497e+04, 2.737e+04] at 0.95 |
| past_area_1[gunbird, agent 2, 10M] | 0 | games | 100 |  |
| cut_off[gunbird, agent 2, 10M] | 0 | games | 100 |  |
| ships_per_min[gunbird, agent 1, 20M] | 2.07 | lost ships a minute of play | 100 | [2.008, 2.141] at 0.95 |
| return[gunbird, agent 1, 20M] | 20.55 | reward of a game | 100 | [20.42, 20.69] at 0.95 |
| score[gunbird, agent 1, 20M] | 2.895e+04 | points a game | 100 | [2.78e+04, 3.01e+04] at 0.95 |
| past_area_1[gunbird, agent 1, 20M] | 0 | games | 100 |  |
| cut_off[gunbird, agent 1, 20M] | 0 | games | 100 |  |
| ships_per_min[gunbird, agent 2, 20M] | 2.063 | lost ships a minute of play | 100 | [2.018, 2.109] at 0.95 |
| return[gunbird, agent 2, 20M] | 20.54 | reward of a game | 100 | [20.41, 20.66] at 0.95 |
| score[gunbird, agent 2, 20M] | 3.335e+04 | points a game | 100 | [3.218e+04, 3.455e+04] at 0.95 |
| past_area_1[gunbird, agent 2, 20M] | 0 | games | 100 |  |
| cut_off[gunbird, agent 2, 20M] | 0 | games | 100 |  |
| ships_per_min[gunbird, from nothing, agent 1, 20M] | 2.024 | lost ships a minute of play | 100 | [1.973, 2.073] at 0.95 |
| return[gunbird, from nothing, agent 1, 20M] | 21.01 | reward of a game | 100 | [20.84, 21.19] at 0.95 |
| score[gunbird, from nothing, agent 1, 20M] | 3.614e+04 | points a game | 100 | [3.466e+04, 3.76e+04] at 0.95 |
| past_area_1[gunbird, from nothing, agent 1, 20M] | 0 | games | 100 |  |
| cut_off[gunbird, from nothing, agent 1, 20M] | 0 | games | 100 |  |
| ships_per_min[gunbird, from nothing, agent 2, 20M] | 1.903 | lost ships a minute of play | 100 | [1.846, 1.967] at 0.95 |
| return[gunbird, from nothing, agent 2, 20M] | 20.6 | reward of a game | 100 | [20.47, 20.74] at 0.95 |
| score[gunbird, from nothing, agent 2, 20M] | 2.716e+04 | points a game | 100 | [2.578e+04, 2.858e+04] at 0.95 |
| past_area_1[gunbird, from nothing, agent 2, 20M] | 0 | games | 100 |  |
| cut_off[gunbird, from nothing, agent 2, 20M] | 0 | games | 100 |  |
| training_ships_per_min[gunhed, agent 1, to 6M] | 1.679 | lost ships a minute, in the 2M frames before | 1 |  |
| training_ships_per_min[gunhed, agent 2, to 6M] | 1.56 | lost ships a minute, in the 2M frames before | 1 |  |
| training_ships_per_min[gunhed, agent 1, to 10M] | 1.656 | lost ships a minute, in the 2M frames before | 1 |  |
| training_ships_per_min[gunhed, agent 2, to 10M] | 1.516 | lost ships a minute, in the 2M frames before | 1 |  |
| training_ships_per_min[gunhed, agent 1, to 20M] | 1.425 | lost ships a minute, in the 2M frames before | 1 |  |
| training_ships_per_min[gunhed, agent 2, to 20M] | 1.479 | lost ships a minute, in the 2M frames before | 1 |  |
| ships_per_min[gunhed, agent 1, 10M] | 1.766 | lost ships a minute of play | 100 | [1.703, 1.832] at 0.95 |
| return[gunhed, agent 1, 10M] | 19.14 | reward of a game | 100 | [18, 20.72] at 0.95 |
| score[gunhed, agent 1, 10M] | 6622 | points a game | 100 | [5893, 7831] at 0.95 |
| reached_mini_boss[gunhed, agent 1, 10M] | 1 | games | 100 |  |
| past_area_1[gunhed, agent 1, 10M] | 0 | games | 100 |  |
| cut_off[gunhed, agent 1, 10M] | 0 | games | 100 |  |
| ships_per_min[gunhed, agent 2, 10M] | 1.538 | lost ships a minute of play | 100 | [1.472, 1.616] at 0.95 |
| return[gunhed, agent 2, 10M] | 30.69 | reward of a game | 100 | [27.31, 34.27] at 0.95 |
| score[gunhed, agent 2, 10M] | 1.476e+04 | points a game | 100 | [1.231e+04, 1.77e+04] at 0.95 |
| reached_mini_boss[gunhed, agent 2, 10M] | 4 | games | 100 |  |
| past_area_1[gunhed, agent 2, 10M] | 0 | games | 100 |  |
| cut_off[gunhed, agent 2, 10M] | 0 | games | 100 |  |
| ships_per_min[gunhed, agent 1, 20M] | 1.48 | lost ships a minute of play | 100 | [1.414, 1.553] at 0.95 |
| return[gunhed, agent 1, 20M] | 39.33 | reward of a game | 100 | [34.78, 44.1] at 0.95 |
| score[gunhed, agent 1, 20M] | 2.222e+04 | points a game | 100 | [1.728e+04, 2.755e+04] at 0.95 |
| reached_mini_boss[gunhed, agent 1, 20M] | 9 | games | 100 |  |
| past_area_1[gunhed, agent 1, 20M] | 0 | games | 100 |  |
| cut_off[gunhed, agent 1, 20M] | 0 | games | 100 |  |
| ships_per_min[gunhed, agent 2, 20M] | 1.436 | lost ships a minute of play | 100 | [1.375, 1.504] at 0.95 |
| return[gunhed, agent 2, 20M] | 36.28 | reward of a game | 100 | [32.44, 40.32] at 0.95 |
| score[gunhed, agent 2, 20M] | 1.879e+04 | points a game | 100 | [1.543e+04, 2.269e+04] at 0.95 |
| reached_mini_boss[gunhed, agent 2, 20M] | 5 | games | 100 |  |
| past_area_1[gunhed, agent 2, 20M] | 0 | games | 100 |  |
| cut_off[gunhed, agent 2, 20M] | 0 | games | 100 |  |
| ships_per_min[gunhed, agent 1, 10M, shot held] | 1.626 | lost ships a minute of play | 100 | [1.581, 1.677] at 0.95 |
| return[gunhed, agent 1, 10M, shot held] | 20.64 | reward of a game | 100 | [19.35, 22.24] at 0.95 |
| score[gunhed, agent 1, 10M, shot held] | 7892 | points a game | 100 | [7216, 8855] at 0.95 |
| reached_mini_boss[gunhed, agent 1, 10M, shot held] | 0 | games | 100 |  |
| past_area_1[gunhed, agent 1, 10M, shot held] | 0 | games | 100 |  |
| cut_off[gunhed, agent 1, 10M, shot held] | 0 | games | 100 |  |
| ships_per_min[gunhed, agent 2, 10M, shot held] | 1.475 | lost ships a minute of play | 100 | [1.419, 1.536] at 0.95 |
| return[gunhed, agent 2, 10M, shot held] | 34.01 | reward of a game | 100 | [30.45, 37.98] at 0.95 |
| score[gunhed, agent 2, 10M, shot held] | 1.653e+04 | points a game | 100 | [1.398e+04, 1.937e+04] at 0.95 |
| reached_mini_boss[gunhed, agent 2, 10M, shot held] | 6 | games | 100 |  |
| past_area_1[gunhed, agent 2, 10M, shot held] | 0 | games | 100 |  |
| cut_off[gunhed, agent 2, 10M, shot held] | 0 | games | 100 |  |
| ships_per_min[gunhed, from nothing, agent 1, 10M] | 1.516 | lost ships a minute of play | 100 | [1.458, 1.576] at 0.95 |
| return[gunhed, from nothing, agent 1, 10M] | 37.11 | reward of a game | 100 | [33.12, 41.27] at 0.95 |
| score[gunhed, from nothing, agent 1, 10M] | 1.588e+04 | points a game | 100 | [1.3e+04, 1.896e+04] at 0.95 |
| reached_mini_boss[gunhed, from nothing, agent 1, 10M] | 4 | games | 100 |  |
| past_area_1[gunhed, from nothing, agent 1, 10M] | 0 | games | 100 |  |
| cut_off[gunhed, from nothing, agent 1, 10M] | 0 | games | 100 |  |
| ships_per_min[gunhed, from nothing, agent 2, 10M] | 1.48 | lost ships a minute of play | 100 | [1.43, 1.531] at 0.95 |
| return[gunhed, from nothing, agent 2, 10M] | 25.22 | reward of a game | 100 | [23.29, 27.5] at 0.95 |
| score[gunhed, from nothing, agent 2, 10M] | 1.065e+04 | points a game | 100 | [9321, 1.246e+04] at 0.95 |
| reached_mini_boss[gunhed, from nothing, agent 2, 10M] | 1 | games | 100 |  |
| past_area_1[gunhed, from nothing, agent 2, 10M] | 0 | games | 100 |  |
| cut_off[gunhed, from nothing, agent 2, 10M] | 0 | games | 100 |  |
| ships_per_min[gunhed, from nothing, agent 1, 20M] | 1.432 | lost ships a minute of play | 100 | [1.381, 1.487] at 0.95 |
| return[gunhed, from nothing, agent 1, 20M] | 30.3 | reward of a game | 100 | [27.36, 33.59] at 0.95 |
| score[gunhed, from nothing, agent 1, 20M] | 1.65e+04 | points a game | 100 | [1.338e+04, 1.99e+04] at 0.95 |
| reached_mini_boss[gunhed, from nothing, agent 1, 20M] | 1 | games | 100 |  |
| past_area_1[gunhed, from nothing, agent 1, 20M] | 0 | games | 100 |  |
| cut_off[gunhed, from nothing, agent 1, 20M] | 0 | games | 100 |  |
| ships_per_min[gunhed, from nothing, agent 2, 20M] | 1.472 | lost ships a minute of play | 100 | [1.422, 1.522] at 0.95 |
| return[gunhed, from nothing, agent 2, 20M] | 29.68 | reward of a game | 100 | [26.9, 32.75] at 0.95 |
| score[gunhed, from nothing, agent 2, 20M] | 1.025e+04 | points a game | 100 | [8875, 1.187e+04] at 0.95 |
| reached_mini_boss[gunhed, from nothing, agent 2, 20M] | 2 | games | 100 |  |
| past_area_1[gunhed, from nothing, agent 2, 20M] | 0 | games | 100 |  |
| cut_off[gunhed, from nothing, agent 2, 20M] | 0 | games | 100 |  |
| ships_per_min[gunhed, from nothing, agent 1, 10M, shot held] | 1.407 | lost ships a minute of play | 100 | [1.353, 1.465] at 0.95 |
| return[gunhed, from nothing, agent 1, 10M, shot held] | 38.54 | reward of a game | 100 | [34.14, 43.08] at 0.95 |
| score[gunhed, from nothing, agent 1, 10M, shot held] | 2.256e+04 | points a game | 100 | [1.762e+04, 2.786e+04] at 0.95 |
| reached_mini_boss[gunhed, from nothing, agent 1, 10M, shot held] | 10 | games | 100 |  |
| past_area_1[gunhed, from nothing, agent 1, 10M, shot held] | 0 | games | 100 |  |
| cut_off[gunhed, from nothing, agent 1, 10M, shot held] | 0 | games | 100 |  |
| ships_per_min[gunhed, from nothing, agent 2, 10M, shot held] | 1.422 | lost ships a minute of play | 100 | [1.388, 1.46] at 0.95 |
| return[gunhed, from nothing, agent 2, 10M, shot held] | 27.03 | reward of a game | 100 | [24.6, 29.84] at 0.95 |
| score[gunhed, from nothing, agent 2, 10M, shot held] | 1.192e+04 | points a game | 100 | [1.042e+04, 1.397e+04] at 0.95 |
| reached_mini_boss[gunhed, from nothing, agent 2, 10M, shot held] | 3 | games | 100 |  |
| past_area_1[gunhed, from nothing, agent 2, 10M, shot held] | 0 | games | 100 |  |
| cut_off[gunhed, from nothing, agent 2, 10M, shot held] | 0 | games | 100 |  |
| single_game_differences | 0 | values | 48 |  |
| pay_on_covered_ground | 0 | steps | 47830 |  |
| reward_differences | 0 | steps | 104512 |  |
| entry_differences | 0 | reads | 104512 |  |

## Checks

- checks.check_arms (reference, planted fault): the same buttons through both arms give the same memory, pictures, pay and counts after every 4 frames of whole made-up games; another button in one arm is noticed; the trainer's stack holds the pictures of now and 2, 4 and 6 frames ago, oldest first, and a game's first picture fills it; a last ship lost inside 4 frames still gets all 4 played and counted, in both arms; 8 games and 872 comparisons without a difference; 183 stacks picture by picture; 10 of 12 games lost inside 4 frames
- checks.check_blind (reference, planted fault): the shuffled one chooses every button as often as the agent did; the displaced one plays stretches of the agent's other games in their order, never of the same one; and in a made-up test that only looking can solve, an agent that looks gets more than 500 further than both versions of itself, and one that only has habits doesn't; new ground with and without looking: 5981 and [161, 184] for the one that looks, 153 and [150, 174] for the one that doesn't
- checks.check_control (reference, planted fault): whole random games and a short training of both frame rates, by this code and by power-habit's (a game as Gunbird) and gunhed-color's (one as Gunhed): the same pictures, pay, counts, losses and weights, bit for bit; toy: 8 games and 8 iterations without a difference; toy-back: 8 games and 8 iterations without a difference
- checks.check_course (hand-worked): the learning rate at the start, half way, at 80M frames and long after; a bonus that falls by the same factor every frame, a second change inside the first; what a pause's command refuses; whose turn it is, from the start to runs without an end; 15 values, 10 refusals and 6 line-ups
- checks.check_games (hand-worked): ships lost a minute from games of different lengths, by part and stage; the games that reach and pass the mini-boss and area 1's boss, the share of play there and the games cut off; which snapshots are played, the normal games of all before those without looking; a snapshot that was made again is played again; the places of a game's lost ships on the way to its furthest point; the sums, 3 snapshots in order, and without looking only when asked for, 2 videos, the places of 3 lost ships
- checks.check_ground (reference, hand-worked, planted fault): whole games of the made-up game that sets ships back: the pay of every step is what the rule gives for the stored game, nothing is paid on covered ground, a stop never pays more than its best try scored, nor over 100 steps; a ship lost while the stage moves, half-way in the mini-boss, at its end and after it; a better try is paid for what it adds; a ship that comes back in place goes on; a rule without the furthest point is noticed; 6 made-up cases, 1268 steps of whole games, 548 of them on covered ground, 18 stops
- checks.check_learner (reference, planted fault): the step of two games is the mean of the gradients that each gives alone, and one gradient for both is another; a minibatch in two halves has the gradient of one piece, and halves normalised by themselves don't; a saved and loaded run goes on bit for bit in both arms; the learning rate and the bonus are the plan's at every iteration, and a change of course begins at its frame; what is only measured changes nothing; the arms' settings are equal per frame of play; a run that begins from another network has its weights and nothing else of it; which game each pair knows and learns, and from which files; on cpu: a minibatch in two halves has the gradient of one piece within 5e-07 of its length; a loaded run goes on as the one that stayed: bit for bit, bit for bit; a change of course begins at its frame; measuring the entropy's and the gradient's parts left the weights as they were, bit for bit; two games' step is the mean of each one's own within 4e-07 of its length (one gradient for both: 0.072); a loaded run of two games goes on bit for bit; a start from another network has every bit of it, an empty optimizer and the random numbers of a run from scratch; 12 other starts are refused
- checks.check_meters (hand-worked): presses, bombs, power-ups and lost ships of a made-up game as counted by hand, by part and by stage; a bomb without its button isn't a bomb used, a new ship's stock isn't a bomb found; the reward pays every clear 10, also after a boss that wasn't killed, and distance and scoring after it; a game of 12 units and one of 58
- checks.check_put_off (planted fault): the gate before the card takes a live pause test that somebody put off, says that it hasn't passed and keeps who and when for the records, never the words; without who, when, words or what was seen it is refused, as is a made-up test that was put off, is of other code or wasn't on the card; a live test that was put off is taken and said; 20 others aren't
- checks.check_reading (hand-worked, planted fault): the 20M rule stops random play and lets one good agent go on; every reading on both sides of its marks, the still ship's among them; the return of the training games before a snapshot; hiding, in the test games and in training; a pair is read only at the end, once both agents' games are there; a stop reaches the scheduler, and only the stopped pair ends; levels, power-ups, ships and bombs of a made-up trace as counted by hand; 40 cases of the marks, a stop on its way, a made-up trace
- checks.check_same (reference, planted fault): every setting equals 2026-12-26-gunhed-color's (and power-habit's) but the saves, the end and the test games' marks, and a changed one is noticed; a card that Zoey's game fills before the watcher sees it, on both sides of the time limit; 0 changed settings, 3 full cards
- checks.check_shared (hand-worked, planted fault): the marks of both games on both sides; what else pair A needs, each on both sides, and that it never turns anything into a help; parking on made-up traces, and wrapped places; the frames saved on made-up curves and with no effect; the early stop on made-up logs, whole and not; a reading waits for a whole log and for the games with the shot held; the stored agents' numbers are the plan's; the shot held keeps direction and bomb, in the real games' buttons; games whose buttons differ are refused; a swapped pair, game or agent, and a stored game that goes otherwise, are never read; one turn for the test games of both pairs; the two buttons, for a pair that trains, one that is queued and the speed test; two games in the time log; 19 cases of the marks
- checks.check_tail (reference): the last rows, and a log cut back to an iteration, against reading the whole file, at every block size, with a torn last line, empty and missing files, rows longer than a block, several rows an iteration and headers without one; a cut log goes on without a gap or a repeat; 1202 cases
- checks.check_truth (reference, hand-worked): the returns against the sum written out; made-up games cut into rollouts anywhere give the score computed on whole games, and that of their steps on covered ground apart; a perfect critic scores 1, one off by a constant scores 1 with that bias, one that says the mean scores 0; an unfinished game counts for nothing; the learner hands over its own rollouts; 35 games in 15 rollouts
- checks.check_unheard (planted fault): a missing, an old and a broken report of the PC's watcher, each: no speed test and no training begins; an alarm at 5 min and no pause before 15; then a pause that ends 5 min after the watcher is back, and that a use of the PC or the button takes over; a short gap or a PC that slept does nothing; the speed test ends; 3 kinds of silence in 3 places, 9 starts refused
- **On the real games** (`--stage look`, on the Mac, at the commit that trained): passed, with 0 numbers that differ from the older code and 0 steps paid otherwise than the stored rule.
- **The stored Gunhed agents' games played again:** 0 of 10 went otherwise.
- **The pause with a made-up watcher, on the PC's card:** passed. **With the PC's own watcher and a real full screen it hasn't been run with this code:** Zoey put that test off on 2026-12-27.
- **games.csv against the run's own reading:** `analysis/reading.py` stops if the ships lost a minute differ.

## Deviations from the plan

- **The live test of the pause was put off,** and the training began without it. The training's own records say so.
- **The time:** pair B took 1.6 hours and pair A 1.6, against 1.6 planned each.
- **The whole time was about 8.2 hours, against a budget of 8:** 3.3 of training, about 0.75 of checks on the PC, 3.5 of test games on the Mac, many of them beside the training and other work, and 0.7 of checks there.
- **The approval reached plan.md late:** the plan was approved on 2026-12-28 before the training, and that was written into it only with the results.
- **results.json is marked exploratory,** since the training isn't repeated (plan.md, "Tolerances"). Its `inputs` are those of the commit that trained; the commits after it changed the pause buttons, checks and the page's copying, and no number here comes from them. `env` lists the Mac's packages, where the test games ran.

## Figures

Every graph of the live page, with its axes. The agents that learned from nothing are grey.

![Gunbird: the test games](figures/gunbird-tests.png)

![Gunbird: the newest test games by shot level](figures/gunbird-newest.png)

![Gunbird: the training](figures/gunbird-training.png)

![Gunbird: what a game earns, and shooting, bombs and power-ups](figures/gunbird-pay-and-hands.png)

![Gunbird: the run itself](figures/gunbird-run.png)

![Gunhed: the test games](figures/gunhed-tests.png)

![Gunhed: the newest test games by shot level](figures/gunhed-newest.png)

![Gunhed: the training](figures/gunhed-training.png)

![Gunhed: what a game earns, and shooting, bombs and power-ups](figures/gunhed-pay-and-hands.png)

![Gunhed: the run itself](figures/gunhed-run.png)

## Reproduce

```sh
python3 experiments/2026-12-28-second-game/analysis/reading.py
uv run --with matplotlib==3.10.3 experiments/2026-12-28-second-game/analysis/figures.py
```

That writes this page, results.json and the figures again from the numbers kept beside them, in seconds. The training isn't repeated. The checks are `./run.sh --smoke`, about 10 minutes on the Mac, and `./run.sh --stage look --data-dir <the harness's data folder> --rom-dir <the ROMs>`, about 9 minutes, with the plan's tolerances: `single_game_differences` 0 and `reward_differences` 0.

## Notes

- **Training:** no fault and no restart. Pair B was paused once, for 23 seconds, to try the two pause buttons on the PC. Peak on the card 7.9 GB. No downloads.
- **Test games:** 800 normal ones and 400 with the shot held, none cut off at 10 minutes.
- **The page's shot-held line needs care:** neither side has trained with the shot held.
