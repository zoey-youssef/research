# first-loop - can PPO from pixels learn Gunbird on one credit, and do encoder depth and history matter: results

Experiment `2026-12-09-first-loop`, run on 2026-12-12 at research `446d2d9bbe5f` (code id `inputs.src` `a22114575a65`), exploratory. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json).

## Verdicts

| Claim | Verdict | Evidence |
|---|---|---|
| espeholt2018impala#C10 | inconclusive | exploratory run (--exploratory); by the plan: inconclusive; the pilot gate stopped the run (it didn't learn); criterion metrics are placeholders |
| hausknecht2015deep#C4 | inconclusive | exploratory run (--exploratory); by the plan: inconclusive; the pilot gate stopped the run (it didn't learn); criterion metrics are placeholders |

## Metrics

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| random_frames_mean | 4438 | frames | 100 |  |
| random_score_mean | 2.085e+04 | points | 100 |  |
| pilot_gate_pass | 0 | 1 | 1 |  |
| measured_sps_nature_stack4 | 932.3 | steps/s | 1 |  |
| measured_sps_impala_stack4 | 498 | steps/s | 1 |  |
| measured_sps_impala_lstm | 391.1 | steps/s | 1 |  |
| depth_u | 4.5 | placeholder (not run) | 0 |  |
| history_u | 4.5 | placeholder (not run) | 0 |  |
| nature_learned | 0 | placeholder (not run) | 0 |  |
| stack_learned | 0 | placeholder (not run) | 0 |  |
| lstm_learned | 0 | placeholder (not run) | 0 |  |
| learned_runs | 0 | placeholder (not run) | 0 |  |
| peak_private_gb | 23.53 | GB | 1 |  |
| peak_gpu_gb | 0.2556 | GB | 1 |  |

## Criterion metrics

Not run: the pilot gate stopped the run (it didn't learn). `depth_u`, `history_u`, `nature_learned`, `stack_learned`, `lstm_learned` hold the plan's placeholders (4.5, 4.5, 0, 0, 0), not measurements.

## Pilot gate

The pilot (`impala-stack4` seed 1) at 10000000 steps, 30 games (seeds 1000 to 1029): score_mean 1.58e+04, frames_mean 7.44e+03, stage_mean 0, clear_rate 0; random play: score_mean 2.08e+04 (SD 5.48e+03), frames_mean 4.44e+03. Learned: **no**.
Largest load-check difference: 0.

## Pilot evaluator

The evaluator over the pilot (plan.md, "Plan changes", 2026-12-10): 5-game evaluations at 9 snapshots, 9 done, 0 skipped (backlog rule), 0 unfinished at the gate; skip fraction 0 (normal priority above 0.25). Clips done: 9.
Busy 1206 s of the pilot's 19114 s (fraction 0.0631), 2.69 games per busy minute; evaluation queue at each snapshot: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0] (normal priority if it grows).
Projected busy fraction after the pilot: 0.0249 (2 environment groups at or above 0.34). Chosen: **low** priority, **1** environment group(s) after the pilot run.

## Measure stage

- impala-lstm: 391.1 steps/s at spin_wait 0 (rollout 232 s, update 281 s over 200704 steps)
- impala-stack4: 498 steps/s at spin_wait 0 (rollout 226 s, update 177 s over 200704 steps)
- impala-stack4: 486.3 steps/s at spin_wait 0.002 (rollout 236 s, update 177 s over 200704 steps)
- nature-stack4: 932.3 steps/s at spin_wait 0 (rollout 188 s, update 27.3 s over 200704 steps)
- chosen spin_wait 0; machine: {'cores': 8, 'cpu': 'AMD64 Family 25 Model 33 Stepping 2, AuthenticAMD', 'device': {'device': 'cuda', 'gpu': 'NVIDIA GeForce RTX 3080', 'torch': '2.10.0+cu128'}, 'platform': 'Windows-11-10.0.26200-SP0', 'ram_bytes': 34276691968, 'threads': 16}
- evaluator pool: 8 (plan.md: 8)
- projected wall clock 7539.6 min (1.05 x (sum over the 9 runs of 25M steps / the arm's measured steps/s) + 90 min + 50 min x 8 / the evaluator pool's size (140 min at plan.md's 8)) against the share 4100 min and the cap 8460 min: over (blocked past the cap)

## Pilot diagnosis

The plan's stop rule applies: PPO with this reward and these settings did not learn Gunbird in 10M
steps. No other run started, both verdicts are `inconclusive`, and no transfer experiment is
proposed until the user has rethought the reward and the method.

- reward terms' shares of the return's magnitude over 10000384 steps: stage_clear 0 (sum 0), life_loss 0.945 (sum -2.42e+04), score 0.0549 (sum 1.4e+03)
- entropy: first 3.58, last tenth mean 1.53; explained variance: last tenth mean 0.778
- shot: held on 0.616 of the steps it was pressed (tapped on the rest), over 5189125 shot steps
- lives lost per 10,000 steps: 24.2 over 8052 training games
- clips (under runs/, not committed): impala-stack4-seed1-1000000.mp4, impala-stack4-seed1-10000000.mp4, impala-stack4-seed1-2000000.mp4, impala-stack4-seed1-3000000.mp4, impala-stack4-seed1-4000000.mp4, impala-stack4-seed1-5000000.mp4, impala-stack4-seed1-6000000.mp4, impala-stack4-seed1-7000000.mp4, impala-stack4-seed1-8000000.mp4, impala-stack4-seed1-9000000.mp4
- checkpoint (under runs/): `runs\impala-stack4-seed1\checkpoint.pt`, SHA-256 `9883ced0db377485d6aaa95e34c486c2335820f328ea767ee940186c687a4571`

## What the logs suggest

Hypotheses only, from one arm and one seed: no run tested them. Unless a line says otherwise the
numbers come from the pilot's `curve.jsonl` (every training step), `episodes.jsonl` (8052 training
games) and `gate.json` (30 games), grouped by million steps:

| Steps | score per game | frames per game | lives lost per 10k steps | points per 1k steps | entropy | explained variance | shot down, share of steps | held share of shot steps | presses per 1k steps | r(score, length) |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 to 1M | 19023 | 4688 | 31.7 | 20125 | 3.00 | 0.73 | 0.51 | 0.53 | 240 | +0.53 |
| 1 to 2M | 18031 | 5000 | 29.3 | 17586 | 2.57 | 0.72 | 0.51 | 0.56 | 224 | +0.32 |
| 2 to 3M | 18642 | 5142 | 28.3 | 17622 | 2.50 | 0.71 | 0.53 | 0.59 | 219 | +0.27 |
| 3 to 4M | 19426 | 5516 | 26.0 | 16835 | 2.32 | 0.78 | 0.49 | 0.57 | 209 | +0.18 |
| 4 to 5M | 16325 | 6408 | 21.8 | 11848 | 1.96 | 0.75 | 0.49 | 0.61 | 194 | -0.39 |
| 5 to 6M | 17341 | 6283 | 22.4 | 12960 | 1.92 | 0.71 | 0.53 | 0.63 | 194 | -0.19 |
| 6 to 7M | 16987 | 6327 | 22.1 | 12519 | 1.85 | 0.73 | 0.54 | 0.65 | 189 | -0.13 |
| 7 to 8M | 16236 | 6192 | 22.6 | 12227 | 1.68 | 0.74 | 0.53 | 0.66 | 181 | -0.26 |
| 8 to 9M | 14819 | 7194 | 19.1 | 9503 | 1.58 | 0.76 | 0.52 | 0.67 | 173 | -0.36 |
| 9 to 10M | 14893 | 7427 | 18.3 | 9074 | 1.53 | 0.78 | 0.52 | 0.67 | 170 | -0.40 |

Uniform random actions hold the shot on 0.50 of the steps, with a held share of 0.50 and 250 presses per 1k
steps (by construction, not measured). "Held" means the previous step's action also had the shot
down; a press is a shot step that isn't held. Both count the actions the policy chose, before sticky
actions (0.25) change what the game receives.

What happened: the policy did change, towards living longer. From the first million steps to the
last, lives lost per 10k steps fell from 31.7 to 18.3 and points per 1k steps from 20125 to 9074.
Long games became the low-scoring ones: the correlation of score with length went from +0.53 to
-0.40, and is -0.65 over the gate's games. "Learned: no" is the plan's bar (frames and score both at
least 8876 and 41692, twice random's, and score above 31807), not a flat curve.

1. **The reward pays for delaying deaths and hardly for points.** A life costs as much as 100,000
   points, 4.8 times a whole random game's score (20846). Between the first and last million
   steps the life term improved by 1.34e-03 per step while the score term lost 1.11e-04, so
   the trade gained 12 times what it cost. Every game still ends with three lives lost, so without
   discounting only the score separates two games, and there the gate policy is worse than random
   (mean return -2.842, against -2.792 worked out from random's mean score and three lives). Only discounting
   (gamma 0.995) makes a later death better. The life term's share of the return above says the same.
2. **The stage bonus never gave a signal.** `stage_clear` was 0 in all 8052 training games and in
   the gate's 30, so nothing rewarded clearing a stage.
3. **The shot was not learned, and drifted towards held.** The share of steps with the shot down stayed
   near random's (0.51 to 0.52), while the held share rose from 0.53 to 0.67 and presses fell from 240 to 170
   per 1k steps. A held shot fires once (P14), so this means fewer shots. It looks like only
   part of the answer: presses fell 29% and points per step 55%, so the shots that were fired probably
   also hit less, which no log measures. The presses the game received in the ten recorded games agree:
   57, 51, 55, 50, 46, 44, 49, 42, 42 and 41 per 1,000 frames, from the 1M game to the 10M game.
4. **Whether it avoids enemies can't be told from the recordings.** Staying away from enemies would fit
   longer, lower-scoring games, but the ten recorded games (one per checkpoint, all seed 7, read from
   the `.gthrec` RAM checks) don't show it growing over training:

   | Checkpoint | 1M | 2M | 3M | 4M | 5M | 6M | 7M | 8M | 9M | 10M |
   |---|---|---|---|---|---|---|---|---|---|---|
   | points by frame 3,000 | 15600 | 15500 | 12300 | 5200 | 8100 | 12100 | 21800 | 18200 | 9100 | 4100 |
   | first ship lost at frame | 810 | 630 | 1530 | 4290 | 720 | 1260 | 600 | 810 | 630 | 6030 |
   | share of checks with x <= 40 | 0.68 | 0.62 | 0.28 | 0.55 | 0.61 | 0.42 | 0.54 | 0.54 | 0.59 | 0.50 |

   None of the three has a steady trend, and the 10M game is an outlier next to 9M. (x <= 40 is the
   leftmost 31 of the ship's 204 columns; no random baseline was logged.) Don't design the next
   reward on this one.
5. **No sign of a collapse, but the updates are large.** Over the last million steps the explained variance was
   0.78, and entropy and lives lost per step were still falling. But the mean clip fraction was 0.26 to 0.37 in
   every million steps, and the mean approximate KL 0.019 to 0.028 after the first million (0.008). Those
   are large by common PPO rules of thumb (our judgement: the plan sets no bar), so the logs don't
   rule out the learning rate, the epochs or the clip range as part of the problem. Whether more steps would
   bring the score back under this reward is unknown; it was still falling per step at 10M.

**The frames ratio is understated.** `frames` counts the reset's boot and no-op frames, 911 a game on average at
the gate. Without them the pilot played 1.85 times as long as random, not 1.68 (random's overhead is
assumed equal: its game lengths weren't saved). Both are under the bar of 2, and the score half fails
either way, so the gate's decision doesn't change.

## Checks

- checks.check_actions (exhaustive): Gunbird's mask keeps exactly 36 of the 144 flat actions, one per direction x shot x bomb combination, none twice; 144 actions enumerated, 36 kept, each of the 36 combinations once
- checks.check_evaluator (assertion): a queued 5-game evaluation is skipped when a newer one waits and clip/final/gate jobs never are; a job failing once is retried, twice is recorded as failed and not valid; the last run's held final job waits for the drain, which splits it by seed and merges it in seed order; a perturbed reference logit fails the load check, and LoadCheckFailed escapes pump and drain; set_priority replaces the background process only once its job is done; backlog skip, retry, failure record, held 5-seed final split over 3 workers, LoadCheckFailed from pump and drain, run_now's torch-free pool, priority switch after the running job, perturbed reference
- checks.check_gate (table): go and stop, the learned bar with its random score floor, the stopped run's placeholders, each verdict of each criterion with the near misses, the budget rule; 44 cases
- checks.check_overlap (assertion): on the test core, the overlapped rollout (2 groups, and 1) fills the same buffers, LSTM states, finished games and term sums as the lockstep Trainer over 3 rollouts with a deterministic stub policy (stack 4 and recurrent); with each arm's real policy every buffer entry is written and the update's forward returns the stored log-probs and values; the evaluator's pool workers run below normal priority (at the trainer's once set to normal) and play the same games as at normal priority; planted mutants (group seeds, LSTM state, stack restart, swapped observations, no lower priority) fail; stack-4 stub on cpu: equal over 3 rollouts, 173 games ended; recurrent stub on cpu: equal over 3 rollouts, 164 games ended; 1 group on cpu: equal; stack-4 stub on cuda: equal over 3 rollouts, 173 games ended; recurrent stub on cuda: equal over 3 rollouts, 164 games ended; 1 group on cuda: equal; every arm on-policy, every transition written (cpu, cuda); evaluator worker priority <Priority.BELOW_NORMAL_PRIORITY_CLASS: 16384> below <Priority.NORMAL_PRIORITY_CLASS: 32> (back at <Priority.NORMAL_PRIORITY_CLASS: 32> when set to normal), same games; planted mutants fail
- checks.check_progress (assertion): a rename that keeps failing (as Windows does onto a file another process has open) is logged and skipped, a transient one retried; state writes still raise; the shares come from {game: {term: count}} rows; persistent and transient rename failures, a strict state write, nested reward terms
- checks.check_protocol (assertion): PROTOCOL holds plan.md's values; training's vector env and every evaluation job make their environments from the same EnvSpec through games.factory; Gunbird's env gets plan.md's settings with credits=1; 4 evaluation kinds share the training spec; retro_env got plan.md's 10 settings, credits=1
- checks.check_rank (Hypothesis): U counts against brute force; swapping the arms gives 9 - U; a tie counts 0.5; a rising transform of a key field leaves U unchanged; the key compares left to right; 500 examples
- checks.check_reward (Hypothesis): on random pairs of RAM readings the reward is 1.0 * stages - 1.0 * losses + 0.00001 * points from the harness's term counters; Gunbird's [reward] table is plan.md's; a test-core game's rewards are its weighted terms; 300 RAM pairs over stage, lives, game_over, playing, score; 300 test-core steps' rewards equal their weighted terms
- checks.check_spawn (assertion): a fresh interpreter that runs main.py as __mp_main__, then builds an environment from the pickled env factory (test core), imports gtharness.vecenv and gthrl.envs, and runs the torch-free pool's initializer and random-baseline function as pipeline pickles them, then a worker of the Evaluator's own torch-free pool (spawned): no torch or policy module is loaded, and numpy first loads with OPENBLAS_NUM_THREADS=1; planted mutations (a torch import, numpy before the default) are seen, so the check can fail; env processes and the torch-free pool (probe and a real pool worker) load none of torch, gthrl.ppo, gthrl.policy, gthrl.encoders, evaljob, model, pipeline, and numpy loads with one BLAS thread; planted torch and early-numpy imports are seen

## Deviations from the plan

- The changes made before the run are in plan.md, "Plan changes" (26 GB memory cap, 8,460-minute cap,
  overlapped rollout, evaluator priority).
- The run was recorded as exploratory by choice (route (b)), from a clean tree.
- Route (b)'s reproduction, through the pilot gate, has not been run. Whether to run it for a stopped run
  is the user's decision.
- "What the logs suggest", this section, the stop rule's paragraph under "Pilot diagnosis", the
  two 362-minute figures under "Reproduce" and "Notes" were written after the run, from its fetched logs
  and recordings. The rest is as the run wrote it, and results.json is unchanged.
- The run's files were copied by hand after the run, on TheaterPC, to
  `D:\research\checkpoints\first-loop\`; every copy's size and SHA-256 equals its source's. `impala-stack4-seed1\`
  has the checkpoint, the 10 snapshots and the 10 recordings the plan names, and also the clips, the
  evaluations, `curve.jsonl` and `episodes.jsonl`. Beside it are `gate.json`, `random.json`,
  `measure.json`, `pilot-eval.json`, the progress files and the logs. The clips and recordings hold
  ROM output and are never committed. Paths under `runs/` elsewhere on this page are the run's own clone.

## Figures

- none

## Reproduce

```sh
./run.sh
```

The expected wall clock above is the measure stage's projection for this run (7540 min, measure.json `projected_min`); the run may take up to the 8460-minute cap (plan.md, "Plan changes", 2026-12-10), past which the measure stage blocks it.
The reproduction (route (b), plan.md "Budget") runs through the pilot gate only: `GTHRUN_PYTHON=<CPython 3.12 python.exe> ./run.sh --device cuda --data-dir <harness data> --rom-dir D:\research\roms --ram-cap-gb 26 --exploratory --through-gate`, about 362 minutes, which is what this run took to the same point (the plan's estimate was 280); it checks the pipeline and the gate's decision, and judges no claim.
On Windows, lib/gthrl/check.sh --setup (which run.sh runs) needs `GTHRUN_PYTHON` set to a CPython 3.12 `python.exe`. A resume through the PC launcher repeats every argument, `--exploratory` (and `--through-gate`) included, plus `--resume`.

Expected wall clock: about 125.7 h for a run that passes the gate. This one stopped at the gate after
21,711 s (362 min; `wall_clock_s`).
Tolerances (plan.md): `depth_u: 3`; `history_u: 3`; `nature_learned: 1`; `stack_learned: 1`; `lstm_learned: 1`.
A rerun reproduces when every criterion's verdict is unchanged and each toleranced metric is within its tolerance.

## Notes

- "Clips done: 9" under "Pilot evaluator" counts the clips up to the gate. The tenth, at 10M, was made
  with the gate's games; all ten exist and match their SHA-256 in `clips/index.json`.
- Outputs the plan asks for, from the pilot alone: 5.3 h per 10M steps for `impala-stack4` (19,114 s of
  training, the evaluator running beside it), and `past_stage1_rate` 0 over the gate's 30 games.
- There is no Gunbird expert for later experiments: the only checkpoint is this pilot's, which scores
  below random play.
- `peak_gpu_gb` is the last stage's (the gate). Training peaked at 3.19 GB (`env.memory.stages`).
- Questions for the next plan: a reward in which points or progress can outweigh delaying a death;
  an action that taps the shot, so holding can't waste it; and saving random play's game lengths,
  presses and ship positions, so the pilot has a baseline for them.
