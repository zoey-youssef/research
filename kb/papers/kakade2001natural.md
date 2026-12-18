---
id: kakade2001natural
title: A Natural Policy Gradient
authors: [Sham Kakade]
year: 2001
venue: NIPS 2001
url: https://papers.nips.cc/paper/2073-a-natural-policy-gradient
arxiv:
doi:
pdf_sha256: f015ab6b5ccce23f71a5e6ca19f216d758cd1ba532c7e42f4cff4c038194b3cd
tags: [natural-gradient, policy-gradient, fisher-information, actor-critic, tetris, optimization]
area: rl-algorithms
area2:
status: read
read: 2026-12-17
---

# A Natural Policy Gradient

## TL;DR

Preconditions the policy gradient with the inverse of the Fisher information averaged over states.
That direction equals the weights of the compatible linear critic and moves toward the greedy
action; it escapes plateaus in small MDPs and improves a linear Tetris policy far faster.

## Problem

The plain policy gradient is not covariant: its size and direction depend on how the policy is
parameterised, since each coordinate's step has the inverse units of that coordinate (Sec. 1,
p. 1). It can also learn very unevenly across states, and it was unclear how its small steps relate
to the large changes of greedy policy iteration (Sec. 1, p. 1, Sec. 5, p. 6).

## Method

### Setup

- A finite MDP with rewards in [0, Rmax]; every policy is assumed ergodic, and the objective is the
  average (undiscounted) reward η over a smoothly parameterised policy class π(a; s, θ) (Sec. 2,
  pp. 1–2).

### Architecture and sizes

- The metric is F(θ) = E over the stationary state distribution of the per-state Fisher matrix
  F_s(θ) of π(·; s, θ); the update direction is F(θ)⁻¹∇η(θ) (Eq. 2-4, Sec. 2, p. 2).
- Online estimate: add ∇log π ∇log πᵀ along a T-step trajectory and divide by T (Sec. 5, p. 5).
- About 10⁻³ I is added to F at every step in all simulations, to keep it from becoming singular as
  policies turn deterministic (Sec. 5, p. 5).
- Policies in the experiments: Gaussian-like π(u; x, θ) ∝ exp(θ1 x² + θ2 x) for a 1-D
  linear-quadratic regulator (Sec. 5, p. 5); a sigmoidal policy for a 2-state MDP (Fig. 1, p. 6);
  a softmax over linear features exp(θᵀφ(s, a)) for Tetris, with column heights, adjacent-column
  height differences, maximum height and number of holes (Sec. 5, p. 7).

### Objective

- Maximise the average reward η(θ) = Σ ρ(s) π(a; s) R(s, a) (Sec. 2, p. 2).
- The compatible critic f(s, a; ω) = ωᵀ∇log π is fitted by least squares to Q under the on-policy
  state-action distribution (Eq. 5, Sec. 3.1, p. 3).

### Training and compute

- LQR: 20-step trajectories (Fig. 1, p. 6). LQR and the 2-state MDP integrate the exact derivative
  instead of sampling (Sec. 5, p. 5).
- Tetris: the biased gradient method of Baxter and Bartlett is used with the natural gradient; a
  10-row board replaces the 20-row one for the long standard-gradient run (Fig. 2, p. 7).
- Sample counts, step sizes, hardware and wall-clock time: not stated.

### Design choices

- Fisher information as the per-state metric, because it is invariant to the parameterisation of
  each action distribution; averaged by the stationary distribution, the total metric is not
  invariant (Sec. 2, p. 2; C7).
- F rather than the Hessian, whose terms all depend on the values and which need not be positive
  definite away from a local maximum (Eq. 6, Sec. 4, p. 5; C6).
- A line search, at its overhead, would guarantee improvement: suggested, not reported as used in
  the experiments (C5).

## Assumptions

- A1: The MDP has finitely many states and actions and bounded rewards (Sec. 2, pp. 1–2).
- A2: Every policy is ergodic, with a well-defined stationary distribution, and the objective is the
  average reward (Sec. 2, p. 2).
- A3: The critic is the compatible linear one, ωᵀ∇log π, and ω exactly minimises the squared error
  to Q under the on-policy distribution (Sec. 3.1, p. 3).
- A4: The policy is in the exponential family, π(a; s, θ) ∝ exp(θᵀφ(s, a)) (Thm. 2, Sec. 3.2,
  p. 4).
- A5: F is invertible (reader's inference, Sec. 3.1, p. 3).
- A6: Policies are linear in a handful of hand-made features or are tabular, not learned neural
  networks (reader's inference, Sec. 5, pp. 5–7).
- A7: The exact derivative is integrated, with no sampling noise (Sec. 5, p. 5).

## Claims

- C1: The weights ω that minimise the compatible critic's squared error equal the natural gradient
  F(θ)⁻¹∇η(θ) [A1, A2, A3, A5] (Thm. 1, Sec. 3.1, p. 3).
- C2: For an exponential-family policy and a non-zero natural gradient, the limit of an infinitely
  large natural-gradient step puts probability only on the actions that maximise the compatible
  critic, that is, a greedy policy-improvement step [A1, A2, A3, A4, A5] (Thm. 2, Sec. 3.2, p. 4).
- C3: In the same limit the standard gradient selects only a better-than-average action under the
  critic, not necessarily the best one; asserted as straightforward, without proof
  [A1, A2, A3, A4] (Sec. 3.2, p. 4).
- C4: For any smooth policy, a natural-gradient step of size α changes each action probability to
  π(1 + α f(s, a; ω)) up to O(α²), so locally it favours the actions the critic rates highest
  [A1, A2, A3, A5] (Thm. 3, p. 4).
- C5: Since F is positive definite, a natural-gradient step initially improves the policy, and with
  a line search improvement is guaranteed, unlike a greedy policy-iteration step
  [A1, A2, A5] (Sec. 3.2, p. 4, Sec. 6, p. 7).
- C6: F does not in general converge to the Hessian of η, so the method is not necessarily
  asymptotically efficient and conjugate methods are expected to be faster near a local maximum
  [A1, A2] (Sec. 4, Eq. 6, p. 5).
- C7: Because it weights states by the stationary distribution, F is not an invariant metric: on the
  LQR, natural-gradient learning curves under different rescalings of the parameters are not
  identical [A7] (Fig. 1a, Sec. 5, p. 6).
- C8: On the 1-D LQR the natural gradient reaches a cost of about 22 roughly three orders of
  magnitude faster than the standard gradient [A6, A7] (Sec. 5, pp. 5–6, Fig. 1a).
- C9: On a 2-state MDP the standard gradient sits on a long plateau of average reward 1, with one
  state's stationary probability falling from .2 to 10⁻⁷; the natural gradient reaches the optimal
  policy about 10⁷ times sooner and the other state's probability never drops below .05
  [A6, A7] (Sec. 5, p. 6, Fig. 1c).
- C10: For a tabular Boltzmann policy the natural gradient weights the parameters uniformly over
  states instead of by their stationary probability ρ(s) [A1, A2, A5] (Sec. 5, p. 6).
- C11: On Tetris with a linear softmax policy the standard gradient performs very poorly, also with
  conjugate methods, weight decay, annealing, variance reduction or the Hessian, while the natural
  gradient improves drastically; it is somewhat slower than greedy policy iteration but its policy
  does not degrade as greedy iteration's does [A6] (Sec. 5, p. 7, Fig. 2a, Fig. 2b).
- C12: On a smaller Tetris (height 10) the standard gradient eventually reaches the natural
  gradient's performance, after many more iterations [A6] (Sec. 5, p. 7, Fig. 2c).

## Implementation notes

- The 10⁻³ I added to F was not tuned; controlling it more carefully gave faster improvement and
  higher asymptotes on Tetris (source: Fig. 2, p. 7).
- F has one row per policy parameter and is inverted or solved against each update; the paper's
  policies are small, and nothing is said about large ones (source: assumption).
- By C1, a least-squares fit of the compatible critic can replace forming and inverting F
  (source: reader's inference).

## Limitations / open questions

- The choice of metric is not unique, and F ignores how the action values weight the policy's
  curvature (Sec. 4, p. 5).
- Greedy steps do not improve a policy in general; the natural gradient only points toward them
  (Sec. 3.2, p. 4).
- The greedy iteration's collapse on Tetris is left unexplained (Fig. 2, p. 7).
- Theorem 3's statement prints π(1 + f) where its proof derives π(1 + α f); C4 follows the proof
  (Thm. 3, p. 4).
- Tetris results are single curves with no seeds or spread (reader's observation, Fig. 2, p. 7).
- Open question: how far do C2-C4 carry to a neural critic that is not the compatible one, as in
  PPO with a separate value network?

## Related

- related (our setting): our PPO (`lib/gthrl`) takes first-order Adam steps under a clipped
  objective, not natural-gradient steps. Whether a Fisher-metric step would learn faster from pixels
  on our GPU budget is untested; this paper's only game result is a linear policy for Tetris.
- related [[schulman2017proximal]]: PPO's clipping stands in for TRPO's KL-constrained step, the later
  line of the metric-aware update that C1-C5 study; PPO itself uses first-order SGD or Adam.
- related [[schulman2016generalized]]: GAE's policy update is TRPO, a trust-region step in the
  Fisher metric.
- related [[engstrom2020implementation]]: TRPO, with its Fisher estimate and conjugate-gradient
  solve, is compared with PPO on the same code-level optimizations.
- related [[bouammar2015autonomous]]: uses one natural-gradient step to approximate each task's
  optimal policy in lifelong policy-gradient learning.
- related [[bottou2018optimization]]: derives the natural gradient from a KL trust region and relates
  the Fisher matrix to Gauss-Newton and Newton for log-loss fits ([[bottou2018optimization#C17]]).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
