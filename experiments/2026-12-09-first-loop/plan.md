---
id: 2026-12-09-first-loop
title: first-loop - can PPO from pixels learn Gunbird on one credit, and do encoder depth and history matter
claims: [espeholt2018impala#C10, hausknecht2015deep#C4]
assumptions: [espeholt2018impala#A3, espeholt2018impala#A4, espeholt2018impala#A5, espeholt2018impala#A6, espeholt2018impala#A7, hausknecht2015deep#A1, hausknecht2015deep#A2, hausknecht2015deep#A3, hausknecht2015deep#A4, hausknecht2015deep#A5, hausknecht2015deep#A6, schulman2017proximal#A1, schulman2017proximal#A2, schulman2017proximal#A3, schulman2017proximal#A4, schulman2017proximal#A5, schulman2017proximal#A6, cobbe2020procedural#A1, cobbe2020procedural#A2, cobbe2020procedural#A3, cobbe2020procedural#A7]
status: done
gpu: yes
budget_wall_min: 8740
budget_downloads_mb: 300
ci_smoke: true
ci_smoke_args: --device cpu --ram-cap-gb 1.2
uses_lib: [gthrl, gthrun]
approved: Zoey 2026-12-09
---

# first-loop - can PPO from pixels learn Gunbird on one credit, and do encoder depth and history matter

## Hypothesis

No policy of ours has been trained on a shmup yet. This experiment runs the loop once: frames
in, buttons out, one game (Gunbird), PPO from `lib/gthrl`, the reward of decision D13 b (a
bonus per stage cleared, a penalty per life lost, score scaled small). It answers four things
that every later experiment needs:

1. **Does anything learn, and in how many steps?** We expect yes: a policy that survives and
   scores well above random play (the bar is "learned" under "Success criteria") within 10M
   agent steps, PPO's Atari reference budget. If it doesn't, the plan stops there ("Pilot and stop rule").
2. **Does encoder depth matter?** We expect the deep residual (IMPALA) CNN to beat the shallow
   (Nature) CNN, as [[espeholt2018impala#C10]] found on Atari and DMLab. That claim is tested
   here in a setting it wasn't made in (one shmup, PPO, half the frames).
3. **Does history beyond four frames matter?** We expect an LSTM core over single frames to
   learn about as well as four stacked frames and no better, as [[hausknecht2015deep#C4]]
   found for Q-learning on Atari. Shmup play is mostly reactive, so we expect no large LSTM
   advantage. R2D2's large gain from an LSTM ([[kapturowski2019recurrent#C7]]) is the reason
   to check rather than assume.
4. **Does RL get past stage 1 on one credit?** No expectation. It is reported, not a
   criterion.

Three arms: `nature-stack4` (Nature CNN, 4 stacked frames), `impala-stack4` (IMPALA CNN,
4 stacked frames), `impala-lstm` (IMPALA CNN, 1 frame, LSTM core). Three seeds each, 25M agent
steps (100M emulated frames) per run.

## Premises

- P1: Under PPO on Procgen the Nature CNN almost completely fails to train while IMPALA CNNs learn, so the pilot uses the IMPALA encoder [[cobbe2020procedural#C6]]
- P2: PPO's Atari reference budget is 40M frames, which is 10M agent steps, per game [[schulman2017proximal#C14]]
- P3: Ending an episode at each lost life is not recommended [[machado2018revisiting#C8]], though it speeds learning on Atari [[kapturowski2019recurrent#C14]], so a lost life is a penalty and the episode goes on
- P4: Sticky actions at 0.25 collapse a memorising agent on a deterministic emulator and cost learning agents little [[machado2018revisiting#C2]]
- P5: With 3 runs, bootstrap confidence intervals come out too narrow [[agarwal2021deep#C6]], five seeds can still mislead [[henderson2018matters#C6]], and fixed seeds do not make GPU runs repeat [[agarwal2021deep#C15]]
- P6: The training reward is a stage-clear bonus and a life-loss penalty of equal weight plus the score scaled small, so that progress and survival count before points (prior: the user's decision D13 b of 2026-12-09)
- P7: Game RAM gives rewards, episode ends and evaluation readouts and is never part of an observation (prior: the user's standing rule of 2026-12-05)
- P8: Gunbird's RAM values for score, lives, stage count and cleared are right through a whole game (prior: the harness's test that plays both loops to the ending at commit a9d071a)
- P9: `lib/gthrl`'s PPO matches CleanRL's published Pong result through the harness (prior: not shown yet, since the 10M-step Pong check of task N9 has not run as of 2026-12-09, and the run must not start before it passes)
- P10: Training runs at about 1,000 agent steps per second on TheaterPC averaged over the arms (prior: our estimate from the Mac numbers, never measured on CUDA, to be replaced by task N9's CUDA Pong measurement when it lands and by this run's measure stage before the pilot)
- P11: One Gunbird stage is worth tens of thousands of points, so a score weight of 0.00001 keeps a stage's points below its clear bonus (prior: game knowledge, unmeasured, checked by the per-term reward shares the run logs)
- P12: Random play loses all three ships within about a minute (prior: the harness's measurement that no input loses them by frame 1,599)
- P13: Halving the 224x320 screen to 112x160 keeps enemy bullets visible where 84x84 would not (prior: a belief about sprite sizes we choose to act on, which a paper or a resolution arm could settle)
- P14: Holding the shot button fires once, so the policy must learn to tap it (prior: the harness's Gunbird notes)

## Success criteria

Every criterion metric comes from the **final evaluation** of each run: its 25M-step
checkpoint plays 30 games on one credit under the evaluation protocol ("Evaluation" below).
Definitions:

- A run's **key** is the triple (`clear_rate`, `stage_mean`, `score_mean`) over its 30 games,
  compared left to right. This is the user's order: clears on one credit first, then stages
  cleared, then score.
- `depth_u`: over the 9 pairs of an `impala-stack4` seed and a `nature-stack4` seed, the
  number of pairs where the IMPALA run's key is higher. A pair with equal keys counts 0.5.
  9 means every deep run beat every shallow run.
- `history_u`: the same count over the 9 pairs of an `impala-lstm` seed and an
  `impala-stack4` seed, counting pairs where the LSTM run is higher.
- A run has **learned** when its `frames_mean` and its `score_mean` are both at least twice
  the random policy's (100 random games under the same protocol), and its `score_mean` is
  also above the random games' mean plus two standard deviations, so a random policy scoring
  about 0 doesn't make the score half trivial. `nature_learned`, `stack_learned` and
  `lstm_learned` count learned runs over the 3 runs of `nature-stack4`, `impala-stack4` and
  `impala-lstm`; `learned_runs` (all 9) is reported but named by no criterion.

- espeholt2018impala#C10: supports if depth_u >= 9 and stack_learned >= 2; contradicts if depth_u <= 0 and nature_learned >= 2; otherwise inconclusive.
- hausknecht2015deep#C4: supports if lstm_learned >= 2 and history_u >= 2 and history_u <= 7; contradicts if (history_u >= 9 and lstm_learned >= 2) or (history_u <= 0 and stack_learned >= 2) or (lstm_learned <= 0 and stack_learned >= 2); otherwise inconclusive.
- tolerance depth_u: 3
- tolerance history_u: 3
- tolerance nature_learned: 1
- tolerance stack_learned: 1
- tolerance lstm_learned: 1

What these criteria can and can't show, at 3 seeds per arm (P5):

- Complete separation of 3 runs from 3 runs happens by chance once in 20 when the arms don't
  differ, so `depth_u = 9` is a one-sided test at the 5% level and nothing finer. A real but
  moderate advantage will often come out `inconclusive`. No confidence interval is used.
- The depth criterion compares learned arms only: `supports` needs the deep stacked arm to
  have learned (2 of 3 runs), `contradicts` needs the shallow one to have. If P1 carries over
  to Gunbird, the Nature arm won't learn and `depth_u = 9` follows almost by construction;
  `supports` then means "the shallow CNN doesn't train here", the extreme of C10's direction,
  not a graded depth effect. `results.md` says which of the two it was (`nature_learned`).
- The history criterion is a weak test. `supports` needs the LSTM arm to learn and to win
  between 2 and 7 of the 9 pairs, which is what "viable, with no systematic benefit" predicts.
  Winning all 9 (a benefit) or losing all 9 to a stacked arm that learned (not viable), or an
  LSTM arm that doesn't learn beside one that does, `contradicts`. 1 and 8 are near misses and
  `inconclusive`, as is everything when neither arm learns. "No systematic benefit" is
  supported only in the sense that no large one showed; `results.md` reports the direction.
- If the pilot stops the run ("Pilot and stop rule"), no arm comparison exists. The counts are
  recorded as 0 and both U metrics as 4.5 (every pair a tie), which makes both verdicts
  `inconclusive`. These are **placeholders, not measurements**: `pilot_gate_pass` is 0 in
  `results.json`, and `results.md` shows the five criterion metrics as "not run".
- The tolerances are wide because a rerun is a new sample: GPU runs don't repeat under fixed
  seeds (P5). See "Reproduction" under "Budget" for what a differing verdict means here.

Both claims are tested outside the conditions they were stated under ("Assumptions" below), so
a verdict here says whether the result carries over to one shmup under PPO, not whether the
paper was right.

## Method

### Stages

```mermaid
flowchart TD
  C["checks (src/checks)"] --> M["measure: steps/s per arm,<br/>random baseline (100 games)"]
  M -->|"projected wall clock within the cap (Plan changes)"| P["pilot: impala-stack4 seed 1,<br/>steps 0 to 10M, eval and clip every 1M"]
  M -->|"over the cap"| B["stop: blocked on budget"]
  P --> G{"gate at 10M (training waits):<br/>learned?"}
  G -->|no| S["stop: nothing learned.<br/>Both verdicts inconclusive"]
  G -->|yes| F["full: the pilot run goes on to 25M,<br/>then the other 8 runs, 25M each"]
  F --> E["final evaluation: 30 games per run"]
  E --> R["results.json, results.md, figures"]
```

`./run.sh` runs all of it, one run after another, and `./run.sh --resume` picks up at the
first unfinished item. Each stage writes its outputs as each item completes (a checkpoint, an
evaluation file, a curve row), so a reboot loses at most the steps since the last checkpoint.

### Game, observation and actions

- **Game:** `gunbird` through the harness (`game-transformer-harness`), on **one credit**
  (`credits=1`), in training and in evaluation. An episode is one credit's game: it ends at
  GAME OVER or at the ending. Continues are not used. The harness can't yet tell a clear from
  a GAME OVER, so with more than one credit Gunbird's env raises at the ending; one credit
  avoids that and makes training episodes the same thing evaluation measures.
- **Observation:** frames only. 112 wide by 160 tall (`obs_size=(160, 112)`), grey, the
  harness's `area` resize, which at exactly half size is a 2x2 mean; max over the last two
  frames; frameskip 4. No RAM reaches the policy (P7).
- **Actions:** the harness's flat action space with `gthrl.envs.distinct_actions_mask`: 9
  directions times shot and bomb, 36 actions. Coin and start are never the policy's.
- **Randomness:** sticky actions at 0.25 (P4) and up to 30 no-op frames at each start, in
  training and evaluation alike. Later episodes reload the game's reset.
- **Cap:** 288,000 emulated frames per episode (80 minutes of play; the harness's whole-game
  test reaches the ending at about 172,000). Truncated episodes are counted and reported.

### Reward (D13 b)

`gtharness.rewards.GameReward` with Gunbird's `[reward]` table:

| Term | Weight | Counted when |
|---|---|---|
| `stage_clear` | 1.0 | `stage` goes up (the next stage starts) |
| `life_loss` | -1.0 | `lives` drops by one, or the last ship is lost |
| `score` | 0.00001 | per point gained |

No reward clipping and no value rescaling: one game, returns of order 1. The last boss's kill
raises no `stage`, so the clear itself carries no bonus; at this stage of the work nothing is
expected to get there. The run asserts that the loaded config's weights equal this table.
Each term's sum per iteration is logged, so point farming (the score term dominating the
return while stages cleared stay at 0) shows in the curves.

**What the policy actually feels of this reward.** Gamma is **0.995** (the user's choice at
approval). At frameskip 4 the effective horizon is about 1/(1 - 0.995) = 200 agent steps:
800 frames, about 13 seconds. A stage is thousands of agent steps long, and the stage bonus
comes when the next stage starts, a few hundred frames after the boss falls (Gunbird's
`game.toml`, `[ram.stage]`). So the bonus reaches the policy mainly during a boss fight: in
practice the learning signal is the life penalty (each death is felt about 13 seconds ahead)
plus a little score. Progress still follows survival, because the stage scrolls on its own,
but killing a boss is rewarded mainly by its points, and "progress first" (D13 b) is only
partly felt at this gamma. This bears on question 4 (past stage 1). **0.995 departs from
CleanRL's 0.99, the value P9's Pong check validates**: the longer horizon lets the bonus and
the death penalty reach further back, at the cost of noisier value targets, and P9 doesn't
cover it. 0.999 (1,000 steps) was not chosen.

### Arms and training

| Arm | Encoder | Frames in | Core |
|---|---|---|---|
| `nature-stack4` | `NatureCNN` | 4 stacked | none |
| `impala-stack4` | `ImpalaCNN` | 4 stacked | none |
| `impala-lstm` | `ImpalaCNN` | 1 | LSTM, 256 hidden |

Everything else is equal across arms: `gthrl.ppo.Trainer` with `CLEANRL_ATARI_PPO`'s values
(128 steps per rollout, 4 minibatches, 4 epochs, learning rate 2.5e-4 annealed to 0, GAE
lambda 0.95, clip 0.1, entropy 0.01, value 0.5, gradient norm 0.5), except
`life_loss_ends_episode=False`, `reward_clip=None` and gamma 0.995 ("Reward"); 16 environments in `ProcessVecEnv`
(same-step autoreset, `spin_wait` set by the measure stage from its two candidates, 0 and
0.002 s, by steps per second; it changes speed, not results); 25,000,000 agent steps per run;
seeds 1, 2, 3 per arm. Runs go in this order: `impala-stack4` seed 1 (the pilot run), then
seed 1 of the other two arms, then seed 2 of each arm, then seed 3 of each arm, so a run cut
short by the budget leaves every arm with the same number of finished seeds.

Four settings depart from the Pong setup P9 validates: gamma 0.995 instead of 0.99,
16 environments instead of 8 (the batch doubles, so there are half as many updates per step),
sticky actions, and the no-op starts. None changes the algorithm, but P9's check doesn't cover
them; the pilot's curves
(entropy, explained variance) are where a problem would show first.

### Measure stage

Before the pilot, on the GPU with nothing else on it:

- each arm trains for 300,000 steps on a throwaway seed, **with the evaluator busy**: it
  plays games in a loop from a step-0 snapshot of the arm, written before training starts, so
  the CPU contention of 16 environment processes plus the evaluator is in the number. An
  untrained policy's games are short, so this load is more resets and fewer long games than
  late in a run; the 5% margin below covers the difference. Steps per second are taken from the last 200,000 (after
  start-up), with the rollout and update times `Trainer` logs, so the split between emulation
  plus inference and the update is known. TheaterPC's CPU (model, cores, threads) and RAM are
  recorded with the rates;
- the random baseline: 100 games of uniform random masked actions under the evaluation
  protocol, giving `random_frames_mean` and `random_score_mean`;
- the projected wall clock of the full run is the sum over runs of steps over the arm's
  measured rate. Over 1.5 times the run's share of the budget: stop and report `blocked`
  before the pilot. Between 1 and 1.5 times: go on and tell the supervisor. (Since
  2026-12-10 the stop line is the 8,460-minute cap: "Plan changes".)
- if task N9's CUDA Pong measurement (steps per second and memory on TheaterPC) has landed
  before the run, its numbers go into the report beside P10's estimate, and a projection from
  them over 1.5 times the share is raised with the supervisor before the run starts (since
  2026-12-10, a projection over the 8,460-minute cap: "Plan changes"). The
  measure stage's own Gunbird numbers still decide.

### Pilot and stop rule

The pilot is the first 10,000,000 steps of `impala-stack4` seed 1's 25M-step run (so its
learning rate schedule is the full run's), with a snapshot, a 5-game evaluation and one clip
every 1,000,000 steps. At 10M training **waits** for the gate: the 30-game evaluation runs
in 8 CPU processes while the trainer is paused (about 20 minutes, budgeted), so a stop
discards no steps past 10M. This is the one place training waits for an evaluation.

- **Go** when the pilot run has **learned**, by the bar under "Success criteria", the score
  floor (random's mean plus two standard deviations) included, on the 30-game gate
  evaluation. The run then continues to 25M and the other 8 runs follow.
- **Stop** otherwise. The plan then says: PPO with this reward and these settings did not
  learn Gunbird in 10M steps. No other run starts, both verdicts are `inconclusive`, and no
  transfer experiment is proposed until the user has rethought the reward and the method.
  `results.md` reports what the pilot logged for the diagnosis: each reward term's share of
  the return, entropy, explained variance, how often the shot is tapped against held, lives
  lost per 10,000 steps, the ten clips, and the saved checkpoint.
- After the full run, the same holds if `learned_runs` is 0.

### Evaluation

One protocol, used for the gate, the checkpoint evaluations and the final evaluation: the
training environment's own settings (the same keyword arguments object, asserted), one
credit, actions sampled from the policy as in training, 30 games with environment seeds 1000
to 1029 (5 games, seeds 1000 to 1004, at ordinary checkpoints). Per game: score, `stage`
at the end (stages cleared), lives lost, emulated frames, `cleared`, truncated. Per run:
`clear_rate`, `stage_mean`, `score_mean`, `frames_mean`, `past_stage1_rate` (the share of
games with `stage` at least 1).

The evaluator is our own loop, not `gth evaluate`, because `gth evaluate` records neither the
stage nor a clear; so `results.json` has no `eval` block, and no number here is compared with
a published one. It runs on the CPU in a process of its own, started by the run and fed by
the snapshots the trainer writes, so training never waits for it (except at the gate).

- **Load check.** With each snapshot the trainer stores reference logits on a fixed batch of
  32 frames (32 four-frame stacks for the stacked arms; for `impala-lstm`, 32 single frames,
  each one step from the zero core state, as at an episode's start), computed **on the CPU**
  from a CPU copy of the snapshot's weights. The evaluator,
  on the CPU with the same torch build, must reproduce them within 1e-4 or the run stops.
  This checks the load, which is what it is for. The training device's own logits are not the
  reference: training keeps PyTorch's CUDA defaults, which on the RTX 3080 (Ampere) run fp32
  convolutions in TF32 (`torch.backends.cudnn.allow_tf32`, True by default; errors near 1e-3
  relative). The run records both TF32 flags, and logs at each snapshot, with no threshold,
  the largest difference between the GPU's and the CPU's logits on that batch.
- **Backlog.** The evaluator keeps a queue. The gate's 30 games, the final 30 games and
  every clip game are never skipped. A 5-game evaluation, at any snapshot including a clip
  snapshot, is skipped when a newer snapshot is already waiting, and the skip is logged in
  the curve row. So the queue holds at most the current snapshot's clip game, one waiting
  snapshot and any gate or final evaluation: a clip game runs at most about 9 minutes (the
  288,000-frame cap), inside the 17 minutes between pilot snapshots, and the backlog stays
  bounded however long the games get.

Training episodes are played under the same protocol, so the learning curves (below) are
running one-credit evaluations of the current policy at no extra cost.

### Eval clips

At each snapshot the evaluator also plays **one recorded game** on one credit with
environment seed 7 and action-sampling seed 7 (the policy samples its actions, so both are
fixed): every 1M steps during the pilot's 10M (10 clips), every 5M after that
and in the other 8 runs (3 more for the pilot run, 5 for each other run; 53 in all).

- The game is saved as a `.gthrec` (the harness's recording: FBNeo's start state plus the
  inputs and per-check RAM records; under a few MB, unmeasured), which holds the whole game
  and replays exactly.
- The MP4 is rendered from a replay of that recording, so the clip is the recording: the last
  90 seconds of the game at most, 224x320, 30 frames a second, H.264, about 1 to 2 MB.
  The whole set is under 100 MB.
- Clips and recordings show ROM output. They stay under `runs/` and on TheaterPC's D: drive
  and are never committed (the repo is public). The progress page is a private Artifact.
- Cost: one evaluator process with two CPU threads beside 16 environment processes. A
  5-game evaluation plus a clip is a few minutes of one core for a policy that survives ten
  minutes a game. The measure stage runs with the evaluator busy, so its rate includes this
  cost; the budget adds 5% to training time on top as a margin.

### What the run writes for the progress page

Under `runs/2026-12-09-first-loop/progress/`, each file written whole and renamed into place,
so a copy never sees half a file. Nothing here is a result; `results.json` is made from the
run's own logs.

| File | Contents | Updated |
|---|---|---|
| `status.json` | experiment id, commit, UTC time, stage (`measure`, `pilot`, `gate`, `full`, `final-eval`, `done`, `stopped`), overall percent done and time left, wall clock spent against the run's share, the gate's numbers once known; per run: arm, seed, state, steps done and total, percent, recent steps per second and emulated frames per second, last snapshot | every 10 minutes and at each snapshot |
| `curves/<arm>-seed<k>.csv` | one row per 100,000 steps: `step`, `wall_s`, `sps`, `frames_per_s`, and over the last 100 training games `score_mean`, `stage_mean`, `past_stage1_rate`, `frames_mean`, `lives_lost_per_10k_steps`; `entropy`, `explained_variance`, each reward term's share; `eval_score_mean`, `eval_stage_mean`, `eval_frames_mean` on rows with a checkpoint evaluation | with `status.json` |
| `clips/index.json` | newest first: run, step, score, stage, lives lost, frames, cleared, the MP4's file name, size and SHA-256, the `.gthrec`'s path | at each clip |
| `clips/<arm>-seed<k>-<step>.mp4` | the clips | at each clip |

`status.json` and the curve files total under 1 MB. A page needs only these files: curves for
score, stage reached, lives lost, frames per second and percent done, and the clips newest
first. Two things are outside this experiment and are the supervisor's to wire:

- **Getting the files to the Mac.** The run is on TheaterPC, and no Haiku or Sonnet worker may
  touch it, so the poller can't fetch them itself. A fixed, read-only pull of that one folder
  (a timer on the Mac, every 30 minutes) into a local mirror would let the poller's watch
  publish from the mirror alone.
- **The page (publish path unverified).** The poller can't publish one: its tools are Bash,
  Read, SendMessage, ToolSearch and one read-only artifact-database call, and it writes no
  artifact data. A route for the supervisor to confirm: a private page, published once, that
  declares an artifact database and draws its curves from it; a Haiku helper (not the poller,
  never an Opus session), woken by a 30-minute schedule watch only while `status.json` has
  changed, runs a fixed stdlib script that turns the mirror into database rows (status and
  curve rows, a few KB) and uploads new clips as the page's assets. Whether an Artifact serves
  about 53 MP4s of 1 to 2 MB is unverified. **Fallback:** curves plus a newest-first list of
  clips, each with one poster frame (a PNG from the MP4) and its file name on the Mac mirror.
  The script belongs in `tools/`, not in this experiment's `src/`: a change to it mid-run
  would otherwise change the `inputs` fingerprint and void the results.
- **Its cost.** The user chose a refresh **every 30 minutes** (a Haiku helper, never an Opus
  session) at approval: about 2 refreshes an hour over the run and its pilot-gate reproduction
  (about 73 hours), up to about 150 short Haiku turns of a few thousand tokens each, fewer
  when nothing changed.

### Outputs for later experiments

`results.md` states, from the recorded run:

- per arm, the steps at which the training `stage_mean` and `score_mean` first reach 50%, 80%
  and 90% of their final values (median over seeds), the measured steps per second, and the
  hours per 10M steps: the step and time budget for second-game's experts;
- whether depth and history mattered (the two verdicts, with the per-run table);
- `past_stage1_rate` per run: whether RL gets past stage 1 on one credit;
- the **Gunbird expert** for task N14: the run with the highest key among all 9. Every run's
  final checkpoint is kept, with its SHA-256 in `results.md`. `runs/` goes away with the
  clone, so after the run the experimenter copies the 9 final checkpoints, the pilot's
  snapshots and the recordings to `D:\research\checkpoints\first-loop\` by literal path.

Other metrics recorded, none named by a criterion: per arm the seed means of `clear_rate`,
`stage_mean`, `score_mean`, `frames_mean` and `past_stage1_rate`; `random_frames_mean`,
`random_score_mean`; `pilot_gate_pass`; steps per second per arm; peak private memory of the
process tree and peak GPU memory.

### Assumptions

The tested claims' conditions, and the borrowed methods':

| Assumption | Here |
|---|---|
| [[espeholt2018impala#A3]] very many frames (200M per Atari game) | **Broken on purpose:** 100M frames per run, what the budget allows. A depth effect that needs 200M to show would be missed |
| [[espeholt2018impala#A4]] DMLab observations | **Broken:** not DMLab. Gunbird, 112x160 grey |
| [[espeholt2018impala#A5]] Atari observations and the paper's hyperparameters | **Broken on purpose:** the question is whether the result carries to a shmup under PPO with CleanRL's values |
| [[espeholt2018impala#A6]] 200 evaluation episodes with no-op starts | **Broken:** 30 games per run; no-op starts kept, sticky actions added |
| [[espeholt2018impala#A7]] DMLab-30 scoring | **Not applicable:** one game, raw readouts |
| [[hausknecht2015deep#A1]] Q-learning from replay | **Broken on purpose:** PPO, on-policy. Whether the result holds for an actor-critic is part of what is asked |
| [[hausknecht2015deep#A2]] Atari from pixels | **Broken:** Gunbird from pixels |
| [[hausknecht2015deep#A3]] whole-frame blanking | **Not applied:** every frame is shown, the claim's "all frames visible" half |
| [[hausknecht2015deep#A4]] sequences start from a zero state at a random point | **Broken:** the LSTM state is carried through each 128-step rollout and reset at an episode's start (CleanRL's recurrent PPO) |
| [[hausknecht2015deep#A5]] 10M iterations, replay of 400,000, ADADELTA | **Broken:** PPO's schedule above |
| [[hausknecht2015deep#A6]] unroll of 10 steps | **Broken:** backpropagation through the 128-step rollout |
| [[schulman2017proximal#A1]] to [[schulman2017proximal#A6]] on-policy data, a stochastic policy, GAE over fixed segments, minibatch Adam epochs, the clipped objective, parallel actors | **Met:** `gthrl.ppo` is CleanRL's PPO |
| [[cobbe2020procedural#A1]] Procgen's 64x64 RGB games (premise P1) | **Broken:** Gunbird, 112x160 grey. P1 is borrowed outside its conditions: see "What these criteria can and can't show" |
| [[cobbe2020procedural#A2]] hard distribution mode (P1) | **Broken:** one game, no level distribution |
| [[cobbe2020procedural#A3]] PPO for 200M steps per game (P1) | **Broken:** 25M agent steps per run. The Nature CNN may fail here for want of steps, or may train where Procgen's harder setting kept it from |
| [[cobbe2020procedural#A7]] Nature CNN and the x1 IMPALA CNN use the same learning rate | **Met:** one learning rate for all arms |

### Correctness checks

In `src/checks/`, run first by `./run.sh` and `./run.sh --smoke`:

- `check_reward` (Hypothesis, derandomised): on random pairs of RAM readings, the env's reward
  equals `1.0 * stages - 1.0 * losses + 0.00001 * points` from the harness's own term
  counters, and Gunbird's loaded `[reward]` table equals the table above.
- `check_rank` (Hypothesis): `depth_u` and `history_u` against a brute-force count: swapping
  the arms gives 9 minus the value, a tie gives 0.5, a rising transform of one key field
  leaves it unchanged, and the key compares left to right.
- `check_actions` (exhaustive): Gunbird's mask keeps exactly 36 of the 144 flat actions, one
  for each direction, shot and bomb combination, none twice. 144 cases are enumerated, so no
  solver is needed.
- `check_protocol`: the training and evaluation environments are built from one settings
  object, with `credits=1`.
- `check_gate`: the stop rule, the "learned" bar (including the random score floor) and the
  criteria on made-up evaluation tables: go, stop, the stopped run's placeholder values (0 and
  4.5), and each verdict of each criterion, including the near misses (`history_u` of 1 and 8
  are `inconclusive`).

No custom loss or gradient is written here, so no finite-difference check applies; GAE, the
PPO loss, the LSTM core and resume are tested in `lib/gthrl`. The snapshot logits check
("Evaluation") is the load check, applied in the run. Before the full run, on TheaterPC's GPU:
`lib/gthrl/check.sh --cuda` and this experiment's smoke with `--device cuda`, which cover
checkpoint save, load and resume, the RNG states, the device copies on CUDA, and the load
check on a snapshot trained on CUDA (CPU reference logits, TF32 on).

### Smoke

`./run.sh --smoke` runs every stage on the CPU with the harness's test core (no ROM, no GPU):
all three arms for a few rollouts at a small size, a snapshot, the evaluator process with its
logits check, a recorded game and its MP4, the progress files, a kill and `--resume`, a
memory-guard trip (exit 3, then resume), the gate both ways and the stopped-run results.
Sizes are tiny (16x12 frames, 2 rollouts of 8 steps per arm, a 2-game evaluation, a game of
a few hundred frames for the clip) so that it runs in **under a minute with a warm cache**,
which the run brief requires and CI warns about past 60 s. A cold CI cache adds the harness's
extension-module build (minutes); the venv cache holds it after that. If the warm smoke can't
fit in a minute with all of the above, the experimenter says so at `code-ready` rather than
cutting what it covers.

### Where it runs

TheaterPC (RTX 3080), from a bundle clone, through the launcher (`docs/pc-launcher.md`) with
`--resume-cmd ... run.sh --resume` and 10 resumes, Windows updates paused. ROMs from
`D:\research\roms`. The memory guard caps the process tree's private memory at 16 GB (26 GB since 2026-12-10:
"Plan changes"); the
rollout buffer is 147 MB on the GPU. Nothing but the smoke runs on the Mac, under a 4 GB cap.

### Needed before the run (separate tasks)

1. **N9's last step:** the 10M-step Pong check against CleanRL and `check.sh --cuda` on
   TheaterPC (P9). `ProcessVecEnv` has not run on Windows yet.
2. **Harness:** a `[reward]` table in `games/gunbird/game.toml` with the weights above (it
   has none at a9d071a, so `GameReward` refuses the game), then `lib/gthrl`'s pin moved to
   that commit.
3. **`lib/gthrl`:** per-episode readouts from the trainer (score, stage, lives lost, reward
   term sums, frames, cleared; today it keeps only return and length and drops the infos); an
   evaluator that plays a checkpoint on one credit with an optional recording; a clip writer
   from a `.gthrec` to H.264 MP4 (`imageio-ffmpeg`, pinned). second-game needs all three, so
   they belong in the library, not in this experiment's `src/`.
4. **Supervisor:** the pull to the Mac, the page's publish path and its script ("What the
   run writes for the progress page"), confirmed or replaced by the fallback.
5. **TheaterPC's CPU and RAM** (model, cores, threads, GB) in `environment.md`, so P10's
   estimate (16 processes at about 450 steps/s each, minus lockstep losses) can be checked
   against the cores before the run.
6. **TheaterPC's uv cache:** check that it holds the exact torch and CUDA wheel `lib/gthrl`
   pins (`docs/experiments.md` notes the cache once lacked even small wheels). If it doesn't,
   CUDA torch is about 2.9 GB, past the 1 GB line: the user's OK first, and the budget's
   downloads change.

Nothing is vendored.

## Budget

| | Run | Reproduction | Total |
|---|---|---|---|
| Wall clock | 4,100 min (68 h) | 280 min (4.6 h, through the pilot gate: route (b)) | 4,380 min (73 h) |
| Wall clock since 2026-12-10 ("Plan changes") | up to 8,460 min (141 h) | 280 min | 8,740 min (146 h) |
| Downloads | 200 MB | 100 MB | 300 MB |
| GPU | TheaterPC's, whole run | the same | |

**Steps.** 9 runs of 25M agent steps: 225M. The pilot is the first 10M of one of them, not
10M extra, which saves 10M against the replan's 235M.

**Speed is an estimate (P10).** The replan's 45 hours assumed 1,500 steps per second. Nothing
has been measured on CUDA: N9's TheaterPC step hasn't run. This plan budgets 1,000, for two
reasons from the harness's Mac measurements. Gunbird's core is the slowest we have: 1,806
emulated frames per second in one process at frameskip 4, which is about 450 agent steps per
second per process, and 16 lockstepped processes lose 25 to 45% of their free-running rate.
And the observation has 2.5 times the pixels of 84x84. The run's share at 1,000:

| Item | Minutes |
|---|---|
| Training, 225M steps at 1,000/s | 3,750 |
| Evaluator margin (5% of training) | 188 |
| Measure stage (3 x 300,000 steps, the random baseline) | 30 |
| Gate wait at 10M | 20 |
| Final evaluation of the last run (the others overlap the next run's training) | 30 |
| Setup: bundle clone, venv, harness build, CUDA checks and smoke | 60 |
| **Total** | **4,078, budgeted as 4,100 (68 h)** |

At 1,500 steps/s it would be about 46 hours; at 700, about 96. The measure stage replaces
the estimate before the pilot starts, and stops the run if the projection passes 1.5 times
the share (since 2026-12-10, the 8,460-minute cap: "Plan changes").

**Reproduction.** The 7a reproduction is a second full run in a fresh clone, so it costs the
same 68 hours. It is not a repeat of the same numbers (P5): in effect it is three more seeds
per arm. `docs/experiments.md` ("Reproducing") counts a rerun as reproducing only when every
verdict is the same, and the tolerances don't help when a verdict flips. Under a moderate
real depth effect, a fresh 3-seed sample often lands at `depth_u` 6 to 8, `inconclusive`, so
a recorded `supports` is **likely not to reproduce**. The same goes for the history verdict
near its edges. This plan budgets the full reproduction, as the process asks, and states the
expected outcome: a fair chance that 7a fails after 137 hours, which the process gives no
route past. The ways out are a process exception, the user's to choose at approval.

**Chosen at approval: route (b)**, below. The reproduction runs through the pilot gate only
(about 280 minutes); the results are recorded with `exploratory: true` and both verdicts
`inconclusive`, and `results.md` reports what each criterion would have given. The budget
table above counts that reproduction, not the full one. The other routes are kept below as
the options the user chose between.

The KB has no "supports, not yet reproduced" state. A `supports` in any `results.json` with
`exploratory: false` makes the note `verified` (`docs/knowledge-base.md`, "Statuses"), and
the only way to record results whose verdicts don't count is `exploratory: true`, which
forces every verdict to `inconclusive` (`docs/experiments.md`, the `results.json` table). So
every route that skips the claims' reproduction records them as `inconclusive`.

- (a) **The full reproduction, as budgeted** (68 h). The verdicts count once 7a matches; a
  flip blocks the merge of the results.
- (b) **Reproduce through the pilot gate only**: setup, checks, the measure stage and the
  pilot's first 10M steps, about 4.6 hours (2.8 h of steps, 1 h setup, 0.5 h measure,
  0.3 h gate), saving about 63 hours. It checks the pipeline end to end and the gate's
  decision, which is not a criterion, so **neither claim is re-judged**. The results are
  therefore recorded with `exploratory: true` and both verdicts `inconclusive`: they can't
  make either note `verified`. `results.md` states what each criterion would have given
  ("would be `supports`, unreproduced") with the per-run table, so the depth and history
  findings are still reported. This is (d) plus a pipeline check.
- (c) **The full reproduction, judged once on the pooled 6 against 6 seeds.** The rerun's
  3 seeds per arm join the first 3, and the verdicts come from all 6; there is no separate
  comparison of verdicts. A criterion change, so it replaces the criterion and tolerance
  lines above at approval, with these (U now runs from 0 to 36; under no difference,
  P(U >= 29) = 0.047 and P(10 <= U <= 26) = 0.84, from the exact 6-against-6 distribution;
  `_learned` counts are out of 6):
  ```
  - espeholt2018impala#C10: supports if depth_u >= 29 and stack_learned >= 4; contradicts if depth_u <= 7 and nature_learned >= 4; otherwise inconclusive.
  - hausknecht2015deep#C4: supports if lstm_learned >= 4 and history_u >= 10 and history_u <= 26; contradicts if (history_u >= 29 and lstm_learned >= 4) or (history_u <= 7 and stack_learned >= 4) or (lstm_learned <= 1 and stack_learned >= 4); otherwise inconclusive.
  - tolerance depth_u: 9
  - tolerance history_u: 9
  - tolerance nature_learned: 2
  - tolerance stack_learned: 2
  - tolerance lstm_learned: 2
  ```
  The tolerances are kept because `kb.py check` requires them, but with no second sample
  they compare nothing. The run order goes on seed by seed to seed 6, and the "learned" bar,
  the stop rule and the placeholders (U at 18) carry over. Cost as (a).
- (d) **Mark the results `exploratory`**: no reproduction, and both verdicts `inconclusive`.

**Downloads.** CUDA PyTorch is in TheaterPC's uv cache from earlier experiments. New: the
`imageio-ffmpeg` wheel (about 30 MB), small wheels, and the harness's Rust crates if cargo's
cache is cold. If the cache turns out not to hold CUDA torch (about 2.9 GB), the run stops
before that download, since it would pass 1 GB.

**GPU.** Needed: PPO's updates and the batched forward passes over 16 environments. The slot
is held for the whole run and is exclusive during the measure stage, which times.

### Plan changes

Changes after approval, each with its date and reason. The hypothesis, claims, criteria,
tolerances and metrics are unchanged.

- **2026-12-10, memory cap 26 GB (user).** The memory guard's cap on the process tree's
  commit charge rises from 16 GB to 26 GB; the evaluator pool stays at 8 processes. Reason: the
  measure probe measured 18.83 GB of commit charge at the gate burst (16
  environments, the trainer, the busy evaluator and 8 gate processes), about 23.7 GB with
  every pool process loaded, against 6.54 GB resident; TheaterPC has 34.3 GB. Commit charge,
  not resident memory, is what the guard counts, and 16 GB would trip at the first gate.
- **2026-12-10, budget: the run's share up to 8,460 min (user).** The run may take up to
  8,460 minutes (141 h, 2.06 times the 4,100-minute share), after the speed work below; what
  the speed work saves comes off. Reason: the trainer profile at bd2cf18 on TheaterPC (CUDA,
  16 environments, spin_wait 0, evaluator busy) measured impala-stack4 at 450 steps/s,
  nature-stack4 at 783 and impala-lstm at 353, projecting 8,451 minutes (6,908 with the
  evaluator idle), against the plan's 1,000 steps/s estimate. The environments' step (9.8 ms
  per vector step) and the main process's own work (3.5 to 5.8 ms) ran one after the other.
  The measure stage's stop line becomes this cap: over 8,460 minutes projected, stop before
  the pilot (`blocked`); between 4,100 and 8,460, go on and report (`over`) (supervisor's
  reading of the user's cap, 2026-12-10). The reproduction's share (route (b), 280 minutes)
  is unchanged, so `budget_wall_min` is 8,740.
- **2026-12-10, speed work (supervisor's brief, same learning maths and measurements).**
  - *Overlapped rollout* (`src/overlap.py`): the 16 environments run as two groups of 8, each
    its own `ProcessVecEnv`. While one group steps, the policy computes the other group's
    actions. Each environment's trajectory, seeds (environment i still gets
    `seed * 1,000,003 + iteration * 16 + i`), frame stack, LSTM state, autoreset and
    readouts are as in the lockstep `gthrl.ppo.Trainer`, and each update uses the same
    [128, 16] block of transitions in the same layout. What differs: the policy samples once
    per group, so torch's random stream is consumed in a different order (the actions are
    different draws from the same distributions), and the GPU's forward runs on batches of 8,
    not 16. `src/checks/check_overlap.py` shows the buffers equal to the lockstep trainer's
    with a deterministic policy, and on-policy with each arm's real one.
    Why two groups, and when one: the profile at 769fb0c (TheaterPC, CUDA) measured two
    groups faster than one with the evaluator busy (impala-stack4 503 against 471 steps/s,
    nature-stack4 941 against 808, impala-lstm 395 against 376) and about 3% slower with it
    idle (530 against 549, 1,011 against 1,037, 413 against 424). Two groups break even at
    the evaluator busy about 34% of the time for the impala arms (13% for nature-stack4), so
    at the pilot's ~30% duty cycle they are about neutral; the gain is the busy case's. The
    pilot run keeps two groups throughout; the runs after it use two groups if the evaluator's
    busy fraction measured over the pilot and projected onto a run after it (a clip every 5M
    steps, a 5-game evaluation at each snapshot but the last, and at 25M the 30-game final,
    which runs on the background process while the next run trains) is at least 0.34, one
    group otherwise (`criteria.env_groups_for_full`, applied at the pilot gate and recorded
    in pilot-eval.json). One group gives the lockstep rollout's results (check_overlap shows
    them equal). Its speed is unmeasured as the run runs it: the idle-case rates above
    timed the lockstep `gthrl.ppo.Trainer` at spin_wait 0, while the run uses
    `overlap.OverlapTrainer` with one group at the measured spin_wait. Each run's curve
    (`progress/curves/<run>.csv`, `sps`) records the steps per second it actually ran at.
  - *Evaluator priority*: the evaluator's pool workers run below normal priority (Windows
    BELOW_NORMAL_PRIORITY_CLASS, POSIX niceness 10), with the same 2 torch threads, so
    checkpoint grading takes the CPU time training leaves idle. How a checkpoint is graded is
    unchanged, and a game's result doesn't depend on the scheduling (check_overlap compares
    an evaluation at both priorities). Which checkpoints get their 5-game evaluation may
    change: at lower priority a 5-game evaluation can still be queued when the next snapshot
    arrives, and the backlog rule then skips it, so 5-game evaluations may be skipped more
    often (the gate, clip and final evaluations are never skipped). The pilot logs, per
    snapshot and in pilot-eval.json and results.md "Pilot evaluator": the 5-game evaluations
    queued, done, skipped and unfinished, the evaluator's games per busy minute and busy
    fraction, and the evaluation queue's length at each snapshot. **Rule**, applied at the
    pilot gate (`criteria.eval_priority`, boundaries tested in `src/checks/check_gate.py`):
    if more than 25% of the pilot's 5-game evaluation snapshots were skipped (3 of 9; 2 of 9
    is within), or the queue was longer at the pilot's last snapshot than at its first, the
    rest of the run evaluates at normal priority. The measure stage timed the arms with the
    evaluator at the lower priority, so after a switch to normal the projection is optimistic.
