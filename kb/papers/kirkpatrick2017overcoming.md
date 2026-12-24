---
id: kirkpatrick2017overcoming
title: Overcoming catastrophic forgetting in neural networks
authors: [James Kirkpatrick, Razvan Pascanu, Neil Rabinowitz, Joel Veness, Guillaume Desjardins, Andrei A. Rusu, Kieran Milan, John Quan, Tiago Ramalho, Agnieszka Grabska-Barwinska, Demis Hassabis, Claudia Clopath, Dharshan Kumaran, Raia Hadsell]
year: 2017
venue: PNAS 2017
url: https://arxiv.org/abs/1612.00796
arxiv: 1612.00796
doi: 10.1073/pnas.1611835114
pdf_sha256: 5e181839191ab4582da2b5ff9666f5222e40b8b8d2f1cdf4fa7100b3a58d7a29
tags: [continual-learning, forgetting, ewc, weight-penalty, fisher-information, atari, dqn]
area: rl-algorithms
area2:
status: read
read: 2026-12-23
---

# Overcoming catastrophic forgetting in neural networks

<!-- Read: arXiv v2 (25 Jan 2017), all 13 pages including the appendix. The PNAS version of record
was not read. Page numbers are this PDF's. -->

## TL;DR

Elastic weight consolidation (EWC) adds a per-weight quadratic pull to old-task weights, scaled by
the diagonal Fisher. It keeps permuted-MNIST tasks and lets one Double DQN learn several Atari games
in sequence, though below ten separate DQNs.

## Problem

A network trained on tasks one after another loses the earlier ones, because weights that mattered
for task A are moved to fit task B; interleaving all tasks' data avoids this but needs the data or a
memory that grows with the number of tasks (Sec. 1, pp. 1-2).

## Method

### Setup

- Tasks arrive in sequence; after a task's training no more training on its data (supervised)
  (Sec. 2.1, p. 3).
- Supervised: permuted MNIST, one fixed random pixel permutation per task (Sec. 2.1, p. 3).
- Reinforcement learning: ten Atari games drawn from a pool of 19 that a single DQN plays at human
  level within 50M frames; games come in segments in random order and return several times; all ten
  are scored at intervals without training (Sec. 2.2, pp. 4-5, App. 4.2, p. 11).
- Atari score: per-game human-normalised score clipped at 1 and summed over the ten games (maximum
  10); averaged over 10 sets of games with 4 seeds each (Sec. 2.2, p. 5, App. 4.2, p. 11).

### Architecture and sizes

- MNIST: fully connected ReLU networks; 2 hidden layers of 400 (training curves) or 400-2000 (task
  sweep), 6 layers of 100 (Fisher overlap) (Table 1, p. 10).
- Atari: DQN convnet with 32, 64 and 128 filters and a 1024-unit layer, about 4 times the standard
  DQN's parameters, with per-game biases and gains in every layer; 18 actions for all games
  (App. 4.2, p. 10, p. 11).
- Atari also: a separate replay buffer per inferred task, and a task-recognition model (Forget Me
  Not process over Dirichlet-multinomial pixel models) that picks the task label (Sec. 2.2, p. 5,
  App. 4.2, p. 11).

### Objective

- `L(θ) = L_B(θ) + Σ_i (λ/2) F_i (θ_i − θ*_{A,i})²`, with `F` the diagonal of the Fisher
  information at the old solution and `θ*_A` the old weights; λ sets the weight of the old task
  (Eq. 3, p. 3). Derived as a Laplace approximation of the posterior after task A (Sec. 2,
  pp. 2-3).
- More tasks: one penalty per task, or their sum as one quadratic (Sec. 2, p. 3).
- Atari: Double Q-learning loss plus the penalty, anchored at the weights at the task switch
  (Sec. 2.2, p. 5, App. 4.2, p. 11).

### Training and compute

- MNIST: learning rate 1e-3 with 20 epochs per task (training curves); 100 epochs per task with
  dropout and early stopping and a 50-combination random search (task sweep) (Table 1, p. 10,
  App. 4.1, p. 10).
- Atari: up to 500M frames in total (Fig. 3, p. 6). RMSProp, minibatch 32 every 4 steps
  (App. 4.2, p. 11). The Fisher is recomputed per task from 100 minibatches of its replay buffer;
  λ (the "Fisher multiplier") 400; a game gets a penalty only after 20M frames on it
  (Table 2, p. 12).
- Hardware and wall-clock time: not stated.

### Design choices

- Fisher-weighted penalty rather than the same coefficient on every weight (plain L2) (C1).
- Diagonal Fisher as a cheap importance estimate; its adequacy is probed by perturbing weights
  (C6).
- Penalty only for games with enough experience (20M frames) (Sec. 2.2, p. 5); no ablation.
- Larger network and per-game gains and biases for Atari (App. 4.2, p. 10); no ablation.

## Assumptions

- A1: Training is split into distinct tasks with boundaries (known, or inferred by a task model),
  and an anchor and Fisher estimate are taken for each finished task (Sec. 2, p. 3, Sec. 2.2,
  p. 5).
- A2: A network with enough spare capacity has a solution for the new task close to the old task's
  weights (over-parameterization) (Sec. 2, p. 2).
- A3: The posterior over weights after a task is well enough approximated by a Gaussian with
  diagonal precision given by the Fisher at one point (Sec. 2, p. 3).
- A4: Supervised results: permuted-MNIST tasks, fully connected networks, shared output classes
  (Sec. 2.1, pp. 3-4).
- A5: RL results: value-based (Double DQN) with a replay buffer per task, on Atari games learnt in
  turn that a single DQN can each play at human level, with per-game gains and biases
  (Sec. 2.2, pp. 4-5, App. 4.2, pp. 10-11).

## Claims

- C1: On permuted MNIST trained A, then B, then C, plain SGD loses earlier tasks; a uniform L2
  pull keeps task A much better but stops later tasks being learnt properly; EWC keeps old tasks
  and learns new ones [A1, A2, A3, A4] (Sec. 2.1, Fig. 2, pp. 3-4).
- C2: Average accuracy over all tasks as tasks go from 2 to 10: EWC stays near the single-task
  level (about 0.97 at 10 tasks against about 0.98), while SGD with dropout falls from about 0.97
  to about 0.78 (read from the plot) [A1, A2, A3, A4] (Fig. 2, p. 4).
- C3: With EWC, two similar MNIST tasks use similar weights at every depth, and dissimilar ones use
  separate weights in early layers while still sharing layers near the output (Fisher overlap) [A3,
  A4] (Sec. 2.1, Fig. 2, p. 4).
- C4: Sequential Atari without a penalty never learns more than one game: the summed clipped score
  stays below 1 of 10. With EWC and the inferred task label it learns several games, ending a little
  above 6 at 500M frames (read from the plot) [A1, A2, A3, A5] (Sec. 2.2, p. 5, Fig. 3, p. 6).
- C5: Giving the true task label instead of the inferred one improves EWC's Atari score only
  modestly (about 7 at 500M frames, read from the plot) [A1, A3, A5] (Sec. 2.2, p. 5, Fig. 3,
  p. 6).
- C6: On a single-game DQN, noise shaped by the inverse diagonal Fisher hurts the score much less
  than uniform noise; noise in the Fisher's nullspace, which should have no effect, hurts as much
  as inverse-Fisher noise, so the estimate is over-confident that some weights are unimportant and
  likely under-estimates uncertainty [A3, A5] (Sec. 2.2, Fig. 3, p. 6).
- C7: EWC with DQN does not reach the score of ten separately trained DQNs [A1, A5] (Sec. 2.2,
  p. 6).
- C8: In the per-game curves, EWC ends about level with plain SGD and far below the single-game
  DQN on demon attack and space invaders, on defender only slightly above SGD and far below it, and
  neither learns star gunner while the single-game agent does (read from the plots) [A1, A5]
  (Fig. 4, p. 13).
- C9: EWC's run time is linear in both the number of parameters and the number of training
  examples, unlike methods that invert a parameter-sized matrix [A3] (Sec. 3, p. 7).

## Implementation notes

- The penalty needs, per protected task, the anchor weights and the diagonal Fisher; the paper
  says three values per weight: the weight, its mean and its variance (source: Sec. 3, p. 7)
- How the Fisher is estimated for a Q-network (which output distribution defines the likelihood)
  is not said; the appendix gives only the 100 minibatches (source: Table 2, p. 12)
- A policy network has an action distribution, so the usual Fisher of log π applies directly to
  an actor-critic; the paper does not test it (source: assumption)

## Limitations / open questions

- The point estimate of the posterior's variance is called a significant weakness (Sec. 3, p. 7).
- No ablation of network size, so the paper does not say whether a larger network would reduce
  forgetting; the MNIST width search does not report results by width (App. 4.1, p. 10).
- Only one value-based agent is tested; no policy-gradient agent and no forgetting within a single
  task.
- Internal inconsistencies: the appendix text gives a replay buffer of 5×10^5 and a target update
  every 3×10^4 steps, Table 2 gives 50,000 and 7,500 (App. 4.2, p. 11, Table 2, p. 12); Table 2's
  caption says MNIST for the Atari settings (p. 12); the MNIST table and appendix number the MNIST
  figure as Fig. 3 (p. 10).
- Open question: does a Fisher-weighted pull to an earlier checkpoint keep a skill inside one
  task, where no task boundary says when to anchor?

## Related

- related [[wolczyk2024forgetting]]: uses EWC as one of its retention methods in fine-tuning, inside
  one task, and finds it weaker than cloning or kickstarting on NetHack.
- related [[rusu2016policy]]: the other way to one network for many Atari games, distilling separate
  experts, which needs all the experts' data together.
- related [[teh2017distral]]: keeps multi-task agents close to a shared policy by a KL term instead
  of a penalty on weights.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
