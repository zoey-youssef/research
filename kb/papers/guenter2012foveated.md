---
id: guenter2012foveated
title: Foveated 3D Graphics
authors: [Brian Guenter, Mark Finch, Steven Drucker, Desney Tan, John Snyder]
year: 2012
venue: ACM TOG 2012 (SIGGRAPH Asia)
url: https://www.microsoft.com/en-us/research/publication/foveated-3d-graphics
arxiv:
doi: 10.1145/2366145.2366183
pdf_sha256: 00f50f3baaa1d5b801bb03a4c2b89b6a3d8c87c55fc4dfcb40de67ba591316f5
tags: [foveated-rendering, eye-tracking, peripheral-vision, antialiasing, temporal-reprojection, user-study]
area: graphics
area2:
status: read
read: 2026-12-17
---

<!-- Also read: the 4-page user-study supplement, <main>/papers/guenter2012foveated/supp.pdf,
from .../uploads/2012/11/userstudy07.pdf; the hashed paper.pdf is foveated_final15.pdf. -->

# Foveated 3D Graphics

## TL;DR

Renders three nested layers around the tracked gaze, outer ones at lower resolution and half the
rate, with temporal antialiasing. On a 1080p desktop it speeds rendering 5-6× at quality users
accept, and it predicts far larger savings for wider, sharper displays.

## Problem

Visual acuity falls off with eccentricity, yet graphics renders every pixel at full resolution;
exploiting it needs low system latency and antialiasing of the undersampled periphery (Sec. 1,
p. 1, p. 2).

## Method

### Setup

- Input: a 3D scene and the gaze point from an eye tracker; output: a composited full-resolution
  image (Sec. 4, p. 4).
- Acuity model: minimum angle of resolution ω = m·e + ω0 at eccentricity e, with ω0 = 1/48°
  fixed and the slope m found by user study (Sec. 3, Eq. 1, p. 3).
- Test scene: 400 parametric objects on a 20×20 grid plus a terrain, about 250k triangles a
  frame, procedural shading, a moving camera (Sec. 6, p. 8).

### Architecture and sizes

- Three eccentricity layers: inner at native resolution and 120 Hz; middle and outer
  subsampled, updated at 60 Hz on alternating frames; blended with smoothstep masks over 40%
  of each layer's radius (Sec. 4, Fig. 3, p. 3, p. 4).
- Antialiasing: MSAA, whole-frame jitter of ±0.5 layer pixel and temporal reprojection
  (Sec. 4.2, Fig. 6, p. 4, p. 5).
- System: Tobii TX300 (300 Hz), 1920×1080 120 Hz LCD, Xeon E5640, GeForce GTX 580
  (Sec. 4.1, p. 4).

### Objective

- Layer radii minimise the total pixels in all layers, each layer sampled finely enough for
  the acuity line at its inner edge (Sec. 4.3, Eq. 2-5, p. 5).

### Training and compute

- none

### Design choices

- Three layers: said to be close to optimal here; more layers help at higher resolution (C6).
- Reprojection and jitter instead of supersampling, which would cancel the gain (C9).
- Coarser geometry in the outer layer saves only 0.5 ms, kept to show feasibility (Sec. 6,
  p. 8).

## Assumptions

- A1: An eye tracker follows the viewer's gaze accurately and with low latency (Sec. 1,
  Sec. 4.1, p. 2, p. 4).
- A2: One viewer of a planar desktop display at 59 cm; acuity falls off linearly and radially
  and motion of the image on the retina is ignored (Sec. 3, Sec. 5, p. 3, p. 6).
- A3: Rendering cost is bound by per-pixel shading more than by geometry (reader's inference,
  Sec. 1, p. 2).
- A4: Content like the study's: a 3D scene with rigid objects and camera motion, on which the
  antialiasing works (reader's inference, Sec. 5, p. 6, p. 7).

## Claims

- C1: At 1920×1080 measured graphics speedup is 5.7× at quality A and 4.8× at quality B, with
  13.3× and 9.8× fewer pixels shaded [A1, A2, A3, A4] (Sec. 6, Table 1, p. 8).
- C2: In a paired comparison with non-foveated rendering, the lowest quality index judged equal
  or better averaged 14.9 (s.d. 3.07, 15 subjects), a slope of 1.32 arc minutes per degree
  (quality B) [A1, A2, A4] (Sec. 5, p. 6, p. 7).
- C3: In a ramp against a high-quality foveated reference, the threshold averaged 11.9 (s.d. 3.48),
  a slope of 1.65 arc minutes per degree (quality A), significantly below the paired threshold
  (Welch p = 0.018, supplement Sec. 4, page 3 of supp.pdf) [A1, A2, A4] (Sec. 5, p. 6, p. 7).
- C4: Animation speed had no statistically significant effect on the quality needed, and the
  slider test's mean threshold was 14.5 (s.d. 4.1) [A1, A2, A4] (Sec. 5, p. 6, p. 7).
- C5: In an informal study with more aggressive settings (slope 0.028 to 0.034) and no
  reference shown, 61 of 76 analysed subjects rated quality 5 of 5 (10 gave 4, 3 gave 3, 2
  gave 2) and 17 saw a "pop" with fast eye movement; the numbers are in the supplement's
  Sec. 5, page 4 of supp.pdf [A1, A2, A4] (Sec. 5, p. 7).
- C6: Predicted, not measured: with displays matching foveal acuity the speedup grows with
  field of view, about 100× at 70° [A1, A2, A3] (Abstract, Fig. 12, p. 1, p. 9).
- C7: Predicted, not measured: at constant sharpness, foveated cost grows roughly linearly with
  field of view up to 90° (four layers), against much faster growth without
  [A1, A2, A3] (Fig. 13, p. 9).
- C8: Latency is critical: with a 60 Hz monitor and a 35 ms, 50 Hz tracker the foveal update
  popped unacceptably; the final system takes 23 ms (best) to 40 ms (worst) to update the
  inner layer and gave good results [A1] (Sec. 1, Sec. 4.1, Fig. 5, p. 2, p. 4).
- C9: MSAA, jitter and temporal reprojection together greatly reduce peripheral twinkling at
  little cost, shown in a video and not measured [A4] (Sec. 4.2, p. 4, p. 5).
- C10: An existing planet renderer retrofitted with the layers got a worst-case speedup of
  about 5× at the informal study's settings, with its geometry unchanged [A1, A3]
  (Sec. 6, p. 8).

## Implementation notes

- Layer i+1's pixel size is s = (m·e_i + ω0)/ω*, with ω* the display's two-pixel angle; radii
  are found by brute-force search (source: Eq. 2, Eq. 5-7, p. 5, p. 6).
- The study's quality scale: inner radius j × 0.25°, middle sampling factor fixed at 2
  (source: supplement Sec. 2, p. 1, p. 2 of supp.pdf).
- Reprojection blend: 0.3 (inner), 0.47 (middle), 0.000977^(1/s3²) (outer) (source: supplement
  Sec. 2, p. 2 of supp.pdf).
- Measured speedups were taken with vsync off, over a 5,377-frame fly-through with the gaze on
  the nearest approaching object (source: Sec. 6, p. 7).

## Limitations / open questions

- Silhouette hyperacuity prevents strong geometric simplification in the periphery (Sec. 2,
  p. 2).
- Higher resolutions and fields of view, how much latency is tolerable, and quality without a
  reference are untested (Sec. 7, p. 9).
- The thresholds behind C2 and C3 involve judgement: where an answer looked like a mistake the
  authors took a higher one, and subject 4, who never judged foveated rendering equal, was
  assigned j = 22 (supplement Sec. 3, pages 2 and 3 of supp.pdf).
- C3's Welch test treats a within-subjects design as two independent groups (reader's
  observation).
- The conclusion's slope range 0.022-0.034 takes in the informal study's; the formal study gives
  0.022-0.0275 (Sec. 7, p. 8; reader's observation).
- Open question: the method saves shading for a human eye; a pixel agent has no fovea, so it
  helps only rendering we show people.

## Related

- related [[pramod2026foveation]]: a review of foveation from neuroscience to graphics.
- related [[fry2026active]]: foveates a model's input tokens rather than the rendered image.
- related (our setting): ours, untested. Layered foveation with temporal reprojection could cut
  shading cost in our splat renderer for a human viewer with eye tracking; nothing for agents.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
