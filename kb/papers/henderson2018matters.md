---
id: henderson2018matters
title: Deep Reinforcement Learning that Matters
authors: [Peter Henderson, Riashat Islam, Philip Bachman, Joelle Pineau, Doina Precup, David Meger]
year: 2018
venue: AAAI 2018
url: https://arxiv.org/abs/1709.06560
arxiv: 1709.06560
doi:
pdf_sha256: 0fc34bc1fb56746be58c2a4aa3d65b4b6fd7c732886edff368898ea00273e917
tags: [reproducibility, hyperparameters, random-seeds, evaluation, policy-gradient, continuous-control]
area: training-tuning
area2: rl-algorithms
status: read
read: 2026-12-08
---

# Deep Reinforcement Learning that Matters

<!-- Read arXiv v3 (30 Jan 2019), all 26 PDF pages: pp. 1-8 main paper, pp. 9-26 supplement. -->

## TL;DR

On MuJoCo policy-gradient baselines, shows that architecture, reward scale, random seeds,
environment and codebase each change results, sometimes enough to reverse a comparison. Asks for
tuned baselines, many seeds, significance tests and full reporting; names no sufficient seed count.

## Problem

Deep RL results are hard to reproduce, non-determinism and intrinsic variance make reported gains
hard to interpret, and significance metrics and reporting standards are lacking (Abstract, p. 1).
The reported numbers of trials in related work are small or are the best of several: top-5, 3-9,
5 (5), 3, 5, 5, top-2 or top-3 (Table 7, p. 10).

## Method

### Setup

- TRPO, DDPG, PPO and ACKTR on OpenAI Gym MuJoCo tasks; mostly Hopper-v1 and HalfCheetah-v1, plus
  Swimmer-v1 and Walker2d-v1 for the environment comparison (pp. 2, 5).
- Mostly the OpenAI Baselines implementations; other codebases for the codebase comparison (p. 2).
- Five trials per evaluation with the same preset seed set; plots and tables show mean and
  standard error; hyperparameters are varied one at a time from defaults (p. 2).

### Architecture and sizes

- MLP actor and critic. Defaults: DDPG (64, 64, ReLU) for both; TRPO and PPO (64, 64, tanh) policy;
  ACKTR (64, 64, tanh) actor and (64, 64, ELU) critic (p. 2).
- Sizes compared: (64, 64), (100, 50, 25), (400, 300); activations tanh, ReLU, leaky ReLU (ELU for
  ACKTR) for policy and value networks (p. 2, Table 1, Table 2, p. 4).

### Objective

- Each algorithm's own policy-gradient objective, unchanged (p. 2).
- Reward rescaling multiplies the training reward by a scalar σ (p. 3).

### Training and compute

- 2M environment timesteps for the architecture tables; the final score is the average return over
  the last 100 trajectories (Table 1, p. 4).
- Default settings (p. 11): γ 0.995 for all four; GAE λ 0.97 for PPO, TRPO, ACKTR; PPO batch 2048,
  clip 0.2, 10 epochs, step 3e-4, minibatch 64; TRPO batch 5000, max KL 0.01; DDPG actor lr 1e-4,
  critic lr 1e-3, batch 128, reward scale 1.0; ACKTR batch 2500, desired KL 0.002.
- Hardware and wall-clock time: not stated (cloud credits are acknowledged, p. 7).

### Design choices

- Report mean and standard error over all trials rather than the maximum or a top-N subset (p. 6; C3).
- Bootstrap confidence intervals, bootstrap power analysis, 2-sample t-test, Kolmogorov-Smirnov
  test and bootstrap percent differences as ways to judge a gain (pp. 6-7; C9, C10).

## Assumptions

- A1: Continuous-control MuJoCo tasks in OpenAI Gym (p. 2).
- A2: Model-free policy-gradient and actor-critic methods (TRPO, DDPG, PPO, ACKTR) in their public
  implementations of the time (p. 2).
- A3: Policy and value networks are small MLPs on the task's state observations (reader's
  inference, p. 2).
- A4: A fixed budget of about 2M environment samples per run (Table 1, p. 4).
- A5: Each configuration is run with 5 seeds and compared on mean and standard error (p. 2).
- A6: Hyperparameters are changed one at a time with the others at their defaults (p. 2).

## Claims

- C1: Policy network structure and activation can change final performance greatly, and the effect
  is not consistent across algorithms or environments; the authors say ReLU or leaky ReLU usually
  perform best, pooled over algorithms. Not for PPO: tanh is best in 3 of its 4 policy and value
  network cases (ReLU is best for the HalfCheetah policy) [A1, A2, A3, A4, A5, A6]
  (Table 1, Table 2, Fig. 2, pp. 3-4).
- C2: With PPO (Baselines), a (400, 300) policy scores 61 ± 33 on Hopper and -1180 ± 444 on
  HalfCheetah, against 2790 ± 62 and 2201 ± 323 for (64, 64) (mean ± standard error, 5 trials, 2M
  samples); on HalfCheetah (Fig. 2) the large network's updates had on average 33.52 times the KL
  divergence, and the authors say clipping or learning rate may need re-tuning with architecture
  [A1, A2, A3, A4, A5, A6] (Table 1, footnote 4, pp. 3-4).
- C3: Reporting maximum returns is typically inadequate for a fair comparison, and even average
  returns can mislead without the spread across seeds and trials [] (p. 6).
- C4: Reward rescaling can strongly affect DDPG, inconsistently across environments and scales; on
  HalfCheetah-v1 learning fails for σ below 0.01, and layer normalisation changes the effect
  [A1, A2, A3, A5, A6] (Fig. 3, p. 3).
- C5: In DDPG on HalfCheetah and Hopper, very small reward scales hurt a lot and 10 or 1 often work
  well; the authors say the scale should be tuned whenever DDPG is used as a baseline
  [A1, A2, A3, A5, A6] (Fig. 20, Fig. 21, p. 17).
- C6: Ten TRPO runs on HalfCheetah-v1 with one hyperparameter setting, split into two groups of 5
  seeds, give statistically different learning curves (the supplement says the TRPO used was Duan et
  al.'s, p. 18; average 2-sample t-test over the training distribution, t = -9.0916, p = 0.0016), so
  averaging 5 seeds can still mislead [A1, A2, A3, A4] (Fig. 5, p. 5).
- C7: No specific number of trials can be recommended; power analysis may give a general idea, and
  the question is left open [] (p. 5).
- C8: Which algorithm wins depends on the environment: DDPG leads on HalfCheetah and gains little
  on the less stable Hopper, and TRPO leads clearly on Swimmer, where a return of about 130 can be a
  local optimum without real swimming [A1, A2, A3, A4, A5] (Fig. 4, pp. 4-5).
- C9: Bootstrap 95% intervals (10k resamples, pivotal) vary widely between algorithms and tasks;
  TRPO and PPO are the most stable. Examples: HalfCheetah DDPG 5037 (3664, 6574), Hopper TRPO 2965
  (2854, 3076) [A1, A2, A3, A4, A5] (Table 3, p. 4, p. 6).
- C10: In bootstrap power analysis for a uniform 25% lift, unstable settings lean to insignificant
  results (more trials needed), while stable ones (TRPO on Hopper) need no more
  [A1, A2, A3, A4, A5] (p. 6, Table 14, p. 26).
- C11: On Walker2d, ACKTR's slightly higher return than DDPG is not significant: t = 1.03,
  p = 0.334; KS = 0.40, p = 0.697; bootstrapped difference 44.47% (-80.62%, 111.72%)
  [A1, A2, A3, A4, A5] (p. 7, Table 11, p. 25).
- C12: Implementation differences not reported in papers can change results dramatically: TRPO and
  DDPG differ widely between codebases on HalfCheetah-v1 under the authors' defaults, except that
  rllab and the original TRPO code used a 20k batch tuned in separate experiments, and rllab's
  TensorFlow TRPO a linear value function [A1, A2, A3, A4, A5]
  (Fig. 6, pp. 5-6, Fig. 34, Fig. 35, p. 24).
- C13: TRPO average return on Hopper is 2021.34 with rllab and 2965.3 with Baselines, and on
  HalfCheetah 3576.08 and 1045.6 (our columns, 500 iterations; rllab's own paper reports 1183.3 and
  1914.0) [A1, A2, A3] (Table 5, p. 9, Table 6, p. 10).
- C14: For TRPO on HalfCheetah and Hopper, the authors report that batch size 1024 performs best and
  that performance falls as the batch grows to 32768, in both the original and Baselines code
  [A1, A2, A3, A4, A6] (Fig. 22, Fig. 23, p. 18).
- C15: Hyperparameter effects differ across algorithms and environments, so baselines should be
  searched until they at least match their originally reported performance, new baseline
  implementations should match the original codebase, and comparisons need many seeds and
  significance tests [A1, A2] (p. 7).
- C16: The authors call reporting all hyperparameters, implementation details, experimental setup
  and evaluation methods, for baselines and new methods, the most important step to
  reproducibility [] (p. 7).

## Implementation notes

- The tests use the final returns of the 5 trials, sorted, in SciPy's 2-sample t and KS tests and
  the facebookincubator/bootstrapped package (10k bootstraps) (source: p. 24).
- DDPG evaluation was changed to run 10 full trajectories at the end of each epoch (source: p. 11).
- For the TRPO codebase comparison, rllab and the original code use a 20k batch, not the 5000 of
  the default list (source: p. 24).
- Code is linked from the paper as https://git.io/vFHnf; not checked (source: footnote 1, p. 2).

## Limitations / open questions

- Scope is policy-gradient methods in continuous control (p. 2). Nothing is measured on discrete
  actions, pixels, supervised distillation or imitation.
- The paper ranks no hyperparameters by importance and gives no tuning order; it varies a few
  (architecture, activation, reward scale, batch size) one at a time (p. 2).
- The authors say corrected ML significance tests may not transfer to RL, and better metrics need
  work (pp. 6-7).
- Fig. 23's Baselines HalfCheetah panel shows 4096 (with 8192 close), not 1024, highest at 2M steps
  (reader's reading of the plot), against the text behind C14 (p. 18).
- In Table 1 some entries repeat across columns where no shared default explains it: Gu et al.
  DDPG HalfCheetah 1638 ± 624 for both (100, 50, 25) and tanh; Duan et al. TRPO Hopper 1243 ± 55 for
  both (400, 300) and (100, 50, 25); ACKTR HalfCheetah (64, 64) 2691 ± 231 equals the ELU column,
  not the tanh default's 2621 ± 381 (Table 1, p. 4).
- Table 6 gives 1045.6 as both the average and the maximum average return for Baselines (p. 10).
- Open question: how many seeds does a comparison need at our variance? The paper's answer is a
  power analysis on pilot runs, not a number (C7, C10).

## Related

- related [[agarwal2021deep]]: how to report with few runs; stratified bootstrap intervals on
  aggregates across tasks ([[agarwal2021deep#C6]]), where this paper bootstraps single tasks.
- related [[andrychowicz2021matters]]: its C6 finds tanh best and ReLU worst. Not a conflict with C1
  here: it studies PPO only and scores return averaged over training, while C1 pools four algorithms
  on final return, and the PPO rows here mostly favour tanh too. It is also a far larger one-factor
  study of on-policy choices on MuJoCo.
- related [[schulman2017proximal]]: PPO, one of the four baselines studied.
- related [[jaderberg2017population]]: adapts hyperparameters during training instead of searching
  baselines by repeated runs.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
