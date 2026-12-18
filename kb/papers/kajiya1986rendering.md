---
id: kajiya1986rendering
title: The Rendering Equation
authors: [James T. Kajiya]
year: 1986
venue: SIGGRAPH 1986
url: https://www.cs.princeton.edu/courses/archive/fall14/cos526/papers/kajiya86.pdf
arxiv:
doi: 10.1145/15922.15902
pdf_sha256: b1cbd7ab87bec33947e6836b410a1dd994972ce36eca2f01aa66b3ce8347c60c
tags: [light-transport, rendering-equation, path-tracing, monte-carlo, variance-reduction]
area: graphics
area2:
status: read
read: 2026-12-17
---

# The Rendering Equation

## TL;DR

Writes light transport between surfaces as one integral equation, shows earlier rendering methods as
approximations to it, and solves it by Monte Carlo over light paths (path tracing), with tree-based
"hierarchical" sampling to reduce variance.

## Problem

Rendering algorithms model the same physical phenomenon, light scattering off surfaces, but had no
single equation in a form suited to computer graphics (Sec. 1, p. 1). The paper says the underlying
idea is long established in radiative heat transfer and only the form is new (Sec. 1, p. 1).

## Method

### Setup

- Unknown: the transport intensity I(x, x') from surface point x' to x, over the union of all
  surfaces, including an enclosing background hemisphere (Sec. 1, p. 1).
- I(x, x') = g(x, x') [ε(x, x') + ∫ ρ(x, x', x'') I(x', x'') dx''], where g is the geometry term,
  ε the emittance and ρ the scattering term (Sec. 1, Eq. 1, p. 1).
- g is 0 when the two points can't see each other and 1/r² when they can, r their distance
  (Sec. 2, p. 2). Eq. 2-13 relate these transport quantities to ordinary radiometric intensity,
  emittance and BRDF (Sec. 2, pp. 2-3).

### Architecture and sizes

- Written as (1 − gM) I = gε, with M the integral operator, the solution is the Neumann series
  gε + gMgε + gMgMgε + …: direct light, once-scattered light, and so on (Sec. 3, p. 3).
- Monte Carlo solution by Markov chain (von Neumann and Ulam): pick a point seen through a pixel,
  add its emitted intensity, then along a path pick the next point, compute g and ρ and add the
  contribution (Sec. 4, p. 4). Shooting a ray and taking the nearest hit picks the next point
  (Sec. 4, p. 5).
- Hierarchical sampling keeps a tree (k-d tree in several dimensions) of cells; each new sample
  splits a leaf and lands in its empty half (Sec. 5, p. 5).

### Objective

- Estimate each pixel's intensity; hierarchical integration sums sample values weighted by cell
  volume, a Riemann sum updated up the tree (Sec. 5, p. 5).

### Training and compute

- No training. Fig. 5: two 256×256 images at 40 paths per pixel on an IBM-4341. Fig. 6: 512×512,
  40 paths per pixel, IBM 3081, 1221 CPU minutes (Sec. 7, p. 7).

### Design choices

- One path per sample (branching ratio 1) instead of a ray tree (C11, C12) (Sec. 6, p. 6).
- Ray types (reflection, refraction, shadow) kept in the wanted proportions by varying each type's
  probability; the alternative, random choice with reweighting, is described but not the one
  implemented (Sec. 6, p. 6).
- Sequential sampling on a tree, to combine it with stratification (C7) (Sec. 5, p. 5).
- Final images use multidimensional sequential sampling for ray directions, light points and the
  aperture, and hierarchical integration for antialiasing; no adaptive or importance sampling
  variant (C9) (Sec. 7, p. 7).

## Assumptions

- A1: Geometrical optics: only time-averaged intensity is modelled, with no phase, so no
  diffraction (Sec. 1, p. 1).
- A2: The media between surfaces have a homogeneous refractive index and don't scatter light
  themselves (Sec. 1, p. 1).
- A3: The spectral radius of the scattering operator is below one, as it is for passive surfaces
  (Sec. 3, Sec. 4, pp. 3-4).
- A4: Monte Carlo transition probabilities are positive wherever the operator is nonzero
  (Sec. 4, p. 4).
- A5: Surfaces are perfectly diffuse: reflectance has no angular dependence (Sec. 3, p. 3).
- A6: Surfaces are passive, so first-generation and light-source rays carry most of a pixel's
  variance (Sec. 6, p. 6).

## Claims

- C1: The one equation (Eq. 1) subsumes a wide variety of rendering algorithms, which can be seen as
  more or less accurate approximations to its solution [A1, A2] (Sec. 1, p. 1).
- C2: Unlike the radiosity equation, Eq. 1 makes no assumption about the reflectance
  characteristics of the surfaces [A1, A2] (Sec. 1, p. 1).
- C3: The classical "Utah" shading method is the two-term approximation gε + gMε0: only the first
  scattering, visibility computed only toward the eye (so no shadows), and point lights
  [A1, A2] (Sec. 3, p. 3).
- C4: Whitted ray tracing is the series with a scattering operator of two delta functions (mirror
  reflection and refraction) plus a cosine diffuse term; distributed ray tracing spreads the deltas
  into distributions evaluated by Monte Carlo [A1, A2] (Sec. 3, p. 3).
- C5: For perfectly diffuse surfaces, Eq. 1 integrated over the hemisphere reduces to the radiosity
  equation of Goral et al. [A1, A2, A5] (Sec. 3, Eq. 19, pp. 3-4).
- C6: In the limit, the Monte Carlo estimate doesn't depend on the choice of path transition
  probabilities, but the rate of convergence depends strongly on it [A3, A4] (Sec. 4, p. 4).
- C7: Sequential sampling on a tree of cells gives stratified samples without knowing the sample
  count in advance, which jittered sampling on a fixed uniform grid needs [] (Sec. 5, p. 5).
- C8: Early evidence suggests hierarchical integration is better than plain Monte Carlo
  integration; its analysis is left to a companion paper [] (Sec. 5, p. 5, Fig. 3, p. 7).
- C9: Criteria for adapting the sampling to the integrand had not been very successful, and none
  was used for the final images [] (Sec. 5, p. 6).
- C10: Following the nearest ray hit acts as importance sampling, skipping occluded point pairs
  whose integrand is zero, whereas radiosity relaxation takes energy from all surfaces
  [A1, A2] (Sec. 4, p. 5).
- C11: Branching ray tracing spends most of its work on higher-generation rays that add least to
  variance; path tracing shoots as many first-generation as higher-generation rays [A6]
  (Sec. 6, p. 6).
- C12: For scenes with much reflection and refraction, shooting one probabilistically chosen path
  instead of a ray tree gives a "remarkable speed up" for little programming work [A6] (Sec. 6, p.
  6).
- C13: On one test model at 256×256 and 40 paths per pixel, ray tracing (ambient set to 0, one
  branch per hit) took 401 CPU minutes and the integral-equation method 533; only the latter shows
  indirect light in the sphere's shadow and light bounced from the sphere onto the base plane
  [A1, A2] (Sec. 7, Fig. 5, pp. 7-8).
- C14: The method renders caustics from glass balls and colour bleeding between surfaces; the colour
  on the grey objects would be missing from a ray-traced image (opaque surfaces Lambertian)
  [A1, A2]
  (Sec. 7, Fig. 6, pp. 7-8).

## Implementation notes

- 40 paths per pixel, fixed, for both figures; no variance-based stopping (source: Sec. 7, p. 7).
- Each hit draws one random variable from the specular, diffuse and transmission coefficients to
  choose the ray to shoot; a random point on each light is the target of an illumination ray
  (source: Sec. 7, p. 7).
- The tree's subnode choice: take a leaf if either child is one; otherwise the shallower, balanced
  side; otherwise random (source: Sec. 5, p. 5).
- Reader's inference: a modern implementation would use pdf-weighted estimators with the 1/p factors
  written out; the paper gives them only for the finite-dimensional case (source: assumption).

## Limitations / open questions

- No phase, diffraction, participating media or varying refractive index; wavelength and
  polarisation are not written into Eq. 1, though the paper calls adding them straightforward
  (Sec. 1, p. 1).
- The paper is inconsistent here: Sec. 6 says adaptive hierarchical integration subsamples the
  pixel and median-split importance sampling chooses directions (p. 6), while Sec. 7 says no
  adaptive or nonuniform sampling was used and importance sampling not yet implemented (p. 7).
- Reader's observation: C12's speed-up comes with no timing comparison (p. 6).
- Open question: the timings in C13 are at equal path count, not equal error, and no error is
  measured, so they don't say which method is more efficient.
- Open question: the printed numbering has two equations numbered 2 (the radiometric one, p. 2, and
  the Neumann series, p. 3), so "Eq. 2" is ambiguous in citations.

## Related

- related [[saito2024relightable]]: learns a radiance transfer function for avatar Gaussians, a
  learned stand-in for the light arriving and scattering at a surface that Eq. 1 writes as an
  integral.
- related (our setting): PPU/splat graphics, untested: Monte Carlo path sampling and variance
  reduction are a reference for any light transport added to our rendering; no splat or PPU use is
  shown here. None for game agents, memory or PPO.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
