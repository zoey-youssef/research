# copy-rate - does a better learning rate shrink Gunhed's gap?: results

The outcome at 0.001: open. It leads to: Zoey's decision: more starts, which need a small change of the code, or leave it.

The learning rate: open whether the rate shrinks the gap.

At 0.0003 three games in one network are 0.085 behind Gunhed alone, in Gunhed, 95% range 0.070 to 0.099, by start 0.072, 0.094, 0.089. They leave 1.73 times as much undone.

At 0.001 three games in one network are 0.053 behind Gunhed alone, in Gunhed, 95% range 0.039 to 0.068, by start 0.052, 0.053, 0.054. They leave 1.76 times as much undone.

The gap at 0.0003 minus the gap at 0.001 is 0.032, 95% range 0.011 to 0.052, by start 0.020, 0.041, 0.034: above 0, it is smaller at 0.001.

At 0.0003 against the stored copies: three games in one network: Gunbird -0.002, Gunhed +0.002, Batsugun -0.003; Gunhed alone: Gunhed -0.005.

What the higher rate changes: three games in one network: Gunbird +0.036, Gunhed +0.077, Batsugun +0.027; Gunhed alone: Gunhed +0.046.

Experiment `2026-12-30-copy-rate`, run on 2026-12-30 at research `f293de2bd685` (code id `inputs.src` `aa062236419e`); the starts were trained at `f4bb66b14161`, with the same code. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json).

## Verdicts

| Claim | Verdict | Evidence |
|---|---|---|

## Metrics

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| closed_T_r0003_batsugunsp | 0.9231 | 1 | 3 |  |
| closed_T_r0003_gunbird | 0.7805 | 1 | 3 |  |
| closed_T_r0003_gunhed | 0.7996 | 1 | 3 |  |
| closed_T_r001_batsugunsp | 0.9498 | 1 | 3 |  |
| closed_T_r001_gunbird | 0.8169 | 1 | 3 |  |
| closed_T_r001_gunhed | 0.8771 | 1 | 3 |  |
| closed_T1_r0003_gunhed | 0.8844 | 1 | 3 |  |
| closed_T1_r001_gunhed | 0.9303 | 1 | 3 |  |
| gap_r0003 | 0.08471 | 1 | 3 | [0.07008, 0.09935] at 0.95 |
| left_ratio_r0003 | 1.733 | 1 | 3 |  |
| gap_r001 | 0.05316 | 1 | 3 | [0.03852, 0.0678] at 0.95 |
| left_ratio_r001 | 1.762 | 1 | 3 |  |
| gap_shrinks | 0.03155 | 1 | 3 | [0.01085, 0.05226] at 0.95 |

## What it shows

**The numbers:** distance closed in Gunhed after 4,000 updates; 1 is the teacher. The gap is how far three games in one network are behind Gunhed alone. The ratio is how many times as much they leave undone.

| Start | 0.0003: three games | alone | gap | ratio | 0.001: three games | alone | gap | ratio | Gap smaller by |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 0.815 | 0.887 | 0.072 | 1.64 | 0.878 | 0.931 | 0.052 | 1.76 | 0.020 |
| 2 | 0.796 | 0.889 | 0.094 | 1.85 | 0.877 | 0.930 | 0.053 | 1.75 | 0.041 |
| 3 | 0.788 | 0.877 | 0.089 | 1.72 | 0.876 | 0.930 | 0.054 | 1.78 | 0.034 |
| **Mean** | 0.800 | 0.884 | **0.085** | **1.73** | 0.877 | 0.930 | **0.053** | **1.76** | **0.032** |
| 95% range | | | 0.070 to 0.099 | | | | 0.039 to 0.068 | | 0.011 to 0.052 |

### Reading 1, the gap at 0.001: open

- **The first row doesn't apply:** no copy is worse at 0.001 than at 0.0003. On average every one is better in every game, by 0.027 to 0.077.
- **The gap is 0.053,** between the limits of 0.05 and 0.07. It is near the lower one, and the plan's range (0.039 to 0.068) reaches past it.
- **Under 0.05 it wouldn't have read as "gone" either:** that needs a ratio of at most 1.4, and it is 1.76. It would have read as "small, but the handicap is still there".

### Reading 2, does the rate shrink the gap: open

- **The gap is 0.032 smaller,** between the limits of 0.02 and 0.045. It is smaller in all three starts, and the plan's range (0.011 to 0.052) doesn't include 0.
- **The ratio didn't fall:** 1.73 at 0.0003 and 1.76 at 0.001. By start it went from 1.64, 1.85 and 1.72 to 1.76, 1.75 and 1.78. So these numbers look like two copies lifted alike, not like three games catching up. That is a description, not one of the plan's readings: its row for this needs a gap smaller by 0.045.

### On the way there

Means of the three starts, in Gunhed:

| Updates | 0.0003: three games | alone | gap | ratio | 0.001: three games | alone | gap | ratio |
|---|---|---|---|---|---|---|---|---|
| 500 | 0.445 | 0.513 | 0.068 | 1.14 | 0.623 | 0.727 | 0.104 | 1.38 |
| 1000 | 0.611 | 0.715 | 0.103 | 1.36 | 0.757 | 0.843 | 0.086 | 1.55 |
| 2000 | 0.740 | 0.832 | 0.092 | 1.54 | 0.832 | 0.903 | 0.071 | 1.74 |
| 3000 | 0.783 | 0.871 | 0.088 | 1.68 | 0.864 | 0.924 | 0.059 | 1.77 |
| 4000 | 0.800 | 0.884 | 0.085 | 1.73 | 0.877 | 0.930 | 0.053 | 1.76 |

From 1,000 updates on the gap shrinks at both rates, while the ratio doesn't. At 0.001 the ratio has hardly moved since 2,000 updates; at 0.0003 it was still rising slowly at the end.

### Beside what was expected

The plan expected the better rate to lift both copies, and three games to leave clearly more undone in Gunhed at both rates. The numbers agree with that. It was an expectation, not one of the plan's marks, so this is no verdict.

### Beside the stored copies

At 0.0003 the means of the three starts are within 0.005 of the stored copies of 2026-12-29-three-games in every game, though the rate rises and falls differently here. The mean gap is 0.085, the stored one was 0.092.

### How sure the ranges are

- **The plan's ranges assume that all four copies differ alike from start to start. They don't.** In Gunhed, as standard deviations: 0.014 for three games and 0.007 alone at 0.0003, but 0.001 and 0.0005 at 0.001. So the range of the gap at 0.001 is too wide, and that of the gap at 0.0003 may be too narrow.
- **Looked at afterwards, not planned:** from the three differences by start alone (Student's t, 2 degrees of freedom), the gap at 0.001 is 0.050 to 0.056, the one at 0.0003 is 0.057 to 0.113, and the difference is 0.004 to 0.059. The readings stay as they are.
- **More starts would probably leave reading 1 open:** the three gaps at 0.001 are 0.052, 0.053 and 0.054.
- **All ranges cover luck between starts, not between games.** Every start is judged on the same 10 games, and on other games the gap could lie on the other side of 0.05.

## What it can't show

- **Why three games leave more undone:** whether it is the shared weights or the shared step, in which Gunhed has one voice in three.
- **Whether another rate is better still,** for three games or for one. 0.001 was picked on Gunhed alone, so the best rate for three games isn't known, and 0.003 wasn't tried on today's network.
- **What longer training would do.** All copies had 4,000 updates.
- **How the copies play.** The numbers are about the teacher's odds on stored pictures.

## Distance closed, by start

| Start | T-0.0003, Batsugun | T-0.0003, Gunbird | T-0.0003, Gunhed | T-0.001, Batsugun | T-0.001, Gunbird | T-0.001, Gunhed | T1-0.0003, Gunhed | T1-0.001, Gunhed |
|---|---|---|---|---|---|---|---|---|
| 1 | 0.927 | 0.785 | 0.815 | 0.952 | 0.816 | 0.878 | 0.887 | 0.931 |
| 2 | 0.930 | 0.777 | 0.796 | 0.955 | 0.819 | 0.877 | 0.889 | 0.930 |
| 3 | 0.913 | 0.779 | 0.788 | 0.942 | 0.816 | 0.876 | 0.877 | 0.930 |

## Curves

Every look of every step is in curves.csv: 496 rows.

## Checks

- checks.check_chain (hand-worked, planted fault): the order of the steps to every end of the plan, with made-up readings; the memory drawn on; a step that dies goes on while it gets further and ends the run when it doesn't; four copies that don't fit into the memory, trained in pairs; copies on different pictures; the time limit, which fires, holds over a restart and doesn't count a pause; the expected end; the news, an end and a silence reach whoever waits; 15 ends, 8 ways to die, the time limit
- checks.check_copying (hand-worked, comparison): the learning rate's rise and fall; the marks' games, the trial's and the others apart; a step in parts and over games against the whole; both networks of a start on the same weights again; the pictures' order the same at any speed, for any network, and after a stop; each game told by its own number; a step in parts, and over games, against the whole: T 3.9e-04, C 2.1e-07, B 1.8e-07
- checks.check_marks (hand-worked): every row of the marks at each limit and beside it, in their order; the ranges by hand; Student's t against its integral; what is refused; all rows

## Deviations from the plan

- **The results were recorded in a second pass.** The run finished all three starts and then refused to record them: it had just written `curves.csv` itself, and the writer takes a new file in the checkout for an uncommitted change. The file was committed, and the same command, with unchanged code, found every step done and recorded the results in under a second. Nothing was trained again, and the steps, the readings and `curves.csv` are byte for byte the first pass's. The fault stays in this experiment's `src/main.py`: a change would untie the results from the code that made them. The smoke couldn't show it, since it writes elsewhere.

## Figures

- none

## Reproduce

```sh
./run.sh
```

With `--device mps --teachers GAME=STATE ... --data-dir <the harness's data folder> --rom-dir <the ROMs>`, and the stored games under `runs/2026-12-30-copy-rate/games/`. No second run is planned (plan.md, "Tolerances").

**At the end of a rerun:** if its `curves.csv` differs from the committed one, even in one digit, the run refuses to record its results (see "Deviations from the plan"). Commit the new file and give the same command again: it trains nothing and records them.

Expected wall clock: about 5.7 h.
Tolerances (plan.md): none.
A rerun reproduces when every criterion's verdict is unchanged and each toleranced metric is within its tolerance.

## Notes

- The four copies fitted into the memory together: 5.99 GB at the most, of 7.5.
