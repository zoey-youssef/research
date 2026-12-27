---
id: 2026-12-27-two-games
title: two-games - what does it cost to train one network on Gunbird and Gunhed together?
claims: []
assumptions: []
status: approved
gpu: yes
budget_wall_min: 600
budget_downloads_mb: 0
ci_smoke: true
uses_lib: [gthrl, gthrun]
approved: zoey-youssef 2026-12-27
---

# two-games - what does it cost to train one network on Gunbird and Gunhed together?

**In short**

- **What:** two agents from scratch, each one network that plays both games. 80M frames each, 40M of each game.
- **Compared with:** our stored agents that learned one game alone, two for each game.
- **Why:** this is the first run towards one agent for many games. We have never trained one network on two.
- **Cost:** about 6.4 hours on the PC if a mixed run is as fast as today's, then about 2 hours of test games on the Mac.
- **The number to use** is the price in frames: how many frames did an agent that learned the game alone need to get as good?
- **Two agents show only large effects,** about 30% (four agents: 12 to 15%). **If sharing truly costs 10 to 20%, the likeliest answer is "not readable".**
- **What I expect to be true (guesses, not odds of the reading):** no loss in both games 25%, a loss in one 45%, in both 25%, a gain 5%.
- **Nothing stops because of a result,** only because of a fault. The runs pause while the PC is used.

## Hypothesis

**I expect a loss in at least one of the games at equal frames a game.**

- **For a loss:** in the papers we hold, agents that learned many games at once mostly scored lower than agents that learned one (P1 to P4).
- **Against it:** those were 3 to 57 very different games. These two are both vertical shooters with the same buttons and the same reward rule.

No paper's claim is under test: the setting differs too much from theirs.

## Premises

- P1: One agent trained on 57 Atari games scored far below single-game agents at equal frames a game [[espeholt2018impala#C11]]
- P2: On 3 games, a jointly trained network reached 83.5% of single-game agents [[rusu2016policy#C6]]
- P3: Jointly trained 8-game baselines were unstable and hardly progressed on some games [[parisotto2016actor#C6]]
- P4: An online agent trained on many games scored below single-game agents [[lee2022multigame#C2]]
- P5: P1 to P4 carry over in direction, not in size (prior: untested, since algorithm, games and frames all differ from ours)
- P6: Even two groups of 5 runs with one setting can differ significantly [[henderson2018matters#C6]] (prior: so two agents give a lead only)
- P7: Rescaling the values per game raised the median of a 57-game agent from 59.7% to 110.7% [[hessel2019popart#C1]] (prior: so differences in scale between games can matter more than the sharing)
- P8: From 32M to 40M frames the advantages spread by 0.18 to 0.21 in Gunbird and 0.95 to 1.06 in Gunhed, and the critic's error is 0.9 to 1.1 against 7.2 to 9.1 (prior: recomputed from the four stored training logs on 2026-12-27)
- P9: With one gradient for the mixed batch, Gunbird's policy would make up about 30 to 50% of the gradient's length instead of about 90% (prior: a rough sum from the single-game logs that treats the parts as unrelated directions)
- P10: Both games allow the same 36 of 144 actions, with shot and bomb on the same ones (prior: compared in the harness on 2026-12-27)
- P11: Two agents trained alike differ by about 5.5% in ships lost a minute at 40M frames (prior: our own pairs, reviewed)
- P12: A mixed run is about as fast as a single-game run (prior: untested, the speed test on the PC measures it)

## Success criteria

No claim is tested, so there are no verdict lines. The marks are fixed now, before any training. They advise; Zoey decides.

### Marks at 40M frames a game

Ships lost a minute in 100 test games of each game, with the seeds of the stored games. Gunbird counts stage 1.

| | Alone, 40M | Alone, 20M | No loss: both agents at most | Heavy loss: both agents at least | Gain: both agents at most |
|---|---|---|---|---|---|
| Gunbird | 1.66, 1.55 | 2.02, 1.90 | 1.77 | 1.96 | 1.36 |
| Gunhed | 1.22, 1.18 | 1.43, 1.47 | 1.32 | 1.45 | 1.02 |

- **No loss** is within 10% of the mean of the agents that learned alone. **Heavy loss** is their mean at half the frames. **Gain** is 15% under their mean, and counts before "no loss".
- **Everything else** reads "some loss or a split, size not readable with two agents".
- **Half way,** at 20M frames a game, the same numbers are shown beside the stored 20M games, without a reading.
- **The marks decide.** The price below gives only the size, also where the two disagree.

How often one game gets each reading, by the true loss (simulated, with 5.5% of luck between agents, the stored ones' included):

| True loss | No loss | Not readable | Heavy loss |
|---|---|---|---|
| none | 87% | 13% | 0% |
| 10% | 30% | 68% | 1% |
| 15% | 10% | 82% | 7% |
| 21%, as with half the frames | 2% | 70% | 28% |
| 30% | 0% | 27% | 73% |

With no true loss in either game, both read "no loss" about 76% of the time. A true gain of 17% is called a gain 46% of the time.

### The price in frames

- For each agent and game: the frames at which the agents that learned alone had the same ships lost a minute, both read from the training logs in stretches of 4M frames of that game.
- **It is always given as a range,** which holds the 5.5% of luck between agents (P11): from the first stretch as good as the level times 1.055 to the last one no better than the level times 0.945. It is also given as a factor: 40M over the frames alone.
- **The range is wide.** An agent with no loss at all can read as 28M to 56M frames in Gunbird. Alone, Gunhed's logs barely move from 8M to 28M frames (1.55 to 1.38 and to 1.46), so Gunhed's price says something only if the loss is small.
- If a stored log ends too early, the price is "over" or "more than" its end. Gunhed's log to 80M frames is used once `2026-12-27-gunhed-longer` has it.

### What each outcome leads to

The first line that fits counts.

| Reading | What I would propose |
|---|---|
| Heavy loss in one game or both, whatever the other shows | **That game alone with 8 games a run,** two agents to 40M frames, about 3.2 hours. It has the same half batch, updates and learning rate, and no second game. If it loses as much, sharing isn't the cause. Only if it doesn't: the critic's scale or a wider network |
| A gain in one, the other not heavy | Repeat it first, with new agents |
| No loss in both | Budget 40M frames for each game. Next a third game, and whether it is learned faster from this agent |
| Anything else: not readable, the likeliest | Go on planning with the price's range, and take its upper end for the budget. A third game may follow. Two more agents only if a decision hangs on the size |

### Tolerances

Nothing is reproduced by a second training. What can be run again is exact.

- tolerance single_game_differences: 0
- tolerance reward_differences: 0

`single_game_differences` counts numbers that differ between the old code and this code on a one-game run; `reward_differences` counts steps paid differently from the stored rule.

## Method

### What stays, and what differs

- **As in the single-game runs:** picture, network, reward, 16 games a run, a decision every 4 frames, randomness bonus 0.01, seeds 1 and 2.
- **8 games of each kind.** The network has one set of outputs and one critic for both games. It isn't told which game it plays, and never gets anything from the game's memory.
- **Each game's gradient is worked out on its own.** For every minibatch, half from each game:
  1. Gunbird's half gives a whole gradient (policy, critic, bonus), with its own advantage scaling, cut to today's limit of 0.5.
  2. Gunhed's half does the same.
  3. The mean of the two makes one step.
- **Why:** with one gradient for both, Gunhed's large critic errors would drown Gunbird (P8, P9), and a loss could come from that alone. This way each game has an equal say, by today's own rules, and it adds no setting. Nearly every step of the stored agents is cut to that limit (93 to 100% after 8M frames).
- **The learning rate** falls as today over total frames, from 0.00025 to 0.0001 at 80M.
- **Networks are saved every 10M frames.** At 40M and 80M everything is kept, the optimizer too, so that later runs can branch off there. At 80M both agents stop.

### What is not equal to learning alone

- **Updates:** twice as many for each frame of a game.
- **Noise:** each game's gradient and its advantage scaling rest on 256 decisions, not 512.
- **Learning rate:** at 40M frames a game it is 0.0001 here and was 0.000175 in the stored agents.
- **The optimizer's memory** of past gradients is shared by both games.
- **Between two steps for a game** the other game's part moves the network too.

A toy sum says that the first three roughly cancel: 0.8 to 1.0 times the progress of learning alone. It can't rule out a real effect of 10 to 20%.

So the result is the cost of this way of training together, not of sharing weights alone. Agents that learned alone for 80M frames are shown beside it: Gunbird's exist, Gunhed's come from `2026-12-27-gunhed-longer`.

### What is measured

- **For each game, every count and curve of the present pages:** return, ships lost a minute, score, entropy, the critic's error, shot and bomb use, and the games' own measures.
- **For each game's updates:** the gradient's length before the cut, the policy's and the critic's part, the share of steps cut, the policy's change (approximate KL, clip fraction), the critic's explained variance and the advantage spread.
- **Whether the games pull against each other:** the angle between their gradients, every 16 iterations. Beside it stands the angle between two halves of one game's own practice, 4 of its 8 environments against the other 4, since noisy gradients are nearly at right angles anyway. Only an angle wider than that reference counts. It is split into policy and critic, and into picture layers, large layer and outputs.
- **Time:** each phase of an iteration on the processor and the card, as today, with the two gradients apart: `update_parts` in the time log, from about 4 of the 16 steps of an iteration. The measuring above has a time of its own.
- **Test games:** 100 per game for each agent at 20M and 40M frames a game, 800 in all. They end after 10 minutes at the latest.
- **The page** is renewed every hour, with every graph for each game and the stored agents beside it.

### Checks before the training

Each can fail, and each is tried with a planted fault.

- A one-game run gives bit for bit the numbers of the old code (`check_control`).
- The two-gradient step on a batch of one game equals today's step.
- Each group plays its own game, and every count lands with the right one: swapped games are noticed.
- Both games allow the same actions and give pictures of one shape; the training refuses to start otherwise.
- The network's input holds pictures only.
- The reward equals the stored rule on both games (`reward_differences`).
- A killed run goes on exactly, and the automatic pause works.
- **On the Mac:** a short smoke on both real games.
- **On the PC, about 12 minutes:** the checks that touch the card, then speed and card memory of two such runs at once. At 70% of today's speed the training takes about 9 hours and runs into the morning; under 70% I ask before it starts. That is the only limit on the speed. It is never cut short: what isn't done goes on the next night.

### What stops it

**Only faults:** a number that is no longer finite, four crashes in a row, too little memory or disk, a load that isn't exact. Zoey can pause at any time, by hand or by filling the screen. Every pause restarts the practice games; the page lists them.

### Order

```mermaid
flowchart LR
    A[Plan and build] --> B[Independent review<br/>of both]
    B --> C[Checks and speed test<br/>on the PC, 12 min]
    C --> D[Training on the PC<br/>6.4 h, after the Gunhed run]
    D --> E[Test games on the Mac<br/>about 2 h]
    E --> F[Marks, price in frames, page]
```

### What it can't say

- Anything about a loss or gain under about 15%.
- Whether a loss comes from the shared weights, the shared optimizer, the smaller half batches, one critic output for two ranges of return, or too small a network.
- What happens with more games, or with games that are less alike.

## Budget

| | |
|---|---|
| Smoke and speed test on the PC | about 12 min |
| Training, two agents of 80M frames side by side | about 6.4 h at today's 25M frames an hour |
| Test games on the Mac | 8 sets of 100, 12 to 18 min each: 1.6 to 2.4 h, half of them beside the training |
| Smoke and checks on the Mac | about 30 min |

- **The budget of 600 minutes** covers these at today's speed. At 70% of it the training alone takes about 9 hours, so the whole comes to about 12. I stop and ask at twice the budget.
- **The card is needed:** training on the processor would take weeks.
- **Downloads:** none.
- **No reproduction run:** it would be a new sample at the full price. The checks are reproduced on the Mac, in minutes.
