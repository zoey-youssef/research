---
id: olender2026samplefuse
title: "Sample&Fuse: Enhancing Feed-Forward 3D Gaussian Splatting Renders with Per-Ray Depth Distributions"
authors: [Aaron Olender, Roni Itkin, Ishay Be'ery, Ianir Ideses, Sagie Benaim, Eli Alshan]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2612.13496
arxiv: 2612.13496
doi:
pdf_sha256: ae1d840e89705f8157aa590ee327c77525588b2ee66fb0d76d617d18d9a006b6
tags: [gaussian-splatting, feed-forward-3dgs, novel-view-synthesis, image-based-rendering, depth-distribution, render-enhancement, real-time-rendering]
area: graphics
area2:
status: read
read: 2026-12-17
---

# Sample&Fuse: Enhancing Feed-Forward 3D Gaussian Splatting Renders with Per-Ray Depth Distributions

## TL;DR

Sharpens feed-forward 3DGS renders by sampling input views at 4 depth quantiles of each ray's
compositing weights and fusing those colours with the render in a 6.9M-parameter network. Highest
PSNR of the enhancers compared; trained on one backbone, it also improves four unseen ones.

## Problem

Feed-forward 3DGS reconstructs a scene from a few views in one pass, but its renders lose detail
the input views show (Sec. 1, p. 1). Generative enhancers can hallucinate; enhancers that use the
input views find correspondences by image matching or around a single depth per pixel, which is
unreliable where the reconstruction is wrong (Sec. 1, pp. 1-2).

## Method

### Setup

- Input: V calibrated input views, the Gaussians of a frozen feed-forward 3DGS model, its render
  of the target camera. Output: an enhanced image, I* = I_fuse + r (Sec. 3, Eq. 1, p. 3).
- Trained on 8,358 DL3DV-10K scenes (64 for validation), disjoint from the test set DL3DV-140;
  also tested on RealEstate10K, ACID and 2K/4K DL3DV (Sec. 4.1, pp. 4-5, App. D.4, p. 24).

### Architecture and sizes

- Depths: K = 4 quantiles (0.1 to 0.9) of the compositing-weight CDF along each target ray; rays
  with accumulated opacity ≤ 10⁻³ give all four the last Gaussian's depth (Eq. 2, Sec. 3.1, pp. 3-4).
- Views: each pixel votes, by ray angle, for an input view that sees its expected-depth point
  (transmittance ≥ 0.5); the min(V, 3) most voted are used (Sec. 3.2, p. 4).
- Colours: each depth is back-projected, projected into the chosen views and sampled bilinearly
  (Sec. 3.2, p. 4). Visibility v = 1 − accumulated source-view opacity at 0.95 × the candidate's
  depth (Eq. 3, p. 4), read from a per-pixel profile of 64 quantile depths (App. D.5, p. 26).
- Per candidate, 9 input channels (source RGB, visibility, quantile level, render RGB, log viewing
  angle); shared encoder 9→32, context stem 384→128, four-level U-Net (128, 256, 256, 256);
  one softmax over up to 12 candidates and the render gives convex weights (Eq. 4); a correction
  head adds r = 0.2 tanh(·). 6.9M parameters (Sec. 3.3, p. 4, App. D.3, pp. 23-24, Table S13).

### Objective

- MSE + 0.2 LPIPS (VGG) against the ground-truth target view; the reconstruction model and its
  Gaussians stay frozen (Eq. 6, p. 4).

### Training and compute

- Renders of a frozen 1,024-token TokenGS at 256×256; each sample has 2, 4 or 6 input views and 4
  targets; AdamW, peak learning rate 4·10⁻⁴, 500 warm-up steps then cosine, 60k steps, batch of 8
  scenes, one H100, bf16 (Sec. 4.1, p. 6, App. D.4, p. 24, Table S14, p. 25).
- Inference: 8.2 ms per 448×256 target over the backbone (13.2 ms one target per call), 4.5 GB
  peak above the backbone, one H100 (Table S5, p. 14). Wall-clock training time: not stated.

### Design choices

- Several depth quantiles rather than one depth (C6); 3 to 5 quantiles do best (Table 6, p. 8).
- Weights that see the sampled colours, not geometry alone (C7).
- Soft visibility as a cue rather than a hard depth-consistency test (C8).
- Copying colours with a bounded correction rather than regressing them: −0.19 dB when regressed,
  −0.26 dB without the correction (Table 5, p. 8).
- At most 3 input views: 1 view costs 0.84 dB, 4 views gain 0.02 dB (Table 5, p. 8).
- Trained on TokenGS because its small fixed set of Gaussians is cheap to store over thousands of
  scenes (Sec. 4.1, p. 6, App. D.4, p. 24).

## Assumptions

- A1: The input views are available at render time and contain the detail to recover (Sec. 4.5, p. 8).
- A2: Input and target cameras are known or predicted accurately enough to reproject between them
  (Sec. 3, Sec. 4.5, p. 3, p. 8).
- A3: The frozen Gaussians' compositing weights put candidate depths near the true surfaces for
  enough pixels (reader's inference, Sec. 1, Sec. 4.5, p. 2, p. 8).
- A4: The scene is static across input and target views (reader's inference, Sec. 4.1, pp. 4-5).
- A5: The backbone is a feed-forward 3DGS model of real photographic scenes like those of DL3DV,
  RealEstate10K and ACID (reader's inference, Sec. 4.1, pp. 4-6).

## Claims

- C1: On DepthSplat renders of DL3DV-140 (448×256), which no enhancer saw in training, it has the
  best PSNR, SSIM and LPIPS of 7 enhancers at 2, 4, 6, 12 and 24 input views; at 6 views 28.28 dB /
  .890 / .089 against NeRFLiX's 26.88 / .863 / .148 (render 24.08) [A1, A2, A5] (Table 1, p. 5).
- C2: Across 25 backbone and view-count settings it has the highest PSNR in all, by 0.09 to
  2.12 dB over the next enhancer, and the best or tied-best LPIPS in all but one (AnySplat, 2 views);
  NeRFLiX has higher SSIM in some, by at most .014 [A1, A2, A5] (App. A.1, p. 11, Table S1, p. 12).
- C3: One checkpoint trained only on TokenGS renders improves all five backbones on PSNR, SSIM and
  LPIPS at every view count; over the four unseen backbones at 6 views, +3.0 dB on average and 24
  to 47% lower LPIPS (38% on average) [A1, A2, A5] (Abstract, Sec. 4.2, p. 1, p. 6, Table 2,
  p. 5).
- C4: It transfers without fine-tuning to RealEstate10K and ACID (2 views, DepthSplat), with the
  best PSNR and LPIPS of the enhancers: 28.17 and 29.44 dB, 0.13 and 0.27 dB over NeRFLiX, which
  has the better SSIM [A1, A2, A3, A5] (Sec. 4.2, p. 7, Table 3, p. 6).
- C5: Trained at 256×256 and applied to 229k-Gaussian DepthSplat at 1920×1024 and 3840×2048 (2
  views, 129 DL3DV scenes), it beats LGTM, which uses 983k textured primitives and high-resolution
  retraining, in PSNR (26.38 vs 26.22, 25.94 vs 25.51) and LPIPS (LGTM numbers from its paper); at
  2K LGTM's SSIM is slightly higher (.832 vs .831) [A1, A2] (Table 4, App. D.2, Table S9, p. 7,
  p. 19, p. 22).
- C6: Sampling at the expected depth costs 0.80 dB and at the median 0.48 dB against 4 quantiles
  (TokenGS, 6 views); a narrow 40th-60th band costs 0.32 dB and a fixed width around the mean
  0.66 dB, and the fifth of pixels with the widest depth spread gets 49% of the error reduction
  over the expected depth [A1, A2, A3] (Table 6, Fig. 4, p. 8).
- C7: Predicting weights from geometry cues without the sampled colours costs 1.23 dB, shuffling
  the colours the network sees across candidates costs 0.85 dB (6 views) [A1, A3] (Table 5, p. 8).
- C8: Replacing soft visibility with IBGS's depth-consistency gate at τ = 0.01 (the threshold the
  authors relaxed for their adapted IBGS) costs 3.51 dB at inference with 4 quantiles (27.72 →
  24.21) and 1.57 dB after retraining, where 4 quantiles score below one depth (26.15 vs 26.51);
  IBGS's own τ = 0.001 costs 5.74 dB at inference [A1, A2] (App. C.1, p. 17, Table S7, p. 18).
- C9: It adds 8.2 ms per 448×256 target on an H100, less than the learned enhancers compared
  (20 to 483 ms; non-learned ULR takes 0.9 ms) [] (App. A.4, p. 11, Table S5, p. 14).
- C10: At 4K, fused kernels and torch.compile cut its time from 621 to 197 ms per target and peak
  memory from 35.4 to 14.7 GB, PSNR within 0.01 dB [] (App. A.4, p. 13, Table S6, p. 14).

## Implementation notes

- A candidate is valid when the target's expected depth > 10⁻², the source depth > 10⁻³ and the
  projection is inside the image; invalid logits are set to −10⁴, the render is never masked
  (source: App. D.3, p. 23, App. D.5, p. 26).
- The last logit convolutions, slot biases and correction convolution start at zero, so training
  begins from a uniform blend (source: App. D.3, pp. 23-24).
- The rasterizer must return per-ray compositing weights in front-to-back order; quantiles are the
  first Gaussian centre depth reaching each fraction, without interpolation (source: App. D.5,
  p. 25).
- High-resolution renders need Mip-Splatting's 3D filter sized to the input footprint, or thin
  Gaussians leave holes (source: App. D.2, Eq. S2, p. 22).

## Limitations / open questions

- It can only recover what the input views show; regions without valid candidates stay close to the
  render, gains fall for targets far from the inputs (especially with 2 views), and PSNR gains are
  generally smaller with predicted cameras (AnySplat) (Sec. 4.5, p. 8).
- Failures: a doubled sign edge where foreground and background depths mix along the ray, and thin
  foliage no candidate resolves (App. B.1, Fig. S4, p. 17).
- Difix and GeoQuery run with official weights whose training data include some test scenes; the
  three retrained baselines were adapted by the authors (Table 1, App. D.2, p. 5, pp. 19-20).
- Open question: how does it behave on moving scenes, and on rendered game imagery rather than
  photographs?

## Related

- related [[shin2026remember]]: both re-use colours seen before through geometry to keep detail in
  new views (there cached attention on mesh cells, here reprojected input pixels).
- related (our setting), untested: the depth quantiles come from the rasterizer's front-to-back
  compositing weights, a per-pixel output another splat rasterizer kernel could add; no link to
  game agents or RL.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
