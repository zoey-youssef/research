# copies-play - do the stored copies of Gunhed's teacher play as their copy number says?: results

**Reading 1, the pair at about the same copy number: The transformer plays worse than its number says.** Ships lost a minute, the transformer at 0.66 less today's network at 0.69: +0.30 (range +0.16 to +0.45, 100 starts).

**Reading 2, the gap in the copy number: Unclear.** today's network at 0.69 less today's network at 0.86: +0.13 (range +0.03 to +0.22, 100 starts).

**What it changes:** The stop stands. Nothing changes. (The plan's table says "more firmly" for this row; the starts the copies never saw don't bear that word out, see below.)

**What holds on every kind of start is the stop's own comparison:** the transformer at 0.66 loses 0.42 more ships a minute than today's network at 0.86 (range +0.30 to +0.56, worse in 75 of 100 starts), and 0.44 more on the 20 starts that neither copy saw in its training (range +0.24 to +0.68).

**Reading 1 doesn't hold on the starts the copies never saw.** Looked at after the run, not planned as a mark:

| | Transformer at 0.66 | Today's at 0.69 | Difference |
|---|---|---|---|
| 80 starts the copies trained on: ships lost a minute | 1.498 | 1.159 | +0.34 (range +0.18 to +0.51) |
| 20 starts they never saw | 1.448 | 1.342 | +0.11 (range -0.19 to +0.38) |

- **Today's copy at 0.69 plays better on the starts it trained on;** the transformer plays the same on both kinds. The copy numbers were judged on unseen games.
- **So on unseen starts the pair may play alike, as its numbers say.** That would mean the number is fair to both kinds of network, not that the transformer plays worse than it. It is 20 starts, chosen for a look afterwards: a hint, but one that points against the headline of reading 1.
- **Reading 2 on the same split:** +0.08 on the 80 seen starts (range -0.03 to +0.18), +0.34 on the 20 unseen (range +0.12 to +0.61).
- **For later experiments:** copies should play from starts that none of them trained on.

**The second copy at 0.93 wasn't played,** so how much two copies trained alike differ in play is unmeasured, and every reading is about this copy, not about its kind of network. Its set no longer fit the two hours: the first copy at 0.93 ended at 85.5 minutes, and a set of today's network took 51 to 55. Part of that is my own doing, see "Deviations".

**Beside the marks, without a reading:**

- **Today's copies are in the order of their numbers:** at 0.69, 0.86 and 0.93 they lose 1.19, 1.06 and 1.03 ships a minute, the teacher 1.005. Reading 2 is "unclear" because the step from 0.69 to 0.86 is 0.13, under the mark of 0.15.
- **Ships a minute is here mostly how long a game lasts.** Every set loses 3.3 to 3.8 ships a game; the transformer's games last 2.2 minutes, today's 3.0, 3.6 and 3.7.
- **The transformer leans to one place:** 0.48 of its play is in its most used square, against 0.35 to 0.37 for the others, and its ship's places spread 57 points against 70. That is under the parking mark of 0.60.

Experiment `2026-12-31-copies-play`, run on 2026-12-31 at research `abe5addfd3ac` (code id `inputs.src` `faa4eb302c27`). Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json).

## Verdicts

| Claim | Verdict | Evidence |
|---|---|---|

## Metrics

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| ships_per_min_teacher | 1.005 | 1/min | 100 |  |
| closed_again_transformer-0.66 | 0.6824 | 1 | 1 |  |
| ships_per_min_transformer-0.66 | 1.487 | 1/min | 100 |  |
| still_transformer-0.66 | 0.1576 | 1 | 100 |  |
| most_used_transformer-0.66 | 0.4774 | 1 | 100 |  |
| places_transformer-0.66 | 57.19 | 1 | 100 |  |
| return_transformer-0.66 | 36.37 | 1 | 100 |  |
| reached_mini_transformer-0.66 | 17 | games | 100 |  |
| closed_again_today-0.69 | 0.7154 | 1 | 1 |  |
| ships_per_min_today-0.69 | 1.19 | 1/min | 100 |  |
| still_today-0.69 | 0.1484 | 1 | 100 |  |
| most_used_today-0.69 | 0.3503 | 1 | 100 |  |
| places_today-0.69 | 69.99 | 1 | 100 |  |
| return_today-0.69 | 53.91 | 1 | 100 |  |
| reached_mini_today-0.69 | 38 | games | 100 |  |
| closed_again_today-0.86 | 0.8693 | 1 | 1 |  |
| ships_per_min_today-0.86 | 1.063 | 1/min | 100 |  |
| still_today-0.86 | 0.1414 | 1 | 100 |  |
| most_used_today-0.86 | 0.3675 | 1 | 100 |  |
| places_today-0.86 | 69.74 | 1 | 100 |  |
| return_today-0.86 | 60.03 | 1 | 100 |  |
| reached_mini_today-0.86 | 48 | games | 100 |  |
| closed_again_today-0.93-start2 | 0.9299 | 1 | 1 |  |
| ships_per_min_today-0.93-start2 | 1.026 | 1/min | 100 |  |
| still_today-0.93-start2 | 0.1489 | 1 | 100 |  |
| most_used_today-0.93-start2 | 0.359 | 1 | 100 |  |
| places_today-0.93-start2 | 70.66 | 1 | 100 |  |
| return_today-0.93-start2 | 65.27 | 1 | 100 |  |
| reached_mini_today-0.93-start2 | 53 | games | 100 |  |
| closed_again_today-0.93-start3 | 0.93 | 1 | 1 |  |
| diff_pair | 0.2973 | 1/min | 100 | [0.1585, 0.4467] at 0.95 |
| diff_gap | 0.1268 | 1/min | 100 | [0.0302, 0.2234] at 0.95 |
| diff_stop | 0.424 | 1/min | 100 | [0.2997, 0.562] at 0.95 |
| diff_pair_unseen | 0.1058 | 1/min | 20 | [-0.1855, 0.3762] at 0.95 |
| diff_gap_unseen | 0.3352 | 1/min | 20 | [0.1182, 0.612] at 0.95 |
| diff_stop_unseen | 0.4409 | 1/min | 20 | [0.2378, 0.6814] at 0.95 |

## The sets

| Who | Copy number, stored | on the marks' pictures | Games | Ships lost a minute | Reached the mini-boss | Return | No direction | Spread | Most used square |
|---|---|---|---|---|---|---|---|---|---|
| the teacher | 1 | 1 | 100 | 1.005 | 55 of 100 | 64.8 | 0.148 | 71.9 | 0.36 |
| the transformer at 0.66 | 0.658 | 0.682 | 100 | 1.487 | 17 of 100 | 36.4 | 0.158 | 57.2 | 0.48 |
| today's network at 0.69 | 0.694 | 0.715 | 100 | 1.190 | 38 of 100 | 53.9 | 0.148 | 70.0 | 0.35 |
| today's network at 0.86 | 0.864 | 0.869 | 100 | 1.063 | 48 of 100 | 60.0 | 0.141 | 69.7 | 0.37 |
| today's network at 0.93, start 2 | 0.930 | 0.930 | 100 | 1.026 | 53 of 100 | 65.3 | 0.149 | 70.7 | 0.36 |
| today's network at 0.93, start 3 | 0.930 | 0.930 | 0 | not played | | | | | |
| a ship that never moves and only shoots (earlier run) | | | 100 | 1.00 | 74 of 100 | 79.9 | 1 | 0 | 1 |
| random play that holds the shot (earlier run) | | | | 1.85 | | | | | |

## On the starts the copies never saw

On the 20 starts that no copy of the first three saw in its training (few games, wide ranges):

- reading 1's difference: +0.11 (range -0.19 to +0.38, 20 starts)
- reading 2's difference: +0.34 (range +0.12 to +0.61, 20 starts)
- the stop's comparison: +0.44 (range +0.24 to +0.68, 20 starts)

## What this doesn't show

- Every set is one stored copy. Only for today's network at 0.93 were two copies trained alike compared, and only if the time reached them; for the transformer nothing says how much another copy would differ.
- Ships lost a minute is one side of play. A copy can lose as few ships and still get less far: the mini-boss and the return stand beside it, without marks of their own.
- The copies saw 80 or 90 of the 100 starts in their training; the differences on the others are in the section above, from few games.
- One game, Gunhed, and one teacher. Nothing here is about the other games, or about a network trained by playing.
- The parked ship and random play are numbers of earlier runs, not played again here.
- No second run of this is planned, so nothing here was reproduced.

## Checks

- checks.check_clock (hand-worked): the two lanes' order, copies 4 and 5 only when their set fits, the stop at the limit, going on after it, a game whose process dies, and a copy that failed its load check; the order of the sets, the limit, going on, the fit of copies 4 and 5, a failed load check and a dying process, on made-up processes
- checks.check_readings (hand-worked): every row of the readings, the parking rule and the outcomes at each limit and beside it; ships a minute and the paired range against numbers worked out by hand; the movement numbers on made-up traces; 14 rows of the outcomes table, every limit of both readings on both sides; a paired range of -0.047 to +0.948 equal to the hand-drawn one

## Deviations from the plan

- **Other work ran beside the play.** While the sets played, the smokes and a rehearsal of 2026-12-31-shared-units ran on the same machine, one or two more processes for some minutes at a time. That slowed the play, and the slower time counted on its clock. The second copy at 0.93 then no longer fit, so the spread between copies trained alike is unmeasured.
- **A rehearsal printed readings before the run.** To test the real files and the speed, 2 games of each copy were played and their readings printed, before the code review and the run. They were from 2 games and decided nothing; no mark was changed after them.
- **The split into seen and unseen starts for reading 1** at the top was worked out after the run, with the experiment's own code on the stored games. The plan asked for each difference again on the 20 unseen starts, without a mark; putting it beside the outcome is the results review's finding.

## Figures

- none

## Reproduce

```sh
./run.sh
```

With `--teacher <the state folder of Gunhed's teacher> --games <its 100 stored games> --game-token-run <runs/2026-12-30-game-token of that run> --copy-rate-run <runs/2026-12-30-copy-rate of that run> --data-dir <the harness's data folder> --rom-dir <the ROMs>`: none of it is in the repo. The play's clock ends at 120 minutes. No second run is planned (plan.md, "Tolerances").

Expected wall clock: about 2.2 h.
Tolerances (plan.md): none.
A rerun reproduces when every criterion's verdict is unchanged and each toleranced metric is within its tolerance.

## Notes

- 89.3 minutes of play on the clock; sets: transformer-0.66 100 of 100, today-0.69 100 of 100, today-0.86 100 of 100, today-0.93-start2 100 of 100, today-0.93-start3 0 of 100.
