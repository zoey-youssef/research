---
id: edelman2005random
title: Random matrix theory
authors: [Alan Edelman, N. Raj Rao]
year: 2005
venue: Acta Numerica 2005 (14:233-297)
url: https://math.mit.edu/~edelman/publications/random_matrix_theory.pdf
arxiv:
doi: 10.1017/S0962492904000236
pdf_sha256: 9201d5719640bbaa162cd0d22f3906d450ccfb39058f31cf91403ca2b99360fd
tags: [random-matrices, eigenvalues, initialization, survey, foundational]
area: maths-foundations
area2: training-tuning
status: read
read: 2026-12-17
---

# Random matrix theory

<!-- Survey from the first author's MIT page. This copy is paginated 1-65 (PDF pages equal its
printed pages); the journal's pages are 233-297 (Crossref). Claims
are what the survey asserts; results it quotes from others are listed under Method. -->

## TL;DR

A survey of random matrix theory for numerical analysts: the classical Gaussian ensembles, their
eigenvalue laws, how to sample and compute with them cheaply, and large-matrix limits. Large
random matrices are very predictable, and so are "special", not typical, test inputs.

## Problem

Numerical analysis mostly studies deterministic problems; here the matrices are random, with
results scattered over physics, statistics and combinatorics (Sec. 1, p. 2, Sec. 4, p. 11).

## Method

### Setup

- G_beta(m,n) is an m-by-n matrix of i.i.d. standard normals, real (beta = 1), complex (2) or
  quaternion (4) (Sec. 4.2, p. 14).
- Ensembles (Sec. 4.3, pp. 15-16): Gaussian GOE/GUE/GSE, the symmetrised (A + A')/2; Wishart
  A'A, A = G_beta(m,n), m >= n; MANOVA A/(A+B) for two Wisharts; circular (from Haar unitaries).
- Condition number kappa = sigma_1/sigma_n; in general the largest singular value of the
  derivative df, scaled by ||A||/||f(A)|| (Sec. 3.1, pp. 4-5).

### Architecture and sizes

- Quoted limit laws: semicircle (Gaussian), Marchenko-Pastur (Wishart), McKay-type (MANOVA),
  uniform (circular) (Table 4.2, p. 12). Girko's circular law: an n-by-n matrix of independent
  mean-0, variance-1/n entries has eigenvalues uniform on the unit disc as n grows, "under
  reasonable conditions" (Sec. 14, p. 56).
- Quoted edge theorems (Sec. 9.2, pp. 39-40): the scaled largest eigenvalue converges to the
  Tracy-Widom law F_beta for Gaussian ensembles (Thm. 9.1) and F_1, F_2 for real and complex
  Wishart with m/n -> gamma >= 1 (Thm. 9.2, Thm. 9.3). F_beta comes from Painleve II,
  q'' = s q + 2 q^3 with q ~ Ai(s) (Eq. 9.2-9.7, pp. 36-37). Bulk level spacings of GUE come
  from Painleve V (Sec. 9.3, pp. 40-42), and match Riemann zeta zero spacings (Sec. 9.4, p. 42).
- Quoted free probability: in the large-n limit the moments of A+B and AB follow from those of A
  and B if one of them has essentially Haar eigenvectors; a sum of many GOE matrices still
  has a semicircle spectrum (Sec. 12, pp. 51-52).

### Objective

- none

### Training and compute

- none

### Design choices

- Numerical "stochastic" factorisation: apply QR, tridiagonalisation or bidiagonalisation to a
  Gaussian matrix on paper, giving sparse models with chi-distributed entries (C7, Sec. 5,
  pp. 22-25).

## Assumptions

- A1: Matrix entries are independent mean-zero Gaussians (real, complex or quaternion) for the
  classical ensembles (Sec. 4.2, Sec. 4.3, pp. 14-16).
- A2: Large-matrix limit, n -> infinity (Sec. 2, p. 2).
- A3: The factorisation is made unique (phases fixed, values ordered) and its Jacobian does not
  vanish (Sec. 3.3, pp. 8-10).
- A4: The matrices in the calculator are "characterizable" or built from such by its operations,
  with independent Haar rotations to make them free, as m, n grow with m/n -> c (Sec. 13,
  pp. 53-54).
- A5: The noise matrix G has i.i.d. zero-mean entries of variance 1/n with bounded higher
  moments (Sec. 13, p. 54).

## Claims

- C1: Random matrices are very special, not "any old matrix": the larger, the more predictable;
  so test software on a chosen range of matrices rather than rely on random ones [A1, A2]
  (Sec. 2, p. 3).
- C2: The survey reports from Edelman (1989) that for large n-by-n Gaussian matrices E[kappa]
  is infinite and Pr(kappa < n) ~ 0.02, Pr(kappa < sqrt(10) n) ~ 0.44,
  Pr(kappa < 10n) ~ 0.80 [A1, A2]
  (Sec. 2, pp. 2-3).
- C3: Volume elements of the common factorisations factor in closed form, e.g. for symmetric
  A = Q L Q', (dA) = prod_{i<j} (l_i - l_j)^beta (dL)(Q'dQ) [A3] (Sec. 3.3, Eq. 3.8,
  pp. 8-11).
- C4: A Gaussian matrix's distribution is unchanged by multiplying it on either side by an
  orthogonal (unitary, symplectic) matrix independent of it, so no test can tell Q1 A or A Q2
  from A [A1] (Sec. 4.2, pp. 14-15).
- C5: The survey reports, from Dyson (1963) and Mehta (1991) for the Gaussian, Muirhead (1982),
  Edelman (1989) and James (1964) among others for the Wishart, and Constantine (1963) and
  Muirhead for the MANOVA ensembles, that their joint eigenvalue densities are
  |Vandermonde|^beta times a Hermite, Laguerre or Jacobi weight [A1] (Eq. 4.3, Eq. 4.5,
  Eq. 4.7, pp. 18-19).
- C6: The Q factor from a library QR of a Gaussian matrix is not Haar-distributed; multiplying
  its columns by random phases, or by the sign of diag(R), fixes it (shown for n = 50,
  100,000 trials) [A1] (Sec. 4.6, Fig. 4.1, pp. 20-21).
- C7: Gaussian and Wishart eigenvalue distributions are reproduced by tridiagonal and bidiagonal
  matrices of independent normal and chi entries, cutting storage from O(n^2) to O(n)
  [A1] (Sec. 5, Table 5.1, pp. 24-25).
- C8: Those sparse models make sense for any beta > 0, not just 1, 2 and 4, though the
  general-beta Gaussian behind them is only defined formally and the authors know of no
  literature on it [A1] (Sec. 5, p. 25).
- C9: The largest eigenvalue of the tridiagonal model is set by its top k-by-k block, k about
  10 n^(1/3), so n = 10^9 costs what naive methods need for a 100-by-100 matrix [A1, A2]
  (Sec. 10, pp. 43-45).
- C10: The beta-Hermite model is a finite-difference form of the stochastic Airy operator
  d^2/dx^2 - x + (2/sqrt(beta)) dW, so its largest eigenvalue should follow Tracy-Widom; a
  simulation at beta = 1 (10^5 trials, 500-by-500) agrees [A1, A2] (Sec. 11, Eq. 11.2,
  Fig. 11.1, pp. 47-50).
- C11: The calculator predicts the limiting eigenvalue density of a chain of inverses, products,
  sums and rotations; with n = 100, N1 = 1000, N2 = 160 and 1000 realizations the agreement is
  excellent [A4, A5] (Sec. 13, Fig. 13.2, pp. 54-56).
- C12: Empirically a 10-by-10 matrix is often enough to corroborate free-probability limits
  [A4, A5] (Sec. 13, p. 56).

## Implementation notes

- Haar orthogonal matrix: Q, R = qr(randn(n)), then Q = Q diag(sign(diag(R))); for unitary use
  random phases (source: Sec. 4.6, p. 21).
- Sampling beta-Hermite: diagonal normals, off-diagonals sqrt(chi^2 with beta (n-1), ..., beta
  degrees of freedom), symmetrised and divided by sqrt(2) (source: Table 5.2, p. 25).
- Tracy-Widom densities: integrate Painleve II backwards from s0 = 5 to -8 from Airy initial
  values with tight tolerances (source: Sec. 9.2, pp. 37-39).

## Limitations / open questions

- Eigenvalues of stochastic operators are not yet rigorously defined (Sec. 11, p. 46).
- Non-Hermitian and structured ensembles are poorly understood (Sec. 14, p. 56).
- Reader's observations: Sec. 10 says the GOE edge follows F_2 of Eq. 9.5 (p. 43), though GOE is
  beta = 1, whose law is F_1 (p. 37, p. 44).
- Reader's observation, from the definitions: with A = (randn + randn')/2 (p. 15, p. 43) the
  off-diagonal variance is 1/2, which puts the spectrum's edge near sqrt(2n), not the 2 sqrt(n)
  subtracted in Thm. 9.1 and in the code on p. 43; the scaling of Sec. 11 uses sqrt(2 beta n)
  (p. 48). Check the normalisation before reusing that code.

## Related

- related [[engstrom2020implementation]]: PPO's orthogonal initialisation; a Haar draw needs the
  sign fix of C6.
- related [[donoho2006compressed]]: random matrices as
  measurement operators, with their smallest singular values controlled.
- related (our setting, untested): our PPO training code initialises with orthogonal weights; if
  an initialiser is ever hand-written (a GPU kernel), C6 is the trap to avoid.
- related (our setting, untested): eigenvalue laws give a null model for spectra of feature or
  gradient covariances (noise-only shape, C1); no other direct link to our work.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
