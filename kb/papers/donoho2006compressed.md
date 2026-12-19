---
id: donoho2006compressed
title: Compressed Sensing
authors: [David L. Donoho]
year: 2006
venue: IEEE Transactions on Information Theory 2006 (52(4):1289-1306)
url: https://doi.org/10.1109/TIT.2006.871582
arxiv:
doi: 10.1109/TIT.2006.871582
pdf_sha256: 68be031bc125df2fd0ce3cdc71c8b493cf1347bf7dae13b0ac87157d1f3349d4
tags: [sparsity, compressed-sensing, random-matrices, l1-minimization, foundational]
area: representation-learning
area2: distillation-compression
status: read
read: 2026-12-17
---

# Compressed Sensing

<!-- PDF pages 1-18 are printed pages 1289-1306 of vol. 52, no. 4. Claims cite PDF pages. -->

## TL;DR

A signal that is compressible in a known basis can be recovered from about N log(m) fixed linear
measurements, nearly as well as from its N largest coefficients, by solving a linear program
(minimum l1 norm). Random measurement matrices work with high probability.

## Problem

Standard practice acquires all m samples of a signal or image and then discards most of them in
compression. The paper asks whether one can measure only the part that will survive, without
knowing beforehand which coefficients matter (Sec. I, p. 1).

## Method

### Setup

- The unknown x is in R^m (m pixels or samples); Psi is an orthonormal basis (wavelet, Fourier)
  and theta = Psi^T x its coefficients. Compressible means ||theta||_p <= R for some 0 < p < 2;
  smaller p means sparser (Eq. I.1, Sec. I.A, p. 1, p. 2).
- n measurements are linear functionals <xi_i, x> fixed before seeing x ("nonadaptive"); a
  possibly nonlinear algorithm reconstructs. The yardstick is the minimax l2 error E_n over the
  class (Sec. I.B, p. 2).
- Keeping only the N largest coefficients gives l2 error at most
  zeta ||theta||_p (N+1)^(1/2-1/p) (Eq. I.2, p. 2).
- Tools: the Gel'fand n-width, the largest l2 norm of a class member in the null space of the
  best n-row operator (Def. 1.1, p. 3, Sec. II, p. 5).

### Architecture and sizes

- Measurement operator I_n = Phi Psi^T, Phi an n-by-m matrix whose columns are independent
  uniform random unit vectors (Sec. I.F, p. 4, Sec. II, p. 5).
- Conditions on Phi, uniformly over column sets J with |J| < rho n / log(m): CS1, the smallest
  singular value of Phi_J is at least eta1 > 0; CS2, vectors v in the range of Phi_J have
  ||v||_1 >= eta2 sqrt(n) ||v||_2; CS3, representing v by the other columns needs l1 norm at
  least eta3 ||v||_1 / sqrt(log(m/n)) (Sec. II.A, p. 5).

### Objective

- Reconstruction (Basis Pursuit): minimise ||Psi^T x||_1 subject to I_n(x) = y; with p = 1 it is
  a linear program (Sec. I.F, p. 4, Eq. IV.1, p. 8).

### Training and compute

- none

### Design choices

- Random Phi instead of a constructed one: conditions CS1-CS3 hold for most matrices (C6).
- l1 minimisation instead of the combinatorial l0 search or the nonconvex lp problem: it gives
  the same answer for sparse enough signals (C7) and near-optimal error for p < 1 (C8).
- The optimal "central algorithm" is rejected as not efficiently computable and needing p and R
  (Sec. I.E, p. 4, Sec. III, p. 6).

## Assumptions

- A1: The object's coefficients in a known orthonormal basis (or tight frame) have lp norm at
  most R for some 0 < p <= 1 (Sec. I.A, p. 1, Sec. I.B, p. 2).
- A2: The measurements are linear functionals chosen without looking at the object
  (Sec. I.B, p. 2).
- A3: Error is l2 and judged in the worst case over the class (Sec. I.B, p. 2).
- A4: Asymptotic regime: problem sizes (n, m_n) with n < m_n, m_n of order A n^gamma, n large;
  the constants are not given numerically (Thm. 1, p. 2, Thm. 5, p. 4).
- A5: The matrix Phi satisfies CS1-CS3 with constants that don't depend on n (Sec. II.A, p. 5).
- A6: The measurements are exact, y = Phi theta, with no noise (reader's inference,
  Sec. IV, p. 9).
- A7: The signal or image belongs to the stylised class named in the claim (Bump Algebra,
  bounded variation, or piecewise C2 with C2 edges) (Sec. VI, pp. 11-12).

## Claims

- C1: For gamma > 1 and 0 < p <= 1 the minimax error satisfies
  E_n <= C_p R (n / log m_n)^(1/2-1/p) [A1, A2, A3, A4] (Thm. 1, p. 2).
- C2: So about n = N log(m) nonadaptive measurements give accuracy of the same form as knowing
  and keeping the N largest coefficients [A1, A2, A3, A4] (Sec. I.C, p. 2).
- C3: Choosing each measurement after seeing earlier ones improves the minimax error by at most
  the factor 2^(1/p) [A1, A3] (Thm. 2, p. 3).
- C4: The optimal error and the Gel'fand width agree within a constant:
  d^n <= E_n <= 2^(1/p-1) d^n [A1, A2, A3] (Thm. 3, p. 3).
- C5: With matrices meeting CS1-CS3 and gamma >= 1, both the measurements and l1-minimisation reconstruction
  are within a constant factor of the optimal error [A1, A3, A4, A5, A6] (Thm. 5, pp. 4-5).
- C6: For n < m_n of order A n^gamma, the proportion of matrices with unit columns satisfying
  CS1-CS3 (suitable eta_i, rho) tends to 1, the failure probability falling exponentially in n
  [A4] (Thm. 6, p. 6, Thm. 10, p. 12, p. 13).
- C7: If some solution of y = Phi theta has at most rho0 n / log(m) nonzeros, then the minimum
  l0 and minimum l1 problems share that unique solution, rho0 independent of n and m
  [A5, A6] (Thm. 8, p. 9).
- C8: For 0 < p < 1 and n < m_n of order A n^gamma, the l1 solution has l2 error at most
  C ||theta||_p (n / log m)^(1/2-1/p), C depending on p, the constants of CS1-CS3, A and gamma; for
  p = 1 the bound comes from near-optimality (Corollary 4.1)
  [A1, A4, A5, A6] (Thm. 9, pp. 8-9).
- C9: If ||theta||_1 <= c m^alpha with alpha < 1/2, then about K_eps m^(2 alpha) log(m)
  measurements give relative l2 error eps [A1, A4, A5, A6] (Sec. IV.A, p. 8).
- C10: With an optimal measurement operator, any reconstruction consistent with the data and the
  class is within twice the optimal error [A1, A2, A3, A6] (Lemma 3.1, p. 7).
- C11: Spectra in the Bump Algebra with m samples need O(m^(1/3) log m) measurements
  for accuracy comparable to linear sampling [A5, A6, A7] (Sec. I.G, p. 5, Sec. VI.A, p. 11).
- C12: Bounded-variation images with m pixels need O(sqrt(m) log^3 m) measurements
  [A5, A6, A7] (Sec. I.G, p. 5, Sec. VI.B, pp. 11-12).
- C13: Piecewise-smooth "cartoon" images with smooth edges need O(m^(1/4) log^(5/2) m)
  measurements, using curvelets [A5, A6, A7] (Sec. VI.C, p. 12, Abstract).
- C14: The l2 bound of C8 also holds under two weaker-looking conditions: low l1 concentration of
  null-space vectors on small sets, and a small null-space width over the l1 ball [A1, A6]
  (Thm. 11, pp. 16-17).
- C15: The width bound and the l1 error bound (Theorems 7 and 9) extend unchanged to tight
  frames and to weak-lp balls (p < 1) [A4, A5, A6] (Sec. V, p. 10).
- C16: The Conclusion states that the results are stable under small measurement errors in the
  data (small in l1 norm) [A1, A5] (Sec. VIII.A, p. 16).

## Implementation notes

- Draw Phi's columns independently and uniformly from the unit sphere; no check of CS1-CS3 for
  a given matrix is provided (source: Sec. VII, p. 12, assumption).
- l1 minimisation as a linear program: split theta = u - v with u, v >= 0 and A = [Phi, -Phi]
  (source: Sec. IV.A, p. 8).
- Interior-point methods have solved instances with n = 8192, m = 262144, as cited from the
  Basis Pursuit literature (source: Sec. IV.A, p. 8).

## Limitations / open questions

- The results are asymptotic with unspecified constants, so they don't say how many measurements
  a particular finite problem needs (Thm. 1, p. 2, reader's reading of the statements).
- Sect. VIII says stability under measurement error is shown (C16); the stability lemma we found
  (Lemma 4.2, p. 10) concerns signals that aren't exactly sparse, not noisy data.
- Thm. 7's width bound is written with log(m/n) and the other bounds with log(m); for gamma > 1
  these agree up to constants (p. 6, reader's observation).
- Partial Fourier measurements are discussed only through other authors' results (p. 17).

## Related

- related [[shannon1948communication]]: both ask how few numbers describe a source at a given
  fidelity; here the class is compressible signals and the error is worst-case, not average.
- related (our setting, untested): if game frames or frame differences are compressible in a
  known basis, a few random linear measurements would keep their content (C2), but the paper
  says nothing about learning from the measurements without reconstructing, or about policies.
- related (our setting, untested): no direct link to PPO, long-horizon memory, or our GPU
  kernels; random projections as a memory sketch would need conditions checked first (A1).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
