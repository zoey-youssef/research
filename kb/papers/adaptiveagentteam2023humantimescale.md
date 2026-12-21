---
id: adaptiveagentteam2023humantimescale
title: Human-Timescale Adaptation in an Open-Ended Task Space
authors: [Adaptive Agent Team, Jakob Bauer, Kate Baumli, Satinder Baveja, Feryal Behbahani, Avishkar Bhoopchand, Nathalie Bradley-Schmieg, Michael Chang, Natalie Clay, Adrian Collister, Vibhavari Dasagi, Lucy Gonzalez, Karol Gregor, Edward Hughes, Sheleem Kashem, Maria Loks-Thompson, Hannah Openshaw, Jack Parker-Holder, Shreya Pathak, Nicolas Perez-Nieves, Nemanja Rakicevic, Tim Rocktäschel, Yannick Schroecker, Jakub Sygnowski, Karl Tuyls, Sarah York, Alexander Zacherl, Lei Zhang]
year: 2023
venue: ICML 2023 conference
url: https://arxiv.org/abs/2301.07608
arxiv: 2301.07608
doi:
pdf_sha256: 868018d3cd7d91bbfa1b361704385ca2118134bdb23f598caf4d18929264c0ac
tags: [meta-rl, in-context-learning, transformer-xl, auto-curriculum, distillation, scaling, xland]
area: offline-in-context-rl
area2: exploration
status: read
read: 2026-12-21
---

# Human-Timescale Adaptation in an Open-Ended Task Space

<!-- Version read: arXiv v1 (18 Jan 2023), 64 pages; its first page prints "Adaptive Agents Team".
The ICML 2023 version was not read; venue from OpenReview's API (content.venue "ICML 2023"). -->

## TL;DR

AdA: a Transformer-XL agent trained by black-box meta-RL (Muesli) on procedural 3D tasks (XLand 2.0)
with an automatic curriculum and distillation. It improves its last-trial score over a few trials
of an unseen task, over a similar number of trials as humans on 30 probe tasks (human scores affected by lag).

## Problem

RL agents rarely adapt to a new task in a few episodes the way foundation models adapt in
context. Meta-RL had had limited success where reward is sparse and the task space is vast and
diverse (Sec. 1, p. 2). The paper asks whether a large, general, in-context-adaptive model can be
trained with RL alone, in an open-ended simulated world (Sec. 5, p. 21).

## Method

### Setup

- Environment: XLand 2.0, an extension of XLand 1.0 with *production rules* (a condition
  predicate plus spawned objects, some hidden from the player) that give each task its own
  dynamics. Tasks are pre-sampled into a pool; the space is at least 10^40 tasks (Sec. 2.1,
  pp. 3-5, App. A.2, p. 34).
- Black-box meta-RL: an episode is k trials of one task (k in {1..6} in training); the task resets
  at trial boundaries, memory only at episode boundaries; 75-300 steps per trial (Sec. 2.2, p. 5,
  App. D.1, p. 40). The agent gets k as input (Table C.1, p. 39).
- Evaluation: 1000 held-out test tasks from the training distribution, plus 30 single-agent and 28
  multi-agent hand-authored probe tasks, excluded from training by rejection sampling (Sec. 3,
  p. 8). Score = last-trial reward divided by the reward of an AdA agent fine-tuned on that task
  set (the "normaliser"), so scores can exceed 1; aggregates are the 20th percentile or median
  (App. B.1, pp. 34-35).

### Architecture and sizes

- Observation embedding (ResNet for pixels, MLP embedders for goal and rules) feeds a
  Transformer-XL (causal, pre-LayerNorm, gated feed-forward, relative positions), then a Muesli
  LSTM model and MLP policy and value heads; 6 blocks, 300 cached activations per layer = 1800
  effective timesteps; rollout window 80 (Sec. 2.4, Fig. 4, p. 7, App. C.1, p. 38).
- Sizes: 6M to 265M Transformer parameters (41M to 533M total); sizes vary only d_model with 6
  blocks fixed (Table D.9, p. 46). Main single-agent agent 169M TXL / 353M total, multi-agent 265M
  / 533M (Table 1, p. 10).
- A GRU encoder before the Transformer lets memory be sub-sampled 4x for many-shot runs (Sec. 2.4, p. 8).

### Objective

- Muesli: model predicts value, action distribution and reward for I=4 steps ahead; losses on
  reward, value (Retrace targets) and a KL to CMPO action targets, plus an auxiliary
  policy-gradient loss (Eq. 1, Sec. 2.4, p. 6).
- Distillation: KL from the teacher's action probabilities to the student's predicted ones at
  every unroll step, plus L2 regularisation (Eq. 2, Sec. 2.5, p. 8). Used for the first 4B frames.

### Training and compute

- Single-agent: 64 TPUv3, about 5 weeks in total (1 week teacher, 4 weeks AdA), not converged
  (App. D.2, p. 40). Steps: 100B single-agent, 70B multi-agent (Table 1, p. 10).
- Teacher: 23M TXL, same recipe without distillation, 25B steps (Table D.1, p. 40). Multi-agent:
  half single-player, half cooperative two-player tasks, fictitious-self-play co-players
  (App. D.3, pp. 40-41).

### Design choices

- Transformer-XL over RNN: C2 (Fig. 10a, p. 13). PLR and no-op curricula over uniform: C3 (Sec. 2.3,
  pp. 5-6). Scaling model, memory, task pool: C4-C6 (Sec. 3.4-3.5, pp. 14-16). Kickstarting: C7
  (Sec. 3.6, p. 17). More trials plus sub-sampled memory: C8 (Sec. 3.7, p. 18). Prompting: C9.

## Assumptions

- A1: Tasks come from a procedurally generated space of one environment family (XLand 2.0: 3D,
  first-person pixels, fixed shape/colour/predicate vocabulary), and the test tasks are held-out
  games and worlds from the same generator as training (Sec. 2.1, pp. 3-5, Sec. 3, p. 8).
- A2: Each task is repeated over several trials within one episode, with the task reset but the
  agent's memory kept, so past trials are informative about the current one (Sec. 2.2, p. 5).
- A3: Tens of billions of environment steps are available per run (22B to 100B, Table 1, p. 10,
  Table D.13, p. 47), on 64 TPUv3 for the single-agent runs (App. D.2, p. 40).
- A4: Scores are divided by the last-trial reward of an AdA agent fine-tuned on the same task
  set, taken as the achievable maximum per task, so scores can exceed 1 (App. B.1, pp. 34-35).
- A5: Ablation and scaling comparisons use one seed per configuration; seed variation was
  measured for one size only (Sec. 3.2, p. 13, App. F.3, p. 61).
- A6: The scaling, memory, task-pool and many-shot comparisons distil from one fixed 23M-parameter
  teacher for the first 4B frames (Sec. 3.4, p. 15, App. D.6, p. 44, Table D.7, p. 45).
- A7: The RL algorithm is Muesli, a model-based method with Retrace value targets and CMPO
  action targets, not PPO (Sec. 2.4, p. 6, Eq. 1, p. 6).
- A8: The human comparison is on 30 single-agent probe tasks. Each of 100 players did every task at
  one trial count only, the count varying across tasks (about 19.3 samples per (task, count));
  players reported lag (App. B.4, p. 37, Fig. 6, p. 10).
- A9: The 30 hand-authored probe tasks were excluded from training but their Nash-averaged
  adaptation metric was used to select hyperparameters of the best agent, the one in Fig. 6
  (App. B.3, p. 35).

## Claims

- C1: On 1000 held-out test tasks, the single-agent AdA reaches positive zero-shot return on 88%
  of tasks. The 20th-percentile score goes from 0.04 with 1 trial to 0.61 with 13. Over 80% of
  tasks improve with more trials, and zero-shot (k=1) matches a baseline trained only on
  single-trial episodes [A1, A2, A3, A4, A7] (Fig. 5, p. 9, Sec. 3.1, pp. 9-10).
- C2: Median test score with 13 trials is about 0.82 (Transformer-XL), 0.76 (RNN with attention)
  and 0.40 (plain RNN), at 50B steps, matched total size and no teacher; the RNN's score does
  not rise with trials. The paper says adding attention to an RNN recovers most of the
  Transformer's performance. Values are read off the plot, one seed [A1, A2, A3, A4, A5, A7] (Fig. 10a, p. 13, Sec. 3.2, p. 13, Table D.3, p. 41).
- C3: Both curricula beat uniform task sampling by a wide margin: at 13 trials median test score
  about 0.77 (PLR), 0.72 (no-op filtering) and 0.20 (uniform), values read off the plot, one
  seed each. PLR is above no-op mainly at higher trial counts. Both are more sample-efficient in steps and FLOPs; no-op is
  ahead in FLOPs early, PLR later [A1, A2, A3, A4, A5, A7] (Fig. 10b, p. 13, Fig. D.2, p. 44).
- C4: With Transformer size from 6M to 265M (75B steps, no-op curriculum, 25B-task pool, 23M
  teacher), test scores at 8 and 13 trials rise throughout in both median and 20th percentile,
  roughly linear in log-log axes, with a steeper slope at more trials. Read off Fig. 12, it
  does not rise at every trial count: at 1 trial the 20th percentile stays near 0.02-0.06 and is
  lower at 169M and 265M than at 57M-75M, the 1-trial median is flat from 57M (about 0.64), and
  from 169M to 265M the 5-trial score falls in both panels, the 3-trial 20th percentile falls and
  the 2-trial score is flat. The paper says larger models help "especially when given more
  test-time trials". The trend covers about 44x in size and the runs were not trained to
  convergence [A1, A2, A3, A4, A5, A6, A7] (Fig. 12, p. 14, Sec. 3.4, p. 15, Table D.8, p. 45).
- C5: Controlled for total FLOPs (learner and actor), larger is not always better: performance
  falls past a sweet spot around 57M Transformer parameters. Counting only learner FLOPs it still
  rises with size, less steeply [A1, A2, A3, A4, A5, A6, A7] (Fig. E.5, p. 51, App. E.4, p. 52,
  Fig. E.7, p. 52).
- C6: With a 23M Transformer-XL, 25B steps and a 200M-task pool, longer memory (600 to 4200
  effective timesteps) raises scores; the paper says mainly at the lower percentiles, but in raw
  score at 13 trials the median rises more (about 0.24 to 0.89) than the 20th percentile (about
  0.02 to 0.23), read off. For the task pool, 25B tasks beat 200M tasks at the same model size,
  with a larger gap for 75M than for 23M TXL, which the paper reads as large models overfitting a
  small pool. A single-room task pool bottlenecks model scaling even at equal task count, but its
  teacher differed, so the effects aren't separated [A1, A2, A3, A4, A5, A6, A7] (Fig. 13, p. 15,
  Table D.10, p. 46, Fig. 14, p. 16, Table D.11, p. 46, Sec. 3.5, p. 16, Fig. E.4, p. 50,
  App. D.10, p. 46).
- C7: Kickstarting from a 23M teacher for the first 4B frames lets a 265M model beat the 23M one;
  from scratch the 265M model scores far lower than the 23M model (multi-agent test set, 22B
  frames). At equal 23M size and constant combined frame budget, a student distilled from a
  25B-step teacher snapshot beats the teacher on median and especially 20th percentile; repeated
  distillation gives diminishing returns [A1, A2, A3, A4, A5, A7] (Fig. 15, p. 17, Fig. 16, p. 17,
  Sec. 3.6, p. 18, App. E.5, p. 53, Fig. E.9, p. 54).
- C8: The paper states that with k up to 6 the agent does not keep improving past 13 trials
  (its own Fig. 17a baseline does rise, about 0.18 at 13 trials to 0.26 at 48, read off).
  Raising the training maximum to 24 trials and the effective memory 4x (by sub-sampling, 1800
  to 7200 steps) lets the 20th-percentile score keep rising to 48 trials (episodes over 30
  minutes), in a 23M TXL, 200M-task pool, 50B-step setup. More trials in training matters most;
  more memory alone is mixed (above the baseline at 13 trials, about 0.23 vs 0.18, below it at
  48, read off) [A1, A2, A3, A4, A5, A6, A7] (Fig. 17a, p. 19, Sec. 3.7, p. 18, Table D.14, p. 47).
- C9: Prompted with a fine-tuned teacher's first-person demonstration in trial 1, AdA's median
  score on the 30 hand-authored tasks is above the unprompted baseline from trial 2 on but
  below the demonstration's score; prompting helps for short navigation and tasks with at most
  2 rules on the solution path, and often not for 3 or more rules or long navigation. It was not
  trained on such demonstrations [A1, A2, A3, A4, A7] (Fig. 17b, p. 19, Sec. 3.8, pp. 18-19,
  App. F.4, pp. 61-62).
- C10: On the 30 hand-authored tasks, median normalised last-trial score rises with trial count for
  both AdA and human players. In Fig. 6a (read off) AdA's median goes from about 0.26 to 0.72
  over 1 to 8 trials, the human median from about 0 (1 and 2 trials) to about 0.14; the paper
  calls this "comparable" to human players. Players reported lag, so Fig. 6b re-normalises each
  player type by its own maximum, and the curves meeting at 8 trials there is by construction
  (the human band there is about 0.5 to above 1.4). Humans solve a few tasks AdA doesn't
  (Spacer Tool) and vice versa [A1, A2, A3, A4, A7, A8, A9] (Fig. 6, p. 10, Sec. 3.1, p. 10,
  App. B.4, p. 37).
- C11: Multi-agent AdA, on the 216 of 1000 test tasks a single player can solve, scores about the
  same median in cooperative self-play and with a random-action co-player (about 0.8 at 1 trial
  to 0.93-0.95 at 13, read off) but a higher 20th percentile in self-play (about 0.69 vs 0.50 at 5
  or more trials, read off); the random co-player curve takes the better of two evaluations per
  task (first or second player), which favours it. The paper reads this as division of labour
  and says self-play wins "by a large margin", which holds for the 20th percentile only
  [A1, A2, A3, A4, A7] (Fig. 8, p. 12, Sec. 3.1, p. 11).
- C12: Trial-1 scores are the same whether the episode has 1 or 8 trials, so the agent does not
  use the trial-count input to explore more early [A1, A2, A3, A4, A7] (Fig. E.3, App. E.2, p. 49).
- C13: On the probe task Wrong Pair Disappears the paper shows hypothesis-driven exploration: with
  1 or 2 trials AdA tries object combinations and meets a dead end, then refines once the
  solution is found, and the average last-trial reward rises with trials (about 9 at 1 to about
  34 at 8, read off). The evidence shown is example trajectories and one reward curve on one
  task; the paper says the pattern is seen "consistently across many" probe tasks, shown only in
  videos [A1, A2, A3, A4, A7, A9] (Fig. 7, p. 11, Sec. 3.1, p. 11).

## Implementation notes

- PLR: replay probability 0.2, archive 1000 (min 900), N_train 30, staleness 0.2; fitness is the
  last-trial 1-step TD-error, normalised per trial index (source: Table D.5, p. 43, App. D.5, p. 42).
- No-op filtering thresholds eps0..eps6 = 0.01, 1.1, 0.4, 5, 1, 3, 0.01 (source: Table D.4, p. 42).
- The agent trains with a fixed discount gamma != 0 through trial boundaries, learning from all
  trials' rewards, not only the last (source: App. D.1, p. 40; App. E.2, p. 49).
- Minimal hyperparameter tuning, apart from the probe-task selection in A9 (source: App. C.1, p. 38).

## Limitations / open questions

- Stated: results from different sections are not comparable (App. D, pp. 40-47).
- Stated: the task-complexity comparison has different distillation teachers, so complexity and
  distillation are not separated (App. D.10, p. 46); the model-size curves are not exactly linear
  (unconverged training, 23M teacher; Sec. 3.4, p. 15).
- Stated: human demonstrations cannot overcome inherent limitations of AdA's task distribution
  (Sec. 3.8, p. 19); long navigation demonstrations likely don't fit in its memory (App. F.4,
  p. 61).
- Reader: "test" tasks come from the training generator, so generalisation is within one
  procedural family. The hand-authored probes are outside the generator and excluded from
  training, but they were used to select the best agent's hyperparameters (App. B.3, p. 35),
  so they are not an untouched test; no third-party environment is evaluated.
- Reader: the score normaliser is a fine-tuned AdA, not a human or optimal reference, so "human
  timescale" rests on Fig. 6 (30 tasks, each player one trial count per task, about 19 samples
  per task-count pair, lag reported by players), not on the 1000-task scores.
- Reader: the text calls 6M to 265M "3 orders of magnitude" (p. 14) and later "two to three" (p. 15);
  it is about 44x, so the scaling trend covers a narrow range.
- Reader: the main text's "Figure E.5" for repeated distillation is E.9 in the appendix (p. 54), and
  Sec. 3.5's "E.3" for task complexity is E.4 (p. 50).
- Reader: Fig. 15's agents all get 22B frames, but the distilled ones also benefit from a teacher
  trained for 22B frames (Table D.2, p. 41), so that comparison is not at equal total experience;
  only Fig. 16 is.
- Reader: C8's statement that more trials past training stop helping conflicts with the paper's own
  Fig. 17a baseline, which rises from 13 to 48 trials (read off); the text may mean the gain is small.
- Reader: C11's "by a large margin" holds for the 20th percentile only (medians differ by about 0.02).
- Reader: the one-seed gaps in C2 (Transformer-XL vs RNN with attention, about 0.06) and C3 (PLR
  vs no-op, about 0.05) are within about 1.5 of the seed standard deviation (0.04, App. F.3,
  p. 61); the gaps to the plain RNN and to uniform sampling are far larger.
- Reader: ablations use one seed; seed variation was measured only for 76M-total AdA (max standard deviation 0.04
  median, 0.02 20th percentile, 5 seeds) (App. F.3, p. 61).

## Related

- uses [[parisotto2020stabilizing]]: its pre-LayerNorm Transformer-XL for RL is the memory architecture here; the feed-forward gating is from Shazeer 2020 (Sec. 2.4, p. 7, App. C.1, p. 38).
- uses [[jiang2021prioritized]]: PLR, modified here to use last-trial, per-trial-normalised TD-error fitness (Sec. 2.3, p. 6).
- uses [[schmitt2018kickstarting]]: distillation from a teacher for the first 4B frames is kickstarting, iterated as generations (Sec. 2.5, p. 8).
- related [[laskin2023incontext]]: also in-context RL with a Transformer, but distilled offline from RL histories (AD) rather than trained online with meta-RL on a vast task space.
- related [[grigsby2024amago]]: another long-context Transformer in-context RL agent, online and off-policy.
- related [[tuyls2024scaling]]: scaling laws for game agents (model size against compute); compare C4-C5 here.
- related (our setting, untested): the harness's PPO agents (`lib/gthrl`, per-game heads, optional
  LSTM core, policy distillation) are single-task or per-game, trained with a standard PPO loss
  rather than Muesli, on far fewer frames than 25B-100B steps. None of C1-C13 has been tested with
  PPO, a Transformer core or a game-pixel setting; C7's distillation gain (student past teacher)
  is the nearest to our distillation work, and C4-C6 need the scale in A3.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
