---
id: tang2026koopman
title: Koopman Operator, Koopman Spectrum, and Their Learning on Reproducing Kernel Banach Spaces
authors: [Wentao Tang]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2612.23590
arxiv: 2612.23590
doi:
pdf_sha256: 4b3ba0b25ec1fd7236c1e92e8f2400bc39bc033455a6b69689cdc9fc42e51028
tags: [koopman, kernel-methods, spectral-theory, dynamical-systems, stability]
area: world-models
area2:
status: read
read: 2026-12-17
---

# Koopman Operator, Koopman Spectrum, and Their Learning on Reproducing Kernel Banach Spaces

<!-- v1 read. arXiv comment: "intended as a submission to SIAM Journal of Dynamical Systems,
currently under the author's revision". The reader did not check the proofs. -->

## TL;DR

Koopman theory for stable systems on kernel spaces vanishing at the equilibrium: learning bounds,
what the spectrum says about stability, and an estimator free of spurious eigenvalues outside a
disk. The author says an AI agent generated v1's text; unrefereed, proofs unchecked here.

## Problem

Lebesgue spaces suit dissipative systems badly and data need continuous point evaluation (p. 1,
p. 2). For kernel spaces it was open how the Koopman spectrum relates to stability and whether
learned eigenvalues approximate true ones; EDMD converges only strongly and can produce
spurious eigenvalues (p. 2).

## Method

### Setup

- ẋ = f(x), autonomous, on a bounded forward-invariant domain with an equilibrium at 0; the
  operator K_t h = h∘φ_t composes an observable with the flow (p. 5).
- Data: snapshot pairs (x_i, φ_Δt(x_i)), possibly noisy (p. 19, p. 20).

### Architecture and sizes

- Spaces: functions x·g(x) with g in a Sobolev space W^{s,p}, s > d/p; for p = 2 an RKHS with
  kernel (xᵀx')·κ(x, x') (Prop. 3.3, p. 14, p. 15).
- Estimators: kernel EDMD (Eq. 4.3, p. 20); an optimal-recovery estimator with ℓ1-bounded
  weights on the Banach space (Eq. 4.6, p. 22); a finite-time Yosida estimator of the generator
  (Eq. 4.11, p. 25); a compactified estimator that smooths before and after the dynamics with a
  Markov kernel (Eq. 6.4, p. 40).
- No neural network or learned dictionary.

### Objective

- Regularised regression: a Hilbert-Schmidt penalty on the operator in the RKHS (Eq. 4.2,
  p. 20); dual-norm best approximation of each point evaluation on the Banach space (Eq. 4.6,
  p. 22).

### Training and compute

- Numerical examples in one and two dimensions, grid samples up to n = 6400 (Sec. 4.4, p. 26,
  p. 27); n = 1600 (kernel EDMD) and 10^4 (compactified) for Table 1 (p. 43).
- Hardware and run time: - not stated.

### Design choices

- Spaces whose functions vanish linearly at the equilibrium, so constants don't pin eigenvalue 1
  (C3).
- Banach (p ≠ 2) spaces to relax smoothness requirements (C4, C11).
- Sobolev rather than Gaussian kernels (C9).
- Markov smoothing to get spectral convergence, at a slower prediction rate (C13, C14; the rate is Remark 6.16, p. 42).

## Assumptions

- A1: Autonomous deterministic dynamics with no inputs, f continuously differentiable, on a
  bounded Lipschitz forward-invariant domain with an equilibrium at the origin (p. 5).
- A2: The vector field factorises as f(x) = F(x)x with F in C^s, for an integer s > d/p
  (Thm. 3.7, p. 16, p. 17).
- A3: The linearisation at the origin is Hurwitz and every trajectory in the domain converges to
  the origin (p. 28).
- A4: The domain is star-shaped about the origin and forward invariant with a margin, so small
  random perturbations don't leave it (p. 13, p. 35).
- A5: Anisotropy condition: the sum of the linearisation's decay rates is at most p·s times the
  slowest (p. 31).
- A6: Samples have a small enough fill distance (every point of the domain is near a sample),
  taken at one fixed sampling time (p. 6, p. 19).
- A7: The kernel is a Sobolev kernel of order s (Thm. 4.3, p. 21).
- A8: The v1 proofs are correct: the author states that an AI agent (Claude Opus 5.5) generated
  the text from the author's key ideas and revised it with the author, who believes the content
  correct and will rewrite it by hand; it is not refereed (p. 1).

## Claims

- C1: The equilibrium-preserving spaces are reproducing kernel Banach spaces, uniformly convex
  and smooth, and Hilbert with a linear-times-Sobolev kernel when p = 2 [A8] (Prop. 3.3, p. 14,
  p. 15).
- C2: Under the factorised smoothness condition K_t is bounded on the space for all t and forms
  a strongly continuous semigroup [A1, A2, A8] (Thm. 3.7, Thm. 3.10, p. 16, p. 18, p. 19).
- C3: For the scalar system f(x) = −μx, the Koopman semigroup on L^p grows like e^(μt/p) although
  the equilibrium is stable, while on the equilibrium-preserving space it is a decaying
  contraction [A8] (p. 17, p. 18).
- C4: For f(x) = −x(1 − |x|^(1/2)/2), the operator is bounded on W̊^{1,p} (s = 1) for
  p < 2 but does not map it into itself for p ≥ 2, the RKHS W̊^{1,2} included [A8] (p. 18).
- C5: Kernel EDMD's prediction error is uniformly bounded by terms of order fill distance^(s−d/2)
  plus endpoint noise amplified by √n, with nγ = fill distance^(2s−d)
  [A1, A2, A6, A7, A8] (Thm. 4.3, p. 21).
- C6: The optimal-recovery estimator's error is of order fill distance^(s−d/p) plus noise times a
  constant that does not grow with n [A1, A2, A6, A8] (Thm. 4.7, p. 23).
- C7: In the numerics kernel EDMD's worst-case error decays with slopes 0.99 (s = 2) and 2.01
  (s = 3), and optimal recovery's with 1.52, 2.03 and 2.12 for p = 2, 4, 8 (s = 2), at or faster
  than the bounds [A1, A2, A6] (p. 26, Fig. 4.1, p. 27).
- C8: On a system needing p > 2, where kernel EDMD has no guarantee, it still performs about as
  well as optimal recovery (worst-case slopes 0.45 against 0.47) [A1, A2, A6] (p. 27).
- C9: For a rough observable, Gaussian-kernel EDMD stalls at errors of 1.9e-2, 1.2e-2 and 7.3e-3
  (length scales 0.5, 0.2, 0.1) while the matched Sobolev kernel keeps converging, to 2.3e-3 at
  n = 640 [A1, A6] (Fig. 4.2c, p. 27, p. 28).
- C10: The linearisation's eigenvalues e^(tλ_i) are always in the spectrum, and with an
  attracting equilibrium no eigenvalue exceeds e^(−μ_min·t) in modulus, μ_min the slowest decay
  rate [A1, A2, A3, A8] (Thm. 5.3, p. 29).
- C11: The essential spectral radius is at most exp((Σμ_i/p − (s+1)μ_min)t), sharp in the isotropic
  case [A1, A2, A3, A8] (Thm. 5.4, p. 30, p. 31).
- C12: Under the anisotropy condition (Cor. 5.6) the spectral radius is exactly e^(−μ_min·t), so the
  spectrum gives the exponential decay rate; a larger p weakens the condition
  [A1, A2, A3, A5, A8] (p. 31, Thm. 5.9, p. 34).
- C13: For all large sample counts, with the smoothing scale ζ_n → 0 tied to the fill distance
  so the quadrature error vanishes (e.g. ζ_n = fill distance^θ, 0 < θ < r′/(2d + s + 2r′)), the
  compactified estimator's eigenvalues outside a disk of radius above r_*(Δt), set by the
  linearisation (Lemma 5.5), converge with multiplicities to those of K on the
  equilibrium-preserving space (Cor. 6.10), with no spurious ones there, for integer s > d/p;
  kernel EDMD and optimal recovery carry no such guarantee [A1, A2, A3, A4, A6, A8]
  (Thm. 6.15, p. 35, p. 39, p. 41).
- C14: With exact data on an analytic 2-d map kernel EDMD is more accurate than the compactified
  estimator; with endpoint noise of 1e-3 it moves eigenvalues by up to 0.03 and adds spurious
  complex pairs, while the compactified ones change by under 1e-3 [A1, A3, A4, A6]
  (Table 1, p. 43).
- C15: For a map with derivative only C^(1/2), Matérn kernel EDMD with γ = 1e-12 converges to
  wrong leading eigenvalues (0.5144 and 0.5213 instead of 0.5) and the compactified estimator
  converges with error of order ζ^(1/2); this case lies outside the theorem for integer s
  [A1, A3, A6] (Fig. 6.2b, p. 43, p. 44).
- C16: In a 1-d repelling example (Ex. 5.8) the operator has no eigenvalues and spectral radius
  equal to its essential radius e^((s+1−1/p)t); kernel EDMD and the compactified estimator
  still return eigenvalues in the closed unit disk (kernel EDMD with one exception, 1.24 at the
  coarsest resolution), which read naively would suggest stability, while the dual relation
  recovers e^Δt from the learned operator at observed orders 2.7 and 4.5 [A1, A2, A8]
  (p. 32, p. 33, p. 43, p. 44).
- C17: On the RKHS, for h in the domain of the squared generator, λ > max{0, ω} and τ > 0, the
  finite-time Yosida estimator's generator error is bounded uniformly in x by a bound that
  depends on h (through ‖Åh‖ and the Yosida bias), not uniformly over a unit ball; the bias
  falls with λ when λτ ≳ 2 log λ (f in C^(s+1) puts smooth observables in the domain), but
  quadrature error is amplified by λ², so the measured error falls then rises with λ
  [A1, A2, A6, A7, A8] (Thm. 4.10, p. 25, Lemma 4.9, p. 24, Fig. 4.1c, p. 26, p. 27).

## Implementation notes

- Kernel EDMD eigenvalues are those of the n×n matrix (G + nγI)⁻¹ G_YX (source: p. 34, p. 35).
- The compactified estimator needs samples on a domain enlarged by the smoothing scale: grid
  spacing ζ/2 in 2-d or ζ/4 in 1-d over X + 5ζ, with a truncated Gaussian kernel and sparse
  Arnoldi eigenvalues (source: p. 42).
- Optimal-recovery weights in 2-d: only the 12 nearest samples, L-BFGS, falling back to a cone
  program when the ℓ1 bound binds (source: p. 26, p. 27).
- The code is said to be a notebook in the supplementary materials; the reader did not look for
  it (source: p. 25).

## Limitations / open questions

- The authors name two open extensions: certifying eigenvalues in the full annulus of the
  equilibrium-preserving space, and controlled systems and attractors other than equilibria
  (p. 44, p. 45).
- The spectral convergence gives no a-posteriori error control, since its constants depend on
  the system (p. 42).
- Cross-references in v1 call propositions, lemmas and assumptions "Theorem" (for example
  "Theorem 2.1" for Assumption 2.1), so follow the numbers, not the words (reader's
  observation, p. 5, p. 13).
- The paper states that v1's text was generated by an AI agent from the author's key ideas and
  that it will be rewritten by hand (p. 1); it is unrefereed, so treat its theorems as
  unverified (A8).
- Open question: nothing here scales to pixels: rates depend on fill distance, which shrinks
  slowly with dimension.

## Related

- related [[lusch2018universal]]: learns observables with a neural network and reports only
  errors; this paper fixes a kernel space and proves bounds.
- related [[nag2026koopman]]: constrains learned operators to contract; this paper asks when a
  learned operator's spectrum can be trusted to show stability.
- related (our setting): none. One transferable caution, untested for us: learned eigenvalues
  can look stable for an unstable system (C16).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
