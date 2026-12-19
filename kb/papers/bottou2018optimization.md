---
id: bottou2018optimization
title: Optimization Methods for Large-Scale Machine Learning
authors: [Léon Bottou, Frank E. Curtis, Jorge Nocedal]
year: 2018
venue: SIAM Review 2018
url: https://arxiv.org/abs/1606.04838
arxiv: 1606.04838
doi: 10.1137/16M1080173
pdf_sha256: 6d09a78cc225e29a10fcff75974692e1900810fb04222076bf69dfbbf35931d2
tags: [optimization, sgd, convergence-theory, second-order, natural-gradient, variance-reduction, survey]
area: maths-foundations
area2: training-tuning
status: read
read: 2026-12-17
---

# Optimization Methods for Large-Scale Machine Learning

## TL;DR

A review that argues why stochastic gradient (SG) beats batch methods at large scale, proves a
short convergence theory for a generalised SG (convex and nonconvex), and maps what might improve
on it: noise reduction, second-order and natural-gradient methods, momentum and sparse regularisers.

## Problem

Why SG has dominated large-scale learning where classical nonlinear optimisation falters, what its
guarantees are, and which directions could beat it (Sec. 1, pp. 3–4). Read the arXiv v3 of
February 2018; the page numbers below are its PDF pages.

## Method

### Setup

- Minimise F(w), the expected risk R(w) = E[f(w; ξ)] or the empirical risk over n examples
  (Eq. 3.1-3.6, pp. 14–15, Eq. 4.1, p. 21).
- Two case studies motivate it: sparse convex text classification and deep networks for speech and
  images (Sec. 2.1-2.2, pp. 4–9).

### Architecture and sizes

- Generalised SG: w ← w − α_k g(w_k, ξ_k), where g may be one sample's gradient, a mini-batch
  mean, or a mini-batch mean scaled by a positive definite H_k (Alg. 4.1, Eq. 4.2, p. 22).
- Noise reduction: growing batches, SVRG, SAGA, SAG and iterate averaging (Sec. 5, pp. 40–50).
- Second order: Hessian-free Newton-CG, stochastic L-BFGS, Gauss-Newton, natural gradient, and
  diagonal scalings including RMSProp, AdaGrad and batch normalisation (Sec. 6, pp. 50–68).
- Other: momentum, Nesterov acceleration, coordinate descent, and proximal, Newton and orthant
  methods for ℓ1 regularisation (Sec. 7, Sec. 8, pp. 68–82).

### Objective

- Guarantees are on the expected optimality gap (strongly convex F) or expected squared gradient
  norm (nonconvex F) (Sec. 4, pp. 25–34).
- Learning error splits into approximation, estimation and optimisation error, to be balanced within
  a time budget (Eq. 4.31-4.32, p. 35).

### Training and compute

- No benchmark suite: the authors argue from computational trade-offs and theory rather than
  experiments (Sec. 1, p. 4).
- One illustration: logistic regression on RCV1, batch L-BFGS against SG with stepsize 4, over 10
  epochs (Fig. 3.1, pp. 17–18).

### Design choices

- Fixed stepsize, then halve when progress stalls, or a diminishing schedule (C1-C3).
- Mini-batches for GPU use and easier stepsize choice, not as free extra step length (C7).
- Curvature information to fight ill-conditioning, at an overhead that mini-batches can amortise
  (C14, C15).

## Assumptions

- A1: F is continuously differentiable with an L-Lipschitz gradient (Sec. 4.1, p. 23).
- A2: F is bounded below on the region visited, each direction is one of sufficient descent in
  expectation, and its variance is at most M + M_V‖∇F‖² (Sec. 4.1, p. 24).
- A3: F is c-strongly convex (Sec. 4.2, p. 26).
- A4: The samples ξ_k are independent, or form a non-anticipating process (Sec. 4, p. 22).
- A5: Data is effectively unlimited and computing time is the limit, with error behaving like
  1/n + ε (Sec. 4.4, Eq. 4.34, pp. 34–36).
- A6: Mini-batch samples are drawn independently from the data distribution, each gradient unbiased
  with variance bounded by the same constant (Sec. 5.2, p. 43).
- A7: The model is a density or conditional-probability model fitted by log loss, and it approaches
  the true distribution near the optimum (Sec. 6.4, pp. 63–64).
- A8: Ω is convex, possibly nonsmooth, and its proximal step is defined (Sec. 8.1, pp. 74–76).
- A9: ∇F is coordinate-wise Lipschitz and the coordinate is drawn uniformly (Thm. 7.1, p. 72).
- A10: The illustration is one convex problem, RCV1 logistic regression, with the SG stepsize
  picked by repeated runs (Sec. 3.3, p. 17).

## Claims

- C1: With a fixed stepsize ᾱ ≤ μ/(L M_G), SG's expected optimality gap shrinks linearly to a
  neighbourhood of size ᾱLM/(2cμ) and no further in the bound [A1, A2, A3, A4]
  (Thm. 4.6, p. 26).
- C2: With α_k = β/(γ+k), β > 1/(cμ) and α_1 ≤ μ/(L M_G), the gap is at most ν/(γ+k), so O(1/k);
  overestimating c, hence too small a β, can make it extremely slow [A1, A2, A3, A4]
  (Thm. 4.7, pp. 28–29).
- C3: Halving the stepsize each time the gap nears its floor requires holding each stepsize about
  twice as long as the last, which gives an effective O(1/k) rate [A1, A2, A3, A4]
  (Sec. 4.2, pp. 27–28).
- C4: For nonconvex F and a fixed stepsize ᾱ ≤ μ/(L M_G), the average expected squared gradient
  over K steps is at most ᾱLM/μ + 2(F(w_1) − F_inf)/(Kμᾱ) [A1, A2, A4] (Thm. 4.8, p. 32).
- C5: For nonconvex F and stepsizes with Σα = ∞ and Σα² < ∞, the stepsize-weighted average expected
  squared gradient goes to zero, so its lim inf is zero; with a twice differentiable F and
  Lipschitz derivatives of ‖∇F‖² the limit is zero (Corollary 4.12) [A1, A2, A4] (Thm. 4.9, Thm.
  4.10, pp. 33–34).
- C6: Under a computing-time budget T with unlimited data, SG's best error scales as 1/T and batch
  gradient's as log(T)/T + 1/T, so SG learns better despite its slower optimisation rate [A3, A5]
  (Sec. 4.4, Table 4.1, pp. 36–37).
- C7: A mini-batch of size m, much smaller than n, divides the variance by m, and simple SG at stepsize ᾱ/m reaches a
  similar gap in about m times the iterations, the same total work; the stepsize bound means one
  cannot always scale the stepsize up by m, though batches pay off through hardware parallelism
  [A1, A2, A3, A4] (Sec. 4.2, pp. 30–31).
- C8: SG attains, up to constants, the Ω(1/k) lower bound for any method using noisy gradients on
  strongly convex functions [A3] (Sec. 4.4, p. 37).
- C9: If the gradient variance decreases geometrically, SG with a fixed stepsize ᾱ ≤ min{μ/(Lμ_G²),
  1/(cμ)} (Eq. 5.2) converges linearly [A1, A2, A3] (Thm. 5.1, pp. 41–42).
- C10: Growing the mini-batch geometrically as ⌈τ^(k−1)⌉, 1 < τ ≤ (1 − ᾱcμ/2)⁻¹, with ᾱ satisfying
  Eq. 5.2, reaches an ε-accurate point in O(1/ε) sample gradients, the same order as SG [A1, A2,
  A3, A6] (Thm. 5.3, pp. 43–44).
- C11: SVRG, SAGA and SAG converge linearly in (n + κ) log(1/ε) time, which grows with n, so for
  very large n they cannot beat SG; they may be better when the condition number κ far exceeds n
  [A3] (Sec. 5.3.3, p. 49).
- C12: With stepsizes O(1/k^a), a in (1/2, 1), the averaged iterates reach O(1/k) in expected
  squared distance to the minimiser, in certain cases with a constant that no matrix rescaling can
  improve [A3] (Sec. 5.4, p. 49).
- C13: No scaling matrix makes stochastic iterations faster than sublinear, but if it tends to the
  inverse Hessian at the optimum the constant no longer depends on the conditioning
  [A3] (Sec. 6.2.1, p. 56).
- C14: One stochastic L-BFGS step with memory 5 costs about 20 times a one-sample SG step, but the
  overhead is marginal with mini-batches, which should be at least 20 or 50 [] (Sec. 6.2.1, p. 57).
- C15: Hessian estimates tolerate more noise than gradients, so subsampled Hessian-free Newton can
  cost about as much per step as SG; it is recommended only when the gradient batch is large
  [] (Sec. 6.1.1, pp. 53–54).
- C16: The Gauss-Newton matrix is positive semidefinite even where the Hessian is indefinite, and
  equals it where the least-squares residual is zero [] (Sec. 6.3, pp. 59–60).
- C17: As the model approaches the true distribution the Fisher matrix approaches the Hessian, so
  natural gradient and Newton behave very similarly near the optimum [A7] (Sec. 6.4, p. 64).
- C18: The generalised Gauss-Newton matrix for log loss would equal the Hessian if its expectation
  were taken under the model's distribution rather than the training sample [A7] (Sec. 6.4, p. 64).
- C19: A diagonal Gauss-Newton scaling typically speeds up convergence over SG only about threefold,
  a rule of thumb reported from earlier work on one kind of network [] (Sec. 6.5, p. 65).
- C20: In stochastic settings acceleration can at best improve constants, not the rate, and
  theoretical guarantees for momentum are elusive [] (Sec. 7.1, Sec. 7.2, pp. 69–70).
- C21: Randomised coordinate descent with stepsize 1/L̂ converges linearly with factor 1 − c/(dL̂)
  [A3, A9] (Thm. 7.1, p. 72).
- C22: The proximal gradient method with α ≤ 1/L converges linearly with factor 1 − αc, as gradient
  descent does without the regulariser [A1, A3, A8] (Thm. 8.1, p. 75).
- C23: SG is hard to distribute efficiently because it touches the shared parameters very often, so
  methods with costlier steps gain ground on parallel and distributed hardware
  [] (Sec. 4.5, p. 38, Sec. 9, p. 82).
- C24: On RCV1 logistic regression SG with a fixed stepsize lowers empirical risk far faster than
  batch L-BFGS over the first 10 epochs; given more epochs the batch method would eventually pass it
  [A10] (Sec. 3.3, Fig. 3.1, pp. 17–19).

## Implementation notes

- Unbiased estimates scaled by a positive definite H_k, uncorrelated with g and with eigenvalues in
  a fixed positive interval, still satisfy A2 (source: Sec. 4.1, p. 24).
- For an adaptive batch size, grow it when the sample variance estimate φ exceeds χ²‖g‖², with a
  geometric schedule as a backstop (source: Eq. 5.12, p. 45).
- Stochastic L-BFGS should compute both gradients of a displacement pair on the same sample, or use
  a subsampled Hessian-vector product every 10 or 20 steps (source: Sec. 6.2.2, pp. 57–58).
- Regularise a Gauss-Newton matrix with a multiple of the identity (source: Sec. 6.3, p. 60).

## Limitations / open questions

- Deliberately few experiments: claims about practice rest on argument and cited work
  (Sec. 1, p. 4).
- All rates shown are for strongly convex F, or gradient norms for nonconvex F (Inset 4.2, p. 25).
- Asymptotic results leave a large gap to practice: the needed constants are rarely known
  (Sec. 4.5, p. 37).
- Parallel and distributed computing is barely treated (Sec. 9, p. 82).
- Open question: in on-policy RL such as PPO the data distribution moves with w and A2's constants
  may not exist; which of C1-C7 survive that?

## Related

- related (our setting): background for the stepsize and mini-batch choices of our PPO training
  (`lib/gthrl`). Its rates assume a fixed data distribution, which on-policy PPO lacks, so their use
  there is untested; nothing in it is specific to games, long-horizon memory or graphics.
- related [[kingma2015adam]]: the adaptive diagonal method the review cites next to RMSProp and
  AdaGrad; Adam's convex regret bound complements C1-C2.
- related [[kakade2001natural]]: the natural gradient of Sec. 6.4 applied to policy gradients, with F
  not approaching the Hessian there, where no log-loss fit is being made
  ([[kakade2001natural#C6]]).
- related [[godbole2024playbook]]: the practice side of C7: choose the batch size for training time,
  not validation performance ([[godbole2024playbook#C2]]).
- related [[mnih2016asynchronous]]: lock-free asynchronous updates, the relaxed-synchronisation SG of
  Sec. 4.5, in deep RL.
- related [[zecchina2026spin]]: a statistical-physics account of which solutions algorithms reach
  in nonconvex problems, where this review only guarantees small gradients (C4, C5).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
