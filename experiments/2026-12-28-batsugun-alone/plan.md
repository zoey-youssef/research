---
id: 2026-12-28-batsugun-alone
title: batsugun-alone - can our agent learn Batsugun Special Version from nothing?
claims: []
assumptions: []
status: approved
gpu: yes
budget_wall_min: 600
budget_downloads_mb: 100
ci_smoke: true
uses_lib: [gthrl, gthrun]
approved: zoey-youssef 2026-12-28
---

# batsugun-alone - can our agent learn Batsugun Special Version from nothing?

**In short**

- **What:** two agents learn the game from nothing, 40M frames each, with the settings of the agents that learned Gunbird and Gunhed.
- **What for:** the comparison for a network that learns three games. Without it, a bad Batsugun result there could simply mean that today's setup doesn't learn this game.
- **It learns** if, at 40M frames, both agents lose at most **1.92** ships a minute in 100 test games and reach the first boss in at least **50** of them. It doesn't if both lose more than **2.48**. The marks come from the best ship we found that never looks at the screen: 2.75.
- **What "learns" means here:** it lives longer in stage 1 than any ship that doesn't look. It doesn't mean that it beats the first boss.
- **In between it is "unclear",** the likely answer for agents at 0.7 to 0.9 times the blind ship. Batsugun then still joins the three games, but we don't claim that it was learned.
- **It stops at 20M frames** if both agents still lose more than **2.80** in training. That is higher than the marks, as our agents went on improving after 20M frames.
- **A warning about the game:** that blind ship loses 0.75 times as many ships as random play. The design asked for at least 0.8 of a next game, and Batsugun was chosen when we had measured 0.93. The other games were never tried with bombs spread out like this.
- **Cost:** 3.3 to 4.1 hours on the PC. The game's emulator takes about 1.6 times Gunbird's processor time.

## Hypothesis

**I expect it to learn,** with "unclear" as the likeliest other answer.

- **For it:** Gunbird's pair, trained the same way, would pass this rule at 40M frames, as far as its own best blind ship is known (P1). Batsugun is as upright, has the same buttons, and pays random play more for new ground than either (P7).
- **Against it:** Gunhed's pair wouldn't pass, not even at 80M (P1). And a blind ship that spreads its bombs already loses a quarter fewer ships than random play (P4), so there is less left to win.

No paper's claim is under test.

## Premises

- P1: At 40M frames Gunbird's stored agents lost 0.65 and 0.60 times the ships of its best blind ship, and Gunhed's were level with a ship that never moves; no blind ship with spread bombs was tried there. Gunbird's reached the first boss in all of 100 games each, and neither pair ever passed the first stage (prior: our own test games, 100 an agent, reviewed)
- P2: Agents trained alike lie 5 to 27% apart in ships lost a minute, a spread of about 11 to 17% for each (prior: recomputed from our stored pairs in the review of 2026-12-28)
- P3: Even two groups of 5 runs with one setting can differ significantly [[henderson2018matters#C6]] (prior: so two agents give a lead only)
- P4: With the third button held, random play loses 3.65 ships a minute in Batsugun and the best blind ship 2.75 (prior: 100 games each on the test games' starts, 2026-12-28)
- P5: The third button, held, fires at least as well as the fastest tapping (prior: 8 games each with a protected ship, 2026-12-28, and the harness's own test)
- P6: The harness reads ships, score, bombs, stage, boss and scroll right in all 14 stages (prior: reviewed there; its games/batsugunsp/README.md)
- P7: New ground pays random play 39.9 reward for 1,000 decisions in Batsugun, 25.8 in Gunbird and 19.3 in Gunhed; all of its pay together is 50, 21 and 19, since lost ships cost (prior: our random games of 2026-12-28)
- P8: The emulator needs 1.6 times Gunbird's instructions for a decision (prior: counted on the Mac, 34.7 against 21.8 million)
- P9: On the PC an iteration of one run takes 1.04 s of play and 1.2 s of learning, with two runs side by side (prior: the logs of 2026-12-28)
- P10: Eight agents trained alone from nothing lost 1.22 times as many ships a minute in the logs from 18M to 20M frames as in 100 test games at 40M, 1.03 to 1.40 times, a spread of 9% (prior: recomputed from the stored logs and test games of 2026-12-25 to 2026-12-27)

## Success criteria

No claim is tested, so there are no verdict lines. The marks are fixed now, before any training. They advise; Zoey decides.

### The marks

Read from each agent's 100 test games at 40M frames. Ships lost are a minute of play, over all games together.

| Reading | Rule |
|---|---|
| **It learns** | both agents lose at most **1.92** (0.7 times 2.75), **and** each reaches the first boss in at least **50** of its 100 games |
| **It doesn't** | both lose more than **2.48** (0.9 times 2.75). We look at its play before any mixing |
| **Unclear** | anything else. What follows is below |

**Shown beside it for each agent:** in how many of the 100 games it reaches the first boss, and in how many it passes the stage.

- **Why the boss counts and the stage doesn't:** the best blind ship reaches the boss in 32 of 100 games, Gunbird's pair reached its own in all 100. But at 40M frames neither Gunbird's nor Gunhed's pair had passed a first stage even once, so asking for that would fail an agent like Gunbird's.
- **No ship that doesn't look has passed the stage,** in any of our 2,766 random and blind games.
- **1.92 ships a minute is a game of about 5,600 frames.** The boss comes at about 4,000 and is beaten at about 6,300 at the earliest.

**2.75 is the best blind ship,** with the third button held:

| Player | The test games' starts | 100 fresh starts | Reaches the boss |
|---|---|---|---|
| Random play over the agent's 36 actions | 3.68 (3.58 to 3.78) | 3.71 | |
| Random play, shot always held | 3.65 (3.55 to 3.76) | | 1 of 100 |
| **Down and left, a bomb in 3% of decisions** | **2.75** (2.66 to 2.83) | 2.90 (2.79 to 3.01) | 32 and 24 of 100 |
| Down and left, a bomb in 4% | 2.88 (2.79 to 2.98) | 2.99 (2.89 to 3.09) | 21 and 17 |
| At the right edge, a bomb in 50% (the first plan's best) | 3.40 (3.35 to 3.46) | 3.36 (3.32 to 3.41) | 0 |

- **How it was found:** the nine places and random moves, each with a bomb in 0.5, 1, 2, 4 and 10% of decisions, 12 games each; then the three best places, with 3% too, on 42 games each. These starts were used for nothing else. The best two then played 100 games on the test games' starts and 100 on fresh ones.
- **Best of the others in the search:** down and left's neighbour, left, 3.10; random moves 3.16; down 3.25; the right edge 3.27.
- **The first plan bombed in half of all decisions,** which throws all bombs away at once. The review found that.

How often the ships' marks are met, by the agents' true level (simulated, each agent's luck 14%). The boss's condition can only lower the first column:

| True ships lost, best blind ship = 1 | Learns, at most | Doesn't | Unclear |
|---|---|---|---|
| 0.60 | 77% | 0% | 23% |
| 0.65 | 53% | 0% | 47% |
| 0.70 | 28% | 0% | 72% |
| 0.80 | 4% | 3% | 93% |
| 0.90 | 0% | 22% | 78% |
| 1.00 | 0% | 57% | 43% |
| 1.10 | 0% | 83% | 17% |

**Between 0.7 and 0.9 times the blind ship the answer is mostly "unclear",** in 72 to 93% of cases, and at the blind ship's own level still in 43%. Two agents can't tell more.

**What we do when it is unclear:**

- We say "not shown to learn, not shown to fail", with both agents' numbers beside the blind ship's.
- Batsugun still joins the three games. This pair stays the comparison at 40M frames, and the three-game network is only called better or worse than it, never "has learned Batsugun".
- The supervisor looks at the videos and at where ships are lost before the three-game run is planned.
- The pair doesn't train on by itself. More frames or more agents are Zoey's decision.

### Early stop

**At 20M frames: if both agents lose more than 2.80 ships a minute in the training logs from 18M to 20M frames, the pair stops.** The program on the PC decides it by itself, from both whole logs. The test games at 20M are shown beside it. They would come up to an hour late.

**Why 2.80, and not a mark of the 40M reading:** agents go on improving. Our eight agents that learned one game alone from nothing (six on Gunbird, two on Gunhed) lost 1.22 times as many ships in these logs as in their test games at 40M frames, 1.03 to 1.40 times. That ratio already holds the difference between logs and test games, and the luck of both. An agent that ends exactly at 1.92 is therefore at about 2.35 here, and under 2.80 in 95% of cases.

How often the stop fires, if Batsugun's agents improve as those did:

| Both agents end at 40M frames at | One agent is over 2.80 | The pair stops |
|---|---|---|
| 1.65 | under 1% | under 1% |
| **1.92** | 5% | **1 to 5%** |
| 2.20 | 34% | 13 to 34% |
| 2.48 | 80% | 65 to 80% |
| 2.75, the blind ship | 96% | 92 to 96% |

The lower number is for agents with luck of their own, the higher for two that always go alike. **What this can't say:** the ratio comes from two other games. If agents improve later in Batsugun than there, the stop is too strict.

**What follows a stop:** there is no 40M comparison then, only 10M and 20M. Batsugun doesn't join the three games as it is, and Zoey decides between another game and a changed setup.

### Beside the marks, without a reading

- **The first stage alone.** Random play and blind ships never leave it.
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
- **Harness:** main at 664eaab2; until now it was 993122e2. The games Gunbird and Gunhed, the emulator cores and the Python code are the same in both; the check above shows it on played games.

### Settings, found by measuring

| Setting | Value | Why |
|---|---|---|
| Fire button | the agent's shot is the game's **third button** | Held, it ends stage 1 after 7,178 ± 812 frames; the shot tapped every other decision 8,613 ± 601, the shot held 12,094 ± 351 (8 games each, ship protected) |
| Actions | 36: nine directions, shot, bomb | The numbers are those of the other two games, so one network can later learn all three. Holding both fire buttons adds nothing: the games were identical |
| Picture | upright, 160 x 112, colour | As in the other games. The game's 320 x 240 is turned upright; bullets can be seen at this size |
| Size of the pay | as before; the table below shows it as the network gets it | Batsugun pays 2.4 times as much for a decision as Gunbird does. That can weigh on the critic, so its error and the gradient's size are on the page. It isn't changed now: the three games are to share one rule |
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

- **In stage 2 the table alone looks close,** as a ship that never shoots still collects all 100 paid hits there. But a beaten boss also brings the next stage sooner: over the 8,000 decisions from the start of the fight, beating it pays 19.8 to 29.2, waiting 13.4 to 15.0.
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
- Killed, paused and restarted runs go on with exactly the saved network, optimizer and random state; their 16 games begin anew, as in the earlier runs. The stored probabilities are the network's.
- The automatic pause on the card with this code, with a made-up watcher.
- **What was never seen with the PC's own watcher:** the runs coming back after 5 idle minutes. That they leave the card when the screen is filled was seen live on 2026-12-27, with an earlier run. The live test of the return was put off by Zoey, so for now only the made-up watcher shows it.
- **Both buttons** are pressed on the PC in the training's first minutes: the card must be free after the first, and both runs back with 0 iterations lost after the second.
- **On the PC:** the checks on the card, then speed and memory. Limits: 9 GB on the card, 24 GB of RAM. Under 70% of 1,798 decisions a second it doesn't start without the supervisor's word. I expect 76 to 100%.

### What stops it besides

**Only faults:** a number that is no longer finite, four crashes in a row, too little memory or disk, a load that isn't exact. Zoey can pause at any time, by hand or by filling the screen. If the program that sees the full screen gives no report, no run starts; a running pair sends a message after 5 minutes, leaves the card after 15, and goes on once the reports are back.

### Order

```mermaid
flowchart LR
    A[Plan and build] --> B[Independent review]
    B --> C[Pause check, smoke and<br/>speed test on the PC]
    C --> D[To 20M frames]
    D -->|both over 2.80 in training| S[Stop]
    D -->|else| F[To 40M frames]
    D --> T[Test games on the Mac]
    F --> T
    T --> P[Marks and page]
```

### Recordings that would help

None is needed for this run. In this order, each played from the start with one credit in the Special Version, with the first plane:

1. **Three to five normal games.** They give a person's ships lost a minute for each stage, the line that the page lacks. They also try our reads and the pay on real play.
2. **One or two games that get into the second round or further,** or as far as it goes. Random play never leaves stage 1, so later stages have only been seen with a protected ship. Later training could also start from places in them.
3. **Stage 2's boss, once beaten and once waited out.** There the pay of the fight alone hardly tells the two apart.

Recordings stay on the Mac and never go into git.

### What it can't say

- **Anything sure from two agents.** Agents trained alike lie 5 to 27% apart.
- **Whether it dodges.** Fewer ships lost can come from a good place, bombs and shooting. The blind ship stands beside every number for that reason.
- **Whether a better blind ship exists.** Nine places, random moves and six bomb rates were tried. A path that was planned for this stage could do better.
- **That it beats the first boss,** or plays the game well. The marks are about living longer in stage 1.
- **Later comparisons need care:** among agents that pass stage 1, one that gets further meets harder stages, and can lose more ships a minute while it plays better. So the three-game network is compared stage by stage.
- What a longer training would bring, or what sharing a network costs.
- Why it fails, if it does.

## Budget

| | |
|---|---|
| Pause check, smoke and speed test on the PC | about 45 min |
| Training, one pair to 40M frames each | 3.3 h if play takes no longer than Gunbird's, 4.1 h if all of it takes 1.6 times as long |
| Test games on the Mac | 8 sets of 100, about 20 to 30 min each: 2.7 to 4 h, most of them beside the training |
| Checks on the Mac | about 40 min |

- **The budget of 600 minutes** covers these. I stop and ask at twice the budget.
- **The card is needed:** training on the processor would take weeks.
- **Downloads:** the new harness version on the PC, a few MB; 100 MB is the limit.
- **No reproduction run of the training:** it would be a new sample at the full price. The checks are reproduced on the Mac, in minutes.
