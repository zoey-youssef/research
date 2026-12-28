---
id: 2026-12-28-batsugun-alone
title: batsugun-alone - can our agent learn Batsugun Special Version from nothing?
claims: []
assumptions: []
status: proposed
gpu: yes
budget_wall_min: 600
budget_downloads_mb: 100
ci_smoke: true
uses_lib: [gthrl, gthrun]
approved:
---

# batsugun-alone - can our agent learn Batsugun Special Version from nothing?

**In short**

- **What:** two agents learn the game from nothing, 40M frames each, with the settings of the agents that learned Gunbird and Gunhed.
- **What for:** the comparison for a network that learns three games. Without it, a bad Batsugun result there could simply mean that today's setup doesn't learn this game.
- **It learns** if both agents lose at most **2.38** ships a minute in 100 test games. It doesn't if both lose more than **3.06**. Both marks come from the best ship we found that never looks at the screen: 3.40.
- **It stops at 20M frames** if both agents are still over 3.06.
- **Cost:** 3.3 to 4.1 hours on the PC. The game's emulator takes about 1.6 times Gunbird's processor time.

## Hypothesis

**I expect it to learn,** with "unclear" as the likeliest other answer.

- **For it:** Gunbird's pair, trained the same way, would pass this rule at 40M frames (P1). Batsugun is as upright, has the same buttons, and pays new ground more often than either (P7).
- **Against it:** Gunhed's pair wouldn't pass, not even at 80M (P1). And a blind ship that presses the bomb is already a little better here than random play (P4).

No paper's claim is under test.

## Premises

- P1: At 40M frames Gunbird's stored agents lost 0.65 and 0.60 times the ships of its best blind ship, and Gunhed's were level with a ship that never moves (prior: our own test games, 100 an agent, reviewed)
- P2: Agents trained alike lie 5 to 27% apart in ships lost a minute, a spread of about 11 to 17% for each (prior: recomputed from our stored pairs in the review of 2026-12-28)
- P3: Even two groups of 5 runs with one setting can differ significantly [[henderson2018matters#C6]] (prior: so two agents give a lead only)
- P4: With the third button held, random play loses 3.65 ships a minute in Batsugun and the best blind ship 3.40 (prior: 100 games each on the test games' starts, 2026-12-28)
- P5: The third button, held, fires at least as well as the fastest tapping (prior: 8 games each with a protected ship, 2026-12-28, and the harness's own test)
- P6: The harness reads ships, score, bombs, stage, boss and scroll right in all 14 stages (prior: reviewed there; its games/batsugunsp/README.md)
- P7: Random play earns 50 reward for 1,000 decisions in Batsugun and 21 in Gunbird (prior: 100 and 60 games on 2026-12-28)
- P8: The emulator needs 1.6 times Gunbird's instructions for a decision (prior: counted on the Mac, 34.7 against 21.8 million)
- P9: On the PC an iteration of one run takes 1.04 s of play and 1.2 s of learning, with two runs side by side (prior: the logs of 2026-12-28)

## Success criteria

No claim is tested, so there are no verdict lines. The marks are fixed now, before any training. They advise; Zoey decides.

### The marks

Ships lost a minute of play, over all of an agent's 100 test games, at 40M frames.

| Reading | Rule |
|---|---|
| **It learns** | both agents at most **2.38** (0.7 times 3.40) |
| **It doesn't** | both above **3.06** (0.9 times 3.40). We look at its play before any mixing |
| **Unclear** | anything else. It joins the three games, and we say so |

**3.40 is the lower of the best blind ship and random play,** both with the third button held:

| Player, 100 games, the test games' starts | Ships lost a minute |
|---|---|
| Random play over the agent's 36 actions | 3.68 (3.58 to 3.78) |
| Random play, shot always held | 3.65 (3.55 to 3.76) |
| Best blind ship: at the right edge, bomb pressed half the time | **3.40** (3.35 to 3.46) |
| The next: down and left, with bombs | 3.88 (3.81 to 3.95) |
| Best without bombs: down and left | 4.64 |
| Never moves | about 6.0 (30 games) |

- **How it was found:** nine places, each with and without blind bombs, 30 games each, then the better ones on 100 starts. On 100 fresh starts it loses 3.36, and random play 3.71.
- **The earlier check tapped the shot** and gave 0.93 times random play. Held, it is 0.92.

How often each reading comes out, by the agents' true level (simulated; each agent's luck 11% or 17%):

| True ships lost, best blind ship = 1 | Learns | Doesn't | Unclear |
|---|---|---|---|
| 0.60 (as Gunbird at 40M) | 86 or 70% | 0% | 14 or 30% |
| 0.65 | 58 or 49% | 0% | 42 or 51% |
| 0.70 | 27 or 29% | 0% | 73 or 71% |
| 0.80 | 2 or 6% | 2 or 5% | 97 or 89% |
| 0.90 | 0 or 1% | 23 or 22% | 77 or 78% |
| 1.00 | 0% | 66 or 49% | 34 or 51% |

**So "it learns" is sure only for agents clearly better than the mark,** and an agent that learned nothing is still called "unclear" a third to half of the time.

### Early stop

**At 20M frames: if both agents lose more than 3.06 ships a minute in the training logs from 18M to 20M frames, the pair stops.** The program on the PC decides it by itself, from both whole logs. The test games at 20M are shown beside it. They would come up to an hour late.

### Beside the marks, without a reading

- **The first stage alone.** Random play and blind ships never leave it. An agent that gets further meets harder stages, which can raise its ships lost a minute while it plays better.
- Stages passed, bosses beaten and bosses that left, score, bombs, return, and the share of decisions that hold the shot.
- The same at 10M, 20M and 30M frames.

### Tolerances

Nothing is reproduced by a second training. What can be run again is exact.

- tolerance single_game_differences: 0
- tolerance reward_differences: 0
- tolerance entry_differences: 0

`single_game_differences` counts numbers in which Gunbird's or Gunhed's games, played and paid by this code on the new harness, differ from the code and harness before. `reward_differences` counts Batsugun steps paid otherwise than the rule, worked out a second time from the stored rows. `entry_differences` counts reads that differ from the harness's own.

## Method

### The game

- **Batsugun Special Version** (`batsugunsp`), the version that Zoey plays, Japanese region, first plane, one credit.
- **Harness:** main at 664eaab2, before 993122e2. The games Gunbird and Gunhed, the emulator cores and the Python code are the same in both; the check above shows it on played games.

### Settings, found by measuring

| Setting | Value | Why |
|---|---|---|
| Fire button | the agent's shot is the game's **third button** | Held, it ends stage 1 after 7,178 ± 812 frames; the shot tapped every other decision 8,613 ± 601, the shot held 12,094 ± 351 (8 games each, ship protected) |
| Actions | 36: nine directions, shot, bomb | The numbers are those of the other two games, so one network can later learn all three. Holding both fire buttons adds nothing: the games were identical |
| Picture | upright, 160 x 112, colour | As in the other games. The game's 320 x 240 is turned upright; bullets can be seen at this size |
| Reward scale | divided by 10, as before | Batsugun pays 2.4 times as much for a decision as Gunbird does. That can weigh on the critic, so its error and the gradient's size are on the page. It isn't changed now: the three games are to share one rule |
| Longest game in training | 288,000 frames, as before | A whole game takes about 223,000 frames when played through |
| Longest test game | 36,000 frames, 10 minutes, as before | It ends in about the fourth stage. Shown: how many games it cuts |
| Everything else | as Gunbird's and Gunhed's stored pairs | 4 frames a decision, 16 games a run, randomness bonus 0.01, seeds 1 and 2, learning rate from 0.00025 towards 0.0001 at 80M frames |

### The pay

The rule of the other two games:

| What | Pays |
|---|---|
| New ground, per frame in which the stage's own position moves on, outside boss fights | 0.01 |
| A step of 4 frames in which the score rises, at most 100 of them in a fight | 0.1 |
| A stage passed, **however its boss ended** | 10 |
| A ship lost | -1 |
| The game over | -5 |

**Checked on 6 long games with a protected ship** (two of them through all 14 stages):

- **Beating a boss pays more than waiting for it to leave.** Both get the 10 for the stage and up to 10 for hits. But a boss that isn't shot stays 2 to 8 minutes. Counted from the start of the fight, with later reward worth less as in training:

| Boss of stage | Beaten | Waited out |
|---|---|---|
| 1 | 11.7 to 13.8 | 2.2 to 2.8 |
| 2 | 9.6 to 11.2 | **8.2 to 9.3** |
| 3 | 12.3 to 13.0 | 0.7 to 1.2 |
| 4 | 8.1 to 9.0 | 5.0 to 5.5 |
| 5 | 9.4 to 11.0 | 0.8 to 1.4 |

- **In stage 2 the gap is small.** A ship that never shoots still collects all 100 paid hits there.
- **The four rounds** (5, 4, 3 and 2 stages) pay alike: 10 for each of the 14 stages, and new ground again in each.
- **A continue is never reached:** the game has one credit, and it ends with the last ship. The ending ends it too.

**What the pay leaves out:**

- whether a boss was beaten. It is counted and shown, not paid;
- the size of a score: a medal counts as much as a small hit, and the end bonus of a million points as one step;
- power-ups and the level of the shot, which isn't mapped. So the graphs of shot strength are missing for this game;
- bombs, kept or used;
- hits in a fight after the first 100 paid steps;
- time: waiting costs nothing in itself, only the later reward.

### Speed

**Profiled before the training,** as every new game. Its emulator needs 1.6 times Gunbird's instructions.

| Part | Share |
|---|---|
| Main processor | 17% |
| Sound processor | 11% |
| Sound chips | 16% |
| Drawing | 15% |
| Shrinking the picture for the network | 16% |
| The rest of the emulator | 22% |

- **Two loops look as if they only wait,** one on each processor: about 15% and up to 18% of the samples. Skipping them, as was done for other games, needs a change to our emulator core, proof of identical frames and a new harness version.
- **Not drawing frames nobody sees** would save 6% of the instructions. Stage 1 stayed identical over 6,000 decisions; later stages weren't tried.
- **Both together save at most about half an hour of these 4.** So this run doesn't wait for them. For the three-game network they are worth more.
- Each phase of an iteration is timed on processor and card all the time, and is on the page.

### What is measured

- **Every graph of the earlier pages,** renewed every hour: return, ships lost a minute, score, entropy, the critic's error, gradients, shot and bomb use, stages, bosses, and the time of each phase.
- **Networks are saved every 10M frames,** with the optimizer, so that training can go on from any of them.
- **100 test games** of each agent at 10M, 20M, 30M and 40M frames, on starts 1000 to 1099. Kept: every step, and how likely each of the 36 actions was at every decision. From 20M on, a video of the middle game.

### Checks before the training

Each can fail, and each is tried with a planted fault.

- **Gunbird and Gunhed are unchanged:** the same games, pay and counts as with the old code and the old harness.
- **A made-up game trains bit for bit** as with the code before this experiment.
- **Batsugun's reads** equal the harness's own at every step, also in all later stages (ship protected).
- **Its pay** equals the rule worked out a second time from the stored rows; nothing is paid in a fight but hits; both frame rates count alike.
- The agent's shot presses the third button in every action, and nothing else changes.
- The marks and the early stop on made-up logs, on both sides of each mark.
- Killed, paused and restarted runs go on exactly; the stored probabilities are the network's.
- The automatic pause while the PC is used, and both buttons, on the card with this code.
- **On the PC:** the checks on the card, then speed and memory. Limits: 9 GB on the card, 24 GB of RAM. Under 70% of 1,798 decisions a second it doesn't start without the supervisor's word. I expect 76 to 100%.

### What stops it besides

**Only faults:** a number that is no longer finite, four crashes in a row, too little memory or disk, a load that isn't exact. Zoey can pause at any time, by hand or by filling the screen. If the program that sees the full screen gives no report, no run starts; a running pair sends a message after 5 minutes, leaves the card after 15, and goes on once the reports are back.

### Order

```mermaid
flowchart LR
    A[Plan and build] --> B[Independent review]
    B --> C[Pause check, smoke and<br/>speed test on the PC]
    C --> D[To 20M frames]
    D -->|both over 3.06| S[Stop]
    D -->|else| F[To 40M frames]
    D --> T[Test games on the Mac]
    F --> T
    T --> P[Marks and page]
```

### Recordings that would help

None is needed for this run. In this order, each played from the start with one credit in the Special Version, with the first plane:

1. **Three to five normal games.** They give a person's ships lost a minute for each stage, the line that the page lacks. They also try our reads and the pay on real play.
2. **One or two games that get into the second round or further,** or as far as it goes. Random play never leaves stage 1, so later stages have only been seen with a protected ship. Later training could also start from places in them.
3. **Stage 2's boss, once beaten and once waited out.** There the pay hardly tells the two apart.

Recordings stay on the Mac and never go into git.

### What it can't say

- **Anything sure from two agents.** Agents trained alike lie 5 to 27% apart.
- **Whether it dodges.** Fewer ships lost can come from a good place, bombs and shooting. The blind ship stands beside every number for that reason.
- **Whether a better blind ship exists.** Nine places and one way of bombing were tried, all in stage 1.
- What a longer training would bring, or what sharing a network costs.
- Why it fails, if it does.

## Budget

| | |
|---|---|
| Pause check, smoke and speed test on the PC | about 45 min |
| Training, one pair to 40M frames each | 3.3 h if only the network's part counted, 4.1 h if all of play takes 1.6 times as long |
| Test games on the Mac | 8 sets of 100, about 20 to 30 min each: 2.7 to 4 h, most of them beside the training |
| Checks on the Mac | about 40 min |

- **The budget of 600 minutes** covers these. I stop and ask at twice the budget.
- **The card is needed:** training on the processor would take weeks.
- **Downloads:** the new harness version on the PC, a few MB; 100 MB is the limit.
- **No reproduction run of the training:** it would be a new sample at the full price. The checks are reproduced on the Mac, in minutes.
