# game-token - does a transformer that is told its game copy three teachers in one network better than today's?: results

**The comparison itself was not run:** the trial before it ended the experiment, so the question above has no answer.

The outcome: trial's stop. It leads to: no sign of a useful gain from this transformer with this training. Back to the talk: a small own part for each game, or attention after the convolutions.

Experiment `2026-12-30-game-token`, run on 2026-12-30 at research `d2f560be032b` (code id `inputs.src` `ff90cd187408`). Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json).

## Verdicts

| Claim | Verdict | Evidence |
|---|---|---|

## Metrics

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| trial_behind | 0.2001 | 1 | 1 |  |

## What the trial showed

The run ended at the plan's stop after the trial: the transformer was 0.200 behind today's network, each at its best rate, and the limit was 0.15. No start of the comparison itself was trained.

Distance closed on Gunhed, copied alone from 80 stored games and judged on 10 others, by learning rate. 1 is the teacher. 0 is the distance of an untrained network on the games kept aside for the marks (0.505); on the trial's 10 games an untrained network is further away (0.541 and 0.540), so both begin a little under 0. Measured from there instead, the transformer would be 0.19 behind, still over the limit.

| Updates | Today's, 0.0001 | Today's, 0.0003 | Today's, 0.001 | Transformer, 0.0001 | Transformer, 0.0003 | Transformer, 0.001 | Transformer, 0.003 |
|---|---|---|---|---|---|---|---|
| 0 | -0.071 | -0.071 | -0.071 | -0.070 | -0.070 | -0.070 | -0.070 |
| 250 | 0.120 | 0.345 | 0.491 | 0.099 | 0.134 | 0.190 | 0.306 |
| 500 | 0.347 | 0.453 | 0.692 | 0.169 | 0.252 | 0.359 | 0.437 |
| 750 | 0.475 | 0.568 | 0.802 | 0.249 | 0.342 | 0.558 | 0.563 |
| 1000 | 0.500 | 0.628 | 0.840 | 0.295 | 0.385 | 0.609 | 0.613 |
| 1250 | 0.513 | 0.674 | 0.853 | 0.314 | 0.408 | 0.635 | 0.629 |
| 1500 | 0.524 | 0.694 | 0.864 | 0.325 | 0.431 | 0.658 | 0.664 |

Every point is in [curves.csv](curves.csv), with the distances themselves.

- **At every rate that both tried, the transformer was behind:** by 0.199, 0.262 and 0.206 at 0.0001, 0.0003 and 0.001.
- **A higher rate hardly helped it any more:** 0.658 at 0.001 and 0.664 at 0.003.
- **Today's network did much better at 0.001 than at 0.0003:** 0.864 against 0.694. That is after 1,500 updates, on Gunhed alone. The stored copies behind the gap that led to this experiment were trained at 0.0003 for 4,000 updates, and there the copy of Gunhed alone reached 0.889 and the copy of three games 0.797. So the rate may matter much less in longer training (other judged games and another course of the rate there, so the numbers can't be compared directly), and a better rate may lift both copies alike and leave the gap as it is. This run didn't measure whether the rate has a part in the gap. 0.001 was the highest rate tried for today's network, whose best may lie higher: the plan tries a rate beyond the edge only for the transformer.
- **The stop rests on that better rate:** the transformer's best is only 0.029 behind today's network at 0.0003. By the plan's rule today's network takes 0.001, since that is more than 0.05 better.

## What it doesn't show

- **Sharing between games wasn't tested.** The trial copies Gunhed alone.
- **The game token wasn't tested.** With one game there is nothing to tell apart.
- **It is one training for each network and rate,** from one start, so there is no spread and no interval. How much another start would change the 0.200 isn't known.
- **It is 1,500 updates,** not the 4,000 of a start. Whether the transformer would catch up in longer training is open.
- It is this transformer (8x8 squares, width 128, 4 blocks) with this training, not transformers in general.

## Checks

- checks.check_chain (hand-worked, planted fault): the order of the steps to every end of the plan, with made-up readings; the memory drawn on; a step that dies goes on while it gets further and ends the run when it doesn't; other pictures in one start; the expected end; the news, an end and a silence reach whoever waits; 9 ends, 6 ways to die
- checks.check_copying (hand-worked, comparison): the learning rate's rise and fall; the marks' games, the trial's and the others apart; a step in parts and over games against the whole; both networks of a start on the same weights again; the pictures' order the same at any speed, for any network, and after a stop; each game told by its own number; a step in parts, and over games, against the whole: T 3.9e-04, C 2.1e-07, B 1.8e-07
- checks.check_marks (hand-worked): every row of the marks, the trial's rules, the early stop and the outcomes, at each limit and beside it; Student's t against its integral; all rows

## Deviations from the plan

- none

## Figures

- none

## Reproduce

```sh
./run.sh
```

With `--device mps --teachers GAME=STATE ... --data-dir <the harness's data folder> --rom-dir <the ROMs>`, and the stored games under `runs/2026-12-30-game-token/games/`. No second run is planned (plan.md, "Tolerances").

Expected wall clock: about 23.5 h for the whole plan; this run ended at the trial's stop after 2.3 h.
Tolerances (plan.md): none.
A rerun reproduces when every criterion's verdict is unchanged and each toleranced metric is within its tolerance.

## Notes

- Worth running next: today's network at 0.001, on three games and on Gunhed alone, for 4,000 updates. It would show whether the gap remains at the better rate.
- The memory check trained both networks on the three games for 500 updates at 0.0003, one start: in Gunhed today's reached 0.399 and the transformer 0.286 (curves.csv, step `memory`). It checks memory only: far too short, and one start, to say anything about sharing between games.
