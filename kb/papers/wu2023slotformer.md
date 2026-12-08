---
id: wu2023slotformer
title: "SlotFormer: Unsupervised Visual Dynamics Simulation with Object-Centric Models"
authors: [Ziyi Wu, Nikita Dvornik, Klaus Greff, Thomas Kipf, Animesh Garg]
year: 2023
venue: ICLR 2023
url: https://arxiv.org/abs/2210.05861
arxiv: 2210.05861
doi:
pdf_sha256: 72a02a479b5b2747548aeb8f3639a251b9aff2a577d81e1140d270f117fdcedb
tags: [slotformer, object-centric, slot-dynamics, video-prediction, savi, visual-question-answering, planning]
area: object-centric
area2: world-models
status: read
read: 2026-12-08
---

# SlotFormer: Unsupervised Visual Dynamics Simulation with Object-Centric Models

Version read: arXiv v2 (21 Jan 2023), 26 pages including the appendices.

## TL;DR

A transformer over the slots of a frozen SAVi or STEVE model autoregressively predicts future slots,
without actions. Best mean rollout LPIPS on OBJ3D and CLEVRER (64x64); rollouts raise a re-implemented
Aloe's CLEVRER predictive VQA from 93.1% to 96.5% per option, with smaller gains on Physion and PHYRE.

## Problem

Frame-level video predictors treat objects and background alike and drift at long horizons; earlier
object-centric dynamics models either build in strong object priors or model per-frame interaction
and temporal evolution with separate networks, using a one-step context (Sec. 1, pp. 1-2, Sec. 2,
p. 2).

## Method

### Setup

- Input: T burn-in video frames; output: the slots of K future frames, decoded to frames and masks
  by the object-centric model's decoder. No actions (Sec. 3, pp. 3-4, App. F, p. 25).
- Datasets: OBJ3D (2,920 training and 200 test videos, first 50 of 100 frames), CLEVRER (video
  prediction: every second frame, 64 in all), Physion (8 scenarios, videos cut at 150 frames and
  subsampled by 3), PHYRE ball tier (25 templates, within-template, 1 FPS) (Sec. 4.1, p. 5,
  App. B, p. 16).

### Architecture and sizes

- Stage 1: an object-centric model, pretrained by reconstruction on the target dataset and then
  used to extract slots: unconditional SAVi (OBJ3D, CLEVRER, PHYRE) or STEVE (Physion)
  (Sec. 3.1, pp. 3-4, Sec. 4.1, p. 5).
- Stage 2: slots are linearly projected to D_e, given a sinusoidal position encoding per time step
  only (all slots of a step share it, keeping slot permutation equivariance), and fed to a
  transformer encoder over all T x N tokens; a linear layer maps the last N outputs to the next
  slots, with a residual connection from the previous slots; predictions are fed back to roll out
  (Sec. 3.2, p. 4, Eq. 1-2).
- 8 heads, FFN width 4 x D_e, Pre-LN (App. C, p. 18).
- Per dataset (OBJ3D / CLEVRER / Physion / PHYRE): resolution 64 / 64 / 128 / 128; slots N 6 / 7 /
  6 / 8; slot size 128 / 128 / 192 / 128; burn-in T 6 / 6 / 15 / 1; training rollout K 10; D_e 128 /
  256 / 256 / 256; layers 4 / 4 / 8 / 8 (Table 8, p. 17).

### Objective

- L = L_S + lambda L_I (Eq. 3-5, p. 4): L_S is the mean squared L2 error of predicted slots over
  the K steps and N slots; L_I is the mean squared pixel error of the predicted slots decoded by
  the frozen SAVi decoder. lambda = 1 on OBJ3D and CLEVRER, 0 on Physion and PHYRE for memory
  (Table 8, p. 17, App. C, p. 18).
- Training feeds the model's own predictions back as inputs over the K steps, all slots of a step
  predicted in parallel (no teacher forcing, no causal mask) (Sec. 3.3, p. 4).

### Training and compute

- SlotFormer: Adam, initial rate 2e-4, cosine decay to 0, warm-up over the first 5% of steps, no
  gradient clipping or weight decay; batch 128 / 128 / 128 / 64; steps 200k / 500k / 250k / 300k
  (App. C, p. 18, Table 8, p. 17).
- Slot model: batch 64 / 64 / 48 / 64; steps 80k / 200k / 460k / 370k; SAVi clips of 6 frames,
  Adam up to 2e-4 with cosine decay, gradient norm 0.05 (Table 8, App. C, p. 17).
- All methods train on servers with 4 "modern GPUs" in under 5 days; GPU model not stated
  (Reproducibility statement, p. 10).

### Design choices

- Joint attention over all slots of all steps, not a per-step interaction model plus an LSTM
  (C13).
- Temporal-only position encoding (C10).
- Multi-step training on predicted slots instead of teacher forcing (C10, C11).
- Image reconstruction loss for attribute consistency (C10).
- Stochastic SAVi on CLEVRER: the slot initialisation for the next frame is sampled from a
  predicted Gaussian, with a KL term of weight 1e-4 pulling its variance towards 0.1 (std), so that
  empty slots differ (App. C, Eq. 6-7, pp. 17-18; C14).
- Burn-in length, rollout length and depth (C12).

## Assumptions

- A1: Slots come from an object-centric model (SAVi or STEVE) pretrained without supervision on
  videos of the same dataset and not updated while the dynamics model trains (Sec. 3.1, pp. 3-4,
  App. F, p. 24).
- A2: The data are synthetic videos of simulated physical scenes (CLEVR-like 3D, Physion, 2D
  PHYRE) at 64x64 or 128x128 (Sec. 4.1, p. 5, Table 8, p. 17).
- A3: Future prediction is unconditional: no actions enter the dynamics model (App. F, p. 25).
- A4: The model is deterministic, so the future should be nearly determined by the burn-in frames
  (reader's inference, App. F, p. 25).
- A5: Each downstream task has its own supervised readout trained on slots or rollouts (Aloe,
  a Physion contact readout, a PHYRE success classifier) (Sec. 4.3-4.4, pp. 7-8, App. C,
  pp. 18-19).
- A6: Slots stay aligned over time, as the object-centric model's recurrent initialisation gives
  them (Sec. 3.1, p. 3, Sec. 3.2, p. 4).
- A7: CLEVRER video-prediction scores exclude clips where new objects enter during the rollout
  (Sec. 4.1, p. 5).

## Claims

- C1: Video prediction on OBJ3D (64x64, 44 rollout steps, mean over steps), PSNR / SSIM / LPIPS:
  PredRNN 33.68 / 0.91 / 0.12, SAVi-dyn 32.94 / 0.91 / 0.12, G-SWM 31.43 / 0.89 / 0.10, VQFormer
  30.71 / 0.86 / 0.11, SlotFormer 32.40 / 0.91 / 0.08: best on LPIPS, not on PSNR [A1, A2, A3, A4,
  A6] (Table 1, p. 6).
- C2: Video prediction on CLEVRER (64x64, 42 rollout steps), PSNR / SSIM / LPIPS: PredRNN 31.34 /
  0.90 / 0.17, SAVi-dyn 29.77 / 0.89 / 0.19, G-SWM 28.42 / 0.89 / 0.16, VQFormer 26.80 / 0.85 /
  0.18, SlotFormer 30.21 / 0.89 / 0.11 [A1, A2, A3, A4, A6, A7] (Table 1, p. 6).
- C3: SlotFormer's early rollout frames are worse than the baselines' (it depends on pretrained
  slot reconstructions), and it leads at longer horizons (OBJ3D per-step LPIPS) [A1, A2, A3, A4,
  A6] (Sec. 4.2, pp. 6-7, Fig. 2, App. F, pp. 24-25).
- C4: Object dynamics on CLEVRER (64x64, mean over 42 steps), AR / ARI / FG-ARI / FG-mIoU in %:
  SAVi-dyn 8.94 / 8.64 / 64.32 / 18.25, G-SWM 43.98 / 57.14 / 49.61 / 24.44, SlotFormer 53.14 /
  63.45 / 63.00 / 29.81; SAVi-dyn's higher FG-ARI comes from blurry masks, since FG-ARI ignores
  false positives [A1, A2, A3, A4, A6, A7] (Table 2, p. 6, Sec. 4.2, p. 7).
- C5: A sharp image decoder alone does not give good dynamics: VQFormer (the same autoregressive
  transformer on 16 VQ-VAE patch tokens per frame) makes sharp frames with wrong dynamics and
  attributes [A2, A3, A4] (Sec. 4.2, p. 7, App. D, p. 19).
- C6: CLEVRER predictive VQA, per option / per question: Aloe (re-implemented, SAVi slots) 93.1 /
  87.3 (published Aloe 93.5 / 87.5); that re-implementation with SlotFormer's rolled-out slots
  96.5 / 93.3; DCL 90.5 / 82.0 and VRDP with
  pretrained detectors 94.5 / 89.2 (supervised detectors), VRDP with Slot Attention 91.7 / 83.8.
  The authors report first per option and second per question on the public leaderboard's
  predictive subset [A1, A2, A3, A4, A5, A6] (Table 3, p. 7, Sec. 4.3, pp. 7-8, Table 9, p. 21).
- C7: Physion contact prediction (STEVE slots, 128x128; readout fit on observed frames vs observed
  plus rollout): SlotFormer 65.2 to 67.1 (+1.9); RPIN (reproduced, ground-truth boxes) 62.8 to 63.8
  (+1.0); pDEIT-lstm (reproduced) 59.2 to 60.0 (+0.8); human 74.7. The reproduced baselines use
  the paper's improved readout; the published rows are RPIN 54.3 to 55.7 (+1.4) and pDEIT-lstm
  59.9 to 60.5 (+0.6) [A1, A2, A3, A4, A5, A6] (Table 4, p. 7, Sec. 4.3, p. 8, App. C, p. 19,
  App. D, p. 20, Table 10, p. 21).
- C8: PHYRE ball tier, within-template, AUCCESS over 10 folds (128x128, background changed to
  black): SlotFormer 82.0 +- 1.1 against 80.7 +- 1.0 for the same success scoring from the first
  frame's SAVi slots only (+1.3); RAND 13.7, MEM 2.4, DQN 77.6, Dec[Joint] 80.0, RPIN 85.2 and
  Dyn-DQN 86.2, the last four learned ones using ground-truth masks. The authors call it on par
  with methods given ground-truth object information; RPIN and Dyn-DQN are above it [A1, A2, A3,
  A4, A5, A6] (Table 5, Sec. 4.4, pp. 8-9, App. B, p. 16).
- C9: The unsupervised dynamics model improves supervised downstream tasks (VQA, goal-conditioned
  planning) and gives state-of-the-art or comparable results when paired with a task-specific
  readout [A1, A2, A3, A4, A5, A6] (Abstract, p. 1, Sec. 5, p. 9).
- C10: Ablation on OBJ3D, PSNR / SSIM / LPIPS: full model (T=6, 4 layers) 32.40 / 0.91 / 0.080;
  8 layers 32.12 / 0.89 / 0.087 (put down to overfitting); position encoding that numbers every
  slot 32.05 / 0.90 / 0.082; teacher forcing 30.52 / 0.87 / 0.106; no image loss 31.23 / 0.88 /
  0.093 [A1, A2, A3, A4, A6] (Table 6, Sec. 4.5, p. 9).
- C11: Ablation on Physion, accuracy gained by rollout: full model (T=15, K=10, 8 layers) 1.9;
  T=10 1.0; K=5 0.5; K=15 1.9; 4 layers 1.3; 12 layers diverges; naive position encoding 1.6;
  teacher forcing 0.2 [A1, A2, A3, A4, A5, A6] (Table 7, Sec. 4.5, p. 9).
- C12: Burn-in length: OBJ3D LPIPS for T = 3 / 4 / 6 / 8 is 0.093 / 0.088 / 0.080 / 0.082, best at
  6; on Physion the rollout gain grows with T up to the 15 observed frames, and with training
  rollout length K until it plateaus at 10 [A1, A2, A3, A4, A5, A6] (Table 6-7, p. 9, App. E.5,
  Fig. 11, pp. 23-24).
- C13: Joint space-time attention beats a Slot-LSTM (same transformer on one step's slots plus a
  per-slot LSTM, same SAVi slots): OBJ3D LPIPS 0.08 vs 0.09, CLEVRER LPIPS 0.11 vs 0.13 and
  AR / ARI / FG-ARI / FG-mIoU 53.14 / 63.45 / 63.00 / 29.81 vs 48.52 / 59.58 / 58.42 / 27.84; the
  re-implemented OCVT is lower still (CLEVRER LPIPS 0.18, AR 36.19) [A1, A2, A3, A4, A6, A7]
  (App. E.3, Table 14-15, p. 22).
- C14: Vanilla SAVi can miss objects that enter a CLEVRER video later, because its empty slots are
  nearly identical (squared distance generally below 0.05) and all attend to the first newcomer;
  the stochastic variant detects all objects throughout (no table) [A2] (App. C, Fig. 6,
  pp. 17-18).
- C15: Rollouts handle objects that first appear during burn-in, since SAVi detects them
  (qualitative, CLEVRER) [A1, A2, A3, A4, A6] (App. E.6, Fig. 12, p. 24).

## Implementation notes

- CLEVRER uses 7 slots for at most 6 objects (source: App. C, p. 17).
- SAVi uses the CATER-experiment encoder, decoder, corrector and transformer predictor of the SAVi
  paper; on PHYRE the decoder's broadcast grid is 16x16 for small objects (source: App. C, p. 17).
- STEVE is trained in two stages (dVAE first), unlike its paper (source: App. C, p. 18).
- Aloe is re-implemented with 12 reasoning layers instead of 28, 250k steps (source: App. C,
  p. 18, App. D, p. 19).
- Physion readout: a fully connected layer on every concatenated slot pair, max-pooled over pairs
  and time, fit on the first 75 frames only; baselines get the same readout (source: App. C,
  pp. 18-19).
- PHYRE: rank 10,000 pre-defined actions by a CLS-token transformer plus 2-layer MLP over
  predicted slots; rollout starts from one frame and conditions on up to 6 steps (source: App. C,
  p. 19, Sec. 4.4, p. 8).
- Training clips are short and cropped from the videos; evaluation rolls out longer (source:
  Sec. 4.2, p. 5).
- Code release was promised with the camera-ready, project page slotformer.github.io (source:
  Reproducibility statement, p. 10).

## Limitations / open questions

- It depends on pretrained object-centric models, which do not yet scale to real-world video
  (App. F, p. 24).
- Two-stage training hurts early rollout steps; joint training is future work (App. F, p. 25).
- Deterministic, so it cannot model uncertain futures (App. F, p. 25).
- Only unconditional prediction was tested; action-conditioned generation is future work
  (App. F, p. 25).
- Predicted frames on Physion are poor because STEVE's decoder is not made for pixel
  reconstruction (App. E.1, pp. 20-21).
- PHYRE needed a black background because SAVi missed light-coloured objects (App. B, p. 16).
- Sec. 4.1, Sec. 4.3 and App. B call the Physion readout linear, following the official protocol,
  while App. C describes a pairwise max-pooled readout (p. 5, p. 7, p. 16, App. C, p. 18).
- Figure 9's caption names metrics (FG-API, FG-mIoU) other than the four plotted (App. E.2,
  Fig. 9, p. 21).
- No error bars on the video-prediction or VQA tables (Table 1-4, pp. 6-7).
- Open question: the dynamics model has no action input, so it is not a world model for control as
  it stands; how rollouts fare with actions and many small fast objects is untested.

## Related

- uses [[kipf2022conditional]]: unconditional SAVi supplies the slots on OBJ3D, CLEVRER and PHYRE
- uses [[locatello2020slot]]: Slot Attention binds the per-frame slots in the object-centric model
- related [[lin2020improving]]: G-SWM is a video-prediction baseline, behind on LPIPS and on the
  CLEVRER object metrics
- uses [[singh2022illiterate]]: before training STEVE's slot model it pretrains a discrete VAE for
  patch tokens, citing this paper

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
