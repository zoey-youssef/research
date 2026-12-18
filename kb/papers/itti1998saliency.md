---
id: itti1998saliency
title: A Model of Saliency-Based Visual Attention for Rapid Scene Analysis
authors: [Laurent Itti, Christof Koch, Ernst Niebur]
year: 1998
venue: IEEE TPAMI 1998 short paper
url: https://web.archive.org/web/20100705124823/http://ilab.usc.edu/publications/doc/Itti_etal98pami.pdf
arxiv:
doi: 10.1109/34.730558
pdf_sha256: 363dd5323e1f347f1baf809b03b763b557f7e8965f3d9d1908795fd9d7294598
tags: [saliency, bottom-up-attention, center-surround, winner-take-all, gabor, classic]
area: representation-learning
area2:
status: read
read: 2026-12-17
---

<!-- PDF read: the authors' copy at ilab.usc.edu/publications/doc/Itti_etal98pami.pdf, taken from
the Internet Archive (snapshot 2010-07-05) because the site's TLS certificate had expired. -->

# A Model of Saliency-Based Visual Attention for Rapid Scene Analysis

## TL;DR

A hand-designed bottom-up model: center-surround color, intensity and orientation maps merge into
one saliency map, and a winner-take-all network visits its peaks in order. It reproduces pop-out
search and, the authors report, finds objects of interest in natural images without training.

## Problem

Scene understanding is too expensive to apply everywhere at once; primates select a few
locations first. Earlier saliency-map models gave little detail on how to build the map
(Sec. 1, Sec. 3, p. 1, p. 4).

## Method

### Setup

- Input: a static colour image, usually 640×480. Output: a sequence of attended locations
  (Sec. 2, p. 1).
- No training data and no top-down signal (Sec. 1, p. 1).

### Architecture and sizes

- Gaussian pyramids at 9 scales, 1:1 to 1:256; center-surround differences between a center
  scale c in {2, 3, 4} and a surround scale c+δ, δ in {3, 4} (Sec. 2, p. 1).
- 42 feature maps: 6 intensity, 12 colour (red/green and blue/yellow opponency), 24 orientation
  (Gabor pyramids at 0, 45, 90, 135 degrees) (Sec. 2.1, Eq. 1-4, p. 2).
- Normalisation N(.): scale a map to a fixed range, then multiply it by the squared difference
  between its global maximum and the mean of its other local maxima (Sec. 2.2, p. 2).
- Maps add across scales into three conspicuity maps at scale 4; the saliency map is the mean of
  their normalised versions (Eq. 5-8, p. 2).
- A layer of leaky integrate-and-fire neurons feeds a winner-take-all network; the winner moves
  the focus of attention (a disk with radius one sixth of the smaller image side), resets the
  network and inhibits that area ("inhibition of return"); nearby locations are slightly
  favoured (Sec. 2.2, p. 3).

### Objective

- none

### Training and compute

- none

### Design choices

- Three separately normalised channels, on the hypothesis that similar features compete and
  modalities contribute independently; no ablation (Sec. 2.2, p. 2).
- N(.) in one feed-forward step, said to be faster and simpler than earlier iterative schemes;
  no timing given (Sec. 3.2, p. 6).
- Timing constants set so attention jumps every 30 to 70 ms of simulated time and an attended
  area stays inhibited for about 500 to 900 ms; all parameters are fixed (Sec. 2.2, p. 3).

## Assumptions

- A1: Attention is bottom-up: no task knowledge or top-down guidance (Sec. 1, p. 1).
- A2: Inputs are static images; there is no motion channel (Sec. 2, Sec. 3.2, p. 1, p. 6).
- A3: A target stands out in at least one implemented feature (colour, intensity or
  orientation contrast) (Sec. 3.2, p. 6).
- A4: What is interesting in a scene is what is locally conspicuous (reader's inference,
  Sec. 2.2, p. 2).

## Claims

- C1: A target differing from its distractors by orientation, colour, intensity or size alone
  is attended first however many distractors there are; one differing only by a conjunction
  takes time linear in the number of distractors [A1, A3] (Sec. 3.1, p. 5).
- C2: With a colour-defined target in a 768×512 scene, noise unlike the target's main feature
  causes few false detections until it is dense, while noise sharing the feature makes the
  model attend other objects first (mean over 50 noise instances) [A3] (Fig. 5, p. 5).
- C3: On 258 natural images with signs, soda cans or warning triangles, spatial frequency
  content at attended locations is above the image average by 2.5 ± 0.05 times at the first
  fixation, falling to 1.6 ± 0.05 at the eighth [A1, A3, A4] (Sec. 3.1, p. 5, p. 6).
- C4: On the same images it is below the maximum: 0.90 ± 0.02 of it at the first fixation and
  0.55 ± 0.05 at the eighth [A1, A3, A4] (Sec. 3.1, p. 6).
- C5: Where images have extended noise or colour variation, the saliency map matches the
  authors' subjective judgement better than local spatial frequency content (no human data)
  [A4] (Sec. 3.1, Fig. 4, p. 4, p. 6).
- C6: Without being designed for it, the model quickly found salient traffic signs of varied
  shape, colour and texture (no detection rate given) [A1, A3, A4] (Sec. 3.2, p. 6).
- C7: The model cannot detect conjunctions, fails on targets salient only by unimplemented
  features (T junctions, line ends), and can't do contour completion [A3] (Sec. 3.2, p. 6).
- C8: The architecture is massively parallel and could easily run in real time on dedicated
  hardware (not measured) [] (Sec. 3.2, p. 6).
- C9: In all the real images studied, from outdoor scenes to paintings, most attended locations
  were objects of interest (faces, flags, people, buildings, vehicles); the authors note that
  this is hard to evaluate objectively [A1, A3, A4] (Sec. 3.1, p. 5).

## Implementation notes

- Colour channels: R = r - (g+b)/2, G = g - (r+b)/2, B = b - (r+g)/2,
  Y = (r+g)/2 - |r-g|/2 - b, negatives set to zero; hue is normalised by intensity only where
  intensity exceeds a tenth of its maximum (source: Sec. 2.1, p. 2).
- Spatial frequency content, the comparison measure: count non-negligible FFT coefficients
  (above a 1% contrast threshold) in 16×16 patches of five maps at scale 2, and average
  (source: Sec. 2.3, p. 3).
- Neuron constants, the range M and the Gabor parameters are not given; the paper points to the
  authors' C++ code, which was not fetched (source: Sec. 2.2, ref. [17], p. 3, p. 6).

## Limitations / open questions

- Performance depends critically on which feature types are implemented (Sec. 3.2, p. 6).
- No recurrence inside the feature maps and no motion channel (Sec. 3.2, p. 6).
- The authors say natural-image results are hard to evaluate objectively (Sec. 3.1, p. 5).
- Open question: as a free attention prior for pixel agents, would any hand-set saliency help in
  games? [[zhang2020atarihead#C5]] finds this model and optical flow both far behind a learned
  gaze network on Atari.

## Related

- related [[mnih2014recurrent]]: learns where to look from task reward instead of from fixed
  feature contrast.
- related [[zhang2020atarihead]]: uses this model as a baseline for human gaze on 20 Atari games,
  where learned per-game networks predict it much better (zhang2020atarihead#C5).
- related (our setting): ours, untested. Its centre-surround pyramids would be a small GPU kernel
  giving an attention prior from raw frames; zhang2020atarihead#C5 suggests a learned gaze model
  predicts human gaze on Atari far better.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
