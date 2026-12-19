---
id: kingma2015adam
title: "Adam: A Method for Stochastic Optimization"
authors: [Diederik P. Kingma, Jimmy Ba]
year: 2015
venue: ICLR 2015
url: https://arxiv.org/abs/1412.6980
arxiv: 1412.6980
doi:
pdf_sha256: eab9c73ae2ceda884b94830bda99312254bac4806f6c9f045cbab90721ecda31
tags: [optimization, adam, adaptive-learning-rate, momentum, bias-correction, convergence]
area: training-tuning
area2:
status: read
read: 2026-12-17
---

# Adam: A Method for Stochastic Optimization

## TL;DR

A first-order optimiser that divides a bias-corrected running mean of the gradient by the root of
that of its square. An O(√T) convex regret bound holds for a variant with decaying stepsize and
momentum; it matches or beats SGD momentum, AdaGrad and RMSProp on small benchmarks.

## Problem

Stochastic objectives with many parameters need first-order methods that cope with noisy,
sparse and non-stationary gradients with little memory and little tuning. AdaGrad handles sparse
gradients and RMSProp non-stationary objectives; Adam aims at both (Sec. 1, pp. 1–2).

## Method

### Setup

- A stochastic objective f(θ), differentiable in θ; at step t only the gradient g_t of one
  realisation (a minibatch or a noisy function) is seen (Sec. 2, p. 2).

### Architecture and sizes

- m_t = β1 m_{t−1} + (1−β1) g_t and v_t = β2 v_{t−1} + (1−β2) g_t², both from zero; m̂_t =
  m_t / (1−β1^t), v̂_t = v_t / (1−β2^t); θ_t = θ_{t−1} − α m̂_t / (√v̂_t + ε), all element-wise
  (Alg. 1, p. 2).
- Two vectors of the parameters' size are kept (Alg. 1, p. 2).
- Suggested defaults: α = 0.001, β1 = 0.9, β2 = 0.999, ε = 10⁻⁸ (Alg. 1, p. 2).
- AdaMax, the infinity-norm variant: u_t = max(β2 u_{t−1}, |g_t|), θ_t = θ_{t−1} −
  (α/(1−β1^t)) m_t/u_t, with defaults α = 0.002, β1 = 0.9, β2 = 0.999; u_t needs no bias
  correction (Alg. 2, Sec. 7.1, p. 9).
- Optional averaging of the parameters by an exponential moving average, bias-corrected (Sec. 7.2,
  p. 9).

### Objective

- Minimise the expected value of f; the analysis uses the online-learning regret R(T), the summed
  loss minus that of the best fixed point (Eq. 5, Sec. 4, p. 4).

### Training and compute

- Logistic regression on MNIST (784-d) and on IMDB bag-of-words (10,000 words, 50% dropout on the
  features), minibatch 128; stepsize α/√t (Sec. 6.1, pp. 5–6).
- MLP on MNIST with two hidden layers of 1000 ReLU units, minibatch 128 (Sec. 6.2, p. 6).
- CNN on CIFAR-10 (c64-c64-c128-1000): three stages of 5×5 convolution and 3×3 max pooling,
  a 1000-unit layer, whitened input, dropout on input and dense layer, minibatch 128 (Sec. 6.3,
  pp. 6–7).
- VAE with one 500-unit softplus hidden layer and a 50-d Gaussian latent, for the bias-correction
  study (Sec. 6.4, p. 8).
- All optimisers start from the same initialisation, and hyperparameters are searched over a dense
  grid and the best setting reported (Sec. 6, p. 5). Hardware and wall-clock time: not stated.

### Design choices

- Divide by the root second moment, so the step is invariant to the gradient's scale and its size
  is set by α (C1, C2).
- Correct the zero-initialisation bias of both averages (C4, C11).
- A diagonal, inverse-square-root preconditioner, more conservative than natural gradient (Sec. 5,
  p. 5).

## Assumptions

- A1: f is differentiable in θ and each step gives an unbiased draw of its gradient (Sec. 2, p. 2).
- A2: The second moment of the gradient is stationary, or β is such that old gradients get little
  weight (Sec. 3, p. 3).
- A3: The effective-stepsize bounds take ε = 0 (Sec. 2.1, p. 2).
- A4: Each f_t is convex (Sec. 4, p. 4).
- A5: Gradients are bounded, and so is the distance between any two iterates (Thm. 4.1, p. 4).
- A6: The stepsize decays as α/√t, the momentum as β1 λ^(t−1) with λ in (0, 1), and β1²/√β2 < 1
  (Thm. 4.1, p. 4).
- A7: The empirical results are training cost on MNIST, IMDB and CIFAR-10 supervised models and a
  VAE, with each optimiser's hyperparameters grid-searched (Sec. 6, pp. 5–8).

## Claims

- C1: The update is invariant to a rescaling of the gradients: multiplying g by c multiplies m̂ by c
  and v̂ by c², which cancel [A3] (Sec. 2.1, p. 3).
- C2: The effective step is bounded by α(1−β1)/√(1−β2) when (1−β1) > √(1−β2), which needs a
  gradient that was zero at all earlier steps, and by α otherwise; in common cases it is roughly at
  most α, a trust region that makes α's scale easy to choose [A1, A3] (Sec. 2.1, pp. 2–3).
- C3: A smaller signal-to-noise ratio m̂/√v̂ gives a smaller step, and it typically falls toward
  zero near an optimum: a form of automatic annealing [A3] (Sec. 2.1, p. 3).
- C4: An exponential average started at zero has expectation E[g²](1−β2^t) plus a term that is zero
  for stationary moments, so dividing by 1−β2^t removes the initialisation bias; without it, β2 near
  1 gives much larger initial steps [A1, A2] (Sec. 3, p. 3).
- C5: Adam's regret is O(√T), bounded by the explicit expression of Theorem 4.1, comparable to the
  best known bound for online convex optimisation (see Limitations) [A4, A5, A6] (Thm. 4.1, Sec. 4, p. 4).
- C6: By Corollary 4.2 the average regret R(T)/T is O(1/√T) and goes to zero (see Limitations)
  [A4, A5, A6] (Sec. 4, p. 4).
- C7: With sparse features and bounded gradients, the adaptive terms can be far below their worst
  case, so Adam and AdaGrad can reach O(log d √T) against O(√(dT)) for non-adaptive methods
  (see Limitations) [A4, A5, A6] (Sec. 4, p. 4).
- C8: AdaGrad is Adam with β1 = 0, β2 → 1 from below and an α t^(−1/2) stepsize, and only with the
  bias correction; without it β2 near 1 gives unbounded updates [] (Sec. 5, p. 5).
- C9: On MNIST logistic regression Adam converges about as fast as SGD with Nesterov momentum and
  faster than AdaGrad; on sparse IMDB features AdaGrad beats SGD momentum by a large margin and Adam
  converges as fast as AdaGrad [A7] (Sec. 6.1, pp. 5–6, Fig. 1).
- C10: On the MNIST MLP Adam progresses faster than the SFO quasi-Newton method in iterations and
  wall-clock time (SFO is 5-10x slower per iteration and fails to converge with dropout), and with
  dropout converges better than AdaGrad, RMSProp, SGD with Nesterov momentum and AdaDelta [A7]
  (Sec. 6.2, p. 6, Fig. 2).
- C11: In the VAE study, β2 close to 1 without bias correction is unstable, especially in the first
  epochs; the best results use small 1−β2 with correction, and Adam equals or beats RMSProp at every
  hyperparameter setting [A7] (Sec. 6.4, p. 8, Fig. 4).
- C12: On the CIFAR-10 CNN, Adam and AdaGrad are fast at first but Adam and SGD momentum later
  converge considerably faster than AdaGrad; Adam improves only marginally on SGD momentum, though
  it sets per-layer scales by itself [A7] (Sec. 6.3, p. 7, Fig. 3).
- C13: In that CNN, v̂ vanishes after a few epochs so ε dominates the denominator; v̂ is then a poor
  estimate of the cost's geometry, and reducing minibatch noise with the first moment is what speeds
  up [A7] (Sec. 6.3, p. 7).
- C14: AdaMax's update magnitude is bounded by α [] (Sec. 7.1, p. 9).

## Implementation notes

- A cheaper equivalent order: α_t = α √(1−β2^t)/(1−β1^t), θ ← θ − α_t m_t/(√v_t + ε̂) (source:
  Sec. 2, p. 2).
- That ε̂ is not the ε of Algorithm 1: matching the two needs ε̂ = ε √(1−β2^t), so library defaults
  may differ slightly (source: reader's derivation, Sec. 2, p. 2).
- The experiments' grid values and chosen stepsizes are not given, except the VAE's β1 in [0, 0.9],
  β2 in {0.99, 0.999, 0.9999} and log10 α in [−5, −1] (source: Sec. 6.4, p. 8).

## Limitations / open questions

- The regret analysis covers convex problems only; the neural-network results are empirical
  (Sec. 6.2, p. 6).
- Curves are single runs with no seeds or spread (reader's observation, Fig. 1, p. 6, Fig. 2, p. 7,
  Fig. 3, p. 7).
- The last term of the bound is divided by 2α(1−β1)(1−λ)² in Theorem 4.1 and 10.5, but by
  2αβ1(1−λ)² in the proof's last line (p. 4, p. 14, p. 15).
- Don't rely on C5-C7: Reddi, Kale and Kumar say this convergence proof is incorrect
  ([[reddi2018convergence#C8]]) and give, for any constant β1, β2 with β1 < √β2, a convex problem
  on which Adam keeps non-zero average regret ([[reddi2018convergence#C4]]). Their examples are
  proven for constant β1 only, not the decaying β1 of the theorem here (not re-checked here).
- Page 3 says "small value of β2" where its argument needs a small 1−β2 (β2 near 1); C4 uses that
  reading (reader's observation, Sec. 3, p. 3).
- All results are training cost, not test error (reader's observation, Sec. 6, pp. 5–8).

## Related

- related (our setting): Adam is the optimiser of our PPO trainer (`lib/gthrl/ppo.py`, with a
  configured ε and gradient-norm clipping). How C3, C4 and the convex bound C5 carry over to PPO's
  shifting data is untested; a GPU kernel of ours would need two extra values per parameter.
- related [[kakade2001natural]]: the natural gradient inverts the full Fisher matrix; Adam's v̂ is
  its diagonal approximation and is applied as an inverse square root (Sec. 5, p. 5).
- related [[andrychowicz2021matters]]: PPO ablations on Adam's learning rate, momentum and RMSProp
  ([[andrychowicz2021matters#C24]], [[andrychowicz2021matters#C25]]).
- related [[godbole2024playbook]]: advice on which Adam hyperparameters to tune at which budget
  ([[godbole2024playbook#C9]]).
- related [[agarwal2020optimistic]]: replacing DQN's optimiser with Adam raises the offline Atari
  median score a lot ([[agarwal2020optimistic#C8]]).
- related [[yang2021transfer]]: which of Adam's hyperparameters transfer across widths
  ([[yang2021transfer#C3]]).
- related [[mnih2016asynchronous]]: RMSProp with shared statistics in asynchronous deep RL.
- related [[vanhasselt2016magnitude]]: rescaling targets to keep update sizes steady, the problem
  Adam's gradient-scale invariance addresses per parameter.
- related [[bottou2018optimization]]: review of stochastic optimisation that places adaptive diagonal
  scalings among second-order-style methods and gives the SG rates to compare the regret bound with.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
