---
id: uchendu2023jump
title: "Jump-Start Reinforcement Learning"
authors: [Ikechukwu Uchendu, Ted Xiao, Yao Lu, Banghua Zhu, Mengyuan Yan, Joséphine Simon, Matthew Bennice, Chuyuan Fu, Cong Ma, Jiantao Jiao, Sergey Levine, Karol Hausman]
year: 2023
venue: ICML 2023
url: https://arxiv.org/abs/2204.02372
arxiv: 2204.02372
doi:
pdf_sha256: 7d3760f03dc56c8a55fa8792b55c8d3dcd66905274f3d3d6f1cafda579cf4b06
tags: [guide-policy, roll-in, curriculum, offline-to-online, fine-tuning, sparse-reward]
area: exploration
area2: offline-in-context-rl
status: read
read: 2026-12-09
---

# Jump-Start Reinforcement Learning

## TL;DR

Rolls a prior (guide) policy in for the first h steps of each episode, then lets the RL policy
act, and shrinks h as the RL policy improves. Helps most with little offline data, on D4RL Ant
Maze and grasping from pixels. A bound under guide coverage is polynomial in the horizon.

## Problem

Value-based RL is hard to bootstrap from a prior policy: pre-training only the actor and then
fine-tuning lets the actor's performance decay because the critic is untrained (Sec. 1, p. 1;
Fig. 2, p. 3). The paper wants a method that needs only a prior policy, not prior data, and
works with any RL algorithm (Sec. 1, p. 1; Sec. 2, p. 2).

## Method

### Setup

- Inputs: a fixed guide policy π^g that maps observations to actions (any origin: behavior
  cloning, offline RL, scripted) and is better than random, and a task with horizon H (Sec. 4.1,
  p. 3; Sec. 1, p. 1).
- Output: an exploration policy π^e that is trained online and does not need the guide any more
  (Sec. 4.1, p. 3).
- The environment is only started from its normal initial state: the start-state distribution
  comes from rolling out the guide, with no resets to chosen states (Sec. 2, p. 2).

### Architecture and sizes

- At each curriculum stage with guide-step count h, each episode runs π^g for the first h steps
  and π^e for the remaining H-h; the combined policy's data is used to update π^e with a standard
  TrainPolicy step (Sec. 4.2, Alg. 1, p. 4).
- JSRL-Curriculum: start with H₁ = H (or the guide's solve length) and lower h through the list
  H₁ > H₂ > ... > H_n when EvaluatePolicy of the combined policy reaches β. JSRL-Random: sample
  h uniformly from {H₁..H_n} each episode (Sec. 4.2, p. 4).
- IQL+JSRL (D4RL): the guide is IQL trained offline; TrainPolicy is IQL's online update. QT-Opt+JSRL
  (grasping): the guide is a BC policy; TrainPolicy is QT-Opt's online update (App. A.2, pp. 12-14).
- Warm-start copies actor, critics and value networks from the guide into π^e; cold-start trains π^e
  from scratch (App. A.2.1, pp. 12-13).

### Objective

- The base algorithm's own loss (IQL's or QT-Opt's); JSRL adds no loss term and no divergence to
  the guide, it only changes which policy generates data (Sec. 4.1, p. 3; App. A.2, pp. 12-14).

### Training and compute

- D4RL: offline data of 1k, 10k, 100k or 1m transitions (Ant Maze) and 100, 1k, 10k or 100k
  (Adroit); then 1m online fine-tuning steps (Table 1, p. 6).
- Grasping: 2,000 demonstrations by default, 20 to 20k in the ablation, fine-tuned for up to 100k
  steps; 3 seeds (Sec. 5.2, p. 7; Table 2, p. 8; App. A.2.2, p. 14).
- Compute and wall-clock time are not stated.

### Design choices

- A curriculum of guide-steps from H down to 0, rather than switching at random: more sample
  efficient early (C7).
- Using only a policy as prior: no offline-data requirement and any base RL algorithm (C1, C5).
- H₁ is computed from the guide (its mean episode length), n is the smallest stage count that
  does not get stuck, and β is a moving-average tolerance (C8; App. A.4, p. 21).

## Assumptions

- A1: A guide policy that acts from the environment's observations and does better than a random
  policy is available (Sec. 1, p. 1).
- A2: Rollouts can be started from the normal initial state and the guide and exploration policies
  can be switched at any step of an episode (Sec. 4.1, p. 3, Sec. 2, p. 2).
- A3: Theory: a finite-horizon, time-inhomogeneous MDP with rewards in [0, 1], and a state feature
  map φ on which Q and the policy depend (Sec. 4.3, p. 5, App. A.5.1, p. 25).
- A4: Theory: the guide covers the states the optimal policy visits, the density ratio in feature
  space being at most C (Sec. 4.3, p. 5).
- A5: Theory: the exploration oracle has a bounded contextual-bandit regret (App. A.5.3,
  p. 26); the analysed algorithm updates only the policy at the current guide step
  h+1, whereas the one run in practice updates all policies (Sec. 4.3, p. 5).
- A6: The experiments are simulated tasks with sparse rewards (D4RL Ant Maze and Adroit, and
  simulated grasping with a binary reward); no real robot (Sec. 5, Sec. 6, pp. 5-9).
- A7: The offline pre-training uses the same dataset for the guide and for the baselines; the
  guide is IQL (D4RL) or BC (grasping) trained on it, and the D4RL data is of mixed quality while
  the grasping demonstrations are high quality (Sec. 5.3, p. 7, App. A.2, pp. 12-14).

## Claims

- C1: Naive initialization of fine-tuning with a pre-trained actor fails: with a randomly
  initialized critic the actor's performance decays (Ant Maze, IQL, Fig. 2), and in Ant Maze with
  a SAC actor pre-trained on 100k or 1m offline transitions and a critic warmed up on 100k
  online steps, vanilla SAC falls to zero return after fine-tuning starts while SAC+JSRL stays
  above zero (read from the plots: roughly 40-50 on umaze, about 40 and 15 on medium-diverse and
  large-diverse with 1m transitions; both near zero on the diverse mazes with 100k) [A1, A2, A7]
  (Fig. 2, p. 3, Fig. 7, p. 15, Fig. 8, p. 16).
- C2: For a 0-initialized ε-greedy method there is an MDP (a combination lock) on which finding a
  policy with suboptimality below 0.5 needs a number of samples exponential in the horizon H [A3]
  (Thm. 4.1, Sec. 4.3, p. 5, App. A.5.2, p. 25).
- C3: Under Assumption 4.2 (guide coverage in feature space, constant C) and a bounded-regret
  exploration oracle, the simplified JSRL has suboptimality O(C H^{5/2} S^{1/2} A / T^{1/2}) in the
  tabular case with FALCON+, and O(C H^{7/3} S^{1/3} A^{1/3} / T^{1/3}) with ε-greedy: polynomial in
  H, where the from-scratch ε-greedy bound is exponential [A3, A4, A5] (Thm. 4.3, p. 5, App. A.5.4,
  p. 27).
- C4: With small offline datasets on D4RL Ant Maze, IQL+JSRL-Curriculum (cold start, 20 seeds)
  beats IQL: with 100k transitions umaze 93.7 vs 74.2, umaze-diverse 81.3 vs 29.9, medium-play
  86.7 vs 32.8, medium-diverse 81.5 vs 15.7, large-play 36.3 vs 2.6, large-diverse 34.4 vs 4.1;
  with 10k transitions umaze 71.7 vs 55.5 and umaze-diverse 72.6 vs 33.1, medium mazes 16.7 and
  16.6 vs 0.1 and 0.0, and large mazes 0.1 vs 0.0; with 1k transitions only umaze (15.6 vs 0.2)
  and umaze-diverse (3.1 vs 0.0) are above 1 [A1, A2, A6, A7] (Table 1, p. 6).
- C5: With the full datasets IQL+JSRL is "competitive" with IQL (the paper's word): on Ant Maze with
  1m transitions the curriculum gets 98.1, 88.6, 91.1, 93.1, 62.9 and 68.3 against IQL's 97.6, 53.0,
  92.8, 92.4, 62.4 and 68.3 (umaze, umaze-diverse, medium-play, medium-diverse, large-play,
  large-diverse): ahead on umaze-diverse (88.6 ± 16.3 vs 53.0 ± 30.5), within 2 points on the other
  five. On Adroit with 100k transitions IQL is ahead of the curriculum on door (50.2 vs 28.5), pen
  (65.0 vs 62.6) and relocate (8.6 vs 0.0); JSRL-Random gets 24.3, 60.6 and 4.7 [A1, A2, A6, A7]
  (Table 1, p. 6).
- C6: On simulated vision-based grasping with 20 demonstrations, QT-Opt+JSRL gets 0.91
  (indiscriminate) and 0.54 (instance) against QT-Opt's 0.00 and 0.29, AW-Opt's 0.33 and 0.44, and
  BC's 0.19 and 0.05 (JSRL-Random: 0.89 and 0.53). With 20k demonstrations AW-Opt and BC catch up
  (indiscriminate 0.93 and 0.92 against JSRL's 0.95), so the benefit is largest when data does not
  cover the state-action space; 3 seeds [A1, A2, A6, A7] (Table 2, p. 8, Sec. 5.3, p. 8).
- C7: The authors call JSRL-Random "quite competitive" with JSRL-Curriculum, and the curriculum is
  more sample-efficient early in grasping training; the cells differ though: curriculum is ahead
  at Ant Maze 100k medium-play (86.7 vs 56.2) and 1m large-play (62.9 vs 48.6), Random ahead at
  Adroit door 10k (22.3 vs 4.3). The authors read it as the benefit coming from the guide's
  visited states more than from their order [A1, A2, A6, A7] (Sec. 5.4, p. 8, Table 1, p. 6,
  Fig. 4, p. 7).
- C8: Hyperparameters: H₁ is read off the guide (mean episode length, no search), n is the
  smallest stage count that still solves all stages, and β is a moving average with a tolerance;
  on indiscriminate grasping the moving-average horizon matters little and larger tolerance
  slightly hurts, because stages are left before being mastered [A1, A2] (App. A.4, p. 21, Fig. 12,
  p. 22).
- C9: A guide trained on an easier or different task still helps: an indiscriminate-grasping guide
  (90% indiscriminate, 5% instance success) used on instance grasping is a bit worse than a BC
  instance guide (8.4% success) but far above vanilla QT-Opt; read from the plot, QT-Opt+JSRL
  reaches about 0.53 instance-grasping success with the 8.4% guide (by about 23k steps) and with the
  indiscriminate guide (by about 40k steps), against about 0.01 for vanilla QT-Opt. Guides from
  antmaze-*-play improve IQL fine-tuning on the corresponding diverse mazes for medium and large
  [A1, A2, A6, A7] (Sec. 5.5, p. 8, Fig. 13, p. 23, Fig. 14, p. 24).
- C10: At equal performance, a guide trained online and a guide trained by BC on the demonstrations
  give the same final success on indiscriminate grasping (20 and 2,000 demonstrations); the figure
  shows the online one rising slightly faster with 20 [A1, A2, A6] (Fig. 9, p. 17).

## Implementation notes

- IQL+JSRL uses IQL's default hyperparameters; two replay buffers, offline (all demonstrations) and
  online (FIFO, 100k transitions); minibatches are 75% online and 25% offline (source: App. A.2.1,
  p. 12).
- Table 1 reports cold-start for both IQL+JSRL variants; warm-start did better on dense, high
  quality data and cold-start on poor data (source: App. A.2.1, pp. 12-13).
- Curriculum evaluation: every 10,000 steps with moving average over 5 evaluations (D4RL), every
  1,000 steps and 3 evaluations (grasping); the guide's H₁ is its mean episode length over 100
  episodes for D4RL (source: App. A.2.1, App. A.4, pp. 12, 14, 21).
- For QT-Opt+JSRL the demonstrations are not added to the replay buffer, while the QT-Opt
  baseline's buffer is initialized with them (source: Sec. 5.2, p. 7; App. A.2.2, p. 14).
- Seeds: AWAC and CQL 3, BC 1, IQL and both IQL+JSRL 20 (D4RL); 3 for grasping; vanilla IQL
  differs from its original paper because of 20 seeds against 5 (source: App. A.2.1, p. 12;
  App. A.3, p. 20).
- Stage list: App. A.4 gives h = H₁ - H₁/n, H₁ - 2H₁/n, ..., H₁ - (n-1)H₁/n, 0, while Sec. 4.2
  starts the curriculum at H₁ = H (source: App. A.4, p. 21, Sec. 4.2, p. 4).
- Code: the project page is https://jumpstartrl.github.io; no repository is cited in the paper
  (source: Sec. 1, p. 2, footnote).

## Limitations / open questions

- The policy JSRL finds inherits the biases of the guide or its data; a poor or adversarial guide
  (for instance one that stays still) can make learning slower than random exploration (Sec. 7,
  p. 9).
- With the full datasets JSRL is only competitive with IQL, and behind it on Adroit at 100k (C5)
  (Table 1, p. 6).
- The theory is for a simplified algorithm and a bandit-oracle; the Q-learning version used in
  practice is not analysed (Sec. 4.3, p. 5; App. A.5.3, p. 27).
- Table 11's caption says reward drops as tolerance rises, but its numbers are not monotone (at
  horizon 5: 56.66, 78.8, 47.46 for 0%, 5%, 15%); one seed per cell (Table 11, p. 21).
- Table 2's caption says only QT-Opt+JSRL learns with 20 demonstrations, but JSRL-Random is within
  0.02 of it in the same table (Table 2, p. 8).
- Not compared: any KL- or distillation-based pull towards a teacher, or kickstarting; the paper
  declares distillation out of scope (App. A.1, p. 12). The baselines are offline-to-online methods
  (AWAC, IQL, CQL, BC, QT-Opt, AW-Opt) and naive actor initialization (Sec. 5.1, p. 6; Fig. 2, p.
  3).
- Only simulated tasks; real-robot use is planned (Sec. 6, p. 9).
- Open question: n was picked from "a very small subset of values", not searched (App. A.4,
  p. 21), so how sensitive JSRL is to n is not shown.

## Related

- related [[salimans2018learning]]: also builds a curriculum of start states from a prior; JSRL needs no resets to chosen states (Sec. 2, p. 2).
- related [[schmitt2018kickstarting]]: also uses a teacher policy to speed up a learner, but through a distillation loss; the paper has no such baseline.
- related [[kumar2020conservative]]: CQL is a baseline in Table 1 (Ant Maze and Adroit).
- related [[kumar2022prefer]]: both use a coverage-type condition to bound sample complexity.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
