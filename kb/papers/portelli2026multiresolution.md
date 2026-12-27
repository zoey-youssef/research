---
id: portelli2026multiresolution
title: Multiresolution normalizing flows and training critical slowing down
authors: [Antonin Portelli]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2612.31192
arxiv: 2612.31192
doi:
pdf_sha256: 454b5c385d6385359d4b0cab61365e618e5c03a990aa0be8c0b6ff173abb50f7
tags: [normalizing-flows, wavelets, multiscale, sampling, lattice-field-theory, critical-slowing-down]
area: maths-foundations
area2:
status: read
read: 2026-12-27
---

# Multiresolution normalizing flows and training critical slowing down

## TL;DR

Builds a normalizing flow that generates a 2D phi^4 lattice field coarse to fine with inverse wavelet
transforms. At a fixed training budget it matches long-distance statistics at every correlation
length tested, where plain coupling-layer flows degrade; a pretraining step reaches xi/a near 1400.

## Problem

Sampling a lattice field theory near a critical point is slow: Markov chains such as HMC decorrelate
like (xi/a)^z with z about 2 for local algorithms (p. 1). Normalizing
flows give independent samples once trained, but the paper reports that training plain
affine-coupling flows shows the same slowing down: long-distance physics is learnt worse as the
correlation length grows (p. 1, p. 3).

## Method

### Setup

- Target: fields phi on a periodic 2D lattice with density exp(-S(phi))/Z, S the scalar phi^4
  action; the flow maps Gaussian noise to phi and is trained from the action alone, with no data
  (p. 2, Eq. 3).
- Exact expectations come from reweighting with w = exp(-S)/q; quality is the effective sample size
  ESS, or exp(-VLW) if log w is Gaussian (p. 2, Eq. 1). Quality at long distances is measured by the
  Kolmogorov-Smirnov (KS) distance between flow and HMC samples of M^2 (magnetisation squared) and
  phi^2; 0 means identical, 1 means disjoint (p. 2).
- Plain example of the wavelet step: with the Haar filter, one 2x2 block of the field splits into
  one coarse value (the block average, up to a factor 2) and three detail values, the fluctuations
  the average removed; the split is orthogonal and undoes exactly by its transpose
  (p. 3, Eq. 5). Run backwards, the model draws the coarsest number first and each level adds three
  detail fields of noise to double the resolution (p. 4, Fig. 2).

### Architecture and sizes

- Coupling layer: A(chi) rescales and shifts the unmasked sites with networks of the masked ones,
  A = exp(s) * chi + t, constrained to be odd (Z2 symmetric) by tanh and no biases (p. 2, Eq. 2).
- One super-sampling flow (SSF): P (pre couplings on the 2^d wavelet channels), inverse wavelet
  transform, Q (post couplings on the fine field, checkerboard masks) (p. 3, p. 4, Eq. 6, Fig. 2).
  Before P, each channel is scaled by one trainable factor (ActNorm) (p. 4).
- Levels are stacked; N = 2^r gives at most r levels, coarsest input a single number (p. 4).
- Networks: N1 has one hidden layer of 16 channels; N2 is one convolution and a tanh. Pre kernels
  are 3x3, post and plain-flow kernels 5x5 (p. 7, p. 8, Sec. SII).
- (pre, post) couplings per level l: (7, 16) if l <= r-4, (14, 4) if l = r-3, (21, 2) if l >= r-2
  (p. 8, Eq. S2). Trainable parameters 81k (N=16) to 183k (N=256); plain flows match within 1.1%
  (p. 8, p. 10, Table S2, Table S3).

### Objective

- Reverse KL divergence D_KL(q || p), which needs only flow samples and the action (p. 2), with
  path gradients (p. 3, Sec. SII, p. 8).

### Training and compute

- From scratch: AdamW (weight decay 1e-2), learning rate 1e-3 to 1e-4 exponentially, ActNorm
  log-scales 30 times higher, 20k steps (25k for plain flows), batch 256 / 128 / 64 by N, three
  seeds, 1.3M-5.1M samples, 0.25-2.7 A100-80 GPU hours per run (p. 8, p. 10, Table S3).
- Plain flows: 3.2M-6.4M samples, 0.83-7.8 GPU hours (p. 10, Table S2).
- UV-pretrained: a source model on a small physical volume (80k steps, 20M samples, 9.2 GPU h) then a
  target trained in two phases; the 2048x2048 target's second phase takes 19 GPU h on four A100-80s
  (p. 8, p. 10, Table S3).
- Reference samples: HMC with Fourier acceleration plus two Swendsen-Wang sweeps, 10k
  configurations (p. 7, Sec. SI).

### Design choices

- Scale-by-scale layers, with noise at every level, so that each level stays a bounded problem (p. 3); C1, C3.
- Haar over longer filters: Daubechies and Coiflet train worse at N=128 (C6).
- ActNorm per input channel speeds training, by turning unit noise into the field's per-scale
  amplitudes (p. 4); no ablation given.
- Post couplings can change the coarser content, unlike strictly conditional multilevel models
  (p. 5); compared in C8.
- UV pretraining: copy the three finest levels from a model trained on a small volume, since errors
  are local and grow with the volume (C4) (p. 4).

## Assumptions

- A1: The target is the scalar phi^4 theory in two dimensions on a periodic square lattice, with a
  known action that the loss evaluates (p. 2, Eq. 3).
- A2: Results follow lines of constant physics (fixed g) at a fixed physical volume L*sqrt(lambda) = 32
  unless stated, so a finer lattice means a longer correlation length in lattice units (p. 3, p. 4).
- A3: The field lives on a regular grid of side 2^r, split by the orthogonal Haar wavelet (p. 4).
- A4: Flows are compared at an equal number of training samples, not equal GPU time or tuning
  (p. 2, p. 11, Sec. SIV).
- A5: Sample quality means agreement in the distributions of the observables M^2, phi^2, xi_2 and
  wavelet detail power, against HMC references (p. 2, p. 9, Fig. S3).
- A6: The errors of the trained flow are local in space (short-range correlated), so they add over
  sites (p. 4, Eq. 7).
- A7: The flows' couplings are small periodic 2D convolutions with 1 to 16 channels (p. 11, Sec. SIV).

## Claims

- C1: Plain affine-coupling flows learn long-distance physics worse as the correlation length grows:
  from a*sqrt(lambda) = 2 to 0.25 on g = 9, at 3.2M samples, the KS distance of M^2 grows from 0.08
  to 0.77 and that of phi^2 reaches 0.99 [A1, A2, A4, A5] (Fig. 1, p. 1, p. 3).
- C2: By the end of training no plain flow reaches the 5% KS p-value for M^2, even at N = 16
  [A1, A2, A5] (p. 3).
- C3: At 1M training samples, multiresolution flows have M^2 KS distance 0.026-0.038 for xi_2/a from
  2.7 to 186, at most 0.01 above an exact sampler's mean distance of 0.028, while plain flows, run only
  up to xi_2/a = 103 (none at N = 256), go from 0.12 to 0.94 (Fig. 3, p. 3, p. 4, Table S2, p. 10). Every multiresolution flow falls below 0.06 within 300k samples,
  with no systematic dependence on xi_2/a [A1, A2, A3, A4, A5] (Fig. 3, p. 3, p. 4, Fig. S2, p. 9).
- C4: The ESS of multiresolution flows at a given training cost drops quickly beyond N of about 256;
  the paper attributes it to local lattice-scale errors, giving ESS about exp(-N^d * eps_UV)
  [A1, A2, A6] (p. 4, Eq. 7).
- C5: Training from scratch, the final ESS is 0.66-0.96 for N <= 256 (Table S3, p. 10), while the
  plain flows' unreweighted xi_2 is 7 to 94% too small with ESS below 0.01 and the multiresolution
  xi_2 is within 5% of HMC at every point [A1, A2, A3, A5] (p. 9, p. 10, Table S3).
- C6: At N = 128, Daubechies and Coiflet wavelets train worse than Haar [A1, A3] (p. 4).
- C7: UV pretraining (copying the three finest levels from a small-volume model) raised ESS from
  0.05 to about 0.25 at N = 1024, g = 9, at equal cost of about 8 GPU hours, in preliminary runs
  [A1, A2, A3, A6] (p. 4).
- C8: UV-pretrained flows reach ESS 17-19% at N = 2048 (g = 9 and 10.5, xi_2/a = 738 and 1400);
  reweighted xi_2 agrees with HMC within one standard deviation (1431(36) against 1400(20) at
  g = 10.5) [A1, A2, A3, A5] (p. 4, p. 9, Table S3, p. 10).
- C9: As an independence Metropolis proposal at g = 10.5, N = 2048, the flow has
  tau_int(M^2) = 6.6(5) proposals (acceptance 0.34), against an estimated few hundred thousand
  HMC trajectories for plain HMC extrapolated from the g = 9 fit; its raw samples have a small bias in
  M^2 (KS 0.060(3)) that reweighting or the Metropolis step removes [A1, A2, A3, A5] (p. 4, p. 9).
- C10: Against a published multilevel sampler at its benchmark point with equal training
  samples (N = 64 to 256, xi_2/a 41-76; budgets 1M, 1.6M and 0.55M samples), the two are similar at
  N = 64 (ESS 0.632(13) against 0.66 at 1M, 0.79 against 0.68 at 2M) and multiresolution flows are
  higher at N = 128 and 256 (0.393(29) against 0.24 at 1.6M, 0.034(11) against 0.0087 at 0.55M), one
  seed for the multilevel runs [A1, A3, A4] (p. 5, p. 9, p. 11, Sec. SIII).
- C11: On g = 9, plain HMC autocorrelation of M^2 grows like a^-1.87(13) towards the continuum,
  two Swendsen-Wang sweeps per trajectory give a^-1.41(6), and Fourier acceleration removes the slowing down
  (a^0.09(2)) [A1, A2] (p. 7, Fig. S1).
- C12: With the authors' own kernels and compilation, these flows need 7-17 times less GPU time per
  training sample than the multilevel sampler on the same GPU model, but 1.3-3.4 times less without them
  [A1, A7] (p. 11, Sec. SIV).

## Implementation notes

- The DWT and inverse are strided convolutions with fixed filters, periodic (source: p. 11, Sec. SIV).
- All conv weights and ActNorm log-scales initialised uniformly in [-1e-2, 1e-2], biases normal with
  width 1e-2, so the model starts close to white noise at each scale (source: Sec. SII, p. 8).
- Code is to be released in early 2027; none was public at this version (source: p. 11, Sec. SIV).
- To use this on images or game states: there is no action to evaluate, so the reverse-KL training
  does not carry over; only the coarse-to-fine wavelet layout would (source: assumption).

## Limitations / open questions

- The ESS is estimated from the flow's own samples, so it cannot detect target regions the flow misses;
  hence the KS test against HMC (p. 2).
- For this theory Fourier acceleration and cluster updates already largely remove critical slowing
  down; the author calls the result a proof of concept, with gauge theories the target (p. 5).
- The wavelet-detail comparison uses Haar for multiresolution flows but Daubechies-2 for plain flows,
  "a setting inherited from early runs" (p. 9).
- UV-pretrained flows use one seed (two for one source and its target) (p. 8).
- At g = 10.5, N = 2048 the raw samples fail the 5% KS test (p. 4).
- Open question: does the fixed-budget result survive when physical volume, not only lattice spacing,
  grows? C10's benchmark grows the volume with N and the ESS falls steeply there.
- Open question: C3 compares plain and multiresolution flows at about equal parameter count, not equal
  layer depth per scale or GPU time.

## Related

- uses [[neal2011hamiltonian]]: HMC, here with Fourier acceleration and cluster sweeps, gives the reference samples
  the flow is compared with, and plain HMC's slowing down is the problem (p. 7).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
