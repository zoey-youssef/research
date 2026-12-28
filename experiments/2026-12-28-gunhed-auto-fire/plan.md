---
id: 2026-12-28-gunhed-auto-fire
title: gunhed-auto-fire - does an agent whose shot is always held play Gunhed better?
claims: []
assumptions: []
status: approved
gpu: yes
budget_wall_min: 360
budget_downloads_mb: 0
ci_smoke: true
uses_lib: [gthrl, gthrun]
approved: zoey-youssef 2026-12-28
---

# gunhed-auto-fire - does an agent whose shot is always held play Gunhed better?

**In short**

- **What:** four agents learn Gunhed from nothing, 20M frames each, two at a time. The controls hold the shot; the agent only moves and bombs. Nothing else changes. **After the first two it stops if they show nothing,** by a mark fixed below.
- **Compared with:** our two stored agents that had to learn to fire, at 20M frames, and **a ship that never moves and holds the shot, which has the same automatic fire.** That ship loses only 1.00 ships a minute.
- **Cost:** 1.6 hours on the PC if it stops, 3.2 if not; 1 to 1.5 hours of test games on the Mac.
- **What it can find:** a true gain of 15% reads "helps" about 1 time in 3, one of 25% 3 times in 4, and **no gain at all 3 to 6 times in 100.** The stored side has only two agents, which limits any design.
- **What it changes:** only "helps, and better than the ship that never moves" would make held fire Gunhed's setting, and at 20M frames that is out of reach unless the effect is over 40%. Every other result is a lead, or leaves things as they are.
- **This shape is the approved one.** An earlier version had two agents to 40M frames, at the same cost; the change to four at 20M came out of the plan's review. The other shape is still built, with its marks, and one line of the settings chooses.
- **A free check on the Mac came first:** holding the shot for our stored agents took 5% and 12% off the ships they lose (below). That isn't an answer about learning without the button.

## Hypothesis

**I expect a gain, most likely between 8 and 20% fewer ships lost. At that size every reading is possible, and none is likely.**

- **For it:** the stored agents still held the shot in only 56% and 47% of their decisions after 80M frames, and holding it for the 40M agents took 8% off the ships they lost (P1, P2). An agent trained this way also has 18 choices instead of 36.
- **Against it:** ships lost hardly moved in Gunhed for long stretches, whatever we changed. A ship that only shoots is as good as our 80M agents by this measure (P3), so better firing may just bring the agents to that level.
- **Why at 20M frames:** having to learn to fire should cost most early. That is a guess.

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

### First, for free: the stored agents with the shot held for them

The stored agents at 80M frames play 100 games each on their stored starts, with their own direction and bomb and the shot held for them. Fixed before the first game was played:

| | Rule |
|---|---|
| A gain | at least 5% fewer ships lost a minute in both agents |
| None | under 5% in both; between: mixed |
| Better than the ship that never moves | both at most 0.85 |

The first mini-boss reached and the score are told beside it, with ranges, and carry no mark. **It says what the shot button costs a trained agent, not what learning without it brings.**

**The result, played on 2026-12-28 before any training: a gain,** for agent 1 only just. The mark for "better than the ship that never moves" was missed.

| 100 games each | Agent 1: own fire, shot held | Agent 2: own fire, shot held | Ship that never moves |
|---|---|---|---|
| Ships lost a minute | 0.93, **0.88** (5% fewer, 95% 2 to 8) | 1.00, **0.88** (12% fewer, 95% 7 to 17) | 1.00 |
| Games that reach the first mini-boss | 54, 62 (within luck) | 55, 86 | 74 |
| Score | 89,600, 103,400 | 36,800, 62,500 | 80,560 |

- **The ship that never moves scored more than agent 2 did,** even with the shot held for it.
- In all 1,011,140 decisions the direction and the bomb were the agent's own and the shot was held.

### The marks

Ships lost a minute in 100 normal test games of each agent, after its last frame.

| Reading | **Four agents to 20M: their mean** | Two agents to 40M (not run): each of them |
|---|---|---|
| **Helps** | at most **1.18** (19% under the stored pair's 1.45) | at most 1.02 (15% under 1.20) |
| **Not worth it** | at least **1.34** (8% under: what holding the shot for the finished agents gave) | at least 1.09 |
| **Unclear** | everything else | everything else |
| **Early stop,** read on the first two agents at 20M | their mean at **1.40** or more | both at 1.45 or more |

- **Why the mean:** it uses all four. "Every agent under the mark" would get harder with each one.
- **Why 1.18:** luck alone gets there in 3 to 6 of 100 runs. A milder mark would let more through.
- A run that stops early reads **"unclear, stopped"**, not "not worth it".

### Two more lines beside the reading

They don't change the reading's name, but neither may be left out where it is told.

| Line | It holds if | Otherwise it is told as |
|---|---|---|
| **Better than the ship that never moves** (1.00, same automatic fire) | at most **0.85**, 15% under it, by the same rule as "helps" | "not shown to be better than a ship that only shoots" |
| **Not parking** | of every agent: under 0.24 of the decisions without a direction, and places that spread by over 24 points (second-game's marks) | "perhaps only by parking" |

**"Helps" alone therefore doesn't mean that it plays well.** At 20M frames agents at 1.15 would be a help by the first table and lose more ships than one that never moves.

**Two numbers are shown without a mark:**
- **Games of 100 that reach the first mini-boss.** The ship that never moves: 74. The stored pair: 1 and 2 at 20M frames, 6 and 25 at 40M, 54 and 55 at 80M. It tells "lives as long" from "gets as far". Steady fire alone may raise it, and it varies a lot between agents.
- **The share of the play in the most used square of the picture,** 64 by 64 points, about a twelfth of the ship's space. An agent that sits in a corner can pass "not parking": stored agent 1 spends 91% of its play at 80M in one such square, at the bottom right. The stored pair: 81 and 72% at 20M, 84 and 42% at 40M, 91 and 36% at 80M.

### The odds

Simulated by `analysis/odds.py`, with the stored pair's own luck included. Each cell: helps / not worth it / unclear / stopped after the first two, in 100 runs.

| True effect on ships lost | **Four to 20M, spread 11%** | **Four to 20M, spread 14%** | Two to 40M, spread 11% | Two to 40M, spread 14% |
|---|---|---|---|---|
| none | **3 / 18 / 18 / 61** | **6 / 16 / 19 / 59** | 4 / 59 / 38 | 6 / 53 / 41 |
| 8% fewer | 12 / 17 / 38 / 33 | 17 / 16 / 32 / 36 | 13 / 33 / 54 | 16 / 32 / 52 |
| 15% fewer | 34 / 9 / 45 / 12 | 37 / 10 / 36 / 17 | 31 / 14 / 55 | 31 / 16 / 52 |
| 20% fewer | 57 / 3 / 35 / 4 | 56 / 5 / 31 / 8 | 50 / 5 / 44 | 47 / 8 / 45 |
| 25% fewer | 80 / 1 / 18 / 1 | 76 / 2 / 20 / 3 | 71 / 1 / 27 | 65 / 3 / 32 |
| 40% fewer | 100 / 0 / 0 / 0 | 100 / 0 / 0 / 0 | 99 / 0 / 1 | 98 / 0 / 2 |

- **The spread at 20M is taken to be that of all our pairs.** The columns for two agents leave out their early stop, whose level is at 20M and not at 40M.
- **The early stop** saves 1.6 PC hours in 6 of 10 runs without an effect. It also ends 12 to 17 of 100 runs with a true gain of 15%.
- **"Better than the ship that never moves"** can't be expected at 20M frames: 0 to 1 of 100 runs at a true gain of 20%, about 4 in 10 at 40%.
- **The price of 20M:** it says nothing about 40M, where the stored pair is far better (1.20 against 1.45).

### What each reading leads to

| Reading | Then |
|---|---|
| Helps, and better than the ship that never moves | Held fire becomes Gunhed's setting |
| Helps, no more | A lead: held fire speeds up learning early. The four can go on to 40M from their saved networks, if Zoey wants that |
| Not worth it, unclear, stopped | The agents go on learning to fire by themselves |

It teaches us about one game. A general agent should learn to fire, and every new game would need its own setting, found by hand.

### Tolerances

Nothing is reproduced by a second training. What can be run again is exact.

- tolerance single_game_differences: 0
- tolerance reward_differences: 0
- tolerance unheld_decisions: 0

`single_game_differences` counts numbers that differ between the code that trained the stored pair and this code when the agent fires by itself; `reward_differences` steps paid differently from the stored rule; `unheld_decisions` decisions that reach the emulator without the shot, when this setting plays real games with random choices among its 18 actions. The trained agents' own share is in each set of test games, and a set in which it isn't 100% is refused.

## Method

### The one change

- **The agent chooses among 18 actions,** the 9 directions with and without a bomb, each with the shot held. The stored agents chose among 36.
- **It is a setting of the game** (`fire`: `held`, or `agent` as before), not of the network. The network has the same outputs; the 18 without the shot are masked, as the 108 other combinations always were. So the first weights are bit for bit the stored agents' of the same seed.
- **The reward doesn't know of it.** The agent gets pictures only, no memory value.

**What comes with it and can't be kept apart:** the randomness bonus stays at 0.01, but pure chance is now 2.89 instead of 3.58, so the bonus pulls a little less far. If it helps, this run can't say whether through the steady fire or the shorter list.

### What stays as in the stored pair

Picture, network, reward, 16 games a run, a decision every 4 frames, bonus 0.01, the learning rate line from 0.00025 to 0.0001 at 80M frames, seeds 1 and 2 as the stored pair's, and 3 and 4.

### What is measured

- **Every count and curve of the present pages,** with the stored pair beside it: return, ships lost, score, new ground, how far they get, randomness, critic, gradients, bombs, power-ups, and the time of each phase on processor and card.
- **Test games,** 100 of each agent at 10M and 20M frames, on the stored games' starts, with their traces and each decision's probabilities.
- **Beside them:** the ship that never moves, random play that holds the shot (1.85), and the stored agents with the shot held for them (at 40M 1.13 and 1.09; at 80M 0.88 and 0.88).
- **Networks** are saved every 10M frames, with the optimizer.
- **The page** is renewed every hour.

### Early stop

**After the first two agents' 20M frames,** by the mark above, from their test games on the Mac. The next two begin at once and have trained for 15 to 60 minutes when the word comes: the networks are copied every 10 minutes, two sets of games take 15 to 35, and the next copy takes the word along. They then save and leave. These games go before all others that are due.

**They stand on the Mac:** while it trains, nothing uncommitted may lie in the folder that plays them, since the games refuse to start then, and 4.5 GB of disk must be free. An alarm comes when they fail.

### Checks before the training

Each can fail, and each is tried with a planted fault.

- With `fire: agent` this code gives bit for bit the numbers of the old code.
- With `fire: held` exactly 18 actions are allowed; each holds the shot, and each direction appears with and without a bomb.
- **The shot reaches the emulator:** in real games of Gunhed the button is down in every decision, and the ship fires all the time. An action list with one action that lacks the shot is noticed.
- The first weights equal the stored setting's for the same seed.
- The marks of both shapes, both extra lines and the early stop on made-up games, on both sides of each mark. A shape without marks can't begin. The two settings' logs and test games can't be read as each other.
- **The automatic pause while the PC is used,** on the card, with this code and a made-up watcher. **The live test, with the PC's own watcher and a real full screen, hasn't passed:** Zoey put it off on 2026-12-27. Seen live that day, in an earlier run with the same pause: both runs left the card two seconds after the watcher said busy. Never seen live: their return after 5 idle minutes. It works with the made-up watcher only. The live test comes before Zoey next uses the PC, and the run's records say that it is missing.
- **The pause by hand:** in the first minutes of the training I press both buttons on the PC. `pause.cmd` must clear the card, and `go-on.cmd` must bring both runs back without a lost iteration. If not, the training stops until it is fixed.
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
    E --> F[Two agents, 1.6 h]
    F --> S{Early stop}
    S -->|goes on| F2[Two more, 1.6 h]
    S -->|stops| H[Marks, page]
    F2 --> H
```

### What it can't say

- Anything sure about an effect under about 25%.
- What held fire does after 20M frames.
- Whether the agents play better than only shooting, unless they beat the ship that never moves. Even then it may be the bombs, which that ship never uses.
- Whether it would help in another game. Gunbird isn't touched.

## Budget

| | |
|---|---|
| Pause check, smoke and speed test on the PC | about 35 min |
| Training, 4 x 20M frames, two side by side | 1.6 h, or 3.2 h if it goes on, at 6,900 frames a second |
| Test games on the Mac | 8 sets of 100, 8 to 18 min each: 1 to 2 h, most of it beside the training; the free check 0.5 to 1 h |
| Checks on the Mac | about 25 min |

- **The budget of 360 minutes** covers these. I stop and ask at twice the budget.
- **The card is needed:** training on the processor would take weeks.
- **Downloads:** none.
- **No reproduction run:** it would be a new sample at the full price. The checks are reproduced on the Mac, in minutes.
