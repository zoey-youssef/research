---
id: neal2011hamiltonian
title: MCMC using Hamiltonian dynamics
authors: [Radford M. Neal]
year: 2011
venue: Handbook of Markov Chain Monte Carlo 2011 (Chapman & Hall/CRC), chapter 5
url: https://arxiv.org/abs/1206.1901
arxiv: 1206.1901
doi: 10.1201/b10905-6
pdf_sha256: 0582743db6913dd05ef7204a76fcd041fffdd86a7ca6c9580fb0fd5fdbf19f13
tags: [monte-carlo, mcmc, hamiltonian-monte-carlo, sampling, symplectic-integration]
area: maths-foundations
area2:
status: read
read: 2026-12-17
---

# MCMC using Hamiltonian dynamics

## TL;DR

A tutorial on Hamiltonian (hybrid) Monte Carlo: simulate frictionless motion on the negative log
density to propose far-away samples that are still often accepted. Covers tuning, why it scales with
dimension better than random walks, and variants.

## Problem

Markov chain Monte Carlo (MCMC) draws samples from a distribution by moving a point around so that,
in the long run, it visits each region in proportion to its probability. Simple methods take small
random steps and so wander like a random walk, exploring slowly (Sec. 1, p. 2, Sec. 3.3, p. 18).
Hamiltonian Monte Carlo (HMC) uses gradient information and an auxiliary momentum to travel
consistently in one direction (Sec. 1, p. 2). The chapter is a review by the author who brought HMC
to statistics, and argued it was under-appreciated (Sec. 1, p. 2).

## Method

### Setup

- Input: a density on R^d, known up to a constant, with the gradient of its log computable
  (Sec. 3.2, p. 11). Output: a Markov chain of states whose long-run distribution is that density.
- "Position" q is the variable of interest, potential energy U(q) = −log density; "momentum" p is
  drawn afresh each iteration with kinetic energy K(p) = pᵀM⁻¹p/2; H = U + K (Sec. 2.1, p. 3, p. 4,
  Sec. 3.1, p. 11).

### Architecture and sizes

- One iteration: (1) draw p from a zero-mean Gaussian with covariance M; (2) run L leapfrog steps of
  size ε, negate p, and accept the end point with probability min(1, exp(−H(q*,p*) + H(q,p))),
  else stay (Eq. 3.6, Sec. 3.2, p. 12).
- Leapfrog: half step on p, full step on q, half step on p (Eq. 2.28-2.30, Sec. 2.3, p. 8). R code
  is given (Fig. 2, p. 14).

### Objective

- Not an optimisation: the goal is samples from exp(−U(q)); the momentum distribution and L, ε, M
  only change efficiency (Sec. 3.2, p. 12).

### Training and compute

- none

### Design choices

- Leapfrog rather than Euler: it preserves volume exactly and is reversible, so no Jacobian term is
  needed in the acceptance probability (C1, C2) (Sec. 2.3, p. 8, p. 10).
- Randomise ε or L to avoid near-periodic trajectories (C3, C6).
- Rescale or transform variables using an estimated covariance to widen the usable stepsize (C7)
  (Sec. 4.1, p. 22).
- Variants: constraints by bouncing off walls, splitting the Hamiltonian (partial analytic
  solutions, cheap versus expensive energy terms, data subsets), the one-step Langevin method,
  partial momentum refreshment, windows of states, approximate trajectories, short-cut and
  tempered trajectories (Sec. 5, p. 33, Sec. 5.1-5.7, pp. 33-48).

## Assumptions

- A1: The target is a continuous distribution on R^d whose log density has a gradient computable
  almost everywhere; variables with constraints need the bouncing modification (Sec. 3.2, p. 11,
  Sec. 5.1, pp. 36-37).
- A2: The momentum is Gaussian and independent of q, and trajectories use a reversible,
  volume-preserving integrator such as leapfrog, with exact H in the accept step (Sec. 3.2, p. 12,
  Sec. 5.5, p. 44).
- A3: The stepsize is below the stability limit of the leapfrog integrator (Sec. 4.2, p. 24).
- A4: The scaling analysis takes dimension growing by adding independent replicas of variables,
  finite variance of each one's energy error, and sampling at equilibrium (Sec. 4.4, p. 27, p. 30).
- A5: The worked comparisons are multivariate Gaussians (Sec. 3.3, p. 15, p. 16, p. 19).
- A6: The stability analysis is for a quadratic Hamiltonian (a Gaussian target) (Sec. 4.2, p. 24).
- A7: The momenta are transformed to match any linear transformation of the position variables
  (Sec. 4.1, p. 21).

## Claims

- C1: Exact Hamiltonian dynamics is reversible, keeps H constant, and preserves volume in (q, p)
  space [] (Sec. 2.2, pp. 4-6).
- C2: Leapfrog preserves volume exactly and is reversible; its error after a fixed time is of order
  ε², against order ε for Euler's method and its modified form; Euler's method can also diverge
  where leapfrog with a stable stepsize does not [A3] (Sec. 2.3, pp. 7-10, Fig. 1, p. 9).
- C3: HMC leaves the target distribution invariant and is typically ergodic, but trajectories that
  are (near) periodic can stop it exploring; choosing ε or L at random from a small interval fixes
  this [A1, A2] (Sec. 3.2, p. 13, p. 15).
- C4: On a 2D Gaussian with correlation 0.98, HMC (L = 20, ε = 0.18) rejects 0.09 of proposals and
  random-walk Metropolis (proposal sd 0.18) 0.37; reaching a nearly independent point takes the
  random walk about 100 accepted steps, and HMC's advantage is about the ratio of the largest to the
  smallest standard deviation, here about 10, though a random walk with proposal sd 2.0 (acceptance
  0.06) is about as efficient in this case, tightly constrained in only one direction [A5]
  (Sec. 3.3, pp. 17-19).
- C5: On a 100-dimensional Gaussian with standard deviations 0.01 to 1.00, at near-optimal settings
  (1000 iterations; random-walk steps counted 150 to one), HMC with L = 150 rejects 0.13 against
  0.75, and its errors in the estimated means are about 10 times smaller except for the narrowest
  variables [A5] (Sec. 3.3, p. 19, p. 21, Fig. 7, p. 20).
- C6: With the stepsize fixed at 0.013 in that example, variables with standard deviation near 0.31
  or 0.62 move slowly, because 150 steps make nearly a full or half cycle for them [A5] (Sec. 3.3,
  p. 21).
- C7: HMC and random-walk Metropolis are unaffected by rotating the variables when momenta or
  proposals are rotationally symmetric, unlike Gibbs sampling; Gibbs sampling is unaffected by
  rescaling and HMC is not, unless the kinetic energy is transformed to match [A7] (Sec. 4.1,
  p. 22).
- C8: For a Gaussian of standard deviation σ, leapfrog is stable when ε < 2σ and diverges when
  ε > 2σ; in higher dimensions the limit is set by about the narrowest direction, and past it the
  error grows exponentially with L [A6] (Sec. 4.2, p. 24).
- C9: If the stability limit differs between regions of substantial probability, a stepsize that
  looks fine in preliminary runs can almost never visit some region and give a drastically wrong
  result; randomising ε alleviates this [A1, A2] (Sec. 4.2, pp. 24-25).
- C10: Computation to reach a nearly independent point grows with dimension d as d² for random-walk
  Metropolis, d^(5/4) for HMC with long trajectories and d^(4/3) for the one-step Langevin method
  [A2, A3, A4] (Sec. 4.4, p. 29, Sec. 5.2, p. 38).
- C11: In that limit the most efficient acceptance rate is about 23% for random-walk Metropolis,
  65% for HMC and 57% for the Langevin method [A2, A4] (Sec. 4.4, p. 30, Sec. 5.2, p. 39).
- C12: Metropolis updates need at least order d updates to explore the spread of potential energy,
  whereas momentum resampling lets one HMC iteration change U by about d^(1/2), its whole range of
  variation [A4] (Sec. 4.4, pp. 30-31).
- C13: In hierarchical models, where variance hyperparameters change the energy hugely, HMC on all
  variables explores slowly (about 319 iterations per independent point in a 1000-parameter
  example); HMC on the low-level parameters with Gibbs updates of hyperparameters is better
  [A1, A2] (Sec. 4.5, pp. 31-32).
- C14: With short trajectories, partial momentum refreshment needs a very low rejection rate to
  suppress random walks and is then less advantageous than standard HMC; it can still help when
  HMC is interleaved with other updates [A2] (Sec. 5.3, p. 40).
- C15: Accepting windows of states at both ends of a trajectory beat standard HMC by a factor of two
  or more on Gaussians with widely differing widths, with an optimal acceptance rate near 0.85 in
  high dimensions (results from the author's 1994 paper) [A2, A5] (Sec. 5.4, p. 42).
- C16: Trajectories may be computed with any approximate Hamiltonian, and results stay exact, if the
  integrator is reversible and volume preserving and the exact H decides acceptance [A1, A2]
  (Sec. 5.5, pp. 43-44).
- C17: Splitting the potential over M data subsets can cut gradient cost on redundant data, but by
  less than a factor of M because the error in H grows [A1, A2] (Sec. 5.1, pp. 35-36).
- C18: Choosing the stepsize from the outcomes of previous iterations breaks the correctness proofs
  and generally samples the wrong distribution unless the adaptation dies away [A1] (Sec. 5.6,
  pp. 44-45).
- C19: A tempered trajectory (momentum scaled up in the first half, down in the second) moves
  between two separated Gaussian modes where standard HMC is trapped: 11% of 200-step trajectories
  switch and are accepted (ε = 0.3, α = 1.04), 6% with L = 20, ε = 0.6, α = 1.5 [A2]
  (Sec. 5.7, p. 47, Fig. 9, p. 48).

## Implementation notes

- Negating the momentum at the end of a trajectory is only needed for the proof; it can be skipped
  when p is redrawn next (source: Sec. 3.2, p. 12).
- Start a hard problem at L = 100 and raise it to 1000 if the autocorrelation stays high
  (source: Sec. 4.2, p. 25).
- Per-variable stepsizes εi = si·ε are equivalent to a diagonal mass matrix with mi = 1/si²
  (source: Sec. 4.2, p. 26).
- Draw ε once per trajectory, not per step (source: Sec. 4.2, p. 25).
- The split over data subsets is not symmetric, so randomise the order of the subsets each iteration
  (source: Sec. 5.1, p. 36).
- Windowed HMC needs only three states in memory, chosen on the fly (source: Sec. 5.4, p. 42).
- In the data-subset split, the kinetic term is printed K(p)/m where the surrounding text implies
  K(p)/M (source: assumption).

## Limitations / open questions

- HMC applies only to continuous variables; discrete ones need other updates (Sec. 4.3, p. 27).
- It is harder to tune than simple Metropolis, and too large a stepsize fails sharply (Sec. 4.2,
  p. 23, p. 24).
- It is no better than other local methods at moving between isolated modes without tempering
  (Sec. 4.2, p. 23); tempering fails between modes of very different widths (Sec. 5.7, p. 47).
- The scaling and optimal acceptance rates come from an informal analysis of replicated independent
  variables (Sec. 4.4, p. 27, p. 28).
- Open question: in C5 the 0.87 acceptance rate at "close to optimal" settings is well above the 65%
  of C11; the finite dimension may explain it, but the chapter does not say.

## Related

- related [[gladstone2026energy]]: it adds Langevin noise when refining predictions by gradient
  descent on a learned energy; this chapter gives the Langevin method as a
  one-step HMC with an accept step, the sampling reading of such noisy gradient steps.
- related (our setting): none found. Policy actions in PPO are sampled directly from the policy's
  output, so no Markov chain is needed; sampling the posterior over network weights with HMC needs
  full-data gradients at every leapfrog step, which is out of reach on a small GPU budget. No link
  to long-horizon memory, our GPU kernels or splat graphics. Untested.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
