---
id: land1971retinex
title: Lightness and Retinex Theory
authors: [Edwin H. Land, John J. McCann]
year: 1971
venue: Journal of the Optical Society of America 61(1), 1971
url: https://cs.jhu.edu/~misha/ReadingSeminar/Papers/Land71.pdf
arxiv:
doi: 10.1364/josa.61.000001
pdf_sha256: 75cb0cb613222a6852297b217c7838392cd83cfb02296f4532a939ee5431dccc
tags: [colour-constancy, lightness, retinex, vision-science, illumination-invariance]
area: graphics
area2:
status: read
read: 2026-12-17
---

# Lightness and Retinex Theory

## TL;DR

Colour sensation follows surface reflectance, not the light reaching the eye. Retinex theory says
each of three cone systems computes lightness separately, by multiplying ratios at edges along
paths and restarting at the brightest area, and the three lightnesses are then compared.

## Problem

The light from a point is reflectance times illumination, and across a scene both are unknown and
non-uniform, so neither can be read from the flux at one point; yet people agree precisely on the
colours of objects (pp. 1-2). The paper is the written form of the 1967 Ives Medal lecture
(p. 11).

## Method

### Setup

- Input, per retinex (one per cone class, long, middle, short): the flux from each point of a
  scene, with illumination and reflectance unknown. Output: a lightness value per area that
  correlates with reflectance (p. 3, p. 4).
- Test stimuli: "Mondrian" arrays of matte papers lit by three narrow-band projectors with
  adjustable intensity (p. 2, Fig. 1).

### Architecture and sizes

- Take the ratio of luminances between close neighbouring points: it is about 1 within an area and
  the reflectance ratio across an edge (p. 4).
- Multiply the ratios along a path (in logs: add). Whenever the running product exceeds 1, reset
  it to 1, so the path comes to be measured against the highest reflectance it has met
  (p. 6, p. 7, Fig. 8, p. 8, Fig. 9a).
- Average the products over many paths through a point (p. 7, p. 8, p. 10).
- Built as an analogue machine: a camera with photocell pairs placed across the edges, electronics
  and a lamp display (p. 9, Fig. 10, Fig. 11).

### Objective

- none

### Training and compute

- none

### Design choices

- Ratios between adjacent points cancel smooth illumination (C3) (p. 4).
- Restart at the highest reflectance found, instead of a separate scan for the brightest area
  (C5) (p. 6).
- Restart only when the whole running product exceeds 1, not on any single ratio above 1
  (C5) (p. 6).
- Thresholds that drop near-1 ratios, so small errors don't accumulate over a chain of contiguous
  receptors (C9) (p. 9).

## Assumptions

- A1: Illumination changes gradually, so two adjacent detectors receive almost the same amount and
  only reflectance edges give ratios far from 1 (p. 4, p. 6).
- A2: Some area reached by a path has high reflectance; lightness is measured relative to the
  highest one found (p. 6).
- A3: Paths are many and long enough, close on themselves, and the image is stationary long enough
  to reach a steady state (p. 7).
- A4: Flat scenes of matte papers with little specular reflection and reflectance of at least 10%
  everywhere in the visible spectrum (p. 2).
- A5: Three independent cone systems (the paper concludes at least three, "or four"), whose images
  are compared and never mixed (Abstract, p. 1,
  p. 3).
- A6: Every edge on a path is detected by a receptor pair (p. 9).

## Claims

- C1: Changing the three projectors so that each of several differently coloured areas sends the
  eye the same three luminances (6, 35, 60) leaves each with its original colour name (white,
  brown, yellow, blue, gray, green, red), and the other areas keep theirs too, with slight
  changes in a few [A4] (p. 2).
- C2: Colour names don't change after half an hour of deep-red dark adaptation or with viewing
  times under 1/100 s, so the mechanism is instantaneous and not photochemical adaptation
  [A4] (pp. 2-3).
- C3: The ratio of luminances at adjacent points approaches the ratio of reflectances across an
  edge and 1 within an area, independent of illumination [A1] (p. 4).
- C4: Obscuring the boundary between a 40% and an 80% paper lit so that corresponding points have
  equal luminance makes the two areas look the same; blurring the boundary changes little
  [A1] (p. 4, Fig. 2, Fig. 3).
- C5: Multiplying edge ratios along a path, restarting when the product exceeds 1, gives each
  area's reflectance relative to the highest on the path, without knowing the illumination
  [A1, A2, A3, A6] (pp. 4-5, p. 6, p. 7).
- C6: In a gray Mondrian lit from below so a high-reflectance area at the top and a low one at the
  bottom have equal luminance, the top one still looks much lighter, and the product of edge
  ratios along a path gives their true reflectance ratio, 6.25 [A1, A4, A6]
  (p. 5, Fig. 5, p. 6, Fig. 7).
- C7: In the worked 7-area example, one path gives 100, 33, 67, 100, 60, 80, 30 and the reverse
  path 60, 20, 40, 100, 75, 100, 100 against true 60, 20, 40, 100, 60, 80, 30; their average
  (80, 27, 53, 100, 68, 90, 65) is called more accurate than either [A1, A3, A6]
  (p. 7, p. 8, Fig. 8).
- C8: A machine built this way displays lightnesses that don't change however the illumination on
  the original is changed [A1, A6] (p. 9, Fig. 10).
- C9: In a chain of contiguous receptors, losing small ratios at synaptic thresholds keeps the
  chain from missing edges while ignoring gradual illumination changes; this is a suggestion
  about physiology, not a measurement [A1] (p. 9).
- C10: Computer programs based on the model showed a correlation between predicted lightnesses and
  observers' reports; the data are deferred to a later paper [] (p. 10).
- C11: With coloured papers each retinex uses ratios of pigment-weighted spectral integrals, which
  keeps invariance to overall illumination; large changes in illumination spectrum can shift
  lightnesses slightly, which explains the small changes seen [A1, A5] (p. 10).

## Implementation notes

- Work in logarithms: products become sums and the reset is a clamp of positive values to 0
  (source: p. 8, p. 9).
- A receptor can be shared by two neighbouring pairs on a path, the densest packing
  (source: p. 9, Fig. 9b).

## Limitations / open questions

- Reader's observation: no threshold value, path count or path length is given (pp. 6-10).
- Sensation departs from reflectance in known ways: simultaneous contrast, Mach bands, and small
  shifts with overall illumination level (p. 11, footnote 1).
- Evidence is demonstrations with unreported observer counts and no statistics; the program
  comparison is not shown (p. 10).
- A scene whose highest reflectance is not white, or a spatial step in illumination, would be
  misread (reader's inference from A1 and A2).
- Open question: in C7 the two-path average is better than either path by root-mean-square error
  but, by the reader's arithmetic, not by mean absolute error (about 13 points against 11 for the
  first path), so "more accurate" depends on the measure.

## Related

- related [[kajiya1986rendering]]: the forward problem. Its interreflection, caustics and colour
  bleeding give illumination patterns that need not be the gradual kind A1 assumes.
- related [[lee2020randomization]]: seeks the same insensitivity to appearance in pixel agents by
  training on randomised inputs, where Retinex computes it with a fixed rule.
- related (our setting): untested: a possible fixed preprocessing for pixel agents that should
  ignore lighting. It cancels only smooth multiplicative illumination, not the palette or sprite
  changes between game versions. None for memory, PPO or the PPU/splat graphics work.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
