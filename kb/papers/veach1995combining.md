---
id: veach1995combining
title: Optimally Combining Sampling Techniques for Monte Carlo Rendering
authors: [Eric Veach, Leonidas J. Guibas]
year: 1995
venue: SIGGRAPH 1995
url: https://graphics.stanford.edu/papers/combine/
arxiv:
doi: 10.1145/218380.218498
pdf_sha256: 05b715c177960388ce9e5f33087ab1f1510cd1d69040f71815abbe2e3eff4a11
tags: [monte-carlo, importance-sampling, multiple-importance-sampling, variance-reduction, rendering]
area: graphics
area2:
status: read
read: 2026-12-17
---

# Optimally Combining Sampling Techniques for Monte Carlo Rendering

<!-- Read as the authors' PostScript https://graphics.stanford.edu/papers/combine/paper-bw.ps (full
paper, low-resolution grayscale images), converted with ps2pdf; pdf_sha256 is of the converted
PDF, the PostScript's sha256 is c1c7926a280009df45e1df7c9b67d264757d3e33f2073d37c0113c00f95b42cc.
Page numbers are that PDF's 10 pages. -->

## TL;DR

To estimate one integral with samples from several distributions, weight each sample by how likely
every distribution was to produce it (balance and power heuristics). The estimate stays unbiased
and its variance is provably near the best over all such weightings.

## Problem

A Monte Carlo estimate averages f(x)/p(x) over random points x drawn with density p; it is right on
average, but noisy where p is small and f is large (Sec. 2.2, p. 2). In rendering, no single
sampling strategy is good everywhere: sampling the light source works for small lights and rough
surfaces, sampling the surface's reflectance (BRDF) for large lights and shiny surfaces (Sec. 2.3,
p. 2, p. 3, Sec. 4.1, p. 5). The usual fix splits the domain into regions by hand (Sec. 1, p. 1).
The paper asks how to combine samples from several given strategies with the least variance.

## Method

### Setup

- Integrand f over a domain, n given densities p_1..p_n, and only two operations: draw from any
  p_i, and evaluate f and every p_i at any point (Sec. 3, p. 4).
- Multi-sample model: n_i independent samples from each p_i, counts fixed in advance; the estimate
  is Σ_i (1/n_i) Σ_j w_i(X_ij) f(X_ij)/p_i(X_ij), unbiased if Σ_i w_i = 1 wherever f ≠ 0 and
  w_i = 0 wherever p_i = 0 (Eq. 11, Sec. 3.2, p. 4).
- One-sample model: pick technique i at random with probability c_i, draw one point, weight it by
  w_i(X) f(X)/(c_i p_i(X)) (Eq. 16, Sec. 3.5, p. 5).

### Architecture and sizes

- Balance heuristic: w_i = c_i p_i / Σ_j c_j p_j, with c_i the fraction of samples from p_i; it
  equals drawing from the mixture p̄ = Σ c_i p_i and using f/p̄ (Eq. 10, Eq. 12, Sec. 3.1, Sec. 3.3, p. 4).
- Cutoff heuristic: zero weight if p_i < α·p_max, the rest renormalised; power heuristic:
  w_i = p_i^β / Σ_j p_j^β; maximum heuristic (β = ∞): weight 1 on the largest density. With unequal
  counts, p_i is replaced by n_i·p_i (Eq. 13-15, Sec. 3.4, p. 5, footnote 2).

### Objective

- Minimise the variance of the combined estimator over the weighting functions, keeping it unbiased
  (Sec. 3.3, p. 4).

### Training and compute

- none

### Design choices

- Weights depend on position and on every density at that point, not on which technique drew the
  sample alone (C1, C2).
- Power heuristic with β = 2 preferred: it sharpens the balance weights when one density matches f
  well (C4, C7) (Sec. 3.4, p. 5, Sec. 5.1, p. 9).
- Weights may use approximate densities, provided the same approximation is used for every i and
  the sampled density p_i(X_i) itself is exact (C11) (Sec. 5.4, p. 9, p. 10).

## Assumptions

- A1: The samples are independent, and the number taken from each density is fixed before sampling
  (Sec. 3, p. 4).
- A2: Every density p_i can be evaluated at any sampled point, not only the one that drew it
  (Sec. 3, p. 4, Sec. 3.3, p. 4).
- A3: The weights are non-negative functions that sum to one (Thm. 1, p. 4, Thm. 2, p. 5).
- A4: Some density is positive wherever f is non-zero, so the weights can sum to one without bias
  (reader's inference, Sec. 3.2, p. 4).
- A5: One sample is drawn from a randomly chosen technique, with probability c_i (Sec. 3.5, p. 5).
- A6: The measured tests are rendering integrals: direct lighting of glossy and diffuse surfaces
  and bidirectional path tracing of one small scene (Sec. 4, p. 5, p. 7, p. 9).

## Claims

- C1: For any non-negative weights summing to one, the balance heuristic's variance is at most
  theirs plus (1/min_i n_i − 1/Σ_i n_i)·F², where F is the integral's value; the gap goes to zero
  as all n_i grow [A1, A2, A3, A4] (Thm. 1, Sec. 3.3, p. 4).
- C2: In the one-sample model the balance heuristic has the smallest variance of all such weightings
  [A2, A3, A4, A5] (Thm. 2, Sec. 3.5, p. 5).
- C3: With equal sample counts, the balance heuristic's variance is at most n times that of any
  unbiased weights and counts plus (n − 1)/N·F², so tuning the counts can gain at most a factor of
  about n, whereas bad weights can raise variance without limit [A1, A2, A3, A4] (Sec. 5.2, p. 9).
- C4: Against the optimal weights, the worst-case variance factor c is 1 + α(n − 1) for the cutoff
  heuristic, 1 + (1/β)·((n−1)(β−1))^(1−1/β) for the power heuristic and (1 + √n)/2 at β = 2, plus
  the additive term of C1 [A1, A2, A3, A4] (App. A, p. 10).
- C5: In the glossy-highlight test, all four heuristics give variance close, on an absolute scale,
  to the better of light-source and BRDF sampling used alone, across surface roughness; they differ
  mainly at the extremes, where balance is worst [A6] (Sec. 4.1, p. 5, Fig. 5, p. 6).
- C6: The paper gives two figures for the share of time its tests spent evaluating densities and
  weights: under 5% and under 10% [A2, A6] (Sec. 4.1, p. 6, Sec. 5.1, p. 9).
- C7: The power heuristic with β = 2 gave the best results overall: like balance in general, much
  lower variance when one density matches f well; when none matches well, the heuristics differ
  little [A6] (Sec. 5.1, p. 9).
- C8: For direct lighting next to an area light, combining light-source sampling (emitted power) and
  hemisphere sampling with the power heuristic does well at all distances, where each alone fails
  near or far from the light; the combined image uses the samples of both, so more than either
  alone, which the authors call a valid comparison with partitioning, as that also uses both
  [A6] (Sec. 4.2, p. 7, Fig. 6, p. 7).
- C9: Combining bidirectional samples makes path tracing more efficient, shown by an equal-time image
  comparison with no measured error: the power heuristic (β = 2, paths up to length 5, 500×500, 25
  samples per pixel) beside standard path tracing with 56 samples per pixel, which used direct
  lighting and followed caustic paths back to the lights [A6] (Sec. 4.3, p. 7, p. 9, Fig. 9, p. 8).
- C10: Some effects, such as caustics and specular reflections, get almost all their contribution
  from one bidirectional technique, so the other techniques estimate them poorly [A6] (Sec. 4.3,
  p. 9).
- C11: Using approximate densities inside the weights keeps the estimate unbiased, if the same
  approximation is used whichever technique drew the sample; poor approximations only add variance
  [A3, A4] (Sec. 5.4, p. 10).

## Implementation notes

- Densities over directions must be converted to densities over surface area before comparing:
  p(x) = p(ω)·cos θ / ‖x − x′‖² (source: Eq. 9, Sec. 2.3, p. 3).
- In bidirectional path tracing, one long light path and one long eye path are generated per sample
  and every prefix is joined to every suffix; the samples in such a group are dependent, which the
  authors say does not appear to matter much (source: Sec. 4.3, p. 9).
- Russian roulette suppresses small contributions to save visibility tests, without bias
  (source: Sec. 4.3, p. 9).
- The density of a bidirectional path is the product of its vertices' sampling densities
  (source: Sec. 4.3, p. 9).

## Limitations / open questions

- The sample counts per technique are fixed in advance; choosing them, adaptively or by rule, is
  left open, and adaptive methods can introduce bias (Sec. 3, p. 4, Sec. 5.5, p. 10).
- The weights need every p_j at the sample; some sampling methods cannot report it (Sec. 5.4,
  p. 9, p. 10).
- The method does not build better sampling distributions, only combines given ones; several bad
  ones do not make a good one (Sec. 1, p. 1).
- Numerical results are variance curves and images, mostly without tables of error values
  (Fig. 5, p. 6, Fig. 9, p. 8).

## Related

- related [[espeholt2018impala]]: V-trace controls the variance of importance-weighted estimates by
  truncating the weights against one behaviour policy; this paper instead changes the denominator,
  mixing all the sampling densities, without truncation.
- related (our setting): untested; reusing data from several behaviour policies (a replay buffer,
  several actors) has the same shape as combining sampling techniques, using the mixture of all
  their densities as the denominator. For our graphics work it applies to ray or path tracing, not
  to rasterised splats. No link to long-horizon memory or our GPU kernels.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
