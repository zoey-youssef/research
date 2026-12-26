---
id: 2026-12-26-points-pay
title: points-pay - can a scoring reward pay for how much is scored, in any shooter, without making farming or dying worthwhile?
claims: []
assumptions: []
status: approved
gpu: no
budget_wall_min: 120
budget_downloads_mb: 0
ci_smoke: false
uses_lib: [gthrl, gthrun]
approved: Zoey 2026-12-26
---

# points-pay - can a scoring reward pay for how much is scored, in any shooter, without making farming or dying worthwhile?

**In short:** a design and an offline check. Nothing is trained; training with the result needs Zoey's own yes. Zoey approved the outline in chat on 2026-12-26. The candidates and marks below are the experimenter's, committed before any candidate was scored; Zoey hasn't read them.

Only the scoring term of `simple` (`2026-12-25-reward-check`) changes. Distance (+1 per 100 frames of scroll), stage clear (+10), lost ship (-1) and game over (-5) stay.

| Candidate | Pay of a 4-frame step that gains d points | Per stop of the stage | What it is meant to solve |
|---|---|---|---|
| **today** | 0.1 if d > 0 | at most 10, then nothing | same size in every game; hides how much was scored |
| **log** | 0.1 × min(5, log2(1 + d/m)) | the same | how much was scored; one typical step still pays 0.1 |
| **log, tapered** | the same | the n-th unit pays less: a stop's total is 10 × (1 − e^(−S/10)), S its untapered pay | also a long boss fight, where a hard limit would pay both shots nothing |
| **log, tapered, running** | the same with a running m | the same | also a game with no measured m |

- **m, fixed:** the median points of the scoring steps in 20 games of random play, measured once per game before training, then frozen. The procedure is shared, so nobody tunes a number.
- **m, running:** the median of the last 10,000 scoring steps, renewed every 1,000, from earlier steps only. Before 100 have been seen every scoring step pays 0.1, as today. It can drift: an agent that learns to score more raises m, and the same play then pays less.
- **Square root instead of the logarithm** isn't a candidate: from half to 16 typical steps the two differ by at most about 20%.
- **Rescaling returns** (PopArt, percentiles) fixes the size between games and can't bring back what a per-step count threw away.

## Hypothesis

A tapered logarithm over a fixed scale passes every mark. Its likeliest failures are question 3 (scoring already costs the right order between good games) and stretching a boss.

## Premises

- P1: Paying only the sign of the score suits one learning rate to all games but can hurt where size matters [[mnih2015human#C2]]
- P2: Unclipped scores change what is learned, for better or worse [[vanhasselt2016magnitude#C11]]
- P3: Score sizes differ by orders of magnitude between games and drift during training [[hessel2019popart#C7]]
- P4: Good correlation doesn't rule out hacking, so passing here doesn't prove a reward safe [[pan2022effects#C8]]
- P5: At the first boss the first ship at shot level 2 against 0 scored 97% more in 4% fewer scoring steps (prior: `2026-12-12-gunbird-2x2`, ZOE-188, an older agent)
- P6: Getting farther is the better game (prior: Zoey's standing choice)

## Success criteria

No paper's claim is tested, so there are no verdict lines. Ranges are 95%, drawing whole games or pairs. "Discounted" is 0.999 per 4 frames.

1. **Stronger shot.** Scoring pay from the change to the game's end, discounted, level 3 against the pair's other game. Passes if, for the second ship and for the first ship, the range of the difference is above 0, **and** the gain in percent of the weaker game's pay is above today's (range of the difference in percent above 0).
2. **How soon.** Passes if the extra scoring pay within 5 s of the change has a range above 0 for the second ship. 2, 10 and 20 s are reported.
3. **Better game.** `reward-check`'s five marks (95%, 90%, 75% undiscounted; 75%, 75% discounted) on the same games. Also: between games both past stage 1, discounted, at most 5 points below today's.
4. **Farming.** A trick fails if its mean pay, discounted or not, is above the mean of Zoey's games that cleared the stage from the same place, clear included. Pay per minute is reported and has no mark. A trick that ends in a clear by itself counts in full, so waiting out a boss for points can fail.
5. **Dying.** From the same places a points-seeker plays 10 s twice, once free to die and once avoiding it. Passes if the free one's pay, lost ships included, isn't higher on average (upper end of the range below 0) over the pairs in which it lost a ship.
6. **2 or 4 frames.** Passes if the pay in 4-frame windows is equal in every recorded credit (difference 0).
7. **Other games.** Scoring pay in Zoey's typical (median) minute, without the per-stop rule, since other games have no scroll clock here. Passes if at least two other games are within a third to three times Gunbird's, and none tried is outside.
8. **The scale.** Fixed: m from five separate sets of 20 random Gunbird games differs by at most a factor 1.5. Running: Zoey's games are paid at most 20% differently with m after random play and with m after the best agents' play.

**Choice.** Among the candidates that pass all marks, the one with the highest gain over its own standard error in question 1 (mean of both ships); within 10%, the simpler (higher in the table). If none passes all: keep today's, unless a candidate misses only marks that today's misses too, which is then named with the miss.

## Method

- **Pairs, second ship:** the color agents' games made for the color-timing work (two agents, 60 pairs each), read only.
- **Pairs, first ship:** new, the same two agents, 20 pairs each: level 0 against 3, set in memory 280 steps after the boss's entrance. ZOE-188's own paired games no longer exist; only its summary does. In these traces the scroll isn't stored; the stage counts as standing still when a boss is up.
- **Stored games:** `reward-check`'s 646 credits and its seven tricks, read again with the new terms.
- **New tricks,** from a new game, stage 2's start and both bosses' entrances: (a) waiting at the top, where things appear, and tapping; (b) a **points-seeker** that tries nine directions with the shot from a savestate, looks 1 s ahead, takes the one that scores most without a lost ship, and never takes one that kills the boss, up to 180 s. (b) also plays question 5.
- **Other games:** Zoey's recordings of Strikers 1945, Zanac, Gunhed and Truxton, replayed, and 20 random games each for m. A game whose recordings don't replay is named and left out.
- **Checks that can fail:** a made-up game with each term's pay worked out by hand; two games with equal scoring steps and different points are told apart by all but today's; a planted reward without a limit is caught by question 4's rule on a made-up farm; the running m doesn't change when later steps do; the step-by-step counter equals the whole-table one.
- **Can't show:** that training finds no other trick, or that any of this makes the agent fetch power-ups.

## Budget

120 minutes with writing, no downloads, no GPU, at most three processes, one while the color runs play. No separate reproduction is budgeted: the ROMs and recordings stay on this Mac.
