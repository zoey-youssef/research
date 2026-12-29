# two-games-let-go - can the teachers go, slowly, without the skill going with them?: results

**By the plan's marks the skill stays in Gunhed, but only just, at the limit because of agent 2, and is unclear in Gunbird.** The pull had been gone for 4M frames of each game.

- **Gunhed:** agent 1 plays about as well as its twin that kept its teachers. Agent 2 loses 17% more ships and reaches the first mini-boss in 30 games instead of 47.5, exactly the plan's limit.
- **Gunbird:** both agents lose more ships, and one of the two hardly passes stage 1 any more.

**For the three-game run the plan says: keep the pull at a quarter to the end.** Letting go can be tried from its stored end. Zoey decides.

Agents 1 and 2, each the mean of its last two networks, at 29M and 29.5M frames of each game, 100 test games a network. Fewer ships lost is better.

|  | Let go | Pull kept | Let go against kept | The plan asks for | Reading |
|---|---|---|---|---|---|
| **Gunbird**, ships lost a minute in stage 1 | 1.56, 1.45 | 1.21, 1.16 | **1.26 times** | under 1.20 times | **unclear** |
| Gunbird, games past stage 1 | 3, 15.5 | 26.5, 39.5 |  | at least 8, both agents |  |
| **Gunhed**, ships lost a minute | 1.06, 1.19 | 1.02, 1.02 | **1.10 times** | under 1.20 times | **stays, at the limit** |
| Gunhed, games that reach the first mini-boss | 44.5, 30 | 46.5, 47.5 |  | at least 30, both agents |  |

- **"Stays" in Gunhed hangs on agent 2.** It reaches the mini-boss in 35 games at 29M and in 25 at 29.5M. One game fewer and Gunhed would read "unclear", and so would the whole. The pair's 1.10 times hides the difference: agent 1 is at 1.03, agent 2 at 1.17.
- **Gunhed's level isn't a high one.** A ship that never moves and only shoots loses 1.00 ships a minute and reaches the mini-boss in 74 of 100 games. Gunbird is the better evidence for good play, and it is the one that suffers.
- **Two agents a side** give a lead, not a finding.

**One of the plan's checks failed.** Up to 20.5M frames of each game both sides have the same pull, so the plan expects the same network, number by number. Agent 2's are the same. Agent 1's aren't: its two sides part at 20M, in the first update, by less than a thousandth in each number noted. No mark uses this check, but for agent 1 "the pull is all that differs" isn't exactly true. The cause isn't known; more under [Deviations](#deviations-from-the-plan).

![Ships lost a minute in training and in the test games, and the distance to the teachers, for both games](figures/answer.png)

Experiment `2026-12-29-two-games-let-go`. Two agents (seeds 1 and 2) go on from 20M to 29.5M frames of each game, once with the pull falling to 0 between 20.5M and 25.5M and once with it kept at a quarter. Trained on 2026-12-29 at research `3ad1fb04`, exploratory. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json). Written by [analysis/reading.py](analysis/reading.py).

## The marks

### 1. Does the skill stay?

Each network by itself, at 29M, 29.5M; agent 1 before the semicolon, agent 2 after it:

|  | Let go | Pull kept | The same agents at 20M |
|---|---|---|---|
| Gunbird, ships lost a minute in stage 1 | 1.58, 1.53; 1.70, 1.20 | 1.23, 1.20; 1.21, 1.12 | 1.24; 1.50 |
| Gunbird, games past stage 1 | 5, 1; 4, 27 | 24, 29; 35, 44 | 20; 16 |
| Gunhed, ships lost a minute | 1.07, 1.05; 1.16, 1.22 | 1.04, 1.01; 1.03, 1.01 | 1.07; 1.00 |
| Gunhed, games that reach the mini-boss | 42, 47; 35, 25 | 47, 46; 45, 50 | 50; 41 |
| Gunhed, games past the mini-boss | 4, 6; 1, 0 | 4, 2; 5, 4 | 5; 1 |

- **Ships lost, let go against kept:** Gunbird 126% (119 to 134%), Gunhed 110% (106 to 114%). The ranges are 95%, for luck in the test games alone, not for luck between agents or between networks.
- **In Gunbird the ships part fails and agent 1 rarely passes stage 1; agent 2 passes it often enough.** "Goes" needs both agents to fail there, so it is "unclear".
- **Agent 2 swings:** past stage 1 in 4 games at 29M and in 27 at 29.5M. Its mean over the two networks is about where it was at 20M, while the same agent with the pull kept got better. Agent 1 let go is worse than it was at 20M: 1.56 ships a minute against 1.24, and 3 games past stage 1 against 20.
- **By the plan's odds** this reading comes out in 59 to 62% of cases if only Gunbird loses half of its lead, in 23 to 25% if only Gunbird goes as it did before, in 13% if both lose a quarter, and in 8 to 11% if nothing is lost.

### 2. Is letting go better?

**Not read.** It needs at most 0.85 times the kept pair's ships in a game; here it is 1.26 and 1.10 times.

### 3. Does the restart itself change anything?

**No: the agents go on as before.** Ships lost a minute in the kept agents' own training games, 2M frames before and after the restart:

|  | Before, agents 1 and 2 | After | Allowed change |
|---|---|---|---|
| Gunbird | 1.29, 1.45 | 1.30, 1.36 | 15% |
| Gunhed | 1.07, 1.02 | 1.03, 1.00 | 10% |

## Against the teachers themselves

For information, no mark reads it. The teachers are the 80M agents that learned one game each, one network a teacher, played on the same 100 starts:

|  | Teachers 1 and 2 | Pull kept, agents 1 and 2 | Let go, agents 1 and 2 |
|---|---|---|---|
| Gunbird, ships lost a minute in stage 1 | 1.32, 1.33 | 1.21, 1.16 | 1.56, 1.45 |
| Gunbird, games past stage 1 | 27, 13 | 26.5, 39.5 | 3, 15.5 |
| Gunhed, ships lost a minute | 0.93, 1.01 | 1.02, 1.02 | 1.06, 1.19 |
| Gunhed, games that reach the mini-boss | 54, 55 | 46.5, 47.5 | 44.5, 30 |

In Gunbird the pair that kept its teachers now loses about 10% fewer ships than the teachers themselves (1.21 and 1.16 against 1.32 and 1.33, on the same 100 starts) and passes stage 1 in 26.5 and 39.5 of 100 games against 27 and 13. That is within what two agents trained alike can differ by, so it is a hint, not a finding. By the last plan's mark (at most 1.13) they are level.

## What happens as the pull goes

No mark reads this. The numbers are from the training's own games, played while the agents change. Let go / kept, means of both agents:

| Frames of each game | The pull, let go | Gunbird, ships lost a minute in stage 1 | Gunhed, ships lost a minute | Gunbird, distance to the teachers | Gunhed, distance to the teachers |
|---|---|---|---|---|---|
| 20M to 21M | a quarter | 1.32 / 1.31 | 1.03 / 1.01 | 23% / 24% | 20% / 21% |
| 21M to 23M | falling | 1.34 / 1.34 | 1.05 / 1.03 | 24% / 23% | 24% / 23% |
| 23M to 25M | falling | 1.34 / 1.34 | 1.03 / 1.01 | 29% / 22% | 34% / 22% |
| 25M to 26M | reaches 0 at 25.5M | 1.57 / 1.25 | 1.06 / 1.03 | 48% / 20% | 58% / 21% |
| 26M to 28M | 0 | 1.47 / 1.27 | 1.16 / 1.03 | 71% / 21% | 107% / 21% |
| 28M to 29.5M | 0 | 1.52 / 1.23 | 1.17 / 1.01 | 82% / 21% | 125% / 21% |

- **They soon stop playing like their teachers.** The distance says how differently they press the buttons; 100% is as far away as even buttons would be. The plan calls up to 35% close and 40% or more their own way. It says nothing about how well they play.
- **When more ships are lost differs by game.** In Gunbird from about 25M on, when the pull is nearly or wholly gone. In Gunhed later: agent 1 only after 27M, about 1.5M frames after the pull was gone, and agent 2 clearly only in the last half million frames, at 1.20.
- **The three early looks** let the pair go on: 1.07 and 1.03, then 1.27 and 1.06, then 1.24 and 1.12 ships a minute in Gunhed, agents 1 and 2. It stops if both lose 1.25 or more. They look at Gunhed only.
- **They don't park more in Gunhed.** In the test games the ship stays where it is in 17 to 23% of steps let go and 19 to 21% kept, and no stay within 16 pixels is longer than 10 and 11 seconds.

## What this can't say

- **Whether the skill would last longer.** They were alone for 4M frames of each game, and agent 2 was getting worse in Gunhed at the end.
- **Why Gunbird suffers and Gunhed less.** Nothing here tests it.
- **Whether a slower fall, or a later one, would do better.** One schedule was tried.
- **Anything about new agents.** These are the same two seeds, two agents a side.
- **Whether Gunhed's level is good play.** It is about a parked ship's.

## Verdicts

| Claim | Verdict | Evidence |
|---|---|---|

No claim is under test.

## Metrics

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| ships_per_min[gunbird, let-go, agent 1, 29M] | 1.58 | lost ships a minute of play | 100 | [1.496, 1.666] at 0.95 |
| return[gunbird, let-go, agent 1, 29M] | 22.32 | reward of a game | 100 | [21.31, 23.57] at 0.95 |
| score[gunbird, let-go, agent 1, 29M] | 2.675e+04 | points a game | 100 | [2.549e+04, 2.806e+04] at 0.95 |
| reached_boss[gunbird, let-go, agent 1, 29M] | 100 | games | 100 |  |
| past_stage_1[gunbird, let-go, agent 1, 29M] | 5 | games | 100 |  |
| cut_off[gunbird, let-go, agent 1, 29M] | 0 | games | 100 |  |
| ships_per_min[gunbird, let-go, agent 1, 29.5M] | 1.533 | lost ships a minute of play | 100 | [1.475, 1.593] at 0.95 |
| return[gunbird, let-go, agent 1, 29.5M] | 21.75 | reward of a game | 100 | [21.37, 22.38] at 0.95 |
| score[gunbird, let-go, agent 1, 29.5M] | 2.633e+04 | points a game | 100 | [2.525e+04, 2.749e+04] at 0.95 |
| reached_boss[gunbird, let-go, agent 1, 29.5M] | 100 | games | 100 |  |
| past_stage_1[gunbird, let-go, agent 1, 29.5M] | 1 | games | 100 |  |
| cut_off[gunbird, let-go, agent 1, 29.5M] | 0 | games | 100 |  |
| ships_per_min[gunbird, let-go, agent 2, 29M] | 1.698 | lost ships a minute of play | 100 | [1.593, 1.808] at 0.95 |
| return[gunbird, let-go, agent 2, 29M] | 21.76 | reward of a game | 100 | [20.81, 22.91] at 0.95 |
| score[gunbird, let-go, agent 2, 29M] | 2.969e+04 | points a game | 100 | [2.816e+04, 3.129e+04] at 0.95 |
| reached_boss[gunbird, let-go, agent 2, 29M] | 98 | games | 100 |  |
| past_stage_1[gunbird, let-go, agent 2, 29M] | 4 | games | 100 |  |
| cut_off[gunbird, let-go, agent 2, 29M] | 0 | games | 100 |  |
| ships_per_min[gunbird, let-go, agent 2, 29.5M] | 1.196 | lost ships a minute of play | 100 | [1.095, 1.301] at 0.95 |
| return[gunbird, let-go, agent 2, 29.5M] | 28.63 | reward of a game | 100 | [26.48, 30.92] at 0.95 |
| score[gunbird, let-go, agent 2, 29.5M] | 3.754e+04 | points a game | 100 | [3.596e+04, 3.926e+04] at 0.95 |
| reached_boss[gunbird, let-go, agent 2, 29.5M] | 100 | games | 100 |  |
| past_stage_1[gunbird, let-go, agent 2, 29.5M] | 27 | games | 100 |  |
| cut_off[gunbird, let-go, agent 2, 29.5M] | 0 | games | 100 |  |
| ships_per_min[gunbird, kept, agent 1, 29M] | 1.229 | lost ships a minute of play | 100 | [1.144, 1.315] at 0.95 |
| return[gunbird, kept, agent 1, 29M] | 26.44 | reward of a game | 100 | [24.65, 28.32] at 0.95 |
| score[gunbird, kept, agent 1, 29M] | 2.552e+04 | points a game | 100 | [2.461e+04, 2.647e+04] at 0.95 |
| reached_boss[gunbird, kept, agent 1, 29M] | 100 | games | 100 |  |
| past_stage_1[gunbird, kept, agent 1, 29M] | 24 | games | 100 |  |
| cut_off[gunbird, kept, agent 1, 29M] | 0 | games | 100 |  |
| ships_per_min[gunbird, kept, agent 1, 29.5M] | 1.198 | lost ships a minute of play | 100 | [1.104, 1.293] at 0.95 |
| return[gunbird, kept, agent 1, 29.5M] | 28.43 | reward of a game | 100 | [26.25, 30.79] at 0.95 |
| score[gunbird, kept, agent 1, 29.5M] | 2.713e+04 | points a game | 100 | [2.617e+04, 2.812e+04] at 0.95 |
| reached_boss[gunbird, kept, agent 1, 29.5M] | 100 | games | 100 |  |
| past_stage_1[gunbird, kept, agent 1, 29.5M] | 29 | games | 100 |  |
| cut_off[gunbird, kept, agent 1, 29.5M] | 0 | games | 100 |  |
| ships_per_min[gunbird, kept, agent 2, 29M] | 1.212 | lost ships a minute of play | 100 | [1.095, 1.337] at 0.95 |
| return[gunbird, kept, agent 2, 29M] | 29.12 | reward of a game | 100 | [27.01, 31.4] at 0.95 |
| score[gunbird, kept, agent 2, 29M] | 3.832e+04 | points a game | 100 | [3.662e+04, 4.01e+04] at 0.95 |
| reached_boss[gunbird, kept, agent 2, 29M] | 100 | games | 100 |  |
| past_stage_1[gunbird, kept, agent 2, 29M] | 35 | games | 100 |  |
| cut_off[gunbird, kept, agent 2, 29M] | 0 | games | 100 |  |
| ships_per_min[gunbird, kept, agent 2, 29.5M] | 1.117 | lost ships a minute of play | 100 | [1.002, 1.247] at 0.95 |
| return[gunbird, kept, agent 2, 29.5M] | 31.57 | reward of a game | 100 | [29.1, 34.18] at 0.95 |
| score[gunbird, kept, agent 2, 29.5M] | 3.78e+04 | points a game | 100 | [3.614e+04, 3.956e+04] at 0.95 |
| reached_boss[gunbird, kept, agent 2, 29.5M] | 99 | games | 100 |  |
| past_stage_1[gunbird, kept, agent 2, 29.5M] | 44 | games | 100 |  |
| cut_off[gunbird, kept, agent 2, 29.5M] | 0 | games | 100 |  |
| let_go_over_kept[gunbird] | 1.263 | share of the kept pair's ships lost a minute | 4 | [1.191, 1.339] at 0.95 |
| ships_per_min[gunhed, let-go, agent 1, 29M] | 1.069 | lost ships a minute of play | 100 | [1.011, 1.136] at 0.95 |
| return[gunhed, let-go, agent 1, 29M] | 57.17 | reward of a game | 100 | [51.56, 62.42] at 0.95 |
| score[gunhed, let-go, agent 1, 29M] | 3.574e+04 | points a game | 100 | [3.053e+04, 4.121e+04] at 0.95 |
| reached_mini_boss[gunhed, let-go, agent 1, 29M] | 42 | games | 100 |  |
| past_mini_boss[gunhed, let-go, agent 1, 29M] | 4 | games | 100 |  |
| past_stage_1[gunhed, let-go, agent 1, 29M] | 0 | games | 100 |  |
| cut_off[gunhed, let-go, agent 1, 29M] | 0 | games | 100 |  |
| ships_per_min[gunhed, let-go, agent 1, 29.5M] | 1.049 | lost ships a minute of play | 100 | [0.9939, 1.111] at 0.95 |
| return[gunhed, let-go, agent 1, 29.5M] | 59 | reward of a game | 100 | [53.48, 64.55] at 0.95 |
| score[gunhed, let-go, agent 1, 29.5M] | 4.155e+04 | points a game | 100 | [3.522e+04, 4.783e+04] at 0.95 |
| reached_mini_boss[gunhed, let-go, agent 1, 29.5M] | 47 | games | 100 |  |
| past_mini_boss[gunhed, let-go, agent 1, 29.5M] | 6 | games | 100 |  |
| past_stage_1[gunhed, let-go, agent 1, 29.5M] | 0 | games | 100 |  |
| cut_off[gunhed, let-go, agent 1, 29.5M] | 0 | games | 100 |  |
| ships_per_min[gunhed, let-go, agent 2, 29M] | 1.155 | lost ships a minute of play | 100 | [1.115, 1.2] at 0.95 |
| return[gunhed, let-go, agent 2, 29M] | 64.75 | reward of a game | 100 | [60.08, 69.13] at 0.95 |
| score[gunhed, let-go, agent 2, 29M] | 5.172e+04 | points a game | 100 | [4.585e+04, 5.726e+04] at 0.95 |
| reached_mini_boss[gunhed, let-go, agent 2, 29M] | 35 | games | 100 |  |
| past_mini_boss[gunhed, let-go, agent 2, 29M] | 1 | games | 100 |  |
| past_stage_1[gunhed, let-go, agent 2, 29M] | 0 | games | 100 |  |
| cut_off[gunhed, let-go, agent 2, 29M] | 0 | games | 100 |  |
| ships_per_min[gunhed, let-go, agent 2, 29.5M] | 1.219 | lost ships a minute of play | 100 | [1.165, 1.28] at 0.95 |
| return[gunhed, let-go, agent 2, 29.5M] | 58.93 | reward of a game | 100 | [54.08, 63.61] at 0.95 |
| score[gunhed, let-go, agent 2, 29.5M] | 4.561e+04 | points a game | 100 | [3.933e+04, 5.182e+04] at 0.95 |
| reached_mini_boss[gunhed, let-go, agent 2, 29.5M] | 25 | games | 100 |  |
| past_mini_boss[gunhed, let-go, agent 2, 29.5M] | 0 | games | 100 |  |
| past_stage_1[gunhed, let-go, agent 2, 29.5M] | 0 | games | 100 |  |
| cut_off[gunhed, let-go, agent 2, 29.5M] | 0 | games | 100 |  |
| ships_per_min[gunhed, kept, agent 1, 29M] | 1.044 | lost ships a minute of play | 100 | [0.9848, 1.113] at 0.95 |
| return[gunhed, kept, agent 1, 29M] | 57.55 | reward of a game | 100 | [51.73, 63.17] at 0.95 |
| score[gunhed, kept, agent 1, 29M] | 3.264e+04 | points a game | 100 | [2.829e+04, 3.699e+04] at 0.95 |
| reached_mini_boss[gunhed, kept, agent 1, 29M] | 47 | games | 100 |  |
| past_mini_boss[gunhed, kept, agent 1, 29M] | 4 | games | 100 |  |
| past_stage_1[gunhed, kept, agent 1, 29M] | 0 | games | 100 |  |
| cut_off[gunhed, kept, agent 1, 29M] | 0 | games | 100 |  |
| ships_per_min[gunhed, kept, agent 1, 29.5M] | 1.006 | lost ships a minute of play | 100 | [0.9538, 1.064] at 0.95 |
| return[gunhed, kept, agent 1, 29.5M] | 60.34 | reward of a game | 100 | [54.58, 65.74] at 0.95 |
| score[gunhed, kept, agent 1, 29.5M] | 3.505e+04 | points a game | 100 | [3.076e+04, 3.943e+04] at 0.95 |
| reached_mini_boss[gunhed, kept, agent 1, 29.5M] | 46 | games | 100 |  |
| past_mini_boss[gunhed, kept, agent 1, 29.5M] | 2 | games | 100 |  |
| past_stage_1[gunhed, kept, agent 1, 29.5M] | 0 | games | 100 |  |
| cut_off[gunhed, kept, agent 1, 29.5M] | 0 | games | 100 |  |
| ships_per_min[gunhed, kept, agent 2, 29M] | 1.026 | lost ships a minute of play | 100 | [0.9867, 1.073] at 0.95 |
| return[gunhed, kept, agent 2, 29M] | 64.86 | reward of a game | 100 | [59.54, 69.93] at 0.95 |
| score[gunhed, kept, agent 2, 29M] | 6.61e+04 | points a game | 100 | [5.767e+04, 7.5e+04] at 0.95 |
| reached_mini_boss[gunhed, kept, agent 2, 29M] | 45 | games | 100 |  |
| past_mini_boss[gunhed, kept, agent 2, 29M] | 5 | games | 100 |  |
| past_stage_1[gunhed, kept, agent 2, 29M] | 0 | games | 100 |  |
| cut_off[gunhed, kept, agent 2, 29M] | 0 | games | 100 |  |
| ships_per_min[gunhed, kept, agent 2, 29.5M] | 1.008 | lost ships a minute of play | 100 | [0.9752, 1.046] at 0.95 |
| return[gunhed, kept, agent 2, 29.5M] | 69.26 | reward of a game | 100 | [64.61, 73.83] at 0.95 |
| score[gunhed, kept, agent 2, 29.5M] | 7.525e+04 | points a game | 100 | [6.664e+04, 8.392e+04] at 0.95 |
| reached_mini_boss[gunhed, kept, agent 2, 29.5M] | 50 | games | 100 |  |
| past_mini_boss[gunhed, kept, agent 2, 29.5M] | 4 | games | 100 |  |
| past_stage_1[gunhed, kept, agent 2, 29.5M] | 0 | games | 100 |  |
| cut_off[gunhed, kept, agent 2, 29.5M] | 0 | games | 100 |  |
| let_go_over_kept[gunhed] | 1.1 | share of the kept pair's ships lost a minute | 4 | [1.062, 1.139] at 0.95 |
| untaught_differences | 0 | values | 24 |  |
| single_game_differences | 0 | values | 48 |  |
| pay_on_covered_ground | 0 | steps | 47830 |  |
| reward_differences | 0 | steps | 104512 |  |
| entry_differences | 0 | reads | 104512 |  |

## Checks

- checks.check_arms (reference, planted fault): the same buttons through both arms give the same memory, pictures, pay and counts after every 4 frames of whole made-up games; another button in one arm is noticed; the trainer's stack holds the pictures of now and 2, 4 and 6 frames ago, oldest first, and a game's first picture fills it; a last ship lost inside 4 frames still gets all 4 played and counted, in both arms; 24 games and 2436 comparisons without a difference; 183 stacks picture by picture; 29 of 40 games lost inside 4 frames
- checks.check_blind (reference, planted fault): the shuffled one chooses every button as often as the agent did; the displaced one plays stretches of the agent's other games in their order, never of the same one; and in a made-up test that only looking can solve, an agent that looks gets more than 500 further than both versions of itself, and one that only has habits doesn't; new ground with and without looking: 6212 and [169, 156] for the one that looks, 160 and [156, 171] for the one that doesn't
- checks.check_control (reference, planted fault): whole random games and a short training of both frame rates, by this code and by power-habit's (a game as Gunbird) and gunhed-color's (one as Gunhed): the same pictures, pay, counts, losses and weights, bit for bit; and one network on two games, with teachers of weight 0, against the untaught build, which a weight of 0.001 is told from; and with a pull that falls to a floor of 0 against the stored taught build, which this plan's floor equals up to where the line reaches it, and not after; and with the pull kept, from one and the same saved state, against the code whose stored states this experiment goes on from, which the slow fall equals up to its first iteration, and not after; toy: 8 games and 24 iterations without a difference; toy-back: 8 games and 24 iterations without a difference; two games at weight 0: 24 iterations without a difference from the untaught build; a pull with a floor of 0: 24 iterations without a difference from the stored taught build; with a quarter, none before the line reaches it; on from one saved state with the pull kept: 24 iterations without a difference from the code of the stored states; the slow fall, none before it begins
- checks.check_course (hand-worked): the learning rate at the start, half way, at 80M frames and long after; a bonus that falls by the same factor every frame, a second change inside the first; what a pause's command refuses; whose turn it is, from the start to runs without an end; 15 values, 10 refusals and 6 line-ups
- checks.check_games (hand-worked): ships lost a minute from games of different lengths, by part and stage; the games that reach and pass the mini-boss and area 1's boss, the share of play there and the games cut off; which snapshots are played, the normal games of all before those without looking; a snapshot that was made again is played again; the places of a game's lost ships on the way to its furthest point; the sums, 3 snapshots in order, and without looking only when asked for, 2 videos, the places of 3 lost ships
- checks.check_ground (reference, hand-worked, planted fault): whole games of the made-up game that sets ships back: the pay of every step is what the rule gives for the stored game, nothing is paid on covered ground, a stop never pays more than its best try scored, nor over 100 steps; a ship lost while the stage moves, half-way in the mini-boss, at its end and after it; a better try is paid for what it adds; a ship that comes back in place goes on; a rule without the furthest point is noticed; 6 made-up cases, 3476 steps of whole games, 1636 of them on covered ground, 44 stops
- checks.check_learner (reference, planted fault): each picture is taught by its own game's teacher, whose part goes into that game's gradient before its cut; a teacher that is the student pulls with nothing; the step of two games is the mean of the gradients that each gives alone, and one gradient for both is another; a minibatch in two halves has the gradient of one piece, and halves normalised by themselves don't; a saved and loaded run goes on bit for bit in both arms; the learning rate and the bonus are the plan's at every iteration, and a change of course begins at its frame; what is only measured changes nothing, the distance to teachers that no longer pull included; from one saved state both sides are one network, optimizer and random state while their pulls are equal, and not after; the arms' settings are equal per frame of play; on cpu: a stored teacher's outputs are the stored ones within 0; a minibatch in two halves has the gradient of one piece within 5e-07 of its length; a loaded run goes on as the one that stayed: bit for bit, bit for bit, bit for bit, bit for bit; a change of course begins at its frame; measuring the entropy's and the gradient's parts left the weights as they were, bit for bit; two games' step is the mean of each one's own within 8e-07 of its length (one gradient for both: 0.072); a loaded run of two games goes on bit for bit; each picture has its own game's teacher; the taught step is by hand within 9e-07; the student as its own teacher: a distance of 0; a loaded run goes on bit for bit from the falling pull to its floor; both sides are one, bit for bit, while their pulls are equal, and 0.0012 apart after; measuring the distance to the teachers changes no bit
- checks.check_let_go (hand-worked, planted fault): the weight at every turn of the line on both sides; a stored state that is damaged, another one, or has a gap in its log is refused, and one that was cut off while it was copied is copied again; the early stop on both sides of its mark, for one agent and for both, from the right game and only from play without a pull, once at each look, and the other side's end after it; the end after 6 hours of work, with every earlier attempt counted once; one bit between the sides is seen, and a pause is named; the marks on both sides of each limit and on the stored runs' numbers, no "stays" after an earlier end, and a network that hasn't come whole is waited for by its name, never read as an early end; the pull at 7 frames on both sides; 10 pairs of logs, 3 courses of the early stop; one bit between the sides is seen; 9 spoilt starts are refused; 16 cases of the marks, 7 of the restart, and both stored runs
- checks.check_meters (hand-worked): presses, bombs, power-ups and lost ships of a made-up game as counted by hand, by part and by stage; a bomb without its button isn't a bomb used, a new ship's stock isn't a bomb found; the reward pays every clear 10, also after a boss that wasn't killed, and distance and scoring after it; a game of 12 units and one of 58
- checks.check_put_off (planted fault): the gate before the card takes a live pause test that somebody put off, says that it hasn't passed and keeps it for the records; without who, when, words or what was seen it is refused, as is a made-up test that was put off, is of other code or wasn't on the card; a live test that was put off is taken and said; 20 others aren't
- checks.check_reading (hand-worked, planted fault): the 20M rule stops random play and lets one good agent go on; every reading on both sides of its marks, the still ship's among them; the return of the training games before a snapshot; hiding, in the test games and in training; a pair is read only at the end, once both agents' games are there; a stop reaches the scheduler, and only the stopped pair ends; levels, power-ups, ships and bombs of a made-up trace as counted by hand; 40 cases of the marks, a stop on its way, a made-up trace
- checks.check_same (reference, planted fault): every setting equals 2026-12-26-gunhed-color's but the games, the saves, the end and the test games' marks, and a changed one is noticed; a card that Zoey's game fills before the watcher sees it, on both sides of the time limit; 0 changed settings, 3 full cards
- checks.check_shared (hand-worked, planted fault): each game's gradient apart in the time log, on a made-up card; the measuring takes every practice game, in two halves that share none, where the old choice left out half; games whose buttons differ are refused; the groups of environments play the games in turn; the policy has one head and no input for the game; the time of each game's gradient, the places measured, and each game's stretches
- checks.check_tail (reference): the last rows, and a log cut back to an iteration, against reading the whole file, at every block size, with a torn last line, empty and missing files, rows longer than a block, several rows an iteration and headers without one; a cut log goes on without a gap or a repeat; 1202 cases
- checks.check_teaching (hand-worked, planted fault): the weight at the start, half way and from the floor on, as the training is given it; both 80M agents or both 40M ones, never one of each, also when a file is cut off or missing; teachers that load, and others that don't give their outputs or come for other games; the early look on both sides of its limit; one run that fails only gives an alarm, a game that fails in both runs pauses them, once, and doesn't take over from another pause; the pull comes to its floor at 12M frames, which are 3M decisions; the rule with whole, cut off, spoilt and missing files; the early look on both sides; an alarm for one run, a pause when a game fails in both
- checks.check_truth (reference, hand-worked): the returns against the sum written out; made-up games cut into rollouts anywhere give the score computed on whole games, and that of their steps on covered ground apart; a perfect critic scores 1, one off by a constant scores 1 with that bias, one that says the mean scores 0; an unfinished game counts for nothing; the learner hands over its own rollouts; 35 games in 15 rollouts
- checks.check_unheard (planted fault): a missing, an old and a broken report of the PC's watcher, each: no speed test and no training begins; an alarm at 5 min and no pause before 15; then a pause that ends 5 min after the watcher is back, and that a use of the PC or the button takes over; a short gap or a PC that slept does nothing; the speed test ends; 3 kinds of silence in 3 places, 9 starts refused
- **Both sides equal at 20.5M: failed for agent 1,** passed for agent 2. See the deviations.
- **On the real games** (`--stage look`, on the Mac, at the commit that trained, before the training): passed. No difference to the untaught build with the pull at weight 0, none to the single-game code in 48 new games, and none between this harness and the older one of the stored runs in 48 kept games.
- **The speed test on the PC's card:** passed, 1,248 decisions a second, 98% of the stored pair's; the limit was 80%. Card 8.0 GB of at most 9. A trainer that was killed came back by itself.
- **The pause with a made-up watcher, on the PC's card:** passed. **Both pause buttons,** in a start of the training that was then set aside: passed. **With a real full screen the return to the card hasn't been seen;** that test was put off. No pause came during this training.

## Deviations from the plan

Nothing in the training, the pull or the marks changed after the approval.

- **Agent 1's two sides weren't equal at 20.5M.** The check compares the networks where the pulls begin to differ; neither run had been paused.
  - **What differed:** the start, the settings and the counts of the first games were the same. After the first update (iteration 4884) the critic's loss was 2.4832165 let go and 2.4832222 kept, the length of the gradient 12.93759 and 12.93821: apart from the 6th and from the 5th digit on. The difference then grew.
  - **How often:** eight starts began from these two stored agents that day, in the speed test, the trial of the buttons and the training. Agent 1's let-go start gave the same first update all three times, and agent 2's all four are the same. Only the kept start of agent 1 differs. The numbers are in results.json, `first_update`.
  - **What it touches:** both of agent 1's runs are whole and had the planned pull. They part at 20M instead of 20.5M, so some of agent 1's gap could come from that; how much isn't known. No mark uses the check.
  - **The cause isn't known.** Convolution algorithms weren't chosen by timing (cudnn's benchmark mode is off). But the training doesn't ask for repeatable arithmetic on the card either, so equal numbers were never guaranteed, though the plan counted on them. Whether the PC logged a memory or disk error that day couldn't be read.
- **The budget table was made more exact after the approval,** before the training: it now names the trial of the pause buttons, with 5 minutes more at worst.
- **results.json is marked exploratory,** since the training isn't repeated (plan.md, "Budget"). Its `inputs` are those of the commit that trained. `env` lists the Mac's packages, where the test games ran; the PC's come from the same requirements.txt.

## Figures

One, near the top of the page. The other graphs of the plan (how far the games get, the pay, the shots and moves, and every graph of the earlier runs) are on a progress page outside the repo.

## Reproduce

```sh
python3 experiments/2026-12-29-two-games-let-go/analysis/reading.py
uv run --with matplotlib==3.10.3 experiments/2026-12-29-two-games-let-go/analysis/figures.py
```

That writes this page, results.json and the figure again from the numbers kept beside them, in seconds. The training isn't repeated. The checks are `./run.sh --smoke` and `./run.sh --stage look --data-dir <the harness's data folder> --rom-dir <the ROMs>`, about 9 minutes, with the plan's tolerances: `single_game_differences` 0 and `untaught_differences` 0.

## Notes

- **On the PC:** 4.6 of at most 6 hours: 29 minutes of checks and trials, 4.1 hours of training, no fault, no pause, no restart. Peak on the card 8.0 GB. No downloads.
- **Test games:** 1,600, 0 cut off at 10 minutes, about 3 hours on the Mac.
- **Kept for a follow-up,** on the PC, not in the repo: the networks, the optimizer and the random state of all four runs at 20.5M, 25.5M and 29.5M frames of each game.
