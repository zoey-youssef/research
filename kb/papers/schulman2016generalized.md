---
id: schulman2016generalized
title: High-Dimensional Continuous Control Using Generalized Advantage Estimation
authors: [John Schulman, Philipp Moritz, Sergey Levine, Michael I. Jordan, Pieter Abbeel]
year: 2016
venue: ICLR 2016
url: https://arxiv.org/abs/1506.02438
arxiv: 1506.02438
doi:
pdf_sha256: 5aa736ccf3517a1f36d0ca8146982e69beaf9a2bdccac2ae324f780743bc045e
tags: [reinforcement-learning, policy-gradient, advantage-estimation, on-policy, actor-critic, trust-region, continuous-control, bias-variance]
area: rl-algorithms
area2:
status: read
read: 2026-12-08
---

# High-Dimensional Continuous Control Using Generalized Advantage Estimation

<!-- Read from arXiv v6 (2018-10-20), 14 PDF pages, all read; pp. 12-13 are App. A-B (FAQ, proof), pp. 13-14 references. -->

## TL;DR

GAE(γ, λ) estimates the advantage as the (γλ)-discounted sum of TD residuals, trading bias for
variance. With TRPO on simulated cart-pole and 3D locomotion, intermediate λ (usually 0.9-0.99)
and γ below 1 learn best; the one-step λ = 0 is too biased.

## Problem

Policy-gradient estimates have a variance that grows unfavourably with the horizon; actor-critic
methods that use a value function instead of empirical returns have lower variance but bias,
which can stop convergence even with unlimited samples (Sec. 1, p. 1). Related estimators were
proposed for online actor-critic methods; the paper gives a more general analysis that also covers
batch algorithms (Sec. 1, p. 2). Sample cost and unstable improvement on nonstationary data are
the two challenges it targets (Abstract, p. 1).

## Method

### Setup

- Undiscounted objective: maximise the expected total reward of a stochastic policy; the discount
  γ is an algorithm parameter that adjusts bias against variance (Sec. 2, p. 2).
- Policy-gradient estimator ĝ = (1/N) Σ_n Σ_t Â_t ∇ log π(a_t|s_t) over a batch of episodes
  (Eq. 9, p. 4). An estimator is "γ-just" if it adds no bias to the γ-discounted gradient;
  sufficient: Â = Q_t − b_t with Q_t an unbiased estimate of Q^{π,γ} and b_t depending only on
  states and earlier actions (Def. 1, Prop. 1, p. 3).
- TD residual δ_t = r_t + γV(s_{t+1}) − V(s_t); the k-step estimator is Σ_{l<k} γ^l δ_{t+l}
  (Eq. 11-14, p. 4).
- GAE(γ, λ) = (1 − λ)(Â^(1) + λÂ^(2) + …) = Σ_l (γλ)^l δ_{t+l} (Eq. 16, p. 5).
- Tasks: classic cart-pole balancing, and MuJoCo 3D biped running, quadruped running and biped
  standing up from its back, all from state to joint torques (Sec. 6.2, pp. 8-9).

### Architecture and sizes

- Robot tasks: policy and value networks each with hidden layers of 100, 50 and 25 tanh units and
  a linear output (separate networks, same shape; one scalar for the value) (Sec. 6.2.1, p. 8).
  Each has over 10^4 parameters (Sec. 1, p. 2).
- Cart-pole: linear policy; value network with one 20-unit hidden layer (Sec. 6.2.1, p. 8).
- Humanoid: 33 state dimensions, 10 actuated degrees of freedom; quadruped: 29 and 8
  (Sec. 6.2.2, p. 9).

### Objective

- Policy: TRPO, minimising the importance-weighted surrogate subject to mean KL ≤ ε
  (Eq. 31, p. 8).
- Value function: least squares to the discounted return-to-go V̂_t = Σ γ^l r_{t+l} (Eq. 28),
  under a trust region (1/N) Σ (V_φ − V_φold)² / 2σ² ≤ ε, σ² the previous fit's mean squared
  error, solved by conjugate gradient with a Gauss-Newton matrix (Eq. 29-30, p. 7).
- Rewards (Sec. 6.2.2, p. 9): biped v_fwd − 1e-5‖u‖² − 1e-5‖f_impact‖² + 0.2; quadruped
  v_fwd − 1e-6‖u‖² − 1e-3‖f_impact‖² + 0.05; standing −(h_head − 1.5)² − 1e-5‖u‖².

### Training and compute

- Each iteration: simulate the current policy for N timesteps, compute δ and Â with V_φi, TRPO
  step on the policy, then fit φ_{i+1} (Sec. 6.1, p. 8).
- Cart-pole: 20 trajectories per batch, at most 1000 steps each; 21 seeds (Sec. 6.2.2, p. 9,
  Sec. 6.3.1, p. 9).
- Batches of 50,000 timesteps (biped locomotion) or 200,000 (quadruped, standing); episodes cut
  at 2000 steps; 0.01 s per step (Sec. 6.2.2, p. 9).
- Biped: about 2 hours per trial on a 16-core machine, 9 seeds; quadruped and standing: about 4
  hours per trial on a 32-core machine, 5 seeds (Sec. 6.3.2-6.3.3, p. 10).

### Design choices

- γ and λ are both bias-variance knobs with different roles and best ranges (C2, C3); chosen by
  the sweeps of Fig. 2 and Fig. 3 (C7, C8, C10, C11).
- Value targets are Monte Carlo (λ = 1) returns, not TD(λ) targets (C14).
- The policy step uses the value function from before this batch's fit (C15).
- Trust region for the value fit, to avoid overfitting the latest batch; not ablated (C16).
- State-value rather than Q-function critic: lower-dimensional input, and it allows λ to
  interpolate between high and low bias (App. A.2, p. 12).

## Assumptions

- A1: On-policy batch policy gradient with a stochastic, differentiable policy, maximising the expected total reward of episodes, which is assumed finite for all policies (Sec. 2, p. 2, Eq. 9, p. 4)
- A2: Advantages come from TD residuals of a learned approximate state-value function V(s) (Sec. 3, p. 4)
- A3: The value function is reasonably accurate (Sec. 3, p. 5)
- A4: The effect of an action on later rewards decays quickly, being largely gone after about 1/(1 − γ) steps (Sec. 4, p. 6)
- A5: The policy is updated with TRPO and the value function is fitted to discounted returns under a trust region (Sec. 5, p. 7, Sec. 6.1, p. 8)
- A6: Simulated continuous control from low-dimensional state to torques (cart-pole and MuJoCo robots), with no images (Sec. 6.2, pp. 8-9)
- A7: Small feedforward networks, separate for policy and value: 100-50-25 tanh units on the robot tasks, a linear policy and one 20-unit value layer on cart-pole (Sec. 6.2.1, p. 8)
- A8: Large batches per policy update: 20 trajectories on cart-pole, 50,000 or 200,000 timesteps on the robot tasks (Sec. 6.2.2, p. 9)
- A9: Hand-designed per-step rewards with forward-velocity or head-height terms and torque and impact costs (Sec. 6.2.2, p. 9)
- A10: One policy per task, trained from scratch in that task only (reader's inference, Sec. 6, pp. 7-10)

## Claims

- C1: GAE(γ,1) is γ-just whatever the accuracy of V but has high variance (a sum of many terms); GAE(γ,0) is γ-just only if V equals the true V^{π,γ} and is otherwise biased, with typically much lower variance; 0 < λ < 1 compromises between the two [A1, A2] (Eq. 17, Eq. 18, Sec. 3, p. 5).
- C2: γ and λ play different roles: γ mainly sets the scale of V^{π,γ} and γ < 1 biases the policy gradient whatever the value function's accuracy, while λ < 1 introduces bias only when the value function is inaccurate [A1, A2] (Sec. 3, p. 5).
- C3: Empirically the best λ is much lower than the best γ, likely because λ introduces far less bias than γ when the value function is reasonably accurate [A1, A2, A3, A5, A6, A7, A8, A9, A10] (Sec. 3, p. 5).
- C4: An advantage estimator of the form Q_t − b_t, with Q_t an unbiased estimate of Q^{π,γ} and b_t a function of the states and actions before a_t, adds no bias to the γ-discounted policy gradient [A1] (Prop. 1, p. 3, App. B, p. 12).
- C5: GAE(γ,λ) is exactly the (γλ)-discounted sum of rewards shaped with potential Φ = V, a transformation that leaves the discounted advantage function unchanged for any policy [A2] (Eq. 20, Eq. 24, Eq. 25, Sec. 4, pp. 5-6).
- C6: Using γ < 1 corresponds to dropping the effects of an action on rewards more than about 1/(1 − γ) steps later, so its error is small if those effects decay quickly [A1, A4] (Sec. 4, Eq. 27, p. 6).
- C7: On cart-pole (linear policy, 20-unit value net, 20 trajectories per batch, 21 seeds) the best results are at γ in [0.96, 0.99] and λ in [0.92, 0.99] (the Fig. 2 heatmap shows performance after 20 policy iterations); at γ = 0.99 the fastest improvement is at λ in [0.92, 0.98] [A1, A2, A5, A6, A7, A8, A10] (Sec. 6.3.1, p. 9, Fig. 2, p. 10).
- C8: On 3D biped locomotion (MuJoCo, 33 state dimensions, 10 actuators, 100-50-25 tanh nets, 50,000 timesteps per batch, 9 seeds) the best performance is at γ in [0.99, 0.995] and λ in [0.96, 0.99] [A1, A2, A5, A6, A7, A8, A9, A10] (Sec. 6.3.2, Fig. 3, p. 10).
- C9: After 1000 iterations (5.8 days of simulated time, about 2 hours per trial on 16 cores) the 3D biped has a fast, smooth gait described as effectively completely stable [A1, A2, A5, A6, A7, A8, A9, A10] (Sec. 6.3.2, p. 10).
- C10: On 3D quadruped locomotion (29 state dimensions, 8 actuators, 200,000 timesteps per batch, γ = 0.995, 5 seeds) the best results use a value function with λ = 0.96 [A1, A2, A5, A6, A7, A8, A9, A10] (Sec. 6.3.3, Fig. 3, p. 10).
- C11: On the 3D biped standing-up task (200,000 timesteps per batch, 5 seeds) a value function always helped over a time-dependent baseline, and λ = 0.96 and λ = 1 gave roughly the same results [A1, A2, A5, A6, A7, A8, A9, A10] (Sec. 6.3.3, p. 10, Fig. 4, p. 11).
- C12: Across the simulated robotic locomotion experiments, an intermediate λ in [0.9, 0.99] usually gives the best performance [A1, A2, A5, A6, A7, A8, A9, A10] (Sec. 7, p. 11).
- C13: The one-step estimator λ = 0 (A = r_t + γV(s_{t+1}) − V(s_t)) has prohibitively large bias and performs poorly in their experiments [A1, A2, A5, A6, A7, A8, A9, A10] (Sec. 7, p. 11, App. A.2, p. 12).
- C14: Fitting the value function to TD(λ) targets instead of λ = 1 discounted returns made no noticeable difference in performance [A1, A2, A5, A6, A7, A8, A10] (footnote 2, p. 7).
- C15: Updating the value function before the policy would add bias: if V overfit the batch, every Bellman residual would be zero and so would the policy-gradient estimate [A2] (Sec. 6.1, p. 8).
- C16: The trust-region method is a robust and efficient way to train neural-network value functions with thousands of parameters [A5, A6, A7, A8] (Sec. 1, p. 2).
- C17: GAE with trust-region updates learns biped and quadruped running gaits and biped standing up, with neural policies of over 10^4 parameters mapping raw kinematics to joint torques, model-free; the 3D biped tasks need simulated experience equal to 1-2 weeks of real time [A1, A2, A5, A6, A7, A8, A9, A10] (Abstract, p. 1, Sec. 1, p. 2).

## Implementation notes

- The estimator is written as an infinite sum; for trajectories cut at 2000 steps or at a terminal state, how δ and the sum are handled at the cut (bootstrapping or zero) is not stated (source: Eq. 16, p. 5, Sec. 6.2.2, p. 9).
- The truncated fixed-segment form of the estimator used with PPO is in [[schulman2017proximal]] (source: [[schulman2017proximal]]).
- The trust-region sizes ε for the policy and value updates, conjugate-gradient iteration counts, damping and the initialisation are not stated (source: assumption, a search of Sec. 5-6, pp. 7-10).
- Advantage normalisation, observation normalisation and reward scaling are not mentioned (source: assumption, a reading of Sec. 6, pp. 7-10 which is silent).
- "No VF" in the plots is a time-dependent, state-independent baseline: the mean return at each timestep over the batch's trajectories (source: Sec. 6.3, p. 9).
- Plots show cost, the negative reward (source: Sec. 6.3, p. 9).
- Episodes end when the centre of mass falls below 0.8 m (biped) or 0.2 m (quadruped) in locomotion (source: Sec. 6.2.2, p. 9).
- In the biped learning curves the lowest cost at 500 iterations is γ = 0.995, λ = 0.98 as read from the plot; the legend sweeps γ in {0.96, 0.98, 0.99, 0.995, 1} and λ in {0.92, 0.96, 0.98, 0.99, 1.0} on partial combinations (source: Fig. 3, p. 10).
- Videos at https://sites.google.com/site/gaepapersupp (source: Sec. 1, p. 2).

## Limitations / open questions

- The analysis is described by the authors as intuitive and informal; no theorem bounds the bias from λ < 1 (Sec. 7, p. 11).
- How to adjust γ and λ adaptively is left open, as is the link between value-fitting error and policy-gradient error, and a shared policy-value architecture (Sec. 7, p. 11).
- The trust-region value fit has no comparison with an unconstrained fit (C16).
- Internal inconsistencies: λ's fastest range on cart-pole is [0.92, 0.98] in the Fig. 2 caption and the best range [0.92, 0.99] in the text (pp. 9-10); Sec. 6.3.3 says λ = {0, 0.96} were varied while the quadruped and standing plots show λ = 1 and 0.96 (p. 10, p. 11); it says γ = 0.995 was fixed for both tasks while the standing plot's legend says γ = 0.99 (Fig. 4, p. 11); the Fig. 4 caption lists a quadruped curve that is in Fig. 3.
- The biped runs 5.8 days of simulated time for 1000 iterations (p. 10), below the abstract's "1-2 weeks" for the 3D biped tasks (p. 1).
- Plot curves for the biped stop at 500 iterations while the text discusses the gait after 1000 (Fig. 3, p. 10).
- Open question: all evidence is low-dimensional-state control with batches of 50,000 steps or more; whether λ in [0.9, 0.99] holds for pixel inputs, sparse rewards or short rollout segments is not tested here.

## Related

- related [[schulman2017proximal]]: PPO takes its advantages from a truncated form of this estimator, with γ = 0.99 and λ = 0.95 in its tables.
- related [[czarnecki2019distilling]]: its C15 also shapes rewards with a value function (a teacher's); C5 here uses the learner's own value as the potential.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
