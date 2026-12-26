---
id: baisero2022unbiased
title: Unbiased Asymmetric Reinforcement Learning under Partial Observability
authors: [Andrea Baisero, Christopher Amato]
year: 2022
venue: AAMAS 2022
url: https://arxiv.org/abs/2105.11674
arxiv: 2105.11674
doi: 10.5555/3535850.3535857
pdf_sha256: 10533c1e607c2cb4402df87a9fdfb80eb8451eb623474e76b8bc8678cf806169
tags: [partial-observability, asymmetric-actor-critic, privileged-information, recurrent-policy, value-functions]
area: rl-algorithms
area2: memory
status: read
read: 2026-12-26
---

# Unbiased Asymmetric Reinforcement Learning under Partial Observability

## TL;DR

Shows that a critic which sees only the hidden state is in general ill-defined or biased for a
history-based policy, and proves that a critic on history plus state, V(h, s), is unbiased. An A2C
with V(h, s) matches or beats history-only and state-only critics on 8 small navigation tasks.

## Problem

In offline training the simulator's state is available although the agent will not see it, and
asymmetric actor-critic methods feed it to the critic. These uses were heuristic and tested on few
domains, with no theory saying when a state critic is valid (Sec. 1, p. 1). The paper's example of
the gap: the image-based robot tasks of Pinto et al. are effectively fully observable (Sec. 3.4, p. 3).

## Method

### Setup

- A POMDP with states, actions, observations, transition, observation and reward functions and a
  discount; the policy conditions on the action-observation history h (Sec. 3.1, p. 2).
- Training may read the true state s; execution uses the history only (Sec. 1, p. 1).
- Three critics are compared inside the same A2C: history critic V(h) (the symmetric baseline),
  state critic V(s) (A2C-asym-s) and history-state critic V(h, s) (A2C-asym-hs, proposed)
  (Sec. 6, p. 7).
- Two "quasi-reactive" baselines, A2C-react-2 and A2C-react-4, get only the latest 2 or 4 actions
  and observations (Sec. 6, p. 7).
- Tasks: Heaven-Hell-3 and -4, Shopping-5 and -6 (categorical), Car-Flag and Cleaner (feature
  vectors), Memory-Four-Rooms 7x7 and 9x9 (grid observations); all need information gathering or
  memory (Sec. 6, p. 7, App. C, p. 14).

### Architecture and sizes

- Policy and critic each have their own parameters, with the same structure: action and
  observation features feed a single-layer 128-unit GRU giving the history representation
  (App. D, p. 17, Fig. 10, p. 18).
- Value network input: the GRU output for V(h), the state features for V(s), both for V(h, s)
  (Fig. 10, p. 18).
- Categorical tasks: 64-dim embeddings for actions, states and observations; policy and value
  heads are 2-layer MLPs of 512 and 256 units with ReLU (App. D, p. 17).
- Feature-vector tasks: one-hot actions, raw state and observation vectors; the same heads
  (App. D, p. 17).
- Gridverse tasks: an 8-dim embedding for observations, an embedding plus 3-layer CNN for the
  state grid, and single-layer 512-unit heads (App. D, p. 17).

### Objective

- Policy loss (negated expected return) plus λ times a negative-entropy loss; critic loss is the
  squared TD error, with no gradient through the bootstrap target (Sec. 3.3, p. 3).
- The state critic replaces V(h) with V(s) in the TD error of both losses (Eq. 7, p. 3).
- The proposed TD error is R(s_t, a_t) + γV(h_{t+1}, s_{t+1}) - V(h_t, s_t) (Eq. 22, p. 6).

### Training and compute

- Full episodes are sampled, 2 per gradient step; episodes end after at most 100 steps; a frozen
  target critic is refreshed every 10k timesteps (Alg. 1, p. 7, App. E, p. 18).
- Training lengths: 10M steps (Heaven-Hell), 2M (Shopping), 4M (Car-Flag, Cleaner), 6M
  (Memory-Four-Rooms) (Fig. 3, p. 8).
- The entropy weight decays linearly over 2M steps to a tenth of its initial value (App. E, p. 18).
- Grid search per environment and method: actor and critic learning rates in {1e-4, 3e-4, 1e-3}
  and 5 values of the initial entropy weight, 45 combinations, 20 runs each, 36k runs in all
  (App. E, p. 18). γ = 0.99 is listed for the categorical tasks (Table 1, p. 14).
- Hardware and wall-clock time: not stated.

### Design choices

- Give the critic the state in addition to the history, not instead of it: unbiased by Thm. 5.1
  and Thm. 5.2; compared against the state-only critic in Fig. 3 (C5, C6, C10, C13, C14).
- Keep the memory: history-based methods are compared with windows of 2 and 4 steps (C15).
- Use a time-invariant critic rather than a time-indexed one, which would have to generalise
  across time steps (Sec. 4.1, p. 4, App. A, p. 10); not ablated.

## Assumptions

- A1: The policy conditions on the whole action-observation history, not only on recent
  observations (Sec. 4.1, p. 4).
- A2: The state value function takes no time index (Sec. 4.1, p. 4, App. A, p. 10).
- A3: The problem has distinct histories that give the same belief over states but different action
  distributions (Sec. 4.1, p. 4, App. B.1, p. 10).
- A4: The policy is reactive: it conditions on the last observation only (Sec. 4.2, p. 4).
- A5: The observation depends only on the current state (Sec. 4.2, p. 4).
- A6: Observations and states are related by a bijection (Sec. 4.3, p. 5).
- A7: The true simulator state is available during training and not during execution
  (Sec. 1, p. 1).
- A8: Actions are categorical, a finite set (App. C, p. 14).
- A9: Advantage actor-critic on full episodes, with separate GRU history encoders for policy and
  critic (Alg. 1, p. 7, App. D, p. 17).
- A10: Values are the exact analytic value functions, not learned approximations (reader's
  inference, Sec. 5, p. 5).
- A11: The tasks are small navigation problems with symbolic or low-dimensional observations
  (categorical indices, feature vectors, small grids) and episodes of at most 100 steps
  (App. C, p. 14, App. E, p. 18).
- A12: The problem deviates only mildly from full observability (Sec. 4.3, p. 5).

## Claims

- C1: In partially observable control problems a time-invariant state value function V(s) of a
  history-based policy is generally ill-defined, because the probability of a history given only
  the state has no time-independent meaning [A1, A2, A10] (Thm. 4.1, Sec. 4.1, p. 4).
- C2: Even when well-defined, a time-invariant V(s) is generally a biased estimate of the history
  value: V(h) need not equal the expectation of V(s) over the belief of h
  [A2, A3, A10] (Thm. 4.2, Sec. 4.1, p. 4).
- C3: With a reactive policy and state-only observations V(s) is well-defined but generally still
  biased; the appendix shows the gap numerically on a two-state example
  [A4, A5, A10] (Sec. 4.2, p. 4, App. B.2, p. 11).
- C4: If observations and states are related by a bijection and the policy is reactive, V(s) is
  unbiased; the paper says most POMDPs do not satisfy this and that one which does is an MDP in
  disguise [A4, A6, A10] (Thm. 4.3, Sec. 4.3, p. 5).
- C5: The history-state value V(h, s) is an unbiased estimate of V(h), its expectation over the
  belief, for arbitrary control problems and policies [A10] (Thm. 5.1, Sec. 5, p. 5).
- C6: The policy gradient can be written with Q(h, s, a) in place of Q(h, a) (asymmetric policy
  gradient theorem), so a history-state critic adds no bias
  [A10] (Thm. 5.2, Sec. 5, p. 6).
- C7: The variance of V(h, s) comes from the belief given h: a deterministic belief gives none, and
  the paper argues (without measuring it) that it is relatively low once an agent solves the task
  to some degree [A10] (Sec. 5, p. 6).
- C8: The state gives the critic no information the policy gradient needs beyond V(h), and any state
  sampled from the belief would give the same bias and variance; the paper conjectures the state
  helps as a stochastic feature of the history that eases representation learning
  [A10] (Sec. 5.1, p. 6).
- C9: When V(s) is ill-defined the state critic's target keeps shifting with recent batches, even
  with Monte Carlo returns; the paper says the effect is not necessarily catastrophic and likely
  varies with how partially observable the task is and how much it needs gathering and memory
  [A1, A2] (Sec. 4.1, p. 4).
- C10: On Heaven-Hell-3 and -4 only the V(h, s) agent learns the task (return about 1.0 by about 2M
  steps and about 0.8 by 10M); history critic, state critic and both windowed agents stay at about
  0.15 or below over 20 runs [A7, A8, A9, A11] (Sec. 6.1.1, Fig. 3a, Fig. 3b, p. 8).
- C11: On Shopping-5 and -6 the V(h, s) agent has strictly better final performance and/or faster
  convergence than both the history critic and the state critic
  [A7, A8, A9, A11] (Sec. 6.1.1, Fig. 3c, Fig. 3d, pp. 7-8).
- C12: On Car-Flag the state critic and the V(h, s) critic both reach about 0.5 (the state critic
  somewhat later), while the history critic and the windowed agents stay near 0 over 4M steps
  [A7, A8, A9, A11] (Sec. 6.1.1, Fig. 3e, pp. 7-8).
- C13: On Cleaner and both Memory-Four-Rooms tasks the V(h, s) agent only matches the history
  critic; asymmetry gives no gain there [A7, A8, A9, A11] (Sec. 6.1.1, Fig. 3f, Fig. 3g, Fig. 3h,
  pp. 7-8).
- C14: The state-critic agent is competitive only on Car-Flag; elsewhere it fails or converges
  slowly to a worse policy, and on Cleaner its return rises to about 60 and then falls to about 50
  [A7, A8, A9, A11] (Sec. 6.1.1, Fig. 3, pp. 7-8).
- C15: Agents that see only the last 2 or 4 actions and observations perform poorly on most of the
  8 tasks; even where the 4-step window catches up (Shopping-5) it converges much more slowly than
  recurrent agents [A8, A9, A11] (Sec. 6.1.1, Fig. 3, pp. 7-8).
- C16: Having the whole history is not enough by itself: the symmetric recurrent A2C also fails on
  Heaven-Hell and Car-Flag, which the paper puts down to representation learning difficulty
  [A8, A9, A11] (Sec. 6.1.1, Fig. 3a, Fig. 3b, Fig. 3e, pp. 7-8).
- C17: On four Heaven-Hell-4 history-state pairs the history critic cannot tell apart cases that
  differ only in state, nor the state critic cases that differ only in history; only the V(h, s)
  critic can give all four different values, and it values having gathered the information
  [A7, A8, A9, A11] (Sec. 6.1.2, Fig. 4, p. 8).
- C18: The authors expect, without testing it, that where a problem deviates only mildly from full
  observability a state critic is likely to benefit the agent despite the theoretical issues
  [A7, A12] (Sec. 4.3, p. 5).

## Implementation notes

- The V(h, s) critic joins the GRU output and the state features before the value MLP; the figure
  shows both feeding it but does not name the operation, so concatenation is assumed
  (source: assumption).
- The optimiser is not named; Adam is the obvious choice (source: assumption).
- Authors' code (source: footnote 2, p. 7): https://github.com/abaisero/asym-rlpo/
- The chosen learning rates and entropy weights per task and method are tabulated
  (source: Table 2, p. 19).
- Critic targets are one-step TD errors, not GAE (source: Eq. 22, p. 6).

## Limitations / open questions

- The theorems are about analytic values. The paper notes that using the TD error in place of Q
  itself introduces modelling bias (Sec. 3.3, p. 3).
- A time-indexed state critic is well-defined, but whether it is unbiased is not proven
  (App. A, p. 10).
- Only A2C is evaluated; off-policy, deterministic-gradient and value-based versions are left to
  future work (Sec. 7, p. 9).
- Open question (reader): all tasks are small navigation problems with categorical actions, and in
  none is the hidden variable a slowly drifting one driven by the agent's own performance.
- Open question (reader): the paper does not say that the runs used to pick hyperparameters are
  separate from the 20 runs plotted.
- Open question (reader): how a learned V(h, s) critic behaves with PPO and GAE is not tested.

## Related

- related [[hausknecht2015deep]]: compares a recurrent Q-network with stacked frames; here windows
  of 2 and 4 steps are compared with a GRU (C15).
- related [[ni2023decoupling]]: on what the actor's and critic's history encoders should share;
  here they are separate.
- related [[bohlinger2026forgetmenot]]: an asymmetric critic with privileged state and its own memory
  inside PPO, where the history of the hidden quantity matters.
- related [[schulman2016generalized]]: what else biases a policy-gradient estimate besides the
  critic's inputs: γ, and λ with an inaccurate value function ([[schulman2016generalized#C2]]).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
