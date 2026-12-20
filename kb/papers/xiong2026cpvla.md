---
id: xiong2026cpvla
title: "CP-VLA: Coding Prior-Guided Visual Token Pruning for Efficient Vision-Language-Action Models"
authors: [Lei Xiong, Zihao Ren, Jinyu Qiu, Shi Lei, Feiyu Chen, Chaofan He, Shuyuan Zhu]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2612.22363
arxiv: 2612.22363
doi:
pdf_sha256: 73073aeee822e608371669d043cf85674bca16e00bb13a0bd147ac7e66b2e749
tags: [vla, token-pruning, video-codec, hevc, inference-efficiency, libero, preprint]
area: distillation-compression
area2:
status: read
read: 2026-12-20
---

# CP-VLA: Coding Prior-Guided Visual Token Pruning for Efficient Vision-Language-Action Models

<!-- Read from arXiv v1 (14 Dec 2026), 9 PDF pages (7 of body, 2 of references). An arXiv
preprint: no venue on arXiv, on the PDF, in Crossref or in OpenReview's API (checked 2026-12-20). -->

## TL;DR

Prunes a VLA's visual tokens before the backbone, scoring them by the HEVC video codec's
coding-unit depth plus spatial anchors, with a full-vision fallback for keyframes. On LIBERO with
OpenVLA-OFT, 25% retention gives 92.32% success (unpruned 96.12%) at 1.81x speedup. Preprint.

## Problem

Dense visual tokens dominate the cost of a VLA policy in closed-loop control. Training-free pruners
usually score tokens by model-internal signals (attention, feature similarity), which need
computation during the forward pass. The authors observe that observations pass through a video
codec anyway, whose coding-unit (CU) partition depth marks where the picture has fine structure,
a score that needs no neural computation (Sec. 1, pp. 1-2).

## Method

### Setup

- Input per step: language instruction, robot state and C camera views (two for OpenVLA-OFT on
  LIBERO, 256 visual tokens each, 512 per query). Output: the action chunk of the unchanged
  policy. Pruning happens before the language-model backbone (Sec. 3.1, p. 3, Sec. 4.1, pp. 5-6).
- Needs the HEVC CU partition depths of each camera frame, plus the frame type, from the stream
  (Sec. 3.2, p. 3).

### Architecture and sizes

- Per-token score s: mean CU depth over the valid pixels in the token's patch region, after the
  depth map and a validity mask are resized with the same geometry as the image; padded
  regions are excluded (Eq. 2, Sec. 3.3, pp. 3-4).
- Budget: total kept K = min(N_valid, max(ceil(rho N_valid), sum of per-view minimum quotas)),
  split over views by weights w_c, with minimum quota m (Eq. 3, p. 4).
- Selection per view: split the token grid into b x b blocks (b = 2), take the best-scoring token of
  each non-empty block as an anchor; keep anchors first, then fill by score; if k is below the
  anchor count keep the top-k anchors (Eq. 4-5, p. 4). Done in two stages over a candidate set of
  size min(n, max(k, ceil(eta n))) with eta in [rho, 1] (Eq. 6, p. 5).
- Kept tokens keep their original position ids in ascending order and the attention mask follows;
  the other modalities keep their original layout (Eq. 7, Eq. 10-11, p. 5).
- Fallback: all tokens are kept for intra-coded frames or keyframes, and when a coding prior is
  missing, stale or inconsistent with the RGB frame (Eq. 8-9, Sec. 3.5, p. 5).
- Nominal retention ratios 50%, 25%, 12.5% correspond to 256, 128, 64 tokens per query (128, 64, 32
  per view) (Sec. 4.1, p. 6, Fig. 2, p. 4).

### Objective

- none (training-free; the policy's parameters are untouched, Sec. 3.1, p. 3).

### Training and compute

- No training. Evaluation: OpenVLA-OFT on the four LIBERO suites (Spatial, Object, Goal, Long);
  inference latency measured as model latency, 135.9 ms for the unpruned baseline (Sec. 4.1, pp. 5-6,
  Sec. 4.3, p. 6). Hardware, rollouts per task and seeds are not stated.

### Design choices

- Depth ranking alone would cluster tokens in fine-detail regions, so spatial anchors are added to
  guarantee coverage across the view; the paper offers this as the reason and shows it in a
  qualitative figure, with no ablation (Sec. 1, p. 2, Sec. 4.4, p. 7, Fig. 3, p. 5).
- Pruning before the backbone rather than inside it: the sequence is shorter in every layer
  (Fig. 2, p. 4).

## Assumptions

- A1: The policy is OpenVLA-OFT with two camera views of 256 tokens each, evaluated on the four LIBERO
  suites in simulation (Sec. 4.1, pp. 5-6).
- A2: An HEVC stream, with its CU depths and frame types, exists for each camera view at inference
  time and matches the RGB frame the vision encoder sees (Sec. 3.2, p. 3, Sec. 3.5, p. 5).
- A3: The comparison budgets are nominal retention ratios of 50%, 25% and 12.5% of 512 tokens, applied
  to pruned queries only; queries that fall back keep the full sequence, and the fraction of queries
  that fall back is not reported, though the averages in C1 and C3 depend on it (Sec. 4.1, p. 6,
  Eq. 9, p. 5).
- A4: The baselines are FastV, DivPrune, ADP (VLA-ADP) and random selection; the unpruned policy is
  the reference for success and latency (Sec. 4.1, p. 5).
- A5: How the HEVC streams for the simulated LIBERO frames were produced (encoder, quantisation,
  group of pictures) is not stated (reader's inference, Sec. 4.1, pp. 5-6).

## Claims

- C1: At nominal retention 50%, 25% and 12.5% (256, 128, 64 tokens) CP-VLA gets 96.50%, 92.32% and
  87.68% LIBERO success against 96.12% for the unpruned 512-token policy [A1, A2, A3] (Sec. 4.2,
  p. 6, Fig. 4, p. 6).
- C2: CP-VLA beats FastV at the 128- and 64-token budgets: 92.32% against 86.90% (+5.42 points) and
  87.68% against 81.58% (+6.10 points). Random selection is level with it at 128 tokens (about 92%,
  read from Fig. 4) and clearly behind only at 64 (about 65%, read from the figure) [A1, A2, A3, A4]
  (Sec. 4.2, Fig. 4, p. 6).
- C3: Model latency against the 135.9 ms unpruned baseline gives speedups of 1.44x, 1.81x and 1.84x at
  50%, 25% and 12.5% nominal retention; the paper says its latency is lower than that of FastV,
  DivPrune, VLA-ADP and random selection at all three ratios (read from Fig. 5, DivPrune is within
  about 1 ms of it at 12.5%) [A1, A2, A3, A4] (Sec. 4.3, Fig. 5, p. 6).
- C4: Going from 25% to 12.5% retention adds little speed (1.81x to 1.84x) while success falls from
  92.32% to 87.68%, so the paper treats 25% as the better operating point [A1, A2, A3] (Sec. 4.3,
  Fig. 4, Fig. 5, p. 7).
- C5: At 25% retention (128 tokens), CP-VLA keeps above 95% success on the Spatial, Object and Goal
  suites, close to the unpruned policy, and gets 80.0% on Long, slightly above VLA-ADP and well above
  DivPrune; in Fig. 7 (read from the bars) FastV (about 92%) and random selection (about 81%) are at
  or above it on Long. The paper reports the gap to FastV and DivPrune as largest on Object, where
  both drop substantially [A1, A2, A3, A4] (Sec. 4.5, Fig. 7, p. 7).

## Implementation notes

- Block size b = 2 for anchors; candidate ratio eta in [rho, 1] and minimum per-view quota m are
  named but their values are not given (source: Sec. 3.4, pp. 4-5).
- The camera weights w_c, tie-breaking by ascending token index, and nearest-neighbour resizing of
  the depth map and mask are specified; w_c's values are not (source: Sec. 3.3-3.4, pp. 3-5).
- Not stated in the paper: the HEVC encoder settings and how the streams are made for simulation,
  the fraction of queries that hit the fallback, the evaluation hardware, rollouts per task, seeds
  (source: assumption).
- Success at 25% (Fig. 7) is read from bars; only the Long value (80.0%) is printed (source: Fig. 7,
  p. 7).

## Limitations / open questions

- The paper states no limitations. Reader's notes: there are no ablation tables (depth ranking
  against anchors only or random, the choice of b, eta, the fallback), so the roles of the two
  selection criteria are shown only qualitatively (Sec. 4.4, p. 7).
- Reader's note: the evidence for the codec prior over simple baselines is thin at the recommended
  25% operating point: random selection matches it on average (C2) and FastV and random are at or
  above it on Long (C5), values read from Figs. 4 and 7; the gain over random shows clearly only at
  12.5% retention.
- Reader's note: the real-world SO-101 experiment (Fig. 6, p. 7) shows token selection at 50% on a
  red-cube task and reports no success rates or latency.
- Reader's note: the unpruned baseline is 96.12% here and 96.6% in HorizonPrune's table on the same
  model, and baseline latency 135.9 ms against about 110 ms there; the numbers are not comparable
  across the two papers ([[li2026horizon#C3]], [[li2026horizon#C7]]).
- Reader's question: when the policy's own camera frames are not in a codec stream (a simulator or a
  raw sensor), the prior must be produced by encoding the frames, which costs time that Fig. 5 may
  or may not include; the paper doesn't say.
- Reader's question: no comparison with the action-aware VLA pruners it cites (SpecPrune-VLA and
  others), only with FastV, DivPrune, ADP and random (Sec. 4.1, p. 5).

## Related

- related [[li2026horizon]]: another training-free visual-token pruner for OpenVLA-OFT on LIBERO,
  scoring tokens from model attention to future action steps instead of codec depth; baselines and
  latencies differ, so numbers are not comparable.
- related [[bolya2023merging]]: token reduction by merging in ViTs; here tokens are dropped, not merged,
  and kept with their original position ids.
- related (our setting, untested): an input-side token budget set from a signal that is free at
  the sensor, here HEVC depth, with a full-input fallback, is one scheme to try for a transformer
  policy over game frames. Rendered game frames carry no codec stream, so the prior would have to be
  computed by an encoder pass; C1 and C5 are on LIBERO manipulation and untested on games, and the gain over random selection
  shows only at 12.5% retention (C2).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
