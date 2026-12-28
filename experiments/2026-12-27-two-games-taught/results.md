# two-games-taught - does one network learn Gunbird and Gunhed in fewer frames when our single-game agents teach it?: results

**By the plan's marks, teaching brought a gain in Gunbird: 24% fewer ships lost after 20M frames of the game, and frames saved: at least 20M with the plan's range for luck between agents, at least 6M with the wider one that we measured. In Gunhed the reading is "not readable": the pairs are level there.** Looked at only after the marks, and read by none of them: while it was taught, the pair was far ahead in Gunhed too, and it lost that after the teaching ended. Two agents a side give a lead, not a finding.

Ships lost a minute in 100 test games, after 20M frames of that game. Lower is better.

| Game | Taught, agents 1 and 2 | Untaught, agents 1 and 2 | Taught against untaught | The plan's reading |
|---|---|---|---|---|
| Gunbird, stage 1 | 1.69, 1.78 | 2.43, 2.12 | 76% (73 to 79%) | **A gain** |
| Gunhed | 1.51, 1.29 | 1.55, 1.30 | 98% (94 to 103%) | **Not readable** |

The ranges are 95%, for luck in the test games alone.

**By the plan's table this means: go on to 40M frames of each game, to see whether the lead lasts.** Zoey decides.

Four limits belong beside these numbers:

- **"Not readable" in Gunhed doesn't mean that teaching does nothing.** By the plan's table a true gain of 15% reads as one only 49% of the time, and one of 10% only 22%.
- **Our agents differ more than the plan assumed** (added after the results): the two agents of a pair lie 5 to 18% apart at 20M frames and 7 to 27% at 10M, not about 5.5%. So the mark reads "a gain" by chance alone in about 6% of cases a game (with the spread at 20M) to 9% (with all eight pairs), not in 1.5%; in at least one of the two games in about 13 to 18%. So few pairs hardly fix a spread. Gunbird's lead also shows at 10M frames and all through the training logs, but those are the same four agents.
- **The teachers' own training isn't counted:** 80M frames for each of the four.
- **Ships lost a minute is a weak measure in Gunhed.** A ship that never moves and only shoots loses 1.00 a minute, fewer than any agent in this table. That number has no range.

Experiment `2026-12-27-two-games-taught`, two agents (seeds 1 and 2) from scratch to 40M frames each, 20M of each game, trained on 2026-12-28 at research `361d9e96`, exploratory. Compared with the untaught pair of `2026-12-27-two-games` at equal frames. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json). Written by [analysis/reading.py](analysis/reading.py).

![Ships lost a minute in both games, in the test games and in training](figures/answer.png)

## The marks

A gain needs a mean at least 15% lower and both taught agents under both untaught ones. 20M decides; 10M is shown beside it.

| Game | Frames of it | Taught | Untaught | Taught against untaught | Reading |
|---|---|---|---|---|---|
| Gunbird | 10M | 1.66, 2.18 | 2.38, 2.56 | 78% (75 to 81%) | a gain |
| Gunbird | 20M | 1.69, 1.78 | 2.43, 2.12 | 76% (73 to 79%) | a gain |
| Gunhed | 10M | 1.47, 1.92 | 1.55, 1.35 | 117% (111 to 123%) | not readable |
| Gunhed | 20M | 1.51, 1.29 | 1.55, 1.30 | 98% (94 to 103%) | not readable |

- **Gunhed at 10M:** the taught pair is 17% worse on average. That comes from agent 2 (1.92); agent 1 lies between the untaught ones. It is 2M frames after the teachers' pull had ended; see below.
- **The teachers themselves** lose 1.32 and 1.33 in Gunbird and 0.93 and 1.01 in Gunhed. No taught agent was as good at 10M or 20M; at 5M three of the four numbers were close (below).

## Frames saved

After how many frames of a game was the untaught pair as good, less the frames the taught pair had? From the training logs. The plan's range lets two agents trained alike differ by 5.5%. That is too narrow, so the last column has the spread of all eight pairs, 14% (added after the results).

| Game | Frames of it | Agent | As good as after, by the plan's range | Frames saved, by the plan's range | Frames saved, by the measured spread |
|---|---|---|---|---|---|
| Gunbird | 10M | 1 | 40M to over 40M frames untaught | 30M or more | 16M or more |
| Gunbird | 10M | 2 | 26M to over 40M frames untaught | 16M or more | 8M or more |
| Gunbird | 20M | 1 | more than 40M frames untaught | 20M or more | 20M or more |
| Gunbird | 20M | 2 | 40M to over 40M frames untaught | 20M or more | 6M or more |
| Gunhed | 10M | 1 | 4M to 20M frames untaught | -6M to 10M | -6M to 14M |
| Gunhed | 10M | 2 | 6M to 24M frames untaught | -4M to 14M | -6M or more |
| Gunhed | 20M | 1 | 4M to 24M frames untaught | -16M to 4M | -16M to 4M |
| Gunhed | 20M | 2 | 4M to 24M frames untaught | -16M to 4M | -16M or more |

The untaught pair trained to 40M frames of each game, so "or more" is where its log ends. In Gunhed the untaught agents hardly change for long stretches, so a small difference in ships moves the range by many frames.

## When the pull ends (added after the marks were read)

No mark reads this section. The teachers' pull fell to 0 at 8M frames of each game.

**In Gunhed the taught pair played nearly as well as its teachers while it was taught, and lost that within 2M frames of the pull's end.** The test games at 5M frames were added to check what the training logs showed. 5M is the only network stored from the taught stretch, so it wasn't picked for its result. Networks are also stored at 15M; those weren't played.

| Ships lost a minute, 100 test games | Taught, 5M | Taught, 10M | Taught, 20M | Untaught, 10M | Untaught, 20M | Teachers |
|---|---|---|---|---|---|---|
| Gunbird | **1.34, 1.80** | 1.66, 2.18 | 1.69, 1.78 | 2.38, 2.56 | 2.43, 2.12 | 1.32, 1.33 |
| Gunhed | **1.07, 1.00** | 1.47, 1.92 | 1.51, 1.29 | 1.55, 1.35 | 1.55, 1.30 | 0.93, 1.01 |

The teachers are crossed: agent 1's teacher is the second number, agent 2's the first. In Gunhed at 5M each agent lost 6 and 8% more ships than its own teacher.

- **Gunhed:** at 5M they reached the first mini-boss in 46 and 43 of 100 games and got past it in 5 and 1; at 10M they reached it in 20 and 0, at 20M in 5 and 0.
- **Gunbird lost some too, but stayed ahead.** At 5M agent 1 was as good as the teachers, and the two got past stage 1 in 12 and 2 of 100 games. At 10M and 20M neither did.
- **There are no test games of the untaught pair at 5M.** In the training logs it lost 1.58 and 1.40 in Gunhed between 4M and 6M.

**What changes first,** from the training logs, agent 1 / agent 2. A rate in training isn't a test game's: the agent changes while it plays, and a window cuts games off. So compare along a row, not with the table above.

Gunhed:

| Frames of the game | 4M to 6M | 6M to 7M | 7M to 8M | 8M to 9M | 9M to 10M | 10M to 12M |
|---|---|---|---|---|---|---|
| Weight of the pull, mean | 0.39 | 0.19 | 0.07 | 0.00 | 0.00 | 0.00 |
| Distance to the teacher, share of even buttons' | 0.25 / 0.24 | 0.30 / 0.27 | 0.44 / 0.42 | - / - | - / - | - / - |
| Ships lost a minute | 1.08 / 1.02 | 1.14 / 1.04 | 1.19 / 1.03 | 1.47 / 1.14 | 1.58 / 1.51 | 1.43 / 1.60 |
| ... before the first mini-boss | 0.84 / 0.89 | 0.94 / 0.90 | 0.96 / 0.91 | 1.34 / 1.05 | 1.55 / 1.48 | 1.33 / 1.59 |
| ... at the first mini-boss | 1.60 / 1.54 | 1.73 / 1.81 | 1.84 / 1.46 | 2.15 / 2.31 | 2.47 / 2.73 | 2.06 / - |
| Share of the play at the first mini-boss | 0.28 / 0.19 | 0.24 / 0.15 | 0.25 / 0.20 | 0.15 / 0.08 | 0.03 / 0.02 | 0.12 / 0.01 |
| Return of a game | 58.4 / 69.2 | 55.9 / 68.8 | 55.7 / 73.2 | 40.0 / 67.1 | 26.9 / 40.0 | 38.2 / 29.7 |
| Randomness of move and shot | 2.52 / 2.53 | 2.54 / 2.52 | 2.51 / 2.50 | 2.40 / 2.40 | 2.41 / 2.34 | 2.28 / 2.43 |
| Shot held | 0.47 / 0.56 | 0.48 / 0.56 | 0.48 / 0.58 | 0.53 / 0.58 | 0.56 / 0.53 | 0.55 / 0.56 |
| Ships lost a minute, untaught pair | 1.58 / 1.40 | 1.88 / 1.34 | 1.48 / 1.50 | 1.36 / 1.44 | 1.53 / 1.41 | 1.48 / 1.38 |

Gunbird:

| Frames of the game | 4M to 6M | 6M to 7M | 7M to 8M | 8M to 9M | 9M to 10M | 10M to 12M |
|---|---|---|---|---|---|---|
| Weight of the pull, mean | 0.39 | 0.19 | 0.07 | 0.00 | 0.00 | 0.00 |
| Distance to the teacher, share of even buttons' | 0.24 / 0.33 | 0.28 / 0.36 | 0.38 / 0.46 | - / - | - / - | - / - |
| Ships lost a minute | 1.38 / 1.70 | 1.44 / 1.71 | 1.58 / 1.80 | 1.78 / 2.08 | 1.76 / 1.85 | 1.62 / 1.97 |
| ... before the first boss | 0.42 / 1.35 | 0.45 / 1.53 | 0.65 / 1.55 | 0.41 / 1.92 | 0.45 / 1.71 | 0.28 / 2.09 |
| ... at the first boss | 1.81 / 1.91 | 1.90 / 1.82 | 2.08 / 1.95 | 2.62 / 2.21 | 2.57 / 1.94 | 2.35 / 1.89 |
| Share of the play at the first boss | 0.68 / 0.63 | 0.67 / 0.62 | 0.65 / 0.62 | 0.62 / 0.55 | 0.62 / 0.60 | 0.65 / 0.57 |
| Return of a game | 23.7 / 21.7 | 23.0 / 21.8 | 21.8 / 21.1 | 20.8 / 20.3 | 20.7 / 20.8 | 20.7 / 20.6 |
| Randomness of move and shot | 2.14 / 2.42 | 2.18 / 2.42 | 2.22 / 2.43 | 2.12 / 2.23 | 1.91 / 2.13 | 1.73 / 2.06 |
| Shot held | 0.53 / 0.51 | 0.53 / 0.51 | 0.53 / 0.51 | 0.52 / 0.53 | 0.53 / 0.49 | 0.47 / 0.50 |
| Ships lost a minute, untaught pair | 2.63 / 2.62 | 2.58 / 2.49 | 2.55 / 2.50 | 2.43 / 2.62 | 2.41 / 2.55 | 2.37 / 2.62 |

The distance is measured only while the teachers pull, so there is none after 8M. In the last few iterations before that it was still growing: 0.77 / 0.61 in Gunhed and 0.61 / 0.63 in Gunbird.

- **First the choices move away from the teacher's,** while the pull still fades (6M to 8M). In Gunhed the agents hardly lose more ships yet.
- **Then, once the pull is gone** (from 8M in Gunhed for agent 1, a little later for agent 2), they lose more ships, both before the mini-boss and at it, and spend less of the play there.
- **Their own reward falls as well.** In Gunhed a training game's return went from 56 and 73 (7M to 8M) to 27 and 40 (9M to 10M). Nearly all of that is less new ground (54 and 69 to 30 and 41) and less scoring. So they didn't trade ships for more reward.
- **The shot changes little,** and they get a little surer of their moves, in Gunbird more than in Gunhed.
- **Why it happens is open.** The drop comes in both agents, at or soon after the pull's end, and from 10M to 20M neither gets back to its earlier level in any half million frames (at best 1.27 and 1.24, from 1.08 and 1.02). The untaught pair has swings too: its agent 1 went from 1.39 to 1.95 ships a minute between 5M and 6.5M, with no pull, but it was back at 1.41 by 8M. Only one fade was tried, so this shows no cause.

## Agent 2 in Gunhed at 10M (added after the marks were read)

It lost 1.92 ships a minute there and scored 7,648 a game, agent 1 1.47 and 18,698. Was it the shot? Read from the stored test games, 100 each; no mark reads it.

|  | Taught 1 | **Taught 2** | Untaught 1 | Untaught 2 | Alone 2, 10M | Teacher of taught 2 |
|---|---|---|---|---|---|---|
| Shot held, share of the decisions | 50% | 53% | 52% | 56% | 57% | 56% |
| Shot presses a second | 3.5 | 3.6 | 3.7 | 3.6 | 3.5 | 3.6 |
| Games that reach the level's second section | 42 | 9 | 34 | 63 | 9 | 99 |
| Ships lost in the first section | 56% | 92% | 67% | 40% | 90% | 6% |
| No direction pressed | 26% | 6% | 13% | 9% | 11% | 13% |
| Time in the bottom right corner | 40% | 66% | 50% | 33% | 73% | 86% |

- **It isn't the shot.** Agent 2 holds and presses it within the range of the others.
- **It doesn't get far.** It loses its ships shortly before the second section. Up to the same place (5,000 pixels) it scores what agent 1 does: 1377 against 1349. So the low score comes mostly from short games.
- **It followed its teacher as closely as agent 1** during the fade (up to 8M; the table above), so it wasn't taught worse by that measure.
- **It isn't special to teaching:** agent 2 that learned Gunhed alone gets as far as seldom at 10M.
- **By 20M it is the better of the two again** (1.29). Why it fails at that stretch at 10M isn't measured. The stored games don't hold how sure it was of its buttons; in the training log both were about equally sure.

## What the plan expected, and what follows

- **Expected:** fewer ships lost at 10M frames, with a smaller lead at 20M. In Gunbird the lead is there at both, and about as large (22% and 24%). In Gunhed it is there at neither, only earlier, while the teachers pulled.
- **What follows,** by the plan's table: a gain in one game and no loss at 20M in the other means going on to 40M.
- **Worth thinking about before that** (ours, not the plan's): a pull that ends later or never quite reaches 0, since Gunhed's lead and part of Gunbird's went when it ended. That is another run, and nothing here tests it.

## What this can't say

- **Whether the lead lasts** to 40M frames of each game.
- **Whether another strength or length of the pull would do better:** only one was tried.
- **How much comes from the teachers' habits,** and why the lead shrank when the pull ended.
- **Anything about learning from stored games.** Here the student plays, and the teacher answers live for every picture.

## Verdicts

| Claim | Verdict | Evidence |
|---|---|---|

No claim is under test.

## Metrics

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| ships_per_min[gunbird, taught agent 1, 5M] | 1.34 | lost ships a minute of play | 100 | [1.251, 1.43] at 0.95 |
| return[gunbird, taught agent 1, 5M] | 23.98 | reward of a game | 100 | [22.52, 25.61] at 0.95 |
| score[gunbird, taught agent 1, 5M] | 2.49e+04 | points a game | 100 | [2.397e+04, 2.588e+04] at 0.95 |
| reached_boss[gunbird, taught agent 1, 5M] | 99 | games | 100 |  |
| past_stage_1[gunbird, taught agent 1, 5M] | 12 | games | 100 |  |
| cut_off[gunbird, taught agent 1, 5M] | 0 | games | 100 |  |
| ships_per_min[gunbird, taught agent 2, 5M] | 1.804 | lost ships a minute of play | 100 | [1.703, 1.909] at 0.95 |
| return[gunbird, taught agent 2, 5M] | 21.37 | reward of a game | 100 | [20.88, 21.93] at 0.95 |
| score[gunbird, taught agent 2, 5M] | 3.427e+04 | points a game | 100 | [3.279e+04, 3.578e+04] at 0.95 |
| reached_boss[gunbird, taught agent 2, 5M] | 99 | games | 100 |  |
| past_stage_1[gunbird, taught agent 2, 5M] | 2 | games | 100 |  |
| cut_off[gunbird, taught agent 2, 5M] | 0 | games | 100 |  |
| ships_per_min[gunbird, taught agent 1, 10M] | 1.661 | lost ships a minute of play | 100 | [1.612, 1.716] at 0.95 |
| return[gunbird, taught agent 1, 10M] | 20.99 | reward of a game | 100 | [20.85, 21.13] at 0.95 |
| score[gunbird, taught agent 1, 10M] | 2.401e+04 | points a game | 100 | [2.316e+04, 2.493e+04] at 0.95 |
| reached_boss[gunbird, taught agent 1, 10M] | 100 | games | 100 |  |
| past_stage_1[gunbird, taught agent 1, 10M] | 0 | games | 100 |  |
| cut_off[gunbird, taught agent 1, 10M] | 0 | games | 100 |  |
| ships_per_min[gunbird, taught agent 2, 10M] | 2.182 | lost ships a minute of play | 100 | [2.079, 2.297] at 0.95 |
| return[gunbird, taught agent 2, 10M] | 19.97 | reward of a game | 100 | [19.53, 20.34] at 0.95 |
| score[gunbird, taught agent 2, 10M] | 2.845e+04 | points a game | 100 | [2.693e+04, 2.996e+04] at 0.95 |
| reached_boss[gunbird, taught agent 2, 10M] | 95 | games | 100 |  |
| past_stage_1[gunbird, taught agent 2, 10M] | 0 | games | 100 |  |
| cut_off[gunbird, taught agent 2, 10M] | 0 | games | 100 |  |
| ships_per_min[gunbird, untaught agent 1, 10M] | 2.382 | lost ships a minute of play | 100 | [2.312, 2.459] at 0.95 |
| return[gunbird, untaught agent 1, 10M] | 19.54 | reward of a game | 100 | [19.31, 19.73] at 0.95 |
| score[gunbird, untaught agent 1, 10M] | 2.535e+04 | points a game | 100 | [2.416e+04, 2.658e+04] at 0.95 |
| reached_boss[gunbird, untaught agent 1, 10M] | 99 | games | 100 |  |
| past_stage_1[gunbird, untaught agent 1, 10M] | 0 | games | 100 |  |
| cut_off[gunbird, untaught agent 1, 10M] | 0 | games | 100 |  |
| ships_per_min[gunbird, untaught agent 2, 10M] | 2.559 | lost ships a minute of play | 100 | [2.491, 2.628] at 0.95 |
| return[gunbird, untaught agent 2, 10M] | 19.52 | reward of a game | 100 | [19.38, 19.67] at 0.95 |
| score[gunbird, untaught agent 2, 10M] | 2.216e+04 | points a game | 100 | [2.122e+04, 2.315e+04] at 0.95 |
| reached_boss[gunbird, untaught agent 2, 10M] | 100 | games | 100 |  |
| past_stage_1[gunbird, untaught agent 2, 10M] | 0 | games | 100 |  |
| cut_off[gunbird, untaught agent 2, 10M] | 0 | games | 100 |  |
| ships_per_min[gunbird, taught agent 1, 20M] | 1.692 | lost ships a minute of play | 100 | [1.633, 1.75] at 0.95 |
| return[gunbird, taught agent 1, 20M] | 20.24 | reward of a game | 100 | [20.1, 20.38] at 0.95 |
| score[gunbird, taught agent 1, 20M] | 2.433e+04 | points a game | 100 | [2.323e+04, 2.55e+04] at 0.95 |
| reached_boss[gunbird, taught agent 1, 20M] | 100 | games | 100 |  |
| past_stage_1[gunbird, taught agent 1, 20M] | 0 | games | 100 |  |
| cut_off[gunbird, taught agent 1, 20M] | 0 | games | 100 |  |
| ships_per_min[gunbird, taught agent 2, 20M] | 1.778 | lost ships a minute of play | 100 | [1.708, 1.853] at 0.95 |
| return[gunbird, taught agent 2, 20M] | 21.15 | reward of a game | 100 | [20.95, 21.35] at 0.95 |
| score[gunbird, taught agent 2, 20M] | 3.299e+04 | points a game | 100 | [3.157e+04, 3.448e+04] at 0.95 |
| reached_boss[gunbird, taught agent 2, 20M] | 100 | games | 100 |  |
| past_stage_1[gunbird, taught agent 2, 20M] | 0 | games | 100 |  |
| cut_off[gunbird, taught agent 2, 20M] | 0 | games | 100 |  |
| ships_per_min[gunbird, untaught agent 1, 20M] | 2.433 | lost ships a minute of play | 100 | [2.362, 2.516] at 0.95 |
| return[gunbird, untaught agent 1, 20M] | 19.36 | reward of a game | 100 | [19.03, 19.63] at 0.95 |
| score[gunbird, untaught agent 1, 20M] | 2.406e+04 | points a game | 100 | [2.294e+04, 2.523e+04] at 0.95 |
| reached_boss[gunbird, untaught agent 1, 20M] | 97 | games | 100 |  |
| past_stage_1[gunbird, untaught agent 1, 20M] | 0 | games | 100 |  |
| cut_off[gunbird, untaught agent 1, 20M] | 0 | games | 100 |  |
| ships_per_min[gunbird, untaught agent 2, 20M] | 2.123 | lost ships a minute of play | 100 | [2.052, 2.205] at 0.95 |
| return[gunbird, untaught agent 2, 20M] | 19.75 | reward of a game | 100 | [19.49, 19.96] at 0.95 |
| score[gunbird, untaught agent 2, 20M] | 2.366e+04 | points a game | 100 | [2.251e+04, 2.48e+04] at 0.95 |
| reached_boss[gunbird, untaught agent 2, 20M] | 99 | games | 100 |  |
| past_stage_1[gunbird, untaught agent 2, 20M] | 0 | games | 100 |  |
| cut_off[gunbird, untaught agent 2, 20M] | 0 | games | 100 |  |
| ships_per_min[gunhed, taught agent 1, 5M] | 1.068 | lost ships a minute of play | 100 | [1.008, 1.133] at 0.95 |
| return[gunhed, taught agent 1, 5M] | 59.12 | reward of a game | 100 | [53.22, 64.65] at 0.95 |
| score[gunhed, taught agent 1, 5M] | 3.417e+04 | points a game | 100 | [2.958e+04, 3.885e+04] at 0.95 |
| reached_mini_boss[gunhed, taught agent 1, 5M] | 46 | games | 100 |  |
| past_mini_boss[gunhed, taught agent 1, 5M] | 5 | games | 100 |  |
| past_stage_1[gunhed, taught agent 1, 5M] | 0 | games | 100 |  |
| cut_off[gunhed, taught agent 1, 5M] | 0 | games | 100 |  |
| ships_per_min[gunhed, taught agent 2, 5M] | 1.005 | lost ships a minute of play | 100 | [0.9706, 1.045] at 0.95 |
| return[gunhed, taught agent 2, 5M] | 70.66 | reward of a game | 100 | [66.47, 74.46] at 0.95 |
| score[gunhed, taught agent 2, 5M] | 7.901e+04 | points a game | 100 | [7.063e+04, 8.696e+04] at 0.95 |
| reached_mini_boss[gunhed, taught agent 2, 5M] | 43 | games | 100 |  |
| past_mini_boss[gunhed, taught agent 2, 5M] | 1 | games | 100 |  |
| past_stage_1[gunhed, taught agent 2, 5M] | 0 | games | 100 |  |
| cut_off[gunhed, taught agent 2, 5M] | 0 | games | 100 |  |
| ships_per_min[gunhed, taught agent 1, 10M] | 1.467 | lost ships a minute of play | 100 | [1.384, 1.565] at 0.95 |
| return[gunhed, taught agent 1, 10M] | 42.24 | reward of a game | 100 | [36.75, 47.64] at 0.95 |
| score[gunhed, taught agent 1, 10M] | 1.87e+04 | points a game | 100 | [1.57e+04, 2.203e+04] at 0.95 |
| reached_mini_boss[gunhed, taught agent 1, 10M] | 20 | games | 100 |  |
| past_mini_boss[gunhed, taught agent 1, 10M] | 4 | games | 100 |  |
| past_stage_1[gunhed, taught agent 1, 10M] | 0 | games | 100 |  |
| cut_off[gunhed, taught agent 1, 10M] | 0 | games | 100 |  |
| ships_per_min[gunhed, taught agent 2, 10M] | 1.919 | lost ships a minute of play | 100 | [1.826, 2.015] at 0.95 |
| return[gunhed, taught agent 2, 10M] | 22.63 | reward of a game | 100 | [20.78, 24.75] at 0.95 |
| score[gunhed, taught agent 2, 10M] | 7648 | points a game | 100 | [6556, 8935] at 0.95 |
| reached_mini_boss[gunhed, taught agent 2, 10M] | 0 | games | 100 |  |
| past_mini_boss[gunhed, taught agent 2, 10M] | 0 | games | 100 |  |
| past_stage_1[gunhed, taught agent 2, 10M] | 0 | games | 100 |  |
| cut_off[gunhed, taught agent 2, 10M] | 0 | games | 100 |  |
| ships_per_min[gunhed, untaught agent 1, 10M] | 1.549 | lost ships a minute of play | 100 | [1.469, 1.639] at 0.95 |
| return[gunhed, untaught agent 1, 10M] | 34 | reward of a game | 100 | [29.83, 38.6] at 0.95 |
| score[gunhed, untaught agent 1, 10M] | 1.858e+04 | points a game | 100 | [1.471e+04, 2.308e+04] at 0.95 |
| reached_mini_boss[gunhed, untaught agent 1, 10M] | 8 | games | 100 |  |
| past_mini_boss[gunhed, untaught agent 1, 10M] | 0 | games | 100 |  |
| past_stage_1[gunhed, untaught agent 1, 10M] | 0 | games | 100 |  |
| cut_off[gunhed, untaught agent 1, 10M] | 0 | games | 100 |  |
| ships_per_min[gunhed, untaught agent 2, 10M] | 1.346 | lost ships a minute of play | 100 | [1.298, 1.395] at 0.95 |
| return[gunhed, untaught agent 2, 10M] | 51.08 | reward of a game | 100 | [46.42, 55.81] at 0.95 |
| score[gunhed, untaught agent 2, 10M] | 3.331e+04 | points a game | 100 | [2.885e+04, 3.797e+04] at 0.95 |
| reached_mini_boss[gunhed, untaught agent 2, 10M] | 11 | games | 100 |  |
| past_mini_boss[gunhed, untaught agent 2, 10M] | 0 | games | 100 |  |
| past_stage_1[gunhed, untaught agent 2, 10M] | 0 | games | 100 |  |
| cut_off[gunhed, untaught agent 2, 10M] | 0 | games | 100 |  |
| ships_per_min[gunhed, taught agent 1, 20M] | 1.505 | lost ships a minute of play | 100 | [1.417, 1.599] at 0.95 |
| return[gunhed, taught agent 1, 20M] | 28.99 | reward of a game | 100 | [26.03, 32.32] at 0.95 |
| score[gunhed, taught agent 1, 20M] | 1.341e+04 | points a game | 100 | [1.039e+04, 1.707e+04] at 0.95 |
| reached_mini_boss[gunhed, taught agent 1, 20M] | 5 | games | 100 |  |
| past_mini_boss[gunhed, taught agent 1, 20M] | 0 | games | 100 |  |
| past_stage_1[gunhed, taught agent 1, 20M] | 0 | games | 100 |  |
| cut_off[gunhed, taught agent 1, 20M] | 0 | games | 100 |  |
| ships_per_min[gunhed, taught agent 2, 20M] | 1.295 | lost ships a minute of play | 100 | [1.258, 1.336] at 0.95 |
| return[gunhed, taught agent 2, 20M] | 49.97 | reward of a game | 100 | [45.5, 54.38] at 0.95 |
| score[gunhed, taught agent 2, 20M] | 3.185e+04 | points a game | 100 | [2.798e+04, 3.59e+04] at 0.95 |
| reached_mini_boss[gunhed, taught agent 2, 20M] | 0 | games | 100 |  |
| past_mini_boss[gunhed, taught agent 2, 20M] | 0 | games | 100 |  |
| past_stage_1[gunhed, taught agent 2, 20M] | 0 | games | 100 |  |
| cut_off[gunhed, taught agent 2, 20M] | 0 | games | 100 |  |
| ships_per_min[gunhed, untaught agent 1, 20M] | 1.549 | lost ships a minute of play | 100 | [1.464, 1.642] at 0.95 |
| return[gunhed, untaught agent 1, 20M] | 33.95 | reward of a game | 100 | [29.69, 38.59] at 0.95 |
| score[gunhed, untaught agent 1, 20M] | 2.053e+04 | points a game | 100 | [1.613e+04, 2.532e+04] at 0.95 |
| reached_mini_boss[gunhed, untaught agent 1, 20M] | 8 | games | 100 |  |
| past_mini_boss[gunhed, untaught agent 1, 20M] | 0 | games | 100 |  |
| past_stage_1[gunhed, untaught agent 1, 20M] | 0 | games | 100 |  |
| cut_off[gunhed, untaught agent 1, 20M] | 0 | games | 100 |  |
| ships_per_min[gunhed, untaught agent 2, 20M] | 1.298 | lost ships a minute of play | 100 | [1.236, 1.367] at 0.95 |
| return[gunhed, untaught agent 2, 20M] | 43.77 | reward of a game | 100 | [39.12, 48.49] at 0.95 |
| score[gunhed, untaught agent 2, 20M] | 3.142e+04 | points a game | 100 | [2.623e+04, 3.7e+04] at 0.95 |
| reached_mini_boss[gunhed, untaught agent 2, 20M] | 7 | games | 100 |  |
| past_mini_boss[gunhed, untaught agent 2, 20M] | 0 | games | 100 |  |
| past_stage_1[gunhed, untaught agent 2, 20M] | 0 | games | 100 |  |
| cut_off[gunhed, untaught agent 2, 20M] | 0 | games | 100 |  |
| taught_over_untaught[gunbird, 10M] | 0.7778 | share of the untaught pair's ships lost a minute | 4 | [0.7519, 0.8061] at 0.95 |
| taught_over_untaught[gunbird, 20M] | 0.7614 | share of the untaught pair's ships lost a minute | 4 | [0.7339, 0.7907] at 0.95 |
| taught_over_untaught[gunhed, 10M] | 1.17 | share of the untaught pair's ships lost a minute | 4 | [1.106, 1.234] at 0.95 |
| taught_over_untaught[gunhed, 20M] | 0.9836 | share of the untaught pair's ships lost a minute | 4 | [0.9367, 1.031] at 0.95 |
| distance_to_teacher_at_4M[gunbird, agent 1] | 0.3101 | share of even buttons' distance | 1 |  |
| distance_to_teacher_at_4M[gunhed, agent 1] | 0.2662 | share of even buttons' distance | 1 |  |
| distance_to_teacher_at_4M[gunbird, agent 2] | 0.4284 | share of even buttons' distance | 1 |  |
| distance_to_teacher_at_4M[gunhed, agent 2] | 0.2693 | share of even buttons' distance | 1 |  |
| untaught_differences | 0 | values | 24 |  |
| single_game_differences | 0 | values | 48 |  |
| pay_on_covered_ground | 0 | steps | 47830 |  |
| reward_differences | 0 | steps | 105528 |  |
| entry_differences | 0 | reads | 104512 |  |

## Checks

- checks.check_arms (reference, planted fault): the same buttons through both arms give the same memory, pictures, pay and counts after every 4 frames of whole made-up games; another button in one arm is noticed; the trainer's stack holds the pictures of now and 2, 4 and 6 frames ago, oldest first, and a game's first picture fills it; a last ship lost inside 4 frames still gets all 4 played and counted, in both arms; 24 games and 2436 comparisons without a difference; 183 stacks picture by picture; 29 of 40 games lost inside 4 frames
- checks.check_blind (reference, planted fault): the shuffled one chooses every button as often as the agent did; the displaced one plays stretches of the agent's other games in their order, never of the same one; and in a made-up test that only looking can solve, an agent that looks gets more than 500 further than both versions of itself, and one that only has habits doesn't; new ground with and without looking: 6212 and [169, 156] for the one that looks, 160 and [156, 171] for the one that doesn't
- checks.check_control (reference, planted fault): whole random games and a short training of both frame rates, by this code and by power-habit's (a game as Gunbird) and gunhed-color's (one as Gunhed): the same pictures, pay, counts, losses and weights, bit for bit; and one network on two games, with teachers of weight 0, against the untaught build, which a weight of 0.001 is told from; toy: 8 games and 24 iterations without a difference; toy-back: 8 games and 24 iterations without a difference; two games at weight 0: 24 iterations without a difference from the untaught build
- checks.check_course (hand-worked): the learning rate at the start, half way, at 80M frames and long after; a bonus that falls by the same factor every frame, a second change inside the first; what a pause's command refuses; whose turn it is, from the start to runs without an end; 15 values, 10 refusals and 6 line-ups
- checks.check_games (hand-worked): ships lost a minute from games of different lengths, by part and stage; the games that reach and pass the mini-boss and area 1's boss, the share of play there and the games cut off; which snapshots are played, the normal games of all before those without looking; a snapshot that was made again is played again; the places of a game's lost ships on the way to its furthest point; the sums, 3 snapshots in order, and without looking only when asked for, 2 videos, the places of 3 lost ships
- checks.check_ground (reference, hand-worked, planted fault): whole games of the made-up game that sets ships back: the pay of every step is what the rule gives for the stored game, nothing is paid on covered ground, a stop never pays more than its best try scored, nor over 100 steps; a ship lost while the stage moves, half-way in the mini-boss, at its end and after it; a better try is paid for what it adds; a ship that comes back in place goes on; a rule without the furthest point is noticed; 6 made-up cases, 3476 steps of whole games, 1636 of them on covered ground, 44 stops
- checks.check_learner (reference, planted fault): each picture is taught by its own game's teacher, whose part goes into that game's gradient before its cut; a teacher that is the student pulls with nothing; the step of two games is the mean of the gradients that each gives alone, and one gradient for both is another; a minibatch in two halves has the gradient of one piece, and halves normalised by themselves don't; a saved and loaded run goes on bit for bit in both arms; the learning rate and the bonus are the plan's at every iteration, and a change of course begins at its frame; what is only measured changes nothing; the arms' settings are equal per frame of play; on cpu: a stored teacher's outputs are the stored ones within 0; a minibatch in two halves has the gradient of one piece within 5e-07 of its length; a loaded run goes on as the one that stayed: bit for bit, bit for bit, bit for bit, bit for bit; a change of course begins at its frame; measuring the entropy's and the gradient's parts left the weights as they were, bit for bit; two games' step is the mean of each one's own within 8e-07 of its length (one gradient for both: 0.072); a loaded run of two games goes on bit for bit; each picture has its own game's teacher; the taught step is by hand within 9e-07; the student as its own teacher: a distance of 0; a loaded run goes on bit for bit over the end of the pull
- checks.check_meters (hand-worked): presses, bombs, power-ups and lost ships of a made-up game as counted by hand, by part and by stage; a bomb without its button isn't a bomb used, a new ship's stock isn't a bomb found; the reward pays every clear 10, also after a boss that wasn't killed, and distance and scoring after it; a game of 12 units and one of 58
- checks.check_put_off (planted fault): the gate before the card takes a live pause test that somebody put off, says that it hasn't passed and keeps it for the records; without who, when, words or what was seen it is refused, as is a made-up test that was put off, is of other code or wasn't on the card; a live test that was put off is taken and said; 20 others aren't
- checks.check_reading (hand-worked, planted fault): the 20M rule stops random play and lets one good agent go on; every reading on both sides of its marks, the still ship's among them; the return of the training games before a snapshot; hiding, in the test games and in training; a pair is read only at the end, once both agents' games are there; a stop reaches the scheduler, and only the stopped pair ends; levels, power-ups, ships and bombs of a made-up trace as counted by hand; 40 cases of the marks, a stop on its way, a made-up trace
- checks.check_same (reference, planted fault): every setting equals 2026-12-26-gunhed-color's but the games, the saves, the end and the test games' marks, and a changed one is noticed; a card that Zoey's game fills before the watcher sees it, on both sides of the time limit; 0 changed settings, 3 full cards
- checks.check_shared (hand-worked, planted fault): the taught pair against the untaught one on both sides of the marks, from made-up folders, and a price that waits for a whole training log; each game's gradient apart in the time log, on a made-up card; the measuring takes every practice game, in two halves that share none, where the old choice left out half; the price in frames on made-up curves, with the luck between agents in its range; games whose buttons differ are refused; the groups of environments play the games in turn; the policy has one head and no input for the game; 11 cases of the marks, 9 prices
- checks.check_tail (reference): the last rows, and a log cut back to an iteration, against reading the whole file, at every block size, with a torn last line, empty and missing files, rows longer than a block, several rows an iteration and headers without one; a cut log goes on without a gap or a repeat; 1202 cases
- checks.check_teaching (hand-worked, planted fault): the weight at the start, half way and from the end on; both 80M agents or both 40M ones, never one of each, also when a file is cut off or missing; teachers that load, and others that don't give their outputs or come for other games; the early look on both sides of its limit; one run that fails only gives an alarm, a game that fails in both runs pauses them, once, and doesn't take over from another pause; the pull ends at 16M frames, which are 4M decisions; the rule with whole, cut off, spoilt and missing files; the early look on both sides; an alarm for one run, a pause when a game fails in both
- checks.check_truth (reference, hand-worked): the returns against the sum written out; made-up games cut into rollouts anywhere give the score computed on whole games, and that of their steps on covered ground apart; a perfect critic scores 1, one off by a constant scores 1 with that bias, one that says the mean scores 0; an unfinished game counts for nothing; the learner hands over its own rollouts; 35 games in 15 rollouts
- **On the real games** (`--stage look`, on the Mac, at the commit that trained, run after the training): passed. No difference to the untaught build with the pull at weight 0, none to the single-game code in 48 new games, and none in the pay of 1,016 stored Gunbird credits.
- **The early look at 4M frames** (2M of each game) passed in both games and both agents. Distance to the teacher as a share of what even buttons would have, limit 0.75: agent 1 Gunbird 0.31, Gunhed 0.27; agent 2 Gunbird 0.43, Gunhed 0.27.
- **The speed test on the PC's card:** 1,283 decisions a second, 88% of the untaught code's 1,456 the same night; the limit was 60%. Card 7.9 GB of at most 9.
- **With the real 80M teachers on the real games, tiny runs on the Mac before the training** (12 rounds each) were mixed. In Gunhed the pull brought both students nearer to the teacher (0.77 and 0.65 of even buttons' distance; 1.03 and 1.02 without it). In Gunbird they came nearer in rounds 2 to 8 and lost it again: 1.05 and 1.02 over the last six rounds, 1.03 and 1.04 without. On fixed stored pictures, a third seed with the pull reached 0.34 in Gunbird and only 1.06 in Gunhed; it has no run without the pull beside it.
- **The pause with a made-up watcher, on the PC's card:** passed. **With the PC's own watcher and a real full screen it hasn't passed,** as for the untaught pair: that test was put off. No pause came during this training.
- **games.csv against the plan's own comparison:** `analysis/reading.py` stops if the ships lost a minute or a reading differ.

## Deviations from the plan

Nothing in the training, the pull or the marks changed after the approval. Only checks before the training did:

- **The device check's picture size and limits:** they were written on the Mac's small made-up pictures. One part built its teacher for that size, and two limits failed at the training's 160x112.
- **How far a distance taken the wrong way round must lie from the right one:** 1% instead of 2%. On the card's own draw it lay 1.6% away while the distance itself was right. The match is still held to 0.1%, so a distance taken the wrong way round still fails.
- **The training started at 04:21,** not at about 02:45, after those two fixes. It took 4.2 hours; planned were 3.2 to 4.1.
- **The checks on the real games ran at the trained commit only after the training.**
- **Added after the marks were read,** with no mark of their own: the test games at 5M frames of each game (`analysis/early_games.py`, the same code and starts with another mark), the section on the end of the pull, the one on agent 2 in Gunhed, and the wider spread between agents with what follows from it.
- **results.json is marked exploratory,** since the training isn't repeated (plan.md, "Budget"). Its `inputs` are those of the commit that trained. `env` lists the Mac's packages, where the test games ran; the PC's come from the same requirements.txt.

## Figures

The first is at the top of the page.

![Gunhed: what changes when the pull ends](figures/gunhed-after-the-pull.png)

![Gunbird: what changes when the pull ends](figures/gunbird-after-the-pull.png)

## Reproduce

```sh
python3 experiments/2026-12-27-two-games-taught/analysis/reading.py
uv run --with matplotlib==3.10.3 experiments/2026-12-27-two-games-taught/analysis/figures.py
```

That writes this page, results.json and the figures again from the numbers kept beside them, in seconds. The training isn't repeated. The checks are `./run.sh --smoke` and `./run.sh --stage look --data-dir <the harness's data folder> --rom-dir <the ROMs> --stored <stored Gunbird games>`, about 9 minutes, with the plan's tolerances: `single_game_differences` 0 and `untaught_differences` 0.

## Notes

- **Training:** no fault, no pause, no restart. Peak on the card 8.0 GB. No downloads.
- **Test games:** 1,600 for the taught pair and the untaught pair at 10M, of which 400 at 5M weren't planned; 0 cut off at 10 minutes.
