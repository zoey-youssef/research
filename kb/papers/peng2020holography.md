---
id: peng2020holography
title: Neural Holography with Camera-in-the-loop Training
authors: [Yifan Peng, Suyeon Choi, Nitish Padmanaban, Gordon Wetzstein]
year: 2020
venue: SIGGRAPH Asia 2020 (ACM Transactions on Graphics 39(6))
url: https://www.computationalimaging.org/publications/neuralholography/
arxiv:
doi: 10.1145/3414685.3417802
pdf_sha256: ef4227f682c137deca26d2bcfc09a99df239cc441d32d3fa727c63d59875beb3
tags: [holography, computer-generated-holography, camera-in-the-loop, sim-to-real, differentiable-model, unet]
area: graphics
area2:
status: read
read: 2026-12-17
---

# Neural Holography with Camera-in-the-loop Training

<!-- Read the 14-page paper and the 19-page supplement (supp.pdf, from the project page's Drive
link). "p. N" is a page of the paper; supplement pages are written "supplement p. N" in the text
and cited by their section (Sec. S1-S7). The supplement backs C1-C6, C9, C10 and C13:
supp.pdf, https://drive.google.com/file/d/1vay4xeg5iC7y8CLWR6nQEWe3mjBuqCWB/view, sha256
602271beff5d31694ba48e1743bd6b5d1e3969cbdaf9ad2968275e72bf04b548. Videos not watched. -->

## TL;DR

Computes phase-only holograms by gradient descent, fixes the gap between simulated and real optics
with a camera in the loop (per image, or to calibrate a differentiable display model), and trains
HoloNet to produce 1080p colour holograms in real time with that model.

## Problem

Holographic displays trade algorithm runtime against image quality, and the images on real hardware
are much worse than in simulation because the assumed wave propagation doesn't match the physical
display (Sec. 1, pp. 1-2).

## Method

### Setup

- Input: a target sRGB image, turned into target amplitude; output: the SLM phase pattern. The
  display's propagation f is unknown; a model (angular spectrum method) stands in for it
  (Sec. 3, Eq. 1, Eq. 2, p. 4).
- Data: DIV2K, 800 training images at 1080p; 100 test images in simulation, 8 captured images on
  the prototype (Sec. 5.2, p. 7; Fig. 2, p. 2; Table 1, p. 8).
- Prototype: HOLOEYE LETO phase-only LCoS, 1920×1080, 6.4 µm pitch, 60 Hz, 8 bits; lasers at
  638, 520 and 450 nm; machine-vision camera (App. B, pp. 13-14).

### Architecture and sizes

- SGD hologram: optimise the phase with Adam through the model (Sec. 3.1, p. 5).
- Camera-in-the-loop (CITL) optimisation: the forward pass shows the phase and captures the image;
  gradients come from the model as a proxy (Sec. 4, Eq. 3, Eq. 4, p. 5).
- Calibrated model: Gaussian-mixture source intensity (3 Gaussians), Zernike aberrations, an MLP
  voltage-to-phase lookup with a 2-number latent code per SLM pixel, a learned target field and a
  small CNN for content-dependent undiffracted light (Sec. 5.1, Eq. 6, pp. 6-7).
- HoloNet: two U-Nets (target-phase generator and phase encoder), four down and up blocks each, 16
  initial features, with the Zernike-compensated propagation between them; one network per colour
  channel; 2,868,754 parameters (Sec. 6, Fig. 7, pp. 9-10).

### Objective

- Loss between scaled reconstructed amplitude and target amplitude (Sec. 3, Eq. 2, p. 4); the
  calibrated model is fitted over all training images and their phases (Sec. 5.1, Eq. 5, p. 6).
- HoloNet: L2 plus 0.025 times a VGG feature loss over 5 layers, scale 0.95 (Sec. 6, Eq. 7, p. 10).

### Training and compute

- Model calibration: about 800 images, about 15 epochs, batch about 2 (Alg. 1, p. 6); about 5
  hours per colour channel (supplement p. 13, Sec. S5).
- HoloNet: 5 epochs, 800 images × 4 flips per epoch, images fitted to 1600×880 and padded to
  1080p (Sec. 6, p. 10); about 8 hours per channel (supplement p. 13).
- RTX 2080 Ti for CITL optimisation and the model; Quadro RTX 6000 for HoloNet (supplement p. 13).

### Design choices

- Plain SGD instead of specialised phase-retrieval methods (C1) (Sec. 3.1, p. 5).
- An interpretable physical model instead of a generic network as the display proxy (Sec. 5.1,
  p. 6); its parts are ablated in C8 (Table 1, p. 8).
- HoloNet's two-network structure instead of one large U-Net (C11) (Sec. 6, p. 10).

## Assumptions

- A1: A phase-only SLM lit by a coherent source, at 1080p (Sec. 3, p. 4).
- A2: Only 2D images at one plane, except the varifocal and multiplane demonstrations
  (Sec. 1, Sec. 8, pp. 2-3, p. 12).
- A3: The calibration belongs to one display and one camera position: model and CITL results are
  for that prototype (Sec. 4, p. 6).
- A4: The gradients of the real optics are close to the proxy model's (Sec. 4, Eq. 3, pp. 5-6).
- A5: The display's phase range is 0 to 2π (Sec. S6).
- A6: Simulated results use the same model to optimise and to reconstruct (Fig. 2, p. 2).

## Claims

- C1: In simulation with a matched model (100 DIV2K images), SGD reaches the best quality: sRGB
  PSNR 34.28 dB, against 29.70 Wirtinger holography, 26.19 double phase (DPAC) and 21.82
  Gerchberg-Saxton (supplement p. 2) [A1, A2, A6] (Sec. S1, Fig. 2, p. 2).
- C2: A slight model mismatch (laser intensity, phase nonlinearity, aberrations) drops every
  method to about 15-17 dB sRGB PSNR (supplement p. 2: 14.54 to 16.79) [A1, A2]
  (Sec. S1, Fig. 2, p. 2).
- C3: CITL optimisation significantly reduces the artifacts of that mismatch on hardware and gives
  the best captured quality of all methods tested: mean over 8 images 18.5 dB PSNR and 0.66 SSIM,
  against 16.8 and 0.61 for SGD with the ideal model (supplement p. 7, Tables 1-2) [A1, A2, A3, A4]
  (Sec. S3, Sec. 4, Fig. 4, pp. 5-6).
- C4: The CITL-calibrated model needs no camera at inference and generalises to unseen images, at a
  slight quality cost against per-image CITL: 17.7 against 18.5 dB PSNR, 0.58 against 0.66 SSIM
  (supplement p. 7) [A1, A2, A3] (Sec. S3, Sec. 5.3, p. 9).
- C5: In simulation HoloNet runs at about 40 frames per second for full-colour 1080p with about 30
  dB PSNR (sRGB 29.84, supplement p. 2) on a Quadro RTX 6000; Wirtinger holography needs about 10 s
  for comparable quality [A1, A2, A6] (Sec. 6, Fig. 2, p. 2, p. 10).
- C6: Captured on the prototype, HoloNet (mean 17.1 dB, 0.62 SSIM) beats DPAC (14.2 dB, 0.49), the
  other real-time method, and is comparable to Wirtinger holography (16.9 dB, 0.58) (supplement p.
  7); its means are slightly ahead of Wirtinger's [A1, A2, A3, A5] (Sec. S3, Sec. 6, Fig. 6, p. 8,
  p. 10).
- C7: HoloNet is limited by the calibrated model's accuracy, which it is trained against
  [A3] (Sec. 8, p. 12).
- C8: Ablation (green channel, 1 epoch, 8 images): mean PSNR rises from 18.1 (ideal model) to
  18.2 with source amplitude, 18.2 adding Zernike terms, 19.1 with a global lookup table, 19.2
  with a per-pixel one and 19.5 with target field and CNN; SSIM goes 0.59, 0.59, 0.59, 0.56,
  0.57, 0.60 [A3] (Sec. 5.2.1, Table 1, p. 8).
- C9: Runtimes: CITL optimisation about 270 s per image (500 iterations); SGD with the calibrated
  model about 120 s, with the ideal model about 20 s, these on an RTX 2080 Ti; HoloNet about
  24 ms for three channels on a Quadro RTX 6000 (supplement p. 13) [A1] (Sec. S5, Sec. 8, p. 11).
- C10: A conventional U-Net of 369,107,553 parameters on the same ideal model and loss is as fast as
  DPAC and HoloNet but worse in quality; simulated sRGB PSNR 22.37 (supplement p. 2)
  [A1, A2, A6] (Sec. 6, Fig. 2, p. 2, p. 10).
- C11: HoloNet, with about two orders of magnitude fewer parameters (2,868,754), achieves higher
  quality than that U-Net [A1, A2, A6] (Sec. 6, p. 10).
- C12: One SLM phase pattern can be optimised for three depths at once (multiplane), and models
  calibrated per distance give a varifocal mode; shown as captured images, with no metrics
  [A1, A3] (Sec. 7, Fig. 8, Fig. 9, pp. 10-11).
- C13: DPAC looks worse here than in Maimone et al. partly because of harder test images and
  because this SLM wraps DPAC's 0 to 3π phases; its interlaced grid also sends light into ghost
  copies, so it is less light-efficient [A5] (Sec. S6).

## Implementation notes

- Calibrate the camera-to-image homography with a 21×12 dot pattern over a 1600×880 region, and
  redo it at the start of each epoch against drift (source: Sec. S5, supplement p. 12).
- Capture 16-bit raw, image enhancements off, fixed focus and white balance, 50 ms exposure
  (source: Sec. S5, supplement p. 13).
- Multiplane loss: mask each target to its in-focus parts and add a Laplacian smoothness term on
  the rest with weight 1e-7 (source: Sec. S7, supplement p. 18).
- Source code and calibrated parameters are on the project page (source: App. B, p. 14).

## Limitations / open questions

- CITL optimisation needs a camera and minutes per target image (Sec. 8, p. 11).
- HoloNet does 2D only; the multiplane version didn't fit in GPU memory. Benchtop, monocular
  (Sec. 8, p. 12).
- The remaining gap to per-image CITL is attributed to content-dependent undiffracted light
  (Sec. 8, pp. 11-12); no zeroth-order filter was applied, and the measured zeroth-order ratio is
  14-17% (supplement p. 12, Sec. S5).
- Captured PSNR values are low in absolute terms (under 19 dB on average) for every method
  (Table 1, p. 8; supplement p. 7).
- Open question: the calibrated model's mean SSIM (0.58) is below plain SGD's (0.61) while its
  PSNR is higher (supplement p. 7), so "better than the ideal model" depends on the metric.
- Open question: in the ablation the Zernike terms add nothing to the mean PSNR (18.2 both), so
  the text's "each of the model parts improves" is weak there (Table 1, p. 8).

## Related

- extends [[maimone2017holographic]]: keeps its phase-only near-eye setup and compares against its
  double phase coding, replacing the ideal propagation assumption with a camera-calibrated one.
- uses [[johnson2016perceptual]]: VGG feature loss for HoloNet (Sec. 6, p. 10).
- related (our setting): none. Fitting a differentiable model of real hardware from captures is a
  general way to close a simulator gap, untested for us; our games are emulated. No link to agent
  memory, PPO, our GPU kernels or the PPU/splat graphics work.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
