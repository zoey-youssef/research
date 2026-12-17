# gunbird-2x2 - four stacked frames or an LSTM, with or without a kickstart from recorded play, 3 seeds of 10M steps each: results

Experiment `2026-12-12-gunbird-2x2`, run on 2026-12-16 at research `0d8a456df7cd` (code id `inputs.src` `a38f713e56e8`), exploratory. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json).

## Verdicts

| Claim | Verdict | Evidence |
|---|---|---|

## Metrics

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| stack-seed1.distance_mean | 1994 | frames | 100 | [1978, 2007] at 0.95 |
| stack-seed1.past_stage1_rate | 0 | 1 | 100 | [0, 0] at 0.95 |
| stack-seed1.score_mean | 4.543e+04 | points | 100 | [4.403e+04, 4.677e+04] at 0.95 |
| stack-seed1.boss_rate | 1 | 1 | 100 | [1, 1] at 0.95 |
| stack-seed1.stage_mean | 0 | stages | 100 | [0, 0] at 0.95 |
| stack-seed1.frames_mean | 5869 | frames | 100 | [5729, 6014] at 0.95 |
| lstm-seed1.distance_mean | 2038 | frames | 100 | [2030, 2048] at 0.95 |
| lstm-seed1.past_stage1_rate | 0 | 1 | 100 | [0, 0] at 0.95 |
| lstm-seed1.score_mean | 5.033e+04 | points | 100 | [4.911e+04, 5.151e+04] at 0.95 |
| lstm-seed1.boss_rate | 1 | 1 | 100 | [1, 1] at 0.95 |
| lstm-seed1.stage_mean | 0 | stages | 100 | [0, 0] at 0.95 |
| lstm-seed1.frames_mean | 5812 | frames | 100 | [5701, 5934] at 0.95 |
| stack-kick-seed1.distance_mean | 2042 | frames | 100 | [2016, 2065] at 0.95 |
| stack-kick-seed1.past_stage1_rate | 0 | 1 | 100 | [0, 0] at 0.95 |
| stack-kick-seed1.score_mean | 5.137e+04 | points | 100 | [5.018e+04, 5.246e+04] at 0.95 |
| stack-kick-seed1.boss_rate | 1 | 1 | 100 | [1, 1] at 0.95 |
| stack-kick-seed1.stage_mean | 0 | stages | 100 | [0, 0] at 0.95 |
| stack-kick-seed1.frames_mean | 6038 | frames | 100 | [5884, 6194] at 0.95 |
| lstm-kick-seed1.distance_mean | 2040 | frames | 100 | [2034, 2049] at 0.95 |
| lstm-kick-seed1.past_stage1_rate | 0 | 1 | 100 | [0, 0] at 0.95 |
| lstm-kick-seed1.score_mean | 4.561e+04 | points | 100 | [4.454e+04, 4.668e+04] at 0.95 |
| lstm-kick-seed1.boss_rate | 1 | 1 | 100 | [1, 1] at 0.95 |
| lstm-kick-seed1.stage_mean | 0 | stages | 100 | [0, 0] at 0.95 |
| lstm-kick-seed1.frames_mean | 5342 | frames | 100 | [5274, 5411] at 0.95 |
| stack-seed2.distance_mean | 1986 | frames | 100 | [1969, 2001] at 0.95 |
| stack-seed2.past_stage1_rate | 0 | 1 | 100 | [0, 0] at 0.95 |
| stack-seed2.score_mean | 4.603e+04 | points | 100 | [4.477e+04, 4.725e+04] at 0.95 |
| stack-seed2.boss_rate | 1 | 1 | 100 | [1, 1] at 0.95 |
| stack-seed2.stage_mean | 0 | stages | 100 | [0, 0] at 0.95 |
| stack-seed2.frames_mean | 5763 | frames | 100 | [5652, 5883] at 0.95 |
| lstm-seed2.distance_mean | 1968 | frames | 100 | [1944, 1987] at 0.95 |
| lstm-seed2.past_stage1_rate | 0 | 1 | 100 | [0, 0] at 0.95 |
| lstm-seed2.score_mean | 4.63e+04 | points | 100 | [4.506e+04, 4.753e+04] at 0.95 |
| lstm-seed2.boss_rate | 1 | 1 | 100 | [1, 1] at 0.95 |
| lstm-seed2.stage_mean | 0 | stages | 100 | [0, 0] at 0.95 |
| lstm-seed2.frames_mean | 5581 | frames | 100 | [5495, 5667] at 0.95 |
| stack-kick-seed2.distance_mean | 2089 | frames | 100 | [2045, 2132] at 0.95 |
| stack-kick-seed2.past_stage1_rate | 0 | 1 | 100 | [0, 0] at 0.95 |
| stack-kick-seed2.score_mean | 4.646e+04 | points | 100 | [4.5e+04, 4.793e+04] at 0.95 |
| stack-kick-seed2.boss_rate | 1 | 1 | 100 | [1, 1] at 0.95 |
| stack-kick-seed2.stage_mean | 0 | stages | 100 | [0, 0] at 0.95 |
| stack-kick-seed2.frames_mean | 5507 | frames | 100 | [5410, 5606] at 0.95 |
| lstm-kick-seed2.distance_mean | 2013 | frames | 100 | [1968, 2054] at 0.95 |
| lstm-kick-seed2.past_stage1_rate | 0 | 1 | 100 | [0, 0] at 0.95 |
| lstm-kick-seed2.score_mean | 4.485e+04 | points | 100 | [4.345e+04, 4.62e+04] at 0.95 |
| lstm-kick-seed2.boss_rate | 1 | 1 | 100 | [1, 1] at 0.95 |
| lstm-kick-seed2.stage_mean | 0 | stages | 100 | [0, 0] at 0.95 |
| lstm-kick-seed2.frames_mean | 5462 | frames | 100 | [5360, 5565] at 0.95 |
| stack-seed3.distance_mean | 2036 | frames | 100 | [2018, 2049] at 0.95 |
| stack-seed3.past_stage1_rate | 0 | 1 | 100 | [0, 0] at 0.95 |
| stack-seed3.score_mean | 4.941e+04 | points | 100 | [4.793e+04, 5.083e+04] at 0.95 |
| stack-seed3.boss_rate | 1 | 1 | 100 | [1, 1] at 0.95 |
| stack-seed3.stage_mean | 0 | stages | 100 | [0, 0] at 0.95 |
| stack-seed3.frames_mean | 5959 | frames | 100 | [5797, 6131] at 0.95 |
| lstm-seed3.distance_mean | 1966 | frames | 100 | [1940, 1987] at 0.95 |
| lstm-seed3.past_stage1_rate | 0 | 1 | 100 | [0, 0] at 0.95 |
| lstm-seed3.score_mean | 4.249e+04 | points | 100 | [4.118e+04, 4.382e+04] at 0.95 |
| lstm-seed3.boss_rate | 1 | 1 | 100 | [1, 1] at 0.95 |
| lstm-seed3.stage_mean | 0 | stages | 100 | [0, 0] at 0.95 |
| lstm-seed3.frames_mean | 5507 | frames | 100 | [5418, 5594] at 0.95 |
| stack-kick-seed3.distance_mean | 2006 | frames | 100 | [1977, 2032] at 0.95 |
| stack-kick-seed3.past_stage1_rate | 0 | 1 | 100 | [0, 0] at 0.95 |
| stack-kick-seed3.score_mean | 4.824e+04 | points | 100 | [4.661e+04, 4.975e+04] at 0.95 |
| stack-kick-seed3.boss_rate | 1 | 1 | 100 | [1, 1] at 0.95 |
| stack-kick-seed3.stage_mean | 0 | stages | 100 | [0, 0] at 0.95 |
| stack-kick-seed3.frames_mean | 5638 | frames | 100 | [5524, 5756] at 0.95 |
| lstm-kick-seed3.distance_mean | 2234 | frames | 100 | [2209, 2259] at 0.95 |
| lstm-kick-seed3.past_stage1_rate | 0 | 1 | 100 | [0, 0] at 0.95 |
| lstm-kick-seed3.score_mean | 5.066e+04 | points | 100 | [4.918e+04, 5.215e+04] at 0.95 |
| lstm-kick-seed3.boss_rate | 1 | 1 | 100 | [1, 1] at 0.95 |
| lstm-kick-seed3.stage_mean | 0 | stages | 100 | [0, 0] at 0.95 |
| lstm-kick-seed3.frames_mean | 5855 | frames | 100 | [5725, 5988] at 0.95 |
| random.distance_mean | 1532 | frames | 100 | [1480, 1586] at 0.95 |
| random.past_stage1_rate | 0 | 1 | 100 | [0, 0] at 0.95 |
| random.score_mean | 2.085e+04 | points | 100 | [1.979e+04, 2.195e+04] at 0.95 |
| random.boss_rate | 0.89 | 1 | 100 | [0.82, 0.95] at 0.95 |
| random.stage_mean | 0 | stages | 100 | [0, 0] at 0.95 |
| random.frames_mean | 4438 | frames | 100 | [4299, 4566] at 0.95 |
| reward-smoke-3M.distance_mean | 1678 | frames | 100 | [1620, 1736] at 0.95 |
| reward-smoke-3M.past_stage1_rate | 0 | 1 | 100 | [0, 0] at 0.95 |
| reward-smoke-3M.score_mean | 3.312e+04 | points | 100 | [3.171e+04, 3.456e+04] at 0.95 |
| reward-smoke-3M.boss_rate | 1 | 1 | 100 | [1, 1] at 0.95 |
| reward-smoke-3M.stage_mean | 0 | stages | 100 | [0, 0] at 0.95 |
| reward-smoke-3M.frames_mean | 5242 | frames | 100 | [5135, 5351] at 0.95 |
| pilot-10M.distance_mean | 2030 | frames | 30 | [1913, 2138] at 0.95 |
| pilot-10M.past_stage1_rate | 0 | 1 | 30 | [0, 0] at 0.95 |
| pilot-10M.score_mean | 1.578e+04 | points | 30 | [1.345e+04, 1.824e+04] at 0.95 |
| pilot-10M.boss_rate | 1 | 1 | 30 | [1, 1] at 0.95 |
| pilot-10M.stage_mean | 0 | stages | 30 | [0, 0] at 0.95 |
| pilot-10M.frames_mean | 7445 | frames | 30 | [7154, 7741] at 0.95 |
| stack.distance_mean | 2005 | frames | 3 |  |
| stack.past_stage1_rate | 0 | 1 | 3 |  |
| stack.score_mean | 4.696e+04 | points | 3 |  |
| stack.boss_rate | 1 | 1 | 3 |  |
| stack.stage_mean | 0 | stages | 3 |  |
| stack.frames_mean | 5864 | frames | 3 |  |
| lstm.distance_mean | 1991 | frames | 3 |  |
| lstm.past_stage1_rate | 0 | 1 | 3 |  |
| lstm.score_mean | 4.638e+04 | points | 3 |  |
| lstm.boss_rate | 1 | 1 | 3 |  |
| lstm.stage_mean | 0 | stages | 3 |  |
| lstm.frames_mean | 5633 | frames | 3 |  |
| stack-kick.distance_mean | 2046 | frames | 3 |  |
| stack-kick.past_stage1_rate | 0 | 1 | 3 |  |
| stack-kick.score_mean | 4.869e+04 | points | 3 |  |
| stack-kick.boss_rate | 1 | 1 | 3 |  |
| stack-kick.stage_mean | 0 | stages | 3 |  |
| stack-kick.frames_mean | 5728 | frames | 3 |  |
| lstm-kick.distance_mean | 2096 | frames | 3 |  |
| lstm-kick.past_stage1_rate | 0 | 1 | 3 |  |
| lstm-kick.score_mean | 4.704e+04 | points | 3 |  |
| lstm-kick.boss_rate | 1 | 1 | 3 |  |
| lstm-kick.stage_mean | 0 | stages | 3 |  |
| lstm-kick.frames_mean | 5553 | frames | 3 |  |
| history_wins | 8 | pairs | 18 |  |
| kickstart_wins | 16 | pairs | 18 |  |
| distance_mean | 2096 | frames | 3 |  |
| past_stage1_rate | 0 | 1 | 3 |  |
| score_mean | 4.704e+04 | points | 3 |  |
| peak_private_gb | 13.92 | GB | 1 |  |

## Outcome

**Close.** `lstm-kick` beats `stack-kick` in only 5 of their 9 run pairs. By the plan's tie-breakers the suggestion is `stack-kick`.
By the plan: the user chooses.

| Choice | Run pairs won | Reading |
|---|---|---|
| An LSTM instead of 4 stacked frames | 8 of 18 | not settled |
| The kickstart | 16 of 18 | clearly farther |

The kickstarted cells differ in phase 1 too, not only in the network: `lstm-kick`'s is 1,499,136 steps from a learning rate of 0.000125, `stack-kick`'s 499,712 from 0.00025. So `lstm-kick` gets fewer steps of PPO and a shorter pull. That touches 9 of the 18 pairs behind the first reading, and as many behind the second. If the kickstart does better with one network than with the other, phase 1's length and rate may be why, not the network.
3 seeds show only large differences. The readings come from 100 final games a run; each run is one sample of its cell.
The kickstart alone, by network: stack: clearly farther, lstm: clearly farther.

## Reading

Made after the runs. The rule above doesn't use any of it.

### Ships left at the first boss

| Cell | Mean | Median | Mean by seed | Games with 1 / 2 / 3 ships |
|---|---|---|---|---|
| `lstm-kick` | 2.21 | 2 | 2.01 / 2.00 / 2.62 | 14 / 209 / 77 |
| `stack-kick` | 2.06 | 2 | 2.03 / 2.23 / 1.92 | 23 / 236 / 41 |
| `lstm` | 1.98 | 2 | 2.02 / 1.96 / 1.95 | 9 / 289 / 2 |
| `stack` | 1.97 | 2 | 1.95 / 1.96 / 2.00 | 10 / 289 / 1 |

How many of its 3 ships a game still has when the first boss enters, over each cell's 300 final games. This measure was chosen after the runs, because it separates the cells well, and isn't part of the plan's rule.

Each kickstarted cell's lead comes from one seed. Without its best seed `lstm-kick` averages 2.005 and `stack-kick` 1.975, close to the 1.98 of `lstm` and the 1.97 of `stack`. Only `lstm-kick` seed 3 reaches the boss with all 3 ships in most of its games.

### What else the runs show

- **The kickstart reads "clearly farther", but the evidence is thin.** It wins 16 of 18 pairs, and 16 is the least that counts as clear. One of the 16 is `lstm-kick` seed 1 over `lstm` seed 1, by 2.7 frames. With each run's 100 games drawn again at random, the count reaches 16 in only 38% of 10,000 tries. The average gain is 40 frames with 4 frames and 105 with the LSTM, and much of the second is `lstm-kick` seed 3.
- **`lstm-kick` leads because of one run.** Its seed 3 gets to 2,234, the farthest of all 12. Its other two average 2,026, below `stack-kick`'s 2,046. Three seeds can't say whether seed 3 was luck.
- **LSTM or 4 frames: still open.** Without the kickstart the LSTM's average is 15 frames behind, with it 50 ahead.
- **That comparison isn't only about the network.** `lstm-kick` has a longer, gentler phase 1 and less PPO, and the LSTM cells have a LayerNorm. The critics that phase 1 handed to PPO differed too: squared error 47.3, 54.0, 50.3 for `lstm-kick` and 51.8, 39.3, 46.1 for `stack-kick` (seeds 1 to 3), where always guessing the mean return gives 52.7.
- **The boss stops every agent.** All 1,200 final games reach the first boss and none beats it. The boss nearly always enters at about 2,324 on the distance clock, so without a clear a game's distance hardly passes that. In 21 of the 2,711 evaluated games that met it, it entered later (Deviations).
- **Only the first ship still has much room to improve.** The runs' second and third ships average 2,238 to 2,324, near the 2,324 limit. Their first ships average 1,294 to 2,068, and most of the difference between runs is there.
- **First ships that reach the boss,** out of 100 games, seeds 1 to 3: `stack` 0, 0, 1; `lstm` 2, 0, 0; `stack-kick` 7, 30, 4; `lstm-kick` 1, 12, 64. That is 118 of 600 with the kickstart and 3 of 600 without, but two runs give 94 of the 118. The other four kickstarted runs give 24 of 400.
- **The kickstart isn't the only way to get the first ship there.** The first pilot had no kickstart and the old reward, and its first ship reached the boss in 14 of 30 games (one run). That is a higher share than in 11 of these 12 runs.
- **The old reward's pilot got about as far.** Its 10M checkpoint reaches 2,030 [1,913, 2,138] in 30 games, but scores only 15,780. The new runs score about three times that.

### The choice for the user

| | `stack-kick` | `lstm-kick` |
|---|---|---|
| Distance | 2,046 | 2,096 |
| Distance by seed | 2,042, 2,089, 2,006 | 2,040, 2,013, 2,234 |
| Score | 48,691 | 47,039 |
| Games past stage 1 | 0 of 300 | 0 of 300 |
| Training speed | about 500 steps/s | about 390 steps/s |
| Phase 1 | passed every time | needed a longer one after 2 of 3 failed |

The plan's tie-breaker picks `stack-kick`, on score alone.

## The four cells

| Cell | Distance | Games past stage 1 | Score | Games that meet a boss | Stages cleared | Frames |
|---|---|---|---|---|---|---|
| `stack` | 2,005 | 0.00 | 46,959 | 1.00 | 0.00 | 5,864 |
| `lstm` | 1,991 | 0.00 | 46,375 | 1.00 | 0.00 | 5,633 |
| `stack-kick` | 2,046 | 0.00 | 48,691 | 1.00 | 0.00 | 5,728 |
| `lstm-kick` | 2,096 | 0.00 | 47,039 | 1.00 | 0.00 | 5,553 |

Means over the cell's runs.

## All runs and the baselines

| Player | Distance | Games past stage 1 | Score | Games that meet a boss | Stages cleared | Frames | Ships left at the first boss |
|---|---|---|---|---|---|---|---|
| stack-seed1 | 1,994 [1,978, 2,007] | 0.00 [0.00, 0.00] | 45,430 [44,031, 46,771] | 1.00 [1.00, 1.00] | 0.00 [0.00, 0.00] | 5,869 [5,729, 6,014] | 1.95 |
| stack-seed2 | 1,986 [1,969, 2,001] | 0.00 [0.00, 0.00] | 46,032 [44,770, 47,254] | 1.00 [1.00, 1.00] | 0.00 [0.00, 0.00] | 5,763 [5,652, 5,883] | 1.96 |
| stack-seed3 | 2,036 [2,018, 2,049] | 0.00 [0.00, 0.00] | 49,414 [47,932, 50,834] | 1.00 [1.00, 1.00] | 0.00 [0.00, 0.00] | 5,959 [5,797, 6,131] | 2.00 |
| lstm-seed1 | 2,038 [2,030, 2,048] | 0.00 [0.00, 0.00] | 50,330 [49,111, 51,507] | 1.00 [1.00, 1.00] | 0.00 [0.00, 0.00] | 5,812 [5,701, 5,934] | 2.02 |
| lstm-seed2 | 1,968 [1,944, 1,987] | 0.00 [0.00, 0.00] | 46,302 [45,065, 47,526] | 1.00 [1.00, 1.00] | 0.00 [0.00, 0.00] | 5,581 [5,495, 5,667] | 1.96 |
| lstm-seed3 | 1,966 [1,940, 1,987] | 0.00 [0.00, 0.00] | 42,493 [41,181, 43,818] | 1.00 [1.00, 1.00] | 0.00 [0.00, 0.00] | 5,507 [5,418, 5,594] | 1.95 |
| stack-kick-seed1 | 2,042 [2,016, 2,065] | 0.00 [0.00, 0.00] | 51,374 [50,184, 52,465] | 1.00 [1.00, 1.00] | 0.00 [0.00, 0.00] | 6,038 [5,884, 6,194] | 2.03 |
| stack-kick-seed2 | 2,089 [2,045, 2,132] | 0.00 [0.00, 0.00] | 46,462 [45,002, 47,928] | 1.00 [1.00, 1.00] | 0.00 [0.00, 0.00] | 5,507 [5,410, 5,606] | 2.23 |
| stack-kick-seed3 | 2,006 [1,977, 2,032] | 0.00 [0.00, 0.00] | 48,238 [46,613, 49,745] | 1.00 [1.00, 1.00] | 0.00 [0.00, 0.00] | 5,638 [5,524, 5,756] | 1.92 |
| lstm-kick-seed1 | 2,040 [2,034, 2,049] | 0.00 [0.00, 0.00] | 45,607 [44,545, 46,679] | 1.00 [1.00, 1.00] | 0.00 [0.00, 0.00] | 5,342 [5,274, 5,411] | 2.01 |
| lstm-kick-seed2 | 2,013 [1,968, 2,054] | 0.00 [0.00, 0.00] | 44,847 [43,451, 46,201] | 1.00 [1.00, 1.00] | 0.00 [0.00, 0.00] | 5,462 [5,360, 5,565] | 2.00 |
| lstm-kick-seed3 | 2,234 [2,209, 2,259] | 0.00 [0.00, 0.00] | 50,664 [49,178, 52,149] | 1.00 [1.00, 1.00] | 0.00 [0.00, 0.00] | 5,855 [5,725, 5,988] | 2.62 |
| Random play | 1,532 [1,480, 1,586] | 0.00 [0.00, 0.00] | 20,846 [19,794, 21,951] | 0.89 [0.82, 0.95] | 0.00 [0.00, 0.00] | 4,438 [4,299, 4,566] | 1.25 |
| The reward smoke's 3M checkpoint | 1,678 [1,620, 1,736] | 0.00 [0.00, 0.00] | 33,125 [31,712, 34,559] | 1.00 [1.00, 1.00] | 0.00 [0.00, 0.00] | 5,242 [5,135, 5,351] | 1.49 |
| The first pilot's 10M checkpoint (old reward) | 2,030 [1,913, 2,138] | 0.00 [0.00, 0.00] | 15,780 [13,450, 18,240] | 1.00 [1.00, 1.00] | 0.00 [0.00, 0.00] | 7,445 [7,154, 7,741] | 2.33 |

Brackets are 95% bootstrap intervals over the games (10,000 resamples, seed 0): the luck of the games, not of training.

## During training

| Steps | `stack-seed1` | `lstm-seed1` | `stack-kick-seed1` | `lstm-kick-seed1` | `stack-seed2` | `lstm-seed2` | `stack-kick-seed2` | `lstm-kick-seed2` | `stack-seed3` | `lstm-seed3` | `stack-kick-seed3` | `lstm-kick-seed3` |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1M | 1,480 | 1,513 | 1,687 | n/a | 1,469 | 1,630 | 1,756 | n/a | 1,744 | 1,507 | 1,800 | n/a |
| 2M | 1,650 | 1,721 | 1,821 | 1,713 | 1,585 | 1,794 | 1,669 | 1,862 | 1,953 | 1,431 | 1,817 | 1,672 |
| 3M | 1,753 | 1,974 | 2,068 | 1,825 | 1,549 | 1,923 | 1,799 | 2,019 | 2,036 | 1,451 | 1,928 | 1,940 |
| 4M | 1,933 | 1,911 | 1,955 | 1,890 | 1,776 | 1,987 | 1,924 | 1,845 | 2,000 | 1,839 | 1,932 | 2,075 |
| 5M | 1,943 | 1,943 | 1,848 | 2,033 | 1,954 | 1,891 | 2,031 | 1,895 | 2,050 | 1,937 | 2,040 | 2,121 |
| 6M | 1,964 | 2,032 | 2,068 | 2,045 | 2,033 | 1,827 | 2,076 | 1,906 | 1,989 | 1,789 | 2,062 | 2,054 |
| 7M | 1,976 | 1,957 | 1,940 | 2,028 | 1,733 | 2,000 | 2,026 | 2,067 | 1,963 | 1,984 | 2,002 | 2,093 |
| 8M | 1,990 | 2,041 | 2,047 | 2,018 | 1,984 | 1,954 | 2,068 | 2,079 | 2,019 | 1,980 | 2,027 | 2,177 |
| 9M | 1,995 | 2,035 | 1,967 | 2,054 | 2,024 | 1,986 | 2,118 | 2,076 | 1,966 | 1,987 | 2,082 | 2,252 |

The mean distance of 10 games per cell of the table: too few to judge by.

## The kickstart's phase 1

| Run | Check | Steps | Learning rate at the start | Best update | Cross-entropy | Best constant guess | Blind control | Network beats the constant by | Blind beats the constant by | Network beats blind by | Distance | Score | Games past stage 1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `stack-kick-seed1` | passed | 499,712 | 0.00025 | 900 | 2.370 | 2.615 | 2.677 | 0.245 | -0.061 | 0.307 [0.204, 0.440] | 1,422 | 20,240 | 0.00 |
| `lstm-kick-seed1` | passed | 1,499,136 | 0.000125 | 2,900 | 2.402 | 2.615 | 2.681 | 0.213 | -0.066 | 0.279 [0.157, 0.454] | 1,530 | 22,013 | 0.00 |
| `stack-kick-seed2` | passed | 499,712 | 0.00025 | 500 | 2.492 | 2.615 | 2.682 | 0.124 | -0.067 | 0.190 [0.112, 0.293] | 1,513 | 21,057 | 0.00 |
| `lstm-kick-seed2` | passed | 1,499,136 | 0.000125 | 2,400 | 2.465 | 2.615 | 2.685 | 0.150 | -0.070 | 0.220 [0.122, 0.307] | 1,540 | 23,107 | 0.00 |
| `stack-kick-seed3` | passed | 499,712 | 0.00025 | 800 | 2.382 | 2.615 | 2.691 | 0.234 | -0.076 | 0.309 [0.219, 0.444] | 1,598 | 24,133 | 0.00 |
| `lstm-kick-seed3` | passed | 1,499,136 | 0.000125 | 2,800 | 2.400 | 2.615 | 2.668 | 0.216 | -0.053 | 0.268 [0.186, 0.364] | 1,640 | 23,787 | 0.00 |

All on the judging recording (`24107-0012`), which neither trained nor picked anything; the update was picked on `24107-0011`. The best constant guess is that recording's own action frequencies. The blind control is the same network, trained from the same start on one unchanging frame. The check: the network beats the constant guess, by more than the control does, with the whole 95% interval of its lead over the control (a bootstrap over blocks of 64 steps) above 0. The games are the network's that had only imitated, 30 each. 45,428 of the recordings' 54,139 valid steps could be learned from.

What phase 1 hands over: the critic's mean squared error beside that of always predicting the training recordings' mean return, and the cross-entropy of the direction and the shot alone beside guessing by the training recordings' frequencies.

| Run | Critic's error | A constant's error | Direction | Shot |
|---|---|---|---|---|
| `stack-kick-seed1` | 51.75 | 52.67 | 1.642 / 1.953 | 0.690 / 0.693 |
| `lstm-kick-seed1` | 47.29 | 52.67 | 1.706 / 1.953 | 0.676 / 0.693 |
| `stack-kick-seed2` | 39.31 | 52.67 | 1.766 / 1.953 | 0.695 / 0.693 |
| `lstm-kick-seed2` | 53.99 | 52.67 | 1.751 / 1.953 | 0.686 / 0.693 |
| `stack-kick-seed3` | 46.11 | 52.67 | 1.666 / 1.953 | 0.692 / 0.693 |
| `lstm-kick-seed3` | 50.31 | 52.67 | 1.689 / 1.953 | 0.686 / 0.693 |

## How it ran

- Baselines: 230 games, all as recorded; the first boss entered at clock 2321 to 2324.
- Alone: `lstm-kick` 345 steps/s, 11.9 GB of commit, 5.8 GB of GPU memory, `stack-kick` 437 steps/s, 12.8 GB of commit, 6.8 GB of GPU memory.
- Together: 21.4 GB of commit, 9.6 GB of GPU memory, combined speed 1.34. Two at once: no (GPU memory 9.6 GB, over 8.5).
- The runs ended one at a time (GPU memory 9.6 GB, over 8.5).
- Evaluation workers that died: 1. Trainers that died: 0.
  - 2026-12-15T17:49:31Z: worker, exit code 3, task ['stack-seed3', 9000000, 'clip', 7, '4c357f4792ab4c019b0684437cb9f0a3'], memory {'private_gb': 12.42, 'resident_gb': 4.0}
- `stack-seed1/checkpoint.pt`: step 10000384, SHA-256 `a5feef7ae0deb6558242aa23882aab25cb3050515dbcf903667d9bddaef5b2a0`, trained by the code at `a5081b9`
- `lstm-seed1/checkpoint.pt`: step 10000384, SHA-256 `7e5b11ee142e5a43f31a7a3d5e2e500ad6bc8f14a33c329e4af2c4622084fd2d`, trained by the code at `a5081b9`
- `stack-kick-seed1/checkpoint.pt`: step 10000384, SHA-256 `d305fdbb2a0dd39c2055a63f1bcf8137ddc9b0713422b90f27a9d22d036c2e8c`, trained by the code at `a5081b9`
- `lstm-kick-seed1/checkpoint.pt`: step 10000384, SHA-256 `9c9dd6792c33fb8f5d6604dba3bfe2dcbee1cae3e8b34aa57738dad2360c8e90`, trained by the code at `0d8a456`
- `stack-seed2/checkpoint.pt`: step 10000384, SHA-256 `3ce93a32662d812b4d380d1a0e6211f33af94278dc8ce5725a83b3956a90cbbc`, trained by the code at `0d8a456`
- `lstm-seed2/checkpoint.pt`: step 10000384, SHA-256 `a105ca863a4386008df360744defdcfcd7eb5a706e6eb743a90097bff4c5c0eb`, trained by the code at `0d8a456`
- `stack-kick-seed2/checkpoint.pt`: step 10000384, SHA-256 `3489f34b905d28386154f9200b6c4841b8b10572ad758c5084d2008694989dcc`, trained by the code at `0d8a456`
- `lstm-kick-seed2/checkpoint.pt`: step 10000384, SHA-256 `0ec0aaef07506539db00477319251596d9ef2fc590c1deabebf13943ebf39f0c`, trained by the code at `0d8a456`
- `stack-seed3/checkpoint.pt`: step 10000384, SHA-256 `79ce5d1edafae08d968ee5e978f73fc7a799182d5ef05233416b1ab2c382ba7d`, trained by the code at `0d8a456`
- `lstm-seed3/checkpoint.pt`: step 10000384, SHA-256 `346f9b88c9e1b5d0452503b2bb534f45ca418f787e054016078995fd58ade590`, trained by the code at `0d8a456`
- `stack-kick-seed3/checkpoint.pt`: step 10000384, SHA-256 `796bbea3c2fd70997f4631c06223ec3e502950077c55021f2d301e1c7e60e77f`, trained by the code at `0d8a456`
- `lstm-kick-seed3/checkpoint.pt`: step 10000384, SHA-256 `44df589528ed0cd4e4d095cfbad56cc0583cb6abc3008565277f2c503e4f0574`, trained by the code at `0d8a456`

## Checks

- checks.check_actions (exhaustive): Gunbird's mask keeps exactly 36 of the 144 flat actions, one per direction x shot x bomb combination, none twice; 144 actions enumerated, 36 kept, each of the 36 combinations once
- checks.check_blind (assertion): phase 1's own training, picking and judging, both networks, on made-up recordings whose frames show the action and whose held-out action frequencies differ from the training ones: the network that sees passes; a blind one from another seed, judged against the blind control, fails; so does it when the judging recording's frequencies are the training ones; nats better than the best constant guess: stack-kick blind -0.221, stack-kick blind, usual frequencies -0.069, stack-kick sees +1.229, lstm-kick blind -0.191, lstm-kick blind, usual frequencies -0.136, lstm-kick sees +0.511
- checks.check_budget (assertion): phase 1's whole rollouts and updates, the last step of every cell, the learning rate across the join of the two phases and the pull's weight are plan.md's, from the settings the trainers use; phase 1 is 499,712 steps in 1,952 updates for stack-kick and 1,499,136 in 5,856 for lstm-kick; every run ends at step 10,000,384
- checks.check_ceiling (assertion): a measured projection on the budget goes on and one over it stops before any run; runs slowing down until the projection passes the budget start no new run, let the two going finish, and end in a stop that a resume keeps (finishing an interrupted run) and --accept-projection lifts; a run whose phase 1 failed keeps its cell's three runs waiting while the other nine train, until --release; at the planned speed all 12 start; a scheduler that ignores the budget fails; the slowed run stopped after 6 of 12 runs, at the projection, not the budget; the planted mistake found
- checks.check_cells (assertion): the settings every trainer builds (network, PPO, schedule, environments, evaluations) are equal across the four cells except the encoder's input, the recurrent core, the kickstart and lstm-kick's longer phase 1, and equal plan.md's values; an altered cell is found; 35 settings a cell, 4 comparisons, 13 of plan.md's values; an altered one found
- checks.check_distance (Hypothesis): on random timelines of ships, bosses and scenes, each ship's clock and the game's mean equal a frame-by-frame count; a boss fight made longer never changes a game's distance; a clock that runs on through bosses, or that forgets the ships still left, fails; a boss byte that rises twice in a stage or at different clocks is reported; 1000 timelines; both planted mistakes found; 3 wrong boss bytes reported
- checks.check_game (assertion): with two finished runs waiting, each recorded game is played before any final game, is copied, replays to the same score and is in index.jsonl before the final games end; killed workers, a scheduler stopped after the first delivery and started again, and an unfinished copy give one line a run; a changed copy is refused; 2 runs' games, one of them after its worker died, in the index before 6 final games; replayed to 3 and 3 points (12 s)
- checks.check_gpu (assertion): with stand-ins for nvidia-smi: its number is read; one that fails, is missing or says nothing gives no sample and raises nothing; training never asks; a measurement without a single sample is refused; 4 kinds of failure give no sample; a measurement with none is refused
- checks.check_length (assertion): a finished phase 1 recorded by the earlier code, or at another length or rate, stops the run before anything trains if its cell has other settings now, and not if they are the same, the cell is held or its folder is gone; a scheduler that doesn't look goes on with it; 8 cases; a scheduler that doesn't look takes the earlier phase 1 for the new one
- checks.check_order (assertion): simulated runs of random lengths, one or two at once, with interruptions: no cell starts a seed before all four have started the one before, an interrupted run goes first, every run ends once; a queue ordered by cell fails; 200 simulated runs; a queue by cell is refused
- checks.check_overlap (assertion): with each network and a teacher of the same network, on 2 environment groups: the update's forward returns the rollout's stored log-probs and values, and the teacher's one long pass its stored logits; a trainer whose LSTM state isn't written back fails; saving and loading mid-fade gives the same weights, optimizer and pull; both networks and their teachers on cpu, cuda; the planted stale state found
- checks.check_pair (assertion): the measure stage's throwaway runs, through the scheduler and its trainer processes: every weight and the optimizer's state of a run trained beside another equal the same run's trained alone; one weight moved by one step of its precision is found (the smoke compares its own measure stage's kickstarted runs, instead of training them again here); stack and lstm the same beside another run as alone; a moved weight found
- checks.check_progress (assertion): a rename that keeps failing (as Windows does onto a file another process has open) is logged and skipped, a transient one retried; state writes still raise; the shares come from {game: {term: count}} rows; persistent and transient rename failures, a state write that waits and then raises, nested reward terms
- checks.check_protocol (assertion): PROTOCOL holds plan.md's values; training's environments and every evaluation's come from the same EnvSpec; Gunbird's get exactly PROTOCOL with one credit, the evaluation's inside the distance clock with Gunbird's boss byte, training's without it; 10 settings the same in training and evaluation, one credit, the boss byte 0x27d
- checks.check_restart (assertion): main() with a run's ledger or state there and no --resume exits naming --resume and leaves every file as it was; with --resume, or in an empty folder, it goes on to entry.Run, which keeps or starts the ledger; refused over a ledger and over a state folder with every file unchanged; a first start and a resume go on, the resume appending to the ledger
- checks.check_reward (table, Hypothesis): the 8 combinations of a score rise, a lost ship and a stage clear as worked by hand, and +1 for 200 and for 10,000 points; on random pairs of RAM readings the reward is the table's rule over the harness's counts; a test-core game's rewards are the rule's and its weighted terms, with a step that scores and loses a ship; versions that add the terms up or pay by size fail; 9 rows; 300 RAM pairs over stage, lives, game_over, playing, score; 600 test-core steps, 14 of them with a score rise and a lost ship; both planted mistakes found
- checks.check_rule (table, exhaustive): each reading and outcome of the rule with values on and beside every boundary, ties as half wins, and the 2% and 4% plan.md states for a clear reading by luck, by counting all 400 arrangements; every boundary of 18 pairs and of 9; 100 pairs of win counts; by luck 1/50 one way and 1/25 either way
- checks.check_run_code (assertion): in a scratch repository whose src/, run.sh and lib/ change between commits, each run's recorded commit and inputs are those of the commit in its own job.json, not of another run's or of HEAD, and a commit the clone lacks is an error; a lookup at HEAD is found; 4 runs of 2 commits under a third
- checks.check_spawn (assertion): in fresh interpreters: main.py as a spawned process imports it, the environment factory, random play's worker and the scheduler load no torch, and numpy first loads with OPENBLAS_NUM_THREADS=1; a planted torch import and an early numpy are seen; environments, random play and the scheduler are torch-free; both planted mistakes seen
- checks.check_trainers (assertion): a trainer that ends, dies, falls silent or ignores a stop is seen as what it is and leaves no process behind, its own children included; one left by an earlier scheduler is killed before its run starts again; a trainer whose scheduler is gone knows it; an end, a death, silence, a stop obeyed and ignored, an orphan and a dead scheduler

## Deviations from the plan

- **Premise P9 doesn't always hold: the first boss can enter late.** The plan assumes that it enters at the same clock value in every game, and stops the run if the baselines show otherwise. They didn't, and nothing checked the trained agents' games. In 21 of the 2,711 evaluated games that met the boss, it entered 6 to 126 frames late. All 21 are from kickstarted runs, 14 of them played by networks that had only imitated. None of the 1,407 games of the plain runs and the baselines shows it.
- **Why the boss enters late: a bomb is still going off when the stage's scroll ends.** The scroll itself ends on time, at clock 2,321 to 2,324. The game then holds the boss back until the bomb is over. All 21 late games were replayed after the run, and each ended exactly as stored. With the same inputs, but without the bombs pressed near the scroll's end, the boss enters on time in 21 of 21.
- **What a late boss does to the distance:** the fault is in our clock, not in the game. The clock counts until the boss enters, also while the stage stands still. So a late bomb can add up to about 128 frames to each ship that reaches the boss, without it getting any farther. Only one final game is affected: `lstm-kick` seed 2, game seed 1070, where the boss entered at 2,450 and the distance is 2,334. With every clock held to 2,324, that game loses 84 frames and the run's mean 0.8. No run pair changes sides, so the rule gives the same result.
- **The plan was changed during the run, each time before the runs it affects** (plan.md, "Plan changes"): phase 1's check; phase 1's critic, which no longer shapes the features the network learns, in both kickstarted cells; the LayerNorm in the LSTM cells; `lstm-kick`'s longer phase 1; the order of the runs; and the budget, from 5,000 to 5,760 minutes. The hypothesis, the rule and the metrics didn't change.
- **`lstm-kick` got a second attempt at its settings; the other cells didn't.** Its first phase 1 failed the check on 2 of 3 seeds. The new one was chosen on phase 1's check, before any `lstm-kick` run had played PPO. All three first phase 1s were dropped, the one that passed included.
- **The runs used two versions of the code.** `stack`, `lstm` and `stack-kick` seed 1 ran at `a5081b9`, the other nine at `0d8a456`, which changes only `lstm-kick`'s phase 1 and the reporting. In small CPU runs the other three cells end with the same weights under both. `run_code` in results.json gives each run's version.
- **The run was started six times.** The first job was stopped on purpose to let the LSTM cells in. The second crashed at once: the projection had no speed for the LSTM. Renaming one state file (`parallel.json`) got past that. The third stopped at a wrong projection, the fourth and fifth at planned pauses. `stack-kick` seed 1 was resumed from a checkpoint at 606,208 steps, with new games in its environments.
- **One number in the run's state was corrected by hand, with the supervisor's OK.** The projection counted finished training twice and gave 5,773 minutes, over the 5,760 ceiling. It was set to 5,321 in `measure.json`, which keeps the old value and the reason. No result depends on it.
- **`lstm-kick`'s pilot was started by accident beside `stack-kick` seed 1** and stopped after about 2 minutes. That run trained more slowly from 4.70M to 4.74M steps. Nothing else in it was touched.
- **Time outside the run's clock.** `wall_clock_s` is 4,528 minutes. The pilot for `lstm-kick` and a GPU smoke add 116, which makes 4,644 of the 5,760. Two short phase 1 pilots before the run took another 58, and the GPU checks before it weren't added up. Downloads weren't measured.
- **results.json says `dirty: true` for the code, but the code was clean.** All six starts recorded a clean tree. At the end the run's own `games.csv` and `training.csv` were there, and the check counts them as changes.

## Figures

- none

## Reproduce

```sh
./run.sh
```

The full command, on TheaterPC: `GTHRUN_PYTHON=<CPython 3.12 python.exe> ./run.sh --device cuda --data-dir <harness data> --rom-dir <ROMs> --demos <the demo set> --checkpoints-dir <earlier runs' files> --ram-cap-gb 26 --exploratory --lstm-norm yes`; a resume repeats every argument plus `--resume`.
It needs the earlier runs' checkpoints and the exported recordings, which run.sh can't remake. No reproduction is planned (plan.md, "Budget"), and one would be a new sample, not a repeat.

Expected wall clock: about 83.3 h.
Tolerances (plan.md): `distance_mean: 30%`; `past_stage1_rate: 0.2`; `score_mean: 40%`; `history_wins: 6`; `kickstart_wins: 6`.
A rerun reproduces when every criterion's verdict is unchanged and each toleranced metric is within its tolerance.

## Notes

- **One evaluation worker died,** at 12:49 ET on 2026-12-15, with exit code 3, while playing `stack-seed3`'s recorded game at 9M steps. A new worker played it again and it finished on the second try, so no game is missing. The cause is unknown: its log was empty, Windows logged nothing we could read, and running out of memory would have given code 77. The run was using 12.4 GB of its 26 GB cap.
- **The luck of the games hardly touches the outcome.** With each run's games drawn again, it stays "close" in 99.6% of tries. The luck of training is the larger unknown, and 3 seeds measure it poorly.
- **One run went on to 25M steps, and still never clears stage 1.** `lstm-kick` seed 3, picked by Zoey after these results, gives 0 clears in 100 games at 15M, 20M and 25M. By the plan's table it "lasts longer but doesn't win": a ship lasts a little longer at the boss than at 10M, only just past the table's line. Its first ship does get there in 97 of 100 games, up from 64. It is outside the 2x2's comparison: [extend/results.md](extend/results.md).
- **Known faults in the frozen code,** none of which changes a result: the projection counts finished training twice after a resume, and crashes when a held network is let in; `--accept-projection` removes the time ceiling altogether; some comments still call the LayerNorm a proposal; and the command it writes under Reproduce lacked `--lstm-norm yes`, which the run requires (corrected above).
- **Why the 25M agent leaves power-ups at the boss** (ZOE-188): [powerups/README.md](powerups/README.md).
- **Per-game data:** [games.csv](games.csv) has every evaluated game and [training.csv](training.csv) the training curves. `analysis/numbers_2x2.py` recomputes the rule and the Reading's numbers from them, and `analysis/reading.py` adds this text to the run's own results.md, which is kept in the clone that ran, `D:\research\gunbird-2x2\run-0d8a456`, on TheaterPC.
- **Dates:** the date at the top is the day the run ended. It began on 2026-12-13.
- **For later experiments:** this distance needs a clock that counts only while the scroll moves. Until it has one, report late bosses in the trained agents' games beside it.
- **Where the files are:** the run folder (evaluations, recordings, clips, logs, snapshots; 4,298 files) is copied to `D:\research\checkpoints\gunbird-2x2\run-folder-0d8a456` on TheaterPC, the final checkpoints to `runs\` beside it and the recorded 10M games to `games\`. Every copy equals its source by SHA-256.
