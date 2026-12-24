---
id: 2026-12-24-boss-longer
title: boss-longer - whether the two whole-fight practice runs get further into Gunbird's first boss fight when they train on from 2M to 6M steps at a held learning rate
claims: []
assumptions: []
status: approved
gpu: yes
budget_wall_min: 265
budget_downloads_mb: 0
ci_smoke: true
uses_lib: [gthrl, gthrun]
approved: Zoey 2026-12-24
---

# boss-longer - whether the two whole-fight practice runs get further into Gunbird's first boss fight when they train on from 2M to 6M steps at a held learning rate

**In plain words.** Yesterday's agents practised over the whole boss fight for 2M steps and got no further into it. Perhaps we stopped too early: in earlier runs the games first got shorter and then longer again, and our learning rate was already falling toward 0. So the same two agents train on to 6M steps, three times as long, and the learning rate stays where it was at 2M. Then they play the same test games as before. If both reach the boss's last form clearly more often than the agents they started from, longer training is worth its time. If not, this test gives no reason of its own to train this recipe for longer. It says nothing beyond 6M steps, and the long run that is planned is decided apart from it.

**What Zoey approved (2026-12-24).** Asked: "Should I continue the two whole-fight practice runs to 6M steps on the PC, with the learning rate held at 0.0001?" Zoey: "Yeah, I think that's worth a shot." Zoey was told: about 80 minutes on the PC plus the test games, and a check at 4M that stops if the last form is still reached no more often than by the starting agents. The rules below were written by the supervising session and the experimenter, not read by Zoey.

## Hypothesis

**Both runs reach the last form more often at 6M steps than their starting agents did.** Why it could be so:

- Of yesterday's 2M steps the policy trained for only 1.5M, at a rate that fell from 1.25e-4 to 1.0e-4.
- In boss-survival's `starts` runs, from the same kind of agents, full games got shorter until 2 to 5M steps and longer again afterwards: 1,378, 1,246, 1,516 steps in one pair, 1,357, 1,199, 1,307 in the other.
- In all 18 gamma runs the mean score still rose while the rate went to 0 at 20M.

What speaks against it: at 2M both runs reach the last form less often than their starting agents (54 against 62, 38 against 52 of 300), and their full games were still getting shorter (1,433 to 1,336 and 1,382 to 1,264 steps from the first to the last 0.5M).

No paper's claim is under test.

## Premises

- P1: Letting the learning rate fall to 0 is of secondary importance on one set of tasks [[andrychowicz2021matters#C27]], while on another it was among the settings needed for the best PPO reward [[engstrom2020implementation#C2]] (prior: both on simulated robots, from scratch and to the end of the schedule; here the rate is held for 4M steps in the middle of one)
- P2: Two groups of 5 seeds of one setting can differ significantly [[henderson2018matters#C6]] (prior: so with one run per agent only a large effect counts, and only in both)
- P3: Of 300 games from 70 to 100 s before the clear the starting agents reached the last form in 62 and 52, and the two runs at 2M steps in 54 and 38 (prior: measured in 2026-12-23-boss-coupling, on the same places and seeds)
- P4: A run that is loaded from its checkpoint goes on as itself, apart from the games, which begin anew (prior: a fact about our own trainer, which a check on the processor and one on the card test before anything trains)

## Success criteria

No claim is tested, so there are no verdict lines. These rules are fixed now, and `results.md` records what they give.

**Both** agents must meet **both** bars at 6M steps. They are boss-coupling's, as counts:

| Bar | Games | `whole-pair1` (from `C-seed1`) | `whole-pair2` (from `LR-seed1`) |
|---|---|---|---|
| **Reach:** games that reach the last form | The same 300 places, 70 to 100 s before the clear | At least 80 (the starting agent: 62) | At least 70 (the starting agent: 52) |
| **Late kills** | The same 1,052 late places | At least 236 (at 2M: 307) | At least 253 (at 2M: 311) |

| Result | What it means | What we would propose next |
|---|---|---|
| Both agents meet both bars: **works** | Training on gets the agents further | A second run with the falling rate, to tell time from rate |
| One agent only: **not settled** | Counts as not shown | A second seed only if the curves of both rise |
| None: **not shown** | No gain shown by 6M; nothing is said about longer runs | Nothing from this test alone: it gives no reason to train this recipe for longer, and the planned long run is decided apart from it |

A game reached the last form if the picture match finds it on at least 2 of the steps looked at, or if the boss was killed.

### The check at 4M

- `whole-pair1` always goes the distance.
- **`whole-pair2` stops if its agent at 4M steps reaches the last form in 52 of the 300 games or fewer**, which is what its starting agent reached.
- The games are played on the Mac from the 4M snapshot while the training goes on, so the run stops some minutes past 4M. If the answer comes after the end, nothing is stopped, and the results say so.
- A stopped run counts as failed. It is graded where it stopped, and the results say so.

### What the rules can see

Simulated (`analysis/power.py`). The first number has luck in the games only, the second also 4 points of luck in training, which is a guess.

| `whole-pair2`'s true gain | Counted from | Stopped at 4M | Meets its reach bar | Both agents meet theirs |
|---|---|---|---|---|
| 0 points | its starting agent, 52 of 300 | 54% / 52% | 0.5% / 10% | 0% / 1% |
| **6 points** | its starting agent | **0.7% / 11%** | 52% / 51% | 27% / 26% |
| **10 points** | its starting agent | **0% / 2%** | 95% / 81% | 90% / 65% |
| 6 points | itself at 2M, 38 of 300 | 31% / 41% | 3% / 16% | 0% / 5% |
| 10 points | itself at 2M | 2% / 14% | 41% / 45% | 30% / 28% |

- **So luck rarely stops a run that is truly 6 or 10 points better than its starting agent by 4M.** A run that has only climbed 6 points from its own 2M is stopped in about 1 of 3 tries, but it would have to climb much more to meet the bar.
- **The check is weak the other way:** an agent no better than its starting agent goes on in about half of the tries.
- **A true gain of 6 points meets the bar in only half of the tries**, per agent. "Not shown" therefore doesn't rule out a small gain.

### Tolerances

The reproduction plays the 600 games of the two runs' 2M snapshots again, which is exact on one machine. The training isn't reproduced: that would be a new sample.

- tolerance reach[whole-pair1-2M]: 0
- tolerance reach[whole-pair2-2M]: 0

## Method

**What changes, and nothing else:**

1. `whole-pair1` and `whole-pair2` of 2026-12-23-boss-coupling go on from their checkpoints at step 2,000,896: weights, Adam's state, practice windows, random states. The files are copied after their SHA-256 is checked, and nothing is written into the old folder.
2. **The learning rate stays at the last one used, 1.00015e-4** (iteration 977's). Without that it would go on falling toward 0 at 10M.
3. The end is step 6,000,640 (iteration 2,930).

**Unchanged:** 16 environments, half of them practice over the whole fight; the reward with its bonus for outlasting the boss; the pull toward the starting agent, which has been 0 since 1.5M steps; the discount and every other setting. The critic-only phase isn't repeated. The code is a copy of boss-coupling's.

**The games begin anew at 2M,** as after every resume, because an emulator's state isn't in a checkpoint. The first full games to end after it are therefore the short ones, which pulls that 0.5M step's mean length down a little.

**Measured:** snapshots at 3M, 4M, 5M (the first whole iteration past each) and 6M play the 300 reach places, and the one at 6M also the 1,052 late places, on the Mac. The 2M snapshots play the 300 again first: they must give 54 and 38, or nothing starts.

**Reported beside the bars:** the reach at 2M, 3M, 4M, 5M and 6M, so that a dip and a rise can be seen; killed and outlasted apart; the length of the full training games by 0.5M steps from the start of the stored runs on; practice games by 0.5M steps; 40 full games per run at the end; the bomb presses.

**Checks that can fail,** in `src/checks/`: a learner loaded from a checkpoint has the weights and losses, bit for bit, of one that went on in the same process, and with the held rate those of one whose optimizer was given that rate by hand; without a hold the program gives boss-coupling's weights bit for bit; the rate and the marks of the full run; the rules one game on either side of every bar. The smoke continues made-up stored runs and stops, kills and resumes them, and the 4M check ends one.

**On TheaterPC first:** the device checks on CUDA and a shake-down that continues the two real checkpoints for 120 iterations, one of them killed and resumed, with the time log on.

**Timing:** the trainer's always-on log gives each iteration's time per phase, on the processor and on the card.

**What it can't show:** whether the time or the held rate did it. Only if it works, a second run with the falling rate separates them; that isn't part of this. Nor does it show anything about full games, or characters other than Marion.

## Budget

**265 minutes: 250 for the run and 15 for the reproduction. No downloads, nothing rented.** The PC's and the Mac's parts mostly run at the same time.

| Item | Minutes | Basis |
|---|---|---|
| Smokes on the Mac while building | 30 | Boss-coupling's took 4 min each |
| TheaterPC: smoke and shake-down | 20 | Measured there: 9 and 11 |
| TheaterPC: two runs of 4M steps at once | 80 | Measured: 39 min per 2M |
| TheaterPC: margin | 30 | |
| Mac: 600 games of the 2M snapshots | 13 | Measured: 1,200 in 25 min |
| Mac: 2,400 reach games and 2,104 late games | 65 | 48 and about 150 a minute, from boss-coupling's grading |
| Mac: margin | 12 | |
| **The run's share** | **250** | |
| **Reproduction:** the 600 games in a fresh clone, on the Mac | **15** | As above |

GPU: TheaterPC's RTX 3080 for the device checks, the shake-down and the training.
