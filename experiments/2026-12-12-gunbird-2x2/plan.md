---
id: 2026-12-12-gunbird-2x2
title: gunbird-2x2 - four stacked frames or an LSTM, with or without a kickstart from recorded play, 3 seeds of 10M steps each
claims: []
assumptions: [schulman2017proximal#A1, schulman2017proximal#A2, schulman2017proximal#A3, schulman2017proximal#A4, schulman2017proximal#A5, schulman2017proximal#A6, schmitt2018kickstarting#A1, schmitt2018kickstarting#A2, schmitt2018kickstarting#A3, schmitt2018kickstarting#A4, schmitt2018kickstarting#A6, schmitt2018kickstarting#A7]
status: done
gpu: yes
budget_wall_min: 5760
budget_downloads_mb: 100
ci_smoke: true
ci_smoke_args: --device cpu --ram-cap-gb 4
uses_lib: [gthrl, gthrun]
approved: Zoey 2026-12-12
---

# gunbird-2x2 - four stacked frames or an LSTM, with or without a kickstart from recorded play, 3 seeds of 10M steps each

Which setup should we train further on Gunbird? This experiment trains four and picks the one
that gets farthest:

| | No kickstart | Kickstart from the user's recorded play |
|---|---|---|
| **4 stacked frames** | `stack` | `stack-kick` |
| **LSTM, 1 frame at a time** | `lstm` | `lstm-kick` |

Each cell gets 3 runs (seeds 1, 2 and 3) of 10M agent steps, so 12 runs, all new. They differ
only in the cell and the seed. The image encoder is the IMPALA CNN throughout.

**Settled by the user before this plan:** the 2x2 itself; 10M steps a run with the kickstart's
pretraining counted inside them; the reward; 3 seeds a cell; TheaterPC only; an early first seed of
all four cells; two runs at once if they fit; judging on distance more than score. Ending training
games at a lost ship is a separate question and not part of this plan.

**For the user to choose at approval** (the plan is written for the recommended options):

| Choice | Recommended | Alternatives |
|---|---|---|
| Distance measure | **How far each ship gets, with boss fights not counted** ("Distance") | Frames survived: simpler, but mostly measures time spent at the first boss |
| Learning rate | **The earlier runs' 25M-step schedule, stopped at 10M**, so the winner can simply go on | Fall to 0 at 10M: perhaps a better policy at 10M, but the winner would need a new schedule to go on |
| Kickstart strength | **0.5, falling to 0 at 2.5M steps** | Start at 1.0, the usual value, which trusts the recorded play more |
| Reproduction | **None**, results marked exploratory | A second run of everything: 83 more hours |

## Hypothesis

- **Memory:** we expect the LSTM to do about as well as 4 stacked frames, and not clearly better.
  That is what was found for Q-learning on Atari [[hausknecht2015deep#C4]]. R2D2's large gain from an
  LSTM [[kapturowski2019recurrent#C7]] is the reason to test it.
- **Kickstart:** we expect it to help early. Whether it still helps at 10M is open: the recorded play is
  far from expert, and there is only about an hour of it.
- **Stage 1:** we have no expectation that any cell clears it often. In 28M steps of earlier
  training, 2 games did.

No paper's claim is under test.

## Premises

- P1: In Q-learning on Atari, recurrence over single frames was a viable alternative to stacking frames, with no systematic benefit [[hausknecht2015deep#C4]]
- P2: A pull toward a teacher that falls to zero beat a constant one: linear schedules ending at 10% to 20% of training scored 51.5 to 60.8 at 10B frames, against 41.2 and 40.8 for constant weights and 51.9 from scratch [[schmitt2018kickstarting#C5]], [[schmitt2018kickstarting#C6]] (prior: shown on DMLab-30 at 250 times our frames, with a trained teacher, so for us it is a hypothesis)
- P3: Imitation alone stayed below the demonstrator's best game in all 42 Atari games tried, so the agent must also learn from its own reward [[hester2018demonstrations#C10]]
- P4: Without a pull toward the pretrained policy, reinforcement learning in Minecraft stalled, which its authors put down to forgetting [[baker2022video#C11]] (prior: assumed to be a risk for our much smaller policies too)
- P5: A pretrained actor with an untrained critic got worse in Ant Maze, so the critic is pretrained too [[uchendu2023jump#C1]] (prior: shown for IQL, and for SAC with a warmed-up critic, assumed to be a risk for PPO)
- P6: With 3 runs, bootstrap intervals over runs are too narrow [[agarwal2021deep#C6]], and averages over 5 seeds can still mislead [[henderson2018matters#C6]], so the rule counts run-against-run wins instead
- P7: Fixed seeds do not make GPU training runs repeat [[agarwal2021deep#C15]] (prior: shown for JAX on Atari 100k, assumed for our PyTorch runs)
- P8: The reward is good enough to compare cells with: one seed of 3M steps scored 33,125 against random play's 20,846, at the old reward's survival time (prior: our reward smoke test, whose rule gave carry)
- P9: Within a stage the screen scrolls by itself on a fixed timeline until the boss enters, and a lost ship does not delay it (prior: the boss entered 2,414 or 2,846 or 3,626 frames after play began in the first stage of all six recorded games, whether or not a ship had been lost)
- P10: The byte that marks a boss is right for the trained agents' games too (prior: it was found in the user's recordings, where it rises once in every stage, and the baseline stage checks it)
- P11: The user's recorded play is a useful start but not expert play, so its influence must end (prior: the user's judgement of 2026-12-12)
- P12: A stack run trains at about 520 steps per second on TheaterPC and an LSTM run at about 390 (prior: measured there, the LSTM for 200,000 steps only)

## Success criteria

No claim is tested, so there are no verdict lines. The rule below is fixed now, and `results.md` records
what it gives. It reads the game's own numbers, never the training reward.

### Distance

**Frames survived can't be the measure.** In the recorded games the first boss enters 2,414 to 3,626
frames after play begins, depending on the map (P9). Going by game lengths, all 100 games of the
reward smoke's 3M agent lasted past the latest of those times, and so did 69 of random play's 100.
During a boss fight the stage stops advancing, so extra frames there are time, not distance.

**Primary: `distance_mean`, how far each ship gets.**

1. A clock counts the frames in which the stage advances. It stops while a boss is up and during
   the scenes between stages, and goes on in the next stage.
2. Each of a game's 3 ships scores the clock's value when it was lost. A ship never lost scores the
   final value.
3. A game's distance is the mean of its 3 ships, and `distance_mean` is the mean over 100 games.

- *It can move within stage 1.* In the first pilot's ten recorded games the first ship was lost
  between frames 600 and 1,530 in eight, well before any boss.
- *It can't be raised by stalling.* Once all 3 ships reach the first boss, only beating it adds more.
- *Its blind spot:* it can't see damage done to a boss. Boss health isn't mapped in the game's RAM.
  If cells pile up at the boss, the secondary measures decide.

**Secondary,** in this order: `past_stage1_rate` (share of games that clear stage 1), then
`score_mean`. Also reported: share of games that reach the boss, ships left on reaching it, stages
cleared and frames.

### The rule

Every number comes from a run's **final evaluation**: its 10M checkpoint plays 100 games on one credit,
environment seeds 1000 to 1099, the same for every run. A run's value is its `distance_mean`, and a
cell's is the mean of its 3 runs.

**1. Does each choice matter?** Compare runs that differ only in that choice's side:

- `history_wins`: of the 18 pairs of an LSTM run and a stack run with the same kickstart setting (9
  without, 9 with), how many the LSTM run wins.
- `kickstart_wins`: of the 18 pairs of a kickstarted run and a plain run with the same network, how
  many the kickstarted run wins.

A tie counts as half.

| Wins out of 18 | Reading |
|---|---|
| 16 or more | The LSTM (or the kickstart) gets **clearly farther** |
| 2 or fewer | It gets **clearly less far** |
| More than 2, less than 16 | **Not settled** at 3 seeds |

If the choice made no difference, a "clear" reading in one given direction would come up by luck 2%
of the time, and in either direction 4%.

**2. Which cell wins?** First match:

| Outcome | When | What follows |
|---|---|---|
| **no winner** | The best cell's value isn't above random play's 95% interval | Don't train on; rethink with the user |
| **winner** | The best cell beats the second-best in at least 8 of their 9 run pairs | Propose training it further |
| **close** | Otherwise | The user chooses. We suggest the one of the two with the higher `past_stage1_rate`, then the higher `score_mean` |

**What 3 seeds can show:** only large differences. A real but moderate one will often come out "not
settled" or "close" (P6). `results.md` shows all 12 runs, not just averages, and says so if the kickstart
helps one network and hurts the other.

- tolerance distance_mean: 30%
- tolerance past_stage1_rate: 0.2
- tolerance score_mean: 40%
- tolerance history_wins: 6
- tolerance kickstart_wins: 6

The tolerances apply only if the user asks for a reproduction, and are wide because of P7.

## Method

### What runs

```mermaid
flowchart TD
  C["checks and smoke on TheaterPC"] --> B["baselines: random play and two earlier checkpoints"]
  B -->|"games differ from the recorded ones"| X["stop: blocked"]
  B -->|"same"| M["measure: one run alone,<br/>then two at once"]
  M --> R1["seed 1 of all four cells"]
  R1 --> V["first look: table and clips<br/>(training goes on)"]
  R1 --> R2["seed 2 of all four"]
  R2 --> R3["seed 3 of all four"]
  R3 --> E["rule, results.json, results.md"]
```

**Order:** `stack`, `lstm`, `stack-kick`, `lstm-kick` at seed 1, then the same four at seed 2, then
seed 3. No cell starts its next seed before all four have started the current one. Two at once, the
next run in line starts whenever one ends.

**The first look changes nothing.** After seed 1 the user gets the four results and clips, marked as
one seed each. No run is stopped, added or retuned because of them unless the user decides to.

### Settings shared by all 12 runs

These are the reward smoke's, which were the first pilot's:

- **Game:** one credit, frames only, grey 112x160, frameskip 4, sticky actions 0.25, up to 30 no-op
  frames, 36 actions. Harness commit `67031fe`.
- **PPO:** 16 environments, 128-step rollouts, 4 minibatches, 4 epochs, learning rate 2.5e-4,
  gamma 0.995, GAE lambda 0.95, clip 0.1, entropy 0.01.
- **Networks:** `stack` sees the last 4 frames; `lstm` sees 1 frame and has a 256-unit LSTM.
- **Reward** (`gthrl.rewards.ScoreRiseReward`): -1 for a step that loses a ship, whatever else
  happens in it. Otherwise +1 if the score rises by any amount, and +1 for a stage clear.
- **Learning rate:** it falls in a line that would reach 0 at 25M steps, so at 10M it is 1.5e-4. The
  first pilot's games got shorter as its rate neared 0, one more reason not to squeeze the fall
  into 10M. The cause of that was never tested.

### The kickstart

The recordings are 16 exported files of the user's own play (about an hour, 54,139 steps, all five
characters, stages 1 to 8), already on TheaterPC. They are never committed.

**Phase 1, imitation: steps 0 to 0.5M.** The network learns to predict the recorded actions from the
frames, with plain cross-entropy. Each recorded step shown to it counts as one agent step, so this is
about 12 passes over the data. The critic learns the discounted returns of the recorded play under our
reward at the same time (P5). The hour of play itself isn't counted in the 10M.

**Phase 2, PPO: steps 0.5M to 10M.** PPO runs as in the other cells, plus a pull toward a frozen copy of
the phase 1 network: 0.5 times the KL divergence from the copy's action probabilities to the agent's.
The weight falls in a line to exactly 0 at 2.5M steps. After that the agent learns from its own
reward alone for 7.5M steps.

**Why this doesn't treat the play as expert:**

| Safeguard | Detail |
|---|---|
| Filter by outcome | The 30 steps (2 seconds) before each lost ship aren't imitated. They may hold the mistake that lost it |
| Drop meaningless steps | Scenes between stages, and steps while a new ship flies in |
| Half strength | The pull starts at 0.5, where the usual value is 1 |
| It ends | Nothing pulls toward the recorded play after 2.5M steps, or penalises playing differently |

About 45,000 steps are left. One recording, the last one exported (`24107-0012`), is held out to
measure imitation on unseen play (now two: "Plan changes").

- **Why all characters:** the agent always plays Marion, but only 13,454 steps are hers. Dodging is much
  the same for all five. The risk is learning another character's shot.
- **Why not weight good play more:** with 6 games there is too little to estimate which steps were good.
- **The LSTM** imitates runs of 64 consecutive steps, carrying its state along; filtered steps are
  seen but not learned from. The stack network gets shuffled steps. Both use batches of 256, so both make
  about 1,950 updates.
- **A broken phase 1 holds its cell ("Plan changes"):** on the held-out recording, the network must predict better than
  always guessing by how often each action occurs. Good or bad play in phase 1 stops nothing. The
  phase 1 network plays 30 games, to show what imitation alone is worth.

### Evaluation

- **Every 1M steps:** 10 games (seeds 1000 to 1009) and one recorded clip game (seed 7), in the
  background. Too few games to judge by.
- **At 10M:** the recorded game below, then the final 100 games.
- **The boss byte** is read from the emulator's RAM by a wrapper around the evaluation environment. It
  goes into the results only, never to the policy. Training environments don't have it, so training
  curves show frames, score and stages but not distance. Adding the byte to the harness's
  `game.toml` would be cleaner, but it would move the harness off the commit the baselines used.

**Baselines,** before any training. Each repeats recorded games, which must match exactly, and
adds the distance nobody measured then:

| Who | Games |
|---|---|
| Random play | 100 (seeds 5000 to 5099) |
| The reward smoke's 3M checkpoint | 100 (seeds 1000 to 1099) |
| The first pilot's 10M checkpoint (old reward) | 30 (seeds 1000 to 1029) |

The baselines also check P9 and P10: the boss byte must rise at most once per stage, and in stage 1
at the same clock value in every game on the same map. If not, the run stops before training, because the
primary measure would be wrong.

### The recorded game of each run

The user asked to see one game of every run's 10M policy as soon as that run finishes.

- **Which game:** one full game on one credit, until all 3 ships are lost or the game is cleared.
  Environment seed 7 and action seed 7, the same for all 12 runs and the same as the clip games. Seed 7
  isn't one of the final 100, and the game is shown as it comes, not picked for being good.
- **How:** it is the evaluator's first job when a run reaches 10M, ahead of the final 100 games and of
  anything waiting for another run. The harness records it as a `.gthrec` (start state and
  inputs), which replays exactly. If the worker dies, the game is retried as under "Dead workers".
- **Where:** it is made under the run's `recordings/`, then copied at once to
  `D:\research\checkpoints\gunbird-2x2\games\<cell>-seed<k>-10M.gthrec` and checked by SHA-256. A line
  in `games\index.jsonl` there gives its cell, seed, path, score, distance, stages and frames.
- **Delivery:** a watch on `index.jsonl` wakes the experimenter, who sends the supervisor the path, cell
  and seed after each run. The supervisor renders it for the user.

It is one game, so it shows how a policy plays, not how good it is. It doesn't enter the rule, and it
shows ROM output, so it is never committed.

### Two runs at once

**As the code stands they don't fit.** One training run's memory commit peaked at 13.0 GB, so two make 26.1 GB
against the 26 GB cap. Sharing one evaluation worker between them should bring that to about 24.5 GB (our
estimate: about 1.5 GB a worker). GPU memory should fit: 3.2 GB each of 10 GB.

The measure stage settles it with throwaway runs: `stack-kick` and `lstm-kick` alone, then
together, 300,000 steps each with the evaluator busy. These two need the most memory. We run two at
once only if all of these hold:

| Measured | Bar |
|---|---|
| Peak memory commit of everything together | 25 GB or less |
| Peak GPU memory | 8.5 GB or less |
| Combined speed (each run's speed together over its speed alone, added up) | 1.15 or more |

Otherwise the runs go one at a time. If the memory guard trips later, both runs save and training
goes on one at a time. Running two at once changes the speed, not what a run computes.

### Dead workers

Two evaluation workers died silently on TheaterPC on 2026-12-12, cause unknown. One ended a run. Here:

- **Retry.** Evaluations are handed out one game at a time, and each finished game is saved. When a
  worker dies, a new one replays only the unfinished games. A game's seed fixes how it plays, so a retry
  gives the same game.
- **Give up slowly.** After 3 tries a game is recorded as failed and training goes on. `--resume` tries
  it again. The rule isn't applied until all 100 final games of all 12 runs exist.
- **Leave evidence.** Every worker turns on `faulthandler` with its own log file. A death is logged with
  the worker's exit code, its game and the memory in use.
- **Trainers too.** A training process that dies restarts from its last checkpoint, at most 3 times
  a run.

A wrong checkpoint load is still never retried: it stops everything.

### When it stops early

It stops and reports if a baseline or load check fails, a loss or weight is no longer
finite, a trainer dies a fourth time, or the wall clock reaches twice the budget. If the measured speeds
project more than the budget, it reports before the first real run starts, and if the projection passes the
budget later, it starts no new run ("Plan changes"). It also stops, before anything trains, if a finished
phase 1 on disk has other settings than its cell's now. Poor play stops nothing.

### Code

- **`lib/gthrl`,** in commits of their own with tests: the kickstart (filter, imitation for both
  networks, critic targets, falling weight) and the evaluator that survives dead workers. Later
  experiments need both.
- **`src/`:** the scheduler that runs one or two trainers and shares the evaluator, the distance
  wrapper, the rule and the report. Parts that don't change are adapted from
  `2026-12-12-first-loop-continue` and `2026-12-12-reward-sign-smoke`, which stay frozen.
- **It needs `gthrl.rewards`** from the reward smoke's branch, which must be merged first. No
  domain-repo code is needed and nothing is vendored.

### Assumptions

| Assumption | Here |
|---|---|
| [[schulman2017proximal#A1]] to [[schulman2017proximal#A6]] on-policy data, a stochastic policy, GAE over fixed segments, minibatch Adam epochs, the clipped objective, parallel actors | **Met** by `gthrl.ppo`. The kickstart adds a loss on the same on-policy data |
| [[schmitt2018kickstarting#A1]] a trained teacher that can be queried in every state the student visits | **Partly:** it can be queried anywhere, but it is an imitation of non-expert play, and unreliable in states the recordings lack |
| [[schmitt2018kickstarting#A2]] actor-critic learning, with one action space for teacher and student | **Met** |
| [[schmitt2018kickstarting#A3]], [[schmitt2018kickstarting#A4]] DMLab-30; IMPALA with tuned settings over billions of frames | **Broken:** one shooter, PPO, 40M frames, nothing tuned |
| [[schmitt2018kickstarting#A6]], [[schmitt2018kickstarting#A7]] student and teacher are multi-task agents | **Broken:** one game |

The papers behind the other premises used other algorithms or games. No bar is computed from them.

### Correctness checks

In `lib/gthrl/tests`:

- *Filter:* on a small set with known losses, exactly the right steps are dropped, also when a loss falls
  just after a recording's start or a join.
- *Imitation:* both networks learn a made-up set; the LSTM's carried state equals one long pass.
- *Critic targets:* equal to returns worked out by hand, and left out where a recording is cut off.
- *Falling weight:* 0.5 at 0.5M, 0.25 at 1.5M, exactly 0 from 2.5M, and the same after a resume. With
  weight 0 an update equals plain PPO's, bit for bit on the CPU.
- *Evaluator:* a worker killed mid-game gives the same results as one that wasn't; a game that always
  kills its worker is recorded as failed after 3 tries, and the others finish.

In `src/checks/`, run first by `./run.sh` and `./run.sh --smoke`:

- `check_distance` (Hypothesis): the clock and the ship average against a brute-force count on random
  timelines of ships, bosses and scenes. Longer boss fights never change a game's distance.
- `check_rule` (table and exhaustive): every outcome with values on and beside each boundary; the 2% and
  4% above, by counting all 400 arrangements.
- `check_cells`: the four cells' settings differ only where the table at the top says.
- `check_length`: a finished phase 1 of other settings than its cell's now stops the run.
- `check_run_code`: the results give each run the inputs of the commit that trained it, not the latest one's.
- `check_budget`: pretraining is counted inside the 10M, and every run ends at the same step.
- `check_order`: the queue, one or two at once, starts all four cells before any next seed.
- `check_game`: on the test core, each finished run's recorded game is played first, replays to the same
  score, and is in the index before the final 100 games end, also after a kill and `--resume`.
- `check_pair`: two runs at once give the same weights as each alone (CPU, test core).
- Kept from the earlier runs: the checks of the reward, actions, protocol, overlapped rollout, restart,
  spawned processes and progress files.

The kickstart's losses are PyTorch's cross-entropy and the KL already tested in `lib/gthrl`, with no
hand-written gradient, so no finite-difference check applies.

**Smoke:** on the CPU with the harness's test core and no ROM, all four cells run tiny versions of every
stage. It also forces a killed worker, a killed trainer, a kill and `--resume` in both phases of the
kickstart, a memory-guard trip with two runs going, a failed baseline and a non-finite weight. Its
arguments for CI (`ci_smoke_args`) are added with the code, because the untouched scaffold takes none.
Before the full run, the checks, the smoke and `lib/gthrl/check.sh --cuda` run on TheaterPC's GPU,
including saving and resuming mid-kickstart.

### Where it runs

TheaterPC (RTX 3080, 34 GB RAM, 26 GB cap), from a bundle clone, through the launcher with a resume
command and Windows updates paused. Afterwards the checkpoints, recordings, clips, evaluations and logs
are copied to `D:\research\checkpoints\gunbird-2x2\` and checked by SHA-256. Clips and recordings show
ROM output and are never committed.

## Budget

One run at a time, the slowest case:

| Item | Hours |
|---|---|
| Setup on TheaterPC, CUDA checks and smoke | 1.0 |
| Baselines, 230 games | 0.4 |
| Measuring one and two runs at once | 1.0 |
| 6 stack runs at 5.3 h (520 steps per second) | 31.9 |
| 6 LSTM runs at 7.1 h (390 steps per second) | 42.6 |
| Margin of 5% on training | 3.7 |
| 12 recorded games and final evaluations at 10 minutes | 2.0 |
| Results, copying and checking files | 0.7 |
| **The run's share** | **83.3 (5,000 minutes, 3.5 days)** |
| The reproduction's share | 0 |

**Timeline,** in hours from the start. Nobody has measured two at once, so those columns only show what a
given combined speed would mean:

| | One at a time | Two at once, combined speed 1.3 | Two at once, combined speed 1.6 |
|---|---|---|---|
| First look (seed 1 of all four) | 29 | 24 | 20 |
| Seed 2 done | 56 | 44 | 36 |
| All done | 83 | 64 | 53 |

Phase 1 of the kickstart takes a few minutes and replaces 0.5M slower steps. Those runs are budgeted like
the others.

**Reproduction: none planned**, so `budget_wall_min` covers the run alone. The results are recorded with
`exploratory: true`, from a clean tree. No claim is under test, the 3 seeds already repeat each cell, and
the winner will be trained further. A reproduction would add 5,000 minutes and 100 MB, and would be a new
sample, not a repeat (P7). The approval should confirm this.

**Downloads:** 100 MB at most, for small wheels and crates if a cache is cold. CUDA PyTorch is already in
TheaterPC's cache. If it weren't (about 2.9 GB), the run would stop before downloading it.

**GPU:** needed for PPO's updates and the policy's forward passes. TheaterPC's slot is held for the whole
run, so nothing else can train there for 2 to 3.5 days.

### Plan changes

Changes after approval, each with its date and reason. The hypothesis, claims, criteria, tolerances and
metrics are unchanged.

- **2026-12-12, budget: 4 full days (user).** `budget_wall_min` is 5,760, not 5,000. The estimate above is
  unchanged.
- **2026-12-12, the budget is also the planning ceiling (supervisor's reading of the user's 4 days).**
  - The check before the first real run reports when the projection is over 5,760 minutes. It was 1.25
    times the budget.
  - The projection is kept up to date from the runs' own speeds. Once it passes 5,760, no new run starts,
    the runs already going finish with their evaluations, and it reports.
  - The hard stop at twice the budget stays.
- **2026-12-13, phase 1 is judged up front (supervisor, after code review 1).** On the Mac, one stack
  network passed the held-out check by only 0.009, and did better before its end than at it. A failure
  would have stopped all 12 runs, days in.
  - Phase 1 of all six kickstarted runs is trained and judged before the first real run starts.
  - Each phase 1 keeps the network with the lowest cross-entropy on the held-out recording, looked at every
    100 updates. The same recording picks and judges, so the check flatters the network a little. The
    results give the margin with its 95% interval.
  - A failed check no longer stops everything. The three runs of that cell wait for a decision, the other
    cells train, and the run reports. `--release <cell>` starts a waiting cell.
  - The cells, steps, seeds and budget are unchanged.
- **2026-12-13, phase 1's check must be able to fail (supervisor, after code review 2).** A network that
  sees one unchanging frame passed the check above, 3 seeds of 3: the best of 20 looks at the judging
  recording dips under the bar by luck. This replaces that check.
  - Two recordings are held out instead of one. `24107-0011` picks which update's network to keep, and
    `24107-0012` judges it. Phase 1 learns from the other 14.
  - The bar is the best constant guess on the judging recording: its own action frequencies, 2.615 nats.
  - Every phase 1 has a blind control: the same network, seed and settings, trained on one unchanging frame.
  - A network passes if it beats the best constant guess, and beats its blind control with the whole 95%
    interval of that lead above 0. The interval is this plan's reading of "clearly".
  - `check_blind` trains blind networks that must fail, and a stack network that sees and must pass.
  - Phase 1's table also gives the critic's error when PPO takes over, beside a constant's.
- **2026-12-13, cells can be held by hand (supervisor).** `--hold <cell>` keeps a cell's runs from
  starting. The two-at-once measurement uses the heaviest runs not held (two seeds of one cell if only
  one is left), and is repeated when a heavier cell is let in. The order of the runs doesn't change.
- **2026-12-13, the critic can't shape phase 1's features (supervisor, after code review 1).** The value
  loss's gradient in the encoder was over a hundred times the imitation's. Now the encoder and the LSTM learn
  from the recorded actions alone, and the critic learns the returns from their features.
- **2026-12-13, a LayerNorm before the LSTM, in both LSTM cells (approved by Zoey, 2026-12-13; was "Open: the
  LSTM's gates").** It sits between the encoder and the LSTM (`--lstm-norm yes`). The stack cells don't have it,
  so the two networks now also differ in this.
  - *Why:* in the first pilot of phase 1 the LSTM learned nothing, even on the recordings it trained on.
    The encoder's output grew about 300 to 500 times, and 97 to 99% of the LSTM's gates saturated (2 seeds
    looked at). Under PPO alone, 20% were saturated after 300,000 steps (1 seed).
  - *With it, in the second pilot:* all 3 seeds passed phase 1's check, and none of their gates saturated.
  - *With it, in the full run:* only seed 1 passed, so `lstm-kick` waits for a decision. The code, settings,
    seeds and batches were the pilot's; the two attempts differ by GPU rounding, which grows. The LSTM matches
    its blind control for 800 to 1,500 of the 1,952 updates before it starts to use the picture, and that
    start is fragile. Seed 2 began it, then collapsed: 77% of the encoder's outputs are 0 on every frame tried
    and the rest barely change. Seed 3 began it late, as in the pilot, and fell just short.
  - *Order:* the LSTM cells joined after stack seed 1 was done. The two-at-once measurement is
    repeated with them.
- **2026-12-13, a longer, gentler phase 1 for `lstm-kick` (approach approved by Zoey, 2026-12-13; the numbers
  are the experimenter's).** It is used only if it passes a pilot first. `stack-kick` keeps the phase 1 above.

  | | `stack-kick`, and `lstm-kick` until now | `lstm-kick` |
  |---|---|---|
  | Phase 1's steps, counted in the 10M | 499,712 (1,952 updates) | 1,499,136 (5,856 updates) |
  | Phase 1's learning rate at the start | 2.5e-4 | 1.25e-4 |
  | PPO's steps | 9.5M | 8.5M |
  | The pull toward the phase 1 network | from 0.5M, gone at 2.5M | from 1.5M, gone at 2.5M |

  - *Why these numbers:* at the old rate the LSTM started to use the picture after 800 to 1,500 updates. If half
    the rate doubles that, it starts by about 3,000 and has some 2,800 left to learn in. That is a guess, which
    the pilot tests.
  - *The pilot:* phase 1 and its blind control with these settings, seeds 1 to 3, each twice, on TheaterPC after
    the other 9 runs. About 110 minutes. The script is `pilot/pilot3.py`, run on the code of those 9 runs.
    No phase 1 is trained twice; one cut short by a crash or a reboot stops the pilot for a decision.
  - *A false start, set aside (supervisor, 2026-12-13):* at 19:06 ET the experimenter started the pilot by
    accident while `stack-kick` seed 1 was training, and stopped it about 2 minutes later, in repeat 1 seed 1.
    The launch script's check for a live run had failed and let it through. The attempt was cut for that
    reason, not for its results, and its losses stay unread until the pilot's verdicts are in. It is kept whole
    in `pilot3-accident-1907`, and all six phase 1s start afresh. `pilot/run-pilot3.sh` now refuses when its
    check fails. `stack-kick` seed 1 trained at about 310 steps a second instead of 500 for those 2 minutes
    (steps 4.70M to 4.74M); nothing else in that run was touched.
  - *The bar, fixed before the pilot:* all 6 pass phase 1's check, which is unchanged. No repeat is run again,
    and no other setting is tried without the user. If one fails, the cell stays held and the user decides.
  - *The pilot's result (2026-12-13, 22:13 to 00:03 ET, 110 minutes): the bar is met, 6 of 6, exit 0.* Nats of
    cross-entropy on the held-out steps; the brackets are 95% intervals. "Started" is the update at which the
    lead in training passed 0.02.

    | Repeat | Seed | Check | Best update | Over the best constant guess | Over the blind control | Started |
    |---|---|---|---|---|---|---|
    | 1 | 1 | passed | 1,900 | 0.116 | 0.183 [0.100, 0.284] | 1,400 |
    | 1 | 2 | passed | 4,900 | 0.265 | 0.335 [0.211, 0.463] | 1,700 |
    | 1 | 3 | passed | 2,800 | 0.232 | 0.284 [0.204, 0.378] | 1,750 |
    | 2 | 1 | passed | 1,900 | 0.149 | 0.215 [0.141, 0.278] | 1,400 |
    | 2 | 2 | passed | 4,900 | 0.210 | 0.281 [0.187, 0.371] | 4,450 |
    | 2 | 3 | passed | 2,200 | 0.153 | 0.204 [0.134, 0.283] | 1,650 |

    *The critic after phase 1.* The check doesn't cover it. In 4 of the 6 its squared error on the judging
    recording is above a constant guess's 52.67 (53.34, 57.30, 55.74 and 52.96; the other two 49.27 and 50.37).
    The short phase 1 had the same problem in `lstm-kick` (55.01, 51.68, 54.01). `stack-kick`'s three critics
    are all below the constant (51.75, 39.31, 46.11), seed 1 by only 2%. This is one recording, of a person's
    play.
  - *What that means for PPO's start:* `lstm-kick` may start PPO with a critic that knows no more than the mean
    return. Its first advantages then say little about which states are better, so early updates are noisier
    until the critic has learned from the agent's own games. A pretrained actor with an untrained critic got
    worse in another setting (P5). The pull toward the phase 1 network is at its strongest then and should
    limit the damage. An early dip in `lstm-kick`'s curve could come from this, and it may count against the
    cell in the comparison with `stack-kick`. Neither has been tested here; the results must report both
    cells' critics beside `history_wins`.
  - *What the bar shows:* 6 of 6 still fits a true pass rate as low as about 60%. So the cell's own three
    phase 1s are trained fresh and must pass the same check, or the cell is held again.
  - *What it costs the comparison:* the two kickstarted cells now differ in phase 1 as well as in the network.
    `lstm-kick` gets 1M fewer steps of PPO and half as long a pull. `history_wins` compares them in 9 of its 18
    pairs, and the results must say so beside it.
  - *Evaluation:* `lstm-kick` has no 1M evaluation or clip, since phase 1 is still going then. Its phase 1
    network plays its 30 games at 1.5M.
- **2026-12-13, a new order for the runs (Zoey).** After seed 1 of `stack`, `lstm` and `stack-kick` comes the
  pilot above, then `lstm-kick` seed 1 if it may run. Seeds 2 of every cell follow, then seeds 3. Before them the
  user looks at the four seed 1 runs and decides whether to change the rest.
  - *Decided (Zoey, 2026-12-14, after seeing seed 1 of all four cells): the rest runs as planned.* Every cell
    keeps its seeds 2 and 3, every run goes to 10M steps, and no extra evaluations are played. Considered and
    turned down: dropping `stack`, and stopping seeds 2 and 3 at 7M.
  - *How it starts:* `launch/go-run-0d8a456.sh` resumes the run folder that holds the four seed 1 runs, after
    the `hold.json` that kept new runs from starting is deleted.
- **2026-12-15, `stack-kick` seed 2 goes on alone from 10M to 25M steps after the 12 runs (approved by Zoey,
  2026-12-15; the run was changed on 2026-12-16, next entry, before anything started).** No agent has cleared stage 1 in the 1,000 final games of the first 10 runs. The question is
  whether this recipe ever can.
  - *Exploratory, and outside the comparison:* it is one seed, picked because more of its games reach the boss
    with no ship lost (30 of 100) than any other run's. A clear shows that the recipe can do it, not how often it
    would. A failure doesn't show that it can't. The rule, the 2x2's results and their verdicts don't use it.
  - *What runs:* `extend/extend.py`, started by `extend/run-extend.sh`, with the runs' own src/ and lib/ at
    0d8a456, unchanged. It copies the run's folder, checks every file by SHA-256 and goes on from the 10M
    checkpoint in the copy, `D:\research\gunbird-2x2\extend-25M`. The original is only read.
  - *The same settings:* PPO, the reward, the sticky actions and the seeds don't change. The learning rate goes on
    down its line, from 1.5e-4 at 10M to 0 at 25M. The pull toward the phase 1 network ended at 2.5M and stays 0.
  - *The end is step 24,999,936,* the last whole rollout of the 25M schedule. "25M" below means that step.
  - *What a resume doesn't restore:* the games in progress. The 16 environments start new ones, as after any stop.
  - *Measured:* 10 games (seeds 1000 to 1009) every 1M steps, and 100 games (seeds 1000 to 1099) at 15M, 20M and
    25M, beside the 100 of 10M: stage clears, distance, score, games whose first ship reaches the boss, and
    ships left there. One game (seed 7) is recorded at every one of these steps.
  - *The boss fight:* the evaluations don't store its length. `extend/bossfight.py` plays the 100-game evaluations
    again, checks that each game ends as stored, and counts the agent steps each ship lasts at the boss and the
    points made there. Damage to the boss can't be measured: no RAM address of its health is known.
  - *How it is read, fixed before it starts,* first match wins:

    | Outcome | When | What follows |
    |---|---|---|
    | It clears reliably enough to measure | at least 5 stage clears in the 100 games at 25M | Longer RunPod runs, judged by how often they clear the stage |
    | It can clear, but rarely | at least 1 stage clear in the 300 games at 15M, 20M and 25M | Longer runs are worth it, but arms are still compared by distance and steps at the boss: 100 games can't tell rates this low apart |
    | It lasts longer but doesn't win | steps a ship lasts at the boss are higher at 25M than at 10M by over 2 standard errors of the difference | Tuning gamma and lambda matters more |
    | No progress | otherwise | More steps alone probably won't help; next would be practice that starts at the boss |

    The table needs all three 100-game sets and the replay. If one is missing and can't be made, the outcome is
    "not finished": no row applies, except that a clear in a set that was played still shows it can clear. Clears
    in the 10-game evaluations or in recorded games are reported, but don't count here.

  - *Time:* about 9 hours: 8.5 of training at 500 steps a second, and the last games and the replay. The 12 runs are
    projected to end at 4,831 of the 5,760 minutes. The extension's training and evaluations stop
    for good at 900 minutes. The GPU test, the copy and the replay come on top, about 20 to 30 minutes. So both
    stay inside the budget, with nothing to spare in the worst case. The other stops are the runs' own.
- **2026-12-16, the run that goes on to 25M is `lstm-kick` seed 3, not `stack-kick` seed 2 (Zoey, 2026-12-16, after
  seeing the 2x2's results).** Everything in the entry above holds for it, except what this entry changes.
  The question is now whether `lstm-kick` ever can clear stage 1.
  - *Why:* it brings the most ships to the boss. All 3 ships get there in 64 of its 100 final games, against 30 for
    `stack-kick` seed 2, and 262 ships in all against 223. When `stack-kick` seed 2 was picked, this run hadn't finished.
  - *What the pick costs:* it was made by hand, after the results, and it is the best of 12 runs. Part of its lead
    may be luck, and the other two `lstm-kick` runs don't share it. So the result says what this one
    run can do, not what the recipe does.
  - *Its ships don't last longer at the boss.* From the replays at 10M, a ship lasts 255.8 agent steps there (standard
    error 6.7), against 268.3 (6.9) for `stack-kick` seed 2. It gets more tries at the boss, not better ones.
  - *The baseline* is its own 100 games at 10M: 0 stage clears, 255.8 agent steps a ship at the boss, 22,206 points a
    game made there. The replay gave all 100 games exactly as stored. The outcome table above is unchanged and is read
    against these numbers.
  - *What differs for this cell:* the LSTM has its LayerNorm, and phase 1 took 1,499,136 steps. The learning rate is on
    the same line (1.5e-4 at 10M, 0 at the end), and the pull has been 0 since step 2,502,656. A resume starts new
    games with an empty LSTM memory, as every new game does.
  - *Late bosses:* a bomb that is still going off can hold the boss back while the distance clock runs on
    (results.md, "Deviations"). `summary.json` counts those games beside each distance. The outcome table doesn't
    use distance, and the steps at the boss are counted from its entrance.
  - *Time:* this run trained at 392 steps a second from 3M to 10M, so 15M more take about 640 minutes, or 680 at the
    slowest speed it had for 1M steps (367). The last games take about 6 more. That leaves over 200 of the 900 minutes.
    The GPU test, the copy and the replay come on top, about 30 minutes. The 2x2 used 4,644 of the 5,760 minutes, so
    even the full 900 fit.
- **2026-12-17, the extension's boss replay ran on the Mac.** The run ended as planned, but the replay's process
  pool crashed twice on TheaterPC. The same `extend/bossfight.py` then replayed the four 100-game sets on the Mac's
  CPU, where the 10M baseline came from. The outcome table and its measures didn't change. Results:
  [extend/results.md](extend/results.md).
- **2026-12-13, wording and checks (code review 1).**
  - *Extra ships:* a ship the game gives as a bonus counts like the first 3, so a game's distance is the mean
    over all its ships. `games.csv` lists them all.
  - *Two at once on the GPU:* the smoke compares whole runs bit for bit on the CPU. On the GPU it compares
    phase 1 only, within 0.00005, because GPU runs don't repeat exactly (P7), and a planted run on other recordings must be found. The kernels stay PyTorch's
    defaults, and `results.json` records them.
