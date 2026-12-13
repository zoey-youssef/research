---
id: 2026-12-12-reward-sign-smoke
title: reward-sign-smoke - 3M steps of Gunbird with a reward of +1 per score rise, -1 per ship lost, +1 per stage
claims: []
assumptions: [schulman2017proximal#A1, schulman2017proximal#A2, schulman2017proximal#A3, schulman2017proximal#A4, schulman2017proximal#A5, schulman2017proximal#A6]
status: approved
gpu: yes
budget_wall_min: 200
budget_downloads_mb: 100
ci_smoke: true
ci_smoke_args: --device cpu --ram-cap-gb 1.2
uses_lib: [gthrl, gthrun]
approved: supervisor-for-Zoey 2026-12-13
---

# reward-sign-smoke - 3M steps of Gunbird with a reward of +1 per score rise, -1 per ship lost, +1 per stage

`2026-12-09-first-loop` ("the pilot" below) and its continuation to 25M steps ended **stalled**: the
agent learned to die later, but its 30-game evaluations at 10M and 25M averaged no more points than
random play. Their reward made one lost ship worth 100,000 points. This plan trains the same agent for 3M steps with one new reward,
designed by the user, and asks whether it is worth carrying into the next experiment, a 2x2 of
{4 stacked frames, LSTM} x {no kickstart, imitation kickstart}.

**Approved by the supervisor** on 2026-12-13 under the user's standing OK for this smoke test, with one
change: a lost ship also wins over a stage clear in the same step ("The reward"). The recommended
options below were accepted.

**For the user to choose at approval** (the plan is written for the recommended options):

| Choice | Recommended | Alternatives |
|---|---|---|
| Length | **3M steps**: 1.6 h of training, 3.3 h in all | 2M: 2.8 h in all, but the pilot had hardly changed by then |
| Bombs | **Count bomb presses**, an upper bound on bombs used; keep the recordings so the true count can be added | Find the bomb stock in RAM first: a harness change, with its own merge |
| Reproduction | **None**, results marked exploratory | A second run: 200 minutes more |

## Hypothesis

We expect the agent to score more than random play within 3M steps, which the pilot's agent
hadn't done at 10M or at 25M. The new reward pays for every scoring step, and those are common: in the user's
own recorded play the score rises on 5.1% of steps, about 17 times per ship lost. Under the
pilot's reward, points were 6% of the reward's magnitude.

We have no expectation about survival, which is the main risk. A lost ship costs as much as one
score rise earns, so the direct penalty is small. What should still teach survival is that a dead
ship scores nothing (P6).

No paper's claim is tested: this is one seed of one arm.

## Premises

- P1: DQN's Atari training clips rewards to +1, 0 or -1, and its authors note this can hurt a game where reward sizes matter [[mnih2015human#C2]]
- P2: Whether rewards are clipped changes what an agent learns to do, and neither choice always scores more, as Ms. Pac-Man and Time Pilot show for Double DQN [[vanhasselt2016magnitude#C11]] (prior: we assume this carries over to PPO on Gunbird)
- P3: One seed cannot say what a reward does in general, since even averages over 5 seeds can mislead [[henderson2018matters#C6]] (prior: shown for TRPO on HalfCheetah, assumed for PPO on Gunbird)
- P4: Fixed seeds do not make GPU training runs repeat [[agarwal2021deep#C15]] (prior: shown for JAX on Atari 100k, assumed for our PyTorch runs)
- P5: Score rises are frequent enough to learn from, on 2,763 of 54,121 steps in the user's recorded play against 166 steps that lose a ship (prior: counted from the demonstration set's labels, not measured for an agent)
- P6: Losing a ship costs the agent its future score as well as the penalty, so no larger penalty is needed (prior: the user's judgement of 2026-12-13)
- P7: The agent can learn the cost of a bomb by itself, so the reward has no bomb term (prior: the user's decision of 2026-12-13)
- P8: The pilot's first 3M steps stand for the old reward (prior: one seed, with the same code, harness and settings as this run)
- P9: Training runs at the pilot's speed, 5,755 s for its first 3,000,320 steps (prior: measured in first-loop on the same machine)

## Success criteria

No claim is tested, so there are no verdict lines. The rule below is fixed now, and `results.md`
records the outcome it gives. It reads the game's own numbers, never the training reward.

The metrics come from the **final evaluation**: the 3M checkpoint plays 100 games on one credit,
environment seeds 1000 to 1099.

- `score_mean`, `frames_mean`: the mean raw game score, and the mean emulated frames per game
  (the reset's included, as in the pilot).
- `past_stage1_rate`: the share of games that clear at least one stage.

**Rule**, first match wins:

| Outcome | When | What follows |
|---|---|---|
| **carry** | `past_stage1_rate` >= 0.05, or `score_mean` >= 26,058 and `frames_mean` >= 4,438 | Propose the 2x2 with this reward |
| **drop** | `score_mean` < 20,846 or `frames_mean` < 3,994 | Don't use this reward; rethink it with the user |
| **unclear** | otherwise | The user decides. The suggestion will be to train this run on to 10M (about 3.7 h more) |

| | Random play (100 games) | The pilot, 2M to 3M (945 training games) | Carry needs |
|---|---|---|---|
| Score per game | 20,846 | 18,642 | 26,058 (1.25 times random) |
| Frames per game | 4,438 | 5,142 | 4,438 (random's) |

- **The score bar is out of reach of luck in the games played.** Scores vary by about 5,500 to
  6,700 points between games, so the bar is about 6 standard errors above random play over 100
  games each. It is also 40% above the pilot at the same age. It doesn't cover the luck of
  training (P3).
- **The frames bar asks only that the agent doesn't die sooner than random play.** It is below the
  pilot's 5,142 on purpose: the pilot's reward paid for little except survival.
- **Drop** means no better than random at scoring, or dying at least 10% sooner than random.
- **Stages are in the rule because the 2x2 is judged on distance.** We expect 0 here: the pilot
  cleared stage 1 in 2 of 16,903 training games in 25M steps.
- "Carry" means worth testing further. It doesn't show that this reward is better in general (P3).

- tolerance score_mean: 40%
- tolerance frames_mean: 20%
- tolerance past_stage1_rate: 0.2

The tolerances would apply only if the user asks for a reproduction, and are wide because of P4.

## Method

### The reward

Each agent step (4 emulated frames) gives:

| What happens in the step | Reward |
|---|---|
| A ship is lost, whatever else happens | -1 |
| No ship is lost, and the score rises by any amount | +1 |
| No ship is lost, and a stage is cleared | +1, added to the score rise's |
| None of these | 0 |

**A lost ship wins over everything else in its step.** With a score rise the step gives -1, not 0
(the user, 2026-12-13). That is rare: 2 of 54,121 steps of the user's recorded play. With a stage
clear it also gives -1 (changed at approval). That never happened in the user's play (21 stage
clears).

A stage clear with a score rise and no lost ship gives +2.

There is no bomb term and no larger penalty for a death (P6, P7). The trainer's own reward clipping
stays off, as in the pilot: it would turn +2 into +1.

**What to watch for:**

- *Small targets.* A 200-point enemy is worth as much as a 10,000-point bonus, so the agent may
  hunt whatever is easiest to hit (P1, P2).
- *Larger returns.* Discounted returns will be several units instead of a fraction of one. PPO's
  value loss and shared gradient limit depend on that scale. `results.md` reports explained
  variance, approximate KL and clip fraction beside the pilot's.

### Where the reward lives

**In `lib/gthrl`, as a small subclass of the harness's `GameReward`** (a new
`lib/gthrl/rewards.py`). The harness keeps deciding what counts as a stage cleared, a ship lost and
a point gained. The subclass adds two counts, both 0 on a step that loses a ship: `score_rise`, 1 when
points were gained, and `stage_bonus`, the stages cleared. The reward is then still a weighted sum,
with the weights as required arguments:

| Term | `stage_bonus` | `life_loss` | `score_rise` | `stage_clear`, `score` |
|---|---|---|---|---|
| Weight | 1 | -1 | 1 | 0 (logged only) |

| Option | For | Against |
|---|---|---|
| **`lib/gthrl` subclass (recommended)** | No counting rule is duplicated. The 2x2 can import it. The harness stays at the pilot's commit, so only the reward differs from the pilot. The per-term logs work unchanged | The reward isn't visible in `game.toml` |
| A harness `[reward]` option | Every harness user could select it | Needs a change to the config format, its docs and tests, and a separate merge. A game has one `[reward]` table, so switching Gunbird's would change the reward first-loop's code checks for. All that for a reward we may drop |
| A function in this experiment's `src/` | Smallest change | The 2x2 would copy it |

If the reward is carried and proves itself in the 2x2, moving it into the harness is worth
proposing then. `lib/gthrl` changes in this branch, in a commit of its own with its tests, and
`uses_lib` fingerprints it.

### What runs

```mermaid
flowchart TD
  C["checks (src/checks)"] --> S["baselines: random play and the pilot's 3M snapshot,<br/>100 games each"]
  S -->|"games differ from the recorded ones"| B["stop: blocked"]
  S -->|"same"| T["train 0 to 3M with the new reward,<br/>snapshot, 5 games and a clip every 1M"]
  T --> E["final evaluation: 100 games, clip"]
  E --> R["rule: carry, drop or unclear.<br/>results.json, results.md"]
```

1. **Baselines.** The pilot only played 5 games at 3M, too few to compare with.
   - Its 3M snapshot plays the final evaluation's 100 games. Seeds 1000 to 1004 must match the
     pilot's recorded games exactly. The file is
     `D:\research\checkpoints\first-loop\impala-stack4-seed1\snapshots\3000000.pt`, SHA-256
     `009d5af0f1e1005819d4708b789ecbb47b29e88f45d98d5babac2eb334ab3f41`, read and never written.
   - Random play repeats its 100 games (seeds 5000 to 5099), which must match the continuation's
     `games.csv`.
   - A difference means the emulator or the evaluator changed, and the run stops as `blocked`.
     These two runs also give the bomb counts that nobody recorded at the time.
2. **Training**, 3,000,320 steps from scratch: the pilot's `impala-stack4` at seed 1.
3. **Final evaluation** of the 3M checkpoint.

**Settings are the pilot's**, as its plan.md describes: IMPALA CNN, 4 stacked grey 112x160 frames,
frameskip 4, gamma 0.995, sticky actions 0.25, 36 actions, one credit, 16 environments in two
overlapped groups, and the same PPO values. The learning rate also follows the pilot's 25M-step
schedule, so at 3M it has only fallen from 2.5e-4 to 2.2e-4. A schedule ending at 3M would be a
second difference from the pilot. It also leaves a checkpoint that can be trained on.

**Why 3M.** From 1M to 2M the pilot's games were only 13% longer than random play's, so stopping at
2M gives little to compare. 3M costs 32 minutes more, and is still under a third of a 2x2 run. A reward that
learns slowly may come out `unclear` at 3M; that outcome exists for this case.

### Is the comparison with the pilot fair?

**Fair for a smoke test, not as evidence that one reward beats the other.**

- *The same:* the seed, starting weights, settings, learning-rate schedule, harness commit,
  machine, evaluation games, and the training code. `lib/gthrl` has changed since the pilot only
  by added demonstration tools, and by this plan's reward.
- *Different:* the reward, which is the point.
- *Not covered:* the luck of training. The same seed doesn't pair the two runs, because they play
  different games from the first update on, and a GPU run wouldn't repeat anyway (P4). How much
  Gunbird runs differ between seeds has never been measured. So the rule asks for a large margin,
  and is set against random play first.
- Training rewards are never compared, since the two have different units.

### What is measured

Each number is given for random play, the pilot at 3M, and this run at 3M:

| Measure | Source |
|---|---|
| Score, frames, stages cleared, share of games past stage 1 | 100 games each |
| Ships lost per 10,000 steps, points per 1,000 steps | 100 games each |
| Bomb presses per game | 100 games each, from the recordings |
| The same without bombs, per 500,000 steps from 0 to 3M | training games, this run beside the pilot's log |

Means get 95% percentile bootstrap intervals over the games (10,000 resamples, seed 0), and so do
the differences from the pilot and from random play. They cover the luck of 100 games with one
checkpoint, not the luck of training. Also recorded: each reward term's count and share, entropy,
explained variance, approximate KL, clip fraction, and shot presses against holds.

**Bombs.** The harness doesn't map Gunbird's bomb stock, so no log can say that a bomb went off. Every
evaluation game is recorded (about 15 KB each), and a bomb press is a frame where the bomb button
goes down in the inputs the game received, sticky actions included. This is an **upper bound**:
a press with no bombs left, or while one is already going off, does nothing. `results.md` calls
them presses, not bombs used. Once the harness maps the bomb stock, replaying the kept recordings
gives the true count without playing again.

**Clips and progress page.** As in the pilot: one recorded game (seed 7) and its MP4 at 1M, 2M and
3M, and the same progress files. Clips and recordings show ROM output and are never committed.

### When it stops early

No stop for poor play: the run is 1.6 hours of training. It stops and reports when a baseline or
load check fails, a loss or weight is no longer finite, the memory guard trips (26 GB cap;
resumable), or the wall clock reaches twice the budget.

### What this means for the 2x2

The 2x2 was going to reuse the pilot's first 10M steps as one of its two seeds for {4 stacked frames,
no kickstart}. With a new reward it can't: every cell must share one reward.

- **Cost: one more 10M run, about 5.3 hours** on TheaterPC (the pilot took 19,114 s). The 2x2
  becomes 8 new runs instead of 7.
- This run could supply part of it: going on from 3M to 10M takes about 3.7 hours, which saves 1.6.
  We recommend against it. This seed would be in the 2x2 because it passed a bar, which favours
  its cell, and its learning rate follows a 25M schedule.
- The user's recorded play needs no new export: its labels store stages, ships and points per
  step, so the new reward can be computed from them.

### Code

`src/` holds only what this plan changes. The overlapped trainer, the policy, the evaluation job and the
checks that stay the same are imported from `2026-12-12-first-loop-continue`'s `src/`, which is
frozen. The run refuses to start unless that folder is byte-for-byte the recorded one, so this
experiment's own fingerprint covers it. Modules that need a change (the environments, the stages,
the results, the rule, the progress files) are adapted copies. The shared parts should move into
`lib/gthrl` before the 2x2, as a task of its own. Nothing is vendored, and no domain-repo code is
needed.

### Assumptions

[[schulman2017proximal#A1]] to [[schulman2017proximal#A6]] (on-policy data, a stochastic policy,
GAE over fixed segments, minibatch Adam epochs, the clipped objective, parallel actors) are
**met**: `gthrl.ppo` is CleanRL's PPO, as in the pilot. The papers behind P1 to P4 used other
algorithms or games (Atari or MuJoCo), so those premises are borrowed outside their conditions. No
bar is computed from them.

### Correctness checks

In `lib/gthrl/tests`, with the reward: every combination of score rise, lost ship and stage clear
gives the table's value.

In `src/checks/`, run first by `./run.sh` and `./run.sh --smoke`:

- `check_reward`, rewritten:
  - *Table:* the 8 combinations of score rise, lost ship and stage clear, written out by hand. **A
    score rise with a lost ship gives -1, and so does a stage clear with a lost ship.** Rises of 200 and 10,000 points both give +1.
  - *Hypothesis* (derandomised): on random pairs of RAM readings, the reward equals the table's rule
    applied to the harness's own counts.
  - *Test core:* a played game's rewards equal its weighted terms, and include at least one step
    with both a score rise and a lost ship.
  - *Planted mistakes:* a version that sums the terms (0 for that step) and one that pays by size
    must both fail.
- `check_bombs`, new: on recorded test-core games with known inputs, the count of bomb presses is
  right for a tap, a hold and a press repeated by a sticky action.
- `check_rule`, rewritten (table): each outcome, with values on and just under every boundary.
- `check_baseline`, new: a changed game, a missing game and a wrong file hash are each refused.
- Unchanged from the continuation, or adapted to this run's lengths: `check_actions`, `check_protocol`, `check_overlap`, `check_evaluator`, `check_progress`,
  `check_curve`, `check_restart`, `check_spawn`.

No custom loss or gradient is written, so no finite-difference check applies.

**Smoke:** on the CPU with the harness's test core and no ROM, a tiny run goes through every stage
above, including a failed baseline check, a kill and `--resume`, a memory-guard trip and a
non-finite loss. Its entry point will need arguments in CI (`--device cpu --ram-cap-gb 1.2`).
`ci_smoke_args` is added to this file with the code, because the untouched scaffold takes none.
Before the full run, the checks, the smoke and `lib/gthrl/check.sh --cuda` run on TheaterPC's GPU.

### Where it runs

TheaterPC (RTX 3080), from a bundle clone, through the launcher with a resume command, Windows
updates paused, 26 GB memory cap. Afterwards the checkpoint, snapshots, recordings, clips,
evaluations and logs are copied to `D:\research\checkpoints\reward-sign-smoke\` and checked by
SHA-256.

## Budget

| Item | Minutes |
|---|---|
| Setup on TheaterPC: clone, venv, harness build, CUDA checks and smoke | 60 |
| Baselines: 200 games of about 4,400 to 5,200 frames | 15 |
| Training, 3M steps at the pilot's speed (P9) | 96 |
| Margin of 5% for longer games | 5 |
| Final evaluation of 100 games, up to twice as long, and the clip | 15 |
| Results, copying and checking files | 9 |
| **The run's share** | **200 (3.3 h)** |
| The reproduction's share | 0 |

The evaluation times come from the pilot's gate, which played 30 games of 7,445 frames in 148 s.

**Reproduction: none planned**, so `budget_wall_min` covers the run alone. The results are recorded
with `exploratory: true`, from a clean tree, as for the pilot's continuation. With no claim under
test, nothing in the KB rests on them, and the 2x2's fresh seeds will test the reward again. The
approval should confirm this. A reproduction would add 200 minutes (400 in all) and 100 MB, and
would be a new sample, not a repeat (P4).

**Downloads:** 100 MB at most, for small wheels and crates if a cache is cold. CUDA PyTorch is
already in TheaterPC's cache. If it weren't (about 2.9 GB), the run would stop before downloading it.

**GPU:** needed for PPO's updates and the policy's forward passes. TheaterPC's slot is held for the
whole run.
