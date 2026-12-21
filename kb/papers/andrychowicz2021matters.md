---
id: andrychowicz2021matters
title: "What Matters In On-Policy Reinforcement Learning? A Large-Scale Empirical Study"
authors: [Marcin Andrychowicz, Anton Raichuk, Piotr Stańczyk, Manu Orsini, Sertan Girgin, Raphael Marinier, Léonard Hussenot, Matthieu Geist, Olivier Pietquin, Marcin Michalski, Sylvain Gelly, Olivier Bachem]
year: 2021
venue: ICLR 2021
url: https://arxiv.org/abs/2006.05990
arxiv: 2006.05990
doi:
pdf_sha256: 2bb27a66690d6f8163680235847bb4ab670f8f455a8f360e701e7bbe4fa6d7fb
tags: [reinforcement-learning, on-policy, ppo, hyperparameters, design-choices, tuning, continuous-control, empirical-study]
area: rl-algorithms
area2: training-tuning
status: read
read: 2026-12-08
---

# What Matters In On-Policy Reinforcement Learning? A Large-Scale Empirical Study

<!-- Read from arXiv v1 (2020-06-10), 48 PDF pages, all read; pp. 9-10 references, pp. 11-48 App. A-K. ICLR 2021 lists it under a new title, "What Matters for On-Policy Deep Actor-Critic Methods? A Large-Scale Study", with the same authors; that version was not read, so its numbers and recommendations may differ. The paper's own choice labels (C1-C68) are not this note's claim ids: they are written as "choice C20" below. -->

## TL;DR

Over 250,000 agents on five state-based MuJoCo tasks test >50 on-policy choices. Advises PPO (clip
0.25), separate networks, a small-std zero-mean initial policy, observation normalisation, GAE
λ = 0.9, several epochs, Adam 3e-4 and γ tuned per task from 0.99; regularisers rarely help.

## Problem

State-of-the-art on-policy implementations make many low- and high-level choices that strongly
affect performance but are seldom discussed, so published descriptions and code differ and it is
hard to tell whether gains come from algorithms or implementations (Sec. 1, p. 1). The paper
implements more than 50 choices in one framework and measures their effect (Sec. 1-2, pp. 1-2).

## Method

### Setup

- "On-policy" loosely: policy iteration alternating data collection with the current policy and
  improvement from it, with possibly several updates on the same data (Sec. 2, p. 2).
- Environments: Hopper-v1, Walker2d-v1, HalfCheetah-v1, Ant-v1, Humanoid-v1 (OpenAI Gym, MuJoCo
  2.0) (Sec. 2, p. 2).
- A unified agent built from the SEED RL code base; with all choices set as in OpenAI Baselines'
  PPO it reaches performance similar to the PPO paper's (Sec. 2, p. 2).

### Architecture and sizes

- MLP policy and value function, shared trunk with two heads or separate networks; widths 16 to
  512 and depths 1 to 8 swept; Gaussian action distribution (App. B.7-B.8, pp. 14-15, App. E,
  p. 23).
- Base configuration (choice: value): num_envs 256, iteration_size 2048, 10 epochs, minibatch 64,
  shuffle transitions, GAE λ 0.95, MSE value loss, value clipping 0.2, PPO ε 0.2, γ 0.99, frame
  skip 1, abandoned episodes not handled, Adam 3e-4 (β1 0.9, ε 1e-7), learning rate decayed to 0,
  no regulariser, shared MLPs, width 64 and depth 2, tanh, orthogonal init (gain 1.41), last
  policy layer scaled by 0.01 and last value layer by 1.0, state-independent std with exponent
  transform, initial std 1.0, minimum std 1e-3, actions clipped, observation normalisation with
  clipping at 10, value-function normalisation, no advantage normalisation, gradient clip 0.5
  (Table 2, p. 17).

### Objective

- Policy losses compared: PG, V-trace, PPO, AWR, V-MPO (without its KL constraint) and RPA, a new
  limit case of AWR and V-MPO (App. B.3, pp. 12-13). PPO here clips the ratio to
  [1/(1 + ε), 1 + ε] rather than [1 − ε, 1 + ε] (footnote 19, p. 12).
- Value loss: MSE or Huber against N-step, GAE(λ) or V-trace targets, optionally with PPO-style
  clipping (App. B.2, pp. 11-12).
- Regularisers: entropy, KL(μ‖π), KL(π‖μ), KL to N(0,1) and decoupled KL, as a fixed penalty or a
  Lagrange-multiplier constraint, one at a time (App. B.6, pp. 13-14).

### Training and compute

- 1M environment steps (Hopper, HalfCheetah, Walker2d) or 2M (Ant, Humanoid), 3 seeds per
  configuration (Sec. 2, p. 3).
- Performance of a seed: mean of the undiscounted return of 100 stochastic-policy episodes,
  evaluated every 100,000 steps, averaged over training (proportional to area under the curve);
  a configuration scores its median seed (Sec. 2, p. 3).
- Per environment, randomly sampled configurations: 2000 (policy losses, normalisation, training
  setup, time, optimizers) or 4000 (networks, advantage estimation, regularisers) (App. D.1,
  p. 18, App. E.1, p. 23, App. F.1, p. 28, App. G.1, p. 31, App. H.1, p. 35, App. I.1, p. 38,
  App. J.1, p. 40, App. K.1, p. 43).
- Hardware and wall-clock time: not stated.

### Design choices

- Choices are grouped by suspected interaction (eight groups) and sampled together; the rest stay
  at the base configuration; the Adam learning rate is swept in every group (Sec. 2-3, p. 3).
- Two analyses per choice value: the 95th percentile of performance among configurations with
  that value, with a binomial confidence interval ("about what random search over 20
  configurations would give"), and the value's share among the top 5% (Sec. 2, p. 3).
- The recommendations are in claims C1-C28 below; each cites its figures.

## Assumptions

- A1: Continuous control on the five Gym MuJoCo tasks Hopper, Walker2d, HalfCheetah, Ant and Humanoid (v1, MuJoCo 2.0) (Sec. 2, p. 2)
- A2: On-policy learning: iterations of data collection with the current policy followed by updates on that data (Sec. 2, p. 2, App. B.1, p. 11)
- A3: Observations are low-dimensional state vectors, not images (reader's inference, App. B.7, p. 14)
- A4: MLP policy and value networks with a Gaussian action distribution over actions bounded in [-1, 1] (App. B.7, p. 14, App. B.8, p. 15)
- A5: Short training, 1M or 2M environment steps, scored by average evaluation return over training (which rewards fast learning), median of 3 seeds (Sec. 2, p. 3)
- A6: Results are the 95th percentile over randomly sampled configurations given a choice's value, or its share of the top 5%, not paired single-variable ablations (Sec. 2, p. 3)
- A7: Choices outside the group under study are fixed at the base configuration of Table 2, close to OpenAI Baselines PPOv2 defaults with 256 parallel environments (Sec. 2, p. 3, Table 2, p. 17)
- A8: The policy is trained with the PPO loss, in every study except the policy-loss one (Table 2, p. 17, App. D.1, p. 18)
- A9: Data come from synchronously stepped parallel environments, each contributing iteration_size / num_envs transitions per iteration; the base configuration has 2048 over 256 environments (App. B.1, p. 11, Table 2, p. 17)
- A10: Policy and value networks are separate (the network-architecture analysis was rerun with separate networks only) (Sec. 3.2, p. 5, App. E.1, p. 23)
- A11: One agent per environment, trained from scratch (reader's inference, Sec. 2, pp. 2-3)
- A12: Episodes have a high step limit, 1000 steps (Sec. 3.6, p. 7)

## Claims

- C1: (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) Policy losses (Fig. 1, Fig. 5; epochs {1,3,10}, five learning rates): PPO does best on 4 of 5 tasks and is among the best on HalfCheetah; even at each loss's best loss hyperparameters it still beats the others on Humanoid and Ant. Recommendation: use the PPO loss [A1, A2, A3, A4, A5, A6, A7, A11] (Sec. 3.1, Fig. 1, p. 4, Fig. 5, p. 19).
- C2: (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) PG and V-trace losses are worse on all five tasks, likely because they cannot handle data that turns off-policy within an iteration (multiple passes or a buffer large relative to the batch); the authors conclude a trust region against the behaviour policy, present in the other losses, is crucial for sample efficiency [A1, A2, A3, A4, A5, A6, A7, A11] (Sec. 3.1, p. 4, Fig. 14, p. 22).
- C3: (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) PPO clip threshold ε {0.1, 0.2, 0.3, 0.5}: 0.2 and 0.3 are reasonably good on all five tasks, 0.1 or 0.5 are better on some. Recommendation: start at 0.25 and try lower and higher values [A1, A2, A3, A4, A5, A6, A7, A8, A11] (Sec. 3.1, p. 4, Fig. 10, p. 20, Fig. 32, p. 28).
- C4: (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) Separate policy and value networks appear to do better than a shared trunk on 4 of 5 tasks. Recommendation: share no layers [A1, A2, A3, A4, A5, A6, A7, A8, A11] (Sec. 3.2, p. 5, Fig. 15, p. 23).
- C5: (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) Widths {16, 32, 64, 128, 256, 512}: the best policy width depends on the task and too narrow or too wide can cost a lot, while a wider value network seems to have no downside; on HalfCheetah the best policy has 16-32 units per layer and the value network 256. Recommendation: wide value MLP, tune the policy width (it may need to be narrower) [A1, A2, A3, A4, A5, A6, A7, A8, A10, A11] (Sec. 3.2, p. 5, Fig. 18, p. 24, Fig. 21, p. 25).
- C6: (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) Depths {1, 2, 4, 8}: two hidden layers work well for both policy and value networks on all five tasks. Activations {ELU, Leaky ReLU, ReLU, Sigmoid, Swish, Tanh}: tanh does best and ReLU worst; use tanh if the networks are not too deep [A1, A2, A3, A4, A5, A6, A7, A8, A10, A11] (Sec. 3.2, pp. 5-6, Fig. 20, Fig. 22, p. 25, Fig. 30, p. 27).
- C7: (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) The initial policy has a surprisingly large effect: it should be centred at zero whatever the observation, with a rather small standard deviation, which significantly speeds training; scaling the last policy layer's initial weights down alone raises Humanoid performance by 66% (scales {0.001, 0.01, 0.1, 1.0}). Recommendation: initialise the last policy layer with 100× smaller weights [A1, A2, A3, A4, A5, A6, A7, A8, A10, A11] (Sec. 1, p. 2, Sec. 3.2, pp. 5-6, Fig. 24, p. 25).
- C8: (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) Initial action standard deviation {0.1, 0.5, 1.0, 2.0}: performance is very sensitive to it; 0.5 is best on all tasks except Hopper, where larger values are better. Recommendation: softplus std with a negative input offset to lower the initial std, tuned if possible [A1, A2, A3, A4, A5, A6, A7, A8, A10, A11] (Sec. 3.2, pp. 5-6, Fig. 2, p. 5).
- C9: (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) Squashing sampled actions with tanh does slightly better overall than clipping them (+30% on HalfCheetah), perhaps mostly because it shrinks initial actions. Recommendation: squash sampled actions to the bounded action space with tanh [A1, A2, A3, A4, A5, A6, A7, A8, A10, A11] (Sec. 3.2, p. 5, Fig. 17, p. 24).
- C10: (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) Matter little: the last value-layer scale, the initialisation scheme apart from He normal and He uniform (which are worse), a state-dependent versus a global std, softplus versus exponent for the std, and the minimum std if not set too large [A1, A2, A3, A4, A5, A6, A7, A8, A10, A11] (Sec. 3.2, p. 5, Fig. 19, p. 24, Fig. 23, p. 25, Fig. 25, Fig. 27, Fig. 29, p. 26).
- C11: (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) Observation normalisation (running mean and std) is crucial for good performance on all tasks except Hopper. Recommendation: always use it [A1, A2, A3, A4, A5, A6, A7, A8, A11] (Sec. 3.3, p. 6, Fig. 33, p. 29).
- C12: (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) Value-function normalisation (value clipping disabled in this study) matters a lot but by task: crucial on HalfCheetah and Humanoid, slight help on Hopper and Ant, significant harm on Walker2d. Recommendation: check whether it helps [A1, A2, A3, A4, A5, A6, A7, A8, A11] (Sec. 3.3, p. 6, Fig. 37, p. 29).
- C13: (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) Per-minibatch advantage normalisation does not affect performance much, there is little evidence that clipping normalised observations helps (though it might be worth using if simulator divergence risks extremely high observations), and gradient clipping (norm thresholds {0.5, 1, 2, 5, none}) gives a small boost with the exact threshold making little difference [A1, A2, A3, A4, A5, A6, A7, A8, A11] (Sec. 3.3, p. 6, Fig. 34, Fig. 35, p. 29, Fig. 38, p. 30).
- C14: (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) Advantage estimators: (iteration size 2048 over 64-256 envs) GAE and V-trace appear better than N-step returns (N in {1, 3, 10, 1,000,000}), with no significant difference between GAE and V-trace [A1, A2, A3, A4, A5, A6, A7, A8, A9, A11] (Sec. 3.4, p. 6, Fig. 40, p. 32, Fig. 44, p. 33).
- C15: (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) (iteration size 2048 over 64-256 envs) GAE or V-trace λ ({0.8, 0.9, 0.95, 0.99}, V-trace also 1.0): 0.9 performs well on all tasks with either; tuning it per task may give modest gains. Recommendation: GAE with λ = 0.9 [A1, A2, A3, A4, A5, A6, A7, A8, A9, A11] (Sec. 3.4, p. 6, Fig. 45, p. 33, Fig. 49, p. 34).
- C16: (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) (iteration size 2048 over 64-256 envs) PPO-style value-loss clipping hurts performance at every threshold tried ({0.001, 0.01, 0.1, 1.0}, against none), and Huber loss does worse than MSE on all five tasks whatever its delta. Recommendation: use neither [A1, A2, A3, A4, A5, A6, A7, A8, A9, A11] (Sec. 3.4, p. 6, Fig. 42, Fig. 43, p. 32, Fig. 48, p. 33).
- C17: (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) Several passes over the collected data ({1, 3, 10} epochs) appear crucial for sample efficiency; recommendation: go over experience multiple times [A1, A2, A3, A4, A5, A6, A7, A8, A9, A11] (Sec. 3.5, p. 7, Fig. 54, p. 36).
- C18: (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) More parallel environments ({64, 128, 256}, iteration size {512, 1024, 2048, 4096}) sharply lower performance on some tasks, likely from shorter experience fragments and earlier bootstrapping, though they usually speed wall-clock training given enough CPU cores [A1, A2, A3, A4, A5, A6, A7, A8, A9, A11] (Sec. 3.5, p. 7, Fig. 55, p. 36).
- C19: (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) Minibatch size {64, 128, 256} does not appear to hurt sample efficiency, so it can be raised for faster iterations, whereas iteration size (transitions per policy iteration, {512 to 4096}) affects performance quite significantly and should be tuned [A1, A2, A3, A4, A5, A6, A7, A8, A9, A11] (Sec. 3.5, p. 7, Fig. 52, p. 35, Fig. 57, p. 36).
- C20: (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) Stale advantages can hurt: recomputing advantages before every pass over the data, with transitions shuffled into minibatches, performs best of the four variants (fixed or shuffled trajectories, shuffled transitions with or without recomputation) and at least partly fixes the problem [A1, A2, A3, A4, A5, A6, A7, A8, A9, A11] (Sec. 3.5, p. 7, Fig. 53, p. 36, Fig. 58, p. 37).
- C21: (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) (iteration size 2048 over 256 envs) Discount γ {0.95, 0.97, 0.99, 0.999}: performance depends heavily on it and 0.99 is reasonable on all five tasks; it is one of the most important hyperparameters. Recommendation: tune per task, starting at 0.99 [A1, A2, A3, A4, A5, A6, A7, A8, A9, A11] (Sec. 3.6, p. 7, Fig. 60, p. 38).
- C22: (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) Frame skip {1, 2, 5}: skipping every other frame (2) helps on 2 of 5 tasks; try it if possible [A1, A2, A3, A4, A5, A6, A7, A8, A11] (Sec. 3.6, p. 7, Fig. 61, p. 39).
- C23: (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) Treating time-limit truncation properly (rather than as a terminal state) does not appear to affect performance, probably because the 1000-step limit is high [A1, A2, A3, A4, A5, A6, A7, A8, A11, A12] (Sec. 3.6, p. 7, Fig. 62, p. 39).
- C24: (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) Adam and RMSProp differ little and neither is consistently better across tasks [A1, A2, A3, A4, A5, A6, A7, A8, A11] (Sec. 3.7, p. 7, Fig. 66, p. 41).
- C25: (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) Learning rate influences performance very strongly; Adam's 3e-4 performs well on all tasks and is called a safe default (optimizer study sweep {3e-5, 1e-4, 3e-4, 1e-3}) [A1, A2, A3, A4, A5, A6, A7, A8, A11] (Sec. 3.7, pp. 7-8, Fig. 69, p. 41).
- C26: (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) Adam works better with momentum β1 = 0.9 than 0; for RMSProp momentum matters less but may help slightly (it makes the step about 10× larger, so the rate must be retuned); centred versus uncentred RMSProp and the ε values {1e-9 to 1e-4} make no difference [A1, A2, A3, A4, A5, A6, A7, A8, A11] (Sec. 3.7, pp. 7-8, footnote 15, Fig. 67, Fig. 68, Fig. 70, p. 41, Fig. 71, Fig. 72, Fig. 74, p. 42).
- C27: (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) Linearly decaying the learning rate to 0 raises performance on 4 of 5 tasks, by very little except on Ant (+15%); it is of secondary importance [A1, A2, A3, A4, A5, A6, A7, A8, A11] (Sec. 3.7, p. 8, Fig. 65, p. 40).
- C28: (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) No policy regulariser (entropy bonus or constraint, KL penalties or constraints) helps significantly except on HalfCheetah, where all constraints, especially entropy, help; there the gain is largely independent of the threshold, suggesting it comes from the initially strong penalty rather than the constraint [A1, A2, A3, A4, A5, A6, A7, A8, A11] (Sec. 3.8, p. 8, Fig. 76, Fig. 77, p. 44, Fig. 83, Fig. 84, p. 46, Fig. 87, Fig. 89, Fig. 90, p. 47, Fig. 91, p. 48).
- C29: (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) The authors conjecture that regularisation matters little here because the PPO loss already enforces a trust region and careful policy initialisation explores enough [A1, A2, A3, A4, A5, A6, A7, A8, A11] (Sec. 3.8, p. 8).

## Implementation notes

- The std is softplus(x + offset) or exp, plus a minimum std; the offset is chosen so the initial std is i_ρ: c = T⁻¹(i_ρ − ε_ρ) (source: App. B.8, p. 15).
- Exponent std is clipped to [-15, 15] with a gradient of 1 everywhere, to avoid NaNs (source: footnote 25, p. 15).
- tanh squashing changes the log-density by the log tanh′ term, which matters only for the entropy regulariser, not for the policy loss or KL terms (source: App. B.8, p. 15).
- Observation and value normalisation keep running mean and std over all data so far, dividing by max(std, 1e-6); the value network predicts normalised targets (source: App. B.9, p. 16).
- Frame skip repeats each action, sums rewards and discounts with γⁿ (source: App. B.4, p. 13).
- Handling a truncated episode sets the last state's advantage to 0 and its value target to the current value estimate (source: App. B.4, p. 13).
- The ratio is clipped to [1/(1+ε), 1+ε] here and to [1−ε, 1+ε] in the PPO paper, so the ε values are not exactly the PPO paper's (source: footnote 19, p. 12, [[schulman2017proximal]]).
- Per-task spread behind the headline values, read from the plots, so approximate (source: Fig. 45, p. 33, Fig. 60, p. 38):
  - λ: the 95th percentile is highest at 0.8 on Humanoid and Ant, and at 0.9 on Walker2d and HalfCheetah; Hopper is flat from 0.9 to 0.95.
  - γ: HalfCheetah is best at 0.95 and worse at 0.99; 0.999 is far worse than 0.99 on Hopper and Ant.
- Learning rate, read from the plot: in the policy-loss study the best swept Adam rate differs by task (about 3e-4 on Humanoid, 3e-3 on Walker2d, 1e-3 on Hopper) and 3e-5 is poor nearly everywhere (source: Fig. 9, p. 20).
- Observation clipping at ±1 is clearly bad on Hopper, Walker2d and HalfCheetah, read from the plot; 2 or more differs little (source: Fig. 38, p. 30).
- Fragment length per environment, by the reader's division: 8 steps at the base configuration (2048 over 256), 8-32 in the advantage study (64-256 envs) and 2-64 in the training-setup study. Advantage estimates bootstrap at the fragment end, so the λ result was measured on very short fragments; the paper does not draw this out for λ (source: assumption from Table 2, p. 17, App. B.1, p. 11, App. G.1, p. 31, App. H.1, p. 35).
- Starting recipe for state-based MuJoCo control at 1-2M steps only, assembled from the recommendations (see C8: Hopper prefers a larger initial std): PPO ε 0.25, separate tanh MLPs, 2 layers, wide value net, last policy layer ×0.01, initial std about 0.5, tanh action squashing, observation normalisation, GAE λ 0.9, MSE, no value clipping, several epochs with advantages recomputed, γ 0.99 then tuned, Adam 3e-4 with β1 0.9; the paper does not test this whole combination as one configuration (source: assumption from Sec. 3.1-3.8, pp. 4-8).

## Limitations / open questions

- Everything is state-based MuJoCo continuous control at 1M-2M steps; nothing is tested on pixels, discrete actions, recurrent or transformer policies, sparse rewards or multi-task training (Sec. 2, pp. 2-3).
- Each group is studied around one base configuration, so interactions across groups are not measured (Sec. 2, p. 3).
- The base configuration differs from several recommendations (value clipping 0.2, λ 0.95, initial std 1.0, exponent std, clipped actions, PPO ε 0.2), so most studies ran with settings the paper advises against (Table 2, p. 17).
- Internal inconsistency: Table 2 lists "Shared" for choice C47 while also giving separate policy and value widths and depths and the paper recommending separate networks; which one the other studies used is unclear (Table 2, p. 17).
- Sec. 3.2 cites Fig. 30 for the minimum std; the figure for it is Fig. 29 (p. 5, p. 26).
- The value-normalisation result differs from Engstrom et al. 2020, which the authors suggest may be because value clipping was disabled here (footnote 11, p. 6).
- Recommendations are mostly stated without effect sizes or significance tests; the figures show confidence intervals on the 95th percentile only (Sec. 2, p. 3).
- The authors note the MuJoCo version can slightly change environment behaviour (footnote 1, p. 2).
- Open question: which of these hold for image-based, discrete-action agents (our setting)? None of the tasks has either.

## Related

- uses [[schulman2017proximal]]: PPO's loss and OpenAI Baselines' PPOv2 defaults are the base configuration; its C1 also finds ε = 0.2 best at 1M steps on MuJoCo.
- uses [[schulman2016generalized]]: GAE is one of the three advantage estimators compared, and the base one; its recommended λ = 0.9 sits at the low end of that paper's [0.9, 0.99], measured with TRPO and much larger batches.
- uses [[espeholt2018impala]]: V-trace, compared both as a policy loss and as an advantage estimator.
- related [[mnih2016asynchronous]]: its C8 argues for an entropy bonus (softmax policies, no ablation reported); here, with Gaussian policies on MuJoCo, no regulariser, entropy included, helped except on HalfCheetah (C28).
- related [[jaderberg2017population]]: tunes learning rate and entropy cost online by population training instead of a one-off random search.

## Experiments

<!-- kb:begin experiments -->
- [2026-12-15-gunbird-gamma](../../experiments/2026-12-15-gunbird-gamma/results.md): C15 inconclusive, C16 inconclusive, C18 inconclusive, C21 inconclusive
<!-- kb:end experiments -->
