---
id: zhang2026gaze
title: Human Gaze Reveals Task-Dependent Alignment Between Vision Model Depth and Human Visual Cortex
authors: [Zihuan Zhang, Zehao Wen, Tianmin Shu, Ernst Niebur]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2612.21046
arxiv: 2612.21046
doi:
pdf_sha256: ade372db305709121e56f67312213bb907114415b4909e4a7915a6e46d3da495
tags: [gaze, fixation-prediction, fmri, model-brain-alignment, linear-probe, depth, visual-attention]
area: representation-learning
area2:
status: read
read: 2026-12-20
---

# Human Gaze Reveals Task-Dependent Alignment Between Vision Model Depth and Human Visual Cortex

<!-- Preprint (arXiv v1, 13 Dec 2026, 33 pages with supplement); no venue found (docs/intake.md "Venue lookup").
Main text pp. 1-13 read in full; supplement (pp. 16-33) read for Tables S4, S5, S10, S11, the p. 21 text on them and the
methods sections S1; the other supplementary tables and figures were skimmed by title. -->

## TL;DR

Linear readouts at four depths of fifteen frozen vision models predict human fixations and NSD fMRI. Depths
that predict gaze better predict cortex better (most in hV4, midventral); search shifts gaze information deeper
and cortical alignment from V1-V3 to higher areas, model ranks unchanged; CNN terminal layers lose gaze info.

## Problem

Models trained for recognition predict where people look, but where in a network's depth the fixation-relevant
information sits, and how that relates to human visual cortex and to the viewer's task (free viewing versus
search), was unclear (Abstract, p. 1; p. 2). Prior work compares whole systems (decoder, calibration,
task conditioning), not a common restricted readout across depths (p. 2).

## Method

### Setup

- Fifteen frozen pretrained systems, no gaze supervision: ResNet-50, ConvNeXt-T, ViT-B/16, DeiT-S, DINOv2-S/14,
  DINOv3-S/16, OpenCLIP (ImageNet fine-tuned), SigLIP-B/16, MambaVision-T, Hiera-T, Swin-T, SwinV2-T, and the
  DeiT-S variants DynamicViT, ToMe and AdaptiveNN (four-glimpse) (p. 3, p. 11).
- Four depths per system (ℓ1-ℓ4: stage outputs, transformer blocks 2, 5, 8, 11, or AdaptiveNN states after 0,
  1, 2, 4 glimpses), giving 60 representations (p. 11).
- Behaviour: COCO-FreeView and COCO-Search18 on 4,317 shared images, a 623-image held-out test set (89,737
  free-viewing fixations; 7,892 target-present search fixations on 332 image-target pairs); replications on
  CAT2000 and SALICON (p. 11).
- Brain: Natural Scenes Dataset (Algonauts release), four participants, 15 regions of interest in four
  composites (early retinotopic, dorsal/lateral/parietal, ventral semantic, category-selective) (Methods,
  pp. 11-12).

### Architecture and sizes

- Fixation readout: each feature field resampled to 14×14, standardised, PCA to 128 components, then a
  linear weight map added to the log of a learned spatial prior, softmax over a 64×64 grid (p. 11).
- Cortical readout: flatten the field, PCA (rank chosen from 32-512) plus ridge regression, one model per
  participant and ROI (p. 12).
- Scores: fixation information gain (IG, bits per fixation, over the spatial prior) and cortical Pearson r
  between predicted and measured held-out responses (Fig. 1, p. 2, p. 12).

### Objective

- Fixation readout: maximum likelihood of fixations, with smoothing and L2 penalty chosen on validation
  likelihood; cortical readout: ridge, with PCA rank and penalty from validation correlation (pp. 11-12).

### Training and compute

- Backbones are frozen; only readouts are fitted. Compute and hardware are not stated.
- Inference: 10,000 image bootstraps, joint resampling of images and participants, within-model depth-label
  permutation tests (100,000), Benjamini-Hochberg correction (pp. 12-13).

### Design choices

- Depth analysis centres each model's scores on its own four-depth mean, to remove between-model offsets
  (p. 3; C5).
- Six dependence groups of related backbones for null construction and deletion checks (p. 12; C4).
- Search readouts are conditioned on target category, so the task contrast is a target-conditioned one
  (p. 10; C7-C9).

## Assumptions

- A1: Fixation-relevant and cortex-predictive information is linearly accessible from the frozen features, at a
  rank-128 PCA reduction for gaze (p. 3, p. 11).
- A2: The cortical reference is natural-scene fMRI from four participants who saw different images from the
  eye-tracking cohorts; the experiment has no search-task fMRI (p. 10, p. 12).
- A3: Four depths per system index computational order rather than equal physical depth increments, and are
  fixed across tasks, participants and regions (p. 3, p. 11).
- A4: The fifteen-model panel and its dependence groups (shared backbones such as DeiT) are fixed, and
  correlations over 60 model-depth pairs treat them as comparable units (p. 12).
- A5: Behavioural scores use a common full-field preprocessing (aspect-preserving resize, 14×14 resampling),
  with native preprocessing a sensitivity analysis (p. 11).
- A6: Search results use correct target-present trials, 18 target categories weighted equally, with
  target-absent search and the first nine fixations as sensitivities (pp. 11-12).
- A7: Small-sample scale: four fMRI participants and 623 test images (p. 10).

## Claims

- C1: Every one of the fifteen frozen models predicts held-out fixations better than the image-independent
  spatial prior: mean IG over four depths ranges 0.272-0.520 bits per fixation, DINOv2 highest at 0.5204
  (95% CI [0.4952, 0.5458]), a finite-observer reference of 0.7608 [0.7250, 0.7968] is 68.4% recovered
  by DINOv2 [A1, A3, A5, A7] (p. 3, Fig. 2a, p. 4).
- C2: Model ordering by fixation IG is stable across COCO-FreeView, CAT2000 and SALICON (pairwise Spearman
  ρ = 0.871-0.964), and parameter count is unrelated to it (ρ = -0.182); the controls give IG 0 for the prior,
  0.145 [0.127, 0.163] for a fixed low-level feature bank and about 0 under label or spatial shuffles [A1, A3,
  A5, A7] (p. 3, Fig. 2c, p. 4, Table S4, p. 20).
- C3: The same frozen features explain 34.4-47.8% of explainable cortical variance on average (SigLIP 47.8,
  DINOv2 45.0, AdaptiveNN 44.7, ToMe 44.0); the raw Pearson r over 3,600 model-depth-participant-ROI cells
  averages 0.3906 (range 0.1494-0.6029), highest in V1 (0.4767) [A1, A2, A3, A7] (pp. 3-4).
- C4: Across the fifteen model means fixation IG and cortical r correlate positively (Spearman ρ = 0.55);
  image-participant resampling keeps the association, but dependence-aware permutations do not resolve fine
  ordering within related-model groups (all q ≥ 0.337) [A1, A4, A7] (Fig. 2b, p. 4).
- C5: Within models, centred fixation predictivity and centred cortical predictivity covary across the 60
  model-depth pairs, in all four composites: early retinotopic ρ = 0.701 [0.586, 0.811], ventral semantic
  0.588 [0.424, 0.712], dorsal/lateral/parietal 0.414 [0.350, 0.517] (q = 0.019), category-selective 0.360
  [0.310, 0.423] (q = 0.035) [A1, A3, A4, A7] (Table 1, p. 6, p. 4).
- C6: By region the depth correspondence is strongest in midventral cortex (ρ = 0.892), hV4 (0.889), V3
  (0.802) and midlateral cortex (0.716), and much lower in V1 (0.338) although V1 is the most predictable
  region in raw r [A1, A2, A3, A7] (pp. 4-5, Fig. 3d, p. 5).
- C7: Viewing goal preserves model rankings (cross-task model-mean rank correlation ρ = 0.989) and changes the
  models' association with cortical predictivity by only 0.018-0.021 across the four composites, every
  interval spanning zero [A1, A2, A4, A6, A7] (p. 6).
- C8: Search moves fixation predictivity to deeper representations: the mean ℓ4 − ℓ1 IG goes from −0.019 bits per
  fixation (free viewing) to +0.271 (search), rising in 13 of 15 models; the depth of peak predictivity moves
  later for four systems and never earlier (DINOv2 and DINOv3 ℓ3 → ℓ4) [A1, A3, A5, A6, A7] (p. 7).
- C9: Search lowers depth correspondence with early retinotopic cortex (ρ 0.659 → 0.426, Δρ = −0.233 [−0.321,
  −0.163]) and raises it for dorsal/lateral/parietal (+0.203), ventral semantic (+0.143) and
  category-selective cortex (+0.221), model-wise q < 0.001; the omnibus interaction is 0.137 [0.082, 0.236]
  (p < 0.001), and group-synchronised tests give p = 0.031 (ventral composite q_group = 0.062) [A1, A2, A3,
  A4, A6, A7] (p. 7, Table S10, p. 28).
- C10: By ROI, V1, V2, V3 fall by −0.290, −0.259, −0.201 under search, whereas hV4 (0.890 versus 0.864) and
  midventral cortex (0.893 versus 0.860) stay strongly aligned in both, with changes spanning zero; lateral
  (+0.247), parietal (+0.234), ventral (+0.232) and face/place/body/word regions (+0.198 to +0.244) rise
  [A1, A2, A3, A6, A7] (p. 7, Table S10, p. 28).
- C11: The redistribution under search also appears with native preprocessing, within the first nine fixations
  and for target-absent search, and the four composite directions survive every leave-one-model and
  leave-one-group deletion [A1, A3, A4, A5, A6, A7] (p. 7).
- C12: Terminal-depth fixation information drops in convolutional and hierarchical models (ResNet-50 0.564 →
  0.121 bits per fixation from ℓ3 to ℓ4, Hiera-T 0.567 → 0.196) while cortical predictivity stays substantial
  (ResNet 0.431 → 0.392, Hiera 0.409 → 0.375); dense self-supervised transformers keep more (DINOv2 0.594 →
  0.532, DINOv3 0.589 → 0.567) [A1, A3, A7] (p. 7, Fig. 5, p. 8).
- C13: Both diagnostics that remove each depth's across-model mean keep the direction of all four search-minus-free
  changes, with smaller magnitudes, especially when the shared rank profile is removed. Primary Δρ → means
  removed then ranked → ranked then means removed: early retinotopic −0.233 → −0.031 → −0.053,
  dorsal/lateral/parietal +0.203 → +0.122 → +0.016, ventral +0.143 → +0.100 → +0.005, category-selective
  +0.221 → +0.127 → +0.016; the paper concludes the redistribution "substantially involves" the depth
  organisation shared across the panel [A1, A3, A4, A6] (Table S11, p. 28, p. 21).
- C14: Token-reduced and glimpse-based systems keep cortical predictivity near the static DeiT's: normalised
  cortical means 44.0% (ToMe) and 44.7% (AdaptiveNN) against 43.2% for static DeiT-S, while AdaptiveNN has
  the lowest dense fixation IG (0.272) [A1, A2, A3, A7] (p. 10, Fig. 2a, p. 4).

## Implementation notes

- Common input profile: resize preserving aspect, place on a mean-RGB canvas of 224 px (288 for AdaptiveNN),
  drop non-spatial tokens, bilinear resample to 14×14 (source: p. 11).
- DynamicViT features are scattered back to their patch positions with zeros at dropped tokens and a retention
  mask channel; ToMe merged embeddings are broadcast to member patches (source: Table S2-S3 text, p. 18).
- Splits: seed 123; neural train/test 7,873/1,968 for participants 1 and 2 (source: p. 12).
- Hyperparameter grids: PCA ranks {32, 64, 128, 256, 512}, ridge {1e-3..1e6}, prior bandwidth {1.5, 3, 6}
  pixels, mixture {1e-5, 1e-4}, readout L2 {1e-3..1} (source: pp. 11-12).
- Code and derived results are in an unnamed "study repository"; no URL in the PDF (source: Data and Code
  availability, p. 13).
- Noise ceiling = s²/(s² + 1/3) for the three-repeat NSD convention, normalised score 100·r² divided by it (source:
  p. 12).

## Limitations / open questions

- Behavioural and neural data come from independent cohorts and image sets, with four participants and
  different observer cohorts for free viewing and search (p. 10).
- The task contrast characterises target-conditioned fixation prediction, since search readouts receive the
  target category; matching conditioning across tasks is future work. The neural axis is fixed, so there is no
  search-task fMRI and Δρ measures alignment with the natural-scene hierarchy (p. 10, p. 12).
- Four depths sample computational order only; training, architecture and computation are confounded across
  the panel, so causes are not isolated (p. 10).
- Bootstraps cover image and participant variation, not repeated images across targets or observer sampling
  (p. 10).
- Mechanisms (semantic concentration, goal-dependent readout) are proposals; the paper states that causal and
  time-resolved tests are needed (p. 9, p. 10).
- Reader's note: the claims about "task-dependent" cortical alignment are alignment of model-depth profiles with
  a fixed cortical map, not measured cortical change under search.
- Reader's note: DINOv2 and DINOv3 (and DeiT variants) share lineages, so 15 models are not 15 independent
  samples; the paper's group-level q values (e.g. 0.062 ventral) are weaker than its model-wise ones.
- Open question: would a nonlinear or higher-rank gaze readout remove the terminal drop of CNNs (the paper
  suggests recoding rather than loss)?

## Related

- uses [[oquab2024dinov2]]: DINOv2-S/14 is the top fixation predictor and one of the two dense
  self-supervised models that keep terminal-depth spatial information (C1, C12).
- uses [[bolya2023merging]]: ToMe (reduction rate 13) is one of the fifteen frozen systems, used to test
  whether token merging keeps cortical predictivity (C14).
- uses [[he2016deep]]: ResNet-50 is the convolutional reference whose terminal fixation information drops (C12).
- uses [[liu2022convnet]]: ConvNeXt-T is in the panel as a modern convolutional backbone (p. 3).
- uses [[dosovitskiy2021image]]: ViT-B/16 (and the DeiT-S that shares its design) is one of the flat
  transformers in the panel (p. 3).
- related [[itti1998saliency]]: the classic bottom-up saliency model the paper cites as the origin of
  computational fixation prediction (p. 2).
- related [[zhang2020atarihead]]: human gaze on Atari games and a gaze-prediction network; this paper instead
  probes frozen ImageNet-scale backbones on natural-image gaze, so game frames are not covered.
- related [[fry2026active]]: foveated, glimpse-based active ViT; this paper's AdaptiveNN and token-reduction
  results (C14) bear on how much of a dense ViT's knowledge survives selective computation.
- related (our setting, untested): a candidate probe for which depth of a frozen encoder to feed a gaze- or
  token-selection module in our game agents; the finding that terminal CNN layers lose spatial information is
  a caution for using final-layer features, but nothing here was tested on game frames or on RL.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
