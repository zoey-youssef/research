---
id: singh2026kernelized
title: Kernelized Koopman Representation Geometry Governs Transient Amplification in Neural Dynamical Systems
authors: [Himanshu Singh]
year: 2026
venue: NeurReps 2026 workshop (NeurIPS 2026), proceedings track
url: https://arxiv.org/abs/2612.27407
arxiv: 2612.27407
doi:
pdf_sha256: 074f9d41cb78e9226e4999224756dac59623e75f29ec4ba30c27de62223f3f18
tags: [koopman, kernel-methods, edmd, pseudospectra, non-normality, neural-dynamics]
area: maths-foundations
area2:
status: read
read: 2026-12-20
---

# Kernelized Koopman Representation Geometry Governs Transient Amplification in Neural Dynamical Systems

<!-- Workshop paper, arXiv v1 (16 Dec 2026). Venue from the arXiv comment ("Accepted work at NeurIPS 2026
Workshop on Symmetry and Geometry in Neural Representations (Proceedings Track)") and the PDF's
Proceedings of Machine Learning Research header (p. 1). Treat as a preprint-level result. -->

## TL;DR

Kernel EDMD Koopman surrogates can amplify correlations transiently at spectral radius near 1; growth is
bounded via the Gram geometry and Kreiss constant. On three small neural models four kernels order the same
way, Laplace < Matérn-3/2 < RQ < Gaussian RBF (peak gain 1.85 to 16.96 on the linear model).

## Problem

Kernel extended DMD (KEDMD) builds a finite-dimensional Koopman surrogate from snapshot pairs, and
the usual checks are prediction error, spectral accuracy or invariant-subspace accuracy (Sec. 1, p. 2).
The paper asks when such a surrogate exhibits transient amplification of time-lagged correlations that
the spectrum does not show, and how the choice of kernel (hence of RKHS norm geometry) drives it
(Sec. 1, p. 2).

## Method

### Setup

- Discrete map x_{n+1} = F(x_n), Koopman operator U f = f∘F (Def. 1, Eq. 2, Sec. 2.1, p. 3). Data are M
  snapshot pairs (x_i, F(x_i)) (Sec. 2.2, p. 4).
- Quantity studied: the self-correlation C_f(t) = ⟨f, U^t f⟩ and its numerical radius, with transient
  amplification meaning gain above 1 while the spectral radius is below 1 (Def. 2-3, Eq. 3, p. 4).
- Three systems (App. A, p. 13): a stable linear excitatory-inhibitory (E-I) model with
  J = [[0.8, -4.0], [1.0, -2.8]] and Δt = 0.05; the Wilson-Cowan model; FitzHugh-Nagumo in its stable
  excitable regime (a=0.7, b=0.8, ε=0.08, I_ext=0.10). Observables: δE, E-E*, v-v* (Table 4, p. 19).

### Architecture and sizes

- KEDMD operator Â = P_X U with Gram matrix G_X and interaction matrix A_X = [k(x_{i+1}, x_j)];
  Tikhonov form A_λ = (G_X + λI)^{-1} A_X (Eq. 5, Sec. 2.2, p. 5).
- Four kernels (Fig. 1, p. 6): Laplace (L1 distance), Matérn-3/2, rational quadratic (RQ), Gaussian RBF,
  each with scale γ.
- Diagnostics: the G_λ-norm of A_λ^t, the normalised Ã_λ = G_λ^{1/2} A_λ G_λ^{-1/2}, the regularised
  transport χ_{k,λ} (Def. 8, p. 6), the ε-pseudospectrum and the Kreiss constant K(A) =
  sup_{|z|>1}(|z|-1)||(zI-A)^{-1}|| (Def. 6, Eq. 6, p. 5).
- Kreiss estimate K̂: maximum over a Cartesian complex grid with |z|>1 (App. D, p. 16).

### Objective

- none (no training; an analysis of a fitted operator)

### Training and compute

- none (2-dimensional systems; compute is not reported)

### Design choices

- G_λ-geometry norm so that the surrogate's dynamics are exactly the Euclidean dynamics of the
  normalised operator Ã_λ (Thm. 10.2, p. 7; C2).
- Peak gain g_max = max_n ||A_λ^n||_{G_λ} and Kreiss estimate K̂ as two independent diagnostics (C4-C6).
- Same snapshot pairs for all four kernels, so differences are due to the kernel (C4) (Sec. 4.1, p. 7).

## Assumptions

- A1: The Koopman operator U is densely defined on the RKHS H_k, dom(U) = H_k (Lemma 4, p. 4).
- A2: The kernel is continuous, symmetric and strictly positive definite, and 0 < λ ≪ 1 so G_λ = G_X + λI
  is positive definite (Sec. 2.2, p. 4, Eq. 5, p. 5).
- A3: The spectrum of the normalised surrogate Ã_λ lies in the closed unit disk (Thm. 10.5, p. 7).
- A4: Each kernel's surrogate is fitted to the same snapshot pairs of the same system, with the kernel
  being the only change (Sec. 4.1, p. 7).
- A5: The three systems are 2-dimensional with the parameters of App. A; the nonlinear ones are studied
  near a stable equilibrium (Table 1, p. 2, App. A, p. 13).
- A6: Kernel scales γ, the number of snapshot pairs M, the sampling distribution and the λ used in
  Table 2 are fixed but not stated in the text (reader's inference, Sec. 4, p. 7).

## Claims

- C1: The squared norm of the kernel-section transport T_{F,X} (the restriction of U* to V_X) equals
  λ_max(G_X^{-1/2} G_Y G_X^{-1/2}), with G_Y the Gram matrix of F(x_i) [A1, A2] (Prop. 5, p. 5).
- C2: For the normalised operator Ã_λ: ||Ã_λ||_2 ≤ χ_{k,λ}, ||A_λ^t||_{G_λ} = ||Ã_λ^t||_2 ≤ χ_{k,λ}^t,
  and equals ρ(Ã_λ)^t when Ã_λ is normal [A2] (Thm. 10.1-10.4, p. 7).
- C3: When σ(Ã_λ) is in the closed unit disk, K(Ã_λ) ≤ sup_t ||A_λ^t||_{G_λ} ≤ e·n·K(Ã_λ), and
  sup_t ||A_λ^t||_{G_λ} ≥ ε^{-1}(r_ε − 1) where r_ε is the radial extent of the ε-pseudospectrum; the
  correlation's numerical radius is at most χ_{k,λ}^t (Cor. 11) [A2, A3] (Thm. 10.5, p. 7).
- C4: On the linear E-I system the exact physical propagator peaks at about 1.68, while the KEDMD
  surrogates' peak G_λ-norm growth g_max is 1.847 (Laplace), 3.058 (Matérn-3/2), 11.742 (RQ) and
  16.959 (RBF), all with spectral radius 1.0000 [A2, A4, A5] (Fig. 3a, p. 9, Table 2, p. 8, Sec. 4.1, p. 7).
- C5: For Wilson-Cowan the peaks are 1.679, 2.860, 3.708, 4.710 and for FitzHugh-Nagumo 1.686, 2.339,
  2.584, 3.437 (Laplace, Matérn-3/2, RQ, RBF); the physical local-tangent peaks are about 1.88 and
  1.71 respectively, and the tangent response is close to the finite nonlinear perturbation's
  [A2, A4, A5] (Fig. 3b, Fig. 3c, p. 9, Table 2, p. 8, Sec. 4.1, p. 8).
- C6: The grid Kreiss estimate K̂ follows the same kernel order: linear E-I 1.370, 1.676, 4.261, 5.773;
  Wilson-Cowan 1.251, 1.372, 1.658, 2.091; FitzHugh-Nagumo 1.200, 1.391, 1.486, 1.796 (Laplace,
  Matérn-3/2, RQ, RBF), with spectral radii of Ã_λ between 0.9999 and 1.0006 [A2, A4, A5] (Table 2, p. 8).
- C7: Refining the complex grid from 61² to 121² changes each K̂ by at most about 1.1%, keeps the kernel
  order for all three systems, and puts no maximiser on the grid boundary [A5] (App. D, p. 17,
  Table 3, p. 18).
- C8: Increasing the Tikhonov λ suppresses the peak growth; Gaussian RBF and RQ vary most with λ, Laplace
  least, Matérn-3/2 in between [A2, A4, A5] (App. C, p. 16, Fig. 4, p. 17).
- C9: In the λ sweep on the stable E-I system, Laplace with λ = 1e-4 is the empirical Pareto optimum for
  peak gain and early correlation response, and larger gains go with a worse-conditioned Gram matrix
  [A2, A4, A5] (App. F, p. 20, Fig. 7, p. 21).

## Implementation notes

- The Kreiss estimate is max over a grid of (|z|-1)/σ_min(zI - Ã_λ) with |z|>1, and the grids
  tested are 31², 61² and 121² on [-1.3, 1.3]² (source: App. D, p. 17).
- Table 2's K̂ values match the 61² column of Table 3 (source: Table 2, p. 8, Table 3, p. 18).
- Kernel scale γ, number of snapshots M, initial-condition sampling, and the λ behind Table 2 are not
  stated; the λ sweeps run 1e-7 to 1e-4 (E-I), and 3e-4 to 3e-2 (FitzHugh-Nagumo) (source:
  Fig. 7, p. 21, Fig. 9, p. 23; the rest assumption).
- The code link names only the author's GitHub profile (source: p. 1).

## Limitations / open questions

- The paper does not characterise the Koopman composition operator on the RKHS itself; χ_{k,λ} is a
  one-step control, not a sharp bound on multi-step growth (Sec. 5, p. 10).
- Future work: when the operator is densely defined, closable, bounded or unbounded (Sec. 5, p. 10).
- The hierarchy is shown for 4 kernels and 3 two-dimensional systems with unreported kernel scales
  (Table 1, p. 2). Reader's note: it may depend on γ and M.
- Inconsistency: the text gives K̂ = 1.371 for the Laplace kernel on linear E-I, Table 2 gives 1.370
  (the 61² grid value; 1.371 is the 121² value) (Sec. 4.2, p. 8, Table 2, p. 8, Table 3, p. 18).
- Transient amplification is defined for ρ(T) < 1, but Table 2's spectral radii include 1.0000 and
  values slightly above 1 (up to 1.0006) (Def. 3, p. 4, Table 2, p. 8). Reader's note.
- Prop. 9's second clause ("if ||A_λ|| ≥ 1") is given without comment on its use (Prop. 9, p. 6).
  Reader's note.
- The Kreiss bound factor e·n grows with the surrogate dimension n, so C3's upper bound is loose for
  large M (Thm. 10.5, p. 7). Reader's note.
- Open question: does the ordering hold for learned feature maps (not fixed kernels) or for stochastic
  or higher-dimensional neural data?

## Related

- related [[tang2026koopman]]: Koopman operators on reproducing-kernel Banach spaces, also finds
  that the function space changes behaviour (growth) even for a stable system (C3 there).
- related (our setting, untested): a diagnostic to run on any kernel or learned Koopman surrogate of
  our policy or world-model dynamics (peak G-norm growth, Kreiss estimate) before using it for
  prediction; nothing here was tested beyond three 2-D systems.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
