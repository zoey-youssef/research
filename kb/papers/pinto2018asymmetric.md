---
id: pinto2018asymmetric
title: Asymmetric Actor Critic for Image-Based Robot Learning
authors: [Lerrel Pinto, Marcin Andrychowicz, Peter Welinder, Wojciech Zaremba, Pieter Abbeel]
year: 2018
venue: RSS 2018
url: https://arxiv.org/abs/1710.06542
arxiv: 1710.06542
doi: 10.15607/rss.2018.xiv.008
pdf_sha256: e807f73e6ef36adf219025a5dd5ec292f54a05032cbb86ba7faba39bb6cbed6a
tags: [asymmetric-actor-critic, privileged-information, sim-to-real, domain-randomization, robotics, ddpg]
area: rl-algorithms
area2: cross-domain-transfer
status: read
read: 2026-12-26
---

# Asymmetric Actor Critic for Image-Based Robot Learning

## TL;DR

Trains a critic on the simulator's full state and an actor on rendered images (DDPG with HER). It
learns faster or better than a symmetric image critic on 3 simulated goal tasks, and with domain
randomisation its policies succeed 5 of 5 times on 3 real Fetch tasks with no real training data.

## Problem

Real robots are slow to train on, so policies are trained in simulation, where the full state is
available though the robot will only see camera images. Training on images alone struggles with
their size and partial observability, and estimating the state from them is often impossible
(Sec. I, p. 1).

## Method

### Setup

- A goal-conditioned MDP with continuous states and actions and sparse reward (+1 within ε of the
  goal); the goal is given to the critic as a state and to the actor as an image (Sec. III,
  pp. 2-3, Fig. 2, p. 3).
- Observations are single images from an external camera, RGB 100×100 for Particle and Reacher,
  RGBD 100×100 for Fetch Pick (Sec. IV-A, p. 3, Sec. V-A, pp. 4-5).
- Simulated tasks (MuJoCo): Particle (state: position and velocity; action: 2D velocity),
  Reacher (joint positions and velocities), Fetch Pick (robot and block positions and
  velocities; 4D action) (Sec. V-A, pp. 4-5).
- Real tasks on a 7-DOF Fetch with a RealSense R200: Pick, Forward Push, Block Move
  (Sec. V-B, p. 5).

### Architecture and sizes

- Critic: fully connected, 3 hidden layers of 512 ReLU units, input state, goal state and action
  (Sec. V-H, p. 7).
- Actor: a CNN of 4 layers with 64 filters of size 2×2, applied to the observation and to the goal
  image, concatenated into 3 hidden layers of 512 ReLU units, tanh output (Sec. V-H, p. 7).

### Objective

- DDPG: the critic minimises the Bellman error on states; the actor maximises the critic's value
  of its action (Sec. III-B, p. 3, Alg. 1, p. 3).
- A penalty on the actor's pre-activations avoids tanh saturation (Sec. V-H, p. 7).
- Optional bottleneck: an L2 loss makes an intermediate actor layer predict the full state
  (Sec. IV-B, p. 4, Sec. V-E, p. 6).

### Training and compute

- Per iteration 16 parallel rollouts, then 40 updates on batches of 128; replay 1e5 transitions;
  target networks by Polyak 0.98; Adam 1e-3; γ = 0.98; horizon 50; state inputs normalised by
  running statistics (Sec. V-H, p. 7).
- Exploration: a uniform random action 20% of the time, otherwise Normal noise of 5% of the action
  range (Sec. V-H, pp. 7-8).
- Curves run to 1.6e4 episodes (Particle, Reacher) and 8e4 (Fetch Pick), 5 seeds
  (Fig. 5, p. 6). Fetch Pick starts half of the training episodes from one recorded grasped state
  (Sec. V-A, p. 5).
- Hardware and wall-clock time: not stated.

### Design choices

- Full state for the critic, images for the actor, against images for both (C1).
- HER for sparse rewards, against plain DDPG (C2).
- Actor-critic with a state critic, against behaviour cloning from a full-state expert (C3).
- State-predicting bottleneck in the actor (C4).
- Randomised textures, lighting, camera pose, focal length and depth noise for transfer
  (Sec. IV-C, p. 4; C6, C7).

## Assumptions

- A1: The full simulator state is available to the critic during training and is not needed at
  test time (Sec. I, p. 1).
- A2: The actor acts on the current image and the goal image with no memory, which suffices for
  the tasks; the paper says so only for Particle, which uses velocity actions so that velocity need not be remembered
  (reader's inference, Sec. V-A, pp. 4-5).
- A3: Off-policy deterministic actor-critic (DDPG) with continuous actions and a replay buffer
  (Sec. IV-A, pp. 3-4).
- A4: Goal-conditioned tasks with sparse reward (Sec. III-C, p. 3).
- A5: A renderable simulator whose visuals can be randomised (Sec. IV-C, p. 4).
- A6: Manipulation and control tasks where the state is positions and velocities of the robot and
  objects, seen by a fixed external camera (Sec. V-A, pp. 4-5).

## Claims

- C1: With asymmetric inputs, DDPG and HER learn faster or better than with image critics over 5
  seeds: image-critic DDPG stays near zero success, image-critic HER starts later on Particle but
  reaches about 1.0 at about the same time, and reaches only about 0.7 with a wide spread on Reacher
  and about 0.4 on Fetch Pick by 8e4 episodes, where asymmetric HER reaches 1.0 [A1, A2, A3, A4, A6]
  (Sec. V-C, p. 5, Fig. 5, p. 6).
- C2: On the harder Fetch Pick, HER is needed even with the asymmetric critic (asymmetric DDPG
  stays at zero); on Particle asymmetric DDPG and HER do about the same
  [A1, A2, A3, A4, A6] (Sec. V-C, p. 5, Fig. 5, p. 6).
- C3: DAgger cloning of a full-state expert learns faster at first but saturates below asymmetric
  HER in all three environments (not counting the expert's own training); the authors suggest the
  expert relies on state the observation lacks [A1, A2, A3, A4, A6] (Sec. V-D, pp. 5-6, Fig. 5, p.
  6).
- C4: A bottleneck layer predicting the full state speeds up and stabilises training, clearly on
  Particle and Reacher and mainly as lower variance on Fetch Pick
  [A1, A2, A3, A4, A6] (Sec. V-E, p. 6, Fig. 6, p. 6).
- C5: On the real robot asymmetric HER with domain randomisation, trained only in simulation,
  succeeds 5 of 5 times on Pick, Forward Push and Block Move; asymmetric DDPG and image-critic HER
  get 0 of 5 on all three, vanilla BC 0, 1 and 0, DAgger 3, 0 and 0
  [A1, A2, A3, A4, A5, A6] (Sec. V-F, p. 6, Table I, p. 7).
- C6: Without any randomisation the policies fail on the real robot (0 of 5 on all three) while
  performing perfectly in simulation [A1, A2, A3, A4, A5, A6] (Sec. V-G, p. 6, Table I, p. 7).
- C7: Removing only viewpoint randomisation gives 0 of 5 on Pick and Forward Push and 4 of 5 on
  Block Move [A1, A2, A3, A4, A5, A6] (Sec. V-G, p. 6, Table I, p. 7).
- C8: A Pick policy trained with one red block still picks it with distractor blocks present
  (shown qualitatively) [A1, A2, A3, A4, A5, A6] (Sec. V-G, pp. 6-7, Fig. 8, p. 7).

## Implementation notes

- The critic's target needs the next action, so the target actor must see the next image; the
  critic update listed in Alg. 1 names only states (source: assumption).
- The coefficients of the pre-activation penalty and the bottleneck loss are not given
  (source: assumption).
- ε for success and reward is not given (source: assumption).
- Real depth images have holes filled by nearest neighbour, and black robot parts are covered or
  recoloured (source: Sec. V-B, p. 5).

## Limitations / open questions

- Real-robot results are 5 trials per cell (Table I, p. 7).
- The text's "much better" for HER on Particle (p. 5) is an early-training gap: image-critic HER
  has caught up by about 6e3 episodes (Fig. 5, p. 6).
- Open question (reader): the state critic is argued by learning speed only; whether a critic on
  state alone is biased when the image does not determine the state is not examined
  ([[baisero2022unbiased#C2]]).
- Open question (reader): no task has a hidden variable that must be inferred over time.
- Open question (reader): C3's Particle curve for DAgger ends near 1.0, so "lower in all three"
  is weakest there (Fig. 5, p. 6).

## Related

- uses [[ross2011reduction]]: DAgger is the imitation baseline (C3).
- uses [[tobin2017domain]]: domain randomisation for the sim-to-real transfer.
- related [[baisero2022unbiased]]: analyses this critic; unbiased when observations and states
  correspond one to one, biased in general ([[baisero2022unbiased#C2]],
  [[baisero2022unbiased#C4]]).
- related [[bohlinger2026forgetmenot]]: asymmetric critic in PPO with a memory, for a task where
  history matters.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
