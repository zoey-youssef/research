---
id: maimone2017holographic
title: Holographic Near-Eye Displays for Virtual and Augmented Reality
authors: [Andrew Maimone, Andreas Georgiou, Joel S. Kollin]
year: 2017
venue: ACM Transactions on Graphics 36(4), 2017
url: https://www.microsoft.com/en-us/research/wp-content/uploads/2017/05/holo_author.pdf
arxiv:
doi: 10.1145/3072959.3073624
pdf_sha256: d444fb4a76a31dde7f612091a5d015299e36936fbc2f51e8c700334fe91d068d
tags: [holography, near-eye-display, augmented-reality, phase-only-slm, gpu]
area: graphics
area2:
status: read
read: 2026-12-17
---

# Holographic Near-Eye Displays for Virtual and Augmented Reality

## TL;DR

Near-eye display prototypes that drive a phase-only spatial light modulator with GPU-computed
Fresnel holograms (double phase encoding), correcting aberrations and vision defects in software,
and reaching about 80° field of view in an eyeglasses-like form factor.

## Problem

Conventional near-eye optics don't scale to eye-limited resolution, wide field of view, focus cues
or prescription correction in a small form, and holography was associated with noisy, low-contrast,
single-colour, benchtop and slow imagery (Sec. 1, pp. 1-2).

## Method

### Setup

- Input: the colour and depth buffers of a standard renderer (or a 2D image); output: a phase-only
  hologram per colour on a 1920×1080 SLM (Sec. 3.1.8, Sec. 4.2, pp. 9-10).

### Architecture and sizes

- Each object point o is a lens phase function over a local sub-hologram; the hologram is the
  amplitude-weighted sum over points (Sec. 3.1.1, Eq. 1, Eq. 2, p. 3). A diverging point source
  magnifies the field of view without lenses (Sec. 3.1.2, Eq. 4, p. 4).
- Amplitude on a phase-only device: double phase encoding, two constant-amplitude phases
  ∠H ∓ cos⁻¹|H| placed checkerboard-wise, unwanted light removed by an aperture stop
  (Sec. 3.1.3, Eq. 6, pp. 5-6).
- Correction: lens phase plus Zernike terms (focus, two astigmatisms, two comas) per object point
  (Sec. 3.1.5, Eq. 8-14, p. 7).
- Speed: with a spatially invariant lens function the hologram is a convolution, by FFT or, when
  linearly separable, two 1D passes (Sec. 3.1.6, Eq. 15-17, pp. 7-8). GLSL pixel shaders
  (Sec. 3.1.8, p. 9).
- Hardware: HOLOEYE PLUTO LCOS SLM, 8 µm pitch, 15.36×8.64 mm, lasers at 448, 524 and 638 nm,
  colour field sequential at 60 Hz fields (20 Hz frames); NVIDIA GTX 980 Ti (Sec. 4.1, p. 10).

### Objective

- none

### Training and compute

- No training. Per-user calibration: the user (or camera) tunes Zernike coefficients until a
  displayed point is sharpest, at 15 points over the display for the aberrated prototypes and one
  for the unaberrated one, at about four focal depths for 3D (Sec. 3.1.5, Sec. 4.2, p. 7, p. 10).

### Design choices

- Direct double phase encoding instead of iterative phase optimisation: no iteration and little
  speckle, at a loss of resolution (C3, C4) (Sec. 3.1.3, p. 5).
- Phase values centred in a device range above 2π, to keep phase smooth and avoid wrapping errors
  (C3) (Sec. 3.1.3, p. 6).
- Object phase chosen so the hologram-plane phase is consistent; a constant object phase gave poor
  3D results (Sec. 3.1.4, Eq. 7, p. 6).
- A thin holographic optical element as the eyepiece for AR, its aberrations corrected in the
  hologram (C10) (Sec. 3.2.2, pp. 9-10).

## Assumptions

- A1: A coherent (laser) source and a phase-only LCOS SLM of about 1920×1080 pixels at 8 µm pitch
  (Sec. 4.1, p. 10).
- A2: The viewer's pupil stays in a small exit pupil; the prototypes are tethered, monoscopic and
  have no pupil expansion (Sec. 1.2, Sec. 5.3, p. 2, p. 13).
- A3: View-dependent effects within the pupil (occlusion differences, highlights) are negligible
  (Sec. 3.1.4, p. 6).
- A4: Fast computation uses one lens function for the whole image (convolution), linearly separable
  for the two-pass method (Sec. 3.1.6, pp. 7-8).
- A5: An eye tracker supplies the gaze point; it was simulated with a mouse cursor (Sec. 3.1.7,
  p. 9).
- A6: Aberrations vary smoothly over the display, so sparse calibration points interpolate
  (Sec. 3.1.5, p. 7).
- A7: The SLM's usable phase range exceeds 2π, so the centred phase distribution need not wrap
  (Sec. 3.1.3, p. 6).

## Claims

- C1: An unmagnified 8 µm-pitch phase display can bend 532 nm light by only about ±1.9°, so wide
  field of view needs heavy magnification [A1] (Sec. 3.1.2, p. 4).
- C2: A diverging point source magnifies a hologram without lenses; field of view then trades
  against exit pupil size, since etendue is fixed by SLM area and diffraction angle [A1]
  (Sec. 3.1.2, p. 4).
- C3: Double phase encoding with a centred, smooth phase distribution gives high contrast and
  avoids phase-wrapping errors, without much of the high-frequency noise of iterative or
  temporal averaging methods; avoiding the wrapping relies on a phase range above 2π [A1, A7]
  (Sec. 3.1.3, pp. 5-6).
- C4: In numerical simulation (separable convolution, 177-pixel sub-hologram) the reconstruction
  PSNR is 30.57 dB red, 30.05 dB green and 27.26 dB blue, with resolution loss and subtle ringing
  [A1, A4] (Sec. 5.1, pp. 10-11).
- C5: On a GTX 980 Ti at 1920×1080, convolution methods take a few milliseconds per hologram and
  point-wise integration from about a second to tens of seconds, depending on sub-hologram width;
  separable time grows linearly with width, FFT time is constant [A4] (Sec. 3.1.6, Fig. 6, p. 8).
- C6: Rendering plus hologram computation ran at colour-field rates of 157 Hz (rendered dragon at
  one depth) and 260 Hz (2D photograph) [A1, A4] (Sec. 5.2.1, p. 11).
- C7: Per-pixel focal depth gives smooth, natural focus over a model, but was computed offline; real
  time was not yet achieved for it [A1, A2, A3] (Sec. 5.2.2, Fig. 11, p. 11, p. 13).
- C8: Setting the whole scene's focus to the depth at a tracked gaze point runs at 91 Hz with
  virtually no speed penalty for changing focus each frame [A4, A5] (Sec. 5.2.2, p. 11).
- C9: Software correction of an induced astigmatism (200 mm cylindrical lens) makes the view
  virtually the same as without it, at 92 Hz; the separable method covers only separable defects
  [A2, A4] (Sec. 5.2.2, Fig. 13, p. 11, p. 15).
- C10: The full-colour benchtop AR prototype reaches over 82° horizontal field of view (limited by
  the field of view of the camera) with a holographic optical element about 60° off axis; spatially
  varying correction makes lines sharp over the whole field (offline), and gaze-tracked correction
  runs at 89 Hz [A2, A5, A6] (Sec. 5.2.3, pp. 11-12).
- C11: The benchtop AR display has poorer contrast than the VR ones, light leaking into clear
  regions, and dim edges, corners and centre patch [] (Sec. 5.2.3, p. 12).
- C12: An eyeglasses-like prototype with 80° horizontal field of view resolves text with one-SLM-
  pixel line width; it was shown in green only, with amplitude discard rather than double phase,
  computed offline, with driving electronics external [A2, A6]
  (Sec. 5.2.4, Fig. 16, pp. 12-13, p. 16).
- C13: Fifteen calibration points sufficed to correct the highly aberrated compact prototype
  [A2, A6] (Sec. 3.1.5, p. 7).

## Implementation notes

- Sub-hologram width 401 pixels for the multifocal VR and benchtop AR results (source: Sec. 5.2.2,
  Sec. 5.2.3, pp. 11-12); 177 pixels in the simulation (source: Sec. 5.1, p. 10).
- FFTs by the GLFFT library; OpenGL and GLSL on Windows 10 (source: Sec. 4.2, p. 10).
- Focus coefficient as a linear function of inverse depth, fitted from measurements at known depths
  (source: Sec. 4.2, p. 10).

## Limitations / open questions

- Small exit pupil, so no stereo or usable eye box yet; with human viewers, small pupil and constant
  phase can give low-frequency speckle (Sec. 5.3, p. 13).
- Wide field and shallow depth of field could not be shown in one device (Sec. 5.3, p. 13).
- 60 Hz SLM refresh causes flicker in colour-sequential use; no real eye tracker was integrated;
  the compact display has higher-order ghosting without an aperture stop (Sec. 5.3, p. 14).
- The capabilities are shown across four separate prototypes, not one device (Sec. 1.2, p. 2).
- Rates listed for colour results are colour-field rates, three fields per full-colour image
  (Sec. 4.2, p. 10). The 89 Hz result (C10) is shown on a green grid, and what it counts isn't said.
- Open question: the abstract's "real-time (≥90 Hz)" sits beside that 89 Hz result and several
  offline ones.

## Related

- related [[gabor1971holography]]: computes on a GPU the wavefront that Gabor's method records
  optically with a reference beam.
- related [[guenter2012foveated]]: the foveated rendering it points to when proposing narrower
  sub-holograms outside the tracked fovea, which it had not run at high video rates.
- related (our setting): untested: the separable and FFT convolutions are GPU kernel patterns that
  could inform our own kernels. None for game agents, memory, PPO or the PPU/splat graphics work.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
