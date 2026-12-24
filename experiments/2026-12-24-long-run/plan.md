---
id: 2026-12-24-long-run
title: long-run - what two Gunbird agents can do after 200M steps each
claims: []
assumptions: []
status: approved
gpu: yes
budget_wall_min: 4820
budget_downloads_mb: 0
ci_smoke: true
uses_lib: [gthrl, gthrun]
approved: Zoey 2026-12-24
---

# long-run - what two Gunbird agents can do after 200M steps each

**In short**

- **Question:** does this training get anywhere if it runs far longer? Our longest runs so far had 25M steps. These two get 200M each.
- **Two runs side by side on your PC,** with the same settings. One starts from `C-seed1`, the other from `LR-seed1`. There is no comparison group, so the result says what happened, not why.
- **Time:** about 2.4 to 2.7 days of training, plus your pauses. No downloads, nothing rented.
- **You decide when to stop.** No result stops a run. Only faults do: broken numbers, memory, disk.
- **You can follow it** on a page with curves and two short videos per saved stage, 12 stages in all.
- **To play a game,** you double-click `pause` on the PC, and later `go on`. About 2 seconds of training are lost, and the practice games under way begin anew.
- **First comes a trial of about 80 minutes.** It tests the new reward, the lower randomness bonus, pausing, a killed run starting again by itself, and the alarms. It doesn't judge how well the agents play. If it passes, it simply goes on as the long run.
- **You don't have to do anything at the PC.** So a real restart of the PC and the two buttons from your own account stay untested. The alarms tell us if a run doesn't come back.

**What you approved on 2026-12-24.** The rest you had already decided.

| | Approved | Why |
|---|---|---|
| 1 | Lower the randomness bonus from 0.01 to 0.003 | The agents play more and more randomly under today's bonus |
| 2 | After outlasting the boss, stop the pay for scoring too, not only for distance | Otherwise outlasting still pays, through points in stage 2 |
| 3 | A step of 12,000 points or more doesn't count as a kill | Two boss parts destroyed at once paid 12,000 in one game, without a kill |
| 4 | Lower the learning rate in a straight line from 0.0001 to 0.00001 at 200M, never to 0 | You wanted no long flat stretch with a drop at the end, and no fall to 0. The papers we know don't justify a long hold |
| 5 | Run the trial, with the pass marks below | A fault found after two days costs two days |

## Hypothesis

**I expect longer full games, and I'm unsure about the boss.** This is a check on run length, so there is no result it must reach.

- **For a gain:** in all 18 gamma runs the score still rose at 20M steps. The kill now pays clearly more than outlasting. The agents may become less random.
- **Against it:** from 2M to 6M steps the last form was reached no more often. Without bombs the agents reach it in 0 of 300 games, before and after that training.
- **The strongest doubt:** the agents barely feel a kill that is far away. At today's discount a kill 10 s ahead counts 47%, 30 s ahead 10%, and 70 s ahead 0.5%. More steps don't change that. We tried a discount of 0.999 once, in `gunbird-gamma`: three runs of 20M steps against three, with the old reward and no practice at the boss. No clear difference showed, but that test was too small to rule one out. So it stays at 0.995 here, to change fewer things at once.

No paper's claim is under test.

## Premises

- P1: In one study of 49 Atari games, most games kept improving with longer training, though some reached their best score within two days [[nair2015massively#C6]] (prior: that was another algorithm with far more machines, so it only makes a long run worth a look)
- P2: An entropy bonus is meant to keep a policy from settling too early [[mnih2016asynchronous#C8]] (prior: the paper states this without testing it, so how much bonus we need is open)
- P3: On simulated robots, no such bonus helped much except in one task of five [[andrychowicz2021matters#C28]] (prior: those agents saw no pictures and trained for 1 to 2M steps, so this is weak support for lowering it)
- P4: In one multi-task study, agents without an entropy term learned faster but finished lower, which its authors put down to too little late exploration [[teh2017distral#C4]] (prior: this speaks against lowering the bonus, most of all in a long run)
- P5: Lowering the learning rate to 0 helped a little on 4 of 5 simulated robot tasks [[andrychowicz2021matters#C27]], and was needed for the best PPO reward in another study [[engstrom2020implementation#C2]] (prior: both lowered it over the whole run, as we do. Both are simulated robots without pictures, and neither tests stopping at a tenth, which is our choice)
- P6: Starting anywhere in a demonstration never solved the tasks of one study within its limit [[tao2024reverse#C3]], and in a maze it worked about as well as moving back from the end [[resnick2019backplay#C4]] (prior: mixed evidence. Practice over the whole fight is Zoey's decision)
- P7: A discount drops most of what happens more than about 1/(1 - discount) steps later [[schulman2016generalized#C6]] (prior: here that is 200 steps, or 13 s)
- P8: Two groups of 5 runs with one setting can differ significantly [[henderson2018matters#C6]] (prior: so two runs show what can happen, not what usually happens)
- P9: The entropy of move and shot at the boss was 2.07 and 1.83 in the starting agents, and 2.42 and 2.24 after 6M steps of practice, where 2.89 is pure chance (prior: measured on 2026-12-24)
- P10: The starting agents reach the last form in 62 and 52 of the 300 games as sampled, in 82 and 58 with the likeliest move and shot, and in 0 and 0 without bombs (prior: measured on 2026-12-24)
- P11: A resumed run goes on with the same weights, optimizer and random state, but its games begin anew, because an emulator's state isn't saved (prior: how our trainer works, tested in boss-longer)

## Success criteria

No claim is tested, so there are no verdict lines, and no number decides for Zoey. Fixed now are the trial's pass marks, how the curves are read, and what each outcome leads to.

### The trial: the first 4M steps

The runs keep training while the marks are checked. If all are met, they simply go on. If code or settings change, both start again from step 0.

| | Must hold | If it doesn't |
|---|---|---|
| **Reward** | The pay of every finished game, worked out again from the log, matches: a kill pays the bonus, outlasting pays 0, and nothing is paid for distance or scoring after it. At least 20 kills and 5 outlasted games per run, or it counts as untested | Fix and start again |
| **Randomness falls** | In both runs the entropy of move and shot over 3.5M to 4M is at least 0.05 below that of the first 0.5M, when the policy doesn't train yet | One more trial at 0.001. If that fails too, ask Zoey |
| **No collapse** | In both runs it stays at 1.0 or more, as if choosing among about 3 of 18 moves, and no single action takes over half of the steps | Back to 0.01, and ask Zoey |
| **Pause and kill** | One pause and going on, both over ssh; one killed trainer; and the launcher killed with everything below it, after which its own start path brings the run back. Weights, optimizer and random state are loaded bit for bit. A pause loses at most 1 iteration (2 s), a kill at most 100 (3.5 min). No iteration is missing from the log or in it twice | Fix and repeat |
| **Time log** | At least 99% of iterations have their processor and card times, and both runs together make at least 1,600 steps a second | Find the cause first |
| **Memory** | At most 9 GB on the card and 24 GB of RAM, also when the growth from 1M to 4M is carried on to 200M | Fix the leak |
| **Alarms** | Each link of the page's chain is cut once on purpose, and each time a message arrives within the time given below | Fix and repeat |

After loading, the card may round differently than in a run that never stopped. On made-up data the weights may differ by at most 0.0001, as in `boss-longer`. Games in progress are always lost.

### How to read the curves

One snapshot is a weak measure: neighbouring ones differed by up to 19 of 300 games. So each stage uses **four snapshots, 1M steps apart**.

- In `boss-longer`, snapshots of one run spread by 8.0 games of 300 (standard deviation, from ten snapshots). A mean of four then spreads by about 4.0.
- **Between two stages of one run, a change under 11 of 300 games (4 points) can be luck.** A true change of 16 games (5 points) would be seen in about 4 of 5 cases.
- With 12 stages and several curves, some change of that size will turn up by chance. **Only one that lasts for three stages counts as a trend here.**
- Greedy games and games without bombs are fewer, so there about 22 games (7 points) are needed. Without bombs the start is 0, and 6 of 300 would already be more than luck.
- The first 5M steps can dip, as in earlier runs. Nothing is read from them.

### What each outcome would make us do

| At the end, or when Zoey stops | What we would propose |
|---|---|
| Both runs reach the last form more often, also in wins they never practised on | Go on from the last checkpoints if the curves still rise. Otherwise the next boss |
| The boss is killed in full games | Look at stage 2 and how far games get. Repeat with new seeds before calling it reliable |
| Gains only on practised places | It learned those places by heart. More starting places before more steps |
| Gains only with bombs | It learned to bomb better, not to dodge. Work on dodging apart |
| Full games get further, the boss stays the same | Length helps the way there. The boss needs another change |
| One run gains, the other doesn't | Not settled. A third run before building on it |
| **Both flat** | **This recipe doesn't lack steps, up to 200M.** No longer run of it. The probes choose the next test: if ship or bullets can't be read from the last layer, the network. If they can, first the discount, then a better teacher |
| Both get worse | Go back to the best stage. Look at the randomness, dead units and the critic's error to find when it began |
| Randomness collapses | Show Zoey, with the choice to go back to an earlier stage with a higher bonus |

### Tolerances

The reproduction plays the starting agents' 600 sampled games again, which is exact on one machine. The training isn't reproduced: that would be another 2.7 days and a new sample.

- tolerance reach[start-C-seed1]: 0
- tolerance reach[start-LR-seed1]: 0

## Method

### What changes from boss-longer

| | Until now | Here | |
|---|---|---|---|
| Length | 6M steps | 200M (200,001,536) | Decided |
| Outlasting the boss | Pays the stage bonus | Pays nothing | Decided |
| Distance after outlasting | Paid | Not paid for the rest of that game | Decided |
| Scoring after outlasting | Paid | Not paid for the rest of that game | Approved |
| A kill | 10,000 points in one step, in the 12 s before the clear | 10,000 points in one step with the boss up, and no 12 s rule | Decided |
| | | Steps of 12,000 or more don't count | Approved |
| Learning rate | Held at 0.0001 | A straight line from 0.0001 to 0.00001 at 200M, and 0.00001 after that | Decided, the end value is the supervisor's choice |
| Entropy bonus | 0.01 | 0.003 | Approved |

**Unchanged:** the network, 16 games at once, half of them practice drawn evenly over the whole fight, discount 0.995 (why: "Hypothesis"), and the rest of the reward. For the first 0.5M steps only the critic trains, since it must learn the new reward. A pull toward the starting agent fades out by 1.5M. Bombs get no penalty, no formula and no counter.

### The reward

- **Why distance matters so much:** a full game earns about 23 from distance, and the stage bonus is 10. Practice games that outlasted the boss earned another 6 to 9 from distance.
- **Why scoring too:** while the stage moves, every scoring step pays 0.1 without a limit. A hundred such steps in stage 2 would pay as much as the kill's bonus.
- **What remains after outlasting** is only the cost of lost ships and of the game over.
- **The 12 s rule missed kills:** one came 12.8 s before the clear, and two more games looked like missed kills.
- **Checked before any training,** on stored games: all 13 recorded wins count as kills, no lost fight does, the 12.8 s kill is found and the 12,000-point game isn't.
- **Gunbird's first boss only.** For later bosses the rule is tried on Zoey's recordings. Where it misses a recorded kill, that boss's clear pays as it does today, and the results say so.

### The learning rate

- **A straight line** from 0.0001 at the start to 0.00001 at 200M: 0.000055 at 100M. A run continued past 200M stays at 0.00001.
- **Zoey's decision:** no flat line with a quick drop at the end, and not all the way to 0.
- **The end value, a tenth, is the supervisor's choice** and comes from no paper.
- **Why no hold until 180M, as first proposed:** we found no study that compares schedules for PPO at this length. The two we have favour lowering it over the whole run (P5), and our 18 gamma runs still gained while theirs fell to 0.

### The entropy bonus

- **What the KB holds:** no test of its size for PPO on a pixel game (three searches: "entropy bonus coefficient PPO", "lower entropy coefficient exploration collapse", "entropy bonus Atari A3C exploration premature convergence"). Papers mostly use 0.01, and one PPO agent for Montezuma's Revenge used 0.001 ([[burda2019exploration]]). So 0.003, about halfway between them in ratio, is a choice and not a finding.
- **For lowering it:** randomness rose in both agents during practice. Always taking the likeliest move and shot brought the starting agents from 62 to 82 and from 52 to 58 games.
- **Against it:** that second gain is small, so randomness hides little skill. With less of it, an agent may stop trying new things (P4), settle on one habit for 200M steps, or drop bombs altogether.
- **Not shown:** that the bonus causes the randomness.
- **Logged in every iteration:** the entropy of move and shot, that of "bomb or not", and the share of the commonest action.

### What is measured

Stages at **5M, 10M, 20M, and then every 20M up to 200M**: 12 stages, plus the starting agents. A stage at 40M means the snapshots at 37M, 38M, 39M and 40M. The Mac plays the games while the PC trains.

| Per run and stage | Games | Shows |
|---|---|---|
| Full games | 100, 25 per snapshot | How far, boss reached, killed, outlasted |
| The 300 places, as sampled | 1,200, 300 per snapshot | The main curve |
| The same, likeliest move and shot, bombs as sampled | 300, 75 per snapshot | Whether randomness hides skill |
| The same, without bombs | 300, 75 per snapshot | Dodging |
| Places in the three wins no practice starts from | 100, 25 per snapshot | Learned the fight, or the places? |

- **Why the last row:** practice always starts from the same 77 points in ten wins, and the 300 places come from those wins too. Over 200M steps an agent could learn them by heart.
- At 100M and 200M the last snapshot also plays the 1,052 late places, for kills.
- **Video:** the full game with seed 1000 from each stage's last snapshot. The seed is fixed, so no game is picked for looking good.

**Probes: what each layer knows.** A small linear read-out is fitted on each layer's output: the input picture, the three convolution stages and the 256 units.

- It looks for the ship's position, the boss's presence and position, and bullets near the ship.
- The truth comes from the game's memory and its sprite list. The agent never sees either.
- All stages use the same stored frames, split by game into fitting and testing. The untrained network and the starting agents come first, before the run.
- One small table is missing: which sprites are bullets. It is made beforehand and checked by eye on 50 frames.
- A probe shows that something can be read there, not that the agent uses it.

### Pausing, restarts and faults

- **Pause:** `pause.cmd` writes a file. Both runs save and leave the card within about 10 s, and a small program waits. `go-on.cmd` removes the file. A restart during a pause stays paused.
- Asking the supervisor in chat does the same. We test both files over ssh; from Zoey's own account they are untested.
- **Restarts and Windows updates:** the launcher that already runs our jobs starts the run again by itself, from the last checkpoint. Zoey can also put updates off in Windows' settings, but doesn't have to. **A real restart of the PC isn't tested with this program,** only killed processes and the launcher's own start path; the results say so.
- **Faults:** a number that isn't finite stops that run only, with the last good checkpoint kept. Too much memory, or under 20 GB free on D:, pauses both. Every fault sends a message.
- Pauses are marked on the curves. After each one the short games end first, so the full games look shorter for a while.

### The page, and what tells us when it is silent

```mermaid
flowchart LR
  T[PC: runs write status and curves every minute] --> C[Mac: a script copies them every 10 min]
  T --> S[PC: snapshots]
  S --> G[Mac: plays the games, makes videos]
  C --> P[Page, updated every hour]
  G --> P
  C --> W[Watch job on the Mac, every 3 min]
  G --> W
  P --> W
  W --> M[Message to the supervisor]
```

- **From the first day:** progress, speed, reward by part, both entropies, length of full games, kills in practice, and the stages as they come in.
- **Alarms:** no new training data for 45 min unless paused, no page update for 2.5 h, or a snapshot or a stage's games more than 2 h late.
- **If the watch job itself dies,** the page still shows how old its data is, worked out in the reader's browser, in red after 3 h.
- **Why so strict:** the 4M check of `boss-longer` failed because one script never answered. So every script here is a file, not a typed command line, and is tested on a case where it must say yes.
- The page is private. The copying is done by the watch job that already runs on the Mac, so no new background job is needed, and none of it depends on an open session.

### Time, memory and disk

- **Time log:** `lib/gthrl` already writes processor and card times for every iteration, always on. Measured cost: about 0.5% with two runs. Nothing has to be built for this gate, only checked in the trial. The Mac's games and probes get their own time per batch.
- **Card:** each run is capped at 3.5 GB, and both with the desktop must stay under 9 GB. **RAM:** the guard stops at 24 GB.
- **D: had 616 GB free on 2026-12-24.** The two runs need about 3.5 GB: 1.5 GB of logs, 1 GB of snapshots, and a full checkpoint per stage, so that a run can go back to any of them.

### Code

**Reused from `boss-longer`:** the trainer, learner, scheduler, starting places, test games, last-form finder, memory guard and most checks. Videos come from `lib/gthrl`.

**New or changed:**

1. The reward's rules after outlasting, and the kill rule.
2. The learning rate that falls to a tenth and stays there. Today it can only be held or fall to 0.
3. Pause and go on. A cancelled job can't be resumed today.
4. Status without reading whole logs. Today every log is read again each minute, and they will reach about 150 MB per run.
5. The stop at twice the planned time becomes a pause with a message, and pauses don't count as time. The early check at 4M goes away. A number that isn't finite stops one run, where today it stops both.
6. New starting places from the three wins no practice starts from. Greedy and no-bomb games, which so far were scripts outside the repo. The probes, the page and the alarms.

**Checks that can fail,** in `src/checks/`: the reward on made-up fights and on the stored games above; the learning rate at the start, the middle, the end, past the end and after a resume; with every change switched off, `boss-longer`'s weights bit for bit; the entropy parts add up to the whole; pause, kill and restart at any iteration; a planted signal is found by the probes, and shuffled labels aren't. The device checks also run on the PC's card before the trial.

**Order:** build and review, starting agents' games and probes, trial, then the long run.

### If boss-imitation helps first

That plan waits for approval. If its agents get further, they could become the starting agents. Then:

- The two starting files and the pull's target change, and their games and probes are played again (about 45 min on the Mac).
- P9, P10, the trial's comparison and the tolerances refer to the new agents.
- That test trains five networks per agent, each without two of the ten wins. One more would have to be trained on all of them, so its 300 places would no longer be unseen.
- Zoey sees the changed plan before the start. Once the long run has begun, the agents aren't exchanged.

### What it can't show

- Why something changed: several settings differ from `boss-longer`, and there is no comparison group.
- What usually happens: there are two runs, from two agents.
- Anything about other characters than Marion or other games.

## Budget

**4,820 minutes: 4,800 for the run and 20 for the reproduction. No downloads, nothing rented.**

| Item | Minutes | Basis |
|---|---|---|
| Smokes and trials on the Mac while building | 90 | Guess, more new parts than in `boss-longer` |
| TheaterPC: smoke, device checks, shake-down | 30 | Measured: 9 and 11 |
| Training, the trial's 4M steps included | 3,890 | 400M steps at 1,717 a second, 2.7 days. `boss-longer` ran at about 1,950, which gives 2.4 days |
| A second trial, if the bonus must change | 80 | 8M steps at the same speed |
| The Mac's games after the training ends | 120 | The last stage, and the late places |
| Margin | 590 | About 15% of the training |
| **The run's share** | **4,800** | |
| **Reproduction:** 600 games in a fresh clone, on the Mac | **20** | Measured: 13, and setup |

- **The Mac's games** take about 90 min per stage, 18 h in all, spread over the training. Stages from 20M on are 5.7 to 6.5 h apart, so the Mac keeps up. They use six processes and no graphics.
- **Pauses aren't counted.** At twice the run's share the runs pause and I ask.
- **GPU:** TheaterPC's RTX 3080 for the whole training. Nothing else of ours can use it meanwhile.
