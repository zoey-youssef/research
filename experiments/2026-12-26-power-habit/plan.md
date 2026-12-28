---
id: 2026-12-26-power-habit
title: power-habit - which change makes a Gunbird agent pick up power-ups and keep its shot strong?
claims: []
assumptions: []
status: done
gpu: yes
budget_wall_min: 2300
budget_downloads_mb: 0
ci_smoke: true
uses_lib: [gthrl, gthrun]
approved: Zoey 2026-12-26
---

# power-habit - which change makes a Gunbird agent pick up power-ups and keep its shot strong?

**In short**

- **Question:** the colour agents leave many power-ups (P) and mostly fight with a weak shot. Which change to their training makes them keep it strong, without playing worse?
- **Three changes, each tried alone,** by two new agents from scratch:
  1. **levels:** in training, half of the new ships start with a stronger shot, so the agent gets to know it.
  2. **points:** scoring pays by how many points it was, not a fixed bit per scoring step.
  3. **free-critic:** the part of the network that predicts reward may correct itself faster.
- **Compared with** the two colour agents of the frame rate you pick. They are trained already, so nothing is trained twice.
- **Length:** 40M game frames per agent. A change that shows nothing at 20M frames is stopped there. The one that passes at 40M goes on to 80M.
- **Time on your PC:** at most 9.3 hours with 4 frames, 19 hours with 2, to the end of all three. The stretch to 80M adds 3.1 or 6.4 hours.
- **What a pass means:** a lead, not a finding. With two agents each, luck alone brings a false pass in about 5 to 10% of tries, a false "promising" in about one of three, and a real but modest gain is easily missed.
- **Approved in two steps, both on 2026-12-26:** Zoey approved this plan first, and then the marks for 40M frames as they stand below, with the fixed bars and "promising". The answer to the second: "Those pass marks seem ok, I think that we shouldn't overindex on the results due to the quirks of gunbird".
- **It says something about Gunbird only.** One known quirk: a strong shot makes the first boss harder. Every read-out says so.
- **To decide:** is the plan all right, and 2 or 4 frames? Nothing trains before that.

## Hypothesis

**I expect `levels` to help most, `points` a little, and `free-critic` hardly.** I'd give `levels` about 40% to pass, `points` 20%, `free-critic` 10%.

- **The strong shot is worth more than the agent knows.** With a level-2 shot from a game's first step, one control earned 1.04 more reward and the other 0.11, but their own prediction hardly moved (+0.03 for the first, slightly down for the second). They have hardly met a strong shot, so they can't value it.
- **A strong shot is also harder to live with.** The experiment `strong-shot`, reviewed once, put a strong or a weak shot on the first ship at the boss. That ship lived 10 and 9 s with the strong one, against 28 and 34 s with the weak one (seeds 1 and 2 with 4 frames, at 80M frames).
  - **Why:** the boss moves on to its harder forms sooner, and its bullets are faster from level 2 on. Together the two explain nearly all of it. Before the boss, bullets are faster only at level 3.
  - So an agent that leaves a P may be partly right, where level 3 or the boss is near. `levels` gives practice with a strong shot there.
  - **Practice may not be the whole answer.** Too little of it fits seed 2 only. Seed 1 mostly reaches the boss at level 1 or 2 already, and still does badly there.
  - **Not shown either way:** whether the ship's unfamiliar look matters, whether the sudden change does, and whether power-ups are worth taking at all.
- **Points alone pay little:** about 0.2 more reward for a strong shot than today's rule.
- **The critic's limit** was lifted once before, for 20M frames. After a lost ship, those agents took more of the power-ups it left in all three runs. Of the other power-ups counted there, only one run of three took more. All three fought with a weaker shot at the boss.

No paper's claim is under test, and the knowledge base has none on whether random starting strength helps a critic.

## Premises

- P1: The two 4-frame controls differ widely with the same settings: they took 68% and 17% of the power-ups before the boss at 80M frames (prior: measured on their 100 stored test games each)
- P2: Few runs mislead: even two groups of 5 runs with one setting can differ significantly [[henderson2018matters#C6]] (prior: so two agents a change give a lead only)
- P3: With 3 runs, the usual intervals are too narrow [[agarwal2021deep#C6]] (prior: so this plan gives every run's own number and no interval over runs)
- P4: Starting from other states than the game's beginning gave nothing on one hard game when the starts weren't moved step by step [[salimans2018learning#C5]] (prior: those starts were places along a demonstration; ours is the normal start with another shot, so it speaks only weakly against `levels`)
- P5: Clipping the critic's error hurt at every threshold tried on simulated robots [[andrychowicz2021matters#C16]] (prior: no pictures there, and our own test of it was inconclusive)
- P6: Paying the real size of rewards changes what an agent does [[vanhasselt2016magnitude#C11]] (prior: another algorithm; `points` pays the logarithm, with a limit)
- P7: With a reward that only stands in for the goal, more training can make the real result worse [[pan2022effects#C2]] (prior: so survival and distance are judged beside the shot)
- P8: A discount drops most of what happens more than about 1/(1 - discount) steps later [[schulman2016generalized#C6]] (prior: about 67 s here, so a P taken early in stage 1 is mostly judged by the reward before the boss)
- P9: A new ship starts with shot level 0, a P adds 1, and level 3 falls back to 2 after 900 frames of firing (prior: read from the game's memory and checked in the harness)
- P10: Loading a saved state by itself changes how some games end, 29 of 100 (prior: measured; so in the paired tests both sides load one)

## Success criteria

No claim is tested, so there are no verdict lines. The marks are fixed now, knowing the controls' numbers below but nothing of any new agent. They advise; Zoey decides.

**The main measure is the mean shot level before the boss,** 0 to 3, over the time a ship is in play. The share of power-ups taken stands beside it. It alone is shaky, because how many appear depends on how the agent plays: 296 for one control and 166 for the other at 40M frames.

**Every comparison is at the same frames,** on 100 normal test games per agent, on the same 100 seeds.

### At 20M frames: stop or go on

A change is **stopped** if one of these holds:

- **No sign of it:** neither of its two agents has a higher mean shot level than the better control has at 20M frames.
- **Playing badly:** both of its agents have a mean distance under 1,750 (random play: 1,532).

A change without any effect is stopped here about half of the time. A useful one that needs longer can be stopped too: that is the price of the hours saved. If the test games aren't there, nothing is stopped.

### At 40M frames: did it work?

| Reading | Mark | What I would propose |
|---|---|---|
| **Pass** | Both agents have a mean shot level at least 0.3 above the better control's **and at least 1.18**, and both take a larger share of the power-ups before the boss. **And** they don't play worse (below), **and the average of their two mean distances is at least 2,021** | On to 80M frames, and then two more seeds of it and of the control |
| **Promising** | Both agents have a higher mean shot level than the better control and they don't play worse (below), but it isn't a pass | Two more seeds of it, rather than stopping. They aren't in the budget below |
| **Stronger, but worse play** | The shot marks hold, the play marks don't | Stop. The paired tests say what the strong shot costs |
| **No pass** | Anything else | Stop. It isn't evidence that the change does nothing |

**Not worse** means both of these:

- the two agents' mean of ships lost a minute in stage 1 is at most 10% above the controls' mean;
- the average of their two mean distances isn't below the lower control's.

**1.18 and 2,021 are what the 4-frame controls ask of a pass.** They hold at both frame rates, because the 2-frame controls keep a weaker shot and get less far, and would ask for much less. Neither 2-frame control reaches 2,021, so with 2 frames a pass also means playing better than both. "Promising" doesn't ask for that.

**If more than one passes,** the one with the higher mean shot level goes on first. Putting changes together is a later question.

### What a pass can't say

- **Luck:** a change that does nothing still has both its agents above both controls in 1 of 6 tries. With three such changes, at least one does so in 34%. The 0.3 makes that rarer: a false pass comes in about 5 to 10% over the three changes.
- **A real gain is easily missed.** These are rough odds for the shot level alone. They come from a simulation in which agents trained alike spread by a standard deviation of 0.25 to 0.35 levels, which is an assumption:

  | The change really adds | It meets the shot level's mark with 4 frames | With 2 frames |
  |---|---|---|
  | 0.5 levels | under 20% | about 1% |
  | 0.75 levels | 50 to 60% | about 10% |
  | 1 level | 80 to 92% | 39 to 46% |
  | 1.25 levels | over 95% | 72 to 86% |

  With 2 frames it is harder because the controls start lower, at 0.22 and 0.37, and the 1.18 stays. The distance of 2,021 makes a pass rarer still there.
- **"Promising" is easily luck.** By the shot level alone, at least one of three changes that do nothing reads so in about one of three tries. That is why it only asks for more seeds.
- So a pass allows more training and more seeds. **It isn't a finding.**
- **The boss:** the main measure ends before it. A pass can come with a weak shot at the boss, so the shot level there stands beside the main measure in every read-out. Control 1 falls from 0.88 before the boss to 0.44 at it.

### Tolerances

Nothing is reproduced by a second training. What can be run again are the checks, which are exact.

- tolerance control_differences: 0
- tolerance points_term_differences: 0

## Method

### The arms

| | Control | levels | points | free-critic |
|---|---|---|---|---|
| Start of a new ship, in training only | Level 0 | **Half: level 1, 2 or 3, equally likely.** Half: level 0 | Level 0 | Level 0 |
| Pay for scoring | 0.1 per scoring step | The same | **0.1 x log2(1 + points/400), at most 0.5 a step** | The same |
| Limit on the critic's change per update | On | On | On | **Off** |
| Seeds | 1 and 2 | 1 and 2 | 1 and 2 | 1 and 2 |

- **Everything else is the control's:** network, pictures, frame rate, learning rate line to 80M frames, randomness bonus, rest of the reward. The code is a copy of the colour runs' code.
- **levels:** counts for the ship a game begins with and for every new ship after a loss, in every stage. The level is written into the game on the ship's first moment in play. Level 3 gets its normal 900 frames. A given level isn't counted as a pickup. Every new ship of this arm, given a level or not, goes through a saved state once, which can drop one frame's repeated button.
- **points:** the term `log` of 2026-12-26-points-pay, unchanged, with 400 frozen. As now, at most 10 reward while the stage stands still.
- **Test games are always normal,** for every arm.

### What each arm still doesn't pay for

| Arm | Not paid |
|---|---|
| levels | Nothing new is paid: picking up a P and a strong shot earn only what follows from them. **It also works a little against picking up:** half of the ships are strong for nothing, so a P adds less and a lost ship costs less |
| points | Same, except that more points pay more. **I don't expect it to pay for a strong shot at the boss:** waiting until the boss leaves pays the same 10 as killing it, and carries less risk |
| free-critic | Nothing new is paid. It only learns the worth of things faster |

### Order

```mermaid
flowchart LR
    A[Review, speed test,<br/>Zoey's yes and 2 or 4] --> B[levels<br/>to 20M]
    B --> C{Sign?}
    C -->|yes| D[to 40M]
    C -->|no| E[next change]
    D --> E
    E --> F[points, then free-critic,<br/>the same way]
    F --> G{Passed at 40M?}
    G -->|yes| H[to 80M]
    G -->|no| I[Read-out]
    H --> I
```

- **One pair at a time,** the likeliest first: `levels`, `points`, `free-critic`.
- **The 20M check runs by itself.** The Mac plays the games and tells the PC to stop a pair. Training goes on meanwhile, so a stop comes some 20 to 40 minutes after 20M frames.
- **If one of a pair's runs stops for a fault before 20M frames,** the pair can't be read and the other run would train on to 40M. The alarm says so at once. Then the run is started again, or the pair is ended by hand.
- **Before the first pair starts,** the controls' games at 20M and 40M are played on the Mac (`--stage games` by hand), and the start waits until all four sets are there. Otherwise they would delay the first stop.
- **At 40M a pair stops** and the next begins. Zoey says what goes on to 80M.

### What is measured

- **100 normal games** per agent at 20M and 40M frames, and at 80M if it goes there. The controls' games at 20M and 40M are played again with the same recording.
  - Shot level before the boss, at its entrance, at the boss (beside the main measure) and through stage 1; share of power-ups taken, also those a lost ship leaves.
  - Ships lost a minute, distance, games past stage 1, bombs.
- **Per ship:** its shot level over time, how it got it (picked up, or given in training), and seconds until it was lost, before and at the boss.
  - The boss's form and health are recorded as far as research-exp-strong-shot finds them readable. An earlier search found no number for the boss's health.
- **Networks kept beside those,** at 5, 10, 15, 25, 30 and 35M frames, about 10 MB each. Added on 2026-12-26 after the approval, because what happens in between can't be recovered later. They have no mark, play no test games here, stop nothing and change nothing in the training.
- **Paired tests** for every arm and both controls at 20M and 40M frames: the same 100 seeds with level 2 and with level 0 from the first step.
  - Compared: the discounted reward that really came, what the critic predicted, and seconds to the first lost ship.
  - **For `levels` this is the test of its reason:** the prediction should come nearer to the reward, and the strong ship should live longer than the controls' does.
- **Bombs,** from the same games: how often the button is pressed when a bomb can go off, in the 2 seconds after one went off, and with none left; and how long a new ship keeps its first one. At 40M the controls press it on 24% and 15% of the decisions on which a bomb can go off with 4 frames, 56% and 41% with 2, and on about half with none left.
- **In training:** all that the colour runs log, and for `levels` the given and the picked-up levels apart, also by the level a ship began with.
- Paired tests and per-ship numbers explain. They don't decide anything here.

### The controls so far

**4 frames**

100 games each, played for this plan on 2026-12-26.

| | 20M, seed 1 | 20M, seed 2 | 40M, seed 1 | 40M, seed 2 |
|---|---|---|---|---|
| **Mean shot level before the boss** | 0.87 | 0.43 | 0.88 | 0.36 |
| Shot level at the boss's entrance | 1.00 | 0.59 | 0.74 | 0.68 |
| Shot level at the boss | 0.70 | 0.36 | 0.44 | 0.50 |
| Power-ups taken before the boss | 205 of 276 (74%) | 70 of 136 (51%) | 205 of 296 (69%) | 97 of 166 (58%) |
| Ships lost a minute in stage 1 | 2.02 | 1.90 | 1.66 | 1.55 |
| Mean distance | 2,037 | 2,040 | 2,021 | 2,217 |
| Games past stage 1 | 0 | 0 | 0 | 0 |

With 4 frames, a pass at 40M frames therefore needs a mean shot level of at least 1.18 in both agents, over 69% of the power-ups taken, at most 1.77 ships lost a minute in stage 1, and a mean distance of at least 2,021.

**2 frames**

| | 20M, seed 1 | 20M, seed 2 | 40M, seed 1 | 40M, seed 2 |
|---|---|---|---|---|
| **Mean shot level before the boss** | 0.04 | 0.32 | 0.22 | 0.37 |
| Shot level at the boss's entrance | 0.29 | 0.74 | 0.56 | 0.75 |
| Shot level at the boss | 0.19 | 0.62 | 0.38 | 0.50 |
| Power-ups taken before the boss | 16 of 137 (12%) | 95 of 169 (56%) | 60 of 162 (37%) | 68 of 145 (47%) |
| Ships lost a minute in stage 1 | 1.80 | 2.07 | 1.73 | 1.62 |
| Mean distance | 2,142 | 1,986 | 2,019 | 1,812 |
| Games past stage 1 | 0 | 0 | 0 | 0 |

Measured against these alone, a pass at 40M frames needs a mean shot level of at least 0.67 in both agents, over 47% of the power-ups taken, at most 1.84 ships lost a minute in stage 1, and a mean distance of at least 1,812.

### Checks before any training

Each can fail, and each is tried with a planted fault.

- The control's settings in this code give the same numbers as the colour code: same rewards, weights and curves, bit for bit.
- `levels` changes the level only in training, for half of the ships, also after a pause and restart; and nothing but the level.
- The `points` pay equals the reviewed offline one on stored games.
- The 20M rule stops a planted bad arm and lets a good one go on, and a stop reaches the trainer.
- Every arm trains, pauses, dies, and goes on in the smoke.

**On the PC, under 15 minutes:** each arm's pair at the picked frame rate, for speed, memory and a kill and restart on the card. The network is the colour runs' own, so I expect their 2.8 GB of card memory per agent. New is only the writing of the level, whose cost on Windows isn't known.

### Changed from the outline I was given

- **levels goes first.** It is the only change aimed at what the paired tests showed: the agent doesn't know what a strong shot is worth.
- **Shot level, not the share taken, is the main measure,** for the reason above.
- **The paired tests come at 20M and 40M for all,** not only at the end.

### Left out

- **Paying a kill more than waiting the boss out.** It would pay for a strong shot at the boss most directly. That is Zoey's open question, so it isn't added.
- Paying for pickups (Zoey: no), a longer look ahead, and two changes at once.

### Deviations

- **levels4 goes on after its stop** (approved by Zoey on 2026-12-26, after the 20M reading). The 20M mark stopped both agents: mean shot levels of 0.41 and 0.36 against the better control's 0.87. They were saved at 27.8M frames and went on from there to 40M on 2026-12-27, after gunhed-color's training. They read "no pass" there (results.md).
  - **Why:** half of their ships start with a stronger shot, so they have more to learn, and a check at 20M is harsh on that. Against it: their gap to the controls in ships lost had grown until 24M frames.
  - **How it was read:** at 40M frames against the controls at 40M, by the same marks. Because it continues after an agreed stop, a good result would have meant a repeat with new agents, not a pass.
- **Test games in between, after the results:** 100 normal ones each of levels4's networks at 25M, 27.8M, 30M and 35M frames, to see when its shot got stronger. They were asked for after the training log showed a jump at the restart, and 27.8M and 30M were played first. All eight sets are reported, and no mark reads them.

## Budget

| | 4 frames | 2 frames |
|---|---|---|
| Speed of a pair, measured in the colour runs | 1,800 decisions/s | 1,750 decisions/s |
| One pair to 20M / 40M frames | 1.55 h / 3.1 h | 3.2 h / 6.4 h |
| All three to 40M | 9.3 h | 19 h |
| All three stopped at 20M | about 6 h | about 11 h |
| The one that passes, to 80M | 3.1 h | 6.4 h |
| **Most, in all** | **12.4 h** | **25.6 h** |
| Speed test on the PC | 15 min | 15 min |
| Test games on the Mac, beside the training | about 7 h | about 14 h |

- **The budget of 2,300 minutes** covers the longer case with half as much again. With 4 frames, 1,150 is enough.
- **The card is needed:** training on the processor would take weeks.
- **Downloads:** none. **Disk:** under 2 GB on the PC, under 1 GB on the Mac.
- **No reproduction run:** it would be a new sample at the full price.
