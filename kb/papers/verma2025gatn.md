---
id: verma2025gatn
title: "Generalized Adaptive Transfer Network: Enhancing Transfer Learning in Reinforcement Learning Across Domains"
authors: [Abhishek Verma, Nallarasan V, Balaraman Ravindran]
year: 2025
venue: arXiv preprint
url: https://arxiv.org/abs/2507.03026
arxiv: 2507.03026
doi:
pdf_sha256: efce57f1d48f633a448f0ad8a98a7aaae8f55832580136289f4da17dce42c5fb
tags: [transfer, attention, variational-autoencoder, atari, mujoco]
area: cross-domain-transfer
area2:
status: read
read: 2026-12-19
---

# Generalized Adaptive Transfer Network: Enhancing Transfer Learning in Reinforcement Learning Across Domains

## TL;DR

A short (4-page) proposal: a VAE state encoder, a gated attention over source-task solutions and a
base network, noise-perturbation training and a source-task scheduler. Its one table reports higher
reward than A2T, progressive nets and DQN on Pong, Walker2D and a chatbot task.

## Problem

Transfer in RL often assumes source and target share state and action spaces, transferred policies
may break when dynamics or rewards shift, and methods needing heavy retraining or large source
libraries are expensive (Sec. I, p. 1). The paper builds on A2T, which handles negative and
selective transfer within one domain (Sec. I, p. 1).

## Method

### Setup

- N source tasks with solutions K_i (policies or value functions), possibly with different state and
  action spaces, and a target task (Sec. III, p. 2).
- Three pairs: Breakout and Space Invaders to Pong; HalfCheetah to Walker2D; an e-commerce FAQ task
  to travel booking (Sec. IV, p. 2).

### Architecture and sizes

- Target solution: f_adapt over g_rep(s), the source outputs K_i(h_i(s)) and a base network K_B
  learned from scratch on the target; h_i maps s to source i's state space if needed (Eq. 1, p. 2).
- g_rep is a VAE encoder trained on state samples from all tasks (Sec. III-A, p. 2); latent
  dimension 64 (Sec. IV-A, p. 2).
- A gating network gives softmax weights over the N sources and the base network (Eq. 3, p. 2).
- A small scheduler scores source relevance and samples M of the N sources in proportion
  (Sec. III-C, p. 2); M = 2 (Sec. IV-A, p. 2).

### Objective

- VAE: squared reconstruction error plus KL to a Gaussian prior (Eq. 2, p. 2).
- Robustness: squared change of K_T under Gaussian noise (Eq. 4, p. 2).
- f_adapt is also trained with an RL loss, given as an example as a TD error; the base network is
  updated as if its own action was taken; the scheduler maximises reward (Alg. 1, p. 2).

### Training and compute

- Learning rate 0.0005 for g_rep and f_adapt, 0.0025 for K_B; 5 runs per cell (Sec. IV-A, p. 2,
  Table I, p. 3).
- Step counts, network layers, noise scale, loss weights and hardware: not stated.

### Design choices

- VAE latent as the shared representation, credited with the lower generalization gap; no ablation
  (C2) (Sec. IV-B, p. 3).
- Noise-perturbation training, credited with robustness; no ablation (C3) (Sec. IV-B, p. 3).
- Selecting M sources per episode, credited with the lower training time; no ablation (C4)
  (Sec. IV-B, p. 3).

## Assumptions

- A1: Source-task outputs (policies or value functions) are available while learning the target
  (Sec. V-A, p. 3).
- A2: Target states can be mapped into each source task's state space where the two differ
  (Sec. III, p. 2).
- A3: One source action output can be used in the target's action space (reader's inference,
  Eq. 1, p. 2).
- A4: State samples from every task, the sources included, are available to train the VAE
  (Sec. III-A, p. 2).

## Claims

- C1: Final reward (5 runs): Pong GATN 18.5 ± 0.8, A2T 17.2 ± 1.0, PNN 15.8 ± 1.2, DQN from scratch
  14.3 ± 1.5; Walker2D 3200 ± 150, 2800 ± 200, 2600 ± 250, 2200 ± 300; chatbot 85 ± 3, 80 ± 4,
  75 ± 5, 70 ± 6 percent [A1, A2, A3, A4] (Table I, p. 3).
- C2: GATN has the smallest generalization gap (drop on unseen states): Pong 0.3 ± 0.1 vs A2T
  0.5 ± 0.2, Walker2D 200 ± 50 vs 300 ± 80, chatbot 5 ± 1 vs 8 ± 2 percent [A1, A2, A3, A4]
  (Table I, p. 3).
- C3: GATN has the highest normalised performance under perturbations: Pong 0.9 ± 0.1 vs A2T
  0.7 ± 0.2, Walker2D 0.85 ± 0.05 vs 0.75 ± 0.07, chatbot 0.90 ± 0.02 vs 0.85 ± 0.03 [A1, A2, A3, A4]
  (Table I, p. 3).
- C4: Selecting only M source tasks per episode cuts training time by 25% compared with A2T
  [A1, A2, A3, A4] (Sec. IV-B, p. 3).

## Implementation notes

- h_i and the mapping between source and target action sets are not specified (source: Sec. III, p. 2).
- Eq. 4 perturbs the state s, while the text beside it says the latent z is perturbed; an
  implementation has to pick one (source: Sec. III-B, p. 2).
- Network sizes, the noise σ and training length are not given; the robustness perturbations are
  only given as examples (Pong ball-speed changes, chatbot intent shifts), with no magnitudes
  (source: Sec. III-IV, pp. 2-3).

## Limitations / open questions

- The method needs access to source-task outputs (Sec. V-A, p. 3).
- Reader's observation: Pong has two source tasks and M = 2, so the scheduler selects both, and the
  other two pairs name one source each; so how C4's saving arises is unclear (Sec. IV, p. 2).
- Reader's observation: no table or figure gives training time, and no ablation isolates the VAE,
  the noise loss or the scheduler (Sec. IV, pp. 2-3).
- Reader's observation: a DQN baseline is listed for Walker2D, whose actions are continuous, without
  saying how (Sec. IV-A, p. 2).
- Reader's observation: the evidence is one table with no code link; treat its numbers as weak until
  reproduced.

## Related

- related [[parisotto2016actor]]: the multi-task Atari prior work the paper says met negative transfer
  when fine-tuning (Sec. II, p. 2).
- uses [[mnih2015human]]: DQN from scratch is a baseline (Sec. IV-A, p. 2).
- related [[serrano2024crossdomain]]: survey of cross-domain transfer, the problem of differing state and
  action spaces this paper takes up.
- related (our setting, untested): weak. Its Atari test transfers between games, which we care about,
  but the report is too thin to build on; no concrete use seen.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
