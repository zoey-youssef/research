---
id: diazortiz2026recurrent
title: "How recurrent networks learn from many patterns: a forward–backward dynamical mean-field theory"
authors: [Mauricio Diaz-Ortiz Jr, Christian Keup, Pietro Rotondo, Alessandro Ingrosso]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2612.24853
arxiv: 2612.24853
doi:
pdf_sha256: f3213c14c2802a7fc87ff80418896075f76c636ad8e617bad188237ba620a04f
tags: [recurrent-networks, mean-field, bayesian-learning, random-matrices, low-rank, statistical-mechanics]
area: maths-foundations
area2: memory
status: read
read: 2026-12-20
---

# How recurrent networks learn from many patterns: a forward–backward dynamical mean-field theory

<!-- Preprint (arXiv v1, 15 Dec 2026, 40 pages); no venue found (docs/intake.md "Venue lookup"). Theory paper
in statistical-mechanics style; the main text is read in full, the appendices for the statements the main
text relies on (derivations skimmed, not re-derived). -->

## TL;DR

Dynamical mean-field theory of Bayesian learning in recurrent nets with as many sequences as neurons: for
linear units one T×T backward covariance of back-propagated readouts, found by a forward-backward
self-consistency, predicts the learned low-rank structure and generalization; nonlinear units approximately.

## Problem

Dynamical mean-field theory (DMFT) describes random, untrained recurrent networks, and recent theories of
trained recurrent networks (Clark et al., Bauer et al.) hold only for a finite number of training sequences,
since their order parameters are PT×PT matrices that grow with P (Sec. I, pp. 1-2). With P comparable to the
number of neurons N, the fit to the data competes with the prior and reshapes the weights, and no analytic
description existed for recurrent networks (Sec. I, p. 1).

## Method

### Setup

- Leaky network of N neurons with fields h(t) = a·h(t-1) + (g̃/√N) J φ(h(t-1)) + U ξ(t), output
  y(t) = V·φ(h(t))/√N, leak 0 ≤ a < 1, g̃ = (1-a)g, trained on P sequences of T steps with N0-dimensional
  inputs; J, U, V are all trained (Eq. 1-2, Sec. II, pp. 2-3).
- Bayesian learning: standard Gaussian prior on all weights, Gaussian likelihood with noise variance 1/β;
  the posterior is the Gibbs distribution of the squared error plus L2 cost (Eq. 4-6, p. 3), the
  equilibrium of noisy gradient descent with weight decay (Sec. II, p. 3).
- Regime: N, N0, P → ∞ with fixed α = P/N0, fixed N0/N and fixed T (Sec. II, p. 3). Generalization error is
  the squared error on a new sequence averaged over the posterior (Eq. 7, p. 4).

### Architecture and sizes

- For linear units the output is a filter of earlier input fields with the back-propagated readouts
  w_k = (Aᵀ)^k V, A = aI + g̃J/√N (Eq. 8, p. 4). The order parameter is the T×T backward covariance
  Q_kk' = w_k·w_k'/N (Eq. 13, p. 4) and the kernel is K_Q (Eq. 14, p. 5).
- Partition function Z = (2π)^(-PT/2) E_{J,V} e^(-Ψ(Q)/2) with task energy Ψ(Q) (Eq. 15, p. 5). At large N
  the backward covariance maximises the entropy A(Q) minus Ψ(Q)/(2N) (Eq. 21-22, p. 6).
- Nonlinear units: each activity is split into mean, gain times field and a residual, with statistics from
  the untrained network, and the residual is replaced by Gaussian noise (fixed-data Gaussian equivalence,
  Eq. 27, pp. 10-12).
- Test sizes: N = 100-800, T = 4-16 (Fig. 3, Fig. 4, pp. 8-9).

### Objective

- The posterior energy E(J, U, V) of squared output error weighted by β plus half the squared L2 norms of
  the three weight matrices (Eq. 6, p. 3). The theory's objective is the saddle-point function of Eq. 22
  (p. 6).

### Training and compute

- Networks are not trained with SGD: they are sampled from the posterior by Hamiltonian Monte Carlo or the
  Metropolis-adjusted Langevin algorithm, with gradients from back-propagation through time, several chains
  per training set, half started from a maximum-a-posteriori network (App. F, pp. 35-36).
- Theory side: a quasi-Newton maximisation of Eq. 22 with automatic differentiation (App. F, p. 35).
- Hardware and run times are not stated.

### Design choices

- Integrating out the input weights, then averaging over J and V through the backward trajectories of
  single neurons (Sec. III, pp. 5-6): gives an order parameter whose size does not grow with P (C1, C2).
- Gaussian equivalence taken over the weights on the given data, not over random inputs (Sec. V, pp. 10-12;
  C11).
- Four tasks, each with a known elementary pole: single pulse, delayed recall, leaky integration,
  sequential MNIST (Sec. IV, pp. 6-7; C5-C9).

## Assumptions

- A1: Bayesian learning with a standard Gaussian prior on J, U, V and Gaussian output noise of variance 1/β
  (Eq. 4-5, p. 3).
- A2: Proportional regime, N, N0, P → ∞ with α = P/N0 and N0/N fixed and sequence length T fixed
  (Sec. II, p. 3).
- A3: Units are linear (Sec. III-IV, Sec. II, p. 2).
- A4: The random network is stable (g < 1), and the leak a lies in [0, 1) (Sec. II, p. 3).
- A5: For the exact finite-N law of Q, N ≥ T and g̃ ≠ 0 (App. A.5, p. 18).
- A6: Nonlinear units are replaced by their fixed-data Gaussian equivalent, with gains and residual
  statistics from the untrained network and residuals treated as Gaussian noise independent of the weights
  (Sec. V, pp. 10-12).
- A7: Generalization tests use teachers that are linear filters of one input direction, isotropic Gaussian
  inputs of variance 1/N0 (or downsampled 0/1 MNIST digits), and noise-free targets (Sec. IV, p. 6).
- A8: The trained networks compared with the theory are equilibrium posterior samples, not networks trained
  by gradient descent to a single solution (App. F, pp. 35-36).
- A9: The large-N theory takes the saddle point of Eq. 17 as dominant (reader's inference, Eq. 17-19, p. 5).

## Claims

- C1: For linear units, given the recurrent and readout weights, the outputs are Gaussian over the input
  weights with a kernel K_Q set by the T×T backward covariance Q alone, and the partition function
  is Z = (2π)^(-PT/2) E_{J,V} e^(-Ψ(Q)/2), exactly at any N and for any inputs and targets
  [A1, A3, A4] (Eq. 13-15, pp. 4-5).
- C2: At large N the learned Q maximises the entropy of the backward covariance minus Ψ(Q)/(2N); the entropy
  depends on the single-neuron backward process (Eq. 16), so that Q is fixed by a forward-backward
  self-consistency whose size does not depend on P [A1, A2, A3, A4, A9] (Eq. 16-22, pp. 5-6).
- C3: For linear units and N ≥ T the prior density of Q is exactly P_N(Q) ∝ (det Q)^(-(T+1)/2) e^(N A(Q)), a
  self-consistent Wishart law [A3, A4, A5] (Eq. 23, p. 6, App. A.5, p. 18).
- C4: After learning, the linear network's recurrent weights are a random part that keeps its prior law plus
  a structured part of rank at most T-1 whose eigenvalues are fixed by Q (the "learned eigenvalues") [A1,
  A2, A3, A4, A9] (Sec. IV, p. 7, App. B, pp. 24-25).
- C5: At large N a learned eigenvalue outside the unit disc appears as an outlier of J/√N, one inside the disc
  produces no eigenvalue of its own and is hidden in the random bulk, so outliers are not necessary for
  good generalization [A1, A2, A3, A4, A9] (Sec. IV, p. 8, App. B, p. 25).
- C6: In leaky integration at gains g = 0.4 and g = 0.9 the networks learn nearly the same backward covariance
  and reach the same generalization error, though the learned eigenvalue is an outlier at g = 0.4 and
  hidden in the bulk at g = 0.9 [A1, A2, A3, A4, A7, A8] (Sec. IV, p. 8, Fig. 4d, Fig. 4h, p. 9).
- C7: For the single pulse, sampled networks have an outlier pair near the teacher's poles at the positions
  the theory predicts for the same N, approaching the poles as α grows; the theory predicts the
  generalization error at every α, which with many patterns is well below the infinite-width limit and with
  few patterns at low temperature above it [A1, A2, A3, A4, A7, A8] (Sec. IV, p. 8, Fig. 4a, Fig. 4e,
  p. 9, Fig. 5b, p. 10).
- C8: In delayed recall learning the recurrence lowers the generalization error the most, by orders of
  magnitude at the largest α, because the random network's back-propagated readouts shrink at every step
  and learning restores them; the learned eigenvalues form a cluster around the multiple pole [A1, A2,
  A3, A4, A7, A8] (Sec. IV, p. 8, Fig. 4c, Fig. 4g, p. 9).
- C9: On the short sequential-MNIST task (N = 100, N0 = 98, T = 4) trained linear networks show no outliers,
  as the theory predicts; learning the recurrence improves generalization with few patterns and matches the
  infinite-width limit with many [A1, A2, A3, A4, A7, A8] (Sec. IV, p. 8, Fig. 4b, Fig. 4f, p. 9).
- C10: For the single pulse the leading learned eigenvalue leaves the unit disc at a threshold α_c that grows
  as 1/β at high temperature and saturates at low temperature (finite at zero temperature); the energy,
  Q and the generalization error are smooth through α_c, so it marks a change in the spectrum, not a phase
  transition [A1, A2, A3, A4, A7] (Sec. IV, pp. 9-10, Fig. 5c, p. 10).
- C11: For nonlinear units the theory follows the trained erf networks' generalization error closely, on the
  single-pulse task (error well below the infinite-width limit) and with inputs at every step (error at
  that limit); trained rectified-unit networks generalize better than predicted, and on sequential MNIST
  trained erf networks generalize better than the infinite-width limit, at which the theory stays
  [A1, A2, A6, A7, A8] (Sec. V, pp. 12-13, Fig. 8, p. 13).
- C12: In trained erf networks learning places a pair of outliers near the teacher's frequency in the spectrum
  of the effective recurrent matrix, as the theory predicts, the trained pair being somewhat closer to the
  bulk, and the trained gains φ1 are only slightly larger than their prior values [A1, A2, A6, A7, A8]
  (Sec. V, p. 12, Fig. 7, p. 12).
- C13: The linear theory contains the finite-P dynamical mean-field theory of Clark et al. and Bauer et al.
  (O(1) patterns, mean-field scaling) and the kernel renormalization of deep linear and one-hidden-layer
  networks as special cases, the latter with the renormalization scalars being ratios of variances of
  back-propagated readouts [A1, A3] (Sec. VI, pp. 12-14, App. C, pp. 28-32).
- C14: At T = 4, g = 0.9, β = 500, α = 4 with a single pulse, the recurrent theory's leading learned eigenvalue
  is -1.11 ± 1.87i against the teacher pole -1.11 ± 1.89i, whereas a shallow network with T outputs and a
  fixed scale matrix gives about -1.54 ± 0.63i, so the dependence of the scale matrix on Q is what lets the
  poles be learned [A1, A2, A3, A4, A7] (App. C.3, p. 32).
- C15: For a single pulse with a teacher defined in physical time, as the Euler step shrinks the predicted
  outliers stay at the teacher's poles and the predicted response and generalization error remain stable
  (the sampled networks are at two step sizes only) [A1, A2, A3, A4, A8] (App. E, pp. 33-34, Fig. 11,
  p. 35).

## Implementation notes

- Code is linked in the arXiv comment: github.com/aleingrosso/rnnbayes; no commit is given (source: arXiv
  abstract page comment, https://arxiv.org/abs/2612.24853).
- Sampling uses HMC and the Metropolis-adjusted Langevin algorithm, with step size adapted to a target
  acceptance rate during burn-in then frozen; a maximum-a-posteriori starting network comes from Adam on
  the energy (source: App. F, pp. 35-36).
- Erf units are erf(√π h/2) (unit slope at the origin), rectified units max(h, 0); default N = N0 = 100,
  T = 4, a = 0.5 (Δt = 0.5), g = 0.9, P = αN (source: App. D, p. 32).
- The teacher direction u* is a standard Gaussian draw normalised to ||u*||² = N0 in most figures
  (source: App. F, p. 35).
- Q is parametrised by the numbers that build the readouts one lag at a time, since Q itself becomes
  ill-conditioned at long sequences (source: App. F, p. 36).
- The number of chains, burn-in and recorded networks per figure are in App. F (source: App. F, pp. 35-36).

## Limitations / open questions

- The nonlinear theory is approximate: it keeps the gains and residual statistics of the untrained network,
  and the larger deviations for rectified units and on sequential MNIST point to learned changes of these
  statistics (Sec. VII, p. 14).
- The finite-N theory of trained networks is announced as "a forthcoming work" (Sec. VII, p. 14).
- Frozen input weights, patterns growing as N², and deep nonlinear networks are left as outlook
  (Sec. VII, p. 14).
- The regime is fixed T with N ≥ T; for N < T the backward covariance is singular and has no density,
  not treated (App. A.5, p. 18).
- Compared networks are posterior samples, so the results speak to Bayesian (equilibrium) learning rather
  than to a gradient-descent trajectory (Sec. II, p. 3, App. F, p. 35). Reader's note.
- Scales tested are small (N of 100-800, T up to 16); how the predictions hold at large T is not shown.
  Reader's note.
- Open question: how the learned structure and the hidden-in-bulk effect carry over to gated or
  nonlinear state-space models used in practice.

## Related

- related [[gu2022efficiently]]: the paper opens by noting that linear recurrences are at the core of modern
  state-space models (S4, LRU); S4's structured recurrence is the practical counterpart of the linear
  networks analysed here, though nothing in this theory is applied to it.
- related [[mei2018meanfield]]: a mean-field description of learning in two-layer networks, also a
  large-width statistical description of training, in a different regime (SGD dynamics, one hidden layer).
- related (our setting, untested): a possible lens for recurrent or state-space memory modules in our
  policies (which temporal structure the recurrence learns, spectrum outliers as a misleading probe); no
  experiment in our setting, and the theory covers Bayesian posterior samples, not trained policies.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
