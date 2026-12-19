---
id: jordan1998variational
title: "The Variational Formulation of the Fokker-Planck Equation"
authors: [Richard Jordan, David Kinderlehrer, Felix Otto]
year: 1998
venue: SIAM Journal on Mathematical Analysis 29(1):1-17, 1998
url: https://doi.org/10.1184/R1/6480020
arxiv:
doi: 10.1137/S0036141096303359
pdf_sha256: 8efddcce32d0b51c8d0b3d8c15bd9c16f37d65b817c3675fc0c50ffc631c9c21
tags: [fokker-planck, wasserstein, optimal-transport, gradient-flow, free-energy, diffusion, langevin, theory]
area: maths-foundations
area2:
status: read
read: 2026-12-17
---

# The Variational Formulation of the Fokker-Planck Equation

<!-- Version read: the authors' preprint, Carnegie Mellon Center for Nonlinear Analysis Research Report
No. 96-NA-008 (May 1996), from CMU's repository; the journal version (SIAM J. Math. Anal. 29(1):1-17) was
not read and may differ. Page references are PDF pages of the report (printed page + 4). -->

## TL;DR

The density of a noisy particle sliding downhill in a potential is shown to follow steepest descent of
a free energy (energy minus temperature times entropy), distance measured by optimal transport: a
step-by-step minimisation that converges to the Fokker-Planck equation as the step shrinks.

## Problem

A particle that is pushed downhill by a potential and shaken by random noise has an uncertain
position; the Fokker-Planck equation says how the probability density of that position changes in time
(Sec. 2, pp. 7-8). The free energy of the density was already known to never increase along solutions
and to be smallest at the long-run (Gibbs) density (Sec. 1, p. 5, Sec. 2, pp. 8-9). What was missing
was whether the equation is itself a steepest descent of that energy, which needs a way to measure
distance between densities (Sec. 1, pp. 5-6).

## Method

### Setup

- The equation: ∂ρ/∂t = div(ρ∇Ψ) + β⁻¹Δρ with initial density ρ⁰, potential Ψ ≥ 0 on Rⁿ and β > 0, an
  inverse temperature (Eq. 2, p. 7).
- The same motion as a single random path: dX = -∇Ψ(X) dt + √(2β⁻¹) dW, W a standard Wiener process
  (Brownian noise); ρ(t) is the density of X(t) (Eq. 3, p. 8).
- If Ψ satisfies appropriate growth conditions, among them that exp(-βΨ) has a finite integral Z, the
  unique stationary density is the Gibbs density Z⁻¹ exp(-βΨ) (Eq. 4, p. 8).
- Free energy F(ρ) = E(ρ) + β⁻¹S(ρ), with E = ∫Ψρ and S = ∫ρ log ρ (S is minus the entropy); the
  Gibbs density minimises F (Eq. 5-7, pp. 8-9).
- Wasserstein distance d of order two: d² is the least mean squared distance |X - Y|² over all joint
  distributions of X and Y with the two given densities, i.e. the cheapest way to move one pile of
  probability onto the other (Eq. 8, Eq. 10, pp. 9-10).

### Architecture and sizes

- The scheme: from ρ⁽⁰⁾ = ρ⁰, ρ⁽ᵏ⁾ is the density in K that minimises ½ d(ρ⁽ᵏ⁻¹⁾, ρ)² + h F(ρ), where
  h is the time step and K the probability densities on Rⁿ with finite second moment (Eq. 13, p. 11).
- ρ_h(t) holds ρ⁽ᵏ⁾ constant on [kh, (k+1)h) (Sec. 5, p. 15).

### Objective

- One step trades staying close to the previous density (½d²) against lowering the free energy (hF)
  (Eq. 13, p. 11). For pure diffusion (Ψ = 0, β = 1) it is ½d² + h∫ρ log ρ (Eq. 1, p. 6).

### Training and compute

- none

### Design choices

- Time-discrete formulation: the authors know of no metric tensor inducing d, so "steepest descent"
  is given its meaning through the discrete scheme (C6) (Sec. 1, p. 6).
- Wasserstein distance instead of the L² distance: the L² scheme describes the heat equation as
  descent of the Dirichlet integral ½∫|∇ρ|², the Wasserstein one as descent of ∫ρ log ρ, which ties
  diffusion to entropy (C7) (Sec. 1, pp. 6-7).
- Proof device: perturb the minimiser by moving its mass along a smooth vector field, which gives a
  discrete-time weak form of the equation (C4) (Sec. 5, pp. 16-18).

## Assumptions

- A1: The drift is minus the gradient of a smooth potential Ψ ≥ 0 with |∇Ψ(x)| ≤ C(Ψ(x) + 1) for a
  constant C (Sec. 1, Sec. 4, Eq. 11-12, p. 5, p. 10).
- A2: The noise is the same in every direction and place, with a constant β > 0 (Sec. 2, Eq. 2-3,
  pp. 7-8).
- A3: The state is all of Rⁿ and densities have finite second moment (the set K) (Sec. 4, p. 11).
- A4: The initial density has finite free energy F(ρ⁰) (Sec. 5, p. 15).

## Claims

- C1: For every ρ⁰ in K, each step of the scheme (13) has one and only one solution [A1, A2, A3]
  (Sec. 4, pp. 11-14).
- C2: Every density in K with second moment M has ∫ρ log ρ ≥ -(n/2) log(2πeM/n), so its entropy is at
  most that of the Gaussian with the same second moment [A3] (Sec. 4, Eq. 29, pp. 14-15).
- C3: As h → 0, ρ_h(t) converges weakly in L¹(Rⁿ) for every t > 0 to the unique smooth solution of the
  Fokker-Planck equation that tends to ρ⁰ in L¹ as t → 0 and whose second moment and energy stay
  bounded on finite time intervals [A1, A2, A3, A4] (Sec. 5, Eq. 30-33, pp. 15-16).
- C4: The minimiser of one step satisfies a discrete-time weak form of the equation, with error at
  most ½ sup|∇²ζ| d(ρ⁽ᵏ⁻¹⁾, ρ⁽ᵏ⁾)²/h (written for β = 1) for every smooth compactly supported test function ζ [A1, A2, A3]
  (Sec. 5, Eq. 40-41, pp. 17-18).
- C5: Along the scheme, the sum over N steps of d²/(2h) plus F(ρ⁽ᴺ⁾) is at most F(ρ⁰), so the free
  energy never rises from one step to the next [A1, A2, A3, A4] (Sec. 5, Eq. 46, p. 19).
- C6: The Fokker-Planck dynamics may be regarded as a gradient flux, or steepest descent, of the free
  energy F with respect to the Wasserstein metric, in the sense that the time-discrete minimising
  scheme converges to it: as far as the authors know, d is not induced by a metric tensor
  [A1, A2, A3, A4] (Abstract, Sec. 1, pp. 5-6).
- C7: With constant Ψ (the heat equation), the scheme shows diffusion to be steepest descent of
  ∫ρ log ρ, i.e. steepest ascent of the Gibbs-Boltzmann entropy, in the Wasserstein metric [A2, A3, A4]
  (Sec. 1, Eq. 1, pp. 6-7).
- C8: ρ_h also converges strongly in L¹((0,T)×Rⁿ) for all finite T (stated as a remark, without
  proof) [A1, A2, A3, A4] (Sec. 5, p. 16).
- C9: With appropriate changes to the scheme, an analogous convergence result holds for a
  time-dependent β (stated, not proved) [A1, A3, A4] (Sec. 5, p. 16).

## Implementation notes

- The paper gives no numerical method for solving a step; each step is an optimisation over densities
  that also needs a Wasserstein distance (source: Sec. 4, Eq. 13, p. 11).
- Computing it in practice needs a discretisation or particle approximation and an approximate
  transport solver, for instance entropy-regularised transport; this is the reader's inference
  (source: assumption).
- The proof sets β = 1 for notation only (source: Sec. 5, p. 16).

## Limitations / open questions

- Only gradient drifts are covered; a drift with a rotating part is outside the result (Sec. 1, p. 5).
- The regularity and uniqueness steps of the proof are sketched or called fairly classical (Sec. 5,
  pp. 21-24).
- The authors plan to study metastability and hysteresis with this view later (Sec. 1, p. 7).
- Open question (reader): the theorem gives no convergence rate in h.
- Open question (reader): A1 excludes potentials that grow much faster than exponentially, such as
  exp(|x|²); does the scheme still converge for them?

## Related

- related [[gladstone2026energy]]: it adds Langevin noise to gradient steps on a learned energy; this
  paper describes how the density of such noisy descent (in continuous time) evolves.
- related [[alonso2024diffusion]]: a diffusion world model, the family of models built on noising
  processes whose densities obey equations of this kind; this paper says nothing about generative
  models or sampling from them.
- related: Cuturi 2013 (cuturi2013sinkhorn, not on main yet) computes entropy-regularised transport
  distances, one way the distance in each step could be approximated.
- related (our setting): none (a judgement, untested). Nothing here concerns agents from pixels, PPO, memory,
  GPU kernels or splats; the free energy (energy minus temperature times entropy) has the same shape
  as maximum-entropy RL objectives, but the paper draws no link to RL.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
