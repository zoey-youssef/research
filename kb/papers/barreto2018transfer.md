---
id: barreto2018transfer
title: Transfer in Deep Reinforcement Learning Using Successor Features and Generalised Policy Improvement
authors: [André Barreto, Diana Borsa, John Quan, Tom Schaul, David Silver, Matteo Hessel, Daniel Mankowitz, Augustin Žídek, Rémi Munos]
year: 2018
venue: ICML 2018
url: https://arxiv.org/abs/1901.10964
arxiv: 1901.10964
doi:
pdf_sha256: 378e8ae99c37cea638b36690e56916d99448f8d9c6fcdfadea5d7dafd1d57659
tags: [successor-features, transfer-learning, policy-improvement, deepmind-lab, reward-decomposition]
area: rl-algorithms
area2: cross-domain-transfer
status: read
read: 2026-12-21
---

# Transfer in Deep Reinforcement Learning Using Successor Features and Generalised Policy Improvement

## TL;DR

Extends successor-features transfer to any reward on fixed dynamics and uses 4 base-task rewards as
features. In one first-person 3D room, unseen rewards get good policies at once in many cases, but
not the all-negative ones, and baselines later pass it on some.

## Problem

[[barreto2017successor]] guarantees transfer only for rewards linear in given features φ. The paper
wants guarantees for any reward on the same dynamics, and features that need no design and train
stably with deep networks (Sec. 1, pp. 1-2, Sec. 4.1, p. 5).

## Method

### Setup

- MDPs sharing S, A, p and γ, differing in reward (Eq. 6, p. 3).
- DeepMind Lab: a 13×13 room with objects of 4 types that respawn when picked up, one-minute
  episodes, 84×84 first-person frames, 8 actions repeated 4 frames; a task is 4 numbers, the reward
  per object type (Sec. 5.1, p. 6, App. B.3, p. 14).
- Base tasks 1000, 0100, 0010, 0001; 9 test tasks with positive, negative and mixed rewards
  (Fig. 1, p. 6, App. C, p. 14).

### Architecture and sizes

- DQN's CNN (256 outputs), then an LSTM (256, also fed the last action), then D+1 MLPs with 100 tanh
  units, one for φ̃ and one per base policy's ψ̃, each of size D×|A|; w̃ multiplies them
  (Fig. 2, p. 7, App. B.1, p. 13).

### Objective

- Base phase: regress each base reward r̃_i and learn Q_j^(π_i), every base policy on every base
  reward, using the true rewards as targets; GPI over them picks actions (Alg. 2, p. 6).
- Test: regress w̃ on the observed reward and act by GPI over the stored ψ̃ ("transfer"); or also
  learn a new ψ̃ for the task ("continual") (Alg. 1, p. 5).

### Training and compute

- Q(λ) on a simplified IMPALA, 50 actors per task, trajectories of 20, RMSProp; ε from 0.5 to 0.05
  over 10^6 steps (App. B.2, p. 13).
- About 250 million environment steps (observations, 4 per agent decision, App. B.3, p. 14) shown for
  the base tasks and 100 million per test task, 10
  runs; hardware and wall-clock time: not stated (Fig. 3, p. 8).

### Design choices

- The base rewards themselves as features instead of a learned multi-task φ̃: ψ becomes ordinary
  action values, learned at the same time as φ̃ without φ̃'s errors feeding into them (C3)
  (Sec. 3.2, p. 4, Sec. 4.2, pp. 5-6).
- For "continual", add a Q(λ) loss (weight 1) to the SF loss (weight 0.1) to stabilise the new ψ̃;
  the SF loss still falls (App. B.2, p. 13, Fig. 5, p. 14).
- The base set matters, not only the reward span (C7, C8, C9).

## Assumptions

- A1: All tasks share the state space, action space, dynamics p and discount γ; only the reward differs (Sec. 2.1, p. 2, Eq. 6, p. 3).
- A2: The stored policies' action values on the reference task are approximated to within ε at every state and action (Prop. 1, p. 3).
- A3: The tasks of interest' rewards are close to a linear combination of the features (Sec. 3.2, p. 4).
- A4: D linearly independent base tasks exist whose rewards are observable, one scalar per transition (Sec. 3.2, p. 4, Sec. 4.2, p. 6).
- A5: The agent can act in all base tasks in parallel (Sec. 4.2, p. 6).
- A6: The experiments are one DeepMind Lab room with rewards only from picking up 4 object types (Sec. 5.1, p. 6).

## Claims

- C1: For any task M on the shared dynamics, GPI over optimal policies of tasks M_j, evaluated on a reference task M_i, has ‖Q* − Q^π‖∞ ≤ (2/(1−γ))(‖r − r_i‖∞ + min_j ‖r_i − r_j‖∞ + ε); M need not be linear in φ [A1, A2] (Prop. 1, p. 3, App. A, pp. 11-13).
- C2: With d linearly independent tasks linear in φ, their rewards are a linear transform of φ, so the rewards can serve as features without losing any task φ could represent [A1, A4] (Sec. 3.2, p. 4).
- C3: Learning φ̃ and ψ̃ concurrently can be unstable, which the authors say they observed; with base rewards as φ̃, both can be learned online at once because the value targets use true rewards [A4, A5] (Sec. 4.1, p. 5, Sec. 4.2, pp. 5-6).
- C4: With w̃ fitted by regression only, SF&GPI reaches good policies on several unseen positive and mixed-sign tasks almost at once, far ahead of Q(λ) baselines early and, on some mixed tasks, still ahead at
  100 million steps [A1, A3, A4, A6] (Sec. 5.3, pp. 7-8, Fig. 3, p. 8, Fig. 6, p. 15).
- C5: On the all-negative tasks -1000 and -1-100 transfer alone stays near its starting level, below the learned-from-scratch baseline and the continual variant at 100 million steps; on 1111 and 0111 some baselines end above it (curves, 10 runs) [A1, A6] (Fig. 3, p. 8, Fig. 6, p. 15).
- C6: Learning a specialised policy on top (continual) ends above transfer alone on the mixed and negative tasks, and no better than it on the positive tasks, where it can end lower [A1, A6] (App. C, p. 14, Fig. 7-9, pp. 16-18).
- C7: A linearly dependent base set {1000, 0100, 0011, 1100} hinders transfer on some tasks where the two dependent types' rewards differ, but in general not strongly [A1, A6] (Sec. 5.3, p. 7, Fig. 4, p. 8).
- C8: A base set spanning the same rewards need not give good GPI policies: with the base rewards negated, standing still is optimal in every base task (an argument, not an experiment) [A1, A6] (Sec. 5.3, p. 7).

- C9: A third base set, (1, -0.1, -0.1, -0.1) and its permutations, spans the tasks without containing
  the canonical ones; all three sets transfer satisfactorily in the authors' view, but performance can
  vary significantly by task, with the linearly dependent set well above the canonical one on 1100,
  0111 and 1111 (medians about 48 against 29, 50 against 42, 64 against 48, read off the chart)
  [A1, A6] (App. C, p. 14, Fig. 10, p. 19).

## Implementation notes

- The observation does not determine the state, so the state is the LSTM's summary of observations
  and actions (source: Sec. 5.1-5.2, p. 6).
- Reported scores are of the ε-greedy policy, exploration included (source: App. B.2, p. 13).
- Learning rates tried: at least 0.01 and 0.001 (also 0.005 for two baselines); best final kept
  (source: App. B.2, p. 13).

## Limitations / open questions

- How to choose base tasks whose policies combine well is left open (Sec. 5.3, p. 7).
- Internal tension: Sec. 5.3 says the continual variant beats the other methods in almost all tasks,
  and App. C says it matches transfer on positive tasks; Fig. 6 shows it below some baselines at 100
  million steps on 1111 and 0111, and Fig. 7 below transfer on 1111 (Fig. 6, p. 15, Fig. 7, p. 16).
- The panel Fig. 3d is labelled -11-10, as is Fig. 6d, but its curves differ and match Fig. 8c
  (-1100), so it is presumably -1100 (reader's note, Fig. 3, p. 8, Fig. 6, p. 15, Fig. 8, p. 17).
- The paper gives no table of numbers: every comparison above is read from curves and box plots.
- Reader's reading (not the paper's claims), which results need the same dynamics: C1 does (its
  Lemmas 1 and 2 use one transition function for both tasks, App. A, pp. 11-12), and so does reusing
  stored ψ̃ or Q on a new task. C2 is algebra on reward functions and holds wherever the tasks are
  defined on the same transitions.
- Reader's reading: in the reverse case (one reward, many worlds) rewards-as-features gives a single
  feature, the reward itself, so it splits nothing. A shared split has to come from several reward
  functions observed in every world (several outcome signals) with one w combining them; w and the
  feature regression could then be shared, ψ and the policy could not. The paper tests none of this.

## Related

- extends [[barreto2017successor]]: drops the need for rewards linear in φ and uses rewards as features.
- uses [[espeholt2018impala]]: the distributed actor-learner setup (Sec. 5.2, p. 7).
- uses [[mnih2015human]]: the CNN (App. B.1, p. 13).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
