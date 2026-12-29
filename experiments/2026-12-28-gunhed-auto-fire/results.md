# gunhed-auto-fire - does an agent whose shot is always held play Gunhed better?: results

**Holding the shot helps: the four agents lost 1.12 ships a minute on average at 20M frames, 23% fewer than the two that had to learn to fire (1.45). They aren't shown to be better than a ship that never moves and only shoots, which loses 1.00.** Four agents against two are a lead, not a finding.

Ships lost a minute in 100 test games of each agent at 20M frames. Lower is better.

| Shot always held, agents 1 to 4 | Their mean | Had to learn to fire | Never moves, only shoots | Helps: mean at most | Not worth it: at least | Reading |
|---|---|---|---|---|---|---|
| 1.26, 0.99, 1.06, 1.17 | **1.12** | 1.43, 1.47 | 1.00 | 1.18 | 1.34 | **Helps**; not shown to be better than a ship that only shoots |

- **All four lost fewer ships than both old agents,** at 10M frames and at 20M.
- **The ship that never moves is ahead of all four** in return, in score and in games that reach the first mini-boss: 74 of 100, against 25, 67, 50 and 47.
- **But it never gets past the mini-boss, and the four do, in 3, 5, 15 and 2 of 100 games** (the old agents in none). Only those 25 of 400 games speak for play beyond sitting still and shooting. It may be the bombs, which that ship never uses, and no mark rests on it.
- **Agent 2 lost the fewest ships, as few as the ship that never moves, and it is also the one that sits stillest:** 88% of its play in one small square. By the plan's marks no agent parks, but they can't see a ship that stays in one corner.
- **Luck alone reads "helps" in 3 to 6 of 100 runs,** by the plan's odds.

Experiment `2026-12-28-gunhed-auto-fire`, four agents (seeds 1 to 4), 20M frames each, trained on 2026-12-29 at research `71667958`, exploratory. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json). Written by [analysis/reading.py](analysis/reading.py).

**The two that had to learn to fire weren't trained beside these four:** they come from an earlier experiment, 2026-12-26-gunhed-color, with the same settings and the same starts of the test games. The new code gives bit for bit the old numbers when the agent fires by itself (`single_game_differences` 0). With seeds 1 and 2 alone on both sides the gain is 23%, so the two extra agents don't make it.

![Ships lost a minute, how sure the agents are, and how far they get](figures/answer.png)

## The test games

100 games of each network, on the same starts. In brackets: 95%, for luck in the games alone, by drawing whole games again. The shading in the figures counts every lost ship by itself and is wider.

| Agent, frames | Ships lost a minute | Return | Score | Reach the first mini-boss | Pass it |
|---|---|---|---|---|---|
| Shot held, agent 1, 10M | 1.25 (1.20 to 1.31) | 52.3 | 31,017 | 20 | 0 |
| Shot held, agent 2, 10M | 1.00 (0.95 to 1.05) | 59.9 | 62,579 | 49 | 10 |
| Shot held, agent 3, 10M | 1.30 (1.24 to 1.36) | 47.5 | 35,169 | 8 | 0 |
| Shot held, agent 4, 10M | 1.23 (1.17 to 1.30) | 54.8 | 44,910 | 36 | 3 |
| Shot held, agent 1, 20M | 1.26 (1.18 to 1.34) | 43.5 | 32,565 | 25 | 3 |
| Shot held, agent 2, 20M | 0.99 (0.96 to 1.02) | 70.7 | 55,613 | 67 | 5 |
| Shot held, agent 3, 20M | 1.06 (1.01 to 1.11) | 63.0 | 75,701 | 50 | 15 |
| Shot held, agent 4, 20M | 1.17 (1.12 to 1.23) | 59.8 | 41,851 | 47 | 2 |
| Had to learn to fire, agent 1, 10M | 1.52 (1.46 to 1.58) | 37.1 | 15,884 | 4 | 0 |
| Had to learn to fire, agent 2, 10M | 1.48 (1.43 to 1.53) | 25.2 | 10,646 | 1 | 0 |
| Had to learn to fire, agent 1, 20M | 1.43 (1.38 to 1.49) | 30.3 | 16,504 | 1 | 0 |
| Had to learn to fire, agent 2, 20M | 1.47 (1.42 to 1.52) | 29.7 | 10,249 | 2 | 0 |
| Never moves, only shoots | 1.00 | 79.9 | 80,560 | 74 | 0 |

- **No agent got past area 1.**
- **Random play that holds the shot** loses 1.85 ships a minute.

## Do they park?

| At 20M frames | Agent 1 | Agent 2 | Agent 3 | Agent 4 | The old agents | Parking |
|---|---|---|---|---|---|---|
| Decisions without a direction | 13% | 20% | 13% | 9% | 11%, 10% | 24% or more |
| Spread of their places, points | 50 | 30 | 51 | 54 | 47, 63 | 24 or less |
| Play in the most used square | 49% | 88% | 35% | 37% | 81%, 72% | no mark |

At 10M frames agent 1 took 26% of its decisions without a direction, which is over the mark. The mark counts at 20M, where it took 13%.

## Where the gain comes from

| Ships lost a minute | 10M frames | 20M | 80M |
|---|---|---|---|
| Shot held in training and in the test games | 1.25, 1.00, 1.30, 1.23 (mean 1.19) | 1.26, 0.99, 1.06, 1.17 (mean 1.12) | - |
| Had to learn to fire, the shot held for them in the test games | 1.41, 1.42 (mean 1.41) | 1.32, 1.42 (mean 1.37) | 0.88, 0.88 |
| Had to learn to fire, own fire | 1.52, 1.48 (mean 1.50) | 1.43, 1.47 (mean 1.45) | 0.93, 1.01 |

**This part wasn't planned.** The 200 games of the old agents at 20M were asked for and played after the reading. What each outcome would mean was written down before them: 1.20 or less, and at least three quarters of the gain is the steady fire itself; 1.37 or more, and at most a quarter is.

- **At 20M frames the old agents with the shot held lost 1.32 and 1.42, 1.37 on average: about a quarter of the gain is the steady fire itself,** 0.08 of 0.33 ships a minute. By the rule that is "at most a quarter", only just.
- **The rest, 1.37 to 1.12 or 19% fewer, points to training with the shot held, but four agents against two can't settle that.** Agents trained alike spread by 11 to 14%, which leaves this 19% uncertain by about 10 to 12 points either way (one standard error).
- **At 10M frames it looks the same:** 1.50 with their own fire, 1.41 with the shot held, 1.19 for the new agents.
- **It can't say why training would go better:** the steady fire, or the shorter list of 18 choices in place of 36.

## The free check, before the training

The stored agents at 80M frames played the same games with the shot held for them, before any training.

- **A gain by the plan's rule: 5% and 12% fewer ships lost, from the shot being held.** For agent 1 only just. **That is no answer about learning without the button:** these agents had learned with it.
- **A ship that never moves scored more than agent 2 did,** even with the shot held for it: 80,560 points against 62,527.
- **Not better than that ship** by the plan's mark: 0.88 and 0.88, and the mark is 0.85.

## How much four agents can show

How often the plan's mark reads "helps", in 100 runs, by how far one agent spreads among those trained alike.

| True effect on ships lost | Spread 11% | Spread 14% |
|---|---|---|
| none | 3 | 6 |
| 15% fewer | 34 | 37 |
| 25% fewer | 80 | 76 |

## What the plan expected, and what follows

- **Expected:** a gain, most likely of 8 to 20%. It came out larger, at 23%, but two old agents fix the level it is measured from.
- **What follows,** by the plan's table for "helps, no more": a lead. Held fire speeds up learning early. **It doesn't become Gunhed's setting,** since that needs an agent clearly better than the ship that never moves.
- **Zoey can let the four go on to 40M frames** from their saved networks. The old agents lost 1.22 and 1.18 there.

## What this can't say

- **Anything sure about the size.** Two agents trained alike lie 3 to 27% apart in this game.
- **What held fire does after 20M frames.** Agents 1 and 2 lost as many ships at 20M as at 10M; agents 3 and 4 went on getting better.
- **Whether they play well.** A ship that only shoots does as well by this measure and reaches the mini-boss more often, though it never passes it.
- **Whether it helps in another game.** Every game would need its own setting, found by hand, and a general agent should learn to fire.

## Verdicts

| Claim | Verdict | Evidence |
|---|---|---|

No claim is under test.

## Metrics

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| ships_per_min[agent 1, 10M] | 1.252 | lost ships a minute of play | 100 | [1.202, 1.307] at 0.95 |
| return[agent 1, 10M] | 52.26 | reward of a game | 100 | [47.62, 56.81] at 0.95 |
| score[agent 1, 10M] | 3.102e+04 | points a game | 100 | [2.594e+04, 3.624e+04] at 0.95 |
| reached_mini_boss[agent 1, 10M] | 20 | games | 100 |  |
| past_mini_boss[agent 1, 10M] | 0 | games | 100 |  |
| past_area_1[agent 1, 10M] | 0 | games | 100 |  |
| cut_off[agent 1, 10M] | 0 | games | 100 |  |
| ships_per_min[agent 1, 20M] | 1.256 | lost ships a minute of play | 100 | [1.181, 1.343] at 0.95 |
| return[agent 1, 20M] | 43.47 | reward of a game | 100 | [38.06, 48.88] at 0.95 |
| score[agent 1, 20M] | 3.256e+04 | points a game | 100 | [2.587e+04, 3.994e+04] at 0.95 |
| reached_mini_boss[agent 1, 20M] | 25 | games | 100 |  |
| past_mini_boss[agent 1, 20M] | 3 | games | 100 |  |
| past_area_1[agent 1, 20M] | 0 | games | 100 |  |
| cut_off[agent 1, 20M] | 0 | games | 100 |  |
| ships_per_min[agent 2, 10M] | 0.9955 | lost ships a minute of play | 100 | [0.9473, 1.052] at 0.95 |
| return[agent 2, 10M] | 59.88 | reward of a game | 100 | [54.26, 65.72] at 0.95 |
| score[agent 2, 10M] | 6.258e+04 | points a game | 100 | [5.215e+04, 7.329e+04] at 0.95 |
| reached_mini_boss[agent 2, 10M] | 49 | games | 100 |  |
| past_mini_boss[agent 2, 10M] | 10 | games | 100 |  |
| past_area_1[agent 2, 10M] | 0 | games | 100 |  |
| cut_off[agent 2, 10M] | 0 | games | 100 |  |
| ships_per_min[agent 2, 20M] | 0.9917 | lost ships a minute of play | 100 | [0.9634, 1.024] at 0.95 |
| return[agent 2, 20M] | 70.72 | reward of a game | 100 | [66.02, 75.12] at 0.95 |
| score[agent 2, 20M] | 5.561e+04 | points a game | 100 | [4.885e+04, 6.227e+04] at 0.95 |
| reached_mini_boss[agent 2, 20M] | 67 | games | 100 |  |
| past_mini_boss[agent 2, 20M] | 5 | games | 100 |  |
| past_area_1[agent 2, 20M] | 0 | games | 100 |  |
| cut_off[agent 2, 20M] | 0 | games | 100 |  |
| ships_per_min[agent 3, 10M] | 1.295 | lost ships a minute of play | 100 | [1.24, 1.359] at 0.95 |
| return[agent 3, 10M] | 47.54 | reward of a game | 100 | [42.53, 52.61] at 0.95 |
| score[agent 3, 10M] | 3.517e+04 | points a game | 100 | [2.995e+04, 4.072e+04] at 0.95 |
| reached_mini_boss[agent 3, 10M] | 8 | games | 100 |  |
| past_mini_boss[agent 3, 10M] | 0 | games | 100 |  |
| past_area_1[agent 3, 10M] | 0 | games | 100 |  |
| cut_off[agent 3, 10M] | 0 | games | 100 |  |
| ships_per_min[agent 3, 20M] | 1.056 | lost ships a minute of play | 100 | [1.014, 1.106] at 0.95 |
| return[agent 3, 20M] | 62.98 | reward of a game | 100 | [56.91, 69.05] at 0.95 |
| score[agent 3, 20M] | 7.57e+04 | points a game | 100 | [6.473e+04, 8.701e+04] at 0.95 |
| reached_mini_boss[agent 3, 20M] | 50 | games | 100 |  |
| past_mini_boss[agent 3, 20M] | 15 | games | 100 |  |
| past_area_1[agent 3, 20M] | 0 | games | 100 |  |
| cut_off[agent 3, 20M] | 0 | games | 100 |  |
| ships_per_min[agent 4, 10M] | 1.232 | lost ships a minute of play | 100 | [1.17, 1.301] at 0.95 |
| return[agent 4, 10M] | 54.81 | reward of a game | 100 | [49.13, 60.44] at 0.95 |
| score[agent 4, 10M] | 4.491e+04 | points a game | 100 | [3.742e+04, 5.255e+04] at 0.95 |
| reached_mini_boss[agent 4, 10M] | 36 | games | 100 |  |
| past_mini_boss[agent 4, 10M] | 3 | games | 100 |  |
| past_area_1[agent 4, 10M] | 0 | games | 100 |  |
| cut_off[agent 4, 10M] | 0 | games | 100 |  |
| ships_per_min[agent 4, 20M] | 1.169 | lost ships a minute of play | 100 | [1.122, 1.229] at 0.95 |
| return[agent 4, 20M] | 59.77 | reward of a game | 100 | [54.31, 65.12] at 0.95 |
| score[agent 4, 20M] | 4.185e+04 | points a game | 100 | [3.617e+04, 4.777e+04] at 0.95 |
| reached_mini_boss[agent 4, 20M] | 47 | games | 100 |  |
| past_mini_boss[agent 4, 20M] | 2 | games | 100 |  |
| past_area_1[agent 4, 20M] | 0 | games | 100 |  |
| cut_off[agent 4, 20M] | 0 | games | 100 |  |
| ships_per_min[learned to fire, agent 1, 10M] | 1.516 | lost ships a minute of play | 100 | [1.459, 1.577] at 0.95 |
| return[learned to fire, agent 1, 10M] | 37.11 | reward of a game | 100 | [33.29, 41.3] at 0.95 |
| score[learned to fire, agent 1, 10M] | 1.588e+04 | points a game | 100 | [1.301e+04, 1.913e+04] at 0.95 |
| reached_mini_boss[learned to fire, agent 1, 10M] | 4 | games | 100 |  |
| past_mini_boss[learned to fire, agent 1, 10M] | 0 | games | 100 |  |
| past_area_1[learned to fire, agent 1, 10M] | 0 | games | 100 |  |
| cut_off[learned to fire, agent 1, 10M] | 0 | games | 100 |  |
| ships_per_min[learned to fire, agent 2, 10M] | 1.48 | lost ships a minute of play | 100 | [1.434, 1.529] at 0.95 |
| return[learned to fire, agent 2, 10M] | 25.22 | reward of a game | 100 | [23.32, 27.41] at 0.95 |
| score[learned to fire, agent 2, 10M] | 1.065e+04 | points a game | 100 | [9328, 1.246e+04] at 0.95 |
| reached_mini_boss[learned to fire, agent 2, 10M] | 1 | games | 100 |  |
| past_mini_boss[learned to fire, agent 2, 10M] | 0 | games | 100 |  |
| past_area_1[learned to fire, agent 2, 10M] | 0 | games | 100 |  |
| cut_off[learned to fire, agent 2, 10M] | 0 | games | 100 |  |
| ships_per_min[learned to fire, agent 1, 20M] | 1.432 | lost ships a minute of play | 100 | [1.379, 1.49] at 0.95 |
| return[learned to fire, agent 1, 20M] | 30.3 | reward of a game | 100 | [27.27, 33.54] at 0.95 |
| score[learned to fire, agent 1, 20M] | 1.65e+04 | points a game | 100 | [1.341e+04, 2.008e+04] at 0.95 |
| reached_mini_boss[learned to fire, agent 1, 20M] | 1 | games | 100 |  |
| past_mini_boss[learned to fire, agent 1, 20M] | 0 | games | 100 |  |
| past_area_1[learned to fire, agent 1, 20M] | 0 | games | 100 |  |
| cut_off[learned to fire, agent 1, 20M] | 0 | games | 100 |  |
| ships_per_min[learned to fire, agent 2, 20M] | 1.472 | lost ships a minute of play | 100 | [1.423, 1.522] at 0.95 |
| return[learned to fire, agent 2, 20M] | 29.68 | reward of a game | 100 | [26.84, 32.68] at 0.95 |
| score[learned to fire, agent 2, 20M] | 1.025e+04 | points a game | 100 | [8897, 1.182e+04] at 0.95 |
| reached_mini_boss[learned to fire, agent 2, 20M] | 2 | games | 100 |  |
| past_mini_boss[learned to fire, agent 2, 20M] | 0 | games | 100 |  |
| past_area_1[learned to fire, agent 2, 20M] | 0 | games | 100 |  |
| cut_off[learned to fire, agent 2, 20M] | 0 | games | 100 |  |
| ships_per_min[learned to fire, agent 1, 80M] | 0.9285 | lost ships a minute of play | 100 | [0.9075, 0.9511] at 0.95 |
| return[learned to fire, agent 1, 80M] | 78.22 | reward of a game | 100 | [76.24, 79.92] at 0.95 |
| score[learned to fire, agent 1, 80M] | 8.956e+04 | points a game | 100 | [8.356e+04, 9.553e+04] at 0.95 |
| reached_mini_boss[learned to fire, agent 1, 80M] | 54 | games | 100 |  |
| past_mini_boss[learned to fire, agent 1, 80M] | 3 | games | 100 |  |
| past_area_1[learned to fire, agent 1, 80M] | 0 | games | 100 |  |
| cut_off[learned to fire, agent 1, 80M] | 0 | games | 100 |  |
| ships_per_min[learned to fire, agent 2, 80M] | 1.005 | lost ships a minute of play | 100 | [0.9582, 1.059] at 0.95 |
| return[learned to fire, agent 2, 80M] | 64.83 | reward of a game | 100 | [59.66, 70.07] at 0.95 |
| score[learned to fire, agent 2, 80M] | 3.678e+04 | points a game | 100 | [3.248e+04, 4.129e+04] at 0.95 |
| reached_mini_boss[learned to fire, agent 2, 80M] | 55 | games | 100 |  |
| past_mini_boss[learned to fire, agent 2, 80M] | 3 | games | 100 |  |
| past_area_1[learned to fire, agent 2, 80M] | 0 | games | 100 |  |
| cut_off[learned to fire, agent 2, 80M] | 0 | games | 100 |  |
| ships_per_min[learned to fire, agent 1, 10M, shot held for it] | 1.407 | lost ships a minute of play | 100 | [1.353, 1.466] at 0.95 |
| return[learned to fire, agent 1, 10M, shot held for it] | 38.54 | reward of a game | 100 | [34.22, 43.05] at 0.95 |
| score[learned to fire, agent 1, 10M, shot held for it] | 2.256e+04 | points a game | 100 | [1.776e+04, 2.782e+04] at 0.95 |
| reached_mini_boss[learned to fire, agent 1, 10M, shot held for it] | 10 | games | 100 |  |
| past_mini_boss[learned to fire, agent 1, 10M, shot held for it] | 2 | games | 100 |  |
| past_area_1[learned to fire, agent 1, 10M, shot held for it] | 0 | games | 100 |  |
| cut_off[learned to fire, agent 1, 10M, shot held for it] | 0 | games | 100 |  |
| ships_per_min[learned to fire, agent 2, 10M, shot held for it] | 1.422 | lost ships a minute of play | 100 | [1.388, 1.458] at 0.95 |
| return[learned to fire, agent 2, 10M, shot held for it] | 27.03 | reward of a game | 100 | [24.63, 29.72] at 0.95 |
| score[learned to fire, agent 2, 10M, shot held for it] | 1.192e+04 | points a game | 100 | [1.039e+04, 1.407e+04] at 0.95 |
| reached_mini_boss[learned to fire, agent 2, 10M, shot held for it] | 3 | games | 100 |  |
| past_mini_boss[learned to fire, agent 2, 10M, shot held for it] | 0 | games | 100 |  |
| past_area_1[learned to fire, agent 2, 10M, shot held for it] | 0 | games | 100 |  |
| cut_off[learned to fire, agent 2, 10M, shot held for it] | 0 | games | 100 |  |
| ships_per_min[learned to fire, agent 1, 20M, shot held for it] | 1.322 | lost ships a minute of play | 100 | [1.267, 1.378] at 0.95 |
| return[learned to fire, agent 1, 20M, shot held for it] | 37.66 | reward of a game | 100 | [33.75, 41.77] at 0.95 |
| score[learned to fire, agent 1, 20M, shot held for it] | 2.511e+04 | points a game | 100 | [1.999e+04, 3.097e+04] at 0.95 |
| reached_mini_boss[learned to fire, agent 1, 20M, shot held for it] | 3 | games | 100 |  |
| past_mini_boss[learned to fire, agent 1, 20M, shot held for it] | 0 | games | 100 |  |
| past_area_1[learned to fire, agent 1, 20M, shot held for it] | 0 | games | 100 |  |
| cut_off[learned to fire, agent 1, 20M, shot held for it] | 0 | games | 100 |  |
| ships_per_min[learned to fire, agent 2, 20M, shot held for it] | 1.423 | lost ships a minute of play | 100 | [1.381, 1.467] at 0.95 |
| return[learned to fire, agent 2, 20M, shot held for it] | 32.39 | reward of a game | 100 | [29.26, 35.8] at 0.95 |
| score[learned to fire, agent 2, 20M, shot held for it] | 1.326e+04 | points a game | 100 | [1.054e+04, 1.663e+04] at 0.95 |
| reached_mini_boss[learned to fire, agent 2, 20M, shot held for it] | 2 | games | 100 |  |
| past_mini_boss[learned to fire, agent 2, 20M, shot held for it] | 0 | games | 100 |  |
| past_area_1[learned to fire, agent 2, 20M, shot held for it] | 0 | games | 100 |  |
| cut_off[learned to fire, agent 2, 20M, shot held for it] | 0 | games | 100 |  |
| ships_per_min[learned to fire, agent 1, 80M, shot held for it] | 0.8816 | lost ships a minute of play | 100 | [0.8632, 0.9003] at 0.95 |
| return[learned to fire, agent 1, 80M, shot held for it] | 79.19 | reward of a game | 100 | [76.97, 80.98] at 0.95 |
| score[learned to fire, agent 1, 80M, shot held for it] | 1.034e+05 | points a game | 100 | [9.689e+04, 1.102e+05] at 0.95 |
| reached_mini_boss[learned to fire, agent 1, 80M, shot held for it] | 62 | games | 100 |  |
| past_mini_boss[learned to fire, agent 1, 80M, shot held for it] | 2 | games | 100 |  |
| past_area_1[learned to fire, agent 1, 80M, shot held for it] | 0 | games | 100 |  |
| cut_off[learned to fire, agent 1, 80M, shot held for it] | 0 | games | 100 |  |
| ships_per_min[learned to fire, agent 2, 80M, shot held for it] | 0.8827 | lost ships a minute of play | 100 | [0.8521, 0.9154] at 0.95 |
| return[learned to fire, agent 2, 80M, shot held for it] | 81.01 | reward of a game | 100 | [77.59, 84.09] at 0.95 |
| score[learned to fire, agent 2, 80M, shot held for it] | 6.253e+04 | points a game | 100 | [5.762e+04, 6.731e+04] at 0.95 |
| reached_mini_boss[learned to fire, agent 2, 80M, shot held for it] | 86 | games | 100 |  |
| past_mini_boss[learned to fire, agent 2, 80M, shot held for it] | 18 | games | 100 |  |
| past_area_1[learned to fire, agent 2, 80M, shot held for it] | 0 | games | 100 |  |
| cut_off[learned to fire, agent 2, 80M, shot held for it] | 0 | games | 100 |  |
| mean_ships_per_min[four agents, 10M] | 1.194 | lost ships a minute of play | 4 |  |
| mean_ships_per_min[four agents, 20M] | 1.118 | lost ships a minute of play | 4 |  |
| single_game_differences | 0 | values | 48 |  |
| pay_on_covered_ground | 0 | steps | 47830 |  |
| reward_differences | 0 | steps | 104512 |  |
| unheld_decisions | 0 | decisions | 4776 |  |
| entry_differences | 0 | reads | 104512 |  |

## Checks

- checks.check_arms (reference, planted fault): the same buttons through both arms give the same memory, pictures, pay and counts after every 4 frames of whole made-up games; another button in one arm is noticed; the trainer's stack holds the pictures of now and 2, 4 and 6 frames ago, oldest first, and a game's first picture fills it; a last ship lost inside 4 frames still gets all 4 played and counted, in both arms; 8 games and 872 comparisons without a difference; 183 stacks picture by picture; 10 of 12 games lost inside 4 frames
- checks.check_blind (reference, planted fault): the shuffled one chooses every button as often as the agent did; the displaced one plays stretches of the agent's other games in their order, never of the same one; and in a made-up test that only looking can solve, an agent that looks gets more than 500 further than both versions of itself, and one that only has habits doesn't; new ground with and without looking: 5981 and [161, 184] for the one that looks, 153 and [150, 174] for the one that doesn't
- checks.check_control (reference, planted fault): whole random games and a short training of both frame rates, by this code and by power-habit's (a game as Gunbird) and gunhed-color's (one as Gunhed): the same pictures, pay, counts, losses and weights, bit for bit; toy: 8 games and 8 iterations without a difference; toy-back: 8 games and 8 iterations without a difference
- checks.check_course (hand-worked): the learning rate at the start, half way, at 80M frames and long after; a bonus that falls by the same factor every frame, a second change inside the first; what a pause's command refuses; whose turn it is, from the start to runs without an end; 15 values, 10 refusals and 6 line-ups
- checks.check_games (hand-worked): ships lost a minute from games of different lengths, by part and stage; the games that reach and pass the mini-boss and area 1's boss, the share of play there and the games cut off; which snapshots are played, the normal games of all before those without looking, and the early stop's before all others; a snapshot that was made again is played again; the places of a game's lost ships on the way to its furthest point; the sums, 3 snapshots in order, and without looking only when asked for, 2 videos, the places of 3 lost ships
- checks.check_ground (reference, hand-worked, planted fault): whole games of the made-up game that sets ships back: the pay of every step is what the rule gives for the stored game, nothing is paid on covered ground, a stop never pays more than its best try scored, nor over 100 steps; a ship lost while the stage moves, half-way in the mini-boss, at its end and after it; a better try is paid for what it adds; a ship that comes back in place goes on; a rule without the furthest point is noticed; 6 made-up cases, 1268 steps of whole games, 548 of them on covered ground, 18 stops
- checks.check_learner (reference, planted fault): the step of two games is the mean of the gradients that each gives alone, and one gradient for both is another; a minibatch in two halves has the gradient of one piece, and halves normalised by themselves don't; a saved and loaded run goes on bit for bit in both arms; the learning rate and the bonus are the plan's at every iteration, and a change of course begins at its frame; what is only measured changes nothing; the arms' settings are equal per frame of play; a run that begins from another network has its weights and nothing else of it; the one group learns Gunhed with the shot held, from new weights; on cpu: a minibatch in two halves has the gradient of one piece within 5e-07 of its length; a loaded run goes on as the one that stayed: bit for bit, bit for bit; a change of course begins at its frame; measuring the entropy's and the gradient's parts left the weights as they were, bit for bit; two games' step is the mean of each one's own within 4e-07 of its length (one gradient for both: 0.072); a loaded run of two games goes on bit for bit; a start from another network has every bit of it, an empty optimizer and the random numbers of a run from scratch; 12 other starts are refused
- checks.check_meters (hand-worked): presses, bombs, power-ups and lost ships of a made-up game as counted by hand, by part and by stage; a bomb without its button isn't a bomb used, a new ship's stock isn't a bomb found; the reward pays every clear 10, also after a boss that wasn't killed, and distance and scoring after it; a game of 12 units and one of 58
- checks.check_put_off (planted fault): the gate before the card takes a live pause test that somebody put off, says that it hasn't passed and keeps who and when for the records, never the words; without who, when, words or what was seen it is refused, as is a made-up test that was put off, is of other code or wasn't on the card; a live test that was put off is taken and said; 20 others aren't
- checks.check_reading (hand-worked, planted fault): the 20M rule stops random play and lets one good agent go on; every reading on both sides of its marks, the still ship's among them; the return of the training games before a snapshot; hiding, in the test games and in training; a pair is read only at the end, once both agents' games are there; a stop reaches the scheduler, and only the stopped pair ends; levels, power-ups, ships and bombs of a made-up trace as counted by hand; 40 cases of the marks, a stop on its way, a made-up trace
- checks.check_same (reference, planted fault): every setting equals 2026-12-26-gunhed-color's (and power-habit's) but how many agents there are, the saves, the end and the test games' marks, and a changed one is noticed; a card that Zoey's game fills before the watcher sees it, on both sides of the time limit; 0 changed settings, 3 full cards
- checks.check_shared (hand-worked, planted fault): the marks of both designs on both sides, for the mean and for each agent; the ship that never moves; parking on made-up traces, wrapped places, and a ship that sits in a corner; the early stop on both sides, from the first two agents alone, and what it writes; the runs of a stopped plan are over; test games of another setting, game or training, or with the shot let go once, are never read; an end without marks doesn't begin; with the shot held only the actions with it are allowed, with every direction and bomb, and the first weights are the same; one turn for all test games; the two buttons, for runs that train, one group that is queued and the speed test; two games in the time log; 10 cases of the marks
- checks.check_tail (reference): the last rows, and a log cut back to an iteration, against reading the whole file, at every block size, with a torn last line, empty and missing files, rows longer than a block, several rows an iteration and headers without one; a cut log goes on without a gap or a repeat; 1202 cases
- checks.check_truth (reference, hand-worked): the returns against the sum written out; made-up games cut into rollouts anywhere give the score computed on whole games, and that of their steps on covered ground apart; a perfect critic scores 1, one off by a constant scores 1 with that bias, one that says the mean scores 0; an unfinished game counts for nothing; the learner hands over its own rollouts; 35 games in 15 rollouts
- checks.check_unheard (planted fault): a missing, an old and a broken report of the PC's watcher, each: no speed test and no training begins; an alarm at 5 min and no pause before 15; then a pause that ends 5 min after the watcher is back, and that a use of the PC or the button takes over; a short gap or a PC that slept does nothing; the speed test ends; 3 kinds of silence in 3 places, 9 starts refused
- **On the real games** (`--stage look`, on the Mac, at the commit that trained): passed, with 0 numbers that differ from the older code when the agent fires by itself, 0 steps paid otherwise than the stored rule, and 0 decisions without the shot when it is held.
- **The pause with a made-up watcher, on the PC's card:** passed. **With the PC's own watcher and a real full screen it hasn't been run with this code:** Zoey put that test off on 2026-12-27.
- **games.csv against the run's own reading, and against the plan's numbers of the old agents:** `analysis/reading.py` stops if the ships lost a minute differ.

## Deviations from the plan

- **The live test of the pause was put off,** as the plan says, and the training began without it. The training's own records say so.
- **The whole time was about 7.3 hours, against a budget of 6:** 3.3 of training, 0.6 of checks on the PC, 1.7 of test games on the Mac, most of them beside the training, 0.7 for the free check, 0.7 of checks on the Mac, and 0.3 for the unplanned games. The plan's own upper estimates already add up to 7.2.
- **200 games weren't planned:** the old agents' at 20M frames with the shot held. They are named as such, and the reading was there before them.
- **results.json is marked exploratory,** since the training isn't repeated (plan.md, "Tolerances"). Its `inputs` are those of the commit that trained. `env` lists the Mac's packages, where the test games ran.

## Figures

Every graph of the live page, with its axes. The agents that had to learn to fire are grey.

![The test games](figures/tests.png)

![The newest test games by shot level](figures/newest.png)

![The training](figures/training.png)

![What a game earns, and shooting, bombs and power-ups](figures/pay-and-hands.png)

![The run itself](figures/run.png)

## Reproduce

```sh
python3 experiments/2026-12-28-gunhed-auto-fire/analysis/reading.py
uv run --with matplotlib==3.10.3 experiments/2026-12-28-gunhed-auto-fire/analysis/figures.py
```

That writes this page, results.json and the figures again from the numbers kept beside them, in seconds. The training isn't repeated. The checks are `./run.sh --smoke`, about 16 minutes on the Mac, and `./run.sh --stage look --data-dir <the harness's data folder> --rom-dir <the ROMs>`, about 12 minutes, with the plan's tolerances: `single_game_differences` 0, `reward_differences` 0 and `unheld_decisions` 0.

The look passed at the commit that trained. Main has since moved to a newer version of the game harness (`lib/gthrl/check.sh`: 664eaab2, with the same emulator cores, in place of 993122e2); with that one only the smoke has been run.

## Notes

- **Training:** no fault and no restart. One pause of 16 seconds, to try the two buttons on the PC: the card was clear in 3 seconds and no iteration was lost. No downloads.
- **Early stop:** read at 02:42, while agents 3 and 4 were already training. The first two agents' mean was 1.12 and the stop needed 1.40, so it went on.
- **Test games:** 800 of the new agents, none cut off at 10 minutes, the shot held in every decision.
