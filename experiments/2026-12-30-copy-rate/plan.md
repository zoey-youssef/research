---
id: 2026-12-30-copy-rate
title: copy-rate - does Gunhed's gap remain when today's network copies at a better learning rate?
claims: []
assumptions: []
status: proposed
gpu: yes
budget_wall_min: 360
budget_downloads_mb: 100
ci_smoke: true
uses_lib: [gthrl, gthrun]
approved:
---

# copy-rate - does Gunhed's gap remain when today's network copies at a better learning rate?

**In short**

- **Question:** one network that copied the teachers of Gunbird, Gunhed and Batsugun was 0.092 worse in Gunhed than one that copied Gunhed alone. Both learned at a rate of 0.0003. In a short trial today's network did much better at 0.001. Is the gap still there at a better rate?
- **What runs:** a short trial of a still higher rate, 0.003. Then both copies, three games and Gunhed alone, three starts each, at the better of the two rates. No transformer.
- **The gap is back** at 0.07 or more, **gone** at 0.05 or less, open between.
- **It takes about 4.3 hours** on the Mac.
- **What to expect:** that the gap remains, or that it stays open. A better rate may well lift both copies alike. That is a feeling, not a calculation.

**Not approved yet.** Nothing runs before Zoey's yes.

## Hypothesis

**I expect the better rate to lift both copies and to leave most of the gap.** No paper's claim is under test.

- **For a gap that shrinks:** the copy of three games has more to learn in the same 4,000 updates, so a rate that is too low would hold it back more.
- **Against it:** the stored copy of Gunhed alone reached 0.889 at 0.0003 after 4,000 updates, so the low rate matters less there than in the trial's 1,500. And after 8,000 updates the stored gap was still 0.078.

## Premises

- P1: At 1,500 updates on Gunhed alone, today's network closed 0.864 at 0.001 and 0.694 at 0.0003 (prior: our run 2026-12-30-game-token, one training each)
- P2: The stored copies closed 0.797 (three games) and 0.889 (alone) in Gunhed after 4,000 updates at 0.0003 (prior: our run 2026-12-29-three-games, one start)
- P3: With Adam too high a rate often ends lower, a low one learns more slowly, and the best differs between games [[donancio2025dynamic#C2]] (prior: learning from reward there, not copying)
- P4: One network of about a teacher's size, about 90% shared, copied 3 Atari games at 105.1 and 116.9% of single-game agents [[rusu2016policy#C6]] (prior: value learners and small own parts there; it shows that a gap isn't a must)
- P5: A rate chosen on Gunhed alone and 1,500 updates also suits three games and 4,000 (prior: a stated choice, not tested; if it suits the copy of three games less, the gap looks larger than it need be)
- P6: Two starts of a copy differ by 0.01 to 0.04, as a standard deviation (prior: assumed; never measured)
- P7: Odds on stored actions correlate at most weakly with play beyond the most basic skills [[simateam2024instructable#C14]] (prior: 3D worlds with human play there)

## Success criteria

No claim is tested, so there are no verdict lines. The marks are fixed now, before anything is trained. They advise; Zoey decides.

**The number** is the distance closed, as in 2026-12-30-game-token: 1 minus the network's mean Kullback-Leibler distance from the teacher's odds, divided by a fixed yardstick (1.022 in Gunbird, 0.505 in Gunhed, 0.373 in Batsugun). 1 is the teacher, 0 an untrained network. It is measured after the last update, on 1,024 pictures of each game from the 10 games kept aside, the very pictures on which the stored copies were judged.

### The marks

**The gap** is how far the copy of three games (T) is behind the copy of Gunhed alone (T1), in Gunhed: the difference of the means over the starts.

| Reading | Rule |
|---|---|
| **The gap is back** | at least 0.07 behind |
| **The gap is gone** | at most 0.05 behind |
| **Open** | between |

These are the limits of 2026-12-30-game-token. The mean alone decides. Beside it stand the gap of every start and the 95% range, from the spread between starts of both networks together (Student's t, 4 degrees of freedom). **The range will be wide:** about 0.045 to each side if two starts differ by 0.02. It covers luck between starts, not between games: every start is judged on the same 10.

**Beside the stored copies:** Gunbird 0.782, Gunhed 0.797 and Batsugun 0.926 for three games, Gunhed 0.889 alone. More than 0.02 under them counts as worse. They come from one start and another course of the learning rate, so a difference is a hint about the rate, not a proof.

### The stop after start 1

It stops there only when the first gap is **0.16 or more, or -0.03 or less.** Simulated for every true gap from -0.10 to 0.44: even if two starts differ by 0.04, two more starts would then change the reading in at most about 1 case in 100. The stored gap, 0.092, is far from both, so the stop will seldom come.

### The odds

The chance of "back / open / gone" after three starts, in %:

| True gap | Two starts differ by 0.01 | 0.02 | 0.03 | 0.04 |
|---|---|---|---|---|
| 0 | 0 / 0 / 100 | 0 / 0 / 100 | 0 / 2 / 98 | 2 / 5 / 94 |
| 0.03 | 0 / 1 / 99 | 1 / 10 / 89 | 5 / 16 / 79 | 11 / 16 / 73 |
| 0.045, half the stored gap | 0 / 27 / 73 | 6 / 32 / 62 | 15 / 27 / 58 | 22 / 22 / 56 |
| 0.06 | 11 / 78 / 11 | 27 / 46 / 27 | 34 / 32 / 34 | 38 / 24 / 38 |
| 0.078, the stored gap after 8,000 updates | 84 / 16 / 0 | 69 / 27 / 4 | 63 / 25 / 13 | 60 / 21 / 20 |
| **0.092, the stored gap** | **100 / 0 / 0** | **91 / 8 / 1** | **82 / 14 / 4** | **75 / 15 / 10** |

So a gap that is truly gone or truly unchanged is mostly read as such. One that has halved reads as "gone" more often than not.

### Outcomes

The first row that fits counts.

| Result | What it leads to |
|---|---|
| **The gap is back** | The learning rate isn't what holds Gunhed back. Sharing with the two other games costs it something: back to the talk about a small own part for each game, or a larger network |
| **Gone, but Gunhed alone is copied worse than the stored copy** | Nothing is gained: the two are alike because the easier one got worse. Zoey's decision |
| **Gone, but Gunbird or Batsugun is copied worse than in the stored copy** | The gap has moved to another game. Zoey's decision |
| **The gap is gone** | At this rate today's network holds all three games. Copy at this rate from now on, and no other network is needed for the copying |
| **Open** | Zoey's decision: three more starts (3.8 h), or leave it |

A number that isn't finite in a start, or memory over the limit, ends the run without a reading.

### Tolerances

None: nothing here is a verdict on a claim, and no second run is planned.

## Method

### The two copies

| | Copies | Pictures in an update | Starts |
|---|---|---|---|
| **T** | Gunbird, Gunhed and Batsugun in one network | 256 of each game, 768 in all | 3 |
| **T1** | Gunhed alone | 256 of Gunhed | 3 |

Both are today's network (convolutions and a last layer, 2.4M weights), which isn't told its game.

**They don't differ in Gunhed's pictures:** in each update both get the same 256, in the same order, so after 4,000 updates each has learned from Gunhed as often. T gets the other games' pictures on top. **They do differ in the step:** T's is the mean of the three games' gradients, cut to 0.5 together, so Gunhed has one voice in three. The gap holds both, the sharing of weights and the shared step; this experiment can't tell them apart.

### Data and recipe

As in 2026-12-30-game-token, with its code: the 100 stored games of each teacher, held to their hash; 90 to learn from, 10 kept aside; Adam; a rate that rises over 200 updates and falls on a cosine to 5%; 4,000 updates; the networks of a start side by side on the same pictures.

### Steps

1. **Prepare:** the pictures kept aside, and the checks that the teachers and an untrained network stand where they must.
2. **Memory:** T and T1 for 500 updates; it stops if a start would pass 7.5 GB.
3. **Trial:** Gunhed alone at **0.003**, for 1,500 updates, set beside the stored 0.864 at 0.001. First weights, pictures, their order and the 10 games it is judged on are the stored trial's; the run ends if the pictures' fingerprint is another one. **0.003 is taken only if it is at least 0.05 better, so at 0.914 or more. Otherwise 0.001,** also when its numbers stop being finite.
4. **Starts 1 to 3** of T and T1 at that rate, with the stop above.

### What is new and what isn't

- **Starts 1, 2 and 3 are new:** game-token stopped before it trained them, and the stored copies had other first weights and another order of the pictures.
- **The trial repeats start 100** on purpose, so that only the rate differs. It never sees the marks' games.
- **The marks' games aren't new:** the stored copies were judged on them. No rate was chosen on them.

### What it can't show

- **Why the gap shrank,** if it did. The recipe also differs from the stored copies in how the rate rises and falls, and they had one start. For that, the same three starts at 0.0003 would be needed (3.8 h).
- **Whether 0.003 is the best rate,** or whether three games want another one than Gunhed alone (P5).
- **How it plays** (P7).

### Checks

In `src/checks/`, before every run: every row of the marks, the trial's rule, the stop and the outcomes, on both sides of each limit; the order of the steps with made-up readings, to each end; the recipe; and in the smoke the whole run, small, on two made-up games, with planted faults. The full run refuses to begin while `approved` above is empty.

## Budget

| | Hours |
|---|---|
| Prepare, and memory over 500 updates | 0.2 |
| Trial | 0.3 |
| Three starts, 1.27 each | 3.8 |
| **In all** | **about 4.3** |
| Stopped after start 1 | 1.8 |

**From measured speeds, not from a speed test of this run:** on 2026-12-30 an update took 0.63 s for T, 0.23 s for T1 and 0.06 s for copying pictures, 0.92 s in all. But it uses up about 512 decisions of each game, and an emulator plays 470 to 740 a second, so the slowest game sets the pace at about 1.1 s. For the trial Gunhed alone sets it, at about 0.7 s. The budget of 6 hours leaves room.

No reproduction run is planned. It uses the Mac's GPU for all of it and under 7 GB of memory: game-token's run, with a transformer on top, would have reached 6.84 GB. It needs about 1 GB of disk and stops under 3.5 GB free. No downloads: the packages are in the cache.
