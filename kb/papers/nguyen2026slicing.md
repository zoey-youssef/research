---
id: nguyen2026slicing
title: Optimal Sliced Wasserstein via Slicing Measures
authors: [Khai Nguyen]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2612.38371
arxiv: 2612.38371
doi:
pdf_sha256: 6c7a3a511001b24643ca59685c0dd1567c4f4bf8d8eaf2c93e9b3a00e1f01239
tags: [optimal-transport, sliced-wasserstein, lower-bounds, point-clouds, dataset-distance, metric]
area: maths-foundations
area2:
status: read
read: 2026-12-27
---

# Optimal Sliced Wasserstein via Slicing Measures

## TL;DR

Sliced Wasserstein compares point sets by sorting 1D projections but underestimates the true distance.
Letting the projection weights sum to more than 1, limited only so that the result stays a lower bound,
gives a metric much tighter than sliced variants, computed by gradient ascent in linear memory.

## Problem

The Wasserstein (optimal transport) distance needs the n x n cost matrix, so O(n^2) memory. Sliced
Wasserstein (SW) projects onto lines and sorts, O(n log n) time and O(n) memory, but every variant that
averages over a probability distribution of directions, including max-SW (best single direction), is a
loose lower bound: it can give half the true squared distance (p. 2, Sec. 1).

## Method

### Setup

- Input: two distributions (in practice weighted point sets) on R^d, or any Polish space with a ground
  cost. Output: a lower bound of the transport cost that is a distance (p. 6, p. 7, Sec. 3.1).
- Plain example: three equal points at the corners of a triangle on the unit circle against their
  mirror image through the centre. The true squared distance is 1; the best single direction, and any
  orthonormal basis, give 1/2; three directions at 30, 90 and 150 degrees with weight 2/3 each (total
  weight 2) give exactly 1 (p. 10, Fig. 1, App. A.7).

### Architecture and sizes

- A slicing measure is a nonnegative measure on projection functions that is feasible: the weighted
  sum of squared projected differences never exceeds ||x - y||^2 for any x, y; for linear projections
  S = sum of w theta theta^T <= I, so total weight can reach d (p. 6, Def. 1, p. 7, Eq. 10).
- OSW is the supremum of the sliced cost over feasible measures; for a finite list of L projections it
  is a maximisation over a matrix A with operator norm at most 1 of the sum of 1D costs of its rows
  (p. 7, Def. 2, p. 8, Eq. 12).
- Nonlinear version: replace the rows by a jointly 1-Lipschitz map G: R^d -> R^L, built as distance-to-point
  slicers with K = 5 anchors or networks with GroupSort activations (p. 12, p. 13, Sec. 3.3, p. 42, App. B.1).
- Networks: three linear layers, hidden width 64, orthogonalised weights; L = min(2d, 10) for d <= 10,
  else k = 10 nonlinear and d - k linear (p. 42, p. 43, App. B.1).

### Objective

- Maximise J(A) = sum over rows of W2^2 of the projections, subject to ||A||_op <= 1 (p. 11, Eq. 16).

### Training and compute

- Projected (sub)gradient ascent: each step sorts L projections, takes the gradient from the 1D optimal
  plans and clips A's singular values at 1. Per step O(L(n+m) log(n+m) + L(n+m)d + Ld min(L,d)) time,
  O(L(n+m) + Ld) memory (p. 11, Sec. 3.2).
- The problem is not concave: one start (the Gaussian frame, from the two covariances, or a random
  tight frame for L > d), one run, at most 1000 iterations (p. 12, p. 42, App. B.1).
- Nonlinear: Adam, at most 500 steps per stage, two stages (one projection, then all L)
  (p. 13, p. 14, p. 42, p. 43).
- Hardware: one NVIDIA RTX PRO 5000 GPU for sliced quantities; exact W by POT network simplex
  (p. 43, App. B.1).

### Design choices

- Drop the unit-mass condition of a slicing distribution; only the feasibility condition is needed (C1).
- Use non-orthogonal directions, not only an orthonormal basis (o-OSW): C5, C6.
- Jointly, not individually, 1-Lipschitz nonlinear projections; per-projection Lipschitz would allow
  the sum to reach L times the cost (p. 13).
- Progressive two-stage training of G (p. 13, p. 14); no ablation.

## Assumptions

- A1: Squared Euclidean cost (p = 2) on R^d and measures with finite second moments (p. 7, p. 8, Sec. 3.2).
- A2: Linear projections onto unit vectors on R^d with Euclidean ground cost (p. 7, Sec. 3.2).
- A3: Measures supported in a ball of radius R, samples i.i.d. (p. 10, Thm. 3).
- A4: Values are what one ascent run from one start reaches: a lower bound of the supremum (p. 12).
- A5: A jointly 1-Lipschitz map G from R^d to R^L (p. 12, Eq. 18).
- A6: Experiments on the paper's pairs: synthetic Gaussian, Student t and Gaussian-mixture samples in
  d = 10 and 50, 2D/3D point clouds, image colours, and MNIST / CIFAR-10 subsets with n <= 2000
  (p. 19, p. 16, p. 24).
- A7: General setting: X is a Polish space, p >= 1, the ground cost is lower semicontinuous and the
  one-dimensional cost h is lower semicontinuous and convex (p. 6, Sec. 3.1).
- A8: (X, c) is a Polish metric space and h(t) = |t| (Thm. 1, p. 7).
- A9: Labelled points are mapped to a Euclidean space (features plus class coordinates), where the
  squared distance is itself a lower bound of the dataset distance's ground cost (p. 23, p. 24).
- A10: The dimension d is at least 2 (Prop. 5, p. 13).

## Claims

- C1: A slicing measure gives a sliced cost at most the transport cost for every pair of measures if and,
  when each Dirac has finite cost, only if the pointwise sum of projected costs never exceeds the ground
  cost [A7] (Prop. 1, p. 6).
- C2: For h(t) = |t| on a Polish metric space OSW is a pseudo-metric, and a metric if the Lipschitz
  projections determine measures; for linear projections it is a metric metrising weak convergence
  with p-th moments [A2, A7, A8] (Thm. 1, Prop. 2, p. 7).
- C3: The optimum is attained by at most d(d+1)/2 directions with sum of w theta theta^T = I, and has
  a dual: the smallest trace of a matrix Lambda with theta^T Lambda theta >= F(theta) for all directions,
  F the 1D cost [A1, A2] (Thm. 2, p. 8).
- C4: max-SW^2 <= d max-d-SW^2 <= OSW_{2,d}^2 <= OSW^2 <= min(W2^2, d max-SW^2), and d SW^2 <= OSW^2
  [A1, A2] (Prop. 3, p. 8).
- C5: OSW equals W2 when the optimal map moves each coordinate of an orthonormal basis separately by a
  nondecreasing function, including all Gaussian pairs; for Gaussians with nonsingular first covariance, K
  orthonormal directions reach W2^2 if and only if the span of range(I - A) and the mean shift has
  dimension at most K, A the transport matrix [A1, A2] (Prop. 4, p. 9).
- C6: Orthonormal bases are not optimal in general: on the triangle pair OSW^2 = W2^2 = 1 while the best
  orthonormal basis gives 1/2 [A1, A2] (Fig. 1, p. 10, App. A.7).
- C7: For linear projections and supports in a ball of radius R, E|OSW^2(mu_n, nu_n) - OSW^2(mu, nu)| <= 70 d R^2 / sqrt(n),
  also with L projections; the rate in n does not depend on d [A1, A2, A3] (Thm. 3, p. 10).
- C8: max(W1^2, max-SW^2) <= nonlinear OSW with one projection <= with L projections <= W2^2, linear
  OSW <= nonlinear for L >= d(d+1)/2, and for d >= 2 and epsilon in (0,1) pairs exist (a circle against
  the same with mass epsilon moved to its centre) where one radial projection is exact and linear OSW is at most (pi^2/2) epsilon^2
  against epsilon [A1, A2, A5, A10] (Prop. 5, p. 12, p. 13).
- C9: One 1-Lipschitz projection cannot recover W2 even for two atoms per measure in R^2, while two
  linear projections do (W2^2 = 160) [A1, A2, A5] (p. 14, p. 15).
- C10: On ten point-cloud flows (10000 particles), by the distance to the Wasserstein flow averaged
  over the 100 steps (mean of three seeds for losses with a random start or directions), OSW with
  d(d+1)/2 projections is closer than orthonormal OSW, SW, EBSW, max-SW, max-d-SW and the observable Wasserstein on
  all ten, but closer than d SW^2 (uniform directions with mass d) on only seven; this is an average, and at the
  last step of Three Blobs d SW^2 and EBSW are closer [A1, A2, A4, A6]
  (Table 1, p. 17, Table 6, p. 43, p. 45, p. 16, Fig. 4, p. 18).
- C11: On the same ten flows the nonlinear network version with L projections has the smallest
  distance averaged over the 100 steps of all losses (tied on Three Blobs; mean of three seeds where
  random; at the last step of Three Blobs d SW^2 and EBSW are closer), at 1.85 s per step against 0.06 s for linear OSW with d(d+1)/2
  directions and 11.7-12 s for exact W2^2 [A1, A4, A5, A6] (Table 1, p. 17, Table 6, p. 43, p. 16,
  Fig. 4, p. 18).
- C12: On 50 pairs with n = 10000, median ratio to W2^2 is 0.695 (d = 10) and 0.346 (d = 50) for linear
  OSW with 2d projections, against 0.480 and 0.215 for d SW^2, 0.048 and 0.004 for SW^2; the
  orthonormal version is within 0.003 of it, so most gain comes from the mass [A1, A2, A4, A6]
  (Table 2, p. 21, p. 20).
- C13: On mixtures, OSW_{2,2d} exceeds orthonormal OSW on 9 of 10 pairs at both d (stated in the text; no per-pair table
  is given), but on the other
  pairs optimised values often fall below it because the ascent is not optimal; on shifts at d = 10,
  d SW^2, a Monte Carlo estimate that can slightly exceed W2^2, has the highest median ratio (0.503)
  [A1, A2, A4, A6] (p. 20, p. 21, Table 3, p. 22, p. 42).
- C14: Time on n = 10000 pairs at d = 10: 0.02 s for SW, 0.14-0.85 s for linear OSW, 3.5 s for the
  nonlinear network version, 33.8 s for exact W2^2; at n = 1000 exact W2 is faster than nonlinear OSW,
  and at n = 100000 W2 was not run because its cost matrix alone needs 80 GB [A2, A4, A6] (Table 2, p. 21,
  p. 22, Fig. 10, p. 23).
- C15: As a lower bound of the optimal transport dataset distance on MNIST / CIFAR-10 subsets, OSW is
  several times tighter than the sliced variants (median ratio 0.106 / 0.069 with d directions, 0.113 /
  0.066 with 1004, against at most 0.020 / 0.009), yet still far from it, and nonlinear variants add little because only 10 of 804 projections
  are nonlinear [A1, A2, A4, A6, A9] (Table 4, p. 24).

## Implementation notes

- Weights and directions are one matrix: row a_l = sqrt(w_l) theta_l; constraint ||A||_op <= 1
  (source: p. 11, Sec. 3.2).
- Step size starts at 1/(4 lambda_max) of the pooled covariance, halved until the value does not drop,
  times 1.5 after each accepted step; stop when relative gain <= 1e-5 for 5 steps (source: App. B.1, p. 42).
- For d > 200 the ascent is restricted to the span of the 200 highest-cost directions of the Gaussian
  frame (source: App. B.1, p. 42).
- For d = 2 or 3, a linear program over a grid of directions solves it without the nonconvexity
  (source: p. 12, Sec. 3.2).
- Code to be released at github.com/khainb/OSW (source: p. 15, Sec. 4).

## Limitations / open questions

- The dimension-free rate is for linear projections only: the supremum over all 1-Lipschitz maps
  inherits the sample complexity of W1, which suffers from the curse of dimensionality (p. 13). The
  nonlinear variant, the best performer in C11, carries that cost.
- The computed value depends on the start, more so for nonlinear projections, especially with one
  (p. 25, Sec. 5).
- Each step needs L sorts and an SVD, so OSW costs more than SW and max-SW (p. 25, Sec. 5).
- The structure of feasible measures is studied only for p = 2 (p. 25, Sec. 5).
- Open in the paper: whether the factor d in C7 and the d(d+1)/2 count are needed, and whether
  nonlinear OSW tends to W2 as L grows (p. 25, Sec. 5).
- Table 2: the best Kendall rank agreement at d = 10 is the one-projection network (0.812), so tighter
  does not always mean better ranking (Table 2, p. 21).
- Open question: how tight is it on features of a learned encoder, where d is in the hundreds?

## Related

- related [[cuturi2013sinkhorn]]: the entropic alternative for speeding up transport, which this paper
  contrasts by memory (p. 1).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
