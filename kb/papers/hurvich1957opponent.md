---
id: hurvich1957opponent
title: An Opponent-Process Theory of Color Vision
authors: [Leo M. Hurvich, Dorothea Jameson]
year: 1957
venue: Psychological Review 64(6), 1957
url: https://chromaticcabinet.swarthmore.edu/wp-content/uploads/2017/02/AnOpponentTheoryOfColorVision.pdf
arxiv:
doi: 10.1037/h0041403
pdf_sha256: af15458dc953cf93b97dbec3f77572e25b024f5bb5c37f460900caaea06957d0
tags: [colour-vision, opponent-process, psychophysics, vision-science, colour-representation]
area: graphics
area2:
status: read
read: 2026-12-17
---

# An Opponent-Process Theory of Color Vision

<!-- All 21 PDF pages read; PDF p. N is printed p. 383 + N. -->

## TL;DR

Puts Hering's theory in numbers: three opponent pairs fed by three photopigments, measured by hue
cancellation for two observers; mixture, adaptation and colour blindness are then treated with
model curves derived from CIE standard-observer data.

## Problem

The three-receptor (Young-Helmholtz) theory matches colour mixture but needs extra hypotheses for
hues that pair off, hue changes with intensity, size and disease, and for white behaving
independently; Hering's rival had only been stated qualitatively (pp. 1-2).

## Method

### Setup

- Input: a light stimulus. Output: the responses of three paired systems, y-b, r-g and w-bk, the
  two members of a pair being opposite and mutually exclusive (p. 2, Fig. 1).

### Architecture and sizes

- Three photosensitive materials α, β, γ drive them: y-b = k1(β+γ−2α), r-g = k2(α+γ−2β),
  w-bk = k3(α+γ+β) − k4(α+β+γ); whether the materials sit in separate or shared receptors makes
  no behavioural difference (p. 5, Fig. 2).
- Chromatic responses measured by cancellation: add just enough of a fixed blue light to a
  yellowish test light that it looks neither yellow nor blue, and likewise for the other three
  hues; the achromatic curve by a threshold method; two observers (pp. 5-7, Fig. 3, Fig. 4).
- Hue coefficient: one chromatic response over the total chromatic response; saturation
  coefficient: chromatic over chromatic plus white (p. 7, p. 11, Fig. 8, Fig. 10).

### Objective

- none

### Training and compute

- none

### Design choices

- A null (cancellation) method, which the opponent structure makes possible (C4) (p. 6).
- Model curves derived from the CIE standard observer's mixture data rather than from the two
  observers (p. 8, p. 9, Fig. 6).
- Photopigment curves are assumed, chosen to fit the postulated wiring, and not measured (p. 9,
  Fig. 7).

## Assumptions

- A1: Three independent photosensitive materials, with broad, similar, unmeasured absorption
  curves, feed three independent paired neural systems (p. 5, p. 9).
- A2: The measured response functions hold for a neutral, bright state of adaptation and moderate
  luminance (p. 7).
- A3: Spatial and temporal induction is constant or absent, as with a large uniform surround at
  the test luminance (p. 12).
- A4: Chromatic adaptation only multiplies each material's absorption curve by a constant (p. 12).
- A5: Congenital anomalies are a uniform shift of all pigment curves along frequency, and colour
  weakness or blindness a reduced or lost neural response pair (p. 14, p. 16, p. 17).
- A6: The yellow-blue response changes relative to the red-green one by about 20% per log unit of
  luminance, a value taken as reasonable rather than known (p. 10).

## Claims

- C1: Colour vision has three paired opponent response systems, yellow-blue, red-green and
  white-black; one sees red-blues or yellow-greens but never yellow-blues or red-greens
  [A1] (pp. 2-3).
- C2: The achromatic system has the lowest threshold and red-green a lower one than yellow-blue,
  which accounts for the achromatic interval and small-field dichromacy [A1] (p. 3).
- C3: The achromatic response probably grows fastest with intensity (whitening at high levels) and
  yellow-blue faster than red-green, giving the Bezold-Brücke hue shift; about a 20% y-b versus
  r-g change per log unit of luminance occurs under some circumstances [A1] (p. 3, p. 10).
- C4: Cancellation gives spectral functions of the three systems, measured for two observers, that
  describe the spectrum's appearance, including where the unique hues fall [A2] (pp. 6-7, Fig. 4).
- C5: Colour-mixture functions computed from the response functions can be set against Wright's and
  Thomson's measured ones; the figure shows them with no fit statistic [A1, A2] (p. 8, Fig. 5).
- C6: The model's predicted constant-hue contours are shown beside those Purdy measured
  [A1, A2, A6]
  (pp. 10-11, Fig. 9).
- C7: With a selectively weaker yellow-blue response at low luminance, it predicts the change of
  shape of the wavelength-discrimination curve that Weale measured [A1, A6] (pp. 11-12, Fig. 11).
- C8: Rescaling the pigments for red adaptation predicts much less redness, supersaturated greens
  and a greenish shift of the former unique yellow and blue, consistent with known observations
  [A1, A3, A4] (pp. 12-13, Fig. 12).
- C9: Adaptation can't be explained by pigment bleaching alone: a test light in a red surround
  looks green, neutral or red with rising luminance, as opponent induction predicts [A1]
  (pp. 13-14).
- C10: Shifting all pigments toward shorter wavelengths (by about 15 mμ, protanomalous) or longer
  ones (deuteranomalous; no amount given, and it may vary with degree) gives observers with
  distorted but precise matching [A5] (pp. 14-16, Fig. 13).
- C11: Weakening the red-green pair to one tenth, or removing red-green or yellow-blue, with or
  without pigment shifts, gives the colour-weak and dichromat types; computed discrimination and
  mixture relations agree well with available data (shown in the authors' other papers)
  [A1, A5] (pp. 16-18, Fig. 14, Fig. 15, Fig. 16).
- C12: Opponent on/off discharges and excitatory-inhibitory interactions seen in electrophysiology
  are consistent with the theory [] (pp. 18-19).

## Implementation notes

- Reader's inference: an opponent colour transform in code is a fixed linear map from three
  broadband channels to luminance and two differences; the paper's constants k1-k4 are not given
  numerically (source: assumption).
- Reader's inference: α, β, γ are assumed curves and shouldn't be used as cone fundamentals
  (source: assumption, from p. 9).

## Limitations / open questions

- Photopigment curves are postulated, not measured (p. 9).
- How the three pairs are separated neurally is conjecture; the authors lean to states of nervous
  tissue rather than separate fibres (p. 19).
- A summary paper: most quantitative comparisons are in the authors' earlier papers (p. 2).
- Open question: the printed white-black formula uses the same bracket in both terms, so it reduces
  to (k3 − k4)(α+β+γ); black is described elsewhere as arising from contrast (Fig. 2, p. 5, p. 3, p.
  6).

## Related

- related [[land1971retinex]]: a later account of colour; it compares three cone
  lightness images across space, where this one recombines three pigment signals into opponent
  pairs at each point and adds induction between areas.
- related [[itti1998saliency]]: computes red/green and blue/yellow opponent maps as input features
  of a saliency model.
- related (our setting): untested: an opponent transform (luminance and two differences) is a
  cheap fixed colour encoding one could try for a pixel agent; the paper gives no evidence that it
  helps one. None for memory, PPO or the PPU/splat graphics work.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
