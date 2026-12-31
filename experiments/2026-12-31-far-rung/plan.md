---
id: 2026-12-31-far-rung
title: far-rung - do networks that know Gunbird and Gunhed learn Batsugun faster from reward alone?
claims: []
assumptions: []
status: approved
gpu: yes
budget_wall_min: 340
budget_downloads_mb: 100
ci_smoke: true
uses_lib: [gthrl, gthrun]
approved: Zoey 2026-12-31
---

# far-rung - do networks that know Gunbird and Gunhed learn Batsugun faster from reward alone?

**In short**

- **What:** four stored two-game networks start on Batsugun Special Version with new action and value layers, from reward alone. No teacher for Batsugun.
- **Against:** four agents from nothing, two of them stored.
- **Read at:** ships lost a minute in training's own games, from 8M to 10M frames.
- **First half only:** one seed a source. The second half waits for the family test.
- **Cost:** about 2.6 hours of training on the PC, up to about 3.5 if the two stored fresh agents can't count.
- **Expect "unclear".** With no effect at all it is the answer in 74 of 100 cases. A true gain of 20% reads "yes" in 85.
- **What it is for:** it proves the instrument on the PC's card before the family test depends on it: the start from a stored file, the reading by source, the chain.
- **It tests one way of starting:** new layers at random, the full learning rate from the first frame. A "no" or a "harm" is about that way too.

**Approved by Zoey, 2026-12-31:** building this step. **Not approved yet: the training on the PC.**

## Hypothesis

**I expect "unclear", and no gain large enough to show.** "Yes" has about 1 chance in 10.

- **Against a gain:** Batsugun comes from another family than Gunbird and Gunhed, and unrelated sources can bring harm (P6). On one entirely new game no pretrained network worked well (P4). Our own start from one other game read unclear, -8% and +4% (P1).
- **For one:** weights from other games have sped up some new Atari games (P5). The three games share the genre, the buttons and the reward rule (P14).
- **A start can hurt too:** PPO that goes on from old weights ended below fresh weights in some changes of task (P7). Here the first updates push a random value layer's errors through a trained encoder, at the full learning rate. The run logs how far the encoder moves.

No paper's claim is under test: their learners, games and frames differ too much from ours.

## Premises

- P1: Started from an agent of the other game, two agents a side read unclear in Gunbird and Gunhed, 8% fewer and 4% more ships lost at 8M to 10M frames (prior: our run 2026-12-28-second-game, every weight carried over there)
- P2: Two agents from nothing lost 3.06 and 2.97 ships a minute in Batsugun's training games in the 2M frames before 10M (prior: our run 2026-12-28-batsugun-alone, results page)
- P3: Agents trained alike differ by 8.3% an agent in ships lost a minute in training's own games at 8M to 10M frames, 95% range 6.4 to 12.0%, and by 6.5% in Batsugun's one pair and one taught pair (prior: our stored training curves, 18 groups and 38 agents, computed 2026-12-31 and run again by a reviewer)
- P4: Fine-tuning by playing on an entirely new game did not work well for any pretrained network in one study [[kumar2023diverse#C16]] (prior: networks pretrained offline on 40 Atari games there, ours by playing two)
- P5: Weights from 13 games clearly sped up DQN on 3 new games [[parisotto2016actor#C7]], while two games gained nothing and one of them got worse [[parisotto2016actor#C9]] (prior: a DQN on Atari taught by experts, so for us a direction only)
- P6: Sources unrelated to the target bring task interference and negative transfer [[serrano2024crossdomain#C9]] (prior: a survey; that our three games suit each other poorly is a guess)
- P7: PPO that goes on from old weights ended below fresh weights in some kinds of change of the task [[juliani2024plasticity#C1]] (prior: rounds of imposed shifts on grid worlds and ProcGen there, small networks and a fixed learning rate; ours is one change of game with a falling rate, so a risk named and not a forecast)
- P8: A pretrain-then-fine-tune scheme without a learned model did not help consistently on Atari shooters [[xu2023crosstask#C13]] (prior: CURL there, PPO here)
- P9: Even two groups of 5 runs with one setting can differ significantly [[henderson2018matters#C6]] (prior: so four agents a side give a lead only)
- P10: The four source networks are stored at 20M frames a game: two taught ones that play Gunhed at 1.07 and 1.00 ships a minute, and two untaught ones (prior: listed on 2026-12-31; snapshot 40M of both runs of 2026-12-28-two-games-pull-stays and of 2026-12-27-two-games)
- P11: A network of ours has one encoder, one action layer and one value layer, and the two-game networks used that one pair of layers for both games, which allow the same buttons (prior: the code of 2026-12-27-two-games and of 2026-12-28-two-games-pull-stays, read on 2026-12-31)
- P12: On the PC a pair of Batsugun agents that take turns does 10M frames each in 51 minutes and peaks at 7.9 GB of the card (prior: our timings of 2026-12-28 and 2026-12-30)
- P13: The two stored agents from nothing were trained with a decision every 4 frames, 16 games a run, randomness bonus 0.01, seeds 1 and 2, and a learning rate from 0.00025 towards 0.0001 at 80M frames (prior: the plan of 2026-12-28-batsugun-alone; the settings files are compared field by field before they count)
- P14: Gunbird, Gunhed and Batsugun allow the same 36 of 144 actions, with shot and bomb on the same ones, and are paid by one reward rule (prior: the harness's actions compared on 2026-12-27 and the plan of 2026-12-28-batsugun-alone)
- P15: Batsugun's picture has the size and colours of the other two games' pictures, 160 by 112 in colour, so the stored large layer fits it (prior: the plan of 2026-12-28-batsugun-alone; the load refuses another shape)
- P16: With our own kernels, two runs of one seed on the PC's card give the same bits, which PyTorch's pooling on CUDA doesn't (prior: lib/gthrl's README and the controls of our earlier runs; it holds only with the same PyTorch build, driver and kernel setting, which the control compares)

## Success criteria

No claim is tested, so there are no verdict lines. The marks are fixed now, before any training. They advise; Zoey decides.

### The number

**Ships lost a minute in training's own games, from 8M to 10M frames,** one number an agent: the mean of the log's stretches that end after 8M and at or before 10M frames. Log lines come every 409,600 frames, so the frames that are read run from 7.78M to 9.83M. Both sides are read the same way, by the same code.

- **A source's number** is the mean over its seeds: one seed in this half, two in the full test. **The source network is the unit.**
- **The gain** is 1 minus the sources' mean over the fresh agents' mean. Every mean is taken of the logarithms.
- **The range** is Welch's 95% range of that gain, from the 4 sources' numbers and the fresh agents' numbers: 4 here, 8 in the full test.
- **A source is ahead** if its number is under the fresh agents' mean, again of the logarithms, and behind if it is over.
- **The reading is written once, for one and for two seeds a source,** and checked on made-up logs for both. This half uses the first; the second half and the family test use the second.

### The marks

| Reading | Rule |
|---|---|
| **Yes** | the gain is at least 10%, the range excludes 0, and at least 3 of 4 sources are ahead |
| **Harm** | the same the other way: at least 10% more ships lost, the range excludes 0, and at least 3 of 4 sources are behind |
| **No** | the whole range lies within 15% either way |
| **Unclear** | anything else |

These are the proposal's marks. This half has 4 against 4 where the full test has 8 against 8.

### What it can see

How often each reading comes out, in 100 runs, by the true gain. Simulated before any number, 20,000 draws a row.

| True gain | Yes | Harm | No | Unclear |
|---|---|---|---|---|
| none | 1 | 2 | 23 | **74** |
| 10% | 27 | 0 | 8 | 64 |
| 15% | 58 | 0 | 2 | 40 |
| 20% | **85** | 0 | 0 | 15 |
| 25% | 97 | 0 | 0 | 3 |
| 20% more ships lost | 0 | 68 | 0 | 32 |

This row set takes agents that differ by 8.3% (P3) and sources that differ no more than seeds do. The same for other cases:

| Case | None: no / unclear | 15%: yes | 20%: yes |
|---|---|---|---|
| As above | 23 / 74 | 58 | 85 |
| Sources differ half as much as seeds | 18 / 78 | 53 | 80 |
| Sources differ as much as seeds | 10 / 86 | 42 | 68 |
| Agents differ by 6.5%, Batsugun's own figure, on 2 degrees of freedom: its range is 3.4 to 57% | 51 / 47 | 78 | 97 |
| Agents differ by 12%, the top of the range | 4 / 92 | 33 | 55 |

- **A false "yes" or "harm" stays under 5 in 100** in every row.
- **"No" can hardly come out.** Its range must fit within 15% either way, and with 4 against 4 the range is about 14 points each way.
- **Source and seed can't be told apart in this half:** each source has one seed. Whether sources differ more than seeds do shows only once the second half exists.

### What "unclear" will mean

- **It is the expected answer,** and it says little: this half can't tell a true gain under about 15% from none.
- **It rules out nothing.** Only a "no" would rule out a gain of 15% or more, and only for Batsugun, at 8M to 10M frames, from these sources.
- **Nothing follows from it for the family test.** That one runs either way.
- **The second half** (each source's second seed and 4 more fresh agents, 3.4 h) waits for the family test's answer. If it runs, the reading is taken again over all 16 agents with the source network as the unit. Looking once between halves raises the chance of a false "yes" a little; the page will say so.
- **The page reports what was seen** without a reading on it: each source's number, the two kinds apart, and the curves.

**What is learned even so:**

- **How much fresh agents differ in Batsugun.** Until now that rests on one pair and one taught pair. Four fresh agents are its first real measure, and the family test's odds use it.
- **How the sources start:** how sure they are of their choices, and how fast the carried-over encoder moves away from the file (below).
- **Whether the instrument works** on the PC's card: the start, the control, the chain.

### What each reading leads to

| Reading | Then |
|---|---|
| Yes | A lead for the far case. The second half is worth its 3.4 h before the family test's answer; Zoey decides |
| Harm | Harm with this start. The page shows how sure the sources were of themselves and how far the encoder moved. No repair is built here |
| No | A gain of 15% or more is ruled out for these sources on Batsugun by 10M frames, with this start. A gain that shows later isn't covered |
| Unclear | As above |

**A "yes" by one kind alone isn't a "yes".** If both taught sources are ahead and both untaught ones aren't, or the other way, the page says so beside the pooled mark. That would be a lead about what to carry over. **With no effect such a split comes by luck in 1 of 8 runs.**

### Beside the marks, without a reading

- Each source's gain against the fresh mean, and the two kinds apart.
- The same number at 4M to 6M frames.
- The entropy of the choices in the first 0.4M frames, sources beside fresh agents.
- **The encoder's drift** (below), sources beside fresh agents.
- Return, score, first boss reached and beaten, bombs.

### Tolerances

Nothing is reproduced by a second training. What can be run again is exact.

- tolerance carried_differences: 0
- tolerance control_differences: 0
- tolerance changed_settings: 0

`carried_differences` counts numbers of the encoder that differ, on the card, from the source file's, over the four sources. `control_differences` counts numbers in which a run from nothing by this code differs from the stored fresh agent's log rows up to 819,200 frames, in the fields named below. `changed_settings` counts fields in which the stored fresh agents' settings differ from the new agents'.

## Method

### The sides

| Agent | Starts from | Kind | Seed |
|---|---|---|---|
| Source 1 | `2026-12-28-two-games-pull-stays`, agent 1, snapshot 40M | taught, pull kept | 5 |
| Source 2 | the same run, agent 2, snapshot 40M | taught, pull kept | 6 |
| Source 3 | `2026-12-27-two-games`, agent 1, snapshot 40M | untaught | 7 |
| Source 4 | the same run, agent 2, snapshot 40M | untaught | 8 |
| Fresh 1 and 2 | nothing; stored, `2026-12-28-batsugun-alone` | | 1, 2 |
| Fresh 3 and 4 | nothing; new | | 3, 4 |

- **Snapshot 40M is 20M frames of each game,** for both kinds.
- **Each source file is named in the code by its SHA-256.** Another file is refused.
- **Seeds 5 to 8** so that no source plays the same draws as a fresh agent.

### What comes along, and what doesn't

| Part | What happens |
|---|---|
| The encoder: picture layers and the large layer | loaded, every bit |
| The stored action layer and value layer, one pair that served both old games | left behind |
| Batsugun's action and value layers | new, as a run from nothing with that seed makes them |
| The optimizer's memory of past gradients | begins empty |
| Frames, iterations, learning rate | begin at 0 and at 0.00025 |
| Random numbers | from the seed, as in a run from nothing |

**How the start is made:** the network of a run from nothing with that seed is built first. Then the encoder is replaced by the file's. So the new layers are exactly a fresh agent's, and the check below can compare both parts bit for bit.

**This is one way of starting, and it is part of what is tested.** A fresh agent has nothing to lose in its first updates; a carried-over encoder has. No second way of starting runs here.

### The encoder's drift

- **What:** on one fixed set of stored Gunbird and Gunhed pictures, the same for every agent, how far the large layer's features have moved from the start: 1 minus the cosine between now and then, as the mean over the pictures.
- **When:** at the first iteration that ends at or after 0.1M, 0.5M, 1M, 5M and 10M frames.
- **For the sources,** the start is the file. **For the new fresh agents,** it is their own first network: that is the yardstick.
- **It is shown, not read.** If a source's features have moved as far by 1M frames as a fresh agent's, the page names the follow-up: a gentler start, with the new layers trained first while the encoder is held, or a lower rate for the encoder.
- The pictures stay on the PC and the Mac. The set is named in the code by its SHA-256.

### What stays as in the stored fresh agents

- Game, picture, reward, 16 games a run, a decision every 4 frames, randomness bonus 0.01 (P13).
- **The learning-rate line:** 0.00025 at the first frame, falling towards 0.0001 at 80M. All eight agents have the same rate at every frame. At 10M it is 0.00023125.
- 10M frames an agent. A state is saved at 5M and 10M, whole, so that the second half or a longer run can go on from it.

### When the stored fresh agents count

All four must hold. If one fails, or can't be compared, two more fresh agents are trained, seeds 9 and 10, 51 minutes, and the stored two are shown beside without counting. The rule holds no number of theirs.

1. **Settings:** their settings file equals the new agents' field by field. Only these may differ: the run's name and its paths, and the five fields that follow from the stored run's length of 40M frames.

   | Field | Stored | New | Why it changes nothing before 10M frames |
   |---|---|---|---|
   | The end | 40M | 10M | the learning-rate line runs to 80M in both, whatever the end |
   | Early marks | 10M, 20M, 30M, 40M | 5M, 10M | a mark saves a network and the whole state and puts the processor's random numbers back; the run isn't started again, so the mark at 5M changes nothing in the training |
   | Test games' marks | the same four | none | test games are played beside the training, from saved networks |
   | Networks kept | the same four | 5M, 10M | saving draws no random number; the check of the resume shows it |
   | The stop's mark | 20M | none | after 10M |

   The check fails on any other field that differs, and on a field that only one side has. The page lists every field compared.
2. **Control:** a run from nothing by this code with seed 1, on the PC's card, gives the stored agent's log rows at 409,600 and 819,200 frames again bit for bit: 100 iterations, about 5 minutes. Compared is every field of a row but the clock's: the time, the speeds, the seconds of each phase and the card's memory. A field that only one side has fails it, apart from fields this plan adds.
3. **Surroundings:** the PyTorch build, the card's driver, the kernel setting, the harness's version and the game's file are those the stored run recorded. One that the stored run didn't record counts as not comparable.
4. **The stored run's course up to 10M frames:** its records show no change of its settings, and every pause and resume as exact. It was paused once, at iteration 16, and went on exactly; the check reads the records again.

**What the control can't show:** anything that begins after 819,200 frames. Tests 1 and 4 are there for that.

Their numbers are known already: 3.06 and 2.97 (P2). The marks above were fixed knowing them.

### The chain on the PC

Three pairs, one after the other, each pair taking turns on the card: sources 1 and 2, sources 3 and 4, fresh 3 and 4.

**Conditions of the run:**

- The automatic pause while the PC's screen is filled, and Zoey's pause by hand. **The checks trip it with a made-up watcher's report,** on the Mac and on the PC's card. With a real full screen the return to the card has never been seen; that live test is still to be done with Zoey, and this plan doesn't do it.
- A guard at 24 GB of RAM and a limit of 9 GB on the card.
- Whole states saved; a killed run goes on exactly from its last state.
- Started through the launcher (`docs/pc-launcher.md`), with a resume command.
- Curves written for Grafana as each iteration ends; the run ids go to the supervisor.
- Nothing under `D:\research` is deleted or overwritten.
- **Timed in every iteration,** one line in the log: play, the update, waiting for the turn, saving, on the processor and by the card's own timestamps, read late.

**What stops it:**

- **Faults:** a number that is no longer finite, four crashes in a row, a guard, too little disk, a load that isn't exact.
- **Hours:** a pair ends itself after 100 minutes in which it was training, about twice its 51, over all its restarts. Pauses don't count. Its states are saved, the chain doesn't go on, and more time needs a new decision.
- **Silence:** if a run writes no iteration for 10 minutes while it isn't paused, an alarm goes to the supervisor. After 30 the pair is ended as a fault.
- **No stop on the marks:** the reading is at the end.

### Checks before the training

Each can fail, and each is tried with a planted fault.

- **The start:** every number of the encoder on the card equals the file's bit for bit; the new layers equal those of a run from nothing with that seed bit for bit; the optimizer is empty and the counters are 0.
- **Refused:** a file with one changed bit, another agent's file, a file whose encoder has another shape, a file without an encoder.
- **Three sorts of file load:** a two-game network, an agent trained on one game alone, and a teacher of older code. One real file of each is loaded on the Mac and on the PC's card, with the same checks, and a wrong one of each sort is refused. The family test's sources are of the last two sorts.
- **The old layers are gone:** no number of the stored action and value layers is in the new network.
- **The loaded encoder is the stored one:** on its own stored pictures it gives the features the source network gave.
- **Resume:** a run killed before its first save starts from the same network again; one killed later goes on exactly.
- **Control and settings,** as above.
- **The marks** on made-up logs, on both sides of each mark, with the "3 of 4" rule and the stretch's edges, for one seed a source against 4 fresh and for two seeds against 8, and by kind.
- **The drift:** 0 for an unchanged encoder, and the hand-worked value for a made-up change.
- **The pause, the guards and the card's limit** trip on purpose, with this code; the pause with a made-up watcher's report.
- **The hour limit and the silence alarm,** with real processes: a run that hangs without crashing is noticed and ended, and a paused one isn't.
- **On the PC's card:** the start, the resume, the control and the pause checks, then the full check set on Windows, then a smoke of a few iterations of each kind of agent with speed and memory. Under 70% of the expected speed it doesn't start without the supervisor's word.

**The training itself starts only after Zoey's yes.**

### What it can't say

- Anything sure about a gain under about 15%.
- Whether a gain shows after 10M frames.
- Whether the games played well: there are no test games in this half, only training's own.
- Why a start helps or hurts.
- Whether another way of starting would do better. "No" and "harm" hold for new layers at random and the full learning rate from the first frame. The three games share their buttons, so the stored action layer could have come along too, as every weight did in second-game; that isn't tried here.
- What a family of like games does. That is the family test.
- Whether the taught and untaught kinds differ: two of each can only hint.

### What of the family test stays unrehearsed

- Test games and their page.
- A new game's settings and its reward check.
- The way back, from the new game to the old one.
- A real full screen's pause and return.

### Order

```mermaid
flowchart LR
    A[Plan] --> B[Plan review]
    B --> C[Code and checks]
    C --> D[Code review]
    D --> E[Checks and smoke<br/>on the PC's card]
    E --> F[Zoey's yes]
    F --> G[Three pairs, 2.6 h]
    G --> H[Marks and page]
```

## Budget

| | Minutes |
|---|---|
| Checks on the Mac's processor | 40 |
| The full check set, the device checks, the control and the smoke on the PC | 45 |
| Training, three pairs of 10M frames at 51 minutes | 153 |
| Two more fresh agents, only if the stored ones don't count | 51 |
| Reading and page | 20 |
| **This run's share** | **309** |
| **The reproduction's share:** the checks and the reading from the stored logs, no training | 31 |

- **The budget of 340 minutes** covers both shares. I stop and ask at twice my share.
- **No reproduction of the training:** it would be a new sample at the full price.
- **The card is needed:** on the processor the training would take weeks. The PC's slot is claimed for the smoke and for the training.
- **The Mac's card isn't used.** At most 2 processes run there.
- **Downloads:** none expected. 100 MB is the limit, in case the PC lacks a part.
- **Disk:** twelve whole states and the logs on the PC; nothing large on the Mac.
