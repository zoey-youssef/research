# first-loop-continue - train first-loop's Gunbird pilot on from 10M to 25M steps, unchanged: results

Experiment `2026-12-12-first-loop-continue`, run on 2026-12-12 at research `d0e67adcb204` (code id `inputs.src` `3f4fd489e4ab`), exploratory. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json).

## Verdicts

| Claim | Verdict | Evidence |
|---|---|---|

## Metrics

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| score_mean | 1.92e+04 | points | 30 | [1.674e+04, 2.17e+04] at 0.95 |
| frames_mean | 7550 | frames | 30 | [6965, 8093] at 0.95 |
| past_stage1_rate | 0 | 1 | 30 |  |
| stage_mean | 0 | stages | 30 |  |
| clear_rate | 0 | 1 | 30 |  |
| lives_lost_per_10k_steps | 18.07 | lives | 30 |  |
| played_frames_mean | 6639 | frames | 30 |  |
| pilot_score_mean | 1.578e+04 | points | 30 |  |
| pilot_frames_mean | 7445 | frames | 30 |  |
| pilot_past_stage1_rate | 0 | 1 | 30 |  |
| pilot_stage_mean | 0 | stages | 30 |  |
| pilot_lives_lost_per_10k_steps | 18.37 | lives | 30 |  |
| pilot_played_frames_mean | 6534 | frames | 30 |  |
| random_score_mean | 2.085e+04 | points | 100 |  |
| random_frames_mean | 4438 | frames | 100 |  |
| random_past_stage1_rate | 0 | 1 | 100 |  |
| random_stage_mean | 0 | stages | 100 |  |
| random_lives_lost_per_10k_steps | 34 | lives | 100 |  |
| random_played_frames_mean | 3529 | frames | 100 |  |
| training_sps | 534.6 | steps/s | 1 |  |
| peak_private_gb | 18.73 | GB | 1 |  |
| last_stage_peak_gpu_gb | 0.255 | GB | 1 |  |

## Outcome

**Stalled.** The rule (plan.md, first match wins): learned: frames_mean >= 8,876 and score_mean >= 41,692; progressing: not learned, and frames_mean >= 8,876 or past_stage1_rate >= 0.1; stalled: otherwise.

The final evaluation at 24999936 steps, 30 games (seeds 1000 to 1029): frames_mean 7,550.5, score_mean 19,196.7, past_stage1_rate 0. What follows by the plan: Stop training this setup; rethink the reward and the update size first.

This is one run of one arm: the intervals below cover the luck of 30 games with this checkpoint, not the luck of training. The learning rate fell to 0 at 25M steps, so a curve that is flat near the end may be the schedule and not the method's limit.

## At 10M and at 25M

| Measure | Random play | At 10M | At 25M |
|---|---|---|---|
| Score per game | 20,846 | 15,780 | 19,197 [16,740, 21,697] |
| Frames per game | 4,438 | 7,445 | 7,550 [6,965, 8,093] |
| Frames per game without the reset's | 3,529 | 6,534 | 6,639 |
| Stages cleared, mean | 0.00 | 0.00 | 0.00 |
| Share of games past stage 1 | 0.00 | 0.00 | 0.00 |
| Lives lost per 10,000 steps | 34.0 | 18.4 | 18.1 |
| Training games: score | | 14,893 | 18,758 |
| Training games: frames | | 7,427 | 7,274 |
| Training games: stages cleared, mean | | 0.00 | 0.00 |
| Training: lives lost per 10,000 steps | | 18.3 | 19.0 |

Evaluations: 30 games at 10M, 30 at 25M, 100 random games; brackets are 95% percentile bootstrap intervals over the games (10000 resamples, seed 0). Training rows: the last 1M steps before each point. Frames include the reset's boot and no-op frames unless the row says otherwise.

## Training, by 1M steps

| Steps | games | score per game | frames per game | stages cleared, mean | games past stage 1, share | lives lost per 10k steps | points per 1k steps | entropy | explained variance | approximate KL | clip fraction | shot down, share of steps | held share of shot steps | presses per 1k steps | life term's share of the reward | score term's share | stage term's share |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 to 1M | 1049 | 19,023 | 4,688 | 0.000 | 0.000 | 31.7 | 20,125 | 3.00 | 0.73 | 0.0081 | 0.26 | 0.51 | 0.53 | 240 | 0.940 | 0.060 | 0.000 |
| 1M to 2M | 976 | 18,031 | 5,000 | 0.000 | 0.000 | 29.3 | 17,586 | 2.57 | 0.72 | 0.0212 | 0.37 | 0.51 | 0.56 | 224 | 0.943 | 0.057 | 0.000 |
| 2M to 3M | 945 | 18,642 | 5,142 | 0.000 | 0.000 | 28.3 | 17,622 | 2.50 | 0.71 | 0.0257 | 0.37 | 0.53 | 0.59 | 219 | 0.941 | 0.059 | 0.000 |
| 3M to 4M | 868 | 19,426 | 5,516 | 0.000 | 0.000 | 26.0 | 16,835 | 2.32 | 0.78 | 0.0253 | 0.35 | 0.49 | 0.57 | 209 | 0.939 | 0.061 | 0.000 |
| 4M to 5M | 726 | 16,325 | 6,408 | 0.000 | 0.000 | 21.8 | 11,848 | 1.96 | 0.75 | 0.0280 | 0.34 | 0.49 | 0.61 | 194 | 0.948 | 0.052 | 0.000 |
| 5M to 6M | 745 | 17,341 | 6,283 | 0.000 | 0.000 | 22.4 | 12,960 | 1.92 | 0.71 | 0.0279 | 0.34 | 0.53 | 0.63 | 194 | 0.945 | 0.055 | 0.000 |
| 6M to 7M | 738 | 16,987 | 6,327 | 0.000 | 0.000 | 22.1 | 12,519 | 1.85 | 0.73 | 0.0262 | 0.33 | 0.54 | 0.65 | 189 | 0.946 | 0.054 | 0.000 |
| 7M to 8M | 756 | 16,236 | 6,192 | 0.000 | 0.000 | 22.6 | 12,227 | 1.68 | 0.74 | 0.0258 | 0.31 | 0.53 | 0.66 | 181 | 0.949 | 0.051 | 0.000 |
| 8M to 9M | 636 | 14,819 | 7,194 | 0.000 | 0.000 | 19.1 | 9,503 | 1.58 | 0.76 | 0.0219 | 0.28 | 0.52 | 0.67 | 173 | 0.953 | 0.047 | 0.000 |
| 9M to 10M | 613 | 14,893 | 7,427 | 0.000 | 0.000 | 18.3 | 9,074 | 1.53 | 0.78 | 0.0194 | 0.27 | 0.52 | 0.67 | 170 | 0.953 | 0.047 | 0.000 |
| 10M to 11M | 607 | 15,967 | 7,417 | 0.000 | 0.000 | 18.4 | 9,851 | 1.45 | 0.74 | 0.0171 | 0.25 | 0.53 | 0.69 | 164 | 0.949 | 0.051 | 0.000 |
| 11M to 12M | 627 | 17,908 | 7,299 | 0.000 | 0.000 | 18.8 | 11,263 | 1.41 | 0.71 | 0.0152 | 0.23 | 0.55 | 0.70 | 163 | 0.944 | 0.056 | 0.000 |
| 12M to 13M | 602 | 18,235 | 7,512 | 0.000 | 0.000 | 18.1 | 11,061 | 1.41 | 0.74 | 0.0132 | 0.23 | 0.52 | 0.69 | 163 | 0.942 | 0.058 | 0.000 |
| 13M to 14M | 609 | 18,335 | 7,513 | 0.000 | 0.000 | 18.3 | 11,087 | 1.45 | 0.73 | 0.0114 | 0.21 | 0.51 | 0.68 | 162 | 0.943 | 0.057 | 0.000 |
| 14M to 15M | 597 | 16,983 | 7,577 | 0.000 | 0.000 | 17.9 | 10,163 | 1.49 | 0.75 | 0.0092 | 0.20 | 0.48 | 0.66 | 162 | 0.946 | 0.054 | 0.000 |
| 15M to 16M | 585 | 16,051 | 7,756 | 0.000 | 0.000 | 17.5 | 9,359 | 1.53 | 0.78 | 0.0075 | 0.18 | 0.49 | 0.66 | 166 | 0.949 | 0.051 | 0.000 |
| 16M to 17M | 558 | 16,056 | 8,058 | 0.000 | 0.000 | 16.8 | 8,977 | 1.52 | 0.77 | 0.0064 | 0.17 | 0.51 | 0.67 | 168 | 0.949 | 0.051 | 0.000 |
| 17M to 18M | 562 | 16,006 | 8,033 | 0.000 | 0.000 | 16.8 | 8,969 | 1.56 | 0.75 | 0.0051 | 0.15 | 0.51 | 0.67 | 168 | 0.949 | 0.051 | 0.000 |
| 18M to 19M | 556 | 15,117 | 8,087 | 0.000 | 0.000 | 16.7 | 8,389 | 1.58 | 0.77 | 0.0039 | 0.13 | 0.49 | 0.65 | 170 | 0.952 | 0.048 | 0.000 |
| 19M to 20M | 562 | 14,050 | 8,042 | 0.000 | 0.000 | 16.8 | 7,908 | 1.68 | 0.78 | 0.0029 | 0.10 | 0.50 | 0.65 | 174 | 0.955 | 0.045 | 0.000 |
| 20M to 21M | 560 | 15,277 | 8,048 | 0.000 | 0.000 | 16.8 | 8,593 | 1.80 | 0.75 | 0.0020 | 0.08 | 0.51 | 0.65 | 180 | 0.951 | 0.049 | 0.000 |
| 21M to 22M | 555 | 15,963 | 8,134 | 0.004 | 0.004 | 16.6 | 8,837 | 2.01 | 0.75 | 0.0013 | 0.05 | 0.51 | 0.62 | 191 | 0.948 | 0.050 | 0.001 |
| 22M to 23M | 595 | 17,585 | 7,622 | 0.000 | 0.000 | 17.9 | 10,429 | 2.35 | 0.71 | 0.0007 | 0.03 | 0.53 | 0.61 | 209 | 0.945 | 0.055 | 0.000 |
| 23M to 24M | 645 | 18,041 | 7,094 | 0.000 | 0.000 | 19.3 | 11,663 | 2.67 | 0.67 | 0.0003 | 0.01 | 0.53 | 0.58 | 224 | 0.943 | 0.057 | 0.000 |
| 24M to 25M | 631 | 18,758 | 7,274 | 0.000 | 0.000 | 19.0 | 11,871 | 2.71 | 0.65 | 0.0001 | 0.00 | 0.53 | 0.57 | 226 | 0.941 | 0.059 | 0.000 |

Up to 10M the rows are first-loop's pilot. A shot step is held when the step before it also had the shot down, and a press otherwise.

## Evaluations during training

| Steps | 5-game score | 5-game frames | 5-game stages | clip: score | clip: frames | clip: stages |
|---|---|---|---|---|---|---|
| 11M | 12,740 | 7,893 | 0.0 | 10,900 | 8,165 | 0 |
| 12M | 19,020 | 7,946 | 0.0 | 27,300 | 7,149 | 0 |
| 13M | 22,220 | 7,366 | 0.0 | 18,900 | 6,985 | 0 |
| 14M | 17,500 | 7,909 | 0.0 | 5,800 | 8,813 | 0 |
| 15M | 14,320 | 7,702 | 0.0 | 24,000 | 7,713 | 0 |
| 16M | 15,880 | 7,527 | 0.0 | 8,600 | 8,889 | 0 |
| 17M | 13,160 | 8,507 | 0.0 | 12,200 | 6,829 | 0 |
| 18M | 17,700 | 7,637 | 0.0 | 10,200 | 8,133 | 0 |
| 19M | 14,800 | 7,782 | 0.0 | 22,700 | 7,889 | 0 |
| 20M | 17,380 | 7,366 | 0.0 | 20,300 | 7,733 | 0 |
| 21M | 15,280 | 8,445 | 0.0 | 15,900 | 8,485 | 0 |
| 22M | 14,740 | 7,677 | 0.0 | 11,300 | 8,453 | 0 |
| 23M | 19,340 | 6,553 | 0.0 | 12,800 | 7,885 | 0 |
| 24M | 16,960 | 7,438 | 0.0 | 10,300 | 9,657 | 0 |
| 25M | (final) | (final) | (final) | 8,000 | 9,453 | 0 |

Too few games to judge by: the training games above show the trend. The clips and recordings are under runs/ (ROM output, not committed).

## Files

- start: first-loop's checkpoint, SHA-256 `9883ced0db377485d6aaa95e34c486c2335820f328ea767ee940186c687a4571`
- end: `impala-stack4-seed1/checkpoint.pt` at step 24999936, SHA-256 `e125014a8dd830adb9f8c677d62443e71ed7d289eb5203d1eeba910d02d21ba2`
- start checks: 100 random games and 30 games at 10M replayed, 0 differences from first-loop; load check 0
- machine: {'cores': 8, 'cpu': 'AMD64 Family 25 Model 33 Stepping 2, AuthenticAMD', 'device': {'device': 'cuda', 'gpu': 'NVIDIA GeForce RTX 3080', 'torch': '2.10.0+cu128'}, 'platform': 'Windows-11-10.0.26200-SP0', 'ram_bytes': 34276691968, 'threads': 16}

## Checks

- checks.check_actions (exhaustive): Gunbird's mask keeps exactly 36 of the 144 flat actions, one per direction x shot x bomb combination, none twice; 144 actions enumerated, 36 kept, each of the 36 combinations once
- checks.check_continue (assertion): on the test core, a run saved part-way and resumed through install_pilot and RunTrainer has the saved run's iteration, step, weights, Adam state, settings, random states and next learning rate, and on the CPU its next two iterations are bit-identical; a wrong hash, a missing file, no checkpoint, another seed, schedule or setting are refused; the source files are unchanged; a later checkpoint isn't overwritten; every kind of start-check difference is reported; a non-finite loss or weight is seen; resumed exactly on cpu, cuda (next two iterations bit-identical on the CPU); 6 refusals; source unchanged; each start-check difference and non-finite value seen
- checks.check_curve (assertion): through write_status at the full scale, on a made-up log of all 12,207 iterations: the finished curve ends at step 24,999,936 with the final evaluation, every other evaluation sits at the first row at or past its step, and an unfinished run gets no extra row; 250 rows, the last at step 24999936 with the final evaluation; 16 evaluations from 10M to 25M
- checks.check_evaluator (assertion): a queued 5-game evaluation is skipped when a newer one waits and clip/final/gate jobs never are; a job failing once is retried, twice is recorded as failed and not valid; the last run's held final job waits for the drain, which splits it by seed and merges it in seed order; a perturbed reference logit fails the load check, and LoadCheckFailed escapes pump and drain; set_priority replaces the background process only once its job is done; backlog skip, retry, failure record, held 5-seed final split over 3 workers, LoadCheckFailed from pump and drain, run_now's torch-free pool, priority switch after the running job, perturbed reference
- checks.check_overlap (assertion): on the test core, the overlapped rollout (2 groups, and 1) fills the same buffers, LSTM states, finished games and term sums as the lockstep Trainer over 3 rollouts with a deterministic stub policy (stack 4 and recurrent); with each arm's real policy every buffer entry is written and the update's forward returns the stored log-probs and values; the evaluator's pool workers run below normal priority (at the trainer's once set to normal) and play the same games as at normal priority; planted mutants (group seeds, LSTM state, stack restart, swapped observations, no lower priority) fail; stack-4 stub on cpu: equal over 3 rollouts, 173 games ended; recurrent stub on cpu: equal over 3 rollouts, 164 games ended; 1 group on cpu: equal; stack-4 stub on cuda: equal over 3 rollouts, 173 games ended; recurrent stub on cuda: equal over 3 rollouts, 164 games ended; 1 group on cuda: equal; every arm on-policy, every transition written (cpu, cuda); evaluator worker priority <Priority.BELOW_NORMAL_PRIORITY_CLASS: 16384> below <Priority.NORMAL_PRIORITY_CLASS: 32> (back at <Priority.NORMAL_PRIORITY_CLASS: 32> when set to normal), same games; planted mutants fail
- checks.check_progress (assertion): a rename that keeps failing (as Windows does onto a file another process has open) is logged and skipped, a transient one retried; state writes still raise; the shares come from {game: {term: count}} rows; persistent and transient rename failures, a strict state write, nested reward terms
- checks.check_protocol (assertion): PROTOCOL holds plan.md's values; training's vector env and every evaluation job make their environments from the same EnvSpec through games.factory; Gunbird's env gets plan.md's settings with credits=1; 4 evaluation kinds share the training spec; retro_env got plan.md's 10 settings, credits=1
- checks.check_restart (assertion): main() with a run's ledger or state there and no --resume exits naming --resume and leaves every file as it was; with --resume, or in an empty folder, it goes on to entry.Run, which keeps or starts the ledger; refused over a ledger and over a state folder with every file unchanged; a first start and a resume go on, the resume appending to the ledger
- checks.check_reward (Hypothesis): on random pairs of RAM readings the reward is 1.0 * stages - 1.0 * losses + 0.00001 * points from the harness's term counters; Gunbird's [reward] table is plan.md's; a test-core game's rewards are its weighted terms; 300 RAM pairs over stage, lives, game_over, playing, score; 300 test-core steps' rewards equal their weighted terms
- checks.check_rule (table): each outcome of the rule with values on and just under every boundary, 3 and 2 of 30 games past stage 1 through gthrl's own summary; the bootstrap interval; the per-million bins' edges and sums; 12 cases; 3 of 30 is progressing, 2 of 30 stalled; interval and bins as worked by hand
- checks.check_spawn (assertion): a fresh interpreter that runs main.py as __mp_main__, then builds an environment from the pickled env factory (test core), imports gtharness.vecenv and gthrl.envs, and runs the torch-free pool's initializer and random-baseline function as pipeline pickles them, then a worker of the Evaluator's own torch-free pool (spawned): no torch or policy module is loaded, and numpy first loads with OPENBLAS_NUM_THREADS=1; planted mutations (a torch import, numpy before the default) are seen, so the check can fail; env processes and the torch-free pool (probe and a real pool worker) load none of torch, gthrl.ppo, gthrl.policy, gthrl.encoders, evaljob, model, pipeline, and numpy loads with one BLAS thread; planted torch and early-numpy imports are seen

## Deviations from the plan

- none

## Figures

- none

## Reproduce

```sh
./run.sh
```

The full command, on TheaterPC: `GTHRUN_PYTHON=<CPython 3.12 python.exe> ./run.sh --device cuda --data-dir <harness data> --rom-dir D:\research\roms --pilot-dir D:\research\checkpoints\first-loop --ram-cap-gb 26 --exploratory`; a resume repeats every argument plus `--resume`.
It starts from first-loop's 10M checkpoint, which run.sh can't remake: without `--pilot-dir`'s files there is no rerun. No reproduction is planned (plan.md, "Budget"), and one would be a second sample from that checkpoint, not a repeat.

Expected wall clock: about 9.7 h (the plan's budget); this run took 7.9 h (476 min).
Tolerances (plan.md): `score_mean: 40%`; `frames_mean: 20%`; `past_stage1_rate: 0.2`.
A rerun reproduces when every criterion's verdict is unchanged and each toleranced metric is within its tolerance.

## Notes

- **No clear change from 10M to 25M.** Over 30 games each, frames per game differ by +106 [-560, 750] and score by +3,417 [-13, 6,963] (95% percentile bootstrap intervals of the difference in means, 10,000 resamples, seed 0, the two sets of games resampled independently). The agent still scores no more than random play on average, though its games are longer.
- **Games got longer, then shorter again.** Training games averaged 8,033 to 8,134 frames in each 1M steps from 16M to 22M, and 7,094 from 23M to 24M. Even the best of these is under the rule's 8,876. The rule reads only the final policy, which comes after the drop.
- **Entropy alone doesn't explain the drop.** Entropy had been rising since about 13M, from 1.41 (12M to 13M) to 2.01 (21M to 22M), while games got longer, from 7,512 to 8,134 frames. Only its last part, up to 2.71 (24M to 25M), came with shorter games. The learning rate fell from 3e-5 to 0 over those last 3M steps, and the updates became tiny. One possible cause is the entropy bonus (0.01) outweighing a weak policy gradient, but this run doesn't test any cause. The drop and the rise in entropy were found by looking at the finished run; the plan didn't set them as questions.
- **Does the score come back? Only partly, and not while games were long.** This is the plan's second question. Points per 1,000 steps were 20,125 in the first 1M steps and 9,074 from 9M to 10M. They rose to 11,263 (11M to 12M), fell to 7,908 (19M to 20M), the lowest of the whole run, while games were near their longest, and ended at 11,871 (24M to 25M), after games had shortened. So in this one run longer games didn't bring the score back. Almost no game got past stage 1, so it doesn't show what would happen if they did.
- **Stage 1 was cleared in 2 of 8,851 training games** after 10M, at steps 21,438,464 and 21,827,584, and in none before.
- **One evaluation worker died.** The first try of the 5-game evaluation at 22M ended with `BrokenProcessPool` at 16:59 ET. The automatic retry gave a complete result. Windows logged no warning or error around that time, so the cause is unknown. The training process and the final evaluation weren't affected.
- **The machine.** The run took 476 minutes in one invocation, against 580 budgeted. TheaterPC's desktop session was open, and nothing recorded whether other programs used the GPU, so the speed is that of a desktop in normal use.
- **Downloads weren't measured.** The plan budgets 100 MB. The run's log gives no figure.
- **Per-game data.** [games.csv](games.csv) has every evaluated game: the 100 random games, the 30 at 10M, the 5-game evaluations and clip games from 11M to 25M, and the final 30. The intervals above and in the Metrics table can be recomputed from it.
- **Outputs.** The checkpoint, snapshots, recordings, clips, evaluations and logs are in `D:\research\checkpoints\first-loop-continue\` on TheaterPC (190 files, each equal to its source by SHA-256).
