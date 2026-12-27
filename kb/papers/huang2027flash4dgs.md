---
id: huang2027flash4dgs
title: "Flash4DGS: Fast and Compact 4D Gaussian Splatting for Dynamic Scene Rendering"
authors: [Guoxi Huang, Ge Gao, Zipeng Qi, Haoran Wang, Zeke Xie, Nantheera Anantrasirichai]
year: 2027
venue: ICLR 2027
url: https://arxiv.org/abs/2612.30011
arxiv: 2612.30011
doi:
pdf_sha256: 142fab7757126a7368c977642de2314ca23eb3089e3bf39c59496326b0e23288
tags: [gaussian-splatting, 4d-gaussian-splatting, dynamic-scenes, spherical-harmonics, real-time-rendering, compression]
area: graphics
area2:
status: read
read: 2026-12-27
---

# Flash4DGS: Fast and Compact 4D Gaussian Splatting for Dynamic Scene Rendering

## TL;DR

A filmed moving scene is stored as many small coloured blobs; each gets extra colour detail only
where a test shows it helps. Replays on the main benchmark are slightly closer to the real photos,
4.8× smaller and 4.7× faster than the base method, though mostly from GPU code and training tweaks.

## Problem

Replaying a filmed moving scene from new viewpoints with Gaussian splats needs colours that vary with
direction and time. 4D spherical harmonics give every Gaussian 48 RGB rows, though many are hidden or
do not change, which wastes memory and speed (Sec. 1, Sec. 2.2, pp. 1-3).

Plain example: a matte wall needs one colour from every angle; a shiny pan under a moving flame
needs more terms. Only the pan's blobs get them (Fig. 1, Fig. 2, p. 1, p. 2).

## Method

### In plain words

The scene is hundreds of thousands of soft coloured blobs ("Gaussians"), projected onto the screen
and blended to draw a view. So that a blob's colour can change with viewing angle and time, it can
hold up to 48 rows of three numbers (red, green, blue): one plain base colour (the "DC" row) and 47
more ("4D spherical harmonics") in five groups ("bands"). A blob is given bands one at a time and
stores only the first few it has (the "prefix"). The "backbone" is the existing method this one
builds on, 4DGS. PSNR measures how close a rendered picture is to the real photo, in decibels (dB,
higher is better); LPIPS and DSSIM measure how different the two look (lower is better).

### Setup

- Input: multi-view video of a scene; output: a 4D Gaussian model rendering held-out viewpoints at
  any time (Sec. 2.2, Sec. 4.1, p. 3, p. 6).
- Data: Neural 3D Video (N3DV, 6 scenes, 1352×1014, 300 frames), MeetRoom (3), Technicolor (5), VRU
  Basketball (2) (Sec. 4.1, App. C.5-C.7, p. 6, pp. 21-23).

### Architecture and sizes

- 4DGS backbone with the FastGS rasteriser; 4D spherical harmonics of angular degree 3 and temporal
  degree 2: one base (DC) row plus 47 others in five bands of 3, 5, 7, 16 and 16 rows
  (Sec. 3.1, Eq. 1-2, p. 3).
- Each Gaussian stores only its active prefix of bands ("compact prefix storage") (Sec. 3.1, p. 4).
- A fused forward-only CUDA kernel slices and shades the 4D model (Sec. 4.2, pp. 7-8).

### Objective

- 0.8 L1 + 0.2 (1 − SSIM) reconstruction loss (Sec. 3.2, p. 4).
- Allocation events: probe each Gaussian's next band at zero coefficients, keep those whose gradients
  agree across views, step them, and accept only if the loss drops on two further sets of training
  views (Sec. 3.2-3.4, Eq. 3-8, pp. 4-6).

### Training and compute

- N3DV: 7k iterations, 34 allocation events, 8 probe + 2 + 2 check views, step radius 0.05; one RTX
  4090; 6.4 min a scene (Sec. 4.1, p. 6, Table 1, p. 6).

### Design choices

- The two-set verification, agreement-scaled step and agreement filter (C8).
- Band by band in a fixed angular-then-temporal order; freer orders showed no clear gain
  (App. C.4, Table 7, pp. 20-21).
- Verification instead of residual ranking or learned masks (C9).

## Assumptions

- A1: Multi-view video of the scene with a camera held out for testing; fitted offline per scene
  (Sec. 4.1, App. C.1, p. 6, p. 19).
- A2: A 4DGS backbone with explicit 4D spherical-harmonic appearance (Sec. 2.2, Sec. 3.1, p. 3).
- A3: Speed and training time are on one RTX 4090; rendering speed uses the authors' own inference
  kernel (Sec. 4.1, Sec. 4.2, p. 6, pp. 7-8).
- A4: Against "Uniform 4DSH", Flash4DGS also changes the training recipe: opacity decay, narrower
  initial time spans, slower time motion, its own pruning, per-camera gains, no Gaussian cap
  (App. C.1, p. 18).
- A5: Model sizes are uncompressed (Table 1, p. 6).
- A6: On VRU Basketball the two methods differ in more than the method: Uniform 4DSH trains 10k
  iterations against 7k and keeps a rasteriser tile multiplier of 0.5 against 1, which leaves tile
  edges in its renders; only the first 20 frames of two scenes are used (App. C.7, p. 23,
  Table 11, p. 24).

## Claims

- C1: On N3DV after 7k iterations each, against Uniform 4DSH on the same backbone: PSNR 32.34 vs
  31.48 (+0.86 dB), 1,841 vs 395 FPS (4.66×), 71 vs 342 MB (4.8×), 6.4 vs 5.9 min of training, with
  6.4% of the non-base rows active [A1, A2, A3, A4, A5] (Table 1, Sec. 4.2, pp. 6-7).
- C2: Against the 30k-iteration Uniform 4DSH (31.68 dB) it gains 0.66 dB with 10.1× less storage and
  7.6× shorter training [A1, A2, A3, A4, A5] (Table 1, Sec. 4.2, pp. 6-7).
- C3: Its mean N3DV PSNR is the highest listed and it renders 16.7-24.9× faster than the six baselines
  run from official code, but Swift4D and STG have lower LPIPS (0.043 and 0.044 vs 0.046), 4DGaussians
  and E-D3DGS are smaller (41 and 35 vs 71 MB; RD4DGS at 11 and MEGA at 25 MB are compressed), and
  on two of six scenes others have higher PSNR (28.84 vs 29.23, 29.14 vs 29.68)
  [A1, A3, A5] (Table 1, Table 12, Sec. 4.2, p. 6, p. 25).
- C4: Much of the speed-up is engineering: the kernel alone takes the uniform model from 395 to 1,059
  FPS; on the same kernel Flash4DGS reaches 1,841 (1.74×), of which 1.37× is from fewer Gaussians
  alive per frame (its temporal recipe) and 1.27× from skipping inactive rows, with identical images
  [A1, A2, A3, A4] (Fig. 6, Sec. 4.2, pp. 7-8).
- C5: MeetRoom: 32.32 dB, LPIPS 0.042, 2,377 FPS and 46 MB in 4.5 min, against 31.55, 0.044, 557,
  252 and 4.1 for Uniform 4DSH [A1, A2, A3, A4, A5] (Table 2, p. 8).
- C6: Technicolor (20k iterations): 33.79 dB against 34.05 (4D Scaffold-GS) and 34.04 (CEM-4DGS),
  which train 7.4-8.1× longer and render at 40-49 vs 1,135 FPS; +1.08 dB over Uniform 4DSH (15k),
  +0.69 dB when that baseline's two capped scenes are rerun uncapped; at 211 MB it is larger than
  STG, RD4DGS, Ex4DGS and CEM-4DGS (20-185 MB)
  [A1, A2, A3, A4, A5] (Table 2, Table 9, App. C.6, p. 8, pp. 22-23).
- C7: VRU Basketball: PSNR 29.18 vs 28.96 for Uniform 4DSH, 875 vs 186 FPS and 88 vs 552 MB, but
  LPIPS is worse (0.080 vs 0.062), as is DSSIM; the baseline wins one of the two scenes (30.21 vs
  30.14 dB), and the comparison is not like for like (A6) [A1, A2, A3, A4, A5, A6]
  (Table 2, App. C.7, Table 11, p. 8, p. 23, p. 24).
- C8: Ablations on N3DV (15k): full 32.28 dB with 12.8% of rows; without the audit set 31.93 and
  25.0%; with no checks 31.75, 58.6% and 3.71× the training time; fixed step 31.26; also without the
  agreement filter 29.30 [A1, A2, A3] (Table 3, Sec. 4.3, p. 9).
- C9: At matched time and row count on the same backbone it beats EfficientGS-style growth by 0.42 dB
  and learned band masks by 0.35 dB, with lower LPIPS [A1, A2, A3] (Table 4, App. C.3, p. 9, p. 19).
- C10: Refit on fixed geometry, the learned placement gives 32.16 dB against 30.59 for random and
  30.99 for visibility-ranked placement of the same levels [A1, A2] (Fig. 7, Sec. 4.4, p. 9).
- C11: In a uniform model, cutting the least-seen 30% of Gaussians to base colour costs 0.01 dB, the
  most-seen 30% 3.95 dB and a random 30% 1.14 dB [A1, A2] (Table 6, Fig. 2, p. 2, p. 20).
- C12: Motion barely predicts the capacity a Gaussian gets (12.8% of rows for low-motion, 12.9% for
  moving ones; 17.7% only for the top displacement decile) [A1, A2] (Sec. 4.4, Table 6, p. 10, p. 20).
- C13: Frame-to-frame temporal error matches Uniform 4DSH (within 0.03 of 255 levels on N3DV) or is
  lower (Technicolor, MeetRoom) [A1, A2, A4] (App. D.2, p. 29).
- C14: Ported to Ex4DGS on Technicolor it gives 33.75 dB, 168 FPS and 152 MB, against 33.58, 124 and
  165 for the base and 33.72, 95 and 358 with uniform 4D harmonics [A1, A3, A5]
  (Table 10, App. C.6, p. 23).
- C15: On a monocular sequence (D-NeRF "lego") the 4DGS variant leaves floating artifacts, since the
  appearance step cannot correct wrong geometry or motion [A2] (Sec. 4.5, Fig. 9, p. 10).

## Implementation notes

- Bands are tested one at a time, the least-tested eligible one first (source: App. B.1, p. 17,
  App. C.1, p. 19).
- A check renders each view twice (current and proposed), and the second set only if the first
  passes; threshold 1e-4 of the loss (source: App. C.1, p. 19).
- Headline N3DV rows are means of three seeds (PSNR std 0.08 dB); the other datasets are one run
  (source: App. C.1, p. 19).
- Code and weights are public but were not fetched (source: Abstract, p. 1).

## Limitations / open questions

- Monocular input fails (C15), because checks assume the current geometry (Sec. 4.5, p. 10).
- The authors' 4DGS reproduction is 1.86 dB below that paper's number, mostly on two scenes, and they
  leave it unexplained (App. D, p. 24).
- Table 1 gives 4.8× less storage (342 vs 71 MB), Fig. 6b 5.5× (387 vs 71 MB, a dense layout)
  (Table 1, Fig. 6, p. 6, p. 8).
- The text says it keeps finer textures; the VRU perceptual numbers disagree (C7).
- The +0.22 dB on VRU Basketball can't be put down to the method (C7, A6; reader's inference).
- Open question (reader): how much of the +0.86 dB is the allocator and how much the recipe (A4);
  the matched comparisons (C8, C9) isolate the allocator.

## Related

- related [[sloan2002radiance]]: the earlier use of spherical harmonics to store how appearance varies with direction

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
