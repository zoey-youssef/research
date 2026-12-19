---
id: absil2008manifolds
title: Optimization Algorithms on Matrix Manifolds
authors: [P.-A. Absil, R. Mahony, R. Sepulchre]
year: 2008
venue: Princeton University Press 2008
url: https://press.princeton.edu/absil
arxiv:
doi: 10.1515/9781400830244
pdf_sha256: ad475b6e6f4304bdd29a60497ac5e1e790a564ee879c63eb4f02b1eeb5bdb182
tags: [manifold-optimization, riemannian, retraction, newton, trust-region, book, foundational]
area: maths-foundations
area2: training-tuning
status: read
read: 2026-12-17
---

# Optimization Algorithms on Matrix Manifolds

<!-- A book. paper.pdf is our concatenation of the publisher's free chapter PDFs (front matter,
foreword, algorithm list, notation, chapters 1-8, appendix A; bibliography and index left out),
taken from an Internet Archive snapshot of press.princeton.edu. The chapter PDFs carry
"September 23, 2007" headers; their pagination matches the printed book's chapter page ranges
in Crossref. PDF page = printed page + 8 in chapters 1-8; claims cite PDF pages.

Read as page images: PDF pp. 1-12, 16-17, 54-56, 62-80, 119-125, 147-151, 154-163 and
177-186; as extracted text, parts of pp. 13-15, 19, 21, 176 and 188. Not read: most of
chapters 2, 3, 5, 6 (examples), 7 (numerics), 8 and appendix A. Status `read` covers the key
chapters only, as the reading brief asked. -->

## TL;DR

How to run gradient, Newton, trust-region and related optimisers when the variable must stay on a
curved set of matrices (unit vectors, orthonormal frames, subspaces), with convergence theorems.
The key tool is the retraction: a cheap map that takes a tangent step back onto the set.

## Problem

Many matrix problems have constraints or symmetries, so the variables live on a manifold rather
than in a vector space, and the usual update x + t·step leaves it (Ch. 1, pp. 9-10). The
running example is finding invariant subspaces of a matrix (Ch. 1, p. 11).

## Method

### Setup

- A manifold is a smooth curved space; each point x has a flat tangent space of allowed step
  directions, and a Riemannian metric gives it an inner product (reader's summary of Ch. 3).
- Main examples: the sphere, the Stiefel manifold St(p, n) of n×p matrices with orthonormal
  columns, and the Grassmann manifold of p-dimensional subspaces; spaces are either embedded in
  a matrix space or quotients of it by a symmetry (Ch. 1, p. 9, Sec. 3.6, pp. 56-57, p. 68).
- Gradient: the tangent vector grad f(x) with inner product <grad f(x), v> = Df(x)[v] for all
  tangent v; on an embedded manifold it is the projection of the ordinary gradient onto the
  tangent space (Sec. 3.6, Eq. 3.31, 3.37, pp. 54-56).

### Architecture and sizes

- Retraction R_x: tangent space to manifold, with R_x(0) = x and derivative at 0 the identity
  (Def. 4.1.1, p. 63). Sphere: (x + v)/|x + v|. Stiefel: Q factor of QR(X + V), or polar
  (p. 65, p. 67). Grassmann: span(Y + step) (p. 68). Orthogonal group also: Cayley transform,
  matrix exponential (p. 67).
- Vector transport: a cheap, linear way to move a tangent vector from one tangent space to the
  one at R_x(step), relaxing parallel transport; on embedded manifolds, orthogonal projection
  (Def. 8.1.1, pp. 177-178, Sec. 8.1.3, p. 182).

### Objective

- Minimise a smooth f over the manifold, finding points with grad f = 0 (Sec. 4.1, p. 62).

### Training and compute

- Line search: x_{k+1} = R_{x_k}(t_k v_k), with v_k "gradient-related" (stays a descent
  direction in the limit) and t_k from Armijo backtracking (Alg. 1, pp. 70-71).
- Newton: solve Hess f(x_k)[v] = -grad f(x_k) in the tangent space, then retract
  (Alg. 5, p. 121).
- Trust region: minimise a quadratic model within radius Δ (usually by truncated conjugate
  gradient), accept and resize Δ by the ratio of actual to predicted decrease
  (Alg. 10, p. 150, Sec. 7.3, p. 151).

### Design choices

- Retractions instead of the exponential map (geodesics), which is often expensive
  (Sec. 4.1, p. 64).

## Assumptions

- A1: The search space is a smooth (finite-dimensional) Riemannian manifold with a retraction
  (Sec. 4.1, pp. 62-64).
- A2: The cost f is smooth enough (C^1 for global results, C^2 for second-order ones)
  (Alg. 1, p. 71, Thm. 7.4.11, p. 163).
- A3: Search directions are gradient-related and steps pass the Armijo-type decrease test
  (Sec. 4.2, p. 70).
- A4: Local results need a starting point close enough to the target, a critical point with a
  nonsingular (or positive-definite) Hessian (Thm. 6.3.2, p. 122, Thm. 7.4.11, p. 163).
- A5: Trust-region global results need the model Hessian bounded, the pullback radially
  Lipschitz-C^1, f bounded below on the starting level set, and at least a fixed fraction of
  the Cauchy-point decrease (Thm. 7.4.2, p. 154).

## Claims

- C1: A retraction preserves first-order behaviour: the gradient of f∘R_x at 0 equals grad f(x)
  [A1, A2] (Sec. 4.1, p. 63, Eq. 4.4, p. 64).
- C2: A diffeomorphism that splits a neighbouring open set into "manifold × extra factor" (QR,
  polar) gives a retraction by keeping the manifold part [A1] (Prop. 4.1.2, p. 65).
- C3: Every accumulation point of the line-search iterates is a critical point
  [A1, A2, A3] (Thm. 4.3.1, p. 73).
- C4: If the level set {f <= f(x_0)} is compact (e.g. a compact manifold), the gradient norm
  goes to zero (Corollary 4.3.2) [A1, A2, A3] (Sec. 4.3, p. 74).
- C5: Line search alone cannot rule out saddle points or maxima (p. 75), but for a descent map
  whose accumulation points are critical, a fixed point that is not a local minimum is unstable
  if all critical points in a compact neighbourhood have its cost value (e.g. f real analytic,
  by Lojasiewicz), and an isolated local minimiser is asymptotically stable if
  dist(F(x), x) goes to 0 as x approaches it [A1, A2, A3] (Thm. 4.4.1, p. 75, Thm. 4.4.2, p. 76).
- C6: For steepest descent converging to x* with positive-definite Hessian, f(x_k) - f(x*)
  shrinks linearly, with a bound that worsens as the ratio of smallest to largest eigenvalue shrinks
  [A1, A2, A3, A4] (Thm. 4.5.6, p. 79).
- C7: Newton's method converges locally at least quadratically to a zero of a vector field with
  invertible Jacobian, for every retraction and affine connection
  [A1, A4] (Thm. 6.3.2, p. 122, Sec. 6.1, p. 120).
- C8: Newton has only local convergence, and its step need not be a descent direction unless the
  Hessian is positive-definite [A1] (p. 121, p. 176).
- C9: The Riemannian trust-region method has liminf |grad f| = 0, and with a Lipschitz gradient,
  accept threshold above zero and a retraction condition, the gradient goes to zero
  [A1, A2, A5] (Thm. 7.4.2, p. 154, Thm. 7.4.4, p. 157).
- C10: The regularity conditions on f and the retraction behind C9 hold for smooth f on compact
  manifolds such as Stiefel and Grassmann (Corollary 7.4.6)
  [A1, A2] (Sec. 7.4, p. 160).
- C11: With truncated CG and residual stop |r| <= |r_0| min(|r_0|^θ, κ), convergence to a
  nondegenerate minimiser is of order min(θ+1, 2), given a good enough, Lipschitz model Hessian
  [A1, A2, A4, A5] (Thm. 7.4.11, p. 163, Eq. 7.10, p. 151).
- C12: Inexact Newton keeps superlinear convergence if the Jacobian error and the linear-solve
  residual shrink with the gradient [A1, A4] (Thm. 8.2.1, pp. 183-184).
- C13: Jacobians approximated by finite differences through a vector transport give superlinear
  convergence as the step h goes to 0, quadratic if h is of order |gradient|
  [A1, A4] (Prop. 8.2.3, p. 186).
- C14: Restricting a scale-invariant cost like the Rayleigh quotient to the sphere isolates its
  minimisers (lowest eigenvalue simple); in flat space Newton just doubles the iterate
  y whenever f(y) is not an eigenvalue of A [A1] (Prop. 2.1.2, pp. 16-17).

## Implementation notes

- Stiefel retraction cost: polar form needs an eigendecomposition of a p×p matrix plus O(np^2)
  work; QR can use modified Gram-Schmidt (source: p. 67).
- QR retraction needs the Q factor with positive diagonal in R (source: p. 66).
- Stiefel tangent projection: P(Z) = (I - X X^T) Z + X skew(X^T Z) (source: Eq. 3.35, p. 56).
- Truncated CG first computes the Cauchy point, so it meets the decrease condition with
  c_1 = 1/2 (source: p. 154).

## Limitations / open questions

- Lie groups and homogeneous spaces are deliberately left out (p. 10).
- Results are asymptotic and deterministic; nothing covers stochastic gradients (reader's
  inference from the chapters read).
- Making the methods numerically efficient is, the authors say, more art than theory (p. 10).

## Related

- related [[edelman2005random]]: uniformly random orthonormal matrices, the natural random
  starting points on these sets.
- related (our setting, untested): our PPO code uses orthogonal initialisation only; keeping a
  weight matrix (e.g. the LSTM's recurrent weights, for long memory) orthogonal during training
  would be a Stiefel-manifold step followed by a QR or Cayley retraction. The book has no
  stochastic-gradient or neural-network results, and no link to games, pixels or GPU kernels.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
