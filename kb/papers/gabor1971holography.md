---
id: gabor1971holography
title: Holography, 1948-1971
authors: [Dennis Gabor]
year: 1971
venue: Nobel Lecture 1971
url: https://www.nobelprize.org/uploads/2018/06/gabor-lecture.pdf
arxiv:
doi:
pdf_sha256: b5c3d6854bf3ba19140e41a4739e70f646f536d4b3df0827e04c7bcc4ff54f69
tags: [holography, wavefront-reconstruction, history, coherence, optical-storage]
area: graphics
area2:
status: read
read: 2026-12-17
---

# Holography, 1948-1971

<!-- This note is of the 1971 Nobel lecture, not of Gabor's 1948 paper "A New Microscopic
Principle" (Nature 161:777, doi 10.1038/161777a0). That paper is paywalled and was not read;
every statement here comes from the lecture, including its account of the 1948 work. All 35 PDF
pages were read; pages are PDF pages (the print runs 11-44, with an unnumbered insert at PDF
p. 23). -->

## TL;DR

Gabor's 1971 Nobel lecture, read in place of his paywalled 1948 Nature paper (not in the KB): a
wave's interference with a coherent background records amplitude and phase; the idea for correcting
electron lenses, and what lasers then made possible (3D images, interferometry, storage).

## Problem

In 1947 electron microscopes stopped short of resolving atomic lattices because electron lenses
have uncorrectable spherical aberration, and an ordinary photograph records only intensity, losing
the phase needed to correct the image afterwards (pp. 2-3).

## Method

### Setup

- Record the interference of the object wave with a known coherent "reference" wave on a
  photographic plate (the hologram); illuminate the developed plate with the reference wave to
  recreate the object wave (p. 2, p. 3, Fig. 2).

### Architecture and sizes

- Electron version: record the hologram with electrons, reconstruct with light in optics that
  correct the electron lens aberrations (p. 3, p. 4, Fig. 3).
- 1948 optical experiments: a mercury lamp with 0.1 mm coherence length through a 3 µm pinhole,
  about 1 cm holograms of about 1 mm microphotographs, exposures of minutes, everything on one
  axis ("in line") (p. 6).
- Later: an off-axis ("skew") reference beam with a helium-neon laser (p. 9, Fig. 8); diffused
  illumination; reflection holograms in a thick emulsion (pp. 12-13, p. 24, Fig. 26b).
- For diffused microholograms, a special illuminating system instead of frosted glass can remove
  speckle completely while keeping most of the diffusion's advantages (p. 29).

### Objective

- none

### Training and compute

- none

### Design choices

- A coherent reference wave, so phase survives into an intensity record (C1) (p. 3).
- Skew reference beam to separate the twin images, possible only with laser coherence (C4)
  (p. 9).
- Diffusing the illumination to spread each object point's information over the whole plate (C5)
  (pp. 12-13).

## Assumptions

- A1: The light or electron waves are coherent enough to interfere: coherence length covers the
  path differences in the setup (p. 2, p. 6).
- A2: The object holds still during exposure, to about a quarter wavelength, unless a very short
  laser pulse is used (p. 14).
- A3: The recording medium resolves the interference fringes (reader's inference, p. 9).

## Claims

- C1: An intensity record of the object wave plus a coherent reference, re-illuminated by the
  reference, reconstructs the object wave; this holds for complicated objects and for almost any
  photographic negative, not only a hard positive [A1, A3] (pp. 2-3, p. 3).
- C2: An in-line hologram of a point is a zone plate acting as both a positive and a negative lens,
  so a second, conjugate image disturbs the wanted one and focusing alone can't fully separate them
  [A1] (pp. 6-7, Fig. 6).
- C3: With a lens whose spherical aberration is made large, correcting one of the two images
  doubles the aberration of the other and washes it out; a sharp reconstruction was obtained with a
  lens at least ten times worse than the wanted resolution [A1] (pp. 7-8, Fig. 7).
- C4: An off-axis reference beam separates the two images in angle as well as depth; it needs the
  laser's coherence, about 3000 times the mercury lamp's length in 1962 [A1] (p. 9, Fig. 8).
- C5: A diffused hologram is a distributed memory: any part large enough to hold the diffraction
  pattern reconstructs the whole object, with more noise [A1, A3] (p. 13).
- C6: In Gabor's opinion the likeness of such holograms to human memory is functional only, not
  structural [] (p. 13).
- C7: Several pictures can be stored in one emulsion and read with different reference positions;
  holographic storage packs 100 to 300 times more printed pages than microphotography, above 50
  times even without using the emulsion's depth [A1, A3] (p. 10, p. 12, p. 25).
- C8: A diffused holographic store is almost insensitive to dust, hairs and scratches that spoil a
  binary microfilm checkerboard [A1, A3] (p. 25).
- C9: Van Heerden's use of emulsion depth makes one bit per cubic wavelength theoretically
  possible, which the lecture calls far from practical [A1, A3] (p. 25).
- C10: Laser speckle is information about surface roughness one doesn't want; for rough objects the
  only remedy is averaging over larger areas, which throws wanted information away [A1] (p. 29).
- C11: A hologram made with any reference beam that correlates sharply with itself (not just a
  point source) reconstructs that beam when shown the object, so holograms can recognise
  characters or translate one sign into another [A1, A3] (pp. 27-28, Fig. 29).
- C12: Double-exposure holography shows deformations of half a wavelength per fringe, and
  non-destructive testing was by then its most important industrial use [A1, A2]
  (p. 19, p. 20).
- C13: Holographic electron microscopy had not succeeded in the 1950s because the microscopes were
  limited by vibration, stray fields, stage creep and contamination, not by lens aberrations
  [A1, A2] (p. 8).
- C14: Holographic filtering of a scanning transmission electron micrograph (Stroke, on Crewe's
  data) improved resolution from 5 Å to an estimated 2.5 Å; not exactly holographic electron
  microscopy, as the original was not taken with coherent electrons [] (p. 31, p. 32, Fig. 33).

## Implementation notes

- none

## Limitations / open questions

- A retrospective for a general audience, with no equations or error analysis; the results after
  1955 are mostly other groups' work, reported with references (p. 1, pp. 33-35).
- Good three-colour reflection holograms did not yet exist (p. 25).
- Open question: C7's "100-300 times" and C9's bound are asserted, not measured in the lecture.

## Related

- related (our setting): none. C5's distributed memory is only an analogy for agent memory,
  untested; no link to game agents, PPO, our GPU kernels or the PPU/splat graphics work.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
