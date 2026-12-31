# three-games - can one network learn a third game, Batsugun, without getting worse at the two it could already play?: results

**By the plan's marks: yes.** After 20M frames of each game one network plays Gunbird and Gunhed about as well as the network that learned only those two, and Batsugun clearly better than our agents that learned it alone.

- **"Held" means that no large cost was seen.** A true loss of 15% in both old games would still read "held" in both in about one case in four (plan.md).
- **Two agents** give a lead, not a finding.
- **The next step by the plan's table** is row 6: see where ships are lost. A count that was defined after the result finds most of them at places which practice reaches often. By the plan's rule that points to longer training; it doesn't show that longer training would help. Zoey decides.
- **Were they still getting better?** None met the plan's test for "still falling": in both agents at least 5% fewer ships lost in training over the last 4M frames than over the 4M before. The 5% is a guess. The test games from 10M on show more, and the games differ:

| Ships lost a minute in test games | 10M frames | 19M to 20M | The pair's change |  |
|---|---|---|---|---|
| Gunbird | 1.34, 1.81 | 1.26, 1.44 | -14% | mostly agent 2 |
| Batsugun | 2.36, 2.11 | 2.08, 1.76 | -14% | both agents, slowly |
| Gunhed | 1.18, 0.98 | 1.06, 1.05 | -3% | level |

So longer training has some support in Batsugun and in Gunbird, there mostly for agent 2, and none in Gunhed.

Agents 1 and 2, each the mean of its networks at 19M, 19.5M and 20M frames of each game, 100 test games a network. Fewer ships lost is better.

|  | Three games | Two games | Alone, without teachers | The plan asks for | Reading |
|---|---|---|---|---|---|
| **Gunbird**, ships lost a minute in stage 1 | 1.26, 1.44, mean **1.35** | 1.24, 1.50 | 2.02, 1.90 | mean at most 1.58, for "learned" 1.66 | **held, learned** |
| **Gunhed**, ships lost a minute | 1.06, 1.05, mean **1.05** | 1.07, 1.00 | 1.43, 1.47 | mean at most 1.19, for "learned" 1.23 | **held, learned** |
| **Batsugun**, ships lost a minute | 2.08, 1.76, mean **1.92** |  | 2.52, 2.48 | mean at most 2.30 | **learned** |
| Gunhed, games that reach the first mini-boss | 51, 35 | 50, 41 | 1, 2 | 25 on average |  |
| Batsugun, games past stage 1 | 28, 50 |  | 8, 7 | 14 on average |  |
| Gunbird, games past stage 1 | 20, 20 | 20, 16 |  | no mark |  |

- **Against the two-game pair, on the same 100 starts:** Gunbird 98% (92 to 105%) of its ships lost a minute, Gunhed 102% (97 to 106%). The ranges are 95%, for luck in the test games alone, not for luck between agents.
- **"Learned" isn't "plays well".** In Gunhed a ship that never moves and only shoots loses 1.00 a minute and reaches the mini-boss in 74 of 100 games. Whether these agents park there wasn't measured. In Batsugun the best ship that doesn't look loses 2.75 and never passes stage 1 (plan.md).
- **It says "with teachers", not "because of them":** there is no three-game run without teachers.
- **Batsugun's comparison is uneven.** The older agents had no teachers, and there is no pair that learned Batsugun alone with them. So all of its lead may come from the teaching, and what sharing a network costs Batsugun isn't known.

![Ships lost a minute in training and in the test games, and the distance to the teachers, for the three games](figures/answer.png)

Experiment `2026-12-29-three-games`. Two agents (seeds 1 and 2) learn all three games from nothing, 20M frames of each, with teachers whose pull falls to a quarter and stays. Trained on 2026-12-30 at research `f6bc828e`, exploratory. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json). Written by [analysis/reading.py](analysis/reading.py).

## Each network by itself

At 10M, 19M, 19.5M and 20M frames of each game; agent 1 before the semicolon, agent 2 after it:

|  | Ships lost a minute | Games that get far |
|---|---|---|
| Gunbird (past stage 1) | 1.34, 1.33, 1.26, 1.19; 1.81, 1.37, 1.45, 1.50 | 15, 16, 17, 28; 2, 23, 17, 19 |
| Gunhed (reached mini boss) | 1.18, 1.06, 1.05, 1.07; 0.98, 1.03, 1.06, 1.04 | 41, 50, 51, 51; 44, 37, 32, 37 |
| Batsugun (past stage 1) | 2.36, 2.13, 2.01, 2.11; 2.11, 1.71, 1.79, 1.78 | 4, 26, 33, 25; 28, 52, 52, 46 |

- **Agent 2 was behind in Gunbird half way** (1.81 at 10M) and has closed part of the gap.

## Beside the marks

### Distance to the teachers and slope

|  | Distance, share of even buttons' | Far from | Ships lost a minute in training, 12M to 16M, 16M to 20M; agent 1; agent 2 |
|---|---|---|---|
| Gunbird | 0.22, 0.27 | 0.30, 0.32 | 1.38, 1.37; 1.57, 1.50 |
| Gunhed | 0.23, 0.23 | 0.30, 0.30 | 1.08, 1.09; 1.03, 1.03 |
| Batsugun | 0.18, 0.20 | 0.40, 0.40 | 2.16, 2.10; 1.94, 1.87 |

- **Not far in any game, and in none still falling:** that would need 5% fewer ships from 16M on, in both agents. Here Gunbird counts in the whole game, as the plan's code reads it; everywhere else on this page it counts in stage 1. In stage 1 the reading is the same.
- **The early look at 10M frames** let both go on; no game was over its mark.

### Each agent against its own teachers

For information, no mark reads it. Agent 1 learned from the 80M agents with seed 2, agent 2 from those with seed 1. Same 100 starts, one network a teacher:

|  | Their teachers | Agents 1 and 2 | Agent 1 over its teacher | Agent 2 over its teacher | Get far: teachers | Get far: agents |
|---|---|---|---|---|---|---|
| Gunbird | 1.33, 1.32 | 1.26, 1.44 | 94% (88 to 101%) | 109% (97 to 123%) | 13, 27 | 20, 20 |
| Gunhed | 1.01, 0.93 | 1.06, 1.05 | 105% (99 to 112%) | 113% (109 to 117%) | 55, 54 | 51, 35 |
| Batsugun | 1.90, 1.68 | 2.08, 1.76 | 109% (103 to 116%) | 104% (99 to 110%) | 44, 58 | 28, 50 |

- **Clearly behind are Gunhed's agent 2 and Batsugun's agent 1.** The other four ranges include 100%, so they can't be told from their teachers by these games. The teachers had 80M frames of their one game, the agents 20M.
- **"Get far"** is stage 1 passed in Gunbird and Batsugun, the first mini-boss reached in Gunhed.

## Where ships are lost

A first count for row 6, chosen after the result was known, from the stored traces of the 1,800 test games at 19M to 20M; no new games. It goes by the place where the ship was. Agents 1 and 2:

|  | Share of the ships lost | Share of practice, 16M to 20M | Ships lost a minute there |
|---|---|---|---|
| **Gunbird**, stage 1, on the way | 5%, 31% | 30%, 33% | 0.2, 1.4 |
| **Gunbird**, stage 1's boss | 87%, 61% | 68%, 65% | 1.7, 1.4 |
| **Gunbird**, after stage 1 | 8%, 8% | 2%, 2% | 4.1, 4.7 |
| **Gunhed**, stage 1, on the way | 79%, 90% | 97%, 99% | 0.9, 1.0 |
| **Gunhed**, the first mini-boss | 21%, 10% | 3%, 1% | 7.8, 9.4 |
| **Batsugun**, stage 1, on the way | 63%, 46% | 76%, 70% | 1.7, 1.2 |
| **Batsugun**, stage 1's boss | 27%, 34% | 18%, 19% | 3.0, 3.0 |
| **Batsugun**, after stage 1 | 11%, 20% | 5%, 11% | 3.6, 2.7 |

- **Most ships are lost where practice goes often:** in Gunbird at stage 1's boss, in Gunhed on the way of stage 1, in Batsugun in stage 1.
- **In Gunhed "on the way" isn't "before ever reaching the mini-boss":** the game sets a lost ship back. 54% and 73% of the ships are lost before the game has reached it once, the others after. And the 97 and 99% of practice are the whole way in one number, so they don't show how often practice gets to its late stretches.
- **Places that practice rarely reaches** (after stage 1, and Gunhed's mini-boss; each at most 11% of an agent's practice, a line drawn here, not in the plan) take 8% of the lost ships in Gunbird, 16% in Gunhed and 15% in Batsugun, mean of both agents. But there ships go 1.5 to 9 times as fast as in the whole game, so these places will matter more once stage 1 is safer.
- **The worst 10 seconds on the way,** with the share of all lost ships:
  - Gunbird: agent 1 0 to 10 s into stage 2 (4%, reached in 61 of 300 games) and 20 to 30 s into stage 1 (3%, reached in 300 of 300 games); agent 2 20 to 30 s into stage 1 (17%, reached in 300 of 300 games) and 0 to 10 s into stage 1 (7%, reached in 300 of 300 games)
  - Gunhed: agent 1 70 to 80 s into stage 1 (15%, reached in 193 of 300 games) and 110 to 120 s into stage 1 (13%, reached in 185 of 300 games); agent 2 110 to 120 s into stage 1 (25%, reached in 215 of 300 games) and 90 to 100 s into stage 1 (25%, reached in 231 of 300 games)
  - Batsugun: agent 1 10 to 20 s into stage 1 (13%, reached in 300 of 300 games) and 40 to 50 s into stage 1 (12%, reached in 300 of 300 games); agent 2 10 to 20 s into stage 2 (11%, reached in 139 of 300 games) and 50 to 60 s into stage 1 (10%, reached in 298 of 300 games)
- **What it can't say:** why they are lost there, and whether more practice there would help.

## Verdicts

| Claim | Verdict | Evidence |
|---|---|---|

No claim is under test.

## Metrics

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| ships_per_min[gunbird, agent 1, 10M] | 1.338 | lost ships a minute of play | 100 | [1.257, 1.418] at 0.95 |
| return[gunbird, agent 1, 10M] | 24.22 | reward of a game | 100 | [22.84, 25.79] at 0.95 |
| score[gunbird, agent 1, 10M] | 2.54e+04 | points a game | 100 | [2.428e+04, 2.66e+04] at 0.95 |
| reached_boss[gunbird, agent 1, 10M] | 100 | games | 100 |  |
| past_stage_1[gunbird, agent 1, 10M] | 15 | games | 100 |  |
| cut_off[gunbird, agent 1, 10M] | 0 | games | 100 |  |
| ships_per_min[gunbird, agent 1, 19M] | 1.329 | lost ships a minute of play | 100 | [1.249, 1.411] at 0.95 |
| return[gunbird, agent 1, 19M] | 24.91 | reward of a game | 100 | [23.4, 26.62] at 0.95 |
| score[gunbird, agent 1, 19M] | 2.632e+04 | points a game | 100 | [2.526e+04, 2.748e+04] at 0.95 |
| reached_boss[gunbird, agent 1, 19M] | 100 | games | 100 |  |
| past_stage_1[gunbird, agent 1, 19M] | 16 | games | 100 |  |
| cut_off[gunbird, agent 1, 19M] | 0 | games | 100 |  |
| ships_per_min[gunbird, agent 1, 19.5M] | 1.258 | lost ships a minute of play | 100 | [1.176, 1.342] at 0.95 |
| return[gunbird, agent 1, 19.5M] | 25.48 | reward of a game | 100 | [23.81, 27.38] at 0.95 |
| score[gunbird, agent 1, 19.5M] | 2.633e+04 | points a game | 100 | [2.521e+04, 2.754e+04] at 0.95 |
| reached_boss[gunbird, agent 1, 19.5M] | 100 | games | 100 |  |
| past_stage_1[gunbird, agent 1, 19.5M] | 17 | games | 100 |  |
| cut_off[gunbird, agent 1, 19.5M] | 0 | games | 100 |  |
| ships_per_min[gunbird, agent 1, 20M] | 1.186 | lost ships a minute of play | 100 | [1.098, 1.277] at 0.95 |
| return[gunbird, agent 1, 20M] | 27.42 | reward of a game | 100 | [25.56, 29.47] at 0.95 |
| score[gunbird, agent 1, 20M] | 2.664e+04 | points a game | 100 | [2.571e+04, 2.761e+04] at 0.95 |
| reached_boss[gunbird, agent 1, 20M] | 100 | games | 100 |  |
| past_stage_1[gunbird, agent 1, 20M] | 28 | games | 100 |  |
| cut_off[gunbird, agent 1, 20M] | 0 | games | 100 |  |
| ships_per_min[gunbird, agent 2, 10M] | 1.811 | lost ships a minute of play | 100 | [1.715, 1.906] at 0.95 |
| return[gunbird, agent 2, 10M] | 21.74 | reward of a game | 100 | [21.2, 22.52] at 0.95 |
| score[gunbird, agent 2, 10M] | 3.61e+04 | points a game | 100 | [3.451e+04, 3.778e+04] at 0.95 |
| reached_boss[gunbird, agent 2, 10M] | 100 | games | 100 |  |
| past_stage_1[gunbird, agent 2, 10M] | 2 | games | 100 |  |
| cut_off[gunbird, agent 2, 10M] | 0 | games | 100 |  |
| ships_per_min[gunbird, agent 2, 19M] | 1.367 | lost ships a minute of play | 100 | [1.244, 1.502] at 0.95 |
| return[gunbird, agent 2, 19M] | 26.21 | reward of a game | 100 | [24.4, 28.15] at 0.95 |
| score[gunbird, agent 2, 19M] | 3.723e+04 | points a game | 100 | [3.54e+04, 3.914e+04] at 0.95 |
| reached_boss[gunbird, agent 2, 19M] | 99 | games | 100 |  |
| past_stage_1[gunbird, agent 2, 19M] | 23 | games | 100 |  |
| cut_off[gunbird, agent 2, 19M] | 0 | games | 100 |  |
| ships_per_min[gunbird, agent 2, 19.5M] | 1.447 | lost ships a minute of play | 100 | [1.326, 1.574] at 0.95 |
| return[gunbird, agent 2, 19.5M] | 24.75 | reward of a game | 100 | [23.29, 26.35] at 0.95 |
| score[gunbird, agent 2, 19.5M] | 3.667e+04 | points a game | 100 | [3.502e+04, 3.835e+04] at 0.95 |
| reached_boss[gunbird, agent 2, 19.5M] | 99 | games | 100 |  |
| past_stage_1[gunbird, agent 2, 19.5M] | 17 | games | 100 |  |
| cut_off[gunbird, agent 2, 19.5M] | 0 | games | 100 |  |
| ships_per_min[gunbird, agent 2, 20M] | 1.503 | lost ships a minute of play | 100 | [1.361, 1.655] at 0.95 |
| return[gunbird, agent 2, 20M] | 25.27 | reward of a game | 100 | [23.44, 27.36] at 0.95 |
| score[gunbird, agent 2, 20M] | 3.531e+04 | points a game | 100 | [3.354e+04, 3.714e+04] at 0.95 |
| reached_boss[gunbird, agent 2, 20M] | 98 | games | 100 |  |
| past_stage_1[gunbird, agent 2, 20M] | 19 | games | 100 |  |
| cut_off[gunbird, agent 2, 20M] | 0 | games | 100 |  |
| three_over_two_games[gunbird] | 0.984 | share of the two-game pair's ships lost a minute | 2 | [0.9222, 1.053] at 0.95 |
| over_its_teacher[gunbird, agent 1] | 0.944 | share of its own teacher's ships lost a minute | 1 | [0.8816, 1.013] at 0.95 |
| over_its_teacher[gunbird, agent 2] | 1.089 | share of its own teacher's ships lost a minute | 1 | [0.9692, 1.226] at 0.95 |
| ships_per_min[gunhed, agent 1, 10M] | 1.184 | lost ships a minute of play | 100 | [1.109, 1.272] at 0.95 |
| return[gunhed, agent 1, 10M] | 50.12 | reward of a game | 100 | [43.81, 56.31] at 0.95 |
| score[gunhed, agent 1, 10M] | 2.638e+04 | points a game | 100 | [2.232e+04, 3.077e+04] at 0.95 |
| reached_mini_boss[gunhed, agent 1, 10M] | 41 | games | 100 |  |
| past_mini_boss[gunhed, agent 1, 10M] | 3 | games | 100 |  |
| past_stage_1[gunhed, agent 1, 10M] | 0 | games | 100 |  |
| cut_off[gunhed, agent 1, 10M] | 0 | games | 100 |  |
| ships_per_min[gunhed, agent 1, 19M] | 1.062 | lost ships a minute of play | 100 | [1.008, 1.127] at 0.95 |
| return[gunhed, agent 1, 19M] | 61.25 | reward of a game | 100 | [55.42, 66.97] at 0.95 |
| score[gunhed, agent 1, 19M] | 3.41e+04 | points a game | 100 | [3.01e+04, 3.833e+04] at 0.95 |
| reached_mini_boss[gunhed, agent 1, 19M] | 50 | games | 100 |  |
| past_mini_boss[gunhed, agent 1, 19M] | 5 | games | 100 |  |
| past_stage_1[gunhed, agent 1, 19M] | 0 | games | 100 |  |
| cut_off[gunhed, agent 1, 19M] | 0 | games | 100 |  |
| ships_per_min[gunhed, agent 1, 19.5M] | 1.047 | lost ships a minute of play | 100 | [0.9957, 1.105] at 0.95 |
| return[gunhed, agent 1, 19.5M] | 60.28 | reward of a game | 100 | [54.26, 66.23] at 0.95 |
| score[gunhed, agent 1, 19.5M] | 3.497e+04 | points a game | 100 | [3.03e+04, 3.972e+04] at 0.95 |
| reached_mini_boss[gunhed, agent 1, 19.5M] | 51 | games | 100 |  |
| past_mini_boss[gunhed, agent 1, 19.5M] | 8 | games | 100 |  |
| past_stage_1[gunhed, agent 1, 19.5M] | 0 | games | 100 |  |
| cut_off[gunhed, agent 1, 19.5M] | 0 | games | 100 |  |
| ships_per_min[gunhed, agent 1, 20M] | 1.066 | lost ships a minute of play | 100 | [1.009, 1.132] at 0.95 |
| return[gunhed, agent 1, 20M] | 60.4 | reward of a game | 100 | [54.57, 66.01] at 0.95 |
| score[gunhed, agent 1, 20M] | 3.462e+04 | points a game | 100 | [3.029e+04, 3.925e+04] at 0.95 |
| reached_mini_boss[gunhed, agent 1, 20M] | 51 | games | 100 |  |
| past_mini_boss[gunhed, agent 1, 20M] | 2 | games | 100 |  |
| past_stage_1[gunhed, agent 1, 20M] | 0 | games | 100 |  |
| cut_off[gunhed, agent 1, 20M] | 0 | games | 100 |  |
| ships_per_min[gunhed, agent 2, 10M] | 0.9842 | lost ships a minute of play | 100 | [0.9599, 1.01] at 0.95 |
| return[gunhed, agent 2, 10M] | 72.21 | reward of a game | 100 | [68.57, 75.55] at 0.95 |
| score[gunhed, agent 2, 10M] | 8.361e+04 | points a game | 100 | [7.579e+04, 9.156e+04] at 0.95 |
| reached_mini_boss[gunhed, agent 2, 10M] | 44 | games | 100 |  |
| past_mini_boss[gunhed, agent 2, 10M] | 3 | games | 100 |  |
| past_stage_1[gunhed, agent 2, 10M] | 0 | games | 100 |  |
| cut_off[gunhed, agent 2, 10M] | 0 | games | 100 |  |
| ships_per_min[gunhed, agent 2, 19M] | 1.031 | lost ships a minute of play | 100 | [0.9985, 1.071] at 0.95 |
| return[gunhed, agent 2, 19M] | 67.93 | reward of a game | 100 | [63.51, 72.11] at 0.95 |
| score[gunhed, agent 2, 19M] | 6.736e+04 | points a game | 100 | [6.015e+04, 7.453e+04] at 0.95 |
| reached_mini_boss[gunhed, agent 2, 19M] | 37 | games | 100 |  |
| past_mini_boss[gunhed, agent 2, 19M] | 0 | games | 100 |  |
| past_stage_1[gunhed, agent 2, 19M] | 0 | games | 100 |  |
| cut_off[gunhed, agent 2, 19M] | 0 | games | 100 |  |
| ships_per_min[gunhed, agent 2, 19.5M] | 1.065 | lost ships a minute of play | 100 | [1.024, 1.11] at 0.95 |
| return[gunhed, agent 2, 19.5M] | 62.98 | reward of a game | 100 | [57.74, 67.87] at 0.95 |
| score[gunhed, agent 2, 19.5M] | 6.425e+04 | points a game | 100 | [5.608e+04, 7.252e+04] at 0.95 |
| reached_mini_boss[gunhed, agent 2, 19.5M] | 32 | games | 100 |  |
| past_mini_boss[gunhed, agent 2, 19.5M] | 1 | games | 100 |  |
| past_stage_1[gunhed, agent 2, 19.5M] | 0 | games | 100 |  |
| cut_off[gunhed, agent 2, 19.5M] | 0 | games | 100 |  |
| ships_per_min[gunhed, agent 2, 20M] | 1.039 | lost ships a minute of play | 100 | [1.003, 1.079] at 0.95 |
| return[gunhed, agent 2, 20M] | 66.72 | reward of a game | 100 | [62.12, 70.92] at 0.95 |
| score[gunhed, agent 2, 20M] | 6.91e+04 | points a game | 100 | [6.128e+04, 7.69e+04] at 0.95 |
| reached_mini_boss[gunhed, agent 2, 20M] | 37 | games | 100 |  |
| past_mini_boss[gunhed, agent 2, 20M] | 1 | games | 100 |  |
| past_stage_1[gunhed, agent 2, 20M] | 0 | games | 100 |  |
| cut_off[gunhed, agent 2, 20M] | 0 | games | 100 |  |
| three_over_two_games[gunhed] | 1.016 | share of the two-game pair's ships lost a minute | 2 | [0.9736, 1.059] at 0.95 |
| over_its_teacher[gunhed, agent 1] | 1.053 | share of its own teacher's ships lost a minute | 1 | [0.988, 1.12] at 0.95 |
| over_its_teacher[gunhed, agent 2] | 1.126 | share of its own teacher's ships lost a minute | 1 | [1.087, 1.171] at 0.95 |
| ships_per_min[batsugunsp, agent 1, 10M] | 2.363 | lost ships a minute of play | 100 | [2.276, 2.464] at 0.95 |
| return[batsugunsp, agent 1, 10M] | 64.79 | reward of a game | 100 | [62.42, 67.14] at 0.95 |
| score[batsugunsp, agent 1, 10M] | 4.908e+04 | points a game | 100 | [4.57e+04, 5.253e+04] at 0.95 |
| reached_boss[batsugunsp, agent 1, 10M] | 64 | games | 100 |  |
| past_stage_1[batsugunsp, agent 1, 10M] | 4 | games | 100 |  |
| cut_off[batsugunsp, agent 1, 10M] | 0 | games | 100 |  |
| ships_per_min[batsugunsp, agent 1, 19M] | 2.127 | lost ships a minute of play | 100 | [2.011, 2.261] at 0.95 |
| return[batsugunsp, agent 1, 19M] | 72.53 | reward of a game | 100 | [67.98, 77.31] at 0.95 |
| score[batsugunsp, agent 1, 19M] | 6.36e+04 | points a game | 100 | [5.677e+04, 7.066e+04] at 0.95 |
| reached_boss[batsugunsp, agent 1, 19M] | 70 | games | 100 |  |
| past_stage_1[batsugunsp, agent 1, 19M] | 26 | games | 100 |  |
| cut_off[batsugunsp, agent 1, 19M] | 0 | games | 100 |  |
| ships_per_min[batsugunsp, agent 1, 19.5M] | 2.01 | lost ships a minute of play | 100 | [1.911, 2.118] at 0.95 |
| return[batsugunsp, agent 1, 19.5M] | 77.72 | reward of a game | 100 | [73.58, 82.15] at 0.95 |
| score[batsugunsp, agent 1, 19.5M] | 6.905e+04 | points a game | 100 | [6.255e+04, 7.61e+04] at 0.95 |
| reached_boss[batsugunsp, agent 1, 19.5M] | 79 | games | 100 |  |
| past_stage_1[batsugunsp, agent 1, 19.5M] | 33 | games | 100 |  |
| cut_off[batsugunsp, agent 1, 19.5M] | 0 | games | 100 |  |
| ships_per_min[batsugunsp, agent 1, 20M] | 2.108 | lost ships a minute of play | 100 | [1.981, 2.241] at 0.95 |
| return[batsugunsp, agent 1, 20M] | 73.63 | reward of a game | 100 | [68.66, 78.98] at 0.95 |
| score[batsugunsp, agent 1, 20M] | 6.537e+04 | points a game | 100 | [5.729e+04, 7.524e+04] at 0.95 |
| reached_boss[batsugunsp, agent 1, 20M] | 71 | games | 100 |  |
| past_stage_1[batsugunsp, agent 1, 20M] | 25 | games | 100 |  |
| cut_off[batsugunsp, agent 1, 20M] | 0 | games | 100 |  |
| ships_per_min[batsugunsp, agent 2, 10M] | 2.106 | lost ships a minute of play | 100 | [1.999, 2.226] at 0.95 |
| return[batsugunsp, agent 2, 10M] | 73.73 | reward of a game | 100 | [69.58, 78.3] at 0.95 |
| score[batsugunsp, agent 2, 10M] | 6.08e+04 | points a game | 100 | [5.51e+04, 6.663e+04] at 0.95 |
| reached_boss[batsugunsp, agent 2, 10M] | 76 | games | 100 |  |
| past_stage_1[batsugunsp, agent 2, 10M] | 28 | games | 100 |  |
| cut_off[batsugunsp, agent 2, 10M] | 0 | games | 100 |  |
| ships_per_min[batsugunsp, agent 2, 19M] | 1.706 | lost ships a minute of play | 100 | [1.619, 1.8] at 0.95 |
| return[batsugunsp, agent 2, 19M] | 93.3 | reward of a game | 100 | [87.56, 98.99] at 0.95 |
| score[batsugunsp, agent 2, 19M] | 8.344e+04 | points a game | 100 | [7.69e+04, 9.005e+04] at 0.95 |
| reached_boss[batsugunsp, agent 2, 19M] | 89 | games | 100 |  |
| past_stage_1[batsugunsp, agent 2, 19M] | 52 | games | 100 |  |
| cut_off[batsugunsp, agent 2, 19M] | 0 | games | 100 |  |
| ships_per_min[batsugunsp, agent 2, 19.5M] | 1.785 | lost ships a minute of play | 100 | [1.692, 1.892] at 0.95 |
| return[batsugunsp, agent 2, 19.5M] | 88.95 | reward of a game | 100 | [83.58, 94.36] at 0.95 |
| score[batsugunsp, agent 2, 19.5M] | 8.124e+04 | points a game | 100 | [7.456e+04, 8.792e+04] at 0.95 |
| reached_boss[batsugunsp, agent 2, 19.5M] | 86 | games | 100 |  |
| past_stage_1[batsugunsp, agent 2, 19.5M] | 52 | games | 100 |  |
| cut_off[batsugunsp, agent 2, 19.5M] | 0 | games | 100 |  |
| ships_per_min[batsugunsp, agent 2, 20M] | 1.783 | lost ships a minute of play | 100 | [1.704, 1.868] at 0.95 |
| return[batsugunsp, agent 2, 20M] | 87.57 | reward of a game | 100 | [83.19, 92.07] at 0.95 |
| score[batsugunsp, agent 2, 20M] | 7.925e+04 | points a game | 100 | [7.342e+04, 8.542e+04] at 0.95 |
| reached_boss[batsugunsp, agent 2, 20M] | 93 | games | 100 |  |
| past_stage_1[batsugunsp, agent 2, 20M] | 46 | games | 100 |  |
| cut_off[batsugunsp, agent 2, 20M] | 0 | games | 100 |  |
| over_its_teacher[batsugunsp, agent 1] | 1.094 | share of its own teacher's ships lost a minute | 1 | [1.033, 1.159] at 0.95 |
| over_its_teacher[batsugunsp, agent 2] | 1.044 | share of its own teacher's ships lost a minute | 1 | [0.991, 1.1] at 0.95 |
| two_game_differences | 0 | values | 24 |  |
| untaught_differences | 0 | values | 24 |  |
| single_game_differences | 0 | values | 72 |  |
| pay_on_covered_ground | 0 | steps | 47830 |  |
| reward_differences | 0 | steps | 105528 |  |
| entry_differences | 0 | reads | 104512 |  |

## Checks

- checks.check_arms (reference, planted fault): the same buttons through both arms give the same memory, pictures, pay and counts after every 4 frames of whole made-up games; another button in one arm is noticed; the trainer's stack holds the pictures of now and 2, 4 and 6 frames ago, oldest first, and a game's first picture fills it; a last ship lost inside 4 frames still gets all 4 played and counted, in both arms; 24 games and 2436 comparisons without a difference; 183 stacks picture by picture; 29 of 40 games lost inside 4 frames
- checks.check_blind (reference, planted fault): the shuffled one chooses every button as often as the agent did; the displaced one plays stretches of the agent's other games in their order, never of the same one; and in a made-up test that only looking can solve, an agent that looks gets more than 500 further than both versions of itself, and one that only has habits doesn't; new ground with and without looking: 6212 and [169, 156] for the one that looks, 160 and [156, 171] for the one that doesn't
- checks.check_control (reference, planted fault): whole random games and a short training of both frame rates, by this code and by power-habit's (a game as Gunbird) and gunhed-color's (one as Gunhed): the same pictures, pay, counts, losses and weights, bit for bit; and one network on two games, with teachers of weight 0, against the untaught build, which a weight of 0.001 is told from; and with a pull that falls to a floor of 0 against the stored taught build, which this plan's floor equals up to where the line reaches it, and not after; and with the pull kept, from one and the same saved state, against the code whose stored states this experiment goes on from, which the slow fall equals up to its first iteration, and not after; toy: 8 games and 24 iterations without a difference; toy-back: 8 games and 24 iterations without a difference; two games at weight 0: 24 iterations without a difference from the untaught build; a pull with a floor of 0: 24 iterations without a difference from the stored taught build; with a quarter, none before the line reaches it; on from one saved state with the pull kept: 24 iterations without a difference from the code of the stored states; the slow fall, none before it begins
- checks.check_copying (hand-worked, planted fault): the copy test's marks on both sides of every limit; the learning rate of both rounds; the joint copy's step is the mean of what each game gives alone; pictures handed out as often as said; games that differ, odds that are late, buttons that weren't pressed; a run that is killed leaves nothing behind and goes on; a dead playing process, a full disk, a number that is not finite; the joint step within 1.4e-07 of the mean; on two made-up games {"reading": "not enough", "joint": {"toy-back": 0.642, "toy": 0.698}, "single": {"toy-back": 0.932, "toy": 0.939}, "rounds": 2}
- checks.check_course (hand-worked): the learning rate at the start, half way, at 80M frames and long after; a bonus that falls by the same factor every frame, a second change inside the first; what a pause's command refuses; whose turn it is, from the start to runs without an end; 15 values, 10 refusals and 6 line-ups
- checks.check_games (hand-worked): ships lost a minute from games of different lengths, by part and stage; the games that reach and pass the mini-boss and area 1's boss, the share of play there and the games cut off; which snapshots are played, the normal games of all before those without looking; a snapshot that was made again is played again; the places of a game's lost ships on the way to its furthest point; the sums, 3 snapshots in order, and without looking only when asked for, 2 videos, the places of 3 lost ships
- checks.check_ground (reference, hand-worked, planted fault): whole games of the made-up game that sets ships back: the pay of every step is what the rule gives for the stored game, nothing is paid on covered ground, a stop never pays more than its best try scored, nor over 100 steps; a ship lost while the stage moves, half-way in the mini-boss, at its end and after it; a better try is paid for what it adds; a ship that comes back in place goes on; a rule without the furthest point is noticed; 6 made-up cases, 3476 steps of whole games, 1636 of them on covered ground, 44 stops
- checks.check_learner (reference, planted fault): each picture is taught by its own game's teacher, whose part goes into that game's gradient before its cut; a teacher that is the student pulls with nothing; the step of two games is the mean of the gradients that each gives alone, and one gradient for both is another; a minibatch in two halves has the gradient of one piece, and halves normalised by themselves don't; a saved and loaded run goes on bit for bit in both arms; the learning rate and the bonus are the plan's at every iteration, and a change of course begins at its frame; what is only measured changes nothing, the distance to teachers that no longer pull included; from one saved state both sides are one network, optimizer and random state while their pulls are equal, and not after; the arms' settings are equal per frame of play; on cpu: a stored teacher's outputs are the stored ones within 0; a minibatch in two halves has the gradient of one piece within 5e-07 of its length; a loaded run goes on as the one that stayed: bit for bit, bit for bit, bit for bit, bit for bit; a change of course begins at its frame; measuring the entropy's and the gradient's parts left the weights as they were, bit for bit; two games' step is the mean of each one's own within 8e-07 of its length (one gradient for both: 0.072); a loaded run of two games goes on bit for bit; each picture has its own game's teacher; the taught step is by hand within 9e-07; the student as its own teacher: a distance of 0; a loaded run goes on bit for bit from the falling pull to its floor; both sides are one, bit for bit, while their pulls are equal, and 0.0012 apart after; measuring the distance to the teachers changes no bit; three games' step is the mean of each one's own within 7e-07 of its length, and a loaded run goes on bit for bit
- checks.check_meters (hand-worked): presses, bombs, power-ups and lost ships of a made-up game as counted by hand, by part and by stage; a bomb without its button isn't a bomb used, a new ship's stock isn't a bomb found; the reward pays every clear 10, also after a boss that wasn't killed, and distance and scoring after it; a game of 12 units and one of 58
- checks.check_put_off (planted fault): the gate before the card takes a live pause test that somebody put off, says that it hasn't passed and keeps it for the records; without who, when, words or what was seen it is refused, as is a made-up test that was put off, is of other code or wasn't on the card; a live test that was put off is taken and said; 20 others aren't
- checks.check_reading (hand-worked, planted fault): the 20M rule stops random play and lets one good agent go on; every reading on both sides of its marks, the still ship's among them; the return of the training games before a snapshot; hiding, in the test games and in training; a pair is read only at the end, once both agents' games are there; a stop reaches the scheduler, and only the stopped pair ends; levels, power-ups, ships and bombs of a made-up trace as counted by hand; 40 cases of the marks, a stop on its way, a made-up trace
- checks.check_same (reference, planted fault): every setting equals 2026-12-26-gunhed-color's but the games, the saves, the end and the test games' marks, for each game the two-game run's, and a changed one is noticed; a card that Zoey's game fills before the watcher sees it, on both sides of the time limit; 0 changed settings, 3 full cards
- checks.check_shared (hand-worked, planted fault): each game's gradient apart in the time log, on a made-up card; the measuring takes every practice game, in two halves that share none, where the old choice left out half; games whose buttons differ are refused; the groups of environments play the games in turn; the policy has one head and no input for the game; the time of each game's gradient, the places measured, and each game's stretches
- checks.check_tail (reference): the last rows, and a log cut back to an iteration, against reading the whole file, at every block size, with a torn last line, empty and missing files, rows longer than a block, several rows an iteration and headers without one; a cut log goes on without a gap or a repeat; 1202 cases
- checks.check_teaching (hand-worked, planted fault): the weight at the start, half way and from the floor on, as the training is given it; both 80M agents or both 40M ones, never one of each, also when a file is cut off or missing; teachers that load, and others that don't give their outputs or come for other games; the early look on both sides of its limit; one run that fails only gives an alarm, a game that fails in both runs pauses them, once, and doesn't take over from another pause; the pull comes to its floor at 12M frames, which are 3M decisions; the rule with whole, cut off, spoilt and missing files; the early look on both sides; an alarm for one run, a pause when a game fails in both
- checks.check_three (hand-worked, planted fault): the early stop on both sides of each game's mark, for one agent and for both, only from the right game and the right stretch, once; every mark on both sides; one answer and one row for every case; the odds in the plan, simulated with the marks as they are here; networks that haven't come are waited for; the time limit counts once and no pause; a stored state that is damaged or has a gap is refused; the early stop in 3 games; 23 cases of the marks, and every answer and row that can be; simulated: {'as good': {'yes': 87, 'yes, at a price': 2, 'unclear': 11, 'no': 0}, 'alone': {'yes': 0, 'yes, at a price': 0, 'unclear': 3, 'no': 97}}
- checks.check_truth (reference, hand-worked): the returns against the sum written out; made-up games cut into rollouts anywhere give the score computed on whole games, and that of their steps on covered ground apart; a perfect critic scores 1, one off by a constant scores 1 with that bias, one that says the mean scores 0; an unfinished game counts for nothing; the learner hands over its own rollouts; 35 games in 15 rollouts
- checks.check_unheard (planted fault): a missing, an old and a broken report of the PC's watcher, each: no speed test and no training begins; an alarm at 5 min and no pause before 15; then a pause that ends 5 min after the watcher is back, and that a use of the PC or the button takes over; a short gap or a PC that slept does nothing; the speed test ends; 3 kinds of silence in 3 places, 9 starts refused
- **On the real games** (`--stage look`, on the Mac, at the commit that trained, before the training): passed. No difference to the two-game code on two games, none to the single-game code on one in 72 games, and none between this harness and the older one in 48 kept games.
- **All checks on Windows too,** where it trained: passed. **The device check** (loading the teachers, saving, loading and resuming, random numbers): passed on the processor, the Mac's GPU and the PC's card.
- **The speed test on the PC's card:** passed, 1351 decisions a second. Card 8.4 GB of at most 9, memory 19.4 GB of at most 24.
- **The pause with a made-up watcher, on the PC's card,** and **both pause buttons,** in a start of this training that was then set aside: passed. **With a real full screen the return to the card hasn't been seen;** that test isn't done. No pause came during the training or the test games.
- **The PC plays as the Mac does:** in each game one set of 100 test games was played on both. Batsugun's was first played on the Mac (its 80M agent) and again on the PC, with two pauses in between, before this run's games; Gunbird's and Gunhed's (agent 1 at 20M) first on the PC, and again on the Mac afterwards. **All 300 are the same in every button and result;** how likely each action was differs by at most 2e-06.

## Deviations from the plan

Nothing in the training, the teachers or the marks changed after the approval.

- **The copy test said "between", not "room enough",** because of Gunhed (0.836 of the way to its teacher in the joint copy, 0.914 alone). By the plan that stopped everything. Zoey decided on 2026-12-30 to run it all the same (plan.md, summary). The table of next steps assumes "room enough". Against the two-game pair no such gap shows in Gunhed's play.
- **All 24 sets of test games were played on the PC, not on the Mac** (approved by Zoey, 2026-12-30), 8 games at once on the processor, by the training's own `src/` through [chain/pc/games_on_pc.py](chain/pc/games_on_pc.py). Batsugun's comparison above came first, the other two after the reading ([chain/compare_games.py](chain/compare_games.py)). The older runs that they are compared with were played on the Mac.
- **The first start trained nothing.** One of the checks failed on Windows, where a helper process didn't notice that its parent had ended. It was repaired in `f6bc828e`, and every check ran on Windows before the second start. Not all of them had run there before the first.
- **At `2bfc2ec0`, the commit of that first start, the device check hadn't run on the Mac's GPU:** it asked for a number format which that GPU lacks. That too was repaired in `f6bc828e`, where it passed. The two-game runs before make no claim to such a pass.
- **Where ships are lost** and **each agent against its own teachers** were added after the result.
- **results.json is marked exploratory,** since the training isn't repeated (plan.md, "Budget"). Its `inputs` are those of the commit that trained and played. `env` lists the Mac's packages, where the numbers were read; the PC's come from the same requirements.txt.

## Figures

One, near the top of the page. The plan's other graphs are on a progress page outside the repo.

## Reproduce

```sh
python3 experiments/2026-12-29-three-games/analysis/reading.py
uv run --with matplotlib==3.10.3 experiments/2026-12-29-three-games/analysis/figures.py
```

That writes this page, results.json and the figure again from the numbers kept beside them, in seconds. Those numbers come from [analysis/collect.py](analysis/collect.py), which needs the run's own files; they aren't in the repo. The training isn't repeated. The checks are `./run.sh --smoke` (about 20 minutes) and `./run.sh --stage look --data-dir <the harness's data folder> --rom-dir <the ROMs>` (about 14 minutes), with the plan's tolerances: `two_game_differences` 0, `single_game_differences` 0, `reward_differences` 0 and `entry_differences` 0.

## Notes

- **On the PC:** 12.1 hours. 1.1 for checks, trials and the first start, 6.8 for the training with its set-up, against 7.8 planned for these and 9.75 at worst; and 4.2 for the test games, planned on the Mac. No fault, pause or restart in the training. No downloads.
- **Test games:** 2,400, none cut off at 10 minutes.
- **Kept for a follow-up,** on the PC, not in the repo: the networks, the optimizer and the random state of both agents at 5M, 10M and 20M frames of each game.
