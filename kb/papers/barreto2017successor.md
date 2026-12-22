---
id: barreto2017successor
title: Successor Features for Transfer in Reinforcement Learning
authors: [André Barreto, Will Dabney, Rémi Munos, Jonathan J. Hunt, Tom Schaul, Hado van Hasselt, David Silver]
year: 2017
venue: NIPS 2017
url: https://arxiv.org/abs/1606.05312
arxiv: 1606.05312
doi:
pdf_sha256: 793bea952c874d548530ea8f140e3d42cbda308526f67dd3ec6127e67ae56a8e
tags: [successor-features, transfer-learning, reward-decomposition, policy-improvement, value-functions]
area: rl-algorithms
area2: cross-domain-transfer
status: read
read: 2026-12-21
---

# Successor Features for Transfer in Reinforcement Learning

## TL;DR

For tasks with the same dynamics and rewards φ·w: successor features give an old policy's value in a
new task from its w, and greedy action over all old policies has a lower bound. Shown on a four-room
navigation task and a simulated 2-joint arm; bounds assume exact-to-ε values.

## Problem

Transfer between tasks that differ only in the reward function, on one environment (Sec. 1, p. 1,
Sec. 2, p. 3). The paper wants transfer not tied to a fixed task hierarchy and built into the RL loop
(Sec. 1, p. 2).

## Method

### Setup

- A task is an instantiation of R(s, a, s') for a fixed MDP (S, A, p, γ); the reward is assumed to be
  r(s,a,s') = φ(s,a,s')·w with φ shared by all tasks and w per task (Eq. 2, Eq. 5, pp. 3-4). The
  paper notes this is not restrictive if φ is chosen freely, e.g. φ_i = r (Sec. 3, p. 3).
- Four-room domain: 2D continuous position, four actions with Gaussian step noise, 12 objects in 3
  classes, a goal worth 1; class rewards drawn from [-1,1]^3 and changed every 20 000 transitions, 250
  tasks, γ = 0.95 (Sec. 5, p. 7, App. B.1.1, pp. 15-16).
- Reacher: MuJoCo 2-joint arm, 4-dimensional state, 9 discretised torque actions, reward minus the
  distance to a target (1 − δ is what was used), 12 targets, train on 4, γ = 0.9 (App. B.2.1, p. 20,
  footnote 3, p. 21).

### Architecture and sizes

- ψ^π(s,a) = E^π[Σ γ^(i−t) φ_(i+1) | S_t = s, A_t = a], so Q^π(s,a) = ψ^π(s,a)·w (Eq. 3, p. 3).
- Generalised policy improvement (GPI): π(s) ∈ argmax_a max_i Q̃^(π_i)(s,a) over n policies (Eq. 7, p. 5).
- SFQL (four rooms): linear in features φ(s) (100 Gaussian radial basis functions on position, an
  object inventory, a constant); one new ψ per task, all kept (App. B.1.2, p. 16, Alg. 3, p. 19).
- SFDQN (reacher): one MLP per training task, two layers of 256 tanh units, output 9×12
  (App. B.2.2, pp. 20-21).

### Objective

- w by regression of r on φ(s,a,s') (Eq. 16, p. 17).
- ψ by TD on the Bellman equation where φ plays the role of the reward (Eq. 4, p. 3, Eq. 17, p. 17);
  a target network for SFDQN (App. B.2.2, p. 21).
- Learned φ̃ (SFQL-h): sigmoid features fitted on the first 20 tasks' data with one output weight
  vector per task (Eq. 18, pp. 18-19).

### Training and compute

- Four rooms: 250 tasks × 20 000 transitions, 30 runs; reacher: 200 000 transitions on each of 4
  tasks, 30 runs; hardware and wall-clock time: not stated (Fig. 2, p. 7, Fig. 3, p. 8, App. B.2.3, p. 21).
- Hyperparameters picked per algorithm by average return over all tasks, from 3 (QL), 9 (SFQL) and 27
  (PRQL) configurations (App. B.1.3, p. 20).

### Design choices

- SFs rather than relearning each old policy's value: a new task needs only w, a supervised problem
  (Sec. 4.2, p. 5).
- GPI over stored policies, not only the carried-over ψ: ablation, four rooms (C6).
- Keep refining the old ψ that wins the max, off-policy, to stop an overestimate from dominating
  (App. B.1.2, p. 17).
- Store a new ψ only when the new w̃ is far from stored ones, or replace the closest: suggested from
  the bound, not tested (Sec. 4.2, p. 6).

## Assumptions

- A1: All tasks share the state space, action space, dynamics p and discount γ; only the reward differs (Sec. 4, Eq. 5, p. 4).
- A2: Every task's expected one-step reward is φ(s,a,s')·w with the same features φ (Sec. 3, Eq. 2, p. 3).
- A3: The stored policies' action values on the task being solved are approximated to within ε at every state and action (Thm. 1, p. 5, Thm. 2, p. 6).
- A4: The stored policies are optimal policies of tasks in the same family (Thm. 2, p. 6).
- A5: φ is given to the agent, or can be recovered from what it observes (four rooms: position and an object detector) (App. B.1.2, p. 16, App. C.1, p. 22).
- A6: The agent is told when the task changes, and keeps one ψ per task without limit (App. B.1.2, p. 16).
- A7: The experiments' tasks are a small continuous navigation problem and a 2-joint arm with low-dimensional state and discrete actions (App. B.1.1, p. 15, App. B.2.1, p. 20).
- A8: In the reacher the task's w is given to the agent as a one-hot vector, and φ has one feature per
  target, the test targets included (Sec. 5, p. 8, App. B.2.2, p. 21).

## Claims

- C1: With rewards φ·w, any policy's action value on any such task is ψ^π·w, where ψ^π is the expected discounted sum of φ under that policy, and ψ^π obeys a Bellman equation with φ as reward, so RL methods can learn it [A1, A2] (Sec. 3, Eq. 3, Eq. 4, p. 3).
- C2: For n policies with value estimates within ε, the policy greedy in the max over the estimates satisfies Q^π ≥ max_i Q^(π_i) − 2ε/(1−γ) everywhere; all values are of one MDP [A3] (Thm. 1, p. 5, App. A, pp. 12-13).
- C3: Acting by GPI over optimal policies of other tasks, the loss on task i against its optimum is at most (2/(1−γ))(φ_max·min_j ‖w_i − w_j‖ + ε) [A1, A2, A3, A4] (Thm. 2, p. 6, App. A, pp. 14-15).
- C4: Over 250 four-room tasks, SFQL with given or learned features beats probabilistic policy reuse (PRQL) on average return per task by more than 100%, and PRQL beats Q-learning by around 100% (30 runs; SFQL-h gets no reward during the first 20 tasks while it learns φ̃) [A1, A2, A5, A6, A7] (Sec. 5, p. 7, Fig. 2, p. 7).
- C5: SFQL with learned features (h = 4 or 8, true dimension 4) reaches good performance faster than SFQL with the exact features; the authors offer denser learned features as a possible explanation [A1, A2, A6, A7] (Sec. 5, p. 7, Fig. 2, p. 7).
- C6: Without GPI, SFQL starts ahead of PRQL but both curves end with about the same slope; with GPI SFQL stays well ahead of both (four rooms, total return, 30 runs) [A1, A2, A5, A6, A7] (App. C.1, p. 22, Fig. 4, p. 22).
- C7: Adding 15 zero-reward objects in 6 classes (10-dimensional φ) and Gaussian noise on φ both lower SFQL's total return, about additively; the authors call the degradation graceful [A1, A2, A6, A7] (App. C.2, pp. 23-24, Fig. 7, p. 24).
- C8: In the reacher, with w given as a one-hot and φ including the test targets' features, training SFDQN on one task
  also raises return on the other tasks, including the 8 it never trains on, where it is above a DQN given the target coordinates throughout the 4 training tasks (30 runs; the gap narrows late) [A1, A2, A5, A7, A8] (Sec. 5, p. 8, Fig. 3, p. 8, App. B.2, pp. 20-21).

## Implementation notes

- Reacher features are one per each of the 12 targets, test targets included, and w is the given
  one-hot of the task, so ψ predicts the test tasks' rewards during training (source: Sec. 5, p. 8,
  App. B.2.2, pp. 20-21).
- ε-greedy exploration, ε = 0.15 (four rooms) and 0.1 (reacher training) (source: App. B.1.2, p. 16,
  App. B.2.3, p. 21).
- For learning φ̃, all nonzero-reward transitions and 25% of the rest are kept (source: p. 18, App. B.1.2).
- A new ψ is initialised from the previous task's (source: Alg. 3, p. 19, line 3).

## Limitations / open questions

- Features that are refit change what the stored ψ mean, so refining φ̃ online trades against keeping
  ψ current (App. B.1.2, p. 19).
- Read off Fig. 7: at noise σ = 0.05 SFQL with spurious features is about level with PRQL, and at
  σ = 0.1 both SFQL variants are below PRQL, so C7's "graceful" covers only small noise (Fig. 7, p. 24).
- The paper on changed dynamics, offered as a possible benefit and not tested: with SFs "only the
  relevant module must be relearned when either the dynamics or the reward changes"
  (Sec. 3, pp. 3-4).
- Reader's reading (not the paper's claims), which results need the same dynamics:
  - C3 and its Lemma 1 do: the proof bounds the difference of two tasks' values using one transition
    function (App. A, Lemma 1, pp. 13-14).
  - C1's form holds inside any one world, but ψ^π depends on p, π and γ, so stored ψ are not valid in
    a world with other dynamics; only C1's reuse across tasks needs A1.
  - C2 holds in one MDP for any policies, so it still applies in a changed world if each old policy is
    re-evaluated there; SFs no longer make that evaluation free.
- Reader's reading: in the reverse case (reward fixed, world changes) the parts that don't involve p
  are φ and w. If φ means the same thing in every world and r = φ·w with one w, w can be regressed on
  transitions pooled from all worlds (Eq. 16 takes any transition distribution), while ψ and the policy
  must be learned per world. Beyond the remark above, the paper gives no result for that case. It needs φ computable from each
  world's observations, and w is only identified along directions φ actually varies in the data.

## Related

- uses [[mnih2015human]]: DQN is the baseline and the learner inside SFDQN (Sec. 5, p. 8).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
