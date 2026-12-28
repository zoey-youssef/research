---
id: 2026-12-28-second-game
title: second-game - does an agent that knows one shooter learn the other in fewer frames?
claims: []
assumptions: []
status: proposed
gpu: yes
budget_wall_min: 480
budget_downloads_mb: 0
ci_smoke: true
uses_lib: [gthrl, gthrun]
approved:
---

# second-game - does an agent that knows one shooter learn the other in fewer frames?

**In short**

- **What:** the trained agents of one game go on in the other, 20M frames each. Two agents for each direction.
- **Compared with:** our stored agents that learned the same game from nothing, at equal frames.
- **Pair B first:** the Gunhed agents learn Gunbird. Then pair A: the Gunbird agents learn Gunhed. Neither result decides whether the other runs.
- **Where the answer is read:** ships lost a minute from 8M to 10M frames of the training logs. A gain should show early or not at all.
- **Cost:** about 1.6 hours on the PC for each pair, then test games on the Mac.
- **Two agents a side show only large effects.** A true gain of 15% is called a gain 30 times in 100, one of 20% 70 times, one of 25% 95 times. **"Unclear" is the likeliest answer.**

## Hypothesis

**I expect a head start in at least one direction, too small or too short to be sure of.**

- **For it:** both are vertical shooters with the same buttons, the same reward rule and pictures of one shape. Weights from other games have sped up new Atari games (P1), and variants of one game were learned faster early on (P3).
- **Against it:** some games gained nothing or got worse (P2), one entirely new game gained from no pretrained network (P4), and plain further training of a trained agent can end below a fresh one (P5).
- Untrained in the other game, these agents were level with random play or up to 30% better (P9). So little carries over ready-made.

No paper's claim is under test: their agents, games and frames differ too much from ours.

## Premises

- P1: Weights from 13 games clearly sped up learning on 3 new games, saving at least up to 5M frames each [[parisotto2016actor#C7]] (prior: a DQN on Atari, so for us a direction only)
- P2: Two more games gained early but not much overall, and two gained nothing, one of them with negative transfer [[parisotto2016actor#C9]]
- P3: Pretraining on variants of a game raised the final score in two games and only the early speed in two others [[taiga2023pretraining#C2]] (prior: variants of one game over 200M frames, not another game)
- P4: No pretrained representation worked well when fine-tuned online on an entirely new game [[kumar2023diverse#C16]]
- P5: In NetHack plain fine-tuning of a pretrained policy ended below training from scratch, 647 against 776 [[wolczyk2024forgetting#C2]] (prior: there the task stayed the same, here the game changes)
- P6: Even two groups of 5 runs with one setting can differ significantly [[henderson2018matters#C6]] (prior: so two agents a side give a lead only)
- P7: From 8M to 10M frames the stored pairs lost 1.47 and 1.58 ships a minute in Gunhed and 2.44 and 2.62 in Gunbird (prior: recomputed from the four stored training logs on 2026-12-28)
- P8: Two agents trained alike differ by about 5.5% in ships lost a minute at 40M frames (prior: our own pairs, reviewed; at 10M they differ by 7%)
- P9: Untrained in the other game, Gunbird's agents lost 1.01 and 0.70 times random play's ships a minute in Gunhed, and Gunhed's 0.94 and 0.93 times in Gunbird (prior: measured on 2026-12-27, not reviewed)
- P10: Holding the shot by itself lowers the ships that the stored 40M Gunhed agents lose to 0.92 times (prior: test games of 2026-12-27, reviewed)
- P11: Random play that fires properly loses 3.08 ships a minute in Gunbird and 1.85 in Gunhed (prior: 100 test games each on 2026-12-27)
- P12: Both games allow the same 36 of 144 actions, with shot and bomb on the same ones (prior: compared in the harness on 2026-12-27)
- P13: A pair makes about 7,000 frames a second on the PC (prior: 6,967 measured on 2026-12-27)

## Success criteria

No claim is tested, so there are no verdict lines. The marks are fixed now, before any training. They advise; Zoey decides.

### The marks

Ships lost a minute **in the training logs**, all frames of the stretch counted, both sides the same way.

| Frames | Stored pair | Mean | Helps: both at most | Hurts: both at least |
|---|---|---|---|---|
| **Gunbird, 8M to 10M (main, pair B)** | 2.44, 2.62 | 2.53 | **2.15** | **2.91** |
| **Gunhed, 8M to 10M (main, pair A)** | 1.47, 1.58 | 1.52 | **1.30** | **1.75** |
| Gunbird, 4M to 6M | 2.52, 2.76 | 2.64 | 2.24 | 3.03 |
| Gunhed, 4M to 6M | 1.56, 1.57 | 1.56 | 1.33 | 1.80 |

- **The marks are 15% either way of the stored pair's mean.** The preliminary design had 2.18 and 2.94 for Gunbird: the same marks, worked out with 60 pictures a second where the game has 59.29.
- **Everything else is "unclear".** If only the 4M to 6M row passes, it reads "a short head start".
- **Pair A needs one thing more to count as "helps",** since Gunhed fires only while the shot is held. In 100 test games at 10M frames **with the shot held for both sides**, the new pair's mean must be at most 0.90 times the stored pair's. Otherwise it reads "helps, perhaps only by the trigger", which counts as unclear.
- **At 20M frames** the same numbers and test games are shown beside the stored ones, without a reading.
- **By Zoey's rule** the start counts as a help if it helps in one game and doesn't hurt in the other.

How often the main reading comes out, by the true effect (simulated, 5.5% of luck between agents, the stored ones' included):

| True effect on ships lost | Helps | Hurts | Unclear |
|---|---|---|---|
| 25% fewer | 95% | 0% | 5% |
| 20% fewer | 70% | 0% | 30% |
| 15% fewer | 30% | 0% | 70% |
| 10% fewer | 7% | 0% | 93% |
| none | 0% | 0% | 100% |
| 15% more | 0% | 30% | 70% |

### Frames saved

**The number to use for planning, also when the reading is "unclear":** how many frames did the stored pair need to get as good as the new pair is at 4M to 6M and at 8M to 10M? It is a range, with the 5.5% between agents in it. In Gunhed it is rough: the stored pair hardly moved between 5M and 20M frames (1.56 to 1.44).

### What each reading leads to

| Reading | Then |
|---|---|
| Helps in A or B, hurts in neither | New games start from the newest agent. The third game is run both ways |
| Hurts in either | New games start from scratch, and are mixed in from the start |
| Unclear, the likeliest | Say how many frames it saved, as a range. New games start from scratch, the simpler way |

### Tolerances

Nothing is reproduced by a second training. What can be run again is exact.

- tolerance single_game_differences: 0
- tolerance reward_differences: 0

`single_game_differences` counts numbers that differ between the code that trained the stored pairs and this code on a run from scratch; `reward_differences` counts steps paid differently from the stored rule.

## Method

### The start

| Agent | Pair B, learns Gunbird | Pair A, learns Gunhed |
|---|---|---|
| Agent 1 | Gunhed's agent 1 at 80M frames (`2026-12-27-gunhed-longer`) | Gunbird's agent 1 at 80M frames (`2026-12-25-color-timing`) |
| Agent 2 | Gunhed's agent 2 at 80M | Gunbird's agent 2 at 80M |

**What comes along, and what doesn't**

| Part | What happens |
|---|---|
| All weights: picture layers, large layer, outputs of policy and critic | loaded, every bit |
| The optimizer's memory of past gradients (Adam's means and step count) | begins empty |
| Frames, iterations, learning rate | begin at 0 and at 0.00025 |
| Random numbers | from the seed, as in a run from scratch |
| Running means of returns, rewards or pictures | there are none: the reward is divided by a fixed 10, and advantages are scaled within each minibatch |

The four files are named in the code by their SHA-256; another file is refused.

### What stays as in the stored pairs

- Picture, network, reward, 16 games a run, a decision every 4 frames, randomness bonus 0.01, seeds 1 and 2.
- **The learning rate line, begun anew:** 0.00025 at the first frame, falling towards 0.0001 at 80M. So both sides have the same rate at every frame. These runs end at 20M, where it is 0.0002125.

### What is measured

- **Every count and curve of the present pages:** return, ships lost a minute, score, entropy, the critic's error, gradients, shot and bomb use, the games' own measures, and the time of each phase of an iteration on processor and card.
- **How sure the agent is at the start:** the entropy of its choices in the first 0.4M frames beside the stored pair's (3.48 and 3.51 in Gunbird, 3.47 and 3.52 in Gunhed; all 36 actions alike would be 3.58).
- **Networks** are saved every 10M frames, at both marks with the optimizer, so that training can go on from there.
- **Test games,** 100 of each agent at 10M and 20M frames, on the stored games' starts, with their traces. New: each decision's probabilities for the 36 button combinations are kept too.
- **For pair A at 10M also with the shot held,** for the new and the stored agents, and the share of decisions with the shot. The stored agents' normal games at 10M exist; five of them are played again, and all are if one differs.
- **Beside both:** the ship that never moves (1.00 ships a minute in Gunhed, 6.74 in Gunbird), the best blind place, and random play that fires properly (P11).
- **The page** is renewed every hour, with every graph and the stored pair beside the new one.

### Early stop

**At 10M frames of both agents: if the main reading is "hurts", the pair stops.** The planned second reason, both agents above random play that fires properly, is inside the first: 3.08 and 1.85 lie above the "hurts" marks.

### Checks before the training

Each can fail, and each is tried with a planted fault.

- A run from scratch gives bit for bit the numbers of the old code (`check_control`).
- **The start:** every weight in the learner equals the file's, bit for bit, after it is on the card; the optimizer is empty, the counters are 0, and the random numbers are those of a run from scratch. One changed bit, a missing layer, another agent's file and an optimizer that isn't empty are each refused.
- A run killed before its first save starts from the same network again; one killed later goes on exactly.
- The loaded network gives the stored answers on its own old pictures.
- The marks, the frames saved and the early stop on made-up logs, on both sides of each mark.
- With the shot held, every button combination keeps its direction and its bomb.
- The stored probabilities are what the network gives on the pictures of the game played back.
- The automatic pause while the PC is used works, on the card, with this code.
- **On the Mac:** the checks on the real games, and a few iterations of both pairs from the real files.
- **On the PC, for each pair:** the checks on the card, then speed and memory. Limits: 9 GB on the card, 24 GB of RAM. Under 70% of 1,798 decisions a second it doesn't start without the supervisor's word.

### What stops it besides

**Only faults:** a number that is no longer finite, four crashes in a row, too little memory or disk, a load that isn't exact. Zoey can pause at any time, by hand or by filling the screen.

### Order

```mermaid
flowchart LR
    A[Plan and build] --> B[Independent review]
    B --> C[Pause check and<br/>speed test on the PC]
    C --> D[Pair B, 1.6 h]
    D --> E[Pair A, 1.6 h]
    D --> F[Test games on the Mac]
    E --> F
    F --> G[Marks, frames saved, page]
```

### What it can't say

- Anything sure about an effect under about 20%.
- **Why** it helps or hurts: seeing, dodging, firing habits or a policy that is too sure of itself to explore.
- Whether it remembers the first game. It surely forgets some of it; that isn't measured.
- Whether two different games would do the same. These two are alike.
- **Two differences to the stored pairs besides the start:** Gunbird's stored agents were trained by older code, which pays the same, and without a limit on a game's length. And each new agent's network began, before its first game, from the same random weights as the stored agent of its seed.
- In Gunhed a ship that never looks is level with our 80M agents. So a gain there may not mean better dodging.

## Budget

| | |
|---|---|
| Pause check, smoke and two speed tests on the PC | about 45 min |
| Training, two pairs to 20M frames each | 2 x 1.6 h at 7,000 frames a second |
| Test games on the Mac | 12 sets of 100, 12 to 18 min each: 2.4 to 3.6 h, half of them beside the training |
| Checks on the Mac | about 40 min |

- **The budget of 480 minutes** covers these. I stop and ask at twice the budget.
- **The card is needed:** training on the processor would take weeks.
- **Downloads:** none.
- **No reproduction run:** it would be a new sample at the full price. The checks are reproduced on the Mac, in minutes.
