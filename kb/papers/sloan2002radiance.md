---
id: sloan2002radiance
title: "Precomputed Radiance Transfer for Real-Time Rendering in Dynamic, Low-Frequency Lighting Environments"
authors: [Peter-Pike Sloan, Jan Kautz, John Snyder]
year: 2002
venue: SIGGRAPH 2002 (ACM TOG 21(3))
url: https://www.microsoft.com/en-us/research/publication/precomputed-radiance-transfer-real-time-rendering-dynamic-low-frequency-lighting-environments/
arxiv:
doi: 10.1145/566654.566612
pdf_sha256: bafdbb3fe579a2ca0d1117fd38c9dd48e968e3c8806118112e83b4e3cbd604ad
tags: [radiance-transfer, spherical-harmonics, global-illumination, soft-shadows, real-time-rendering]
area: graphics
area2:
status: read
read: 2026-12-17
---

# Precomputed Radiance Transfer for Real-Time Rendering in Dynamic, Low-Frequency Lighting Environments

## TL;DR

Simulates offline how a rigid object shadows and bounces light onto itself, storing at each point a
short vector (diffuse) or matrix (glossy) in spherical harmonics. At run time, smooth lighting
times that vector or matrix gives soft shadows and interreflections in real time.

## Problem

Lighting from large sources needs an integral over all directions plus shadows and bounces, too
slow for real time. Earlier methods prefilter the light but ignore shadowing, or handle shadows
only from small sources (Sec. 1, p. 1, Sec. 2, pp. 2-3).

## Method

### Setup

- Input: a 3D object (mesh, a point grid on a plane, or a volume) and, at run time, incoming light
  sampled at one or a few points near it (Sec. 4, p. 3, Sec. 6, p. 6).
- Spherical harmonics (SH) are basis functions on the sphere, like Fourier terms on a circle.
  Keeping n bands means n² coefficients; they give a smoothed version of the light. Because the
  basis is orthonormal, the integral of light times transfer is a dot product, and rotating the
  input does not cause aliasing (Eq. 1, Eq. 4, Eq. 5, Sec. 3, p. 3).

### Architecture and sizes

- Diffuse: a transfer vector of 9 to 25 numbers per point; exit light = vector · light
  coefficients (Eq. 8, pp. 1-4).
- Glossy: a transfer matrix per point (25×25 in Table 1; non-square, e.g. 25×9, is offered for
  low-frequency light) gives the SH coefficients of the light
  arriving at the point, then convolved with a Phong-like lobe and evaluated in the reflection
  direction (Eq. 9, Eq. 12, Sec. 4.2, pp. 4-6, Table 1, p. 7).
- Neighbourhood transfer stores matrices on a 3D grid around an object so it can shadow receivers
  unknown in advance; the glider's are 9×25 (Sec. 8, p. 7, Table 1, p. 7).

### Objective

- Not learned. The stored transfer is the SH projection of cosine × visibility (shadowed), plus
  light reflected from the object itself (interreflected) (Eq. 10, Sec. 4.1, p. 4).

### Training and compute

- Precomputation is a ray-traced simulation with 10k-30k quasi-random directions per point, a
  shadow pass then bounce passes until the energy falls below a threshold (Sec. 5, p. 5); 8
  minutes to 4.4 hours per model on a 2.2 GHz Pentium 4, ATI Radeon 8500 (Table 1, p. 7).

### Design choices

- SH over other bases such as spherical wavelets, for rotational invariance (C6).
- 25 coefficients (n = 5) as the hardware-friendly default (C3, C4).
- Lighting sampled at several ICP-chosen points for local variation, instead of only the centre
  (C15; Sec. 6.1, p. 6).
- Mirror surfaces are traced through, which gives caustics (C1; Sec. 5, p. 6).

## Assumptions

- A1: The lighting is low-frequency (large-scale, smooth) (Abstract, Sec. 1, p. 1).
- A2: The object is rigid: it may move as a whole but not deform or move one part against another
  (Sec. 4.3, p. 5).
- A3: Incoming light varies little over the object apart from its own effect, or is sampled finely
  enough near it (Sec. 4, p. 3, Sec. 4.1, p. 4).
- A4: No blockers or light sources intrude into the object's convex hull (Sec. 4.3, p. 5).
- A5: Surfaces are diffuse, so outgoing light does not depend on view (Sec. 4.1, p. 4).
- A6: Gloss is a circularly symmetric (Phong-like) lobe and not highly specular (Sec. 1, p. 1,
  Sec. 4.2, p. 4).
- A7: For interreflections, material properties are fixed at precomputation and lighting is the
  same over the whole object (Sec. 4.1, p. 4, Sec. 4.3, p. 5).
- A8: For neighbourhood transfer, lighting is nearly constant over the object's whole
  neighbourhood, no other object intrudes, and the neighbourhood covers the cast shadows
  (Sec. 8, p. 7).
- A9: Speeds are for 2002 desktop hardware (reader's inference, Table 1, p. 7).

## Claims

- C1: Diffuse self-transfer with shadows, interreflections and caustics reduces run-time shading to a dot
  product of 9-25 element vectors, with a cost that does not depend on the number or size of light
  sources [A1, A2, A3, A4, A5, A7] (Abstract, Sec. 1, p. 1).
- C2: Glossy objects need a transfer matrix applied to the light and then a convolution with the
  gloss lobe; more bands are needed for the transferred light as gloss increases
  [A1, A2, A3, A4, A6] (Sec. 4.2, Sec. 4.3, p. 5).
- C3: With self-shadowing, 9 coefficients (second order) may be inaccurate even in smooth
  lighting; 4th or 5th order gives good results on typical meshes [A1, A5]
  (Sec. 4.1, p. 4).
- C4: Small lights need more SH bands than large ones; 25 coefficients give good results; high
  orders ring, noticeably only on very simple models, and windowing the higher bands reduces it
  [A2, A5] (Sec. 9, p. 8, Fig. 10, p. 9).
- C5: Under very high-frequency lighting the method still gives pleasing images without temporal
  artifacts, with blurred self-shadows; the result "looks, and indeed is, identical" to blurring
  the incident lighting
  [A2, A5] (Sec. 9, p. 8).
- C6: Because SH is rotationally invariant, dynamically sampled lighting does not produce the
  shading "wobble" that other bases with as many coefficients would [A1] (Sec. 9, p. 8).
- C7: Diffuse surface models (5 of the 10 rows: 50k-100k vertices or a 256×256 grid) render at
  83-129 Hz [A1, A2, A3, A4, A5, A9] (Table 1, p. 7).
- C8: The three glossy models with 25×25 matrices (50k-150k vertices), multiplied in software,
  render at 1.7-3.6 Hz; with the light fixed 7.7-16 Hz, with the view fixed 49-125 Hz
  [A1, A2, A3, A4, A6, A9] (Table 1, p. 7, p. 8).
- C9: A 32³ diffuse cloud volume renders at 40 Hz; the glider's neighbourhood transfer on a
  64×64×8 grid at 4 Hz, or 120 Hz with the light fixed [A1, A2, A8, A9] (Table 1, p. 7).
- C10: For light already band-limited to 6th order, projection to 6th order from six 4×4 cube-map faces has
  about 0.3% average and 1% worst-case squared error; for general signals, assuming bilinear
  reconstruction of the images, six 16×16 faces give 0.2% and 0.5% [] (Sec. 6.2, p. 6).
- C11: Taking one lighting sample (render, read back, project) takes about 1.16 ms on a
  Pentium III 933 with a Radeon 8500 [A9] (Sec. 6.2, p. 6).
- C12: Interreflections cost only precomputation, not run time, and bounces after the first or
  second change little for typical materials [A2, A7] (Sec. 5, p. 5, Fig. 12, p. 10).
- C13: Self-shadowing needs no depth tolerances, unlike shadow buffers [A2] (Sec. 9, p. 8).
- C14: Neighbourhood transfer casts soft shadows, glossy reflections and caustics onto receivers
  unknown at precomputation, and needs matrices even for diffuse receivers [A1, A2, A8]
  (Sec. 8, p. 7).
- C15: Shadowed transfer without interreflections lets materials change at run time and stays
  correct under local lighting variation that is sampled finely enough [A2, A3, A4]
  (Sec. 4.1, p. 4, Sec. 4.3, p. 5).

## Implementation notes

- Index i = l(l+1) + m + 1 for band l; the real basis is built from Legendre polynomials by
  recurrence (source: Sec. 3, p. 3).
- Rotate the few lighting samples into the object's frame rather than every transfer vector
  (source: Sec. 6, p. 6).
- Signed coefficients need a shader number range beyond [-1,1]; colour takes three passes
  (source: Sec. 6, p. 6).
- Directions are binned on a bisected icosahedron (512-2048 equal-area bins) to cull rays
  (source: Sec. 5, p. 5).
- Supersample the cube map by 2 and box-filter before projection (source: Sec. 6.2, p. 6).
- On a modern GPU the diffuse case is one small dot-product kernel per point and channel; storing
  25×3 floats per point is the memory cost (source: assumption).

## Limitations / open questions

- Baked-in materials for interreflections, rigid objects only, errors from intruders
  (Sec. 4.3, p. 5); neighbourhood shadows from several objects are hard to combine (Sec. 8, p. 7).
- Compression of transfer fields is unaddressed; deformable characters are future work
  (Sec. 10, p. 8).
- Inconsistencies: the text names the slow matrix models as teapot, buddha and glider, but the
  table's glossy tyrannosaur is as slow (2.2 Hz) (Sec. 9, Table 1, p. 7); Fig. 9 says 130 Hz for
  the ring, the table 94 (p. 7, p. 9); the table's figure numbers for the bird and teapot don't
  match the captions (p. 4, p. 7).
- Reader's remark on C3: by the paper's n² rule 9 coefficients is n = 3 bands, so "second order"
  there counts the highest band index (Sec. 3, p. 3, Sec. 4.1, p. 4).
- Open question: how large a transfer field fits a scene of many objects today? Not asked here.

## Related

- related [[saito2024relightable]]: learns, per Gaussian, the SH diffuse transfer precomputed here;
  dropping its higher SH orders blurs shadows ([[saito2024relightable#C5]]).
- related (our setting, untested): a candidate for relighting and soft shadows in the splat
  renderer (one SH dot product per splat) for rigid pieces under smooth light; moving or deforming
  physics parts break A2. No connection to the game-playing agents, memory or PPO.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
