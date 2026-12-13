# reward-sign-smoke - 3M steps of Gunbird with a reward of +1 per score rise, -1 per ship lost, +1 per stage: results

Experiment `2026-12-12-reward-sign-smoke`, run on 2026-12-12 at research `5eb1a1902f79` (code id `inputs.src` `dc8bb0aef0c5`), exploratory. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json).

## Verdicts

| Claim | Verdict | Evidence |
|---|---|---|

## Metrics

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| score_mean | 3.312e+04 | points | 100 | [3.171e+04, 3.456e+04] at 0.95 |
| pilot_score_mean | 1.866e+04 | points | 100 | [1.759e+04, 1.982e+04] at 0.95 |
| random_score_mean | 2.085e+04 | points | 100 | [1.979e+04, 2.195e+04] at 0.95 |
| minus_random_score_mean | 1.228e+04 | points | 100 | [1.054e+04, 1.41e+04] at 0.95 |
| minus_pilot_score_mean | 1.446e+04 | points | 100 | [1.263e+04, 1.63e+04] at 0.95 |
| frames_mean | 5242 | frames | 100 | [5135, 5351] at 0.95 |
| pilot_frames_mean | 5214 | frames | 100 | [5066, 5356] at 0.95 |
| random_frames_mean | 4438 | frames | 100 | [4299, 4566] at 0.95 |
| minus_random_frames_mean | 803.3 | frames | 100 | [637.7, 979.7] at 0.95 |
| minus_pilot_frames_mean | 27.4 | frames | 100 | [-149.6, 207.8] at 0.95 |
| stage_mean | 0 | stages | 100 | [0, 0] at 0.95 |
| pilot_stage_mean | 0 | stages | 100 | [0, 0] at 0.95 |
| random_stage_mean | 0 | stages | 100 | [0, 0] at 0.95 |
| minus_random_stage_mean | 0 | stages | 100 | [0, 0] at 0.95 |
| minus_pilot_stage_mean | 0 | stages | 100 | [0, 0] at 0.95 |
| past_stage1_rate | 0 | 1 | 100 | [0, 0] at 0.95 |
| pilot_past_stage1_rate | 0 | 1 | 100 | [0, 0] at 0.95 |
| random_past_stage1_rate | 0 | 1 | 100 | [0, 0] at 0.95 |
| minus_random_past_stage1_rate | 0 | 1 | 100 | [0, 0] at 0.95 |
| minus_pilot_past_stage1_rate | 0 | 1 | 100 | [0, 0] at 0.95 |
| lives_lost_per_10k_steps | 27.69 | lives | 100 | [27.01, 28.38] at 0.95 |
| pilot_lives_lost_per_10k_steps | 27.87 | lives | 100 | [26.98, 28.85] at 0.95 |
| random_lives_lost_per_10k_steps | 34 | lives | 100 | [32.82, 35.4] at 0.95 |
| minus_random_lives_lost_per_10k_steps | -6.314 | lives | 100 | [-7.882, -4.939] at 0.95 |
| minus_pilot_lives_lost_per_10k_steps | -0.1762 | lives | 100 | [-1.354, 0.9549] at 0.95 |
| points_per_1k_steps | 3.057e+04 | points | 100 | [2.943e+04, 3.175e+04] at 0.95 |
| pilot_points_per_1k_steps | 1.734e+04 | points | 100 | [1.635e+04, 1.841e+04] at 0.95 |
| random_points_per_1k_steps | 2.363e+04 | points | 100 | [2.26e+04, 2.471e+04] at 0.95 |
| minus_random_points_per_1k_steps | 6946 | points | 100 | [5378, 8506] at 0.95 |
| minus_pilot_points_per_1k_steps | 1.324e+04 | points | 100 | [1.169e+04, 1.478e+04] at 0.95 |
| bomb_presses_mean | 248.1 | presses | 100 | [241.5, 254.8] at 0.95 |
| pilot_bomb_presses_mean | 225.3 | presses | 100 | [217.4, 232.9] at 0.95 |
| random_bomb_presses_mean | 220.7 | presses | 100 | [212.2, 228.6] at 0.95 |
| minus_random_bomb_presses_mean | 27.41 | presses | 100 | [17.11, 38.35] at 0.95 |
| minus_pilot_bomb_presses_mean | 22.82 | presses | 100 | [12.58, 32.89] at 0.95 |
| training_sps | 522.3 | steps/s | 1 |  |
| peak_private_gb | 18.81 | GB | 1 |  |
| last_stage_peak_gpu_gb | 0.2556 | GB | 1 |  |

## Outcome

**Carry.** The rule (plan.md, first match wins): carry: past_stage1_rate >= 0.05, or score_mean >= 26,058 and frames_mean >= 4,438; drop: score_mean < 20,846 or frames_mean < 3,994; unclear: otherwise.

The final evaluation at step 3000320, 100 games (seeds 1000 to 1099): score_mean 33,125.0, frames_mean 5,241.5, past_stage1_rate 0.00. What follows by the plan: Propose the 2x2 with this reward.

This is one run at one seed. The intervals below cover the luck of the games played with one checkpoint, not the luck of training, so they don't show that one reward is better than the other.

## This run, the pilot and random play

| Measure | Random play | The pilot at 3M | This run at 3M | Minus random | Minus the pilot |
|---|---|---|---|---|---|
| Score per game | 20,846 [19,794, 21,951] | 18,665 [17,586, 19,821] | 33,125 [31,712, 34,559] | 12,279 [10,536, 14,102] | 14,460 [12,634, 16,295] |
| Frames per game | 4,438 [4,299, 4,566] | 5,214 [5,066, 5,356] | 5,242 [5,135, 5,351] | 803 [638, 980] | 27 [-150, 208] |
| Stages cleared per game | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| Share of games past stage 1 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| Ships lost per 10,000 steps | 34.0 [32.8, 35.4] | 27.9 [27.0, 28.9] | 27.7 [27.0, 28.4] | -6.3 [-7.9, -4.9] | -0.2 [-1.4, 1.0] |
| Points per 1,000 steps | 23,629 [22,605, 24,708] | 17,338 [16,350, 18,415] | 30,575 [29,426, 31,750] | 6,946 [5,378, 8,506] | 13,237 [11,689, 14,776] |
| Bomb presses per game (an upper bound on bombs used) | 220.7 [212.2, 228.6] | 225.3 [217.4, 232.9] | 248.1 [241.5, 254.8] | 27.4 [17.1, 38.4] | 22.8 [12.6, 32.9] |

100 games each, one credit. Brackets are 95% percentile bootstrap intervals over the games (10,000 resamples, seed 0). Frames include the reset's. A bomb press is the button going down in the inputs the game received, sticky actions included: a press with no bomb left, or during one, does nothing.

## Training, this run

| Steps | games | score per game | frames per game | stages cleared, mean | games past stage 1, share | ships lost per 10k steps | points per 1k steps | entropy | explained variance | approximate KL | clip fraction | shot down, share of steps | held share of shot steps | shot presses per 1k steps | score rises: count (share of the reward) | ships lost: count (share of the reward) | stages: count (share of the reward) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 to 0.5M | 539 | 19,947 | 4,574 | 0.000 | 0.000 | 32.7 | 21,830 | 3.37 | 0.86 | 0.0018 | 0.10 | 0.49 | 0.50 | 250 | 20,734 (0.927) | 1,634 (0.073) | 0 (0.000) |
| 0.5M to 1M | 548 | 24,512 | 4,560 | 0.000 | 0.000 | 32.9 | 26,883 | 3.29 | 0.97 | 0.0023 | 0.14 | 0.54 | 0.54 | 249 | 24,198 (0.936) | 1,642 (0.064) | 0 (0.000) |
| 1M to 1.5M | 513 | 28,708 | 4,775 | 0.000 | 0.000 | 30.8 | 29,672 | 3.17 | 0.98 | 0.0028 | 0.16 | 0.51 | 0.52 | 248 | 26,289 (0.945) | 1,541 (0.055) | 0 (0.000) |
| 1.5M to 2M | 486 | 31,234 | 5,032 | 0.000 | 0.000 | 29.2 | 30,375 | 3.00 | 0.98 | 0.0031 | 0.18 | 0.50 | 0.51 | 243 | 26,694 (0.948) | 1,461 (0.052) | 0 (0.000) |
| 2M to 2.5M | 476 | 32,026 | 5,104 | 0.000 | 0.000 | 28.6 | 30,486 | 2.90 | 0.98 | 0.0034 | 0.19 | 0.50 | 0.51 | 243 | 27,247 (0.950) | 1,427 (0.050) | 0 (0.000) |
| 2.5M to 3M | 472 | 32,083 | 5,177 | 0.000 | 0.000 | 28.1 | 30,115 | 2.83 | 0.99 | 0.0038 | 0.20 | 0.54 | 0.56 | 238 | 27,448 (0.951) | 1,411 (0.049) | 0 (0.000) |

## Training, the pilot

| Steps | games | score per game | frames per game | stages cleared, mean | games past stage 1, share | ships lost per 10k steps | points per 1k steps | entropy | explained variance | approximate KL | clip fraction | shot down, share of steps | held share of shot steps | shot presses per 1k steps | points: count (share of the reward) | ships lost: count (share of the reward) | stages: count (share of the reward) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 to 0.5M | 535 | 19,327 | 4,600 | 0.000 | 0.000 | 32.4 | 20,988 | 3.25 | 0.70 | 0.0044 | 0.19 | 0.52 | 0.53 | 245 | 10,487,900 (0.061) | 1,620 (0.939) | 0 (0.000) |
| 0.5M to 1M | 514 | 18,707 | 4,779 | 0.000 | 0.000 | 30.9 | 19,262 | 2.75 | 0.76 | 0.0118 | 0.33 | 0.51 | 0.54 | 235 | 9,625,700 (0.059) | 1,546 (0.941) | 0 (0.000) |
| 1M to 1.5M | 505 | 18,136 | 4,872 | 0.000 | 0.000 | 30.3 | 18,275 | 2.67 | 0.73 | 0.0180 | 0.36 | 0.51 | 0.55 | 229 | 9,132,200 (0.057) | 1,512 (0.943) | 0 (0.000) |
| 1.5M to 2M | 471 | 17,918 | 5,137 | 0.000 | 0.000 | 28.3 | 16,898 | 2.47 | 0.71 | 0.0244 | 0.38 | 0.51 | 0.57 | 219 | 8,443,900 (0.056) | 1,413 (0.944) | 0 (0.000) |
| 2M to 2.5M | 473 | 17,811 | 5,138 | 0.000 | 0.000 | 28.4 | 16,889 | 2.49 | 0.71 | 0.0263 | 0.37 | 0.54 | 0.60 | 218 | 8,439,400 (0.056) | 1,418 (0.944) | 0 (0.000) |
| 2.5M to 3M | 472 | 19,475 | 5,147 | 0.000 | 0.000 | 28.2 | 18,383 | 2.51 | 0.71 | 0.0251 | 0.37 | 0.52 | 0.57 | 219 | 9,223,900 (0.061) | 1,417 (0.939) | 0 (0.000) |

A shot step is held when the step before it also had the shot down, and a press otherwise. The two runs' rewards have different units, so only the game's own numbers compare. Returns differ in scale too, which explained variance, KL and the clip fraction are there to show.

## Evaluations during training

| Steps | 5-game score | 5-game frames | 5-game stages | clip: score | clip: frames | clip: stages |
|---|---|---|---|---|---|---|
| 1M | 23,180 | 4,588 | 0.0 | 31,500 | 4,429 | 0 |
| 2M | 29,940 | 5,345 | 0.0 | 29,500 | 4,773 | 0 |
| 3M | (final) | (final) | (final) | 27,700 | 4,769 | 0 |

Too few games to judge by. The clips and recordings are under runs/ (ROM output, not committed).

## Files

- checkpoint: `impala-stack4-seed1/checkpoint.pt` at step 3000320, SHA-256 `40d23eb585b45e9bdf219b27c27327a219e5daa8df39937d5fea5a43a6b44709`
- the pilot's snapshot: SHA-256 `009d5af0f1e1005819d4708b789ecbb47b29e88f45d98d5babac2eb334ab3f41`
- baselines: 100 random games and 100 of the pilot's; all 100 + 5 recorded ones the same; load check 0
- machine: {'cores': 8, 'cpu': 'AMD64 Family 25 Model 33 Stepping 2, AuthenticAMD', 'device': {'device': 'cuda', 'gpu': 'NVIDIA GeForce RTX 3080', 'torch': '2.10.0+cu128'}, 'platform': 'Windows-11-10.0.26200-SP0', 'ram_bytes': 34276691968, 'threads': 16}

## Checks

- checks.check_baseline (assertion): the continuation's games.csv gives random play's 100 games and plan.md's means; a changed field, a missing game and a short record are each reported and equal games aren't; a pilot file that is missing or has another hash is refused and nothing is installed, a good one is copied and a resume needs no source; another games.csv is refused; imported code that was edited, added to or committed differently is refused; 100 recorded games, 5 changed fields, missing and short records, 2 bad pilot files, another games.csv, 3 changes to the imported code
- checks.check_bombs (assertion): on recorded test-core games with scripted actions a tap is 1 press, a hold 1, two taps 2, none 0; with sticky actions, which repeat or drop a tap, the count agrees with the lives the core took for each frame of bomb; the bomb's button is not the shot's, and Gunbird's is a; 5 scripted games; 20 sticky games agree with the lives the core took (10 with a repeated press, 17 with a dropped one); Gunbird's bomb is a
- checks.check_curve (assertion): the full scale is the pilot's except the stop and the final seeds: 1,465 iterations to step 3,000,320 on a learning rate that has fallen to 2.2e-4 of a 12,207-iteration schedule, snapshots at 1M, 2M and 3M; through write_status on a made-up log, the finished curve ends there with the final evaluation at 100%, and one iteration less is still training; 1,465 iterations to step 3000320; 30 curve rows; the pilot's other settings unchanged
- checks.check_imported (the continuation's checks): its check_actions, check_protocol, check_overlap, check_evaluator, run on this experiment's games.py, evaljob.py and progress.py; check_actions: 144 actions enumerated, 36 kept, each of the 36 combinations once; check_protocol: 4 evaluation kinds share the training spec; retro_env got plan.md's 10 settings, credits=1; check_overlap: stack-4 stub on cpu: equal over 3 rollouts, 173 games ended; recurrent stub on cpu: equal over 3 rollouts, 164 games ended; 1 group on cpu: equal; stack-4 stub on cuda: equal over 3 rollouts, 173 games ended; recurrent stub on cuda: equal over 3 rollouts, 164 games ended; 1 group on cuda: equal; every arm on-policy, every transition written (cpu, cuda); evaluator worker priority <Priority.BELOW_NORMAL_PRIORITY_CLASS: 16384> below <Priority.NORMAL_PRIORITY_CLASS: 32> (back at <Priority.NORMAL_PRIORITY_CLASS: 32> when set to normal), same games; planted mutants fail; check_evaluator: backlog skip, retry, failure record, held 5-seed final split over 3 workers, LoadCheckFailed from pump and drain, run_now's torch-free pool, priority switch after the running job, perturbed reference
- checks.check_progress (assertion): a rename that keeps failing (as Windows does onto a file another process has open) is logged and skipped, a transient one retried; state writes still raise; the shares come from {game: {term: count}} rows; persistent and transient rename failures, a strict state write, nested reward terms
- checks.check_restart (assertion): main() with a run's ledger or state there and no --resume exits naming --resume and leaves every file as it was; with --resume, or in an empty folder, it goes on to entry.Run, which keeps or starts the ledger; refused over a ledger and over a state folder with every file unchanged; a first start and a resume go on, the resume appending to the ledger
- checks.check_reward (table, Hypothesis): the 8 combinations of a score rise, a lost ship and a stage clear as worked by hand, and +1 for 200 and for 10,000 points; on random pairs of RAM readings the reward is the table's rule over the harness's counts; a test-core game's rewards are the rule's and its weighted terms, with a step that scores and loses a ship; versions that add the terms up or pay by size fail; 9 rows; 300 RAM pairs over stage, lives, game_over, playing, score; 600 test-core steps, 14 of them with a score rise and a lost ship; both planted mistakes found
- checks.check_rule (table): each outcome of the rule with values on and just under every boundary, 5 and 4 of 100 games past stage 1 through gthrl's own summary; the bootstrap intervals of a mean, a rate and a difference; the training table's edges and sums; 12 cases; 5 of 100 games past stage 1 carries, 4 doesn't; intervals and bins as worked by hand
- checks.check_spawn (assertion): a fresh interpreter that runs main.py as __mp_main__, then builds an environment from the pickled env factory (test core), imports gtharness.vecenv and gthrl.envs, and runs the torch-free pool's initializer and random-baseline function as pipeline pickles them, then a worker of the Evaluator's own torch-free pool (spawned): no torch or policy module is loaded, and numpy first loads with OPENBLAS_NUM_THREADS=1; planted mutations (a torch import, numpy before the default) are seen, so the check can fail; env processes and the torch-free pool (probe and a real pool worker) load none of torch, gthrl.ppo, gthrl.policy, gthrl.encoders, evaljob, model, pipeline, stages, and numpy loads with one BLAS thread; planted torch and early-numpy imports are seen

## Deviations from the plan

- The run took two jobs: the first lost an evaluation worker before training, and the same commit was resumed (Notes, "One evaluation worker died").
- Downloads weren't measured against the 100 MB budgeted (Notes).
- plan.md changed after approval in one word and its status: its "Smoke" paragraph now says "non-finite weight" instead of "non-finite loss", which is what the smoke plants. Both stop the run the same way.

## Figures

- none

## Reproduce

```sh
./run.sh
```

The full command, on TheaterPC: `GTHRUN_PYTHON=<CPython 3.12 python.exe> ./run.sh --device cuda --data-dir <harness data> --rom-dir D:\research\roms --pilot-dir D:\research\checkpoints\first-loop --ram-cap-gb 26 --exploratory`; a resume repeats every argument plus `--resume`.
The baselines need first-loop's files (`--pilot-dir`), which run.sh can't remake. No reproduction is planned (plan.md, "Budget"), and one would be a new sample, not a repeat.

Expected wall clock: about 2 h (this run's two jobs took 115 min, 6 of them in the job that died). The plan's budget is 3.3 h, with setup and checks.
Tolerances (plan.md): `score_mean: 40%`; `frames_mean: 20%`; `past_stage1_rate: 0.2`.
A rerun reproduces when every criterion's verdict is unchanged and each toleranced metric is within its tolerance.

## Notes

- **The agent scores more in the same time.** It survives as long as the pilot's did at 3M (27 frames more, interval -150 to 208) and loses ships at the same rate, but makes 30,575 points per 1,000 steps against 17,338. It outscores the pilot on 93 of the 100 shared seeds, and 99 of its 100 games beat random play's average.
- **It doesn't get further.** No game cleared stage 1, in the evaluations or in training. The rule's score and frames bars gave the outcome, not distance, and the 2x2 is judged on distance.
- **The score levelled off.** Training games averaged 31,234 points from 1.5M to 2M steps and 32,083 from 2.5M to 3M. Entropy was still falling. This run can't say whether more steps would help.
- **PPO shows no sign of trouble with the larger returns.** Explained variance averaged about 0.97 or more in every row after 0.5M steps, and the approximate KL and clip fraction stayed below the pilot's in every row.
- **Bomb presses rose by about 10%** (248 per game, against 225 for the pilot and 221 for random play). A press isn't a bomb used, so this doesn't say the agent uses bombs better or worse.
- **One evaluation worker died, before training.** The first job ended at 19:55:28 ET with `BrokenProcessPool`, as the pilot's 100 baseline games were finishing (stage peak 13.00 GB private, 7.45 GB resident, on a 34.3 GB machine). No training had started. The same commit was resumed: it kept random play's games, replayed the pilot's 100, and every recorded game matched. The continuation had the same kind of death the same day (16:59 ET). Windows logged nothing `claude` can read, and the cause is unknown. Counting bombs on 24 of that job's recordings (two of its eight workers'), 20 times each, didn't reproduce it.
- **Wall clock.** The two jobs took 6 and 109 minutes. `wall_clock_s` says 111 in all, because the job that died stopped updating its ledger 4 minutes before its end.
- **Two review nits stay in the code.** Fixing a comment in `src/` would change the fingerprint that ties these results to it. (1) Some comments cite plan sections, and P7, of first-loop's plan.md, not this one. (2) After a failed baseline comparison, `--resume` compares the stored games again and doesn't replay them, so remove `baselines/random.json` and `pilot.json` first.
- **Downloads weren't measured.** CUDA PyTorch came from the cache.
- **Per-game data.** [games.csv](games.csv) has every evaluated game with its bomb presses: random play's 100, the pilot's 100, the evaluations and clip games at 1M and 2M, and the final 100 and clip. The table above can be recomputed from it.
- **Outputs.** The checkpoint, snapshots, recordings, clips, evaluations and logs are in `D:\research\checkpoints\reward-sign-smoke\` on TheaterPC (2,050 files, each equal to its source by SHA-256). `baselines/recordings/pilot` also holds the dead job's 88 recordings, 5 of them incomplete; `baselines/pilot.json` names the ones that count. The final policy's game for rendering is seed 7, in `recordings/3000000-clip-ddf24f80`.
