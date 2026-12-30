---
id: 2026-12-30-copy-rate
title: copy-rate - does a better learning rate shrink Gunhed's gap?
claims: []
assumptions: []
status: approved
gpu: yes
budget_wall_min: 540
budget_downloads_mb: 100
ci_smoke: true
uses_lib: [gthrl, gthrun]
approved: Zoey 2026-12-30
---

# copy-rate - does a better learning rate shrink Gunhed's gap?

**In short**

- **Question:** one network that copied the teachers of Gunbird, Gunhed and Batsugun was 0.092 worse in Gunhed than one that copied Gunhed alone, both at a learning rate of 0.0003. In a short trial today's network did much better at 0.001. Does that rate shrink the gap?
- **What runs:** four copies side by side on the same pictures: three games and Gunhed alone, each at 0.0003 and at 0.001. Three starts. No transformer.
- **Two readings:** how large the gap is at 0.001, and how much smaller than at 0.0003.
- **It takes about 6.3 hours** on the Mac, about 8.1 if the four don't fit into the memory at once. The run ends itself after 9.
- **What to expect:** both copies get better, and a good part of the gap stays. That is a feeling, not a calculation.

**Not approved yet.** Nothing runs before Zoey's yes.

## Hypothesis

**I expect the better rate to lift both copies, and three games to leave clearly more undone in Gunhed at both rates.** No paper's claim is under test.

- **For a gap that shrinks:** the copy of three games has more to learn in the same 4,000 updates, so a rate that is too low would hold it back more.
- **Against it:** after 8,000 updates at 0.0003 the stored gap was still 0.078.

## Premises

- P1: At 1,500 updates on Gunhed alone, today's network closed 0.864 at 0.001 and 0.694 at 0.0003 (prior: our run 2026-12-30-game-token, one training each)
- P2: The stored copies closed 0.797 (three games) and 0.889 (alone) in Gunhed after 4,000 updates at 0.0003 (prior: our run 2026-12-29-three-games, one start)
- P3: With Adam too high a rate often ends lower, a low one learns more slowly, and the best differs between games [[donancio2025dynamic#C2]] (prior: learning from reward there, not copying)
- P4: One network of about a teacher's size, about 90% shared, copied 3 Atari games at 105.1 and 116.9% of single-game agents [[rusu2016policy#C6]] (prior: value learners and small own parts there; it shows that a gap isn't a must)
- P5: Two starts of a copy differ by 0.01 to 0.04, as a standard deviation (prior: assumed; never measured)
- P6: Odds on stored actions correlate at most weakly with play beyond the most basic skills [[simateam2024instructable#C14]] (prior: 3D worlds with human play there)

## Success criteria

No claim is tested, so there are no verdict lines. The marks are fixed now, before anything is trained. They advise; Zoey decides.

**The number** is the distance closed, as in 2026-12-30-game-token: 1 minus the network's mean Kullback-Leibler distance from the teacher's odds, divided by a fixed yardstick (1.022 in Gunbird, 0.505 in Gunhed, 0.373 in Batsugun). 1 is the teacher, 0 an untrained network. It is measured after the last update, on 1,024 pictures of each game from the 10 games kept aside, the pictures on which the stored copies were judged. Below, T is the copy of three games and T1 the copy of Gunhed alone.

### Reading 1: the gap at 0.001

**The gap** is how far T is behind T1 in Gunhed. **The ratio** is how many times as much T leaves undone: (1 - T) / (1 - T1). Both are always reported, at both rates. The ratio is needed because a gap shrinks by itself when both copies come near 1: the stored copies had a ratio of 1.83, and at 0.945 alone the same ratio would be a gap of only 0.046.

The first row that fits counts. Means over the starts:

| Rule | Reading | What it leads to |
|---|---|---|
| A copy is more than 0.03 worse at 0.001 than at 0.0003, in any of its games | **The higher rate doesn't suit** | The gap at 0.001 says nothing about sharing. Zoey's decision |
| At least 0.07 behind | **A gap remains** | At the better rate too, holding three games costs Gunhed something. Back to the talk about a small own part for each game, or a larger network |
| Between 0.05 and 0.07 behind | **Open** | Zoey's decision: more starts, which need a small change of the code, or leave it |
| At most 0.05 behind, ratio over 1.4 | **Small, but the handicap is still there** | Small enough in absolute terms, but three games still leave clearly more undone. Zoey's choice whether that is enough |
| At most 0.05 behind, ratio at most 1.4 | **The gap is gone** | Today's network holds all three games. Copy at 0.001 from now on; no other network is needed for the copying |

- **0.07 and 0.05** are the limits of 2026-12-30-game-token.
- **1.4 is my choice,** about halfway between no handicap (1) and the stored one (1.83).
- **The first row** asks whether T and T1 have learned properly at the higher rate, against the same network, start and pictures at the lower one.

### Reading 2: does the rate shrink the gap?

In each start, the gap at 0.0003 minus the gap at 0.001. The first row that fits counts, with means over the starts:

| Rule | Reading |
|---|---|
| Reading 1 says that the higher rate doesn't suit | **Can't be read:** a copy came out worse |
| Smaller by 0.02 or less, or larger | **No sign that the rate shrinks it** |
| Smaller by more than 0.02 and less than 0.045 | **Open** |
| Smaller by 0.045 or more, but Gunhed alone is worse at 0.001 than at 0.0003 | **Smaller, but Gunhed alone got worse** |
| Smaller by 0.045 or more, but the ratio didn't fall by at least 0.2 | **Smaller, but the rate lifted both copies:** three games still leave about as many times more undone |
| Smaller by 0.045 or more, and the ratio fell by at least 0.2 | **The better rate shrinks the gap** |

0.045 is half the stored gap. The 0.2 is my choice, about a quarter of the stored handicap (1.83 against 1): by luck alone the ratio falls a little in half of all runs. This reading stands beside reading 1 and doesn't change it. If the gap at 0.0003 is itself 0.05 or less, the stored gap didn't come back, and there was little to shrink: the report says so.

### The ranges

Each gap and the difference get a 95% range from the spread between starts of all four copies together (Student's t, 8 degrees of freedom). This assumes the four spread alike. If two starts differ by 0.02, a gap has about 0.04 to each side and the difference about 0.05. The copies of a start share their pictures and first weights, so the true ranges are probably narrower. They cover luck between starts, not between games.

### The odds

Simulated, 200,000 runs a cell, in %. Taken as true: at 0.0003 the stored 0.797 and 0.889; at 0.001 Gunhed alone at 0.94, Gunbird 0.05 and Batsugun 0.02 better. The copies are drawn independently.

**Reading 1:** doesn't suit / remains / open / small / gone.

| Truth at 0.001 | Two starts differ by 0.01 | 0.02 | 0.03 | 0.04 |
|---|---|---|---|---|
| No gap | 0 / 0 / 0 / 1 / 99 | 0 / 0 / 0 / 11 / 89 | 2 / 0 / 2 / 19 / 77 | 8 / 2 / 4 / 20 / 67 |
| No gap, and both at 0.97 | 0 / 0 / 0 / 11 / 89 | 0 / 0 / 0 / 27 / 73 | 2 / 0 / 2 / 29 / 67 | 7 / 1 / 4 / 25 / 63 |
| Gap halved to 0.046 | 0 / 0 / 31 / 67 / 1 | 0 / 7 / 33 / 46 / 13 | 2 / 16 / 27 / 33 / 23 | 8 / 21 / 20 / 24 / 26 |
| Same ratio, gap 0.050 | 0 / 1 / 49 / 50 / 0 | 0 / 11 / 39 / 41 / 10 | 2 / 20 / 29 / 30 / 19 | 8 / 25 / 21 / 23 / 23 |
| Same gap, 0.092 | 0 / 100 / 0 / 0 / 0 | 0 / 91 / 8 / 0 / 0 | 2 / 80 / 14 / 3 / 1 | 8 / 69 / 14 / 5 / 4 |

**Reading 2:** shrinks / smaller, but both lifted / open / no sign. What is missing to 100 is "can't be read" and "Gunhed alone got worse".

| Truth at 0.001 | 0.01 | 0.02 | 0.03 | 0.04 |
|---|---|---|---|---|
| No gap | 100 / 0 / 0 / 0 | 94 / 4 / 2 / 0 | 81 / 7 / 7 / 2 | 66 / 8 / 9 / 6 |
| Gap halved | 26 / 27 / 45 / 1 | 36 / 15 / 35 / 13 | 37 / 11 / 26 / 22 | 33 / 9 / 19 / 27 |
| Same ratio, gap 0.050: both lifted | 18 / 23 / 57 / 3 | 31 / 14 / 38 / 17 | 33 / 11 / 27 / 26 | 30 / 9 / 19 / 29 |
| Same gap | 0 / 0 / 4 / 96 | 2 / 1 / 17 / 81 | 6 / 2 / 18 / 70 | 8 / 3 / 15 / 62 |

- **Three starts tell "no gap" from "the same gap" well. A halved gap they don't settle:** any reading can come out.
- **"The better rate shrinks the gap" is weak evidence by itself.** If the rate only lifts both copies, it still comes out in 18 to 33% of runs. The ranges and the ratios belong beside it.
- **The better both copies are, the noisier the ratio:** hence the row with 0.97.
- **"Doesn't suit" can come by luck.** If the rate changed nothing in any game, that row would still come up in 0, 13, 37 and 55% of runs, at the four spreads. If the higher rate helps as it did in the trial, hardly ever.

### Tolerances

None: nothing here is a verdict on a claim, and no second run is planned.

## Method

### The four copies

| | Copies | Learning rate | Pictures in an update |
|---|---|---|---|
| **T-0.0003**, **T-0.001** | Gunbird, Gunhed and Batsugun in one network | 0.0003, 0.001 | 256 of each game, 768 in all |
| **T1-0.0003**, **T1-0.001** | Gunhed alone | 0.0003, 0.001 | 256 of Gunhed |

All are today's network (convolutions and a last layer, 2.4M weights), which isn't told its game. The four of a start begin with the same weights.

**They don't differ in Gunhed's pictures:** in each update all four get the same 256, in the same order. T gets the other games' pictures on top. **T and T1 do differ in the step:** T's is the mean of the three games' gradients, cut to 0.5 together, so Gunhed has one voice in three. The gap holds both, the shared weights and the shared step; this experiment can't tell them apart.

### Data and recipe

As in 2026-12-30-game-token, with its training code unchanged: the 100 stored games of each teacher, held to their hash; 90 to learn from, 10 kept aside; Adam; a rate that rises over 200 updates and falls on a cosine to 5%; 4,000 updates.

### Steps

1. **Prepare:** the pictures kept aside, and the checks that the teachers and an untrained network stand where they must.
2. **Memory and speed:** all four copies for 500 updates, about 15 minutes. Its news give memory and hours, no result. If a start would pass 7.5 GB, or the guard stops the check, which isn't tried again, each start trains in **two pairs,** first 0.0003, then 0.001, on the same pictures in the same order, after a memory check of a pair. The run ends if the pictures' fingerprints differ.
3. **Starts 1 to 3.** All three are done, whatever the first shows.

**The run ends itself after 9 hours** in which a step was running, over all its restarts. A pause doesn't count, nor does the time in which the Mac sleeps. The start under way saves itself, but isn't read. The finished ones are kept and read, and the outcome begins with how many there are: with fewer than three it is a hint. The same command doesn't go on then; more time needs a new decision.

**0.003 isn't tried.** 0.001 is the best rate measured so far, not the best there is.

A number that isn't finite in any copy ends the run without a reading. So does memory over the limit in a start, after three tries that get no further. The memory check trains T at 0.001 too, so a rate that breaks it early shows in the first 15 minutes.

### What is new and what isn't

- **Starts 1, 2 and 3 are new:** game-token stopped before it trained them, and the stored copies had other first weights and another order of the pictures.
- **The marks' games aren't new:** the stored copies were judged on them. 0.001 was chosen on other games.

### What it can't show

- **Whether another rate is better still,** for three games or for one.
- **Whether sharing weights or sharing the step** makes a gap that remains.
- **How it plays** (P6).

### Checks

In `src/checks/`, before every run: every row of the marks on both sides of each limit, and the ranges by hand; the order of the steps with made-up readings, with four copies and in pairs; the time limit, with real processes; the recipe. In the smoke: the whole run, small, on two made-up games, with planted faults, and that a pair by itself gives the very numbers it gives among the four. The full run refuses to begin while `approved` above is empty.

## Budget

| | All four at once | In pairs |
|---|---|---|
| Prepare | 0.05 h | 0.05 h |
| Memory and speed | 0.25 h | 0.45 h |
| Three starts | 6.0 h | 7.6 h |
| **In all** | **about 6.3 h** | **about 8.1 h** |

- **Hours, from measured speeds:** on 2026-12-30 an update took about 0.62 s for T, 0.22 s for T1 and 0.05 s for copying pictures, so about 1.7 s for all four. A pair needs less, but there the emulators set the pace, at an estimated 1.1 s. These four haven't been timed together; step 2 does that. The run ends itself at 9 hours.
- **In pairs** the first memory check is lost, up to 0.25 h; it is in the 0.45. If restarts or a slower Mac take the run over 9 hours, it keeps the starts that are finished.
- **Memory:** four of today's networks side by side (three of one game, one of three) reached 6.86 GB after 4,000 updates on 2026-12-29. Two copies of three games may take a little more. The run stops itself at 7.5 GB.
- **Disk:** about 1 GB. It stops under 3.5 GB free.
- **Downloads:** none, the packages are in the cache.
- **The Mac's GPU** is in use throughout. No reproduction run is planned.
