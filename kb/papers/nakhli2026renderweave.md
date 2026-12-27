---
id: nakhli2026renderweave
title: "RenderWeave: Toward Texture-Free Games through Object-Centric Neural Rendering"
authors: [Ramin Nakhli, Antoine Mercier, Mahesh Reddy, Ruan Erasmus, Fatih Porikli, Guillaume Berger]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2612.35623
arxiv: 2612.35623
doi:
pdf_sha256: f32ebfe7fcfacfcd1544ad635a4bff02c9f5b340c271a16827815f397df141e6
tags: [neural-rendering, generative-rendering, video-diffusion, reference-conditioning, game-engine]
area: graphics
area2:
status: read
read: 2026-12-27
---

# RenderWeave: Toward Texture-Free Games through Object-Centric Neural Rendering

## TL;DR

A video diffusion model paints game frames without textures: the engine supplies depth and an
object-ID mask, and each object gets a reference picture of how it should look. It scores above 15
baselines on object fidelity, but renders offline; the main paper gives no run time.

## Problem

A game's look is stored in textures and materials that artists author per object and must revisit
to change (Sec. 1, p. 2). Editors that restyle video need already-textured frames, and earlier
generative renderers mostly control the look of the whole scene, not object by object (Sec. 1,
p. 2).

Plain example: the engine says where two characters stand (depth) and which pixels belong to which
(IDs); you hand each a picture of an outfit; the model paints the clip. Swap one picture and only
that character should change (Fig. 1, p. 1).

## Method

### Setup

- Input: depth and object-ID masks for T frames, one reference image per selected object, and a text
  prompt for lighting, weather and context; output: the RGB frames (Sec. 3.1, p. 3).
- Training data: 30k filtered DITTO video samples with depth, masks and reference crops taken from
  the source frames; object appearance is removed from the captions (Sec. 3.3, Sec. 4.1, p. 4,
  p. 5).
- Test sets: SAIL-VOS (150 clips, estimated depth) and RenderWeave Worlds, a new Unreal Engine set
  with exported depth and IDs: Character (234 clips), Scene (234), Scene-Cut (113, with camera cuts)
  (Sec. 4.1, p. 5).

### Architecture and sizes

- Built on Wan2.1-VACE-1.3B, a video diffusion transformer with a structure-control branch
  (Sec. 3.1, Sec. 4.1, p. 3, p. 5).
- Object-routed attention: a token inside object k's mask attends only to the patch features of k's
  reference (256 tokens from a frozen SigLIP2), with a learned bias from the token's position
  relative to the object's mask centre (Sec. 3.2, Eq. 1-2, Sec. 4.1, pp. 3-5).
- Object canvas: each reference resized into the object's bounding box on a black image, VAE-encoded
  and fed to the control branch with depth (Sec. 3.2, p. 4).
- Trained parts: routed attention, feature projector, control branch and rank-512 LoRA on the
  backbone; the rest is frozen (Sec. 4.1, p. 5).

### Objective

In plain words, training rewards two things: each object looks like the picture assigned to it, and
not like a wrong or missing one, and the pictures change nothing outside their own objects. The
names below are the paper's loss terms.

- Flow matching (the video model's basic loss, learning to turn noise into the video), plus a term on each object's region, a feature-alignment regulariser (VideoREPA),
  two ranking losses (the assigned reference must reconstruct better than a wrong or a removed one)
  and a background term against reference-driven change elsewhere (Sec. 3.3, Eq. 3-8, pp. 4-5).
- Loss weights: not stated in the paper read (deferred to a supplement) (p. 5).

### Training and compute

- Two stages: 9-frame 640×480 clips, then 41-frame 1280×720 (Sec. 4.1, p. 5). Steps, hardware and
  time are not stated (deferred to a supplement).

### Design choices

- Spatial reference features rather than one pooled vector, with routing and positional bias (C5).
- SigLIP2 reference features (C6); the canvas beside routed attention (C7).
- Reference-consistency losses (C8) and captions stripped of appearance (C9).
- Fine-tuning the control branch and backbone LoRA, not only the new attention (C10).

## Assumptions

- A1: Per-frame depth and per-object ID masks are available for every frame (Sec. 3.1, p. 3).
- A2: Each conditioned object has an assigned reference image of its look (Sec. 3.1, p. 3).
- A3: Offline generation with several denoising steps per clip is acceptable (Sec. 5, p. 8).
- A4: Quality is what the metrics measure: a Qwen3.8-27B judge for object fidelity, VBench for
  quality and prompt following, estimated depth for structure, combined as a geometric mean;
  the authors report the judge's object scores agreeing with 93.4% of human judgments
  (Sec. 4.3, p. 6).
- A5: References match the training kind: crops of the target clip in training, and on SAIL-VOS
  such crops neutralised for shading and pose by Qwen-Edit (Sec. 3.3, Sec. 4.1, p. 4, p. 5).
- A6: Baselines are video editors adapted to the task: those needing RGB input get a source video
  made by a Qwen-Image keyframe and depth-conditioned VACE, and single-object editors run one object
  per pass (Sec. 4.2, pp. 5-6).

## Claims

- C1: RenderWeave has the highest mean composite over the four settings (44.0 against 38.4 for the
  next, Qwen-Image + VACE, among 15 baselines) and the best composite and object fidelity in each:
  object fidelity 49.3 vs at most 28.2 (SAIL-VOS), 53.7 vs 36.0 (Character), 40.6 vs 30.8 (Scene),
  52.1 vs 33.1 (Scene-Cut) [A1, A2, A4, A5, A6] (Table 1, Sec. 4.4, p. 6).
- C2: It is not best everywhere: on visual quality it trails the best baseline on all three
  RenderWeave Worlds settings (59.1 vs 61.1, 57.9 vs 60.5, 57.8 vs 59.7), and on prompt following in
  all four settings (21.7 vs 22.9, 14.2 vs 14.7, 13.6 vs 15.1, 14.6 vs 16.0); its depth score is the
  best in all four [A1, A2, A4, A5, A6] (Table 1, p. 6).
- C3: In a blinded pairwise user study against the five strongest baselines it gets more wins than
  losses on all five criteria; on reference adherence it wins 57.6% and loses 24.2% against
  Qwen-Image + VACE, and wins 95-100% against the other four [A1, A2, A5, A6]
  (Sec. 4.4, Fig. 4, p. 5, p. 6).
- C4: Trained on estimated depth and masks, it keeps the best composite on engine-exported buffers:
  43.5 Character, 39.9 Scene, 41.9 Scene-Cut [A1, A2, A4, A6] (Sec. 4.4, Table 1, p. 6, p. 7).
- C5: Object fidelity (mean of four settings, full model 48.9) falls to 23.6 with a pooled reference,
  25.0 with every object attending to all references, 40.8 without positional binding and 33.5 with
  128 reference tokens [A1, A2, A4, A5] (Table 2, Sec. 4.5, pp. 7-8).
- C6: Reference features from a VAE, CLIP and DINOv3 give object fidelity 5.3, 39.6 and 41.7,
  against 48.9 for SigLIP2 [A1, A2, A4, A5] (Table 2, Sec. 4.5, p. 8).
- C7: Removing the canvas lowers object fidelity from 48.9 to 43.2; canvas alone, without routed
  attention, gives 14.7 [A1, A2, A4, A5] (Table 2, p. 8).
- C8: Without reference-consistency training object fidelity is 38.6; removing only the
  wrong-reference comparison gives 44.3, against 48.9 for the full model [A1, A2, A4, A5]
  (Table 2, p. 8).
- C9: Keeping appearance descriptions in the training captions lowers object fidelity to 27.5
  [A1, A2, A4, A5] (Table 2, p. 8).
- C10: Training only the routed attention gives composite 37.3 and LoRA rank 128 gives 41.5, against
  44.0 [A1, A2, A4, A5] (Table 2, Sec. 4.5, p. 8).
- C11: With references and structure fixed, changing the prompt relights the referenced objects and
  adds weather absent from the references (shown on examples, not scored) [A1, A2]
  (Sec. 4.6, Fig. 1, Fig. 7, p. 1, p. 8).
- C12: After camera cuts that swap positions, baselines often reassign looks by screen position while
  RenderWeave follows the object IDs (examples; the user study scores it 85.7-100% wins)
  [A1, A2, A6] (Sec. 4.4, Fig. 4, Fig. 5, pp. 5-7).

## Implementation notes

- Masks are downsampled to the spatiotemporal token grid to pick each token's object; tokens with
  ID 0 get no reference (source: Sec. 3.2, Eq. 7, pp. 3-4).
- Wrong references for the ranking loss are hard negatives, nearest neighbours in reference
  embedding space (source: Sec. 3.3, p. 4).
- Schedules, loss settings, augmentation, data filtering, run time and user-study design are in a
  supplement that the arXiv PDF read does not contain (source: Sec. 4.1, Sec. 5, p. 5, p. 8).

## Limitations / open questions

- Offline only; step distillation and streaming are left to future work (Sec. 5, pp. 8-9).
- The user study's win rates (C3, C12) come with no sample size in the main paper; the percentages
  fit about 12 to 41 comparisons per baseline, and about 7 for the 85.7% scene-cut figure (reader's
  inference from the fractions, Fig. 4, p. 5).
- One view per reference leaves unseen sides open; depth alone leaves fine detail ambiguous, so faces
  can look unnatural; identity preservation could improve (Sec. 5, Fig. 8, p. 8).
- Cost is unknown from the main paper: no seconds per frame, memory or denoising step count.
- Open question (reader): nothing is compared with an ordinary textured renderer, so how far this
  looks from a shipped game, and at what multiple of its cost, is not answered.

## Related

- related [[fang2026coder]]: also re-renders untextured, engine-like video with a generative video model
- related [[chi2026agentgarten]]: also renders engine geometry buffers with a video model; its C16 lists state that depth cannot show

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
