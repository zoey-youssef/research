---
id: 2026-12-12-first-loop-continue
title: first-loop-continue - train first-loop's Gunbird pilot on from 10M to 25M steps, unchanged
claims: []
assumptions: [schulman2017proximal#A1, schulman2017proximal#A2, schulman2017proximal#A3, schulman2017proximal#A4, schulman2017proximal#A5, schulman2017proximal#A6]
status: approved
gpu: yes
budget_wall_min: 580
budget_downloads_mb: 100
ci_smoke: true
ci_smoke_args: --device cpu --ram-cap-gb 1.2
uses_lib: [gthrl, gthrun]
approved: Zoey 2026-12-12
---

# first-loop-continue - train first-loop's Gunbird pilot on from 10M to 25M steps, unchanged

`2026-12-09-first-loop` ("first-loop" below) stopped at its 10M-step gate: the pilot,
`impala-stack4` seed 1, survived longer than random play but scored less. The user, 2026-12-12:
"surviving longer is potentially a good thing- as the highest scores will eventually come from
playing the whole game. [...] let's keep training and see what happens." This plan resumes that
one run from its 10M checkpoint and finishes the 25M steps it was set up for.

**For the user to choose at approval** (the plan is written for the recommended options):

| Choice | Recommended | Alternatives |
|---|---|---|
| How far | **25M**, where the run's learning-rate schedule ends: 8.0 h of training, 9.7 h in all | 50M, about 24 h in all; 100M, about 51 h in all. Both need a new schedule ("How far to train") |
| What changes | **Nothing** | Smaller PPO updates ("Whether to change anything") |
| Reproduction | **None**, results marked exploratory | A second run from the same checkpoint: 9.7 h more |

## Hypothesis

The pilot was still changing at 10M: from its first to its last million steps, lives lost per
10,000 steps fell from 31.7 to 18.3. We expect survival to go on improving to 25M. We have no
expectation about two other things, which are the reason to look:

1. **Does it reach stage 2?** No game of the pilot cleared a stage (8,052 training games and the
   gate's 30), so the stage bonus has never been felt. The longest training game lasted 9,924
   frames; a stage is roughly 12,000 (P5).
2. **Does the score come back?** Points per 1,000 steps fell from 20,125 to 9,074 over the pilot.
   If the user's idea is right, the score recovers once games get long enough. If the reward pays
   mainly for delaying deaths, as first-loop's results.md suggests, it may not.

No paper's claim is tested: this is one seed of one arm.

## Premises

- P1: 10M agent steps, where the pilot stopped, is 40M frames, the length of PPO's reported Atari runs [[schulman2017proximal#C14]], so going on to 25M gives Gunbird 2.5 times that budget
- P2: Learning-rate annealing is one of the PPO details that significantly change final rewards on two MuJoCo tasks [[engstrom2020implementation#C2]], so changing the schedule would be a change to the method (prior: we assume this carries over to Gunbird)
- P3: One seed cannot say what the method does in general, since even averages over 5 seeds can mislead [[henderson2018matters#C6]]
- P4: Fixed seeds do not make GPU training runs repeat [[agarwal2021deep#C15]], so a second run from the same checkpoint would be a new sample (prior: shown for JAX on Atari 100k, assumed for our PyTorch runs)
- P5: A Gunbird stage lasts roughly 12,000 emulated frames (prior: the harness's whole-game test reaches the ending at about 172,000 frames over 14 stages, and single stages were not measured)
- P6: The highest scores come from playing the whole game, so longer survival is worth pursuing even while the score is low (prior: the user's judgement of 2026-12-12)
- P7: Training runs at the pilot's speed, 19,114 s for 10,000,384 steps with the evaluator beside it (prior: measured in first-loop on the same machine)
- P8: Nothing in the pilot was broken: at 10M the explained variance was 0.78, and entropy and lives lost were still falling (prior: first-loop's logs)

## Success criteria

No claim is tested, so there are no verdict lines. The decision rule below is fixed now, and
`results.md` records the outcome it gives.

The metrics come from the **final evaluation**: the 25M checkpoint plays 30 games on one credit,
environment seeds 1000 to 1029, exactly as first-loop's gate did at 10M.

- `score_mean`, `frames_mean`: the mean game score, and the mean emulated frames per game (the
  reset's boot and no-op frames included, as in first-loop).
- `past_stage1_rate`: the share of games that clear at least one stage.

**Rule**, first match wins:

| Outcome | When | What follows |
|---|---|---|
| **learned** | `frames_mean` >= 8,876 and `score_mean` >= 41,692 | Propose the next step from this checkpoint: first-loop's other arms, or training on |
| **progressing** | not learned, and `frames_mean` >= 8,876 or `past_stage1_rate` >= 0.1 | Propose a longer continuation, with a new learning-rate schedule and a budget of its own |
| **stalled** | otherwise | Stop training this setup; rethink the reward and the update size first |

- **Learned is first-loop's bar, unchanged**: both means at least twice random play's (4,438
  frames and 20,846 points over 100 games), and the score above random's mean plus two standard
  deviations (31,807), which twice the mean already implies here.
- **Progressing** is the user's view of survival as a rule: the survival half of that bar, or
  a stage cleared in at least 3 of the 30 games. The survival half asks for 19% more frames than
  the 7,445 at 10M. That gain is far outside the noise of 30 games (standard error 154 frames at 10M).
- The rule speaks about **this run only** (P3). Every outcome leads to a proposal or a stop, never
  to more training without the user's OK.

- tolerance score_mean: 40%
- tolerance frames_mean: 20%
- tolerance past_stage1_rate: 0.2

The tolerances would apply only if the user asks for a reproduction, and are wide because of P4.

## Method

### What is resumed

- **Checkpoint:** `D:\research\checkpoints\first-loop\impala-stack4-seed1\checkpoint.pt` on
  TheaterPC, SHA-256 `9883ced0db377485d6aaa95e34c486c2335820f328ea767ee940186c687a4571`: step
  10,000,384, iteration 4,883 of 12,207. It holds the weights, Adam's state, the random states and
  the 25M schedule's position. The run copies it into its own `runs/` and refuses another hash.
  The original is never written to.
- The pilot's `curve.jsonl` and `episodes.jsonl` are copied with it, so the curves run from 0 to
  25M without a gap.
- **What a resume doesn't restore:** the emulators. The 16 environments start new games at 10M, as
  after any reboot.
- The checkpoint is an input that `run.sh` can't remake. It comes from first-loop's pilot
  (about 362 minutes, and P4 says a rerun would differ), so it must stay on D:.

### What runs

```mermaid
flowchart TD
  C["checks (src/checks)"] --> S["start checks: checkpoint hash,<br/>random play and the 10M games replayed"]
  S -->|"any difference"| B["stop: blocked"]
  S -->|"same as first-loop"| T["train 10M to 25M,<br/>5-game evaluation and clip every 1M"]
  T --> E["final evaluation: 30 games, clip"]
  E --> R["rule: learned, progressing or stalled.<br/>results.json, results.md"]
```

1. **Start checks.** Two evaluations from first-loop are replayed with the same seeds: the 100
   random games (means against `random.json`) and the gate's 30 games from the 10M snapshot (game
   by game against `gate.json`). Evaluation runs on the CPU with fixed seeds, so both should match
   exactly. A difference means the emulator, the evaluator or the weights aren't what they were,
   and the run stops as `blocked`. The random games' rows are kept this time: first-loop saved only
   their means, so random play's game lengths and lives lost per 10,000 steps were unknown.
2. **Training**, 14,999,552 more steps, to 24,999,936 (the last whole rollout of 25M).
3. **Final evaluation** at the end.

Everything that affects learning is first-loop's, as its plan.md describes: the arm (IMPALA CNN, 4
stacked grey 112x160 frames), PPO settings, gamma 0.995, the reward (stage clear +1, life lost
-1, 0.00001 per point), one credit, sticky actions 0.25, 36 actions, 16 environments in two
overlapped groups, `spin_wait` 0, seed 1. The learning rate goes on from 1.5e-4, 60% of its
starting value, down to 0 at 25M.

### What is measured

Each number is reported beside its 10M value:

| Measure | At 10M | Source at 25M |
|---|---|---|
| Score per game | 15,780 | 30-game evaluation |
| Frames per game | 7,445 | 30-game evaluation |
| Stage reached: mean stages cleared, share of games past stage 1 | 0 and 0 | 30-game evaluation |
| Lives lost per 10,000 steps | 18.4 | 30-game evaluation |
| The same four per million steps | score 14,893, frames 7,427, stages 0, lives 18.3 (9M to 10M) | training games |

`score_mean` and `frames_mean` get 95% percentile bootstrap intervals over the games (10,000
resamples, seed 0). They cover the luck of 30 games with this checkpoint, not the luck of
training (P3). Also recorded, as in first-loop: each reward term's share, entropy, explained
variance, approximate KL, clip fraction, points per 1,000 steps, and shot presses against holds.
`results.md` also gives frames without the reset's (about 911 a game at 10M), since including
them understates the ratio to random play.

**Snapshots, evaluations, clips.** The pilot's routine continues: every 1M steps, a snapshot, a
5-game evaluation (seeds 1000 to 1004) and one recorded game (seed 7) with its MP4, on the CPU
beside training. That gives 15 more clips, 11M to 25M. The load check and the rule for
skipping a late 5-game evaluation are first-loop's. The 5-game evaluations are too noisy to judge
by; the training games (about 600 per million steps) show the trend.

**Progress page.** The run writes the same files in the same format (`status.json`, curve, clip
index, clips), so the page needs only the new folder. The percentage counts from 0 to 25M, so it
starts at 40%. Clips and recordings show ROM output and are never committed.

### When it stops early

- **No stop for poor play before 25M.** The whole continuation is 8 hours, and "see what happens"
  is the question, so a dip is left to run.
- **It stops and reports** when a start check or load check fails, a loss or weight is no longer
  finite, the memory guard trips (26 GB cap; resumable), or the wall clock reaches twice the
  budget.
- **At 25M it always stops.** The learning rate is 0 there, so going on needs a new schedule and a
  new approval.

### How far to train

| Option | Extra steps | Training | Whole run | Learning rate |
|---|---|---|---|---|
| **25M (recommended)** | 15M | 8.0 h | 9.7 h | The run's own schedule, 1.5e-4 to 0. Nothing changes |
| 50M | 40M | 21.2 h | about 24 h | New: 1.5e-4 at 10M, falling to 0 at 50M |
| 100M | 90M | 47.8 h | about 51 h | New: 1.5e-4 at 10M, falling to 0 at 100M |

25M is the only option that is the same run, only longer, and it is the cheapest look. Its
weakness is that the learning rate shrinks to 0, so a curve that flattens near 25M may be the
schedule and not the method's limit; `results.md` must say so if it happens. Going to 50M or 100M
directly avoids that and gives long games more time to appear, but spends 2.5 to 5 times as much
before anyone has seen whether survival keeps improving. Extending after 25M is still possible,
by raising the learning rate again from the 25M checkpoint. The 50M and 100M options also need a
small change so the checkpoint can be loaded under another schedule, which the trainer refuses today.

### Whether to change anything

**Recommended: no.** first-loop's write-up flagged large updates: a mean clip fraction of 0.26 to
0.37, and a mean approximate KL of 0.019 to 0.028 after the first million steps. That is a reason
to watch them, not evidence that something is broken (P8). For scale, PPO's own paper shows a KL
of about 0.02 after one update, on a different task ([[schulman2017proximal#C10]]). The shrinking
learning rate should also make the updates smaller as the run goes on.

- *Smaller updates* (2 epochs instead of 4, or a KL limit) could help. With one run and no
  unchanged run beside it, though, we couldn't tell that change's effect from more training.
- *The reward and a tap action for the shot*, the other two ideas in first-loop's notes, change the
  task itself. They belong in the plan that follows a **stalled** outcome.

### Code

`src/` starts as a **copy** of first-loop's `src/`, changed only for this plan: one run, the start
checks, no measure stage or gate, snapshots every 1M to the end, and the rule above. It is a
copy because first-loop is a finished record whose `inputs` fingerprint must not change, and
because code imported from its folder wouldn't be covered by this experiment's own fingerprint.
`lib/gthrl` and `lib/gthrun` are used as they are, at the same versions the pilot ran (their git
trees equal those in first-loop's `results.json`). Nothing is vendored, and no domain-repo code is
needed.

### Assumptions

[[schulman2017proximal#A1]] to [[schulman2017proximal#A6]] (on-policy data, a stochastic policy,
GAE over fixed segments, minibatch Adam epochs, the clipped objective, parallel actors) are
**met**: `gthrl.ppo` is CleanRL's PPO, as in first-loop.

### Correctness checks

Run first by `./run.sh` and `./run.sh --smoke`:

- Copied from first-loop: `check_reward` (Hypothesis), `check_actions` (exhaustive),
  `check_protocol`, `check_overlap`, `check_evaluator`, `check_progress`, `check_spawn`.
- New, `check_continue`: on the test core, a run saved part-way and resumed through this
  experiment's start path has the iteration, step, weights, Adam state, settings and next learning
  rate of the saved run; a wrong hash, seed or schedule is refused; the source file is unchanged.
- New, `check_rule` (table): each outcome of the rule, with values on and just under every
  boundary.

No custom loss or gradient is written, so no finite-difference check applies.

**Smoke:** on the CPU with the harness's test core and no ROM, it trains a tiny run, saves it,
continues it through every stage above (start checks passing and failing, a kill and `--resume`, a
memory-guard trip, a non-finite loss) and writes results. Like first-loop's, the entry point will
need arguments in CI (`--device cpu --ram-cap-gb 1.2`). `ci_smoke_args` is added to this file with
the code, because the untouched scaffold takes none. Before the full run, the checks, the smoke
and `lib/gthrl/check.sh --cuda` run on TheaterPC's GPU.

### Where it runs

TheaterPC (RTX 3080), from a bundle clone, through the launcher with a resume command, Windows
updates paused, 26 GB memory cap. Afterwards the final checkpoint, snapshots, recordings, clips,
evaluations and logs are copied to `D:\research\checkpoints\first-loop-continue\` and checked by
SHA-256.

## Budget

| Item | Minutes |
|---|---|
| Training, 15M steps at the pilot's 523 steps/s (P7: 5.3 h per 10M) | 478 |
| Margin of 5%: longer games make the evaluations beside training longer | 24 |
| Setup on TheaterPC: clone, venv, harness build, CUDA checks and smoke | 60 |
| Start checks: 100 random games and the 10M gate's 30 games (the gate took 2.5 min) | 8 |
| Final evaluation and clip | 10 |
| **The run's share** | **580 (9.7 h)** |
| The reproduction's share | 0 |

**Reproduction: none planned**, so `budget_wall_min` covers the run alone. The user said "no need
to reproduce" about the pilot, and this plan assumes the same here; the approval should confirm
it. The results are recorded with `exploratory: true`, from a clean tree. With no claim under test,
nothing in the KB rests on them. A reproduction would be another 580 minutes, for 1,160 in
all, and would be a second sample from the same checkpoint and not a repeat (P4).

**Downloads:** 100 MB at most, for small wheels and crates if a cache is cold. first-loop used
about 25 MB. CUDA PyTorch is already in TheaterPC's cache; if it weren't (about 2.9 GB), the run
would stop before downloading it.

**GPU:** needed for PPO's updates and the policy's forward passes. TheaterPC's slot is held for
the whole run.

**The other lengths,** computed the same way: 50M is about 1,420 minutes (24 h) and 100M about
3,090 (51 h). Choosing one changes `budget_wall_min`, the schedule and the step counts above.
