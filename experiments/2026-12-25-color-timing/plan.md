---
id: 2026-12-25-color-timing
title: color-timing - in full colour, does a Gunbird agent that decides every 2 frames beat one that decides every 4?
claims: []
assumptions: []
status: approved
gpu: yes
budget_wall_min: 2100
budget_downloads_mb: 0
ci_smoke: true
uses_lib: [gthrl, gthrun]
approved: Zoey 2026-12-25
---

# color-timing - in full colour, does a Gunbird agent that decides every 2 frames beat one that decides every 4?

**In short**

- **Question:** the agents so far saw grey pictures and chose a move every 4 frames (15 times a second). Now they see colour. Is choosing every 2 frames (30 times a second) better?
- **Four new agents,** two that decide every 4 frames and two every 2, each trained for 80M game frames, about 16 days of play. No imitation of recordings first.
- **Both kinds see the same four pictures** (now, and 2, 4 and 6 frames ago) and have the same look ahead in seconds. Only the time between decisions differs.
- **The reward** is the 200M run's without its two boss rules: it pays through the whole game, and a boss that leaves by itself counts as a stage cleared.
- **At 80M frames** you pick which runs go on. They then have no end. Until you pick, the last pair simply goes on, so the PC is never idle. No result stops a run, only faults do.
- **Time:** about 17 hours of your PC to the 80M check, if colour is as fast as grey. That speed isn't measured yet.
- **Approved by Zoey on 2026-12-25,** the training too. It starts once the code review is clean and the smoke and the speed test have passed on the PC.

## Hypothesis

**I expect no clear difference at equal frames, a little more likely 4 than 2** (about 60 to 40).

- **For 2:** dodging late costs ships, and a decision every 2 frames reacts up to 2 frames, or 34 ms, sooner. It can also place the ship more finely.
- **For 4:** an agent that tries things at random gets farther with moves that last longer. Every decision's effect is also easier to tell from luck.
- **At equal hours 2 starts behind:** it needs twice the decisions for the same play.

No paper's claim is under test.

## Premises

- P1: A decision every 4 frames is the usual choice on Atari [[mnih2015human#C4]] (prior: custom, not a finding that 4 is best for a shooter with small fast bullets)
- P2: On simulated robots a decision every 2 frames helped on 2 of 5 tasks [[andrychowicz2021matters#C22]] (prior: no pictures and 1 to 2M steps, so it only shows that the best rate depends on the task)
- P3: Agents that began with a decision every 4 frames and went on with one every frame, with the discount adjusted, beat agents trained from scratch on four Atari games [[vezhnevets2017feudal#C12]] (prior: another algorithm; it is a way out if the 2-frame agents learn too slowly from nothing, and not part of this plan)
- P4: A discount drops most of what happens more than about 1/(1 - discount) steps later [[schulman2016generalized#C6]] (prior: so 0.999 per 4 frames and 0.9995 per 2 both look about 67 s ahead)
- P5: Stacked pictures do about as well as memory over the same history [[hausknecht2015deep#C4]] (prior: our own 2x2 found no gain from an LSTM in 8 of 18 pairs either)
- P6: Two groups of 5 runs with one setting can differ significantly [[henderson2018matters#C6]] (prior: so two seeds an arm give a lead and not a proof)
- P7: An entropy bonus is meant to keep a policy from settling too early [[mnih2016asynchronous#C8]] (prior: stated there without a test)
- P8: Clipping the critic's error hurt at every threshold tried on simulated robots [[andrychowicz2021matters#C16]] (prior: our own test of it was inconclusive, and both arms have the same clipping)
- P9: The solid parts of enemy bullets and of the agent's own shots have nearly the same grey, 177 and 185 of 255 (prior: measured on a few real frames on 2026-12-25; the check before the training measures thousands, see below)
- P10: A new ship blinks 2 frames on and 2 off, so two pictures 2 frames apart always hold one with the ship (prior: measured, and checked again on the agent's own frames before any training)
- P11: Sticky actions strike each frame by itself with a chance of 0.25 (prior: how the harness works, so they are the same per second in both arms)
- P12: Games with the same settings and different seeds differ widely: at 20M steps the first ship reached the boss in 90, 78 and 92 of 100 games for one setting and in 0, 96 and 24 for another (prior: measured in gunbird-gamma)

## Success criteria

No claim is tested, so there are no verdict lines. The marks below are fixed now. They advise; Zoey decides.

### Before any training, on real frames

| | Must hold | If it doesn't |
|---|---|---|
| **The blinking ship** | After a lost ship the new one is in at least one of the network's four pictures at every decision, in all four phases of its blink, in both arms | Fix the picture first |
| **Bullets and shots** | In the agent's frames, the mean colours of enemy bullets and own shots lie farther apart than the two spreads (standard deviations) added, along the line between the means | Fix the picture first |
| **Same game** | The same buttons, frame for frame, played through both arms give the same memory, picture and pay at every shared frame, with sticky actions on | Find the difference first |
| **Speed and memory** | Two runs side by side in colour, each arm: at most 9 GB on the card and 24 GB of RAM. The speed has no mark, but the hours below are worked out again from it before Zoey is asked | Fewer runs at once |

**First result on real frames** (2026-12-25, `--stage look`):

| | Found |
|---|---|
| The blinking ship | 12 new ships, 1,536 decisions over all four phases, from 6 frames after a ship first shows: it was in the network's pictures every time. The 200M run's kind of picture misses it in 359 of the same 1,536 |
| Bullets and own shots, colour | 180 apart, spreads together 30. One kind of bullet (the orange balls) and the ship's main shot, nearly all from stage 1 |
| The same in grey | 84 apart, spreads together 40. **So grey passes this mark too, only less clearly:** in the agent's small picture a shot is mostly thin, dark parts. The check shows that colour is good enough. It doesn't show that grey was the fault |
| The same game | 12 random games, 11,248 comparisons, no difference. A wrong button put in on purpose is noticed |
| The training's own pictures | 6,000 in both arms, each equal to the game's own frame when it is run one frame at a time |

The check fails with fewer than 5 new ships, 100 decisions in a phase, or 100 bullets or shots.

### At 20M frames: is it learning at all?

Every run's mean distance over its 100 games is expected at **1,900 or more** (random play: 1,532). A run below it is looked into for a fault. It isn't stopped.

**This mark will probably ring once for nothing.** At the same number of decisions, 5M, three of the twelve runs of our 2x2 were just under it (1,848, 1,891 and 1,895), with nothing wrong in them. Under 1,750, lower than any of the twelve, a fault is likely.

### At 80M frames: 2 or 4?

100 full games per run, on the same seeds for all. The judge is ships lost per minute of play.

| Reading | Mark | What we would propose |
|---|---|---|
| **2 wins** | Both 2-frame runs lose at least 25% fewer ships a minute than both 4-frame runs, and neither is behind both of them on mean distance | 2 goes on |
| **4 is enough** | The 2-frame runs' mean is within 10% of the 4-frame runs' or worse | 4 goes on, at half the cost |
| **Not settled** | Anything else | Both go on to 160M frames and are judged once more by the same marks. Then 4, as the cheaper one |

- **Luck:** if the arms were equal, both 2-frame runs would still come out ahead of both others one time in six. The 25% makes that rarer. So "2 wins" means likely, not settled.
- **Ships a minute can mislead:** an agent that dies early sees only the easy part of the game. So the same number is also given for stage 1 alone, before and at the boss.
- **Equal hours are reported beside it:** the 4-frame runs' games at 80M frames next to the 2-frame runs' at 40M. So the 2-frame runs also play 100 games at 40M frames.

### Tolerances

Nothing is reproduced by a second training. The numbers that are reproduced are those of the checks on real frames, which are exact on one machine.

- tolerance same_game_differences: 0
- tolerance blink_misses: 0

## Method

### The two arms

| | Every 4 frames | Every 2 frames | Decided by |
|---|---|---|---|
| Picture | RGB, 160x112, area resize, no maximum over frames | the same | Zoey (colour, size); report (no maximum) |
| Pictures the network sees | now, and 2, 4 and 6 frames ago: 12 channels | the same | Report |
| Discount | 0.999 | the square root of 0.999, which is 0.9995 | Same look ahead: 67 s. The reward check's rule |
| GAE lambda | 0.95 | 0.975 | Same span |
| Rollout, 16 games | 128 decisions | 256 decisions | Same 8.6 s |
| Minibatches | 4 of 512, 4 times over | 4 of 1,024, 4 times over | Supervisor, 2026-12-25, after Zoey's question. The report had 8 of 512 |
| Sticky actions | 0.25 a frame | the same | As before |
| Learning rate | 0.00025, falling on a line to 0.0001 at 80M frames, then held | the same | Supervisor, 2026-12-25. The report held it to 80M |
| Entropy bonus | 0.01, until a check-in changes it | the same | As in our earlier runs |
| Clip, critic's clipping, gradient limit | 0.1, on, 0.5 | the same | As in the 200M run |
| Seeds | 1 and 2 | 1 and 2 | |

**How the pictures are 2 frames apart.** Both arms run the emulator in pieces of 2 frames and take one picture after each. The 4-frame agent's button is held over two pieces. So both arms use one and the same environment and nothing in the harness changes. At a game's start the first picture fills the four places.

**New agents, whole games.** No imitation, no starts late in the game, no pull toward an older agent, no steps in which only the critic trains. All 16 games of a run start at the beginning.

### Where I agree with the settings, and where not

| Setting | What our own runs say |
|---|---|
| Bonus 0.01 | Agree. Every agent of ours that learned to reach the boss had it, with or without an imitation first |
| Learning rate | The report holds it at 0.00025 to 80M frames. **We have never held it.** In the 2x2 and the gamma runs it fell in a straight line to 0 at the end (10M or 20M decisions). A run without an end can't fall to 0, so it now falls to 0.0001, where the 200M runs held it. For the 4-frame arm the line is as long as in the gamma runs: 20M decisions |
| Discount 0.999 | Agree, with a doubt: only three runs learned with it from early on (`GLR`), with lambda 0.99 and longer rollouts. They came out neither better nor clearly worse. With lambda 0.95 and a new critic it is untested. Watch: the critic must explain over half of the returns in full games by 20M frames |
| Critic's clipping | A worry, but the same in both arms. It lets a value move about 0.1 per iteration. Full games pay 20 to 30, so a new critic needs some 300 iterations, or 2.5M frames, to get there. That is 3% of the way |
| Minibatches | With 8 of 512 the 2-frame arm would make twice as many update steps in the same play. With 4 of 1,024 both arms make 16 steps per 8,192 frames, and each step rests on the same 2,048 frames of play. To fit on the card, 1,024 are worked out as two halves of 512 whose gradients are added before the step. That is the same step, apart from rounding |
| Bonus after 80M frames | Open, and chosen at the check-in. The proposal was 0.003. In the 200M run, at a bonus of 0.003 and a learning rate of 0.0001, the entropy of move and shot fell from 1.56 at 5M steps to 0.86 at 40M (one of the two runs), and play didn't get better. New agents may settle in the same way |
| 1,900 at 20M frames | Too strict as a sign of a fault (above) |
| Shot button | A press fires a short burst, so holding the button barely shoots. Measured on the real game at the starting power: fire is full from about 3.7 presses a second on, which both arms reach easily. **So more presses a second in the 2-frame arm don't mean more shots.** New presses are logged as the agent chose them. A sticky button swallows a press of one decision more often at 2 frames (6%) than at 4 (0.4%) |

### The schedules, and the open end

- **Learning rate:** a straight line from 0.00025 at the start to 0.0001 at 80M frames. **Then it stays.**
- **Entropy bonus:** 0.01, and it stays there until someone changes it.
- Neither has an end to count toward, so a run can go on for as long as Zoey likes.
- **A change at a check-in** is one line in a file: from which frame, over how many frames, to which values. It counts for every run that goes on, and must begin at a frame that none of them has passed. Each run writes the line into its log when it loads it. A line that some run has already passed is refused.
- **If the 2-frame arm's entropy of move and shot stays more than 0.3 above the other's at equal frames,** the proposal is to lower its bonus once. Zoey is told first.

### The reward

A setting, with this default, called "simple" (approved by Zoey for these runs on 2026-12-25):

| Paid | Not paid |
|---|---|
| +1 per 100 frames in which the stage scrolls, in every stage | Time spent alive while the stage stands still |
| +10 for every stage cleared, **however the boss ended** | Killing a boss: nothing extra |
| +0.1 for a step in which the score rises. At most 100 such steps while the stage stands still, no limit while it moves | How many points it was |
| -1 a lost ship, -5 at game over | Bombs used or saved, power-ups, shooting |

- **The reward check has reported** (2026-12-25-reward-check): this reward stays as it is, with a rule for the 2-frame arm.
- **The rule:** the pay is counted over 4 frames, from the game's first picture on, in both arms. The 2-frame arm gets it on the decision that ends the 4 frames, and 0 on the other. If the last ship is lost inside the 4 frames, the rest of them is still played. The same play then pays the same: on all 131 games of the reward check, and in this plan's own comparison of the two arms.
- **A kill is still recognised and logged,** never paid.

### What is logged

- **From the 200M run:** every iteration's learning rate, bonus, entropies, critic, gradients and policy movement; pay by part; processor spans and card times of each iteration; memory; pauses, restarts and faults. Its table of the critic's error by part of the game is cut by decisions, not frames, so it can't be compared between the arms.
- **New:** new shot presses a second before, at and after the first boss; bombs dropped over the whole game; power-ups picked up (P and B); ships lost per minute of play, by stage.
- **Test games:** 100 full games per run at 20M and 80M frames, then every 80M, as sampled, on the same 100 seeds. The 2-frame runs play 100 more at 40M. The Mac plays them.
- **Snapshots** at 20M, 40M and 80M frames, then every 80M. A whole checkpoint is kept at every multiple of 80M, to branch off from.

### Order, pausing and faults

- **Two runs at once.** First the two 4-frame runs, then the two 2-frame runs. Two of a kind end together, so the card is never half empty, and the known setting comes first and shows faults.
- **At 80M frames the 4-frame runs stop** and make room for the 2-frame runs.
- **The 2-frame runs go on past 80M by themselves** until Zoey picks, with the learning rate and bonus that they have there. What they do after 80M doesn't count in the comparison: that uses the snapshots at 80M.
- **Zoey's pick** is a line per run in the same file: go on, or stop at a given frame. If more than two runs go on, they take turns of 80M frames each.
- **When all runs have ended,** nothing watches the card, and a pick is refused with "still saving". Pause, start the training again with `--resume` (it stays paused), pick, then go on.
- **Pausing** as in the 200M run: `pause` and `go on` on the PC. A pause loses the iteration under way, and the games under way begin anew.
- **Faults that stop:** broken numbers, over 9 GB on the card, over 24 GB of RAM, under 20 GB of free disk, four deaths of a trainer without progress. Nothing else does: a trainer that dies, also for want of card memory, raises an alarm and goes on from its last checkpoint.
- **Alarms** go to Zoey's chat as before: no new data, a halted run, a collapse of randomness (entropy of move and shot under 1.0, a word only).

```mermaid
flowchart LR
    A[Code review,<br/>speed test] --> B{Both passed?}
    B --> C[4 frames, seeds 1 and 2<br/>to 80M frames]
    C --> D[2 frames, seeds 1 and 2<br/>to 80M frames]
    D --> E{Zoey picks<br/>what goes on}
    E --> F[On, without an end<br/>check-in every 80M frames]
```

### The speed test on the PC

One command trains each arm's pair for a few minutes on the real game, in colour, one arm after the other. It writes decisions per second, card memory and RAM, and it stops by itself at 9 GB, 24 GB or 14 minutes: 40 iterations a run, about 7.5 minutes at the lowest speed that the budget allows for. The set-up of a fresh checkout isn't in that time: the smoke there does it before. It needs the 200M runs paused.

### Correctness checks

Each can fail, and each is tried once with a planted fault.

- The same buttons through both arms: same memory, pictures and pay, on a made-up game in every run and on the real one before the training.
- The order of the 12 channels, the filling at a game's start, and a game that ends between two pieces.
- The network's own card code on 12 channels against plain PyTorch (on the PC only).
- Discount, lambda, rollout, update steps and schedules are equal per frame.
- A minibatch in two halves gives the same step as in one piece.
- The schedule with a change at a check-in, over a pause; a change that comes too late is refused.
- A run stops at 80M frames, waits, and goes on past it with the same weights, optimizer and random state.
- Presses, bombs, power-ups and ships per minute, on made-up games counted by hand.
- The reward on made-up games counted by hand, equal in both arms.

### Added after the start

- **Games with a dead bomb button (2026-12-25, a deviation from the plan as approved).** Added after the training had started and before any test game was played. After its 100 games at 80M frames, each run plays the same 100 seeds once more: the agent chooses as always, its move and shot are kept, and only the bomb button is let go before the game gets it. Reported beside the normal games: games past stage 1, and ships lost per minute.
  - **Why:** to see how much of an agent's way past stage 1 rests on bombs.
  - **It decides nothing.** The marks for 2 or 4 frames don't use it, and the plan's own games always go first.
  - **What it can't show:** how an agent would play that had learned without bombs. This one sees bombs in hand that never go off, which it hardly met in training.
  - **Cost:** 400 more games on the Mac, a little over an hour by the budget's estimate.

## Budget

**To the 80M check, 2,100 minutes (35 h) of which about 17 h are training.**

| | Expected | In the budget |
|---|---|---|
| Speed test on the PC | 14 min | 15 min |
| 4 frames: 2 runs of 20M decisions | 5.8 h | 10 h |
| 2 frames: 2 runs of 40M decisions | 11.5 h | 20 h |
| Test games on the Mac, beside the training | 1,000 games, about 3 h (an estimate) | 4.5 h |
| Checks and smoke | 15 min | 15 min |

- **From 1,930 decisions a second** for two runs together, which the 200M runs make in grey. Colour has 12 channels in place of 4, and the emulator draws two pictures per decision of the 4-frame arm. The budget allows for 1,100 a second.
- **After the check,** each further 80M frames of one run cost 20M decisions (4 frames) or 40M (2 frames): about 2.9 h or 5.8 h with a second run beside it. Without an end there is no total. Every check-in says what the next 80M cost.
- **Disk on the PC:** a snapshot is about 10 MB, a checkpoint about 20 MB, logs about 0.1 GB per run and 80M frames. Under 2 GB to the check.
- **The card is needed** because training on the processor would take weeks.
- **Downloads:** none. Everything is installed already.
- **No reproduction run:** that would be a new sample at the full price. The checks on real frames can be run again in minutes.
