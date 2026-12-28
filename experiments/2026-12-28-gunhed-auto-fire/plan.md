---
id: 2026-12-28-gunhed-auto-fire
title: gunhed-auto-fire - does an agent whose shot is always held play Gunhed better?
claims: []
assumptions: []
status: proposed
gpu: yes
budget_wall_min: 360
budget_downloads_mb: 0
ci_smoke: true
uses_lib: [gthrl, gthrun]
approved:
---

# gunhed-auto-fire - does an agent whose shot is always held play Gunhed better?

**In short**

- **What:** two agents learn Gunhed from nothing, 40M frames each. The controls hold the shot; the agent only moves and bombs. Nothing else changes.
- **Compared with:** our two stored agents that had to learn to fire, at equal frames, and **a ship that never moves and holds the shot, which has the same automatic fire.** That ship loses only 1.00 ships a minute.
- **Cost:** about 3.2 hours on the PC, 1.5 hours of test games on the Mac.
- **Two agents can't carry the 15% mark.** Agents trained alike lie 3 to 27% apart in Gunhed. A true gain of 15% reads "helps" about 1 time in 3, one of 25% 2 times in 3, and **no gain at all 4 to 9 times in 100.** So this run can show a large effect or give a lead, not more.

## Hypothesis

**I expect a gain, most likely between 8 and 20% fewer ships lost, and "unclear" as the likeliest reading.**

- **For it:** the stored agents still held the shot in only 56% and 47% of their decisions after 80M frames, and holding it for the 40M agents took 8% off the ships they lost (P1, P2). An agent trained this way also has 18 choices instead of 36.
- **Against it:** ships lost hardly moved in Gunhed for long stretches, whatever we changed. A ship that only shoots is as good as our 80M agents by this measure (P3), so better firing may just bring the agents to that level.

No paper's claim is under test. I found none in the knowledge base about firing by itself or about fewer buttons that fits; the nearest, exploration with the fire action removed, is about another question (`savinov2019episodic#C4`).

## Premises

- P1: Holding the shot for the stored 40M agents lowered their ships from 1.22 to 1.13 and from 1.18 to 1.09 a minute (prior: test games of 2026-12-27, reviewed)
- P2: The stored agents held the shot in 56% and 65% of their decisions at 40M frames, 56% and 47% at 80M (prior: counted from 100 test games each; the 80M shares not reviewed)
- P3: A ship that never moves and holds the shot loses 1.00 ships a minute, scores 80,560 and reaches the first mini-boss in 74 of 100 games (prior: 100 test games of 2026-12-26-gunhed-color, on the same starts)
- P4: The stored pair lost 1.43 and 1.47 ships a minute at 20M frames and 1.22 and 1.18 at 40M (prior: 100 test games each, recounted from the stored summaries on 2026-12-28)
- P5: Two agents trained alike lie 3 to 27% apart in ships lost a minute in Gunhed, 10% on average over 11 pairs of test sets; over both games' pairs at one number of frames an agent spreads by 11 to 17% (prior: our own test games; the second part from the review of 2026-12-27-two-games-taught. Several sets are the same agents at other frames, so it is fewer than 11 pairs)
- P6: Even two groups of 5 runs with one setting can differ significantly [[henderson2018matters#C6]] (prior: so two agents a side give a lead only)
- P7: Random play that holds the shot loses 1.85 ships a minute in Gunhed (prior: 100 test games of 2026-12-27)
- P8: In Gunhed the ship fires only while the button is down, so letting go costs points (prior: test games of 2026-12-27: a still ship drops from 80,560 to 49,701 points when it holds the shot only 90% of the time)
- P9: A pair makes about 6,900 frames a second on the PC (prior: 6,884 and 6,670 measured on 2026-12-28)

## Success criteria

No claim is tested, so there are no verdict lines. The marks are fixed now, before any training. They advise; Zoey decides.

### The marks

Ships lost a minute in 100 normal test games of each agent, after 40M frames.

| Reading | Rule | Why there |
|---|---|---|
| **Helps** | both at most **1.02** | 15% under the stored pair's 1.20; also under the stored agents with the shot held for them (1.13, 1.09) |
| **Not worth it** | both at least **1.09** | training added nothing to holding it for them |
| **Unclear** | everything else | say how much, look at score and new ground, and don't repeat it for this alone |

**These are the marks of the design that Zoey agreed to; I left them there.** Moving them can't mend the odds: at this spread a mark that is safe from luck needs an effect of 30 to 40%.

### Two more lines beside the reading

They don't change the reading's name, but neither may be left out where it is told.

| Line | It holds if | Otherwise it is told as |
|---|---|---|
| **Better than the ship that never moves** (1.00, same automatic fire) | both at most **0.85**, 15% under it | "not shown to be better than a ship that only shoots" |
| **Not parking** | of both agents: under 0.24 of the decisions without a direction, and places that spread by over 24 points (second-game's marks) | "perhaps only by parking" |

**"Helps" alone therefore doesn't mean that it plays well.** An agent at 1.01 would be a help by the first table and still behind the ship that never moves.

### The odds

Simulated: the stored pair's own luck included, so nobody knows its true level better than two agents tell. Each cell: helps / not worth it / unclear, in 100 runs.

| True effect on ships lost | Spread 5.5% (the design's) | **Spread 11%** | **Spread 14%** | Spread 17% |
|---|---|---|---|---|
| none | 0 / 85 / 15 | **4 / 58 / 38** | **7 / 52 / 41** | 9 / 48 / 42 |
| 8% fewer | 3 / 38 / 59 | 13 / 33 / 54 | 16 / 32 / 52 | 19 / 31 / 50 |
| 15% fewer | 31 / 5 / 64 | 32 / 13 / 55 | 32 / 16 / 52 | 32 / 17 / 50 |
| 20% fewer | 71 / 0 / 29 | 51 / 5 / 44 | 48 / 8 / 44 | 46 / 10 / 44 |
| 25% fewer | 95 / 0 / 5 | 72 / 1 / 27 | 65 / 3 / 32 | 60 / 5 / 36 |
| 40% fewer | 100 / 0 / 0 | 99 / 0 / 1 | 98 / 0 / 2 | 95 / 0 / 5 |

- **"Better than the ship that never moves"** comes up in 0 to 1 of 100 runs with no effect, in 5 at 15% fewer and in 35 at 30% (spread 14%). It is hard to reach, and safe when it is.
- **What would carry a 15% mark:** more agents, not a finer mark. That isn't proposed here.

### What each reading leads to

| Reading | Then |
|---|---|
| Helps, and better than the ship that never moves | Held fire becomes Gunhed's setting |
| Helps, no more | Held fire is an option for Gunhed. Two more agents only if a decision hangs on it |
| Not worth it, unclear | The agents go on learning to fire by themselves |

It teaches us about one game. A general agent should learn to fire, and every new game would need its own setting, found by hand.

### Tolerances

Nothing is reproduced by a second training. What can be run again is exact.

- tolerance single_game_differences: 0
- tolerance reward_differences: 0
- tolerance unheld_decisions: 0

`single_game_differences` counts numbers that differ between the code that trained the stored pair and this code when the agent fires by itself; `reward_differences` steps paid differently from the stored rule; `unheld_decisions` decisions of the new agents that reach the emulator without the shot.

## Method

### The one change

- **The agent chooses among 18 actions,** the 9 directions with and without a bomb, each with the shot held. The stored agents chose among 36.
- **It is a setting of the game** (`fire`: `held`, or `agent` as before), not of the network. The network has the same outputs; the 18 without the shot are masked, as the 108 other combinations always were. So the first weights are bit for bit the stored agents' of the same seed.
- **The reward doesn't know of it.** The agent gets pictures only, no memory value.

**What comes with it and can't be kept apart:** the randomness bonus stays at 0.01, but pure chance is now 2.89 instead of 3.58, so the bonus pulls a little less far. If it helps, this run can't say whether through the steady fire or the shorter list.

### What stays as in the stored pair

Picture, network, reward, 16 games a run, a decision every 4 frames, bonus 0.01, the learning rate line from 0.00025 to 0.0001 at 80M frames, seeds 1 and 2, 40M frames.

### What is measured

- **Every count and curve of the present pages,** with the stored pair beside it: return, ships lost, score, new ground, how far they get, randomness, critic, gradients, bombs, power-ups, and the time of each phase on processor and card.
- **Test games,** 100 of each agent at 10M, 20M and 40M frames, on the stored games' starts, with their traces and each decision's probabilities.
- **Beside them:** the ship that never moves, random play that holds the shot (1.85), and the stored agents with the shot held for them at 40M (1.13, 1.09).
- **Networks** are saved every 10M frames, with the optimizer.
- **The page** is renewed every hour.

### Early stop

**At 20M frames: if both agents lose more than 1.45 ships a minute in the test games, the pair stops.** That is the stored pair's level there. With no effect at all this stops the run about 29 times in 100, with a true gain of 15% 3 to 7 times. A run that stops so reads "unclear, stopped", not "not worth it".

### Checks before the training

Each can fail, and each is tried with a planted fault.

- With `fire: agent` this code gives bit for bit the numbers of the old code.
- With `fire: held` exactly 18 actions are allowed; each holds the shot, and each direction appears with and without a bomb.
- **The shot reaches the emulator:** in real games of Gunhed the button is down in every decision, and the ship fires all the time. An action list with one action that lacks the shot is noticed.
- The first weights equal the stored setting's for the same seed.
- The marks, both extra lines and the early stop on made-up games, on both sides of each mark. The two settings' logs and test games can't be read as each other.
- The automatic pause while the PC is used, on the card, with this code; pause by hand, also for a queued run.
- **On the PC:** the checks on the card, then speed and memory. Limits: 9 GB on the card, 24 GB of RAM. Under 70% of 1,798 decisions a second it doesn't start without the supervisor's word.

### What stops it besides

**Only faults,** as in second-game. Zoey can pause at any time, by hand or by filling the screen.

### Order

```mermaid
flowchart LR
    A[Plan] --> B[Build]
    A --> C[Independent review<br/>of the plan]
    B --> D[Review of the code]
    C --> D
    D --> E[Pause check, smoke and<br/>speed test on the PC]
    E --> F[Training, 3.2 h]
    F --> G[Test games on the Mac]
    G --> H[Marks, page]
```

### What it can't say

- Anything sure about an effect under about 25%.
- Whether the agents dodge better, unless they beat the ship that never moves.
- Whether it would help in another game. Gunbird isn't touched.

## Budget

| | |
|---|---|
| Pause check, smoke and speed test on the PC | about 35 min |
| Training, 2 x 40M frames side by side | 3.2 h at 6,900 frames a second |
| Test games on the Mac | 6 sets of 100, 8 to 18 min each: 1 to 1.5 h, two thirds of it beside the training |
| Checks on the Mac | about 25 min |

- **The budget of 360 minutes** covers these. I stop and ask at twice the budget.
- **The card is needed:** training on the processor would take weeks.
- **Downloads:** none.
- **No reproduction run:** it would be a new sample at the full price. The checks are reproduced on the Mac, in minutes.
