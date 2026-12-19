---
id: mei2018meanfield
title: "A Mean Field View of the Landscape of Two-Layers Neural Networks"
authors: [Song Mei, Andrea Montanari, Phan-Minh Nguyen]
year: 2018
venue: PNAS 2018
url: https://arxiv.org/abs/1804.06561
arxiv: 1804.06561
doi: 10.1073/pnas.1806579115
pdf_sha256: 9728a2be8430c21f7b6efd661d507f0ad4b630fecc3755ebc9c908e870b7d435
tags: [theory, mean-field, sgd-dynamics, optimal-transport, two-layer-networks]
area: maths-foundations
area2: training-tuning
status: read
read: 2026-12-17
---

# A Mean Field View of the Landscape of Two-Layers Neural Networks

## TL;DR

Treats the units of a very wide two-layer network as particles: one-pass SGD then follows a PDE on
the distribution of their parameters, independent of width. Uses it to prove near-optimal
convergence for Gaussian toy problems and for noisy SGD, and builds a case where SGD fails.

## Problem

Training a neural network is a non-convex problem, and it was not understood whether SGD reaches a
global optimum, because there are no bad local minima or because SGD avoids them (Abstract, p. 1).
Earlier analyses depended delicately on the choice of activation and data distribution
(Sec. 1, p. 3).

## Method

The arXiv version read here (v2) holds the main text (pp. 1-16) and the supplementary
information, proofs and experiment details (pp. 19-103).

### Setup

- Network: y(x) = (1/N) times the sum over N units of σ*(x; θ_i), θ_i in R^D; data (x, y) drawn
  i.i.d.; square loss (Eq. 1, Sec. 1, p. 3).
- One-pass SGD: each example is used once; noisy SGD adds Gaussian noise and an L2 penalty
  (Eq. 3, p. 3, Eq. 11, p. 6).
- The population risk depends on the units only through their empirical distribution ρ; in the
  infinite-width limit it becomes R(ρ), a convex function of ρ built from V(θ) (how a unit fits
  the labels) and U(θ, θ') (how two units overlap) (Eq. 4-5, p. 4).

### Architecture and sizes

- Two layers: one hidden layer, mean-field 1/N output scaling (Eq. 1, p. 3).
- Simulations use N = 800 with feature dimension d from 5 to 320; for example d = 40 for the
  distribution plot and d = 320, s0 = 60 for the ReLU variable-selection problem (Fig. 1, p. 7,
  Fig. 3, p. 10, Fig. 11.5, p. 96).

### Objective

- Limit dynamics, "distributional dynamics": ∂t ρ = 2ξ(t) ∇·(ρ ∇Ψ), with Ψ(θ; ρ) = V(θ) +
  ∫U(θ, θ') ρ(dθ'); it is the gradient flow of R in the Wasserstein (optimal transport) metric
  (Eq. 7-10, p. 5).
- With noise, a diffusion term (1/β)Δρ is added and the flow minimises a free energy: half the
  L2-penalised risk minus entropy/β (Eq. 12, Sec. 1.1, p. 6).

### Training and compute

- Simulations: step size ε ξ(t) with ξ = 1 or t^(-1/4), up to about 10^7 SGD iterations, one run
  per plotted point; the reduced PDEs are solved by moving J = 400 (or 1) point masses
  (Sec. 11.1.1, pp. 91-92, Sec. 11.1.2, p. 95). Hardware and run time are not stated.

### Design choices

- Exploit symmetry of the data: for rotation-invariant inputs the PDE reduces to one variable,
  the norm of a unit's weights, which finite-width dynamics cannot do (Sec. 1.1, p. 5) (C4).
- Remove the output weight and offset in the Gaussian examples to isolate effects; a ReLU version
  with both is simulated, not proved (Sec. 2.3, p. 10) (C12).

## Assumptions

- A1: A two-layer network whose output is the average, 1/N times the sum, of its N units
  (Eq. 1, p. 3)
- A2: Square loss (Sec. 1, p. 3)
- A3: SGD with i.i.d. examples that are never revisited, from a fixed data distribution
  (Sec. 1, p. 3)
- A4: Step size ε ξ(kε) with ξ bounded, Lipschitz, with divergent integral (Sec. 3, p. 12)
- A5: Bounded activation with sub-Gaussian gradient, and bounded labels (Sec. 3, p. 12)
- A6: The gradients of V and U are bounded and Lipschitz (Sec. 3, p. 12)
- A7: V and U are four times continuously differentiable, and U's derivatives in its first
  argument up to order four are uniformly bounded (Sec. 3.1, p. 13)
- A8: Noisy SGD: added Gaussian noise at finite inverse temperature β and an L2 penalty λ
  bounded away from 0 and infinity (Thm. 4, Thm. 5, p. 14)
- A9: Far more units than parameters per unit (N ≫ D) and a small step (ε ≪ 1/D) (Sec. 1.1, p. 5)
- A10: The data are two equally likely zero-mean Gaussian classes differing in variance, in all
  directions or in a subspace of dimension γd (Sec. 2.1, p. 6, Sec. 2.2, p. 9)
- A11: Activation σ(<w,x>) with a bounded monotone σ meeting conditions S0-S4 (the paper's
  piecewise-linear sigmoid does), no output weight or offset (Sec. 8, p. 47)
- A12: The input dimension d is large enough, and weights start i.i.d. with random direction and
  a radius law that has a bounded density and limit risk below 1 (Thm. 1, p. 9)
- A13: The optimum of R is attained, or approached, by distributions with bounded
  self-overlap ∫U(θ, θ) ρ(dθ) (Prop. 1, p. 12)
- A14: V and U are twice differentiable with bounded gradient and bounded continuous Hessian
  (Thm. 6, p. 15)

## Claims

- C1: The best N-unit risk is within K/N of the best risk over all parameter distributions, where
  K bounds the self-overlap [A1, A2, A13] (Prop. 1, Eq. 16, p. 12)
- C2: SGD's empirical parameter distribution converges to the PDE solution almost surely when
  N → ∞, ε → 0, N/log(N/ε) → ∞ and ε log(N/ε) → 0; for ε ≤ 1 the risk gap up to time T is
  ≤ C e^(C·T) sqrt(max(1/N, ε)) (sqrt(D + log(N/ε)) + z) with probability 1 − e^(−z^2); the same
  holds for noisy SGD when β ≥ 1, λ ≤ 1 and the start is sub-Gaussian
  [A1, A2, A3, A4, A5, A6] (Thm. 3, Eq. 18-19, pp. 12-13)
- C3: Hence the dynamics are essentially unchanged as N grows beyond D: if the PDE reaches near
  the optimum in a time independent of D, about O(D) samples suffice whatever N
  [A1, A2, A3, A4, A5, A6, A9] (Sec. 1.1, p. 6, Sec. 4, p. 15)
- C4: Isotropic Gaussians: for d ≥ d0, N ≥ C0 d and ε in [1/N^10, 1/(C0 d)], SGD's risk is within
  η of optimal for steps k in [T/ε, 10T/ε] with probability ≥ 1 − δ, so O(d) samples suffice,
  independent of N; the dependence of T on η is not given
  [A1, A2, A3, A10, A11, A12] (Thm. 1, p. 9)
- C5: The same holds when the classes differ only in a subspace of dimension γd: SGD
  reaches near-optimal risk with O(d) samples
  [A1, A2, A3, A10, A11, A12] (Thm. 2, p. 9)
- C6: Along the noiseless PDE the risk never increases, and a distribution is a fixed point iff it
  sits where ∇Ψ = 0; this set can be larger than the set of global optima [A1, A2, A6]
  (Prop. 2, p. 13)
- C7: With noise and λ > 0 the free energy has a unique minimiser, the PDE converges to it from
  any start with finite free energy, and its risk is at most the best N-unit risk plus C·D/β
  [A1, A2, A4, A5, A6, A7, A8] (Thm. 4, Eq. 22-23, p. 14)
- C8: Noisy SGD therefore reaches within η of the best L2-penalised risk when β ≥ KD, in a time T
  independent of N but possibly depending on D and the data, provided N and 1/ε are at least
  C0 e^(C0·T) D and ε ≥ 1/N^10, so the required width grows exponentially with T (the authors'
  reading of the proof suggests T = e^(O(D)) in general)
  [A1, A2, A3, A4, A5, A6, A7, A8] (Thm. 5, Eq. 25, p. 14)
- C9: A point mass at θ* is fixed iff ∇V(θ*) + ∇1U(θ*, θ*) = 0, and if the Hessian there is
  positive definite, starts supported near θ* converge to it exponentially fast
  [A1, A2, A14] (Thm. 6, p. 15)
- C10: A fixed point with a point mass at a saddle (Hessian with a negative eigenvalue and none
  zero, plus two level-set conditions) cannot be the limit from a start with bounded density
  [A1, A2, A14] (Thm. 7, p. 15)
- C11: Simulated SGD matches the PDE predictions closely for the Gaussian examples, and in the
  ReLU case up to about 10^6 iterations, with less discrepancy for larger s0, d and N
  [A1, A2, A3, A10] (Sec. 2, p. 8, Sec. 11.2, p. 99)
- C12: With ReLU units, output weights and offsets (d = 320, s0 = 60, N = 800) SGD reaches very
  small risk on the subspace problem after long plateaus, as the reduced PDE predicts
  [A1, A2, A3, A10] (Sec. 2.3, p. 10, Fig. 3, p. 10)
- C13: SGD can fail: with a non-monotone activation on the isotropic problem (d = 320, N = 800,
  Δ = 0.5), initial scale κ = 0.4 reaches low risk while κ = 0.1 collapses the weights to near
  zero with error rate 0.5, chance level [A1, A2, A3, A10] (Sec. 2.4, p. 11, Sec. 11.3, p. 102)
- C14: For d = 20, 40, 80, 160 and infinity, the uniform distribution on one sphere is a global
  optimum for Δ in [0.08, 0.38], [0.03, 0.42], [0.02, 0.45], [0.0, 0.46] and [0, 0.47] (found
  numerically); no such Δ was found at d = 5 or 10 [A1, A2, A10, A11] (Table 1, p. 97)

## Implementation notes

- The piecewise-linear activation is −2.5 below t = 0.5, 7.5 above t = 1.5, linear between
  (source: Sec. 2.1, p. 7)
- The failing activation is −2.5 below 0, −4 at 0.5, 7.5 above 1.5, linear between
  (source: Sec. 11.3, p. 99)
- Figure 2 runs use N = 800, ε = 3e-3, ξ = t^(-1/4), start N(0, 0.4^2/d I), risk estimated on
  10^4 samples at iteration 10^7 (source: Sec. 11.1.2, p. 95)

## Limitations / open questions

- The error bound grows as e^(C·T), so it helps only when the PDE converges quickly
  (Sec. 3, p. 13)
- The authors call the examples unrealistic: very simple data and a chosen activation
  (Sec. 2, p. 6)
- No general convergence result for noiseless SGD (Sec. 3, p. 13)
- Other loss functions are treated only heuristically (App. B, p. 103)
- ReLU is unbounded, so the general theorems' bounded-activation condition does not cover the
  ReLU experiment (reader's inference from A5 and Sec. 2.3, p. 10)
- Only one hidden layer; nothing is claimed for deep or convolutional networks (reader's note)

## Related

- related [[barron1993universal]]: the same one-hidden-layer network, asked a different question: that
  paper shows good weights exist, this one asks whether SGD reaches them.
- related (our setting): none concrete (untested). One hidden layer, a fixed data distribution and
  each example used once exclude PPO from pixels, which revisits correlated, policy-dependent data
  with deep nets. A loose analogy to Gaussian splatting (many similar units, loss as a function of
  their distribution) is the reader's; splat compositing is not the plain average the theory needs.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
