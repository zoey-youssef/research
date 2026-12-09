---
id: engstrom2020implementation
title: "Implementation Matters in Deep Policy Gradients: A Case Study on PPO and TRPO"
authors: [Logan Engstrom, Andrew Ilyas, Shibani Santurkar, Dimitris Tsipras, Firdaus Janoos, Larry Rudolph, Aleksander Madry]
year: 2020
venue: ICLR 2020
url: https://arxiv.org/abs/2005.12729
arxiv: 2005.12729
doi:
pdf_sha256: 4be9bdaa4684db99ffae745fb038e24f0693c281b28fcb242e00dc4745369874
tags: [ppo, trpo, code-level-optimizations, ablation, trust-region, reproducibility]
area: rl-algorithms
area2:
status: read
read: 2026-12-09
---

# Implementation Matters in Deep Policy Gradients: A Case Study on PPO and TRPO

## TL;DR

Finds nine code-level optimizations in the OpenAI baselines PPO that TRPO lacks, and ablates them
on MuJoCo. Gives TRPO the same optimizations (TRPO+) and PPO none (PPO-M): the optimizations
change returns more than the PPO-vs-TRPO step does, and PPO's clipping does not hold its ratio.

## Problem

PPO is widely believed to beat TRPO because of its ratio-clipping objective (Sec. 1, p. 2).
But the standard PPO implementation also has many optimizations that are not in the PPO paper or
not in TRPO, so a PPO-vs-TRPO comparison confounds them with the algorithm (Sec. 1, p. 1;
Sec. 3, p. 2). Earlier work (Henderson et al.) showed final reward depends on the codebase (Sec. 2,
p. 2).

## Method

### Setup

- Algorithms (Table 1, p. 4): PPO (baselines implementation, all optimizations), PPO-M (PPO step,
  no code-level optimizations, fixed-learning-rate Adam), PPO-NoClip (PPO step with no clipping,
  optimizations found by grid search), TRPO (no optimizations), TRPO+ (TRPO step with PPO's
  optimizations plus a KL schedule).
- Tasks: MuJoCo Walker2d-v2, Hopper-v2, Humanoid-v2 (Table 2, p. 7).
- Every hyperparameter, including each algorithm's code-level optimization settings, comes from a
  grid search per algorithm and task (App. A.1, p. 10).

### Architecture and sizes

- The nine code-level optimizations (Sec. 3, pp. 2-3), as the paper describes them:
  1. value-function clipping: the value loss is max of the squared error and the squared error
     of V clipped to within ε of the previous estimate, ε the same as the policy ratio clip;
  2. reward scaling: divide rewards by the standard deviation of a rolling discounted return,
     without subtracting a mean (Alg. 1, App. A.2, p. 12);
  3. orthogonal initialization with per-layer scaling;
  4. Adam learning-rate annealing;
  5. reward clipping, usually to [-5, 5] or [-10, 10];
  6. observation normalization to mean 0, variance 1;
  7. observation clipping, usually [-10, 10];
  8. tanh activations;
  9. global gradient clipping to ℓ2 norm 0.5.
- Networks: policy and value MLPs of two hidden layers with 64 units each (Tables 4-6, pp. 10-11).

### Objective

- TRPO maximises the importance-weighted advantage under a KL constraint δ (Eq. 1, p. 5); PPO
  maximises the clipped surrogate (Eq. 2-3, p. 5).
- Metrics for how much each choice matters: AAI = max(|PPO - TRPO+|, |PPO-M - TRPO|) and ACLI =
  max(|PPO - PPO-M|, |TRPO+ - TRPO|) (Sec. 5, p. 7).

### Training and compute

- 2048 timesteps per iteration, 10 epochs for PPO variants, at least 80 agents per estimate,
  95% confidence intervals from a 1000-sample bootstrap (Table 2, p. 7; Tables 4-6, pp. 10-11).
- About 500 iterations of 2048 steps, roughly 1M steps (read from Figs. 2-4); hardware and
  wall-clock time are not stated.

### Design choices

- Only the first four optimizations (value clipping, reward scaling, initialization, learning-rate
  annealing) are ablated over all 2^4 configurations, for lack of compute; the other five are not
  separated (C2; Sec. 3, footnote 3, p. 3).
- Controlling for optimizations by giving them to TRPO (TRPO+) and taking them away from PPO
  (PPO-M) so that step method and optimizations are crossed (C4; Sec. 5, p. 7).
- Trust-region behavior measured as the mean KL between successive policies and the maximum
  probability ratio, over state-action pairs from the training step and from held-out
  trajectories (C3; Sec. 4, p. 5-6; App. A.3, p. 13-14).

## Assumptions

- A1: Evaluation is on three MuJoCo continuous-control tasks (Walker2d-v2, Hopper-v2,
  Humanoid-v2), the trust-region analysis on Humanoid-v2 in the main text and on Walker2d-v2 and
  Hopper-v2 in the appendix (Table 2, p. 7, Fig. 2, p. 6).
- A2: Each algorithm's hyperparameters, learning rate and code-level optimization settings are
  grid-searched per task, and the best configuration is the one reported (App. A.1, p. 10).
- A3: The implementation is the OpenAI baselines PPO; its optimizations as listed in Sec. 3 are
  the ones studied, with policy and value MLPs of 64-64 and 2048 steps per iteration (Sec. 3,
  p. 2, Table 4, p. 10).
- A4: Estimates use at least 80 independently trained agents, with 95% bootstrap confidence
  intervals (Table 2, p. 7).
- A5: The full 2^4 ablation covers only four of the nine optimizations (Sec. 3, footnote 3, p. 3).

## Claims

- C1: The standard PPO implementation (OpenAI baselines) has nine code-level optimizations beyond
  the algorithm's description: value-function clipping, reward scaling, orthogonal initialization
  with layer scaling, Adam learning-rate annealing, reward clipping, observation normalization,
  observation clipping, tanh activations and global gradient clipping at norm 0.5; they are not in
  the TRPO baselines [A3] (Sec. 3, pp. 2-3).
- C2: In the 2^4 ablation of value clipping, reward scaling, initialization and learning-rate
  annealing (Humanoid-v2 and Walker2d-v2, PPO, 5 seeds per configuration and a learning-rate grid,
  best learning rate per configuration), reward scaling, Adam annealing and network initialization
  each significantly change the distribution of final rewards and were needed for the highest PPO
  reward in the grid; the caption does not name value clipping among them [A1, A2, A3, A5] (Fig. 1,
  p. 4, Sec. 3, p. 3).
- C3: For agents trained with optimal parameters, all three of TRPO, PPO and PPO-M fail to keep the
  probability ratio within [1-ε, 1+ε] (maximum ratio above 1+ε throughout training on Humanoid-v2)
  and all three keep a small mean KL (TRPO's bound is 0.07 there, and it holds it nearly by
  construction). PPO and PPO-M differ in how KL evolves (PPO-M's rises with iterations, PPO's peaks
  about halfway and falls), though the core algorithm is the same; the authors take this to mean the
  optimization method and code-level optimizations set the trust region, not the clipping alone.
  Held-out state-action pairs and Walker2d-v2 and Hopper-v2 are qualitatively similar [A1, A2, A3]
  (Fig. 2, p. 6, Fig. 3, p. 13, Fig. 4, p. 14, Sec. 4, pp. 5-6).
- C4: Crossing step method with optimizations, mean final reward [95% CI] on Walker2d-v2 /
  Hopper-v2 / Humanoid-v2: PPO 3292 [3157, 3426] / 2513 [2391, 2632] / 806 [785, 827]; PPO-M 2735 /
  2142 / 674; TRPO 2791 / 2043 / 586; TRPO+ 3050 / 2466 / 1030. AAI is 242 / 99 / 224 and ACLI 557 /
  421 / 444, so adding the optimizations changes reward more than switching PPO for TRPO; on
  Hopper-v2 PPO and TRPO gain 17% and 21% from them [A1, A2, A3, A4] (Table 2, p. 7).
- C5: Clipping is not needed for PPO's performance: PPO-NoClip (no clipping, optimizations
  searched) gets 2867 [2701, 3024] / 2371 [2316, 2424] / 831 [798, 869] against PPO-M's 2735 /
  2142 / 674 (better on all three) and PPO's 3292 / 2513 / 806; PPO's interval is above NoClip's
  on Walker2d-v2 but overlaps it on Hopper-v2 and Humanoid-v2. The paper's own PPO is also close to
  OpenAI baselines' PPO (3424 on Walker2d-v2, 2316 on Hopper-v2, none for Humanoid-v2) [A1, A2, A3,
  A4] (Table 3, p. 8, Sec. 5, pp. 7-8).
- C6: The authors conclude that the code-level optimizations matter more than the choice of
  TRPO or PPO, so algorithmic comparisons that do not control for them cannot attribute gains
  [A1, A2, A3, A4] (Sec. 1, p. 2, Sec. 6, p. 8).

## Implementation notes

- Reward scaling: keep a running discounted return R_t = γR_{t-1} + r_t, add it to running
  mean/std statistics, and divide each reward by the std, with no mean subtraction; this
  scaling, not the raw reward, is what the optimizer sees (source: Alg. 1, App. A.2, p. 12).
- Value clipping uses the same ε as the policy ratio clip (source: Sec. 3, p. 3).
- Hyperparameters of the final PPO runs (Walker2d-v2 / Humanoid-v2 / Hopper-v2): policy Adam
  learning rate 4e-4 / 1.5e-4 / 3e-4, value learning rate 3e-4 / 1e-4 / 2.5e-4, ε 0.2, γ 0.99,
  λ 0.95, 10 value and 10 policy epochs, 2048 steps per iteration, reward and state clipping
  [-10, 10], reward normalization by returns (source: Tables 4-6, pp. 10-11).
- TRPO: δ 0.04 / 0.07 / 0.13, Fisher estimation fraction 0.1, 10 conjugate gradient steps, damping
  0.1, 10 backtracking steps (source: Tables 4-6, pp. 10-11).
- PPO-NoClip sets ε = 1e+32 to switch clipping off, with entropy coefficients -0.01 / 0.005 /
  -0.005 and λ 0.85 / 0.85 / 0.925 (source: Tables 4-6, pp. 10-11).
- TRPO+ adds a KL schedule (the analogue of learning-rate annealing), an optimization
  not in PPO (source: Sec. 5, footnote 5, p. 7; App. A.1, p. 10).
- Code: https://github.com/MadryLab/implementation-matters; no commit is cited (source: Sec. 1,
  p. 2).

## Limitations / open questions

- Only four of the nine optimizations get the full ablation; the other five are not separated
  (Sec. 3, footnote 3, p. 3).
- PPO-NoClip can express only a subset of the training setups PPO covers, since PPO leaves ε
  free; further refining of the optimizations could improve PPO (Sec. 5, footnote 6, p. 8).
- Three MuJoCo tasks only, and the main-text trust-region plots are for Humanoid-v2 (Fig. 2, p. 6).
- Inconsistencies in the paper: TRPO's KL bound is 0.07 in the Fig. 2 caption and 0.06 in the
  Fig. 4 caption (pp. 6, 14); Table 2's ACLI for Hopper-v2 is 421, while the table's means give
  max(2513-2142, 2466-2043) = 423; Sec. 3 says gradient clipping is at norm 0.5 but Tables 4-6 list
  PPO's gradient clipping as -1 (pp. 3, 10-11); the Fig. 3 caption says "Humanoid" for Walker2d-v2 and
  Hopper-v2 panels (p. 13).
- Open question: how the optimizations interact in settings other than MuJoCo state-based control
  (pixels, discrete actions, sparse reward), which the paper does not test.
- Open question: each cell's hyperparameters were grid-searched per algorithm and task, so part of
  the gaps may reflect search effort; the paper does not equalise grid sizes.

## Related

- extends [[henderson2018matters]]: builds on its observation that results depend on the codebase, and pins part of it on named code-level optimizations (Sec. 2, p. 2).
- related [[schulman2017proximal]]: the PPO paper credits clipping; here a no-clipping PPO with tuned optimizations matches PPO on two of three tasks (C5), a different setup from the PPO paper's no-clip ablation.
- related [[andrychowicz2021matters]]: a larger study of PPO implementation choices (MuJoCo, state-based), which asks the same question across many more choices.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
