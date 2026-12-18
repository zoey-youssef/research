---
id: toukam2026invariant
title: "Invariant Multi-Marginal Optimal Transport"
authors: [Kevine Meugang Toukam]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2612.16592
arxiv: 2612.16592
doi:
pdf_sha256: cd22e2b8837797925cd787a2899fa3d997c67e80276df70e57dd913803a0618a
tags: [optimal-transport, multi-marginal, invariance, procrustes, barycenters, theory]
area: representation-learning
area2:
status: read
read: 2026-12-17
---

# Invariant Multi-Marginal Optimal Transport

## TL;DR

Multi-marginal optimal transport where each marginal gets its own global rotation, chosen jointly
with the coupling: existence, a dynamical moving-frame form equal to the static one, explicit
solutions for Gaussians, Riemannian versions, and a small planar numerical illustration.

## Problem

Classical multi-marginal optimal transport assumes all marginals share coordinates, but measures to
be matched are often known only up to transformations of the space, so alignment and mass matching
have to be decided together (Sec. 1, p. 1).

## Method

### Setup

- n ≥ 2 probability measures μ_i on R^d and a cost C on (R^d)^n; output: orthogonal maps Q_i and a
  coupling γ of the marginals (Eq. 2, Sec. 2, pp. 2-3).

### Architecture and sizes

- Theory paper; no learned model. The numerical illustration uses 3 marginals in 2D, a 7-cell grid
  per coordinate on [−1,1]^6 and 8 time steps (Sec. 6, p. 25).

### Objective

- Static value T_C = inf over Q in O(d)^n and γ in Π(μ_1..μ_n) of ∫ C(Q_1x_1, …, Q_nx_n) dγ
  (Eq. 2, p. 3).
- Dynamical value: minimise ∫∫ L(Q_t^{-1} dm_t/dπ_t) dπ_t dt over flows of couplings with
  continuity equation ∂_t π + ∇·(m + (A_t x) π) = 0, A_t = Q̇_t Q_t^{-1}, Q_i in SO(d)
  (Eq. 6, Eq. 7, pp. 7-8).

### Training and compute

- No training. Numerics: primal-dual hybrid gradient (PDHG), 500 outer blocks of 3 steps (1500 in
  all) per method, step sizes τ_ρ = τ_m = τ_φ = 0.2, angle step τ_E = 0.9, density floor 1e-8;
  about 11,600-11,700 s wall-clock per method (Sec. 6, p. 26, Table 1, p. 27). The hardware is not
  stated.

### Design choices

- One global transformation per marginal rather than a pointwise minimum over the group in the
  cost: the latter is only a lower bound (C4, C5).
- A time-dependent moving frame makes the alignment part of a Benamou-Brenier type problem; paths
  from the identity stay in SO(d), so reflections are handled as separate branches (C8).
- Numerics: rotations restricted to one-parameter subgroups, θ_1 = 0 fixed as gauge, angles updated
  by gradient steps between blocks of primal-dual iterations (Sec. 6, pp. 22-25).

## Assumptions

- A1: The marginals are probability measures on R^d and the cost is Borel and bounded below (Sec. 2, p. 2)
- A2: The cost is lower semicontinuous (Thm. 1, p. 3)
- A3: The transformations form a compact group; unrestricted translations need extra coercivity or normalisation (Sec. 2, p. 4)
- A4: The cost is invariant under one common orthogonal map of all its arguments (Sec. 2, p. 4)
- A5: A compact metrizable group acts continuously on a Polish space and the cost is lower semicontinuous and bounded below (Sec. 2, p. 5)
- A6: The domain Ω is compact, convex and SO(d)-invariant and the Lagrangian L is convex, with C its restriction to Ω^n (Thm. 3, p. 9)
- A7: L is p-translation-invariant for the reference coupling p (Eq. 5, Sec. 3, p. 6)
- A8: Ω is also invariant under O(d) (Prop. 3, p. 10)
- A9: The cost is the quadratic barycentric cost with positive weights summing to 1 and marginals with finite second moments (Sec. 4, p. 12)
- A10: All marginals are Gaussian (Thm. 4, p. 13)
- A11: M is a smooth connected complete Riemannian manifold without boundary, L is lower semicontinuous, convex on fibres and coercive with q > 1, and the action from z to x is Borel and the same for all z in a set of full p-measure (Eq. 20-22, p. 16)
- A12: The fixed-endpoint action has a measurable selection of minimising curves (Eq. 28, p. 16)
- A13: A finite-dimensional Lie group acts smoothly and isometrically on M (Sec. 5.2, p. 19)
- A14: Three 2D disk-supported marginals that are rotations of one Gaussian-like density, discretised coarsely (7 cells per coordinate, 8 time steps) and run for 1500 PDHG steps (Sec. 6, pp. 25-26)

## Claims

- C1: For fixed Q, acting on the cost equals acting on the marginals, so the invariant value is the
  infimum over Q of classical multi-marginal values of the rotated marginals [A1] (Prop. 1, p. 3).
- C2: An optimal pair of orthogonal maps and coupling exists [A1, A2, A3] (Thm. 1, pp. 3-4).
- C3: Under common-rotation invariance, Q_1 = I can be fixed without changing the value
  [A1, A4] (Prop. 2, p. 4).
- C4: The pointwise quotient transport value is at most the global-alignment value; when the latter
  is finite they are equal exactly when some optimal plan of the pointwise problem and one group
  tuple attain the pointwise minimum almost everywhere [A5] (Thm. 2, pp. 5-6).
- C5: The inequality can be strict: in R² with rotations, squared distance, a point mass at e_1 and
  half-half masses at ±e_1, the pointwise value is 0 and the global value 2 [] (Sec. 2, p. 6).
- C6: The dynamical problem with rotating frames has the same value as static multi-marginal
  transport minimised over SO(d)^n; both minima are attained and minimisers correspond
  [A6, A7] (Lemma 1, p. 8, Thm. 3, pp. 9-10).
- C7: With the reference coupling a point mass at the origin, the equivalence holds for every convex
  L when 0 ∈ Ω, with no compatibility condition (the paper's Corollary 1) [A6] (Sec. 3, p. 10).
- C8: The full O(d)^n value is the minimum over 2^n reflection branches of the SO(d)^n dynamical
  values, or 2^(n−1) branches under common-rotation invariance of the cost
  [A4, A6, A7, A8] (Prop. 3, pp. 10-11).
- C9: For the quadratic barycentric cost the invariant value equals the Procrustes-Wasserstein
  barycentre problem, the infimum over ν of Σ λ_i min over Q of W₂²(ν, Q#μ_i) [A9]
  (Prop. 4, p. 12).
- C10: With independent translations too, the translations are eliminated by centring the marginals,
  so the value depends only on the centred marginals [A9] (Prop. 5, p. 13).
- C11: For Gaussian marginals the Euclidean-invariant value is Σ λ_i ‖r_i − r_λ‖², r_i the sorted
  square roots of covariance eigenvalues; aligning eigenvectors and means is optimal with a shared
  standard normal coupling, and the barycentre's covariance eigenvalues are (Σ λ_i √a_ik)²
  [A9, A10] (Thm. 4, pp. 13-15).
- C12: On Riemannian manifolds the dynamical value equals the static value with the fixed-endpoint
  action as cost; when that value is finite, optimal terminal measures and optimal couplings
  correspond
  [A11, A12] (Thm. 5, pp. 17-19).
- C13: With moving frames from a Lie group, the dynamical value equals the static value minimised
  over the identity component, without assuming L invariant under the group
  [A11, A12, A13] (Thm. 6, pp. 20-21).
- C14: In the planar experiment the invariant scheme's action is lower than the classical one at
  every recorded step from 300 to 1500, 5.4% lower at the end (2.5561e-2 against 2.7025e-2), and its
  angles reach about 17.33° and −19.56° against input angles 30° and −35° [A14]
  (Sec. 6, p. 26, Table 1, p. 27).
- C15: At the final iterates the invariant run has a smaller terminal marginal residual
  (1.0619e-3 against 1.2190e-3) and a larger continuity residual (9.2265e-2 against 8.6459e-2), at
  similar wall-clock time [A14] (Table 1, p. 27).

## Implementation notes

- Initial measure is a discrete Dirac; densities live at cell centres and time nodes, momenta on
  faces, with zero boundary flux (source: Sec. 6, p. 23).
- The continuity multiplier is updated in a discrete H¹ metric, solved by conjugate gradients; the
  density proximal step is a pointwise bisection (source: Sec. 6, pp. 23-24).
- The cost is equal weights 1/3 on the three marginals (source: Eq. 36, p. 22).
- Code, saved results and figure scripts: https://github.com/kevineTouk/Dynamical-Invariant-MMOT,
  not read for this note (source: Sec. 6, p. 29).

## Limitations / open questions

- The author presents the numerics as an illustration, not a numerical study (Sec. 6, p. 21); one
  synthetic example, and the recovered angles are only partial (Sec. 6, p. 26).
- Reader's observation: the continuous invariant value of the example is 0 (Sec. 6, p. 25), while
  the computed actions are about 0.026 and the angles are still moving at step 1500 (Fig. 2,
  p. 27), so the run isn't converged; the grid is very coarse.
- The dynamical results cover SO(d) and identity components only; reflections need exponentially
  many branches in n (Prop. 3, p. 10).
- Open question: no algorithm or complexity bound for the alignment in the general (non-Gaussian,
  discrete) case.

## Related

- related [[cuturi2013sinkhorn]]: two-marginal discrete transport solved by entropic smoothing; no
  entropy term or Sinkhorn scaling is used here.
- related [[fickinger2022cross]]: handles unaligned coordinates by Gromov-Wasserstein, comparing
  intrinsic distances; this paper keeps the ambient space and optimises explicit transformations
  (Sec. 1, p. 2).
- related [[kornblith2019similarity]]: also asks for comparisons invariant to orthogonal maps, there
  of representation matrices rather than of measures.
- related (our setting, untested): none concrete; nothing here bears on agents from pixels, shmups,
  memory, PPO, small GPU budgets or our splat graphics.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
