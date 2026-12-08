---
id: zhang2021invariant
title: Learning Invariant Representations for Reinforcement Learning without Reconstruction
authors: [Amy Zhang, Rowan McAllister, Roberto Calandra, Yarin Gal, Sergey Levine]
year: 2021
venue: ICLR 2021 (arXiv v2 read)
url: https://arxiv.org/abs/2006.10742
arxiv: 2006.10742
doi:
pdf_sha256: 8322d722f58393f703be8cbc7c24de360a028926db6843feb0e2adc3a392b952
tags: [bisimulation, representation-learning, invariance, distractors, sac, visual-rl, dmcontrol, carla, generalization]
area: representation-learning
area2: generalization
status: read
read: 2026-12-08
---

# Learning Invariant Representations for Reinforcement Learning without Reconstruction

## TL;DR

Deep Bisimulation for Control (DBC) trains an encoder so latent L1 distances match an on-policy
bisimulation metric, with no reconstruction. With natural-video backgrounds on DeepMind control and
on CARLA highway driving it learns better than reconstruction and contrastive baselines.

## Problem

Reconstruction and prediction-based representations keep every dynamic element of an image, including
irrelevant ones that can distract RL; contrastive losses have no way to tell what the task needs
(Sec. 1, pp. 1-2, Sec. 2, p. 3).

## Method

### Setup

- MDP with images as stacked frames treated as the state (Block MDP: each observation determines its
  state) (Sec. 3, p. 3, App. B, p. 13).
- DeepMind control, 9 tasks, three settings: default backgrounds; simple distractors (a fixed number of
  coloured circles moving like an ideal gas); natural video from Kinetics as background
  (Sec. 6.1, p. 6, App. C, p. 13).
- CARLA driving: Town04's figure-8 highway, 1,000 steps, 20 other vehicles; five roof cameras giving a
  300 degree, 84×420 image; the other 20 are moving vehicles or barriers; reward = progress along the road − 1e-4·collision impulse − |steer|
  (Sec. 6.4, p. 8).
- Baselines: SLAC, DeepMDP, and DBC's architecture with reconstruction or contrastive predictive coding
  instead of the bisimulation loss; SAC from pixels replaces SLAC on CARLA (Sec. 6, p. 6, p. 9).

### Architecture and sizes

- Encoder: that of Yarats et al., described as almost Tassa et al.'s with two more conv layers (layer
  count not given): 3×3 convs of 32 channels (stride 2 first, then 1), ReLU, a fully connected layer to
  50 dimensions with tanh; shared by actor and critic (App. E, p. 16).
- Latent dynamics model (Gaussian) and reward model: MLPs with two 200-unit hidden layers; the
  reconstruction baseline's decoder has four deconv layers (Fig. 2, p. 4, App. E, p. 16).
- SAC, with the critic's gradient also training the encoder and a Polyak-averaged target encoder
  (Alg. 2, p. 4).

### Objective

- Encoder: (‖z_i − z_j‖₁ − |r_i − r_j| − γ·W₂(P̂(·|z̄_i, a_i), P̂(·|z̄_j, a_j)))², over pairs from a
  batch and its permutation; z̄ is stop-gradient, W₂ has a closed form for Gaussians
  (Eq. 4, p. 4, Alg. 1, p. 4).
- Dynamics: squared error of the predicted next latent (Alg. 1, p. 4). Policy, critics and temperature:
  SAC (Alg. 2, p. 4).
- The three components are updated in turn; a single summed loss was less stable (Sec. 4, p. 5).

### Training and compute

- Replay 1e6, batch 128, γ 0.99, Adam with lr 1e-5 for actor, critic, encoder and decoder, temperature
  lr 1e-4, τ 0.005 for Q and encoder targets, actor and target updates every 2 steps (Table 2, p. 16).
- DeepMind control curves run to about 8.5e5 environment steps, 10 seeds, one standard error shaded;
  CARLA 100k steps, 3 seeds, 12 hours per run on a GTX 1080 (Fig. 3, p. 7, Sec. 6.4, p. 9, Fig. 9, p. 9).
- DeepMind control frame size, stack depth and action repeat: not stated.

### Design choices

- Bisimulation distance in latent space rather than reconstruction (C6, C7).
- L1 in latent space rather than a learned distance network as in Castro 2020 (C11).
- 2-Wasserstein (closed form for Gaussians) in place of the metric's 1-Wasserstein (Sec. 4, p. 4).
- Alternating updates instead of one loss (Sec. 4, p. 5).

## Assumptions

- A1: Each observation (a frame stack) determines the underlying state, so the problem is an MDP; partial
  observability is not addressed (Sec. 3, p. 3, App. B, p. 13, Sec. 7, p. 9).
- A2: The bisimulation metric is over bounded pseudometrics with reward weight 1 − c, transition weight
  c ∈ [0, 1) (Eq. 3, p. 4, Thm. 1, p. 5).
- A3: The policy improves continuously towards the optimal policy (Thm. 1, p. 5).
- A4: The metric's discount satisfies c ≥ γ (Thm. 5, p. 6).
- A5: The encoder's latent distances equal the bisimulation metric (or err by a bounded amount L)
  (Sec. 5, p. 5, Thm. 4, p. 6).
- A6: The state factorises into variables with a one-step causal transition graph (App. A, p. 12).
- A7: The distractors affect the observation but neither reward nor the task-relevant dynamics
  (Sec. 5, p. 6).
- A8: DeepMind control from pixels with the paper's SAC setup and distractor settings
  (Sec. 6.1, p. 6, App. E, p. 16).
- A9: The CARLA highway task and its hand-built reward (Sec. 6.4, p. 8).
- A10: A new task's reward depends causally on a subset of the factors the training reward depends on
  (Sec. 5, p. 6, Sec. 6.2, p. 8).
- A11: The latent dynamics model outputs a Gaussian, which gives the 2-Wasserstein term its closed form
  (Eq. 4, p. 4, Sec. 7, p. 9).

## Claims

- C1: For a continuously improving policy the on-policy bisimulation operator has a least fixed point,
  a π*-bisimulation metric [A2, A3] (Thm. 1, p. 5, App. A, p. 12).
- C2: Aggregating states within ε-neighbourhoods of the metric gives |V*(s) − V*(φ(s))| ≤
  2ε / ((1 − γ)(1 − c)); with encoder learning error L the numerator becomes 2ε + 2L
  [A2, A5] (Thm. 2, p. 5, App. A, p. 12).
- C3: V* is Lipschitz in the metric: |V*(s_i) − V*(s_j)| ≤ d̃(s_i, s_j) / (1 − c) when c ≥ γ
  [A2, A4] (Thm. 5, p. 6).
- C4: A bisimulation representation encodes information about all causal ancestors of the reward
  (partitions matching the causal feature set), so it is robust to interventions on other factors (stated
  for the linear function approximation setting) and serves new rewards that depend on a subset of
  those ancestors [A5, A6, A10] (Thm. 3, p. 5, Thm. 4, p. 6).
- C5: With default backgrounds, SLAC (reconstruction-based) generally performs best, not DBC
  [A8] (Sec. 6.1, p. 6, Fig. 3, p. 7).
- C6: With simple moving-circle distractors DBC's performance stays consistent while other methods
  start to degrade [A7, A8, A11] (Sec. 6.1, p. 6, Fig. 3, p. 7).
- C7: With natural-video backgrounds, on finger spin, cheetah run and walker walk (the tasks the main
  figure shows), DBC attains substantially better results than the reconstruction, contrastive, DeepMDP
  and SLAC baselines (10 seeds); for the other six tasks see the appendix curves under Limitations
  [A7, A8, A11] (Sec. 6.1, pp. 6-7, Fig. 3, p. 7).
- C8: DBC's latent space groups observations with similar robot configurations despite very different
  backgrounds; a VAE's does not (t-SNE) [A7, A8, A11] (Fig. 4, p. 7, App. D, p. 15).
- C9: In one example (one task, 10 seeds), DBC trained on simple distractors and evaluated zero-shot on
  natural video during training ends at about 680 episode reward, against about 640 for DBC trained on
  natural video and about 500 for transferred DeepMDP at the same step, near 8.8e5 (values read from
  the chart); the authors take it that DBC learns to ignore the background whatever it contains
  [A7, A8, A11] (Sec. 6.2, pp. 7-8, Fig. 5, p. 8).
- C10: SAC trained on a frozen DBC encoder from walker walk learns walker stand and walker run faster
  and higher than SAC on observations and than a frozen DeepMDP encoder (simple distractors, 10 seeds)
  [A7, A8, A10, A11] (Sec. 6.2, p. 8, Fig. 5, p. 8).
- C11: On walker walk with natural video, Castro's learned bisimulation distance used as the encoder
  objective can learn control but DBC learns faster [A8, A11] (Sec. 6.3, p. 8, Fig. 6, p. 8).
- C12: On CARLA, DBC's final performance is 46.8% above the next best of SAC, DeepMDP, reconstruction
  and contrastive; reconstruction and contrastive do poorly, SAC surprisingly well (3 seeds)
  [A9, A11] (Sec. 6.4, p. 9, Fig. 9, p. 9).
- C13: CARLA driving after 100k steps, 100 episodes, SAC / DeepMDP / DBC: success (100 m) 12 / 17 /
  24%; distance 123.2 / 106.7 / 179.0 m; crash intensity 4604 / 1958 / 2673; average steer 16.6 / 10.4 /
  7.3%; average brake 1.3 / 4.3 / 1.6% [A9, A11] (Table 1, p. 9).

## Implementation notes

- Pairs for the encoder loss come from one batch and a random permutation of it (source: Alg. 1, p. 4).
- Actor log-std bounds [−5, 2], initial temperature 0.1, temperature Adam β₁ 0.9, decoder weight decay
  1e-7 (source: Table 2, p. 16).
- The reward model appears in the architecture figure but its loss is not given; regress the reward from
  latent and action (source: assumption).
- The Castro comparison uses a distance network with one hidden layer 729 wide and the same policy
  (source: Sec. 6.3, p. 8).
- Code: https://github.com/facebookresearch/deep_bisim4control (source: Sec. 1, p. 2).

## Limitations / open questions

- Not said: whether the natural videos seen at test differ from those in training, or how many are used.
  So C7 shows learning under distraction; only C9 changes the background type between training and test.
- Many tasks are not DBC wins in the appendix curves (reader's reading, final values): with natural
  video DBC ends highest on 5 of 9 (cheetah run, finger spin, hopper stand, walker stand, walker walk);
  DeepMDP is above it on cartpole swingup and reacher easy, reconstruction on hopper hop, and walker run
  is about tied with DeepMDP (Fig. 13, p. 15).
- With simple distractors DBC ends clearly highest only on walker run and walker stand, which tempers
  C6. DeepMDP ends above it on cartpole swingup, cheetah run, walker walk, hopper stand, reacher easy
  and, marginally, finger spin; SLAC also on cheetah run and reacher easy; reconstruction also on cheetah
  run, hopper stand, hopper hop and, marginally, reacher easy (reader's reading of Fig. 12, p. 14).
- The encoder loss (Eq. 4) puts weight 1 on the reward difference and γ on a 2-Wasserstein term, while
  the metric analysed has weights 1 − c and c with 1-Wasserstein (Eq. 3, Eq. 5) (pp. 4-5).
- The Theorem 1 proof is brief and notes that the operator is not monotone as the policy changes
  (App. A, p. 12).
- In the background-transfer plot transferred DeepMDP is still rising, to about 540 near 1e6 steps, where
  the DBC curves have stopped (reader's reading of Fig. 5, p. 8).
- The task in the background-transfer plot is not named (Fig. 5, p. 8). CARLA install instructions are
  said to be in the appendix but are not there (Sec. 6.4, p. 8).
- Future work: planning with the latent model, uncertainty under shift, partial observability, other
  metrics and dynamics distributions (Sec. 7, p. 9).

## Related

- extends [[castro2020scalable]]: learns a representation whose L1 distance is the on-policy metric,
  instead of a distance network over a fixed representation, and follows the improving policy.
- related [[lee2020randomization]]: another route to appearance invariance, by randomising inputs.
- related [[kostrikov2021augmentation]]: image augmentation instead of an auxiliary metric loss for RL
  from pixels.
- related [[srinivas2020curl]]: contrastive representation for RL from pixels; the contrastive baseline
  here is predictive coding, not CURL.
- related [[raileanu2021automatic]]: also tests DeepMind control with natural video backgrounds.
- related [[hansen2021stabilizing]]: measures zero-shot transfer to video backgrounds with
  augmentation instead of a metric loss.
- related [[kirk2023survey]]: survey of zero-shot generalisation in RL.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
