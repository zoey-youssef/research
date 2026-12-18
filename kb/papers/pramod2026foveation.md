---
id: pramod2026foveation
title: "Foveation: Past, Present, and Future"
authors: [RT Pramod, Arturo Deza]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2611.36381
arxiv: 2611.36381
doi:
pdf_sha256: 3d722f24827b3defc5c7d3eac45adb72c983503e374992da05cd86e1420767f3
tags: [foveation, survey, peripheral-vision, active-vision, robustness]
area: representation-learning
area2:
status: read
read: 2026-12-17
---

# Foveation: Past, Present, and Future

## TL;DR

A short narrative review of foveation across neuroscience, graphics, deep learning and robotics.
It argues foveation is functionally useful rather than an evolutionary accident, organises the
case into five hypotheses, and marks three of them as still open.

## Problem

Machine vision mostly takes uniformly sampled images, while human vision is sharp only near the
gaze; why, and whether machines should copy it, is unsettled (Sec. 1, p. 1).

## Method

### Setup

- A narrative literature review; no experiments, search protocol or inclusion criteria
  (Sec. 1-6).

### Architecture and sizes

- Five non-exclusive hypotheses for why to foveate: resource allocation, ecological tuning,
  biological regularisation, task-dependent inference, active sensing and embodiment, each with
  a prediction (Sec. 2, Fig. 3, p. 2, p. 3).
- Three eras: graphics (log-polar warping, Gaussian-pyramid blur, texture synthesis), deep
  learning (robustness, detection), robotics and multimodal models (Sec. 3, Sec. 4, Sec. 5,
  p. 4, p. 6, p. 7).

### Objective

- none

### Training and compute

- none

### Design choices

- none

## Assumptions

- A1: Lessons from primate vision carry over to artificial systems (reader's inference,
  Sec. 6, p. 8).
- A2: Sensing or processing capacity is limited, so uniform high resolution has a real cost
  (Sec. 1, p. 1).

## Claims

- C1: Foveation is a functionally relevant structure for visual intelligence, not an
  evolutionarily incidental one [A1] (Abstract, Fig. 1, p. 1).
- C2: Direct evidence that foveation evolved to minimise neural or metabolic cost is virtually
  absent; the anatomical and computational support is indirect [] (Sec. 2, p. 2).
- C3: A foveated system should help most when high resolution is needed only at selected
  places, peripheral input is useful, and detail can be acquired sequentially [A2] (Sec. 2,
  p. 3).
- C4: The most useful place to fixate is not necessarily the most salient or detailed one, but
  the one expected to improve the current decision [A1] (Sec. 2, p. 4).
- C5: Foveation's benefits will be most fully understood in tasks where perception and action
  interact over time, not in isolated image recognition [] (Sec. 2, p. 4).
- C6: No single hypothesis suffices for all visual tasks; ecological tuning, biological
  regularisation and active sensing remain open [] (Sec. 2, Table 1, p. 4).
- C7: Self-attention in transformers is not equivalent to foveation: it typically works on
  uniformly high-resolution representations rather than controlling the input's resolution
  [] (Sec. 5.2, p. 8).
- C8: The RAM and DRAW glimpse models lacked a spatially varying sensor: they cropped parts of
  an image, with a fovea but no periphery [] (Sec. 4.3, p. 7).

## Implementation notes

- none

## Limitations / open questions

- Numbers the review quotes (for example a foveated transformer's gains) are other papers' and
  are not recorded as claims here (Sec. 4.3, p. 7).
- C8 is wrong for RAM, whose sensor concatenates patches of doubling width resized to one size,
  a coarse periphery ([[mnih2014recurrent]], its pp. 3 and 5); the exception is its centred-MNIST
  run with a single 8×8 scale (its Table 1a, p. 6), a plain crop. DRAW was not checked (reader's
  observation).
- Text and references disagree in places: "Cheung et al." cites a paper led by Tiwary, and
  "Pramod et al. (2020)" matches a 2022 entry (p. 3, p. 8; reader's observation).
- Open question: C5 predicts the case for games, but the review reports no experiment in a game
  or RL setting.

## Related

- contradicts [[mnih2014recurrent]]: C8 says RAM had no periphery, while that paper's glimpse
  sensor is multi-resolution (pp. 3 and 5 of its PDF), except in its single-scale centred-MNIST
  run (p. 6 of its PDF).
- related [[fry2026active]]: a foveated ViT with a canvas memory, built on the input-stage
  foveation that C7 distinguishes from attention.
- related [[itti1998saliency]]: the bottom-up saliency account that C4 says is not enough to
  choose fixations.
- related (our setting): none concrete; C5 predicts the largest gains where perception and action
  interact, which would include game playing, but nothing here tests it.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
