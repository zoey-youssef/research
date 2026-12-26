---
id: 2026-12-26-gunhed-color
title: gunhed-color - does the Gunbird color setup, unchanged, learn a second shooter from scratch?
claims: []
assumptions: []
status: proposed
gpu: yes
budget_wall_min: 600
budget_downloads_mb: 0
ci_smoke: true
uses_lib: [gthrl, gthrun]
approved:
---

# gunhed-color - does the Gunbird color setup, unchanged, learn a second shooter from scratch?

**In short**

- **Question:** everything so far was tuned on one game, Gunbird. Do the same settings also teach an agent Gunhed, a PC Engine shooter?
- **What trains:** two new agents (seeds 1 and 2), one pair, to 40M game frames. About 3.1 hours on your PC at a decision every 4 frames, 6.4 at every 2. It starts after `power-habit`, at the frame rate you pick for that.
- **One change to the reward:** distance and scoring pay only from the furthest point reached in this game on. In Gunhed a lost ship usually goes back to the start of its section, and today's reward would pay that stretch again. In Gunbird the new rule changes nothing: 0 of 1,493,721 stored steps.
- **Beating random play would prove little.** A ship that never moves and only holds the shot gets three times as far as random play. So there are two marks: "learns something" is clearly better than random play, "plays it" is better than any player we found that doesn't look at the screen.
- **What I expect:** "learns something" with about 65%, "plays it" with about 15%.
- **What it can't say:** whether Gunhed is learned better or worse than Gunbird, or whether any setting is a good one. Two agents give a lead, not a finding.
- **To decide:** is the plan all right? Nothing trains before your yes.

## Hypothesis

**I expect both agents to become clearly better than random play, and to get stuck at the first mini-boss.**

- **For it:** the reward's parts mean the same in both games. In Gunbird the same setup cut the ships lost a minute from 3.02 (random play) to between 1.55 and 1.73 at 40M frames, in all four color agents.
- **Against "plays it":** the mini-boss of Area 1 stops the stage until it is beaten. The still ship reaches it in 74 of 100 games and never gets past. No Gunbird color agent had passed its first boss by 40M frames either.
- **A trap of its own:** at the mini-boss, hiding is safe. One player that only sat at the bottom and fired stayed there for 80 minutes, until the game was cut off. An agent that can't win there gains nothing by trying, and loses 1 for a lost ship.

No paper's claim is under test.

## Premises

- P1: One setup can learn many games and still not all: DQN reached 75% of a human tester's score in 29 of 49 games with the same settings [[mnih2015human#C1]] (prior: another algorithm and older games, so it says only that a second game isn't a given)
- P2: PPO, our algorithm, scored 0 in one Atari game after 40M frames [[schulman2017proximal#C14]] (prior: other settings than ours)
- P3: Few runs mislead: even two groups of 5 runs with one setting can differ significantly [[henderson2018matters#C6]] (prior: so two agents give a lead only)
- P4: Being set back can be worth it to a program when a lost life costs its objective little [[murphy2013lexicographic#C12]] (prior: a planner on NES games; ours is a learned policy, and a lost ship costs it 1)
- P5: With a reward that only stands in for the goal, more training can make the real result worse [[pan2022effects#C2]] (prior: so the marks are on how far a game gets, not on the reward)
- P6: A discount drops most of what happens more than about 1/(1 - discount) steps later [[schulman2016generalized#C6]] (prior: about 67 s here)
- P7: Gunhed's memory says where the stage is, and that place goes back only when the game sets the ship back, by a few steps where a section starts, and in Area 9 (prior: measured and reviewed once in the harness; the fixes to its text are under way)
- P8: A lost ship goes back to its section's start, or comes back in place when one byte of the memory says so (prior: found in that review; all 213 spare ships lost in 100 random games were set back)
- P9: Gunhed runs as fast as Gunbird, 659 against 678 decisions a second on one core (prior: measured on the Mac, not yet on the PC)

## Success criteria

No claim is tested, so there are no verdict lines. The marks are fixed now, before any agent has trained. They advise; Zoey decides.

**The measure is new ground:** how many frames the stage scrolled onto places not reached before in that game, as a mean over 100 test games per agent (seeds 1000 to 1099). It is what the reward pays for, without the replayed stretches.

**Ships lost a minute stands beside it and decides nothing.** In Gunhed it misleads: a ship that hides at the mini-boss loses very few.

### What players that learn nothing reach

| Player | New ground | Ships lost a minute | Games that reach the mini-boss | Past it |
|---|---|---|---|---|
| Random, a decision every 4 frames (two sets of 100 games) | 2,452 and 2,359 | 2.35 and 2.30 | 5 and 5 of 100 | 0 |
| Random, every 2 frames | 3,047 | 1.88 | 8 of 100 | 1 |
| Shot held, a new random direction every decision | 2,631 | 2.20 | 4 of 100 | 0 |
| Shot held, a random direction for 1.3 s at a time | 1,217 | 3.82 | 0 of 100 | 0 |
| **Shot held, never moving** | **7,297** | 1.00 | 74 of 100 | 0 |

- **How it was looked for:** each of the 36 button choices was held for 10 whole games. The best one then played the 100 games above.
- The mini-boss stands at about 7,828 frames of new ground, Area 1's boss at about 15,600.
- **In Gunbird the still ship is no good:** a mean distance of 1,214, against 1,532 for random play and about 2,000 for the agents. So this comes from how Gunhed begins, not from our setup.

### At 10M frames: a look

Nothing is decided. The 100 games are shown.

### At 20M frames: stop or go on

**The pair stops if neither agent's mean new ground is at least 3,500.** If the test games aren't there, nothing is stopped.

- Agents that play like random play are stopped in 95 to 100% of tries at 4 frames, and in 58 to 77% at 2.
- Agents whose true mean is 4,500 are stopped in at most 2%.

### At 40M frames: did it learn?

| Reading | Mark | What I would propose |
|---|---|---|
| **Plays it** | Both agents' mean new ground is at least **7,828**: the average game gets at least to the mini-boss, so some must get past it | Use Gunhed as the second game: a change counts only if it holds in both |
| **Learns something** | Both are at least **4,000**, but it isn't "plays it" | The setup teaches, but maybe no more than holding the shot. Look at the videos and at how the agents play the mini-boss before any new training |
| **Mixed** | One agent is at least 4,000, the other isn't | Two more seeds, before anything is concluded. They aren't in the budget |
| **Not shown** | Neither is | Look for the reason, in the reward first. It isn't proof that the setup can't learn Gunhed |

### Luck, both ways

Rough odds from a simulation. It assumes that agents trained alike differ by 10 to 20% of their mean, which nobody has measured in Gunhed.

| The two agents' true mean | "Learns something" or better |
|---|---|
| 2,450 (random play, 4 frames) | under 1% |
| 3,050 (random play, 2 frames) | at most 1% |
| 4,000 | about 24% |
| 4,500 | 48 to 66% |
| 5,000 | 68 to 90% |
| 6,000 | 89 to 100% |

| The two agents' true mean | "Plays it" |
|---|---|
| 7,300 or less, never past the mini-boss | 0%: the mark can't be met |
| 8,500 | 42 to 57% |
| 9,000 | 54 to 76% |
| 10,000 | 73 to 95% |

- **So real but modest learning is easily missed.** An agent at 4,000 has nearly doubled random play's way and mostly reads "mixed" or "not shown".
- **"Learns something" doesn't show that the agent uses the picture.** Learning to hold the shot and stay put is enough for it. That is why the read-out always names the still ship's 7,297 beside it.

### Tolerances

Nothing is reproduced by a second training. What can be run again are the checks, which are exact.

- tolerance gunbird_reward_differences: 0
- tolerance pay_on_covered_ground: 0

## Method

### What stays, and what differs

- **Unchanged:** network, picture size (160x112, color), learning rate line, randomness bonus, discount, 16 games a run, sticky buttons, and the weight of every part of the reward. The code is `power-habit`'s, with the settings of its controls.
- **If `power-habit` finds a better way to pay for scoring by then,** this plan doesn't take it over by itself. Scoring steps keep today's flat 0.1 unless Zoey decides otherwise before the start.

| | Gunbird | Gunhed |
|---|---|---|
| Where the numbers in memory are | Its entry in the shared code | Its own entry, not a copy of the code |
| The stage moved | Any scroll word changed | The place in the stage passed the furthest one so far |
| A boss is up | A byte for bosses only | A fight that stops the stage, mini-bosses too. The logs tell the two apart by their place |
| A lost ship | Goes on where it was | Mostly back to the section's start |
| Game over | No ships left | Its own flag: "0 spare ships" still means one is flying |
| Picture | Upright, 160x112 | The wide 256x240 picture squeezed into 160x112, so shapes look narrow |

### The reward

| Part | Pays |
|---|---|
| Distance | 1 per 100 frames in which the stage moves **onto new ground** |
| Scoring | 0.1 per scoring step, **only at or past the furthest point**; at most 100 such steps while the stage stands still |
| Stage cleared | 10 |
| Lost ship, game over | -1, -5 |

**The rule at a stop is stricter than first asked for.** The first version was: pay at or past the furthest point, and don't start the limit of 100 again after a lost ship. That still leaves a gap at the mini-boss: a ship lost there brings a fresh mini-boss with fresh scoring steps. So after a set-back, a stop pays a scoring step only once this try has scored more often than the best try before it.

**What it does to stored games:**

| | Today's reward | First version | This plan's rule |
|---|---|---|---|
| Gunbird: steps paid differently, of 1,493,721 in 1,016 games | - | 0 | 0 |
| Gunhed, 100 random games: distance pay a game | 42.0 | 24.5 | 24.5 |
| The same: scoring pay a game | 8.4 | 4.9 | 4.9 |
| The same: paid on ground already covered, per spare ship lost | 9.8 | 0 | 0 |
| One ship lost near the end of the mini-boss, the rest of the game equal | +56.6 | +3.4 | 0 |
| Zoey's two long recordings, no ship lost: distance pay | 156.4 and 143.3 | 155.8 and 142.9 | 155.8 and 142.9 |
| The same: scoring pay | 31.1 and 39.4 | the same | the same |

- **The 9.8 is what replayed ground pays, not what dying gains.** A living ship would have earned something in that time too.
- The row on the mini-boss is a made-up game: a real one, with the stretch from the section's start played again after a lost ship. The -1 for the ship isn't in it.
- **A ship that comes back in place** changes nothing: the place doesn't go back, so the stop simply goes on, as in Gunbird. Checked on a made-up game too.
- **What is left:** enemies that were on screen at the furthest point can be shot a second time just past it. In the random games, scoring in the 5 seconds after that point was as frequent as elsewhere (0.072 against 0.074 a step), so no sign of a gain.

### What stays unpaid

- **The way back.** After a lost ship, up to 106 seconds of replay pay nothing. The agent looks about 67 seconds ahead, so it can hardly tell that surviving the replay leads to pay. This is the price of the rule, and the most likely reason for a "not shown".
- **Beating the mini-boss.** Only the ground behind it pays, and at most 100 scoring steps during the fight. After those, waiting and fighting pay the same: nothing.
- **How Area 1's boss ends.** It leaves by itself after 92 seconds, and a clear then pays the same 10 as a kill.
- Weapons, their level, bombs, spare ships, and how many points a scoring step brings.
- **Area 9:** its stage runs in loops, so new ground pays too little there, and its end pays nothing. That can wait: no agent will get near it.
- A few steps where a section starts, 0.3 to 0.7 reward over a long game.

### What is measured

- **100 normal games** per agent at 10M, 20M and 40M frames, on the Mac beside the training.
  - **A test game ends after 36,000 frames, 10 minutes.** Otherwise one agent hiding at the mini-boss could keep the Mac busy for days. How many games were cut is shown. Training games keep the limit of 288,000.
- **Every graph of the `power-habit` page stays:** shot level, power-ups taken, ships lost, distance, bombs, critic, randomness, pay by part. Shot level goes from 0 to 6 here, and "before the boss" means before the first mini-boss. Some power-ups are picked up before they ever show, so the share taken is rough.
- **New graphs:** weapon number and level, mini-bosses reached and passed, distance paid and not paid, share of the time spent standing at a mini-boss.
- The still ship's and random play's numbers are drawn into the graphs of new ground.
- **Videos** of the median game of each agent at 20M and 40M frames, for Zoey's chat only.

### Checks before any training

Each can fail, and each is tried with a planted fault.

- **Gunbird is untouched:** the new code gives the controls' settings the same rewards, weights and curves as `power-habit`'s, bit for bit, and pays every stored Gunbird game the same (`gunbird_reward_differences`).
- **Losing a ship never pays:** on random Gunhed games, and on made-up ones with the ship lost while the stage moves, half-way in the mini-boss, at its end and after it, nothing is paid on covered ground (`pay_on_covered_ground`).
- The reward worked out step by step in training equals the same rule over the whole stored game.
- Gunhed's entry reads what the harness's own config reads, on real games.
- **What the agent sees:** ship, enemy bullets and own shots can be told apart in the small, squeezed picture. If not, the plan comes back to Zoey before any training.
- The 20M stop fires on a planted random agent and lets a planted good one go on.
- The runs train, pause, die and go on in the smoke.

**On the PC, about 15 minutes:** the pair's speed and memory, and a kill and restart on the card. The emulator core is known to work on Windows. That the PC has the game's file is still to be checked.

### Before it can start

```mermaid
flowchart LR
    A[Harness: Gunhed's config<br/>merged] --> D[Speed test<br/>on the PC]
    B[This plan: review,<br/>Zoey's yes] --> C[Code, checks,<br/>code review]
    C --> D
    P[power-habit<br/>has finished] --> D
    D --> E[Pair to 20M]
    E --> F{Either agent<br/>at 3,500?}
    F -->|yes| G[to 40M, read-out]
    F -->|no| H[Stop, read-out]
```

### Left out

- **The paired tests with a stronger shot.** Writing the level into Gunhed's memory doesn't change the shot by itself.
- A cure for hiding at the mini-boss, a pay for beating it, a longer look ahead, a start later in the game: each would be a change to the setup, and the question is whether the setup works unchanged.
- A comparison with Gunbird in numbers: the two games' distances don't mean the same.

## Budget

| | 4 frames | 2 frames |
|---|---|---|
| Speed of a pair in the color runs | 1,800 decisions/s | 1,750 decisions/s |
| To 20M / 40M frames | 1.55 h / 3.1 h | 3.2 h / 6.4 h |
| Speed test on the PC | 15 min | 15 min |

- **The budget of 600 minutes** is the longer case with half as much again. With 4 frames, 300 is enough.
- **The speed is Gunbird's.** Gunhed's emulator was 3% slower on the Mac. The speed test settles it.
- **Test games on the Mac:** six sets of 100. A Gunhed game can last much longer than a Gunbird one (4.9 minutes for the still ship), so I can't give a reliable time before the first set. Agents bad enough for the 20M stop play short games, so that check still comes early.
- **The card is needed:** training on the processor would take weeks.
- **Downloads:** none. **Disk:** under 1 GB on the PC and on the Mac.
- **No reproduction run:** it would be a new sample at the full price. The checks are reproduced on the Mac, in minutes.
