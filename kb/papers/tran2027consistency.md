---
id: tran2027consistency
title: Learning When Temporal Consistency Should Begin in Video Object-Centric Learning
authors: [Sieu Tran, Duc Nguyen, Hao Vo, Khoa Vo, Ngan Le]
year: 2027
venue: ICLR 2027
url: https://arxiv.org/abs/2612.35706
arxiv: 2612.35706
doi:
pdf_sha256: a9b46878fd042dcc543ece83117be4315f6d2e1fa343dd25bded8c36b5b416f2
tags: [object-centric, slot-attention, video, temporal-consistency, contrastive-learning, object-discovery]
area: object-centric
area2:
status: read
read: 2026-12-27
---

# Learning When Temporal Consistency Should Begin in Video Object-Centric Learning

## TL;DR

Slot-slot contrastive consistency helps slots keep old objects but hurts picking up new ones.
SlotCommit starts each slot's consistency loss one transition after the slot first becomes
active, which raises acquisition of new objects by idle slots on MOVi-C from 27.5% to 50.9%.

## Problem

Video object-centric models carry slots from frame to frame and often add slot-slot contrastive
loss (SSC), which asks each slot to match its previous state (p. 1). A new object needs some
slot to change, and SSC opposes that change even when an idle slot is free (Sec. 3.2, p. 3).

## Method

### Setup

- Video in, one set of slots per frame; reconstructs frozen DINOv2 features (Sec. 4.1, p. 4).
  No object or entry labels in training (Sec. 4.3, p. 6).
- "Entrant": an object first visible at frame t_e; "resident": one visible before (Sec. 3.1,
  p. 3). A slot is idle when its decoder area and mean attention are both below 2% at t_e − 1
  (Sec. 3.1, p. 3).

### Architecture and sizes

- SlotContrast pipeline: DINOv2, trainable projection, learned initial slots, one-block
  four-head transformer predictor, corrector with 3 iterations on the first frame and 2 after,
  three-hidden-layer MLP decoder of width 1024 (App. A.1, p. 14).
- Slot dim / slots / resolution / backbone: MOVi-C 64/11/336/ViT-S14, MOVi-E 128/15/336/ViT-B14,
  YouTube-VIS 2021 64/7/518/ViT-B14 (Table 7, p. 14).
- Activity gate: a shared head (hidden width 64, bias 2.0) on each slot's assigned evidence
  and support gives a binary z through a straight-through binary Concrete; z multiplies the
  slot's decoder contribution without renormalising, never its recurrent update (Eq. 5,
  Sec. 4.2, App. A.2, pp. 5, 14–15). Tokens are assigned to one slot by hard Gumbel-softmax
  (App. A.2, p. 14).

### Objective

- Reconstruction MSE plus λ_SSC × gated SSC, λ_SSC = 0.5, temperature 0.1 (Eq. 6, Table 7,
  pp. 6, 14).
- Commitment c_t = max(c_{t−1}, z_t); a slot's SSC term at t counts only if c_{t−1} = 1, so
  the transition into first activation is exempt and the loss starts on the next one (Eq. 3,
  Eq. 4, Sec. 4.1, p. 5). Uncommitted slots stay in the contrastive denominator and the
  normaliser is unchanged (p. 5).
- The first enabled SSC term backpropagates through c into the activation decision (Eq. 7,
  Eq. 8, p. 6).

### Training and compute

- Batch 64, Adam, 2,500 warm-up steps, cosine decay to 4×10^-7, peak 4×10^-4 (8×10^-4 on
  YouTube-VIS), gradient clip 0.05; 100k steps (300k on MOVi-E) (Table 7, p. 14).
- Three seeds (42–44), final checkpoint (App. A.4, p. 16). Inference 3.54 ms per frame on an
  RTX A6000; training on MOVi-C about 5.8% longer than SlotContrast (p. 10).

### Design choices

- Onset after the first activation, not including it (C9); gradient through commitment (C10);
  a later onset rather than a smaller λ (C8) or more idle slots (C11).

## Assumptions

- A1: Recurrent slot model with a fixed slot budget and frozen visual features (p. 10).
- A2: Temporal consistency is the slot-slot contrastive loss beside feature reconstruction
  (Sec. 4.1, p. 4).
- A3: A learned binary activity gate decides which slots the decoder uses; commitment is defined
  by it (Sec. 4.2, p. 5).
- A4: Measured on MOVi-C, synthetic videos with annotated objects entering the scene (Sec. 3.1,
  p. 3).
- A5: The paper's entry, idle and acquisition definitions (Sec. 3.1, p. 3, p. 6, App. B, p. 16).

## Claims

- C1: In SlotContrast, raising λ_SSC from 0 to 1 lowers entrant IoU at t_e + 3 from 31.6 to
  27.2; entry-local resident IoU rises from 29.1 to 33.5 at 0.5 and is 33.1 at 1 (three seeds)
  [A1, A2, A4, A5] (Fig. 1a, Table 10, pp. 3–4, p. 18).
- C2: Idle slots stay present across that sweep (1.54, 1.63, 1.80 per entry), while the slot
  that best represents the entrant drifts less from its previous state (cosine drift 0.062,
  0.038, 0.027) [A1, A2, A4, A5] (Table 10, p. 18).
- C3: Starting SSC after first activation raises idle-slot acquisition of entrants from 27.5% to
  50.9% on the same gated architecture, while total acquisition rises from 52.7% to 58.2%
  [A1, A2, A3, A4, A5] (Fig. 3a, Table 1, pp. 6–8).
- C4: On the same comparison entrant IoU rises 27.8 to 31.4, full-video resident IoU 40.6 to
  41.8 and FG-ARI 74.0 to 79.9 [A1, A2, A3, A4, A5] (Table 1, p. 8).
- C5: The share of resident-entrant pairs held at once on separate slots rises from 25.5% to
  33.2% at IoU > 0.3 and from 6.1% to 11.2% at IoU > 0.5 [A1, A2, A3, A4, A5] (Fig. 3b, Table 11,
  p. 7, p. 19).
- C6: 94.7% of idle-slot acquisitions under learned onset use slots never active before entry,
  and there are 1.85 first activations per entry from t_e to t_e + 3 against 1.12 under a
  permutation control [A1, A2, A3, A4, A5] (App. C.1, App. C.2, Fig. 4, p. 18).
- C7: The idle-slot acquisition gain is positive under all twelve tested idle, IoU and hold
  definitions, from 8.9 to 31.7 points [A1, A2, A3, A4, A5] (Table 9, p. 17).
- C8: Weakening SSC does not reproduce the later onset: λ_SSC of 0, 0.25 and 0.5 give idle-slot
  acquisition 20.4, 28.1 and 27.5 against 50.9; with no SSC entrant IoU is higher (33.2 against
  31.4) and resident IoU lower (37.5 against 41.8) [A1, A2, A3, A4, A5] (Table 2, p. 8).
- C9: Starting SSC on the transition into first activation instead of after it cuts idle-slot
  acquisition from 50.9 to 24.7 and entrant IoU from 31.4 to 21.7 [A1, A2, A3, A4, A5]
  (Table 2, p. 8).
- C10: Keeping the later onset but detaching commitment from the gate's gradient gives idle-slot
  acquisition 28.9 against 50.9, resident IoU 41.2 against 41.8 and entrant IoU 28.6 against
  31.4 [A1, A2, A3, A4, A5] (Table 2, p. 8).
- C11: More idle capacity alone does not give the gain: an activity-sparsity penalty (100k extra
  steps) gives 5.18 idle slots and 19.6% idle-slot acquisition, and adding fresh queries at
  evaluation gives 29.3% (31.8% counting them), against 50.9% [A1, A2, A3, A4, A5]
  (Table 3, p. 9, App. D.4, App. D.5, pp. 19–20).
- C12: With only the onset rule changed, idle-slot acquisition rises from 16.4 to 20.5 on MOVi-E and
  from 5.2 to 17.4 on YouTube-VIS, entrant IoU from 11.0 to 12.8 and 27.1 to 29.7, and resident IoU
  does not fall (YouTube-VIS annotates only some salient objects) [A1, A2, A3, A5] (Table 5, p. 10).
- C13: The full model beats SlotContrast in FG-ARI and mBO on all three sets (FG-ARI 79.9 against
  69.3 on MOVi-C, 85.2 against 82.9 on MOVi-E, 43.9 against 38.0 on YouTube-VIS) [A1, A2, A3]
  (Table 4, p. 9).
- C14: Against released SlotContrast, SRL and SlotCurri checkpoints on MOVi-C entries it has the
  highest idle-slot acquisition (50.9 against at most 35.4), entrant IoU, joint score, HOTA and
  IDF1, and ties SRL on resident IoU [A1, A2, A3, A4, A5] (Table 6, p. 10).
- C15: Learned onset adds no inference cost over the matched gated SSC baseline (3.54 against 3.53
  ms per frame; not a comparison with SlotContrast, and the gate's own cost isn't given) [A1, A3]
  (p. 10).

## Implementation notes

- The gate head's inputs are the support and evidence vector from the last corrector iteration
  only; the gate samples noise in training and none at evaluation (source: App. A.2,
  pp. 14–15).
- The SSC summand is written where(c_{t−1} > 0.5, loss, 0) × c_{t−1}, commitment accumulated in
  float32 (source: Eq. 13, App. A.3, pp. 15–16).
- MOVi-C entry set: 322 entrants, 281 windows with a resident, 653 full-video residents, 250
  validation videos (source: Table 8, p. 16).
- Project page: https://uark-aicv.github.io/slotcommit/ (source: p. 1; code not read).

## Limitations / open questions

- Stated scope: fixed slot budgets and frozen features; adaptive slot sets and other techniques
  are open (p. 10).
- The example in Fig. 1b of the consistency costs is one constructed case from ground-truth
  pooled features (p. 4).
- The λ-matched control (weight 0.27, 26.09% idle-slot acquisition) is a single checkpoint
  (App. D.1, p. 19, App. A.4, p. 16).
- Full-model mBO is not the best in Table 4 on any set: VideoSAUR or SSync are higher; on
  YouTube-VIS SlotCurri's FG-ARI is also higher (44.8 against 43.9) (p. 9).
- Open question (reader): part of C13 is not the onset: the matched SSC baseline with the same
  gate already reaches FG-ARI 74.0 on MOVi-C against SlotContrast's 69.3 (Table 1, Table 4).
- Open question (reader): how long an already committed slot takes to move to another object is
  not studied; commitment never switches off.

## Related

- uses [[locatello2020slot]]: the iterative slot attention corrector inside the recurrent
  pipeline (p. 14).
- uses [[kipf2022conditional]]: recurrent propagation of slots across frames (p. 2).
- uses [[fan2024adaptive]]: its AdaSlot-style activity penalty is the sparsity control of C11;
  here activity also sets when consistency starts (p. 2, App. D.4).
- related [[zadaianchuk2023videosaur]]: the VideoSAUR row of Table 4 repeats its MOVi-C and
  MOVi-E numbers (64.8/38.9, 73.9/35.6); its YouTube-VIS 2021 entry (28.9/26.3) is that
  note's full-video figure (C16), not the 39.5/29.1 of its C1.
- related [[seitzer2023bridging]]: reconstructing frozen DINO features, the base objective here.
- related [[aydemir2023self]]: handles slot allocation by merging similar slots instead (p. 2).
- related [[jiang2020scalor]]: separates discovering new objects from propagating old ones
  (p. 2).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
