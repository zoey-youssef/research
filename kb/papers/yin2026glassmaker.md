---
id: yin2026glassmaker
title: "Glassmaker: Reconstructing Complex Transparent Objects From Images"
authors: [Yue Yin, Dylan Campbell]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2612.39476
arxiv: 2612.39476
doi:
pdf_sha256: ab462fa68a2f7662d0581a0ac0b29c1b8f32400209e8f464170c2d362f346964
tags: [inverse-rendering, refraction, transparent-objects, differentiable-rendering, vlm-agent, 3d-reconstruction]
area: graphics
area2:
status: read
read: 2026-12-27
---

# Glassmaker: Reconstructing Complex Transparent Objects From Images

## TL;DR

Rebuilds glass objects, insides included, from photos: an AI guesses the parts, software fits them.
On synthetic scenes shape error is 5.7× below the next method; on real photos a rival (Zip-NeRF)
still has higher pixel accuracy (PSNR). About 2.25 to 3.5 hours per scene on one GPU.

## Problem

Light bends inside glass and liquids, so methods that assume straight rays fail; refraction-aware
ones need controlled capture, a single shell, one material or a distant background, and their
gradient fitting gets stuck when the starting shape is off (Sec. 1, Sec. 2, p. 2).

Plain example: photos of a glass of water. The agent proposes "a glass wall, a base, water up to
about 56 mm, glass index 1.5, water 1.33"; a search tunes those numbers until the background seen
through the glass lines up; then each surface point is nudged (Fig. 1, p. 1).

## Method

### In plain words

First an AI model looks at the photos and writes a program that builds a rough 3D model with a few
adjustable numbers. Then a search tries values for those numbers, and last every surface point is
nudged, each time until rendered pictures match the photos. A "signed distance network" is a small
network that says how far any point in space is from the surface and on which side. "Chamfer
distance" is the average gap between the recovered and the true surface (lower is better); "PSNR" is
how close a rendered picture is to the real photo, in decibels (higher is better); SSIM, LPIPS, ZNCC
and VIF are other picture-similarity scores.

### Setup

- Input: posed photos of a scene with a transparent object; output: an editable asset with separate
  watertight meshes for the outer surface and each inner interface, each with a material, plus the
  background (Sec. 3, p. 3).
- Evaluation: RefRef, 150 synthetic scenes (50 objects, three backgrounds; 100 train, 100 validation,
  100 test views each) and 60 real scenes (90/10/100 views) (Sec. 4.1, p. 6).

### Architecture and sizes

- Stage A: object masks (Molmo 2, SAM 3, ViTMatte), a background panorama or mesh (MILo), an outer
  surface fitted to silhouettes (visual hull then signed distance network), then a vision-language
  agent (Claude Fable 5.2) writing Blender code that builds the parts and names a few parameters
  with ranges and a fitting order (Sec. 3.1, Sec. 4.1, p. 4, p. 7, App. A, p. 12).
- Stage B: gradient-free search (BOBYQA) over those parameters, stage by stage, from two starts
  (Sec. 3.2, p. 4).
- Stage C: per-vertex refinement along normals with a differentiable mesh ray tracer handling Snell's
  law, Fresnel split, total internal reflection and Beer-Lambert absorption (Sec. 3.3, Sec. 3.4,
  pp. 5-6).

### Objective

- Stage B: colour error plus λ × optical-flow distance between each photo and the matching render,
  unreliable matches charged a fixed 30 px; λ set from their starting ratio
  (Sec. 3.2, Eq. 1-3, p. 5, App. A, p. 12).
- Stage C: foreground colour error with smoothing of the vertex updates (Sec. 3.3, p. 5).

### Training and compute

- Nothing is trained across scenes; each scene is fitted on its own. On one L40S: about 45-60 min
  for Stage A, 30-60 min for B and 60-90 min for C (Sec. 4.1, p. 7).

### Design choices

- Agent-proposed structure, global search and local refinement each matter (C3).
- Optical flow as guidance, because a colour mismatch does not say how far the background has shifted
  (Sec. 3.2, p. 4).
- Which agent model: two tried (C4).

## Assumptions

- A1: Camera poses are known (calibrated) and the background is static (Sec. 3, Sec. 5, p. 3, p. 8).
- A2: The surroundings can be rebuilt from the pixels outside the object, as a panorama or a mesh
  (Sec. 3.1, p. 4).
- A3: The object's parts and materials can be guessed by the agent from the photos and prior
  knowledge, and described by a few parameters (Sec. 3.1, Sec. 3.2, p. 4).
- A4: Surfaces are not highly uneven or rough (Sec. 4.2, Sec. 5, p. 7, p. 8).
- A5: Hours of per-object fitting and calls to a large vision-language agent are acceptable
  (Sec. 4.1, p. 7).
- A6: The images were formed by light transport like the tracer's: on the synthetic scenes, Blender
  Cycles with matching bounce limits (App. A, p. 13).

## Claims

- C1: On RefRef's synthetic scenes Glassmaker has two-way chamfer distance 0.011 against 0.063 for
  the next best, R3F (5.7× lower), distance-map error 0.10 vs 0.13, PSNR 24.27 vs 22.01 (+2.26 dB),
  SSIM 0.85 vs 0.82 and LPIPS 0.12 vs 0.18; on object-only PSNR it is level with NU-NeRF (19.75 vs
  19.72) [A1, A2, A3, A4, A5, A6] (Table 1, Sec. 4.2, p. 5, p. 7).
- C2: On the real captures it has the best SSIM (0.782), LPIPS (0.248), ZNCC (0.458), cropped LPIPS
  (0.349) and VIF (0.614), but Zip-NeRF has higher PSNR (20.64 vs 20.27), Zip-NeRF, R3F and NU-NeRF
  higher object-only PSNR (17.02, 16.29, 16.19 vs 15.58), and TNSR and TransparentGS a sharpness
  ratio nearer 1 (1.089 and 1.090 vs 0.847); the authors put the PSNR loss down to the captures'
  auto exposure and local tone mapping [A1, A2, A3, A4, A5] (Table 4, App. B, pp. 13-14).
- C3: On a subset of synthetic scenes the full pipeline gives chamfer 0.006 and PSNR 23.81; the
  agent's build alone 0.009 and 21.52; without the agent 0.026 and 17.76; without global search
  0.009 and 22.17; without local refinement 0.007 and 22.88 [A1, A2, A3, A4, A6]
  (Table 2, Sec. 4.2, p. 7, p. 8).
- C4: With Astra 6.2 instead of Fable 5.2 as the agent, chamfer stays 0.011, distance-map error is
  0.12 vs 0.10 and PSNR 23.91 vs 24.27 [A1, A2, A3, A6] (Table 3, App. B, p. 13).
- C5: On one NVIDIA L40S a scene takes roughly 45-60 minutes for Stage A, 30-60 for Stage B and
  60-90 for Stage C [A5] (Sec. 4.1, p. 7).
- C6: The result is an editable asset whose liquid index, absorption, colour and shape can be changed
  and which can be rendered in new surroundings (shown on examples) [A3]
  (Sec. 4.2, Fig. 6, Fig. 11, p. 8, p. 18).
- C7: Highly uneven, rough surfaces remain hard: high-frequency normal changes scramble the refracted
  background, flow matches become unreliable, and errors remain in shape and appearance [A1, A2]
  (Sec. 4.2, Fig. 10, p. 7, p. 17).

## Implementation notes

- Gradients go through only the first 4 surface bounces (forward paths up to 12) and ignore rays
  switching triangles or missing the object (source: App. A, p. 13, Sec. 5, p. 8).
- The agent gets no reference geometry or test images; its prompt and tools are given in full
  (source: App. C, pp. 19-20).
- Real captures need extra steps: a fitted camera tone curve, a far-field panorama behind the mesh,
  no bounce limit (source: App. A, p. 13).
- Money or token cost of the agent stage is not reported (source: Sec. 4.1, p. 7).

## Limitations / open questions

- The ray tracer cannot differentiate where a ray jumps to another triangle; the agent can misread
  cues and varies between runs, errors that fitting cannot fix (Sec. 5, p. 8).
- The text says every ablation degrades both geometry and rendering, but without local refinement
  distance-map error equals the full pipeline's (0.021) (Sec. 4.2, Table 2, pp. 7-8).
- RefRef is the same first author's benchmark (Sec. 4.1, p. 6, reference 53).
- Run-to-run spread is not reported for any number (reader's observation).
- No run times are given for the other methods, so the hours per scene (C5) have nothing to be
  compared with (reader's observation).

## Related

- related [[vengurlekar2026eikonal]]: inverse rendering through refraction, there a continuous refractive-index field, here sharp surfaces

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
