---
id: ye2026gsfilter
title: "GS-Filter: Neural Filtering for Anti-Aliased 3D Gaussian Splatting"
authors: [Dongwei Ye, Letian Huang, Yanwen Guo, yuanqi Li, Jie Guo]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2612.12680
arxiv: 2612.12680
doi:
pdf_sha256: 20c439e980974d6a853a1194110859168814438b341f5cdf8231bffd3c7e3ab3
tags: [gaussian-splatting, anti-aliasing, post-processing, screen-space-filter, unet, zoom-in, real-time-rendering]
area: graphics
area2:
status: read
read: 2026-12-17
---

# GS-Filter: Neural Filtering for Anti-Aliased 3D Gaussian Splatting

## TL;DR

A small screen-space U-Net predicts a residual from the 3DGS render, depth and a per-Gaussian
scale-entropy map to remove zoom-in needle artifacts. Average test scores (standard and zoom-in
views) improve on 3DGS, Mip-Splatting and SPGS (a filter each), for 1.5 ms at 800×800 on a 4090.

## Problem

3DGS shows needle-like artifacts when the sampling rate changes (close-ups, narrower field of
view). Existing fixes constrain Gaussian scales during optimisation, which needs retraining and
often over-blurs (Sec. 1, p. 2). The paper wants a render-time filter that leaves the scene alone.

## Method

### Setup

- Input per frame: the rendered RGB image, a depth map and an entropy map from the rasterizer.
  Output: the render plus a predicted RGB residual (Sec. 4.1, p. 4, Eq. 8, p. 6).
- Training data: over 100 synthetic Blender scenes, more than 200 images each (over 20,000 in
  all), along orbital and forward-moving (far to close) camera paths; some with high-resolution
  textures to provoke artifacts (Sec. 1, p. 2, Sec. 4.5, p. 7).

### Architecture and sizes

- A mini-encoder fuses the 5 input channels into 16, then a compact U-Net with channels up to 32
  per encoder level over scales 800² to 50², 3×3 convolutions with ReLU, max pooling and bilinear
  upsampling, 3 output channels (Sec. 4.3, Fig. 4, p. 5). Parameter count: not stated.
- Depth map: distance to camera accumulated along the ray, then I' = log(1/I + 1) (Eq. 5, p. 5).
- Entropy map: H(Σ) = −Σ (sᵢ²/tr Σ) ln(sᵢ²/tr Σ) of each Gaussian's three scales, low for
  anisotropic Gaussians (Eq. 7, p. 5), rendered through the splatting pipeline (Fig. 2, p. 4).

### Objective

- Per pixel λ₀ L1 + λ₁ SSIM + λ₂ gradient loss, weighted by W = MaxPool(1 − normalised entropy, r)
  and summed (Eq. 9-11, pp. 6-7). The values of λ and r: not stated.

### Training and compute

- not stated: steps, batch size, optimiser and training time are absent; experiments ran on one
  RTX 4090 (Sec. 5.1, p. 7).
- Inference: 1.507 ms at 800×800 and 2.949 ms at 1920×1080; the extra depth and entropy outputs
  add 0.042 ms and 0.145 ms (mean over 5 scenes) (Sec. 5.1, p. 7, Fig. S2, Fig. S3, p. 15).

### Design choices

- Predict a residual rather than synthesise pixels (Sec. 4.3, p. 5); no ablation.
- Depth input, entropy input and entropy-weighted loss (C5).
- Forward-moving paths that keep the original poses, so close-ups improve without overfitting to
  them (Sec. 4.5, p. 7); no ablation.
- A separate filter per rendering pipeline, as their artifacts differ (Sec. 5.2.1, p. 7).

## Assumptions

- A1: The artifacts are screen-space visible in regions where Gaussians are anisotropic (low
  scale entropy) (Sec. 4.4, Fig. 5, pp. 6-7).
- A2: The base reconstruction is good enough that the original detail is still recognisable
  (Sec. 6, Fig. 11, p. 9, p. 11).
- A3: The filter is trained on renders of the same pipeline it is applied to (Sec. 5.2.1, p. 7).
- A4: Test scenes are object-level synthetic scenes like the Blender training data
  (reader's inference, Sec. 5.1, Sec. 6, p. 7, p. 9).
- A5: Scenes are static and frames are filtered one at a time, with no temporal input
  (reader's inference, Sec. 4.1, p. 4).

## Claims

- C1: On 8 unseen synthetic scenes, over test views both standard and zoomed in, filtering 3DGS
  raises the all-image average from 22.56 dB / .770 SSIM / .235 LPIPS to 25.06 / .813 / .212
  [A1, A2, A3, A4] (Table 1, p. 9).
- C2: On the same set it raises Mip-Splatting from 26.32 / .826 / .298 to 27.21 / .850 / .202 and
  SPGS from 26.63 / .835 / .269 to 26.85 / .845 / .205, with a filter trained per pipeline
  [A1, A2, A3, A4] (Table 1, Sec. 5.2.1, p. 9, p. 7).
- C3: Not every per-scene metric improves: for 3DGS, LPIPS gets worse on drum (.265 → .271),
  hotdog (.201 → .212) and lego (.247 → .262); every other cell of Table 1 improves
  [A3, A4] (Sec. 5.2.1, Table 1, p. 7, p. 9).
- C4: Trained only on synthetic data, on 4 real scenes with the field of view scaled to 5% it
  raises 3DGS from 29.14 / .940 / .138 to 30.10 / .954 / .090, against upsampled dataset images used
  as approximate references [A2, A3] (Sec. 5.2.2, Table 2, p. 7, p. 10).
- C5: In near-field ablations the full model has 25.89 dB / .830 SSIM; without depth input 25.58,
  without entropy input 25.71, without the entropy-weighted loss 25.75 (SSIM .829, .829, .826);
  LPIPS stays .222 except .232 without the entropy input [A1, A3, A4] (Sec. 5.3, Table 3, p. 9, p. 11).
- C6: Network inference takes about 1.5 ms at 800×800 and 2.9 ms at 1920×1080 on an RTX 4090,
  independent of Gaussian count; with the auxiliary maps the overhead over 3DGS is about 1.55 ms
  and 3.09 ms [] (Sec. 5.1, App. S2, p. 7, p. 15).
- C7: It needs no retraining or fine-tuning of the 3DGS scene [A3] (Sec. 4, p. 4).

## Implementation notes

- The rasterizer must blend two extra channels per Gaussian: camera distance and the scale entropy
  (source: Sec. 4.2, Fig. 2, pp. 4-5).
- Depth and entropy are presumably alpha-composited like colour; the text only says depth
  accumulates each Gaussian's distance along the ray, without saying how it is normalised
  (source: assumption).
- Loss weights, max-pool radius and optimiser settings have to be chosen (source: assumption).

## Limitations / open questions

- It works from screen-space outputs only, so a poor reconstruction cannot be repaired
  (Sec. 6, Fig. 11, p. 9, p. 11).
- Trained on synthetic data only; real-scene performance "remains suboptimal" and some edge cases
  too (Sec. 6, p. 9).
- No cross-view consistency loss; consistency is shown only qualitatively (App. S1, Fig. S1,
  pp. 13-14).
- Reader's observation: the paper says filtered 3DGS also beats the specialised methods in some
  scenes, shown by the Microphone and Tin crops of Fig. 8; over whole scenes Table 1 has the
  reverse (PSNR 23.63 against Mip-Splatting's 25.03 and SPGS's 25.28 on microphone, 25.29 against
  27.45 and 28.12 on tin) (Sec. 5.2.1, Fig. 8, Table 1, pp. 7-9).
- The real-scene references are upsampled captures, not true close-ups (Sec. 5.2.2, p. 7, p. 9).
- Open question: Table 1 has 6 NeRF-Synthetic scenes plus 2 custom ones; why are materials and
  ship absent (reader's note: those two are part of the usual NeRF-Synthetic set)?
- Open question: the ablation's 25.89 dB differs from Table 1's 25.06 dB; the near-field subset
  used for Table 3 is not defined.
- Open question: no comparison with a plain image-space U-Net or super-resolution baseline.

## Related

- related [[olender2026samplefuse]]: also a learned screen-space enhancer of 3DGS renders, one that
  takes colour from the input views and not from a learned prior alone.
- related (our setting), untested: a splat rasterizer kernel could emit the same two extra
  channels (depth, scale entropy) for a screen-space pass; no link to game agents or RL.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
