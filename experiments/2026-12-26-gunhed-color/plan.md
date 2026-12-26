---
id: 2026-12-26-gunhed-color
title: gunhed-color - does the Gunbird color setup, unchanged but for one reward rule, learn a second shooter from scratch?
claims: []
assumptions: []
status: approved
gpu: yes
budget_wall_min: 600
budget_downloads_mb: 0
ci_smoke: true
uses_lib: [gthrl, gthrun]
approved: Zoey 2026-12-26
---

# gunhed-color - does the Gunbird color setup, unchanged but for one reward rule, learn a second shooter from scratch?

**In short**

- **Question:** everything so far was tuned on one game, Gunbird. Do the same settings, with one reward rule changed, also teach an agent Gunhed, a PC Engine shooter?
- **What trains:** two new agents (seeds 1 and 2), one pair, to 40M game frames. They decide every 4 frames, as you picked on 2026-12-26: about 3.1 hours on your PC. It starts after `power-habit`.
- **The changed rule:** distance and scoring pay only from the furthest point reached in this game on. In Gunhed a lost ship usually goes back to the start of its section, and today's reward would pay that stretch again. Gunbird never sets a ship back, so nothing changes there.
- **What is read:** how far into the game the agents get (past the first mini-boss, at Area 1's boss, past it), and from the training curves whether they learn at all.
- **Three possible answers at 40M frames:** they get past the first mini-boss; they learn, but don't get past it; they don't learn.
- **What I expect:** about 75% that both agents learn, about 10% that both get past the mini-boss often enough.
- **What it can't say:** whether Gunhed is learned better or worse than Gunbird, or whether any setting is a good one. Two agents give a lead, not a finding.
- **To decide:** is the plan all right? Nothing trains before your yes.

## Hypothesis

**I expect both agents to learn, and to get stuck at the first mini-boss.**

- **For it:** the reward's parts mean the same in both games. In Gunbird the same setup cut the ships lost a minute from about 3.0 (random play) to between 1.55 and 1.73 at 40M frames, in all four color agents.
- **Against getting past the mini-boss:** it stops the stage until it is beaten, and no Gunbird color agent had passed its first boss by 40M frames either.
- **A trap of its own:** at the mini-boss, hiding is safe. Once the paid scoring steps are used up, staying costs nothing, while a lost ship costs 1 and an unpaid way back. One player that only sat at the bottom and fired stayed there for 80 minutes, until the game was cut off. Training can settle there.

No paper's claim is under test.

## Premises

- P1: One setup can learn many games and still not all: DQN reached 75% of a human tester's score in 29 of 49 games with the same settings [[mnih2015human#C1]] (prior: another algorithm and older games, so it says only that a second game isn't a given)
- P2: PPO, our algorithm, scored 0 in one Atari game after 40M frames [[schulman2017proximal#C14]] (prior: other settings than ours)
- P3: Few runs mislead: even two groups of 5 runs with one setting can differ significantly [[henderson2018matters#C6]] (prior: so two agents give a lead only)
- P4: Being set back can be worth it to a program when a lost life costs its objective little [[murphy2013lexicographic#C12]] (prior: a planner on NES games; ours is a learned policy, and a lost ship costs it 1)
- P5: With a reward that only stands in for the goal, more training can make the real result worse [[pan2022effects#C2]] (prior: so the main mark is on how far a game gets; the return only says whether anything is learned)
- P6: A discount drops most of what happens more than about 1/(1 - discount) steps later [[schulman2016generalized#C6]] (prior: about 67 s here)
- P7: Gunhed's memory says where the stage is, and that place goes back only when the game sets the ship back, by a few steps where a section starts, and in Area 9 (prior: measured and reviewed in the harness)
- P8: A lost ship goes back to its section's start, unless `respawns` in the memory is above 0: an item adds one, and each lost ship uses one up and comes back in place (prior: mapped in the harness; none of the 213 spare ships lost in 100 random games had one)
- P9: Gunhed runs as fast as Gunbird, 659 against 678 decisions a second on one core (prior: measured on the Mac, not yet on the PC)
- P10: Holding the shot and never moving gets 7,297 frames of new ground in Gunhed (prior: 100 games on the Mac, the best of the 36 button choices, each held for 10 whole games)
- P11: In Gunbird random play has a mean distance of 1,541 at 4 frames and 1,504 at 2, and loses 3.0 ships a minute at both; the color agents have 1,812 to 2,217 and 1.55 to 2.07 (prior: 100 games of each on the Mac)
- P12: The gain over random play in Gunbird says roughly how large one in Gunhed would be (prior: a guess, and the 20M stop's odds rest on it, in two translations)

## Success criteria

No claim is tested, so there are no verdict lines. The marks are fixed now, before any agent has trained. They advise; Zoey decides.

### How far into the game?

**The main reading:** of 100 test games per agent (seeds 1000 to 1099), how many get past the first mini-boss, how many stand at Area 1's boss, and how many get past it.

**The mark at 40M frames: at least 10 of 100 games past the first mini-boss, in both agents.** Players that learn nothing don't get there:

| Player, 100 games | At the mini-boss | Past it | Return | Score | New ground | Ships lost a minute |
|---|---|---|---|---|---|---|
| Random, a decision every 4 frames | 5 | 0 | 21.3 | 11,110 | 2,452 | 2.35 |
| Random, every 2 frames | 8 | 1 | 28.7 | 15,916 | 3,047 | 1.88 |
| Never moves, holds the shot ("the still ship") | 74 | 0 | 79.9 | 80,560 | 7,297 | 1.00 |

- Return is the reward of a whole game. New ground is how many frames the stage scrolled onto places not reached before in that game.
- If an agent truly gets past in 1% of games, both reach the mark in under 0.1% of tries; at 10% in 30%, at 15% in 89%.

### Do they learn at all?

**Read from the training's curves:** return, score, new ground, ships lost a minute and the critic. Random play and the still ship are lines in the first four. The critic has none, since neither player has one.

**The mark at 40M frames: a mean return of at least 28 with a decision every 4 frames, or 37 with every 2, in both agents,** over the training games that ended in about the last 2M frames. That is random play's return and three times what luck does to 100 games, a little more at 2 frames. The other curves have no mark. They show whether the return means what it should.

- **The still ship is far over this mark.** So "learns" can mean that an agent has found out that holding the shot pays. An agent whose curves stop near the still ship's lines is said to do no better than that.
- **If no training game of an agent ended in that time,** as when all of them hide, whether it learns counts as unknown. The read-out says so and names the last games that did end. Getting past the mini-boss is read without the return.
- **Ships lost a minute misleads alone:** a ship that hides loses very few.
- **A small gain is missed.** If agents trained alike differ by 0 to 20% of their mean (a guess), both reach the mark in 2 to 13% of tries with a return 1.2 times random play's, in 52 to 98% with 1.5 times, and in at least 90% with twice. Random play's twins do so in under 0.1%.

### At 20M frames: stop or go on

**The pair stops only if it is no better than random play: neither agent's mean new ground in the 100 test games reaches 3,000 with a decision every 4 frames, or 3,600 with every 2.** If the test games aren't there, nothing is stopped. At 10M frames nothing is decided.

| Stopped at 20M, if the pair is truly like this | 4 frames | 2 frames |
|---|---|---|
| Random play | 73 to 100% | 65 to 98% |
| As much better as the Gunbird agents were, by distance | 3 to 14% | 0 to 7% |
| The same, by ships lost | at most 2% | at most 1% |

By distance: as many times random play's as in Gunbird. By ships lost: as many fewer a minute, put through a rough model of Gunhed's set-backs. Nobody knows which is right.

### At 40M frames

| Reading | Mark | What I would propose |
|---|---|---|
| **Gets past the mini-boss** | Both agents past it in at least 10 of 100 games | Use Gunhed as the second game: a change counts only if it holds in both |
| **Unknown** | Not both past it, and no return for an agent | Look at its games first: it probably hides |
| **Learns, but doesn't get past it** | Both agents reach the return above | The setup carries over. Look at what stops it at the mini-boss |
| **Doesn't learn** | Neither agent reaches either mark | Look for the reason, in the reward first. It isn't proof that the setup can't learn Gunhed |
| **Mixed** | The two agents differ | Two more seeds before anything is concluded. They aren't in the budget |

- The first reading that fits counts, from the top.
- **An addition to any reading: "reaches the mini-boss and hides".** It is said when an agent gets there in at least 50 of 100 games, past it in fewer than 10, and either at least 10 games are cut off at 10 minutes or it spends over a third of its play there. The still ship spends 7% there. I would then propose a small change that ends such waiting, in a plan of its own.

### Tolerances

Nothing is reproduced by a second training. What can be run again are the checks, which are exact.

- tolerance gunbird_reward_differences: 0
- tolerance pay_on_covered_ground: 0

## Method

### What stays, and what differs

- **Unchanged but for the reward rule below:** network, picture size (160x112, color), learning rate line, randomness bonus, discount, 16 games a run, sticky buttons, and the weight of every part of the reward. The code is `power-habit`'s, with the settings of its controls.
- **If `power-habit` finds a better way to pay for scoring by then,** this plan doesn't take it over by itself. Scoring steps keep today's flat 0.1 unless Zoey decides otherwise before the start.

| | Gunbird | Gunhed |
|---|---|---|
| Where the numbers in memory are | Its entry in the shared code | Its own entry, not a copy of the code |
| The stage moved | Any scroll word changed | The place in the stage passed the furthest one so far |
| A boss is up | A byte for bosses only | A fight that stops the stage, mini-bosses too. The logs tell the two apart by their place |
| A lost ship | Goes on where it was | Back to the section's start, or in place with an item |
| The same picture | Always pays the same | Pays the first time, and nothing when the ship was set back. The agent can't see which it is |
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
| Made-up game, one ship lost near the end of the mini-boss, the next try the same | +56.6 | +3.4 | 0 |
| 74 real games of the still ship: all pay after the first ship lost at the mini-boss | 66.2 (24 to 197) | 1.5 (0 to 5.3) | 1.3 (0 to 4.5) |
| Zoey's two long recordings, no ship lost: distance pay | 156.4 and 143.3 | 155.8 and 142.9 | 155.8 and 142.9 |
| The same: scoring pay | 31.1 and 39.4 | the same | the same |

- **The 9.8 is what replayed ground pays, not what dying gains.** A living ship would have earned something in that time too.
- **Nothing is paid twice, but a better try is paid for what it adds.** If the first ship scored 4 times at the mini-boss and the second 46 times, the second is paid for 42. That can be more than the 1 a lost ship costs. A ship that lived could have earned the same. A stop never pays more than its best try scored, and never more than 100 steps.
- **Gunbird's 0 is no surprise:** it never sets a ship back, so the rule can't come into play. The 0 shows that the new code still pays as before.
- **The rule suits any game that sets a ship back and has its place in memory.** Area 9's loops are the known exception.
- **A ship that comes back in place** changes nothing: the place doesn't go back, so the stop simply goes on, as in Gunbird. Checked on a made-up game too.
- **What is left:** enemies that were on screen at the furthest point can be shot a second time just past it. In the random games, scoring in the 5 seconds after that point was as frequent as elsewhere (0.072 against 0.074 a step), so no sign of a gain.

### What stays unpaid

- **The way back.** After a lost ship, up to 106 seconds of replay pay nothing, and after the first mini-boss it has to be beaten again too (16 and 27 seconds in two games). The agent looks about 67 seconds ahead, so it can hardly tell that surviving the replay leads to pay. What still teaches it to survive there is the -1 for a ship and the -5 for the game over.
- **It can't see whether ground is new.** The same picture pays or doesn't, so its estimate of what is to come must average the two. This and the way back are the likeliest reasons for a poor result that come from the rule and not from the setup. The estimate's error is shown for new and for covered ground apart.
- **Beating the mini-boss.** Only the ground behind it pays, and at most 100 scoring steps during the fight. After those, waiting and fighting pay the same: nothing. That is the trap of hiding.
- **How Area 1's boss ends.** It leaves by itself after 92 seconds, and a clear then pays the same 10 as a kill.
- Weapons, their level, bombs, spare ships, and how many points a scoring step brings.
- **Area 9:** its stage runs in loops, so new ground pays too little there, and its end pays nothing. That can wait: no agent will get near it.
- A few steps where a section starts, 0.3 to 0.7 reward over a long game.

### What is measured

- **100 normal games** per agent at 10M, 20M and 40M frames, on the Mac beside the training.
  - **A test game ends after 36,000 frames, 10 minutes.** Otherwise one agent hiding at the mini-boss could keep the Mac busy for days. How many games were cut is shown. Training games keep the limit of 288,000.
- **Every graph of the `power-habit` page stays:** shot level, power-ups taken, ships lost, distance, bombs, critic, randomness, pay by part. Shot level goes from 0 to 6 here, and "before the boss" means before the first mini-boss. Some power-ups are picked up before they ever show, so the share taken is rough.
- **New graphs:** games past the first mini-boss, at Area 1's boss and past it, return, new ground (the farthest point of a game) with the mean place of the lost ships beside it, weapon number and level, distance paid and not paid, ships that came back in place, the critic's error on new and on covered ground.
- **Hiding is watched from the start:** the share of play spent at a mini-boss, in training and in the test games, and the games cut off at the limit. **An alarm comes when an agent spends over a third of its training play there, over the last 2M frames.** Nothing stops for it: Zoey decides.
- **Random play and the still ship are lines** in the graphs of return, score, new ground and ships lost a minute.
- **Videos** of the median game of each agent at 20M and 40M frames, for Zoey's chat only.

### Checks before any training

Each can fail, and each is tried with a planted fault.

- **Gunbird is untouched:** the new code gives the controls' settings the same rewards, weights and curves as `power-habit`'s, bit for bit, and pays every stored Gunbird game the same (`gunbird_reward_differences`).
- **Nothing pays twice:** on random Gunhed games, on real games with ships lost at the mini-boss, and on made-up ones with the ship lost while the stage moves, half-way in the mini-boss, at its end and after it, nothing is paid on covered ground (`pay_on_covered_ground`), and a stop never pays more than its best try scored, or more than 100 steps.
- The reward worked out step by step in training equals the same rule over the whole stored game.
- Gunhed's entry reads what the harness's own config reads, on real games.
- **What the agent sees:** ship, enemy bullets and own shots can be told apart in the small, squeezed picture. If not, the plan comes back to Zoey before any training.
- The 20M stop fires on a planted random agent and lets a planted good one go on.
- Every reading on both sides of its marks. The still ship reads "learns, but doesn't get past it".
- The runs train, pause, die and go on in the smoke.

**On the PC, about 15 minutes:** the pair's speed and memory, and a kill and restart on the card. The emulator core is known to work on Windows, and the PC has the game's file, with the right SHA-1 (checked on 2026-12-26).

### Before it can start

```mermaid
flowchart LR
    A[Harness: Gunhed's config<br/>merged] --> D[Speed test<br/>on the PC]
    B[This plan: review,<br/>Zoey's yes] --> C[Code, checks,<br/>code review]
    C --> D
    P[power-habit<br/>has finished] --> D
    D --> E[Pair to 20M]
    E --> F{Either agent better<br/>than random play?}
    F -->|yes| G[to 40M, read-out]
    F -->|no| H[Stop, read-out]
```

### Kept as a tool

**Playing without looking** is no part of the default run, and no mark reads it. The stored agent plays again with its own button presses, shuffled or from another of its games, 300 games each. Only an agent that gets at least 500 frames of new ground further with the real pictures shows that it looks. It is run on the stored agents only if the curves stop near the still ship's 7,297 and Zoey wants to know why. It needs no training: `--stage games --without-looking 40M`.

### Left out

- **The paired tests with a stronger shot.** Writing the level into Gunhed's memory doesn't change the shot by itself.
- A cure for hiding at the mini-boss (watched, with an alarm), a pay for beating it, a longer look ahead, a start later in the game: each would be another change to the setup, and the question is whether the setup works as it is.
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
