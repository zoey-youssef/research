# power-habit - which change makes a Gunbird agent pick up power-ups and keep its shot strong?: results

**None of the three changes passed.** `levels` was stopped at 20M frames, went on with Zoey's yes, and read "no pass" at 40M. `points` and `free-critic` were stopped at 20M.

- **levels:** by 40M frames one agent had the strongest shot of all four (1.15) and got as far as the controls. The other (0.79) is no stronger than the better control (0.88) and plays worse.
- **Both levels agents had a stronger shot at 40M than at 20M frames.** levels 1 gained only after the restart at 27.8M that the stop caused, levels 2 only before it. So this can't separate more training from the restart, and doesn't show that the 20M mark was too early.
- **points and free-critic were never seen past 20M frames.** What they would have done with more training isn't known.
- **A lead at most, and about Gunbird only:** two agents a change, and a strong shot makes this game's first boss harder.

Experiment `2026-12-26-power-habit`, 27 December 2026. Agents 1 and 2 are the two training seeds. Unless a table says otherwise, every number is from 100 normal test games of one network, on the same 100 seeds. The ranges are 95% over redrawn games.

## Verdicts

None: no paper's claim is under test.

## The readings by the plan's marks

### At 20M frames: stop or go on

A change is stopped if neither of its agents has a higher shot level than the better control (0.87), or if both have a mean distance under 1,750.

| Change | Shot levels | Mean distances | Reading |
|---|---|---|---|
| levels | 0.41 and 0.36 | 1,823 and 1,849 | **Stopped:** no sign of a stronger shot |
| points | 0.10 and 0.71 | 2,085 and 1,803 | **Stopped:** no sign of a stronger shot |
| free-critic | 0.23 and 0.08 | 2,051 and 1,933 | **Stopped:** no sign of a stronger shot |

### At 40M frames: did it work?

Only `levels` got here, because Zoey let it go on after its stop.

| Mark | Needed | levels 1 and 2 | Met |
|---|---|---|---|
| Shot level before the boss, both agents | at least 1.18 | 1.15 and 0.79 | no |
| Share of the power-ups taken, both agents | over 69.3% | 60.4% and 67.5% | no |
| Ships lost a minute in stage 1, mean of the two | at most 1.764 | 1.814 (1.699 and 1.929) | no |
| Mean distance, mean of the two | at least 2,021, by the pass's own bar and as the lower control's | 1,976 (2,120 and 1,832) | no |

**No pass, and not "promising" either:** that needed both agents above the better control's 0.88, and play that isn't worse.

- **The two agents differ.** levels 1 has the strongest shot of all four, missed the shot level's mark by 0.03, and gets as far as the controls. levels 2 is no stronger than control 1, and is the weakest player of the four.
- "No pass" isn't evidence that a change does nothing (plan.md).

## Test games

No game of any new agent got past stage 1.

### At 20M frames

| Agent | Shot level before the boss | As the boss comes | At the boss | Power-ups taken | Ships lost a minute, stage 1 | Mean distance | Past stage 1 | Bombs a game |
|---|---|---|---|---|---|---|---|---|
| control 1 | **0.87** (0.79 to 0.97) | 1.00 | 0.70 | 205 of 276 (74%) | 2.02 (1.97 to 2.07) | 2,037 (2,000 to 2,071) | 0 | 6.8 |
| control 2 | **0.43** (0.36 to 0.51) | 0.59 | 0.36 | 70 of 136 (51%) | 1.90 (1.84 to 1.97) | 2,040 (1,976 to 2,098) | 0 | 6.7 |
| levels 1 | **0.41** (0.35 to 0.47) | 0.63 | 0.70 | 135 of 230 (59%) | 2.42 (2.35 to 2.49) | 1,823 (1,760 to 1,889) | 0 | 6.5 |
| levels 2 | **0.36** (0.31 to 0.42) | 0.55 | 0.69 | 120 of 238 (50%) | 2.45 (2.38 to 2.52) | 1,849 (1,802 to 1,897) | 0 | 6.7 |
| points 1 | **0.10** (0.07 to 0.14) | 0.30 | 0.26 | 23 of 142 (16%) | 2.14 (2.08 to 2.20) | 2,085 (2,030 to 2,140) | 0 | 6.4 |
| points 2 | **0.71** (0.64 to 0.78) | 1.26 | 1.06 | 199 of 286 (70%) | 2.42 (2.36 to 2.48) | 1,803 (1,738 to 1,870) | 0 | 6.2 |
| free-critic 1 | **0.23** (0.18 to 0.28) | 0.44 | 0.36 | 59 of 160 (37%) | 1.86 (1.81 to 1.92) | 2,051 (1,991 to 2,109) | 0 | 6.2 |
| free-critic 2 | **0.08** (0.06 to 0.11) | 0.36 | 0.33 | 23 of 191 (12%) | 2.09 (2.02 to 2.15) | 1,933 (1,879 to 1,987) | 0 | 6.5 |

### At 40M frames

| Agent | Shot level before the boss | As the boss comes | At the boss | Power-ups taken | Ships lost a minute, stage 1 | Mean distance | Past stage 1 | Bombs a game |
|---|---|---|---|---|---|---|---|---|
| control 1 | **0.88** (0.80 to 0.96) | 0.74 | 0.44 | 205 of 296 (69%) | 1.66 (1.61 to 1.72) | 2,021 (1,983 to 2,054) | 0 | 6.8 |
| control 2 | **0.36** (0.31 to 0.41) | 0.68 | 0.50 | 97 of 166 (58%) | 1.55 (1.51 to 1.59) | 2,217 (2,177 to 2,251) | 0 | 6.7 |
| levels 1 | **1.15** (1.04 to 1.25) | 1.02 | 0.70 | 171 of 283 (60%) | 1.70 (1.66 to 1.74) | 2,120 (2,066 to 2,171) | 0 | 6.6 |
| levels 2 | **0.79** (0.72 to 0.86) | 0.97 | 0.98 | 185 of 274 (68%) | 1.93 (1.85 to 2.02) | 1,832 (1,773 to 1,889) | 0 | 6.6 |

### The controls at 80M frames

No new agent was trained this far.

| Agent | Shot level before the boss | As the boss comes | At the boss | Power-ups taken | Ships lost a minute, stage 1 | Mean distance | Past stage 1 | Bombs a game |
|---|---|---|---|---|---|---|---|---|
| control 1 | **0.98** (0.89 to 1.07) | 1.11 | 0.52 | 176 of 259 (68%) | 1.32 (1.19 to 1.46) | 2,194 (2,120 to 2,267) | 27 | 6.8 |
| control 2 | **0.10** (0.06 to 0.14) | 0.17 | 0.22 | 19 of 115 (17%) | 1.33 (1.26 to 1.41) | 2,270 (2,231 to 2,305) | 13 | 6.6 |

## Power-ups picked up for each ship, before the boss

A strong shot can come from picking up more, or from losing fewer ships.

| Agent | Frames | Shot level | Power-ups picked up a ship | Picked up a minute | Seconds of play for each ship lost |
|---|---|---|---|---|---|
| control 1 | 20M | 0.87 | 1.22 | 4.1 | 35 (103 ships) |
| control 2 | 20M | 0.43 | 0.77 | 2.0 | 64 (59 ships) |
| levels 1 | 20M | 0.41 | 0.69 | 2.7 | 26 (135 ships) |
| levels 2 | 20M | 0.36 | 0.66 | 2.6 | 26 (137 ships) |
| points 1 | 20M | 0.10 | 0.22 | 0.6 | 57 (66 ships) |
| points 2 | 20M | 0.71 | 1.10 | 4.3 | 27 (134 ships) |
| free-critic 1 | 20M | 0.23 | 0.48 | 1.3 | 49 (75 ships) |
| free-critic 2 | 20M | 0.08 | 0.20 | 0.7 | 31 (115 ships) |
| control 1 | 40M | 0.88 | 1.16 | 4.0 | 34 (107 ships) |
| control 2 | 40M | 0.36 | 0.78 | 1.6 | 112 (34 ships) |
| levels 1 | 40M | 1.15 | 1.12 | 2.9 | 58 (64 ships) |
| levels 2 | 40M | 0.79 | 1.06 | 4.3 | 26 (139 ships) |
| control 1 | 80M | 0.98 | 1.20 | 3.3 | 53 (70 ships) |
| control 2 | 80M | 0.10 | 0.25 | 0.5 | 202 (19 ships) |

- **levels, 20M to 40M:** both agents went from about 0.7 to 1.1 power-ups a ship. levels 1 did it with ships that last twice as long, levels 2 by picking up faster.
- control 2 lives long and picks up little.

## Paired tests: a strong start against a weak one

The same 100 seeds, once with shot level 2 and once with level 0 from the first step. ± is one standard error. They explain, and decide nothing.

### At 20M frames

| Agent | Reward, level 2 / 0 | Difference | Critic, first second | Critic, 3 to 5 s in | First ship, s, level 2 / 0 | Difference |
|---|---|---|---|---|---|---|
| control 1 | 18.88 / 18.56 | +0.33 ± 0.09 | -0.003 ± 0.004 | -0.071 ± 0.011 | 26.0 / 27.0 | -1.0 ± 1.6 |
| control 2 | 18.67 / 18.34 | +0.33 ± 0.12 | -0.009 ± 0.004 | -0.033 ± 0.012 | 32.9 / 46.4 | -13.5 ± 4.3 |
| levels 1 | 18.29 / 17.60 | +0.69 ± 0.13 | +0.013 ± 0.002 | +0.090 ± 0.010 | 19.6 / 20.5 | -0.9 ± 2.1 |
| levels 2 | 18.75 / 17.51 | +1.24 ± 0.12 | +0.011 ± 0.002 | +0.097 ± 0.006 | 27.3 / 19.9 | +7.5 ± 1.7 |
| points 1 | 18.32 / 17.92 | +0.40 ± 0.13 | +0.012 ± 0.004 | -0.031 ± 0.008 | 22.4 / 40.6 | -18.2 ± 2.6 |
| points 2 | 18.61 / 18.19 | +0.42 ± 0.18 | -0.016 ± 0.004 | -0.048 ± 0.011 | 21.4 / 19.4 | +2.0 ± 2.0 |
| free-critic 1 | 18.74 / 18.27 | +0.47 ± 0.14 | -0.051 ± 0.004 | -0.003 ± 0.007 | 22.6 / 44.3 | -21.7 ± 3.1 |
| free-critic 2 | 18.51 / 17.94 | +0.57 ± 0.13 | -0.029 ± 0.004 | -0.101 ± 0.019 | 21.6 / 26.0 | -4.5 ± 2.1 |

### At 40M frames

| Agent | Reward, level 2 / 0 | Difference | Critic, first second | Critic, 3 to 5 s in | First ship, s, level 2 / 0 | Difference |
|---|---|---|---|---|---|---|
| control 1 | 19.78 / 19.29 | +0.50 ± 0.09 | -0.009 ± 0.004 | -0.020 ± 0.008 | 30.4 / 26.9 | +3.5 ± 2.3 |
| control 2 | 19.67 / 19.25 | +0.42 ± 0.08 | -0.027 ± 0.003 | -0.057 ± 0.012 | 32.5 / 72.6 | -40.1 ± 4.0 |
| levels 1 | 20.26 / 19.63 | +0.62 ± 0.12 | +0.053 ± 0.003 | +0.066 ± 0.010 | 51.2 / 47.0 | +4.2 ± 3.7 |
| levels 2 | 19.59 / 18.54 | +1.05 ± 0.18 | +0.001 ± 0.003 | +0.095 ± 0.015 | 25.6 / 20.0 | +5.6 ± 2.2 |

### The controls at 80M frames

| Agent | Reward, level 2 / 0 | Difference | Critic, first second | Critic, 3 to 5 s in | First ship, s, level 2 / 0 | Difference |
|---|---|---|---|---|---|---|
| control 1 | 20.61 / 19.57 | +1.03 ± 0.24 | +0.001 ± 0.004 | +0.031 ± 0.009 | 39.6 / 40.2 | -0.7 ± 3.6 |
| control 2 | 19.91 / 19.80 | +0.11 ± 0.12 | -0.019 ± 0.004 | -0.031 ± 0.011 | 40.3 / 79.9 | -39.6 ± 3.7 |

**The reason behind levels holds only in part.** The plan expected two things of it:

- **The critic's prediction should come nearer to the reward.** A little: 3 to 5 s into the game both agents' critics put the strong start higher, where the controls' at 40M frames put it lower. But that is under an eighth of the reward it really brings.
- **The strong ship should last longer than the controls'.** Only levels 1's does: 51 s, against 30 and 32. levels 2's lasts 26 s, less than both.

## After the fact: did levels gain from 20M to 40M frames?

**This part isn't in the plan.** The questions came after the numbers, so it can only suggest what to test next. The ranges are 95% over redrawn test games: they show luck in the games, not luck in the training.

**Yes, both agents' shot got stronger, by more than luck in the games allows.** The controls' didn't change by more than that.

| Agent | Shot level before the boss, 40M less 20M | Strong first ship lasts, s | Weak first ship lasts, s | Strong ship's lead over the weak one, s |
|---|---|---|---|---|
| levels 1 | +0.74 (+0.61 to +0.86) | +31.5 (+25.6 to +37.3) | +26.4 (+19.8 to +32.9) | +5.1 (-3.8 to +13.6) |
| levels 2 | +0.43 (+0.34 to +0.51) | -1.7 (-5.5 to +2.3) | +0.1 (-3.6 to +4.1) | -1.9 (-7.3 to +3.6) |
| control 1 | +0.00 (-0.11 to +0.11) | +4.4 (+0.1 to +8.7) | -0.1 (-3.9 to +3.9) | +4.5 (-1.0 to +10.0) |
| control 2 | -0.07 (-0.16 to +0.01) | -0.4 (-6.6 to +5.7) | +26.1 (+16.3 to +36.0) | -26.6 (-37.5 to -15.3) |

All four columns are changes from 20M to 40M frames. The first ship's seconds are from the paired tests.

**With a strong start, only levels 1 survives longer than at 20M, and the strong shot doesn't look like the reason.** Its weak first ship gained about as much. levels 2's strong ship lasts as long as before. In neither agent did the strong ship's lead over the weak one change by more than luck.

### In between

100 more test games each of the networks kept on the way. 27.8M is where both agents stood after their stop and were started again.

| Agent | Measure | 20M | 25M | 27.8M | 30M | 35M | 40M |
|---|---|---|---|---|---|---|---|
| levels 1 | Shot level before the boss | 0.41 | 0.55 | 0.48 | 0.96 | 0.99 | 1.15 |
|  | 95% over games | 0.35 to 0.47 | 0.50 to 0.60 | 0.41 to 0.57 | 0.84 to 1.07 | 0.88 to 1.09 | 1.04 to 1.25 |
|  | Ships lost a minute, stage 1 | 2.42 | 2.45 | 2.23 | 2.03 | 1.90 | 1.70 |
|  | Mean distance | 1,823 | 1,855 | 1,820 | 1,938 | 2,079 | 2,120 |
| levels 2 | Shot level before the boss | 0.36 | 0.55 | 0.72 | 0.51 | 0.68 | 0.79 |
|  | 95% over games | 0.31 to 0.42 | 0.47 to 0.64 | 0.65 to 0.79 | 0.45 to 0.58 | 0.59 to 0.77 | 0.72 to 0.86 |
|  | Ships lost a minute, stage 1 | 2.45 | 2.33 | 2.37 | 2.29 | 2.12 | 1.93 |
|  | Mean distance | 1,849 | 1,947 | 1,902 | 1,764 | 1,821 | 1,832 |

| Agent | Gain before the restart, 20M to 27.8M | Gain after it, 27.8M to 40M |
|---|---|---|
| levels 1 | +0.07 (-0.03 to +0.18) | +0.67 (+0.54 to +0.79) |
| levels 2 | +0.36 (+0.28 to +0.45) | +0.07 (-0.02 to +0.16) |

- **levels 1 gained after the restart, levels 2 before it.** levels 1's gain before it and levels 2's after it are within luck in the games.
- **How these 800 games came about:** they were asked for after the jump at the restart was seen in the training log, and 27.8M and 30M were played first. They are every network kept between 20M and 40M frames, and the one saved at the stop. All eight sets are here.
- **The controls have no networks between 20M and 40M frames,** so how much their shot swings on the way can't be compared.

### The restart at 27.8M frames

**These runs can't separate more training from the restart.** The stop caused the restart, and no levels agent trained past 27.8M without it.

- **In the training log both agents' shot level rose right at the restart,** counting ships that started at level 0. levels 1: 0.44 before, 0.99 right after, 0.94 by 30.3M. levels 2: 0.57 before, 0.77 right after, 0.56 by 30.3M. So levels 1's rise stayed and levels 2's didn't last.
- **In the test games** levels 1 rose by +0.47 (+0.32 to +0.62) between 27.8M and 30M frames, and levels 2 changed by -0.21 (-0.31 to -0.12). Other processes play those, so levels 1's network itself changed.
- **What was new after it:** all 16 copies of the game began new games at once, with new random draws for the games and for the ships' starting levels.
- **What was the same, as far as checked:** network, optimizer and settings were loaded exactly, and no training was lost or repeated. The learning rate went on along its line, and the randomness bonus stayed. About half of the new ships were given a level, before and after: 50.6% and 49.4% for levels 1, 50.6% and 50.1% for levels 2. That the PC's game files were unchanged rests on a check before the restart.
- **What caused the jump is open.** The controls had no restart up to 80M frames.

### More against reading it as the change's work

- **One agent's shot swings by more than luck in the games** from one kept network to the next, as levels 2's does. So two moments, 20M and 40M, can mislead.
- **Agents with the same settings differ about as much.** At 40M frames the controls stand at 0.88 and 0.36, 0.52 apart. The gains are 0.74 and 0.43.
- **levels 2 isn't above control 1** at 40M frames: -0.09 (-0.19 to +0.01).
- **levels 2 doesn't live longer for it.** Before the boss it loses a ship every 26 s, as at 20M (26 s). It picks up more. levels 1 went from 26 to 58 s.

### What two agents can't show

- **Whether the change did it.** Redrawing the games says how well each of these two agents was measured. It says nothing about the next agent trained the same way.
- **Whether later is better.** The controls at 80M frames went both ways: 0.98 and 0.10.
- **Whether the other two changes would have gained too.** They have no numbers past 26M frames.

## Learning curves

Means over each 4M frames of training, up to the frames in the first column. Training games aren't test games: in `levels`, half of the ships start stronger, which lifts its return.

### Return of a training game

| Up to | control 1 | control 2 | levels 1 | levels 2 | points 1 | points 2 | free-critic 1 | free-critic 2 |
|---|---|---|---|---|---|---|---|---|
| 4M | 18.63 | 18.79 | 19.44 | 19.44 | 18.73 | 18.61 | 18.21 | 18.60 |
| 8M | 19.35 | 19.08 | 19.67 | 20.13 | 19.46 | 19.54 | 18.99 | 19.19 |
| 12M | 19.87 | 19.67 | 20.35 | 20.72 | 19.62 | 20.23 | 19.68 | 19.72 |
| 16M | 20.37 | 20.03 | 20.77 | 20.89 | 20.16 | 20.59 | 19.85 | 19.64 |
| 20M | 20.61 | 20.32 | 21.35 | 21.19 | 20.31 | 20.88 | 20.08 | 20.32 |
| 24M | 20.89 | 20.59 | 21.20 | 21.19 | 20.32 | 21.24 | 20.45 | 20.60 |
| 28M | 21.29 | 20.75 | 21.39 | 21.50 | – | – | – | – |
| 32M | 21.42 | 20.89 | 22.24 | 21.54 | – | – | – | – |
| 36M | 21.51 | 20.93 | 22.35 | 21.54 | – | – | – | – |
| 40M | 21.51 | 21.34 | 22.69 | 22.36 | – | – | – | – |

### Ships lost a minute, whole game

| Up to | control 1 | control 2 | levels 1 | levels 2 | points 1 | points 2 | free-critic 1 | free-critic 2 |
|---|---|---|---|---|---|---|---|---|
| 4M | 2.79 | 2.89 | 2.84 | 2.82 | 2.84 | 2.85 | 2.92 | 2.83 |
| 8M | 2.49 | 2.73 | 2.77 | 2.51 | 2.65 | 2.58 | 2.76 | 2.76 |
| 12M | 2.36 | 2.51 | 2.55 | 2.39 | 2.44 | 2.43 | 2.39 | 2.46 |
| 16M | 2.23 | 2.16 | 2.44 | 2.45 | 2.19 | 2.35 | 2.23 | 2.38 |
| 20M | 2.13 | 1.95 | 2.39 | 2.37 | 2.19 | 2.35 | 2.05 | 2.10 |
| 24M | 1.95 | 1.82 | 2.40 | 2.35 | 2.14 | 2.36 | 1.81 | 2.01 |
| 28M | 1.82 | 1.79 | 2.25 | 2.30 | – | – | – | – |
| 32M | 1.78 | 1.65 | 1.94 | 2.21 | – | – | – | – |
| 36M | 1.71 | 1.69 | 1.92 | 2.13 | – | – | – | – |
| 40M | 1.67 | 1.57 | 1.78 | 1.90 | – | – | – | – |

### Shot level before the boss, of ships that started at level 0

The controls' logs don't have it.

| Up to | control 1 | control 2 | levels 1 | levels 2 | points 1 | points 2 | free-critic 1 | free-critic 2 |
|---|---|---|---|---|---|---|---|---|
| 4M | – | – | 0.09 | 0.04 | 0.07 | 0.08 | 0.04 | 0.05 |
| 8M | – | – | 0.17 | 0.06 | 0.18 | 0.22 | 0.10 | 0.23 |
| 12M | – | – | 0.15 | 0.26 | 0.14 | 0.36 | 0.18 | 0.15 |
| 16M | – | – | 0.35 | 0.32 | 0.17 | 0.50 | 0.26 | 0.16 |
| 20M | – | – | 0.70 | 0.48 | 0.17 | 0.57 | 0.26 | 0.11 |
| 24M | – | – | 0.48 | 0.49 | 0.14 | 0.84 | 0.30 | 0.12 |
| 28M | – | – | 0.50 | 0.59 | – | – | – | – |
| 32M | – | – | 0.95 | 0.69 | – | – | – | – |
| 36M | – | – | 1.03 | 0.62 | – | – | – | – |
| 40M | – | – | 1.08 | 0.67 | – | – | – | – |

### Power-ups picked up a game

| Up to | control 1 | control 2 | levels 1 | levels 2 | points 1 | points 2 | free-critic 1 | free-critic 2 |
|---|---|---|---|---|---|---|---|---|
| 4M | 0.31 | 1.57 | 0.66 | 0.42 | 0.55 | 0.60 | 0.34 | 0.44 |
| 8M | 0.90 | 2.42 | 1.00 | 0.71 | 0.94 | 1.06 | 0.64 | 1.23 |
| 12M | 1.68 | 1.96 | 1.06 | 1.60 | 0.77 | 1.69 | 0.93 | 0.94 |
| 16M | 1.98 | 1.14 | 2.00 | 2.09 | 0.79 | 2.09 | 1.26 | 0.94 |
| 20M | 2.07 | 0.96 | 3.04 | 2.74 | 0.93 | 2.40 | 1.09 | 0.69 |
| 24M | 2.38 | 1.10 | 2.54 | 2.81 | 0.65 | 3.10 | 1.17 | 0.77 |
| 28M | 2.47 | 0.90 | 2.60 | 2.81 | – | – | – | – |
| 32M | 2.48 | 0.87 | 2.56 | 2.90 | – | – | – | – |
| 36M | 2.63 | 1.16 | 2.68 | 2.68 | – | – | – | – |
| 40M | 2.26 | 1.23 | 2.61 | 2.97 | – | – | – | – |

### Randomness of the buttons (entropy)

| Up to | control 1 | control 2 | levels 1 | levels 2 | points 1 | points 2 | free-critic 1 | free-critic 2 |
|---|---|---|---|---|---|---|---|---|
| 4M | 2.45 | 2.59 | 2.58 | 2.48 | 2.57 | 2.56 | 2.60 | 2.54 |
| 8M | 2.20 | 2.43 | 2.45 | 2.23 | 2.41 | 2.35 | 2.42 | 2.42 |
| 12M | 2.23 | 2.31 | 2.34 | 2.18 | 2.30 | 2.23 | 2.31 | 2.30 |
| 16M | 2.15 | 2.12 | 2.22 | 2.15 | 2.12 | 2.12 | 2.30 | 2.23 |
| 20M | 1.99 | 1.95 | 2.19 | 2.09 | 1.99 | 2.04 | 2.14 | 2.06 |
| 24M | 1.90 | 1.89 | 2.17 | 2.04 | 2.07 | 2.07 | 1.99 | 1.98 |
| 28M | 1.80 | 1.87 | 2.06 | 1.99 | – | – | – | – |
| 32M | 1.80 | 1.78 | 1.85 | 1.88 | – | – | – | – |
| 36M | 1.76 | 1.77 | 1.87 | 1.86 | – | – | – | – |
| 40M | 1.71 | 1.70 | 1.75 | 1.67 | – | – | – | – |

- **points 2 was still rising when it was stopped:** its shot level in training went from 0.57 (16M to 20M frames) to 0.84 (20M to 24M).

## What the plan expected

| Change | Chance of a pass, by the plan | What came |
|---|---|---|
| levels | 40% | Stopped at 20M; no pass at 40M |
| points | 20% | Stopped at 20M |
| free-critic | 10% | Stopped at 20M |

The plan also said that a change without effect is stopped at 20M about half of the time, and that a useful one that needs longer can be stopped too.

## Limits

- **Two agents a change.** The controls alone differ by 0.52 levels at 40M frames.
- **A stop at 20M isn't evidence that a change does nothing.** Nor does levels show that more time helps: its restart can't be separated from it.
- **levels had a look more than planned.** It went on after an agreed stop, so even a pass would only have meant a repeat with new agents.
- **Gunbird only.** Its first boss gets harder with a strong shot, so a stronger shot needn't mean a better player.

## Metrics

All of them, with units, counts and ranges, are in results.json. The two with a tolerance:

| Metric | Value | Unit | n |
|---|---|---|---|
| control_differences | 0 | values | 24 |
| points_term_differences | 0 | steps | 10780 |

## Checks

- checks.check_arms (reference, planted fault): the same buttons through both arms give the same memory, pictures, pay and counts after every 4 frames of whole made-up games; another button in one arm is noticed; the trainer's stack holds the pictures of now and 2, 4 and 6 frames ago, oldest first, and a game's first picture fills it; a last ship lost inside 4 frames still gets all 4 played and counted, in both arms; 24 games and 2488 comparisons without a difference; 183 stacks picture by picture; 17 of 40 games lost inside 4 frames
- checks.check_control (reference, planted fault): whole random games and a short training of both of the colour runs' arms, by this code and by theirs: the same pictures, pay, counts, losses and weights, bit for bit; the arms of this experiment differ from their control in the one setting that plan.md names, and train otherwise; 8 games and 24 iterations without a difference
- checks.check_course (hand-worked): the learning rate at the start, half way, at 80M frames and long after; a bonus that falls by the same factor every frame, a second change inside the first; what a pause's command refuses; whose turn it is, from the start to runs without an end; 15 values, 10 refusals and 6 line-ups
- checks.check_games (hand-worked): ships lost a minute from games of different lengths, by part and stage; which snapshots are played, the normal games of all before the paired ones, a mark's controls first; a snapshot that was made again is played again; the words for the chat, also where a number is missing; the sums, 5 snapshots and 15 sets of games in order
- checks.check_learner (reference, planted fault): a minibatch in two halves has the gradient of one piece, and halves normalised by themselves don't; a saved and loaded run goes on bit for bit in both arms; the learning rate and the bonus are the plan's at every iteration, and a change of course begins at its frame; what is only measured changes nothing; the arms' settings are equal per frame of play; on cpu: a minibatch in two halves has the gradient of one piece within 5e-07 of its length; a loaded run goes on as the one that stayed: bit for bit, bit for bit, bit for bit, bit for bit, bit for bit, bit for bit; a change of course begins at its frame; measuring the entropy's and the gradient's parts left the weights as they were, bit for bit
- checks.check_meters (hand-worked): presses, bombs, power-ups and lost ships of a made-up game as counted by hand, by part and by stage; a bomb without its button isn't a bomb used, a new ship's stock isn't a bomb found; the reward pays every clear 10, also after a boss that wasn't killed, and distance and scoring after it; a game of 29 units and one of 58
- checks.check_reading (hand-worked, planted fault): the 20M rule stops a planted bad arm and one without effect, and lets a good one go on; the 40M reading on each side of each mark; an arm is read only once both its agents and both controls are there; a stop is written for the PC and the scheduler ends that arm's runs and no others, also from a torn file; the shot's level, the power-ups taken and the ships' lives on a made-up trace; 22 cases of the marks, a stop on its way, a made-up trace
- checks.check_shots (hand-worked, statistics): in training half of the new ships are given level 1, 2 or 3, each as often, the first ship of a game too, also after a resume, which draws other ones; writing a level changes only the level and its time; a given level is no power-up picked up, and is logged apart, also by the level that a ship began with; the other arms and the test games never give one; the points are paid as the offline term says; the test games' own savestate sets what it is told to; 719 and 719 ships in training, given [351, 130, 118, 120] and [351, 130, 118, 120]
- checks.check_tail (reference): the last rows, and a log cut back to an iteration, against reading the whole file, at every block size, with a torn last line, empty and missing files, rows longer than a block, several rows an iteration and headers without one; a cut log goes on without a gap or a repeat; 1202 cases
- checks.check_truth (reference, hand-worked): the returns against the sum written out; made-up games cut into rollouts anywhere give the score computed on whole games, late and full ones apart; a perfect critic scores 1, one off by a constant scores 1 with that bias, one that says the mean scores 0; an unfinished game counts for nothing; the learner hands over its own rollouts; 35 games in 15 rollouts
- **On the real game** (`--stage look`, before the training): control_differences 0 and points_term_differences 0. It ran at research `465f811c`, before the training's `24f501e0`; what the arms do to the game and its pay didn't change between them.
- **The tables against the games' own summaries:** `analysis/reading.py` stops if shot level, share, ships, distance or the paired differences don't match, or if the readings differ from those spoken during the run.

## Deviations from the plan

- **levels went on after its stop,** from 27.8M to 40M frames, approved by Zoey on 2026-12-26 after the 20M reading. It was read by the same marks.
- **Stopped pairs trained a little past 20M frames** (levels to 27.8M, points to 26.0M, free-critic to 26.1M), since the test games are played meanwhile. The plan foresaw it. No test games of points or free-critic were played there.
- **More networks were kept** on the way, a change made after the approval and before the training.
- **The games in between and the whole part "After the fact"** aren't in the plan.
- **results.json is marked exploratory,** since the training isn't repeated (plan.md, "Tolerances"). `env` lists the Mac's packages, where the test games ran.

## Figures

- none

## Reproduce

```sh
python3 experiments/2026-12-26-power-habit/analysis/reading.py
```

That writes this page and results.json again from the numbers beside it, in under a minute. The training isn't repeated. The checks on the real game are `./run.sh --stage look --data-dir <the harness's data folder> --rom-dir <the ROMs>`, on the Mac, with the plan's tolerances: control_differences 0 and points_term_differences 0.

## Notes

- **Time:** 7.2 hours of training for the three pairs; the plan allowed 9.3 to the end of all three. No downloads.
- **Worth asking next,** each with a plan of its own: `levels` with new agents and controls straight to 40M frames, without a stop or a restart; and `points` past 20M, since one of its agents was still rising.
