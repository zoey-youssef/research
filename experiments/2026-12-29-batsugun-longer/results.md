# batsugun-longer - do 40M more frames make Batsugun's two agents better?: results

**Yes, and by the plan's mark the 80M agents teach.** At 80M frames they lose 1.68 and 1.90 ships a minute in 100 test games each, a mean of **1.79**. The mark was under 2.11, which is what the same agents lost at 40M.

- **That is 15% fewer ships lost** (11 to 19%, for luck in the test games alone).
- **Agent 1's gain is clear, agent 2's hardly is in the test games alone:** 23% (18 to 28%) and 7% (0 to 13%). In training agent 2 gained 16%.
- **The first boss falls more often:** they pass stage 1 in 58 and 44 of 100 games, against 20 and 38 at 40M.
- **Half a million frames earlier they were as good:** a mean of 1.75.
- **Two agents give a lead, not a finding.**

![Ships lost a minute, in training and in the test games](figures/answer.png)

Experiment `2026-12-29-batsugun-longer`, trained in the night to 2026-12-30 at research `e9a78742`, exploratory. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json). Written by [analysis/reading.py](analysis/reading.py).

## The mark

| Ships lost a minute | Agent 1 | Agent 2 | Mean |
| --- | --- | --- | --- |
| At 40M frames | 2.18 (2.09 to 2.28) | 2.04 (1.95 to 2.13) | 2.11 (2.05 to 2.18) |
| At 79.5M frames | 1.70 (1.63 to 1.79) | 1.80 (1.70 to 1.92) | 1.75 (1.69 to 1.82) |
| At 80M frames | 1.68 (1.60 to 1.77) | 1.90 (1.80 to 2.01) | **1.79 (1.73 to 1.86)** |

- The ranges are 95%, for luck in the test games alone. Another pair of agents could differ by more.
- The rows at 40M are [batsugun-alone's](../2026-12-28-batsugun-alone/results.md), on the same 100 starts.

## Beside the mark

| Frames | Reaches the first boss, of 100 | Passes stage 1, of 100 | Return | Score |
| --- | --- | --- | --- | --- |
| 40M | 74 and 81 | 20 and 38 | 70.7 and 77.4 | 56522 and 68364 |
| 79.5M | 94 and 86 | 61 and 50 | 92.9 and 87.0 | 84715 and 81087 |
| 80M | 93 and 83 | 58 and 44 | 93.2 and 79.8 | 86117 and 74769 |

**In training the gain is alike:** 19% fewer ships lost from 40M to 80M, and nearly the same for both agents:

| In training, the 2M frames to | 40M | 44M | 48M | 52M | 56M | 60M | 64M | 68M | 72M | 76M | 80M |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Ships lost a minute, agent 1 | 2.18 | 2.08 | 2.06 | 1.88 | 1.93 | 1.97 | 1.87 | 1.85 | 1.79 | 1.77 | 1.69 |
| Ships lost a minute, agent 2 | 2.11 | 2.07 | 2.02 | 2.04 | 2.02 | 1.91 | 1.93 | 1.86 | 1.86 | 1.80 | 1.77 |
| First boss beaten, of 100 games, agent 1 | 21 | 31 | 32 | 46 | 41 | 36 | 48 | 41 | 45 | 55 | 57 |
| First boss beaten, of 100 games, agent 2 | 26 | 34 | 34 | 34 | 32 | 41 | 41 | 45 | 46 | 51 | 54 |

- **The level stretch from 32M to 40M frames wasn't the end.** I had expected only a small gain from it.
- **Agent 2's small gain in the tests** has two sides: its network at 40M did better in the tests than in the training before it (2.04 against 2.11), and the one at 80M did worse (1.90 against 1.77). A saved network can lie some percent off its training, as the plan says (P4).
- **Whether more than 80M frames would help is open.** The learning rate fell to its end at 80M, and the last 10M frames still show a gain.

![The training](figures/training.png)

The dotted line is where this run begins. The jump in bombs there comes from the count: all games began anew, so bombs were used before any game had ended.

## What this can't say

- **Whether better teachers make a better student.** The three-game run doesn't compare that.
- **What made them better:** more frames, or the lower learning rate that came with them.
- **Whether they dodge.** Fewer ships lost can also come from a good place and well-used bombs.

## Verdicts

| Claim | Verdict | Evidence |
| --- | --- | --- |

No claim is under test.

## Metrics

| Metric | Value | Unit | n | CI |
| --- | --- | --- | --- | --- |
| ships_per_min[agent 1, 79.5M] | 1.705 | lost ships a minute of play | 100 | [1.628, 1.786] at 0.95 |
| return[agent 1, 79.5M] | 92.93 | reward of a game | 100 | [88.16, 97.63] at 0.95 |
| score[agent 1, 79.5M] | 8.472e+04 | points a game | 100 | [7.88e+04, 9.029e+04] at 0.95 |
| bombs[agent 1, 79.5M] | 8.62 | a game | 100 | [8.48, 8.74] at 0.95 |
| reached_boss[agent 1, 79.5M] | 94 | games | 100 |  |
| past_stage_1[agent 1, 79.5M] | 61 | games | 100 |  |
| boss_beaten[agent 1, 79.5M] | 61 | games | 100 |  |
| cut_off[agent 1, 79.5M] | 0 | games | 100 |  |
| ships_per_min[agent 2, 79.5M] | 1.805 | lost ships a minute of play | 100 | [1.704, 1.916] at 0.95 |
| return[agent 2, 79.5M] | 87.01 | reward of a game | 100 | [81.86, 92.43] at 0.95 |
| score[agent 2, 79.5M] | 8.109e+04 | points a game | 100 | [7.433e+04, 8.804e+04] at 0.95 |
| bombs[agent 2, 79.5M] | 8.65 | a game | 100 | [8.52, 8.76] at 0.95 |
| reached_boss[agent 2, 79.5M] | 86 | games | 100 |  |
| past_stage_1[agent 2, 79.5M] | 50 | games | 100 |  |
| boss_beaten[agent 2, 79.5M] | 50 | games | 100 |  |
| cut_off[agent 2, 79.5M] | 0 | games | 100 |  |
| ships_per_min_mean[79.5M] | 1.755 | lost ships a minute, mean of both agents | 200 | [1.692, 1.822] at 0.95 |
| ships_per_min[agent 1, 80M] | 1.684 | lost ships a minute of play | 100 | [1.603, 1.77] at 0.95 |
| return[agent 1, 80M] | 93.15 | reward of a game | 100 | [87.92, 98.73] at 0.95 |
| score[agent 1, 80M] | 8.612e+04 | points a game | 100 | [7.993e+04, 9.245e+04] at 0.95 |
| bombs[agent 1, 80M] | 8.55 | a game | 100 | [8.41, 8.68] at 0.95 |
| reached_boss[agent 1, 80M] | 93 | games | 100 |  |
| past_stage_1[agent 1, 80M] | 58 | games | 100 |  |
| boss_beaten[agent 1, 80M] | 58 | games | 100 |  |
| cut_off[agent 1, 80M] | 0 | games | 100 |  |
| ships_per_min[agent 2, 80M] | 1.902 | lost ships a minute of play | 100 | [1.804, 2.007] at 0.95 |
| return[agent 2, 80M] | 79.79 | reward of a game | 100 | [75.36, 84.5] at 0.95 |
| score[agent 2, 80M] | 7.477e+04 | points a game | 100 | [6.737e+04, 8.263e+04] at 0.95 |
| bombs[agent 2, 80M] | 8.65 | a game | 100 | [8.54, 8.76] at 0.95 |
| reached_boss[agent 2, 80M] | 83 | games | 100 |  |
| past_stage_1[agent 2, 80M] | 44 | games | 100 |  |
| boss_beaten[agent 2, 80M] | 44 | games | 100 |  |
| cut_off[agent 2, 80M] | 0 | games | 100 |  |
| ships_per_min_mean[80M] | 1.793 | lost ships a minute, mean of both agents | 200 | [1.727, 1.863] at 0.95 |
| fewer_ships_lost[80M against 40M] | 0.1505 | share, mean of both agents | 400 | [0.1084, 0.1911] at 0.95 |
| fewer_ships_lost[agent 1, 80M against 40M] | 0.2281 | share | 200 | [0.1753, 0.2771] at 0.95 |
| fewer_ships_lost[agent 2, 80M against 40M] | 0.0675 | share | 200 | [-0.0009322, 0.1316] at 0.95 |
| changed_settings | 0 | settings that shape the training and differ from batsugun-alone's | 1 |  |

## Checks

- **The same training:** 0 settings that shape it differ from batsugun-alone's, compared file against file.
- **The start:** both stored states had the SHA-256 written in the code, and loaded exactly. The old folder's files have the same hashes after the run.
- **The smoke** passed on the Mac (14 minutes): a start from stored states, a kill, a pause, a damaged state, the time limit. It ran without run.sh's own set-up, to save the Mac's disk; the PC's jobs ran through run.sh.
- **On the PC's card:** the pause with a made-up watcher passed. In the speed test one agent was killed on purpose and went on exactly. Its speed, 1703 decisions a second, is 103% of the first 40M frames'.
- **Both pause buttons, pressed in the first minutes:** the runs were off the card in 3 seconds, and went on from the same iteration.
- **The pause with the PC's own watcher hasn't passed.** That test was put off on 2026-12-27.
- **games.csv against the run's own reading:** `analysis/reading.py` stops if they differ.

## Deviations from the plan

- **The 80M networks were tested first,** then those at 79.5M. The first try to test them stopped after 4 seconds, before a game was played: a file was missing in the folder made for it.
- **results.json is marked exploratory,** since the training isn't repeated (plan.md, "Tolerances"). `env` lists the Mac's packages, where the test games ran.

## Figures

- [answer.png](figures/answer.png) and [training.png](figures/training.png), above.

## Reproduce

```sh
python3 experiments/2026-12-29-batsugun-longer/analysis/reading.py
uv run --with matplotlib==3.10.3 experiments/2026-12-29-batsugun-longer/analysis/figures.py
```

That writes this page, results.json and the figures again from the numbers kept beside them, in about a minute. The training isn't repeated. The check of its settings is part of `./run.sh --smoke`, about 14 minutes on the Mac, with the plan's tolerance: `changed_settings` 0.

## Notes

- **Training:** 3.2 hours for both agents side by side. No fault and no alarm. One pause of 16 seconds, the test of the buttons. Peak on the card 7.8 GB.
- **The PC's time:** about 210 of 300 minutes, with every check.
- **Test games:** 400, none cut off at 10 minutes.
- **Downloads:** none.
