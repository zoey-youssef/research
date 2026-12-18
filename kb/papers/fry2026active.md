---
id: fry2026active
title: Active Vision Transformers
authors: [Nicholas Fry, Shinjeong Kim, Maciej Lewandowski, Marwan Taher, Piotr Dudek, Paul H. J. Kelly, Andrew J. Davison]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2611.39952
arxiv: 2611.39952
doi:
pdf_sha256: 92b536ef657ab8d95696b61be6e26603780540a42bd71540a87be61cc73c4c48
tags: [foveation, active-vision, vision-transformer, spatial-memory, feature-distillation, efficient-inference]
area: representation-learning
area2: distillation-compression
status: read
read: 2026-12-17
---

# Active Vision Transformers

## TL;DR

Turns a pretrained ViT into an active one: it encodes a few foveated tokens around chosen
fixations and writes them into a persistent feature "canvas", distilled to match the full ViT.
Keeps much of the teacher's dense-task performance at a fraction of its cost, on edge devices.

## Problem

ViT attention grows with the square of the token count and is costly on embedded hardware, yet the
whole image is processed even where the task needs little detail. Most earlier dynamic
tokenisation methods serve one predefined task (Sec. 1, p. 2), and the closest, CanViT, trains
its backbone from scratch on still images (Sec. 2, p. 3).

## Method

### Setup

- Input: a frame or video plus fixation points from an external policy. Output: a dense feature
  grid matching the teacher's, one feature per 16×16 patch (Sec. 3.1, Sec. 3.4, p. 3, p. 4).
- Data: SA-V, half stills and half 6 fps clips (Sec. 3.6, App. A.1, p. 5, p. 13).

### Architecture and sizes

- Foveation (from Segment This Thing): a field of side 1,280 px, 172 boxes with sides
  16/32/64/96/128 px (16, 12, 32, 48, 64 of each), each averaged down to 16×16; boxes outside
  the frame are dropped (Sec. 3.2, Table 2, p. 4, p. 16). A 720 px frame keeps 97 tokens on
  average (43 to 121) against 2,025 patches for DINOv3 (Sec. 3.2, p. 4).
- Zoom z divides box sides by z. Several fixations share one tiling with sides 128, 64, 32, 16
  px (no 96) (Sec. 3.2, App. B.3, p. 4, p. 15).
- Encoder: the teacher's ViT, fine-tuned, architecture unchanged (Sec. 3.3, p. 4).
- Canvas: 45×45 cells of width 768 at 720 px (32×32 at 512 px) for DINOv3 ViT-B/16; each
  glimpse does read (cross-attention), two self-attention layers, write (cross-attention),
  then RMS rescaling of the cells; SR-RoPE positions (Sec. 3.4, Sec. 3.5, p. 4, p. 5).
- Token positions are box centres relative to the fixation, via RoPE (Sec. 3.5, p. 5).

### Objective

- Mean squared error between the canvas read-out (one LayerNorm) and the teacher's features of
  the full-resolution frame, standardised per position and channel, after every glimpse
  (Sec. 3.6, Eq. 1, p. 5).
- For classification only: an added loss on the teacher's CLS token, equal weight (App. B.2,
  p. 14).

### Training and compute

- AdamW (0.9, 0.95), weight decay 0.05, learning rate 5e-4 (canvas) and 2e-5 (encoder), 500
  warm-up steps, cosine to a tenth, gradient clip 1 (Sec. 3.6, p. 6).
- Final models: 100,000 steps of 32 sequences, one GH200 each, about 22 h; 3.2 million
  sequences and about 22 million glimpses (Sec. 3.6, App. A.1, p. 6, p. 13).
- Sequences: up to 8 glimpses (stills) or 4 frames (clips) without gradient, then 8 trained
  glimpses on a still or 6 trained frames of one glimpse on a clip; 15% of sequences get the
  canvas damaged (noise, cell reset or shift) (Sec. 3.6, App. D.3, p. 5, p. 18).
- Small runs: 20,000 steps of 8 sequences (Sec. 3.6, p. 6).

### Design choices

- Initialise from the teacher's weights rather than train the backbone from scratch: shorter
  training (C8).
- Uniform random fixations (U-IID) in training, so any policy can be used at test time (C9).
- RoPE instead of STT's learned slot embedding: zoom and multi-fixation (C10, C11).
- Rescaling the canvas after each write, damage in training, the self-attention block and RoPE
  scale 8 are each ablated (C13).
- Supervise the canvas after every glimpse, so it can be read at any time; not ablated (Sec. 3.6,
  p. 5).

## Assumptions

- A1: A pretrained ViT teacher exists and the wanted output is its dense features; the student
  inherits its weights (Sec. 3.1, p. 3).
- A2: Where to look is given by an external policy, prompt or tracker; the model doesn't learn
  it (Sec. 3.2, Sec. 5, p. 4, p. 8).
- A3: The task needs fine detail only around a few points of interest; coarse periphery is
  enough elsewhere (Sec. 5, p. 8).
- A4: The scene changes slowly enough that features carried from earlier frames are still
  valid (reader's inference, App. C.2, p. 17).
- A5: Cost is dominated by the number of tokens, on hardware with limited parallelism, for
  the large speed-ups (App. C.1, p. 17).
- A6: Test fixations come from an object prior (detector boxes) for the headline video and
  multi-task numbers (Table 9, p. 21, App. B.1, p. 13).

## Claims

- C1: A single fixation at roughly a tenth of the teacher's FLOPs retains 70% to 90% of the
  teacher's performance across DAVIS, YouTube-VOS, MOSE, ADE20K and NYUv2, and over 90% with
  16 [A1, A3, A6] (Sec. 4.1, Fig. 6, p. 7).
- C2: With the memory reset every frame and DINOv3-B as teacher, aViT-B (fine-tuned 10k more
  steps on tiled fixations, Obj-Tile policy) beats the three CanViT-B variants (EG-C2F policy)
  at 1 glimpse on all 7 benchmarks (e.g. DAVIS J&F 52.4 vs at most 49.2, NYUv2 RMSE
  0.437 vs at least 0.469); over 1, 4 and 16 glimpses it is best in 17 of 21 columns, a CanViT
  variant winning YouTube-VOS at 16, ADE20K at 4 and 16 and SPair-71k at 16
  [A1, A3, A6] (Table 9, App. E, p. 19, p. 21).
- C3: Carried across frames, CanViT-B collapses (DAVIS J&F about 18 to 21 at 1 to 16 glimpses)
  while aViT-B gets 41 to 62 [A1, A4] (Table 8, p. 20).
- C4: Runtime per glimpse plus memory on iPhone 13 (A15, fp16): aViT-B 10.9 ms vs 93.8 ms for
  DINOv3-B, aViT-L 26.7 ms vs 325.1 ms for the VGGT-Ω encoder; on a Ryzen 9950X 39.2 vs 283.7
  and 110.5 vs 945.3; on a Tegra X1 166.0 vs 1629.1 and 474.5 vs 5055.5
  [A1, A3, A5] (Table 5, p. 18).
- C5: On an RTX 5090 the gain is smaller: 3.41 vs 9.18 ms (B), 5.87 vs 22.48 ms (L)
  [A1, A3] (Table 5, p. 18).
- C6: With aViT-L replacing VGGT-Ω's encoder, 8 sequential glimpses reach AUC@30° 80.9 vs 92.0
  and AbsRel 0.027 vs 0.008 on ETH3D, 77.2 vs 83.6 and 0.038 vs 0.026 on 7-Scenes; 1 glimpse
  reaches AUC@30° 65.3 and 68.4 [A1, A2] (Table 1, p. 15).
- C7: On ImageNet-1k at 21 glimpses aViT-B (20k steps, CLS loss, Obj policy) gets 81.2% top-1
  vs 81.1% for released CanViT-B (teacher 84.9%), and 78.0% vs 76.8% after one glimpse
  [A1, A6] (App. B.2, Fig. 11, p. 14, p. 15).
- C8: An aViT trains in about 22 h on one GH200 on 22 million glimpses, against a reported
  166 h on one H100 and a billion glimpses for CanViT-B [A1] (App. A.1, p. 13).
- C9: Trained on uniform random fixations only, aViT depends less on the test policy than
  CanViT-B: after one glimpse DAVIS J&F spans 41.2 to 50.8 and ADE20K mIoU 38.7 to 42.9 across
  policies, against 16.6 to 49.2 and 12.0 to 39.9 [A1] (App. B.1, p. 14).
- C10: Trained without zoom, RoPE leads STT's learned position embedding at 2× zoom-in by 6.0
  DAVIS J&F and 7.0 ADE20K mIoU; at native and 2× zoom-out they are within 1.3 points
  [A1] (Sec. 4.1, Fig. 5, p. 7).
- C11: Untrained on multiple fixations, STT-B loses up to 10 mIoU when their tokens are combined
  (60.5 to 50.4) while aViT gains slightly (61.1 to at most 62.6), with fixations taken from
  ground-truth masks on 5,507 NYUv2 objects at 512 px [A1, A2] (Sec. 4.3, Fig. 14, p. 7, p. 16).
- C12: After 15,000 more steps on 1 to 4 fixations, a tiling of 4 fixations (234 tokens, IoU
  0.676) slightly beats 4 sequential glimpses (410 tokens, 0.672) at 720 px; before it, the
  sequence wins (0.671 vs 0.661) [A1, A2] (App. B.3, Table 4, p. 16, p. 17).
- C13: On DAVIS (20k-step models, mean J&F over 1 to 16 glimpses, baseline 44.2): no canvas
  rescaling gives 27.4, no self-attention block 36.7, no training damage 43.4, RoPE scale 1
  41.9; scales 4 and 16 match 8 (44.2); differences below 0.7 at one glimpse count are seed
  noise [A1] (App. D, Table 7, p. 18, p. 20).
- C14: The carried canvas lags fast-moving objects by 1 to 3 frames; on DAVIS J, carrying all
  of it gives 48.4 vs 48.5 reset (1 glimpse) and 54.5 vs 55.2 (4), while carrying only static
  cells gives 50.8 and 55.6 [A4] (App. C.2, Fig. 15, p. 17, p. 19).
- C15: In ScanNet segments with slow camera motion, carrying the canvas gives lower object
  depth RMSE than resetting it (which matches DINOv3-S) [A2, A4] (App. C.2, Fig. 16, pp. 17-18,
  p. 20).

## Implementation notes

- Box sides to distance from the fixation: 16 px within 32 px, 32 to 64, 64 to 192, 96 to 384,
  128 to 640 (source: Table 2, p. 16).
- RoPE coordinates are multiplied by 8 before rotation (source: App. D.1, p. 18).
- Object policies use a YOLO11 tracker; Obj samples a fixation from a normal centred on an
  object, and Obj-Tile/Obj-Overlap combine several in one pass (source: Sec. 4, p. 6).
- The project page is https://www.shinjeongkim.com/avit/ (not read); whether code is released
  isn't stated in the paper (source: Abstract).

## Limitations / open questions

- The canvas lags moving objects; the authors leave motion compensation and learned gating to
  future work (App. C.2, p. 17).
- The paper doesn't learn a gaze policy (Sec. 3.2, p. 4).
- Table 9 compares aViT with a tracker-driven tiling policy against CanViT with an entropy
  policy (Table 9, p. 21), so the margin mixes model and policy (reader's observation); the
  abstract's "outperform" doesn't hold in every column (C2).
- Internal inconsistencies (reader's observations):
  - p. 4 gives 17.8 GFLOPs for a 720 px glimpse and 28× under DINOv3; Table 3 (p. 17) gives 19.0
    and 26×, and App. A.3 (p. 13) gives 17.8 for a 512 px glimpse.
  - Sec. 4.4 (p. 8) gives 14.4 and 29.4 ms for 2 and 4 tiled glimpses on iPhone; Table 6 (p. 19)
    has 14.0 and 20.5 for Obj-Tile.
  - Fig. 1 (p. 1) says 37 fps with two glimpses; 37 fps matches Table 5's single glimpse (26.7
    ms), and Table 6's two-fixation times are 32.2 and 34.1 ms.
  - App. C.1 (p. 17) gives 7–10× on edge devices and 2.5–3.5× on desktop GPUs; the ViT-L
    ratios in Table 5 (12.2×, 10.7×, 3.8×) fall outside.
  - Small runs are on an RTX 6000 Ada (Sec. 3.6, p. 6) or an RTX 5090 (App. A.1, p. 13).
  - Fig. 11 (p. 15) shows CanViT-B with released weights plus 20k steps at 81.4% top-1, above
    the 81.2% the text calls a match (C7).
  - The Obj policy's fixation standard deviation is half the box size (Sec. 4, p. 6) or a
    quarter of the box's width and height (App. B.1, p. 14).
  - C9's figures are the text's (p. 14). Table 8 (p. 20) has 38.3 (F2C) below the 38.7 floor,
    its 50.8 DAVIS top is the fine-tuned Obj-Tile model although C9 speaks of training on
    uniform fixations only, and CanViT-B's 16.6 appears in neither Table 8 nor Table 9.
- Open question: how does it do on game frames with many small fast objects, where coarse
  periphery and a lagging canvas both work against the player?

## Related

- uses [[oquab2024dinov2]]: DINOv2-B is one of the teachers it converts (App. A.1, p. 13).
- related [[choudhury2024runlength]]: also cuts a video ViT's cost by feeding it fewer tokens, by
  dropping repeated patches instead of foveating.
- related [[bolya2023merging]]: ToMe, which the paper contrasts itself with, merges tokens
  inside the network only after the whole image has been read (Sec. 2, p. 2, p. 3).
- related (our setting): ours, untested on games. A cheap foveated encoder for agents acting from
  pixels would need a pretrained ViT teacher (A1) and something else to choose where to look,
  since gaze is never learned here (A2). The canvas lagging fast objects by 1 to 3 frames (C14)
  is a warning for shoot-'em-ups; a ViT-B glimpse costs 3.41 ms on an RTX 5090 (C5).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
