---
id: 2026-12-26-gunhed-color
title: gunhed-color - does the Gunbird color setup, unchanged but for one reward rule, learn a second shooter from scratch?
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

# gunhed-color - does the Gunbird color setup, unchanged but for one reward rule, learn a second shooter from scratch?

**In short**

- **Question:** everything so far was tuned on one game, Gunbird. Do the same settings, with one reward rule changed, also teach an agent Gunhed, a PC Engine shooter?
- **What trains:** two new agents (seeds 1 and 2), one pair, to 40M game frames. About 3.1 hours on your PC at a decision every 4 frames, 6.4 at every 2. It starts after `power-habit`, at the frame rate you pick for that.
- **The changed rule:** distance and scoring pay only from the furthest point reached in this game on. In Gunhed a lost ship usually goes back to the start of its section, and today's reward would pay that stretch again. Gunbird never sets a ship back, so nothing changes there.
- **Getting far proves little by itself.** A ship that never moves and only holds the shot gets three times as far as random play. So each agent also plays **without looking**: its own button presses, but not in answer to the picture. Only an agent that gets clearly further with its eyes open has learned to play.
- **Four possible answers at 40M frames:** no better than random play; better than random play, with no sign that it looks; plays by what it sees; gets past the first mini-boss.
- **What I expect:** about 75% that the agents beat random play, about 40% that they play by what they see, about 10% that they get past the mini-boss often enough.
- **What it can't say:** whether Gunhed is learned better or worse than Gunbird, or whether any setting is a good one. Two agents give a lead, not a finding.
- **To decide:** is the plan all right? Nothing trains before your yes.

## Hypothesis

**I expect both agents to become better than random play, and to get stuck at the first mini-boss.**

- **For it:** the reward's parts mean the same in both games. In Gunbird the same setup cut the ships lost a minute from about 3.0 (random play) to between 1.55 and 1.73 at 40M frames, in all four color agents.
- **How much better isn't clear.** Two ways to carry Gunbird's gain over give two answers (new ground at 40M frames, "What the Gunbird agents' gain would be here"). By distance it is small, by ships lost it is large. My 75% lies between them.
- **Against getting past the mini-boss:** it stops the stage until it is beaten. The still ship reaches it in 74 of 100 games and never gets past. No Gunbird color agent had passed its first boss by 40M frames either.
- **A trap of its own:** at the mini-boss, hiding is safe. Once the paid scoring steps are used up, staying costs nothing, while a lost ship costs 1 and an unpaid way back. One player that only sat at the bottom and fired stayed there for 80 minutes, until the game was cut off. Training can settle there.

No paper's claim is under test.

## Premises

- P1: One setup can learn many games and still not all: DQN reached 75% of a human tester's score in 29 of 49 games with the same settings [[mnih2015human#C1]] (prior: another algorithm and older games, so it says only that a second game isn't a given)
- P2: PPO, our algorithm, scored 0 in one Atari game after 40M frames [[schulman2017proximal#C14]] (prior: other settings than ours)
- P3: Few runs mislead: even two groups of 5 runs with one setting can differ significantly [[henderson2018matters#C6]] (prior: so two agents give a lead only)
- P4: Being set back can be worth it to a program when a lost life costs its objective little [[murphy2013lexicographic#C12]] (prior: a planner on NES games; ours is a learned policy, and a lost ship costs it 1)
- P5: With a reward that only stands in for the goal, more training can make the real result worse [[pan2022effects#C2]] (prior: so the marks are on how far a game gets, not on the reward)
- P6: A discount drops most of what happens more than about 1/(1 - discount) steps later [[schulman2016generalized#C6]] (prior: about 67 s here)
- P7: Gunhed's memory says where the stage is, and that place goes back only when the game sets the ship back, by a few steps where a section starts, and in Area 9 (prior: measured and reviewed in the harness)
- P8: A lost ship goes back to its section's start, unless `respawns` in the memory is above 0: an item adds one, and each lost ship uses one up and comes back in place (prior: mapped in the harness; none of the 213 spare ships lost in 100 random games had one)
- P9: Gunhed runs as fast as Gunbird, 659 against 678 decisions a second on one core (prior: measured on the Mac, not yet on the PC)
- P10: Holding the shot and never moving gets 7,297 frames of new ground in Gunhed (prior: 100 games on the Mac, the best of the 36 button choices held for a whole game)
- P11: In Gunbird random play has a mean distance of 1,541 at 4 frames and 1,504 at 2, and loses 3.0 ships a minute at both; the color agents have 1,812 to 2,217 and 1.55 to 2.07 (prior: 100 games of each on the Mac)
- P12: The gain over random play in Gunbird says roughly how large one in Gunhed would be (prior: a guess, and the odds below rest on it; two ways to translate it are shown because nobody knows which is right)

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
| **Shot held, never moving** ("the still ship") | **7,297** | 1.00 | 74 of 100 | 0 |

- **How it was looked for:** each of the 36 button choices was held for 10 whole games. The best one then played the 100 games above.
- The mini-boss stands at about 7,828 frames of new ground, Area 1's boss at about 15,600.
- **In Gunbird the still ship is no good:** a mean distance of 1,214, against 1,541 for random play and about 2,000 for the agents. So this comes from how Gunhed begins, not from our setup.

### Playing without looking

Each stored agent plays again twice without its eyes, with nothing trained. Both versions keep how it likes to press the buttons.

- **Shuffled:** every decision is drawn by chance, as often as the agent chose it in its own 100 games.
- **Out of place:** the buttons it pressed in another of its own games, in their order, from a random moment on. That is what it would do if it saw that other game's pictures.
- 300 games of each, against the 100 with the real pictures. They need no network, so they are cheap.

**The margin, fixed now: at least 500 frames of new ground further than both versions, in both agents.** An agent that doesn't look passes this in under 1% of tries.

**Where it can't tell:** the mini-boss is a wall at about 7,828. If an agent gets there without looking, as the still ship does, it can only show the 500 by getting past.

### At 10M frames: a look

Nothing is decided. The 100 games, and those without looking, are shown.

### At 20M frames: stop or go on

**The pair stops only if it is no better than random play: neither agent's mean new ground reaches 3,000 with a decision every 4 frames, or 3,600 with every 2.** If the test games aren't there, nothing is stopped.

| Stopped at 20M, if the pair is truly like this | 4 frames | 2 frames |
|---|---|---|
| Random play | 73 to 100% | 65 to 98% |
| As much better as the Gunbird agents were, by distance | 3 to 14% | 0 to 7% |
| The same, by ships lost | at most 2% | at most 1% |

- Agents with a true mean of 3,000 are stopped in 26% of tries at 4 frames and in 68 to 88% at 2. With 3,500 it is 2 to 7% and 32 to 36%.

### At 40M frames: did it learn?

| Reading | Mark, in both agents | What I would propose |
|---|---|---|
| **Gets past the mini-boss** | Past it in at least 10 of 100 games | Use Gunhed as the second game: a change counts only if it holds in both |
| **Plays by what it sees** | At least 3,000 (4 frames) or 3,600 (2 frames), and at least 500 further than without looking, both versions | The setup carries over. Look at what stops it at the mini-boss |
| **Better than random play, no sign that it looks** | At least 3,000 or 3,600, but not the 500 | It may have learned to hold a button. No reason to train longer before the cause is found |
| **No better than random play** | Under 3,000 or 3,600 | Look for the reason, in the reward first. It isn't proof that the setup can't learn Gunhed |
| **Mixed** | The two agents read differently | Two more seeds before anything is concluded. They aren't in the budget |

- The first reading that fits counts, from the top.
- **The still ship stands beside every reading.** An agent under 7,297 is said to be worse than holding the shot, whatever else it does.
- **An addition to any reading: "reaches the mini-boss and hides".** It is said when an agent gets there in at least 50 of 100 games, past it in fewer than 10, and either at least 10 games are cut off at 10 minutes or it spends over a third of its play there. The still ship gets there in 74 games but spends 7% of its play there. I would then propose a small change that ends such waiting, in a plan of its own.

### What the Gunbird agents' gain would be here

| Mean new ground of the two agents | 4 frames | 2 frames |
|---|---|---|
| Random play | 2,452 | 3,047 |
| Gunbird's gain by distance, at 20M | 3,240 and 3,250 | 4,340 and 4,020 |
| The same at 40M | 3,220 and 3,530 | 4,090 and 3,670 |
| Gunbird's gain by ships lost, at 20M | 3,820 and 4,080 | 5,480 and 4,690 |
| The same at 40M | 4,770 and 5,170 | 5,730 and 6,200 |

- **By distance:** as many times random play's distance as in Gunbird. In Gunbird distance is a mean over a game's ships, here it is the furthest point, so this may be too low.
- **By ships lost:** as many fewer ships a minute, put through a rough model in which ships are lost at a steady rate and go back to the section's start.

### Luck, both ways

Rough odds from a simulation. It assumes that agents trained alike differ by 0 to 20% of their mean, which nobody has measured in Gunhed.

| At 40M, both agents over the mark for random play | 4 frames | 2 frames |
|---|---|---|
| Random play | at most 2% | at most 4% |
| Gunbird's gain by distance | 47 to 80% | 37 to 57% |
| Gunbird's gain by ships lost | 94 to 100% | 94 to 100% |

| How much further the agents truly get by looking | Both pass the 500, if they reach 2,450 / 3,500 / 5,000 without looking |
|---|---|
| 0 | under 1% |
| 600 | 32 / 27 / 23% |
| 1,000 | 90 / 77 / 61% |
| 1,500 | 100 / 98 / 91% |

| True share of games past the mini-boss | Both agents have 10 of 100 |
|---|---|
| 1% (random play at best) | under 0.1% |
| 5% | 0.1% |
| 10% | 30% |
| 15% | 89% |

**So a small gain is easily missed, and a false success is rare.**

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

- **100 normal games** per agent at 10M, 20M and 40M frames, on the Mac beside the training, and 600 without looking.
  - **A test game ends after 36,000 frames, 10 minutes.** Otherwise one agent hiding at the mini-boss could keep the Mac busy for days. How many games were cut is shown. Training games keep the limit of 288,000.
- **Every graph of the `power-habit` page stays:** shot level, power-ups taken, ships lost, distance, bombs, critic, randomness, pay by part. Shot level goes from 0 to 6 here, and "before the boss" means before the first mini-boss. Some power-ups are picked up before they ever show, so the share taken is rough.
- **New graphs:** new ground with and without looking, weapon number and level, mini-bosses reached and passed, distance paid and not paid, ships that came back in place, the critic's error on new and on covered ground.
- **Hiding is watched from the start:** the share of play spent at a mini-boss, in training and in the test games, and the games cut off at the limit. **An alarm comes when an agent spends over a third of its training play there, over the last 2M frames.** Nothing stops for it: Zoey decides.
- The still ship's and random play's numbers are drawn into the graphs of new ground.
- **Videos** of the median game of each agent at 20M and 40M frames, for Zoey's chat only.

### Checks before any training

Each can fail, and each is tried with a planted fault.

- **Gunbird is untouched:** the new code gives the controls' settings the same rewards, weights and curves as `power-habit`'s, bit for bit, and pays every stored Gunbird game the same (`gunbird_reward_differences`).
- **Nothing pays twice:** on random Gunhed games, on real games with ships lost at the mini-boss, and on made-up ones with the ship lost while the stage moves, half-way in the mini-boss, at its end and after it, nothing is paid on covered ground (`pay_on_covered_ground`), and a stop never pays more than its best try scored, or more than 100 steps.
- The reward worked out step by step in training equals the same rule over the whole stored game.
- Gunhed's entry reads what the harness's own config reads, on real games.
- **What the agent sees:** ship, enemy bullets and own shots can be told apart in the small, squeezed picture. If not, the plan comes back to Zoey before any training.
- The 20M stop fires on a planted random agent and lets a planted good one go on.
- A made-up player that doesn't look doesn't pass the 500, and one that does look passes. The still ship passes nothing but the mark for random play.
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
    E --> F{Either agent better<br/>than random play?}
    F -->|yes| G[to 40M, read-out]
    F -->|no| H[Stop, read-out]
```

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
- **Test games on the Mac:** six sets of 100. A Gunhed game can last much longer than a Gunbird one (4.9 minutes for the still ship), so I can't give a reliable time before the first set. Agents bad enough for the 20M stop play short games, so that check still comes early. The games without looking need no network: minutes for short games, and at worst about 2 hours for a set that is cut off at 10 minutes each time.
- **The card is needed:** training on the processor would take weeks.
- **Downloads:** none. **Disk:** under 1 GB on the PC and on the Mac.
- **No reproduction run:** it would be a new sample at the full price. The checks are reproduced on the Mac, in minutes.
