---
id: seyb2026transmittance
title: "Unbiased Direct Transmittance Estimation for Gaussian Process Implicit Surfaces"
authors: [Dario Seyb]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2612.37980
arxiv: 2612.37980
doi:
pdf_sha256: c64f974f7f6e08836e2071d0f5986b34a4cf18ed42378c940586746451455b09
tags: [transmittance, gaussian-process-implicit-surfaces, monte-carlo, variance-reduction, light-transport]
area: graphics
area2: maths-foundations
status: read
read: 2026-12-27
---

# Unbiased Direct Transmittance Estimation for Gaussian Process Implicit Surfaces

## TL;DR

Estimates how much light gets past a fuzzy, uncertain surface, without rolling a random surface per
ray to see if it is hit, and without missing dips between test points. On short ray segments it is
far less noisy than that; on long ones it is worse, and a sample can cost several times more.

## Problem

A Gaussian process implicit surface (GPIS) describes uncertain geometry as the zero set of a random
field; transmittance is the probability that a ray crosses it without hitting. Sampled methods test
finitely many points, so a ray can dip through the surface and back between them unnoticed, and
extinction-coefficient shortcuts are approximations too (Sec. 1, p. 1, p. 2).

Plain example: a smoke sheet whose exact position is uncertain. The old way rolls one random sheet
per pixel and asks "did the ray hit it?", which gives 0 or 1 and grain. This computes the chance of
getting past three points exactly, then randomly checks one spot for a miss the three points can't
see (Fig. 1, Fig. 2, p. 1, p. 2).

## Method

### In plain words

The surface is uncertain: each possible version of it is a random wavy sheet, and the question is in
what share of versions a light ray gets past (the "transmittance"). The method computes exactly the
chance that the ray is clear at three points, its two ends and its middle. That misses dips through
the surface between them, so it then randomly checks one gap for such a dip and corrects for it.

Terms used below: a "control value" is a first guess that the random part only has to correct; the
"covariance" or "correlation" says how strongly the surface at two points goes together; "bisection"
is halving the gaps again and again; "Rice's formula" gives the average number of times a random
curve crosses zero; the "parity bound" is a guaranteed lower limit on the light that gets through;
a "hit-or-miss test" is the old way, one random surface and a yes or no.

### Setup

- Input: a ray, a Gaussian random field with mean zero (positive is free space) and its covariance;
  output: an estimate of the probability that the ray never crosses zero (Sec. 3, Sec. 4, p. 3).

### Architecture and sizes

- Control value: the probability that the field is positive at both ends and the midpoint, in closed
  form from three correlations (Sec. 4, Eq. 3, p. 4).
- Correction: an infinite series with one term per cell of ever-finer bisection, estimated by
  sampling one term; cells are chosen by closed-form bounds that Rice's formula for the expected
  number of crossings sums exactly (Sec. 5, Eq. 5-7, p. 4).
- Each sample returns one of two values fixed in advance (Sec. 5.1, p. 4).
- A parity lower bound on transmittance falls out without sampling (Sec. 5.2, Eq. 10, p. 5).
- For rays leaving a surface hit, one Gaussian scalar (slope or curvature) is integrated in closed
  form and the grid bias is removed by randomised refinement (Sec. 6, pp. 5-6).

### Objective

- none

### Training and compute

- No training. Timings are on one core of an Intel Xeon Platinum 8573C; the GPU is not timed
  (Sec. 7, Sec. 8, p. 6, p. 10).

### Design choices

- Three-site value as a control variate, since three sites alone cannot be unbiased (Sec. 4,
  App. C, p. 4, p. 15).
- Cells sampled in proportion to their bound, which keeps variance finite (Sec. 5.1, p. 4).
- A finer starting grid for long rays lowers variance and negative samples (App. C, p. 16).

## Assumptions

- A1: The field is a Gaussian process with mean zero along the ray, continuous paths, a finite
  expected number of zeros, all simple and none on a fixed test site (so not the exponential kernel)
  (Sec. 4, Sec. 8, p. 4, p. 10).
- A2: The stationary experiments use the Matérn 5/2 kernel, clipped, stretched or layered
  (Sec. 5.3, App. H, p. 5, p. 24).
- A3: The ray starts in free space and is chosen independently of the field (Sec. 3, p. 3).
- A4: Costs are single-threaded CPU times (Sec. 7, p. 6).
- A5: Segments are short relative to the field's correlation length (Sec. 1, Sec. 5.2, p. 2, p. 5).
- A6: At a surface hit the renderer keeps only a prescribed set of facts about it (the zero, or zero
  and normal or gradient), not the whole incoming path (Sec. 6.1, Sec. 8, p. 6, p. 10).
- A7: The field's correlation has a fourth-order expansion at zero: squared-exponential, or Matérn
  with ν > 2; Matérn 3/2 fails (Sec. 5.2, p. 5).

## Claims

- C1: The forced-crossing estimator's expectation equals the continuous ray's transmittance, and its
  variance is at most B²/4, B being the total weight of the candidate missed crossings
  [A1, A3] (Sec. 5.1, Eq. 8, p. 4).
- C2: 1 − (Lv + θ(L))/2π is a deterministic lower bound on transmittance, exact when a ray crosses at
  most twice; its error grows as L^(9/2) on short Matérn 5/2 rays [A1, A2, A3, A5]
  (Sec. 5.2, Eq. 10, App. B.4, p. 5, p. 14).
- C3: For smooth stationary fields on short segments the variance falls as O(L⁶), against O(L) for a
  hit-or-miss test [A1, A3, A5, A7] (Sec. 5.2, p. 5).
- C4: On Matérn 5/2 rays the variance passes that of hit-or-miss near normalised length 12 (2.56× at
  13.94); a draw takes 0.8 to 2.0 times an adaptive free flight, so at equal time it is the better
  one up to about 11 [A1, A2, A3, A4] (Sec. 7.1, Fig. 6, p. 7).
- C5: On the two-plume scene at about 0.6-0.8 CPU seconds (320×180), one forced sample per pixel has
  RMSE 0.000079, against 0.000527 for 3 midpoint-control samples and 0.07555 for 6 adaptive
  free flights [A1, A2, A3, A4, A5] (Table 3, p. 7).
- C6: Per sample it costs more: a 1536×864 frame takes 15.9 CPU seconds against 2.6 for adaptive
  marching (6.2×) [A2, A4] (Sec. 7.1, p. 7).
- C7: At matched time on the knot shadow and the tinted vessels, forced crossing's RMSE is 0.00068
  and 0.00093, against 0.00139 and 0.00183 (midpoint control), 0.00584 and 0.01112 (adaptive march)
  and 0.00776 and 0.01360 (fixed march) [A1, A2, A3, A4] (Table 6, Fig. 5, p. 7, p. 19).
- C8: With an area light the cheaper midpoint control wins at matched time: RMSE 0.0181 against
  0.0196 [A1, A2, A3, A4] (Sec. 7.1, Fig. 16, App. F.4, p. 8, p. 20, p. 22).
- C9: Precomputed or sampling-free values can be better: a first-passage table has RMSE 1.3e-5 and
  1.8e-5 on knot and vessels (forced 6.8e-4, 9.3e-4; table build time excluded), and on the plumes
  the parity bound has 3.9e-5 (forced 7.9e-5) but fails on the knot and vessels (3.8e-3)
  [A1, A2, A4] (Sec. 7.2, Table 7, p. 8, p. 22).
- C10: A local extinction coefficient overestimates transmittance, with RMSE 4.0 to 5.3e-3 on the
  three stationary scenes [A1, A2] (Sec. 7.2, Table 7, p. 8, p. 22).
- C11: Two rays with equal length and expected crossing count transmit about 0.40 and 0.23, so no
  table indexed by those two quantities suffices for spatially varying fields [A1, A3]
  (Sec. 7.3, Table 4, Sec. 8, pp. 8-10).
- C12: A released fixed-step marcher at step 0.25 lets about 11 extra percentage points of background
  light through the plumes, mostly because it never tests the far endpoint; testing it leaves at most
  0.171 [A2, A3] (Sec. 7.2, Fig. 17, App. F.4, p. 8, p. 21, p. 22).
- C13: For rays leaving a surface the direct estimators cut variance against binary sampling by 9.6×
  to about 9,000× at lengths one and two; at length six forcing still cuts it 18.7× but slope
  integration has 2.7× the binary variance [A1, A2, A6] (Sec. 7.4, App. E, p. 9, p. 19).
- C14: On a heightfield at camera-selected hits, integrating curvature reduces mean RGB variance
  1.36× against a 128-cell sign test and typical one-sample frame time from 54.9 to 22.5 ms;
  a 16-cell test, though, has a better variance-time product (0.816 of the new method's) but passes
  3.1e-4 more mean radiance [A1, A2, A4, A6] (Sec. 7.4, Fig. 9, App. E, p. 9, p. 10, p. 19).
- C15: With a squared-exponential kernel (and some others) transmittance satisfies no
  algebraic differential equation, so no formula from the usual special functions exists; for
  Matérn 5/2 the proof rules out elementary expressions only [A1]
  (App. A, App. B.1, App. B.2, p. 12, p. 14).

## Implementation notes

- A sample is Algorithm 1: skip to a finer level with probability B_2n/B_n, draw an alternating triple
  from a spherical triangle without rejection from the field, then walk earlier sites outward with a
  three-value Markov state until one is negative (source: Alg. 1, Sec. 5.3, App. C, p. 5, p. 15).
- Long segments can give negative samples; clamping them biases radiance (0.05% of samples on the
  mixed field, 0.2% on the dragon shadow) (source: Sec. 8, p. 9).
- The implementation has no level cap and aborts past a 64-bit cell index (source: Sec. 5.3, p. 5).
- Theorems marked machine-checked have Lean 4 sources in the arXiv ancillary files, which were not
  fetched (source: App. B, p. 13).

## Limitations / open questions

- Worse than binary testing on long segments; only CPUs timed, and GPU lanes would wait for the
  longest walk (3.1 state transitions on average, 22.1 for the longest of 32 at L = 0.5) (Sec. 8,
  p. 9, p. 10).
- Conditioning on the whole incoming path is left open (Sec. 8, Sec. 9, p. 10).
- For the offset-field dragon, a step-1 marcher matches the variance-time product and integrating on a
  fixed grid is cheapest, but both are biased (Sec. 7.3, p. 9).
- The author says AI models did much of the derivation, code and writing (p. 10).

## Related

- related [[veach1995combining]]: variance reduction for Monte Carlo light transport by a different route

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
