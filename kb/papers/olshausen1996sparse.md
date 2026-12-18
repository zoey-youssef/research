---
id: olshausen1996sparse
title: Emergence of simple-cell receptive field properties by learning a sparse code for natural images
authors: [Bruno A. Olshausen, David J. Field]
year: 1996
venue: Nature 1996 letter
url: https://rctn.org/bruno/papers/nature.html
arxiv:
doi: 10.1038/381607a0
pdf_sha256: 5d43b5bcb28012c6fd2f67afd78a484585874ed2400fa4de0caba1a243efd17d
tags: [sparse-coding, receptive-fields, unsupervised-learning, natural-image-statistics, classic]
area: representation-learning
area2:
status: read
read: 2026-12-17
---

# Emergence of simple-cell receptive field properties by learning a sparse code for natural images

## TL;DR

Learns linear basis functions for natural image patches by trading reconstruction error against
a sparseness cost. The learned set is localized, oriented and bandpass, like simple cells in
primary visual cortex, which principal components are not.

## Problem

Simple cells have localized, oriented, bandpass receptive fields; earlier unsupervised learners
of natural images had not produced a full set with all three that spans the image space
(Abstract, p. 1). PCA only removes pairwise correlations and yields non-local functions (p. 1).

## Method

### Setup

- An image patch is modelled as a linear sum of basis functions φ_i with coefficients a_i
  (Eq. 1, p. 1).
- Data: 16×16 patches from ten 512×512 natural scenes of the American northwest, filtered by a
  whitening and low-pass filter R(f) = f·exp(-(f/f0)^4), f0 = 200 cycles/picture (Fig. 4, p. 3).

### Architecture and sizes

- 192 basis functions on 16×16 patches (Fig. 4, p. 3). The algorithm allows overcomplete,
  non-orthogonal sets (p. 2).

### Objective

- Minimise squared reconstruction error plus λ times the sum of S(a_i/σ) (Eq. 2-4, p. 1, p. 2).
  S = log(1+x²) for the natural-image run; -exp(-x²) and |x| give similar results (p. 2,
  Fig. 4).

### Training and compute

- Coefficients found per image (conjugate gradient, stopped when E changes by under 1%); basis
  updated every 100 images by gradient on the residual; vector lengths adapted to keep the
  coefficient variances equal (Eq. 5, Eq. 6, Fig. 4, p. 2, p. 3).
- About 4,000 updates (400,000 image presentations) to a stable solution; λ/σ = 0.14 with σ² the
  image variance (Fig. 4, p. 3). Hardware and time not stated.

### Design choices

- Sparseness rather than only decorrelation: PCA's functions aren't localized (C1).
- Whitening counteracts squared error's preference for low frequencies; the low-pass removes
  rectangular-sampling artefacts; no ablation (Fig. 4, p. 3).
- The choice of S (C7).

## Assumptions

- A1: Images are well described as a linear superposition of basis functions (Eq. 1, p. 1).
- A2: Natural images have sparse structure: each can be written with a few of a large set
  (p. 1).
- A3: The data are static patches of natural scenes, whitened and low-pass filtered (Fig. 4,
  p. 3).

## Claims

- C1: Principal components of 8×8 natural patches are not localized and mostly don't resemble
  cortical receptive fields; noise with the same amplitude spectrum and random phases gives
  identical-looking components [A3] (Fig. 1, p. 1).
- C2: On artificial data made of sparse pixels, sparse gratings or sparse non-orthogonal
  Gabors, the learned basis functions recover the generating components [A1] (Fig. 3, p. 2).
- C3: On natural patches the vast majority of the learned basis functions are localized (except
  the low-frequency ones), oriented and selective to different spatial scales, and together
  span position, orientation and scale [A1, A2, A3] (Fig. 4, p. 2, p. 3).
- C4: Receptive fields mapped with single spots are very similar in form to the basis functions;
  the main difference is more selectivity, which the authors say may be due to the sparsified
  coefficients [A1, A2, A3] (Fig. 4b, p. 2, p. 3).
- C5: Mean spatial-frequency bandwidth is 1.1 octaves (s.d. 0.5) and mean length/width 1.3
  (s.d. 0.5), reasonably similar to simple cells' about 1.5 octaves and 2 [A1, A2, A3] (p. 2).
- C6: At a mean squared error of 10% of image variance, the learned code has lower coefficient
  entropy (4.0 vs 4.6 bits before training) and higher kurtosis (20 vs 7.0) [A1, A2, A3] (p. 2,
  p. 3).
- C7: The sparseness costs -exp(-x²), log(1+x²) and |x| give qualitatively similar results
  [A3] (p. 2).
- C8: Preserving information and being sparse are by themselves sufficient to account for the
  main spatial properties of simple-cell receptive fields [A1, A3] (p. 3).

## Implementation notes

- Each a_i is the equilibrium of da_i/dt = b_i - Σ_j C_ij a_j - (λ/σ) S'(a_i/σ), with
  b = φᵀI and C = φᵀφ (source: Eq. 5, p. 2).
- The basis is initialised at random (source: Fig. 4, p. 3).
- The learning rate η is not given; the paper points to the authors' program, not fetched
  (source: p. 3).

## Limitations / open questions

- The authors leave other simple-cell properties (direction selectivity) and the nonlinear
  responses of later visual areas unexplained (p. 3).
- A 3-page letter: the evidence for localization is the pictured basis set, with no count of how
  many functions are localized (Fig. 4, p. 3; reader's observation).
- The April 1996 preprint (stored next to the PDF, different title) was not read.

## Related

- related [[itti1998saliency]]: builds orientation channels from hand-set Gabor filters; here
  oriented filters are learned from image statistics.
- related [[krizhevsky2012imagenet]]: its first convolutional layer also learns oriented,
  frequency-selective filters, from a supervised objective.
- related (our setting): none concrete.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
