---
id: 2026-12-31-copies-play
title: copies-play - do the stored copies of Gunhed's teacher play as their copy number says?
claims: []
assumptions: []
status: approved
gpu: no
budget_wall_min: 160
budget_downloads_mb: 100
ci_smoke: true
uses_lib: [gthrl, gthrun]
approved: Zoey 2026-12-31
---

# copies-play - do the stored copies of Gunhed's teacher play as their copy number says?

**In short**

- **Question:** the transformer test was stopped because its copy of Gunhed's teacher closed 0.66 of the distance to the teacher's odds, and today's network 0.86, both after 1,500 updates. That number has never been checked against play. Does it say how a copy plays?
- **What runs:** stored copies play Gunhed, 100 games each, on the Mac's processor. Nothing is trained. Three sets first: the transformer at 0.66, today's network at 0.69 (the same number from another network) and today's network at 0.86 (the copy the stop compared it with). Then, as far as 2 hours of play reach, two more copies trained alike, to see how much such copies differ in play.
- **How a copy is read:** by the ships it loses a minute, against the other copy's, start by start. A copy that parks never reads as "alike". The teacher, the parked ship and random play stand beside every number, with how much the ship moves.
- **It takes about 2.5 hours,** 2 of them play, in 2 processes.
- **What it leaves out:** the rest of the ladder. Six more copies would need about 3 more hours; they are played only if these three differ, on a new decision.
- **What to expect:** the pair plays alike, and today's at 0.86 loses fewer ships than today's at 0.69. Feelings, not calculations.

## Hypothesis

**I expect the transformer at 0.66 and today's network at 0.69 to play alike within the marks, and today's at 0.86 to lose clearly fewer ships than today's at 0.69:** the number follows play, and the stop stands. No paper's claim is under test.

- **For play following the number:** with ample data, copies of a PPO expert reached the expert's return in Atari (P4).
- **Against it:** odds on stored actions said little about play elsewhere (P3), and a copy that has only seen its teacher's situations can leave them and not find back (P5). A transformer and a convolutional network with the same number could differ in exactly that.

## Premises

- P1: The stored copies of Gunhed's teacher closed, in Gunhed, 0.325, 0.431, 0.658 and 0.664 as transformers and 0.524, 0.694 and 0.864 as today's network after 1,500 updates, and 0.887 and 0.931 as today's network after 4,000 (prior: our runs 2026-12-30-game-token and 2026-12-30-copy-rate, one start each, files listed on 12-31)
- P2: Gunhed's teacher loses 1.008 ships a minute in its 100 stored test games, reaches the first mini-boss in 55 of them, earns 64.8 a game, takes 0.148 of its decisions without a direction and spends 0.36 of its play in its most used square; two sets of 100 of its games differ by up to 0.07 ships a minute by luck (prior: its stored games from 2026-12-29-three-games, counted and resampled on 12-31)
- P3: Odds on stored actions correlate at most weakly with play beyond the most basic skills [[simateam2024instructable#C14]], and a loss on stored data did not follow the return in another study [[reed2022generalist#C21]] (prior: 3D worlds with human play and many kinds of tasks there, not copies of one teacher in one game)
- P4: Copies of a PPO expert reached the expert's return in Atari where the budget was large enough [[tuyls2024scaling#C7]] (prior: far more data there than our 80 or 90 games)
- P5: A copy learns better from the situations it gets into itself than from the teacher's alone [[guo2014deep#C3]], and a learner trained only on the expert's own runs didn't improve with more data in a driving game [[ross2011reduction#C10]] (prior: other games and teachers there; our copies saw only the teacher's games)
- P6: A ship that never moves and only shoots loses 1.00 ships a minute in Gunhed, reaches the first mini-boss in 74 of 100 games and earns 79.9 a game, so few ships lost need not mean good play there; random play that holds the shot loses 1.85, and the stored agents that sat in a corner spent 0.72 to 0.91 of their play in one square (prior: our runs 2026-12-28-two-games-pull-stays and 2026-12-28-gunhed-auto-fire)
- P7: The same network, the same start number and the same kind of processor give the same game again (prior: how our test games are made, checked in 2026-12-29-three-games by playing stored games again)
- P8: A test game of Gunhed's teacher took 30 seconds of one process on this Mac, so a set of 100 takes about 50 minutes a process for today's network; the transformer's speed on the processor is unmeasured (prior: the stored games' own times; the transformer was only timed on the GPU)
- P9: Two agents trained alike differ by about 9% in ships lost a minute in Gunhed, which is 0.09 here; how much two copies trained alike differ in play isn't known (prior: our stored training curves, counted on 12-31; they are agents trained by reward, not copies)

## Success criteria

No claim is tested, so there are no verdict lines. The marks are fixed now, before any copy plays. They advise; Zoey decides.

**The number** is ships lost a minute of play, over all games of a set together, as in the stored test games. Fewer is better, unless the copy parks.

**A difference** between two sets is one's number minus the other's. **Its 95% range** comes from drawing the 100 starts anew, 10,000 times, the same starts for every set: all sets play the same starts, so they are paired by start.

**A copy parks** if it takes at least 0.25 of its decisions without a direction, or spends at least 0.60 of its play in its most used square of 64 by 64 points. The teacher has 0.148 and 0.36; the parked ship has 1 and 1 (P2, P6). Both limits are my choice: 0.10 above the teacher's share, and between the teacher's square and those of the stored agents that sat in a corner.

### Reading 1: the same number, two networks

The transformer at 0.66 less today's network at 0.69. The first row that fits counts.

| Rule | Reading |
|---|---|
| A copy of the two fails its load check | **No reading** |
| A copy of the two parks | **Parks:** the page says which. Never "alike" |
| At least 0.15 more, and the range above 0 | **The transformer plays worse** than its number says |
| At least 0.15 fewer, and the range below 0 | **The transformer plays better** than its number says |
| The range lies within 0.15 either way | **They play alike** |
| Anything else | **Unclear** |

### Reading 2: the gap the stop saw

Today's network at 0.69 less today's network at 0.86: one kind of network, 0.17 apart in the number, both after 1,500 updates. The first row that fits counts.

| Rule | Reading |
|---|---|
| A copy of the two fails its load check, or parks | **No reading,** or **parks,** as above |
| At least 0.15 more, and the range above 0 | **The number shows in play** |
| The range lies within 0.15 either way | **The number doesn't show in ships** |
| Anything else | **Unclear** |

The transformer at 0.66 less today's at 0.86, the comparison the stop itself made, stands beside it with its range.

### What each outcome changes

Written before the numbers. The first row that fits counts.

| Reading 1 | Reading 2 | Then |
|---|---|---|
| The transformer plays better | any | **The one case that reopens the stop:** the transformer is tried again, judged by play and not by the number |
| The transformer plays worse | any | **The stop stands, more firmly.** Nothing changes |
| Alike | The number shows in play | **The number follows play; the stop stands.** Nothing changes. The rest of the ladder isn't needed |
| Alike | The number doesn't show in ships | **A gap of 0.2 in the number doesn't show in ships.** Judging networks by copying loses its yardstick: the parked copy test of attention stays parked for that reason, and a network is judged by play or by transfer |
| Parks, unclear, or no reading in either | | **No change.** The page says what was seen; the rest of the ladder is Zoey's decision |

### How much copies trained alike differ

Two more copies of today's network, trained alike but for their start (copy-rate's starts 2 and 3 at rate 0.001, both at 0.930), play a set each if the time allows. Their difference, with its range, is reported.

- **Until it is measured, every reading says "this copy",** not "the transformer" or "today's network".
- **If the two differ by 0.075 or more,** half the mark, the page says beside both readings that copies trained alike differ by as much, and that the readings hold for these copies only.
- **If the time doesn't reach both,** the page says that the spread between copies is unmeasured.

### Beside every number

For every set, the teacher, the parked ship and random play: the first mini-boss reached, of 100 games; what a game earns; the share of decisions without a direction; how far the ship's places spread; and the share of the play in the most used square. And each difference again on the 20 starts that the three copies never saw in training, as a hint.

### Why 0.15, and what 100 games can see

- **0.15 is my choice:** 15% of the teacher's number, the width of a "no" in the transfer tests, and twice what two sets of the teacher's own games differ by luck (P2).
- **If the copies' games spread as the teacher's do,** the range of a difference is about 0.07 to each side, or less, since the sets are paired. A true difference of 0.25 then reads as one nearly always, and no difference reads "alike" in most runs. Copies whose games spread more make the range wider. This is worked by hand from the teacher's games, not simulated.
- **100 games can't show what a second copy would do** (P9). That is what the two extra sets are for.

### Tolerances

None: nothing here is a verdict on a claim, and no second run is planned. The games are the same in every run on this kind of processor (P7).

## Method

### The copies

All copied Gunhed alone, from the same teacher (trained to 80M frames; file `db366b2819cf`), and none is told its game.

| Order | Network | Stored number | From | File begins |
|---|---|---|---|---|
| 1 | transformer | 0.658 | game-token's trial, rate 0.001 | `28584dd37ef7` |
| 2 | today's | 0.694 | game-token's trial, rate 0.0003 | `b96fda4cbd6c` |
| 3 | today's | 0.864 | game-token's trial, rate 0.001 | `3cbc8532323c` |
| 4 | today's | 0.930 | copy-rate, start 2, rate 0.001 | `cb508fb4fcdd` |
| 5 | today's | 0.930 | copy-rate, start 3, rate 0.001 | `c3b5e28d112d` |

- **The files are held to their SHA-256,** whose first 12 characters are above. Another file ends the run.
- **The first three** had 1,500 updates on the same 80 games, from one start. **The last two** had 4,000 updates on 90 games; they are compared only with each other.

### The copy number, measured again

The stored numbers were judged on different games: the trial's on 10 games of its own, copy-rate's on the 10 kept aside for the marks. So each copy's number is measured again on the same 1,024 pictures from the 10 games kept aside for the marks, which no copy learned from, against the teacher's stored odds and the yardstick of 0.505. Both numbers stand in the table.

**Load check:** on the pictures its stored number was judged on, each copy must give that number again within 0.002. The stored ones were computed on the Mac's GPU and these on the processor, hence the allowance. A copy that fails isn't played, and the run says so.

### The games

- **As the teacher's stored test games:** one credit, a decision every 4 frames on the last 4 pictures in colour, sticky buttons at 0.25, up to 30 idle frames at the start, at most 36,000 frames, the button drawn from the copy's odds by the start's number. Starts 1000 to 1099, the teacher's own.
- **Paired by start:** a start fixes the idle frames, the sticky draws and the draws of the buttons, the same for every copy and for the teacher.
- **The first three copies have seen 80 of these starts,** in the teacher's play, the same 80. The 20 they never saw are also reported apart.
- **Each game is kept as it ends:** its totals, and a row every 4 frames with the ship's place and the ship count, as in the stored games. A run that is interrupted goes on with the games that are missing.
- **The rows beside:** the teacher's come from its stored games (held to their hash, `8e8c863ece74`), counted again by this run's code, which must give 392 ships in 1,399,668 frames. The parked ship's and random play's numbers are the stored ones (P6); the parked ship's movement is none by definition.

### Time

- **2 processes, one game each at a time, one thread each.** One plays the transformer. The other plays today's at 0.69 and then today's at 0.86. All take the starts in the same order.
- **The clock** counts the time in which games are played, over all restarts. **At 120 minutes the play ends.**
- **Copies 4 and 5:** a process that is free takes the next of them only if its set would end before 120 minutes, by the time a game of today's network has taken so far. Speed decides that, never a result. A set still under way at 120 minutes is stopped and isn't read.
- **If one of the first three isn't done at 120 minutes,** it stops, and its readings are made on the starts both sides finished. The page calls them a hint.

### What it can't show

- **Whether the copy number predicts play in Gunbird or Batsugun,** or for copies of three games.
- **Good play.** In Gunhed the teacher itself loses about as few ships as a parked ship. Ships are read with the parking rule and with movement beside them, and that is all.
- **The lower rungs.** Whether a copy at 0.33 or 0.52 plays worse isn't played here.
- **More than these copies.** Each of the first three is one trained copy. The two extra sets say how much today's network differs between starts at 0.93; for the transformer, and at 0.66, nothing says it.
- **Whether the transformer would have copied better with more training.**

### Checks

In `src/checks/`, before every run: every row of both readings on both sides of each limit, the parking rule on both sides of both limits, and every row of the outcomes; the range by hand on made-up games, with paired sets against sets drawn apart; ships a minute and the three movement numbers on made-up traces (a ship that stands, one in a corner, one that roams); the clock and the rule for copies 4 and 5 with made-up speeds, a set that doesn't fit, and a stop at 120 minutes. In the smoke: the whole run, small, on a made-up game with made-up copies of both kinds of network, a copy whose file is another, a copy that fails its load check, a copy that parks, a process that dies in a game, and a restart. The full run refuses to begin while `approved` above is empty.

The code for the environment, the test games and the movement numbers is copied from 2026-12-30-game-token and 2026-12-28-gunhed-auto-fire, which stay as they are. New: a loader that plays a copy, the transformer included, and the readings.

## Budget

| | Minutes |
|---|---|
| The harness's build and the packages, from the cache | 10 |
| Checks and smoke | 5 |
| The pictures kept aside, the copy numbers, the load checks | 10 |
| Play | 120 |
| Reading and the page's numbers | 5 |
| **In all** | **about 150**; the budget is 160 |

- **Play is fixed at 120 minutes** by the approval (Zoey, 2026-12-31: on the Mac, no training, at most 2 hours of play). By P8 the first three sets end after about 100 minutes, and a fourth fits only if the transformer plays a game about as fast as today's network. The transformer's speed on the processor decides it; the run measures it in its first games.
- **No GPU.** The stored test games were played on the processor too, so the teacher's numbers compare.
- **Memory and disk:** under 2 GB of memory for both processes; under 0.5 GB of disk for the kept games. The run stops under 3.5 GB free.
- **Downloads:** none expected, the packages are in the cache; 100 MB allows for a wheel that has left it.
- **No reproduction run is planned:** it would be another 2 hours of play, beyond what is approved. The whole budget is the run's share.
