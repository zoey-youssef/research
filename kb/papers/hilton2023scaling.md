---
id: hilton2023scaling
title: "Scaling laws for single-agent reinforcement learning"
authors: [Jacob Hilton, Jie Tang, John Schulman]
year: 2023
venue: arXiv preprint
url: https://arxiv.org/abs/2301.13442
arxiv: 2301.13442
doi:
pdf_sha256: d076689138cd6a33c259e665a31e46252ad26802b1bc5406b25077d2bf54e654
tags: [scaling-laws, model-size, ppo, ppg, procgen, dota, sample-efficiency, horizon]
area: training-tuning
area2: rl-algorithms
status: read
read: 2026-12-23
---

# Scaling laws for single-agent reinforcement learning

## TL;DR

In PPO/PPG on Procgen, Dota 2 1v1 and toy MNIST, a compute-based "intrinsic performance" follows a
power law in model size and steps, so each compute budget has an optimal size. On StarPilot, the one
game shown, larger models reach higher returns at equal steps. Forgetting isn't studied.

## Problem

Scaling laws for generative models use cross-entropy loss, which varies smoothly. Mean episode return
need not, so it was unclear how RL performance depends on model size and data (Sec. 1, p. 1).

## Method

### Setup

- Procgen CoinRun, StarPilot and FruitBot (easy and hard), a 1v1 version of Dota 2, and an RL task on
  MNIST (reward 1 for the right label, independent timesteps) whose horizon is set by γ with λ = 1
  (Sec. 3, pp. 5-6).

### Architecture and sizes

- Procgen: the IMPALA CNN, separate policy and value networks; width scaled from 1/64 to 8 times the
  default parameters, or 1 to 64 residual blocks per stack at a quarter of the width (Sec. 3.1, p. 5,
  App. D, p. 27). The fitted range of width-scaled Procgen is about 19,000 to 5 million counted
  parameters (App. E.1, p. 28). Dota: an LSTM of size 8 to 4,096 (Sec. 3.2, p. 6).

### Objective

- PPG-EWMA with a fixed KL penalty (Procgen), PPO (Dota, on-policy with no data reuse), PPO-EWMA
  (MNIST), with Adam (Sec. 3, pp. 5-6).
- Intrinsic performance I of a policy: the least compute any model of the family needs to reach its
  mean return. Fitted law: I^-β = (N_c/N)^αN + (E_c/E)^αE for N parameters and E interactions
  (Sec. 2.1, p. 3, Sec. 2.2, Eq. 1, p. 4).

### Training and compute

- Procgen 200M interactions (PPG with 1024 environments, 256 steps); Dota 13.6 to 82.6 billion on 8
  GPU workers; MNIST 2^25 (Sec. 3, pp. 5-6, Table 1-3, pp. 21-22).
- 3 seeds for Procgen, 1 for Dota, 20 for MNIST with the middle 16 averaged (Fig. 13-16, pp. 24-26).

### Design choices

- Adam step size proportional to 1/√width when scaling width (C7); Dota tuned per size (Sec. 3.4, p. 6).
- A batch-size schedule B = max(B_min, E^0.84 / 80) for Procgen and MNIST (App. B.1, p. 22).
- Early training is left out of the fit: the first 3M interactions for Procgen, 2 billion for Dota
  (App. A, p. 20).

## Assumptions

- A1: The learner is on-policy actor-critic (PPO or PPG) with tuned learning rates, the step size
  scaled with model size (Sec. 3, pp. 5-6, Sec. 3.4, p. 6).
- A2: The models are one family scaled uniformly, width or depth only (Sec. 2.1, p. 3, Sec. 3, p. 5,
  Sec. 5.3, p. 15).
- A3: Training is from scratch on a fixed environment distribution (reader's inference, Sec. 5.1,
  p. 14).
- A4: The first part of training is excluded; the laws describe the rest (Sec. 4.3, pp. 10-11).
- A5: The horizon analysis assumes independent timesteps and GAE with λ = 1 (Prop. 1, p. 9).

## Claims

- C1: Intrinsic performance follows the power law in parameters and interactions across the
  environments and model sizes tried, after an initial transient [A1, A2, A3, A4] (Sec. 4, p. 7,
  Eq. 1, p. 4).
- C2: So the model size that is most compute-efficient grows as a power of the compute budget, with an
  exponent of about 0.40 to 0.65 on Procgen, 0.66 to 0.80 on MNIST and 0.76 on Dota; the authors call
  the values uncertain [A1, A2, A3, A4] (Sec. 2.3, p. 4, Sec. 4.1, p. 8, Sec. 5.3, p. 15).
- C3: For a given compute budget the optimal size in RL is consistently smaller than for generative
  modelling, in some cases by orders of magnitude, except on the MNIST task: at 1e-4 PF-days the
  StarPilot, CoinRun and FruitBot optima are near 1e5 parameters against about 1e7 for the Hoffmann
  language fit (read from the plot) [A1, A2, A3, A4] (Sec. 4.1, pp. 8-9, Fig. 4).
- C4: On StarPilot hard with width scaling, return after 200M interactions rises with every size, from
  about 7 at 10^4.3 parameters to about 33 at 10^7, with diminishing steps at the top (read from the
  plot, mean of 3 seeds) [A1, A2, A3] (Fig. 11, p. 14).
- C5: The fitted infinite-width StarPilot agent would reach the largest model's final return in about
  half the interactions (an extrapolation) [A1, A2, A3, A4] (Sec. 5.1, p. 14).
- C6: With independent timesteps and GAE with λ = 1, the policy-gradient covariance is approximately
  affine in the horizon h = (1+γ)/(1-γ), so the interactions needed to reach a level should be affine
  in h; on MNIST they are, less well at short horizons and large models [A1, A5] (Sec. 4.2, pp. 9-10,
  Prop. 1, p. 9, Fig. 5).
- C7: Keeping Adam's step size proportional to the initialisation scale (1/√width) is a good heuristic
  across model sizes [A1, A2] (Sec. 3.4, p. 6).
- C8: Depth scaling also follows the law, with more noise, and matches width scaling better when size
  is counted as FLOPs per forward pass than as parameters [A1, A2, A3, A4] (Sec. 4.4, pp. 11-12,
  Fig. 8).
- C9: CoinRun's fail-to-success ratio (10-R)/R and Dota's TrueSkill (exponentiated) also follow the law
  roughly, the latter less well at high skill [A1, A2, A3, A4] (Sec. 4.5, pp. 12-13).
- C10: The fitted exponents change over the course of training; on MNIST the interaction exponent is
  much lower in early and middle periods [A1, A2, A3] (Sec. 4.3, pp. 10-11, Fig. 6).
- C11: On StarPilot hard, the interactions needed for a mean return of 20 fall from about 170M at
  10^5.2 parameters to 80M at 10^5.5 and 22M at 10^7; the three smallest sizes don't reach it in 200M
  (read from the plot; one game, 3 seeds) [A1, A2, A3] (Fig. 11, p. 14).
- C12: Counting the environment's cost too, a model much cheaper to run than the environment is
  efficient only when compute is very small; the authors say it is usually inefficient, "at least when
  training from scratch" [A1, A2, A3, A4] (Sec. 5.2, pp. 14-15).
- C13: Varying the horizon length mostly changes the coefficient of the optimal-size law, not its
  exponent (on MNIST) [A1, A2, A5] (Abstract, p. 1, Sec. 4.2, pp. 9-10, Fig. 4).

## Implementation notes

- Fitted StarPilot hard, width: N = 1.668e7 × C^0.5404 for 19,408 ≤ N ≤ 1,242,112, C in PF-days
  (source: App. E.1, p. 28).
- Parameter counts leave out the first convolution (Procgen width) or the final dense layer (depth)
  and count both policy and value networks for FLOPs (source: App. D, p. 27). Don't compare N with a
  model's total parameter count without redoing the count (source: assumption).
- Fitting code and data: a Colab notebook linked in App. A, not opened (source: App. A, p. 19).

## Limitations / open questions

- Stated: no separate run and learning-rate schedule per budget, some models under-trained, width and
  depth scaled separately, noisy curves; precise fitted constants shouldn't be trusted (Sec. 5.3,
  p. 15).
- Stated: the horizon result assumes independent timesteps, "which does not hold in most environments"
  (p. 10, p. 16).
- Nothing about losing a learned skill, forgetting or plasticity: the measure is the mean return
  curve (reader's observation).
- The law has no way to tell from one run that its network is too small; it needs several sizes
  (reader's observation).

## Related

- related [[cobbe2020procedural]]: the Procgen benchmark; its C6 and C7 measure PPO with IMPALA at
  widths ×1, ×2, ×4 on hard mode, where wider is more sample-efficient and ends higher (mean normalised
  score 0.75, 0.81, 0.85 over all games), which supports C4 beyond one game.
- related [[green2019distillation]]: its C3 has higher-capacity PPO policies scoring higher and sooner.
- related [[espeholt2018impala]]: the CNN whose width and depth are scaled.
- related [[schulman2017proximal]]: PPO, the base of the learners.
- related [[tuyls2024scaling]]: compute-optimal model size in NetHack, there for imitation learning and
  RL.
- related [[adaptiveagentteam2023humantimescale]]: its C5 has RL returns falling past a best size at
  fixed compute.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
