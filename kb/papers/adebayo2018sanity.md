---
id: adebayo2018sanity
title: Sanity Checks for Saliency Maps
authors: [Julius Adebayo, Justin Gilmer, Michael Muelly, Ian Goodfellow, Moritz Hardt, Been Kim]
year: 2018
venue: NeurIPS 2018
url: https://arxiv.org/abs/1810.03292
arxiv: 1810.03292
doi:
pdf_sha256: 654cb2393d1e2bf96374c2d8bf85d2561ed9a162ce58249e640d7685701c9ce0
tags: [saliency, interpretability, randomization-test, integrated-gradients, guided-backprop, gradcam]
area: representation-learning
area2:
status: read
read: 2026-12-23
---

<!-- arXiv v3 (6 Nov 2020) read, all 30 pages. Its footnote 5 and acknowledgments say a bug in an
earlier version's Guided Backprop experiments was fixed. -->

# Sanity Checks for Saliency Maps

## TL;DR

Compares a saliency method's maps on a trained image classifier with maps after re-initialising its
weights, or after training on shuffled labels. Guided Backprop and Guided GradCAM barely change
with higher layers random; gradients and GradCAM pass. Looking at maps alone can mislead.

## Problem

Saliency methods were chosen largely by how convincing their pictures look, with no test of whether
a map depends on the model or on what it learned (Sec. 1, p. 1).

## Method

### Setup

- A model maps an input to class scores; an explanation method maps the input to a map of the same
  shape (Sec. 2, p. 3).
- Methods: gradient, gradient⊙input, integrated gradients (IG), Guided Backprop, GradCAM, Guided
  GradCAM, SmoothGrad (Sec. 2, p. 3).
- Model parameter randomization test: compare the map of the trained network with that of the same
  architecture with re-initialised weights (Sec. 1, Sec. 3, p. 2, p. 4).
- Data randomization test: compare with the map of the same architecture trained on a copy of the
  data with permuted labels (Sec. 1, Sec. 4, p. 2, p. 6).

### Architecture and sizes

- Inception v3 on ImageNet (pretrained, 93.9 top-5 accuracy); randomised in 17 blocks, batch-norm
  variables included (App. B, p. 14).
- CNN on MNIST and Fashion MNIST: 5×5 conv 32, pool, 5×5 conv 64, pool, 1024 units, 10 outputs
  (App. B, p. 14).
- MLP on MNIST (the figures also show Fashion MNIST): 2500, 1500, 500, 10 units (App. B, p. 14).
- Similarity of two maps: Spearman rank correlation with and without absolute values, SSIM, and
  correlation of histograms of gradients (HOG); SSIM and HOG on ImageNet only
  (Sec. 2.2, App. B, p. 4, p. 15).

### Objective

- none

### Training and compute

- MNIST models: Adam, 20,000 iterations; CNN test accuracy 99.2%, MLP 98.7% (App. B, p. 14).
- Random-label models: trained above 95% training accuracy, test accuracy at chance
  (Sec. 4, p. 6).
- Hardware and time are not stated.

### Design choices

- Cascading randomization (all layers from the top down to a given one) and independent
  randomization (one layer at a time) (Sec. 3.1, Sec. 3.2, p. 4, p. 5).
- Truncated normal re-initialisation; uniform gave the same results (App. B, p. 14).
- Both absolute-value and signed (diverging) maps, because they behave differently (C6)
  (Sec. 2.2, p. 4).

## Assumptions

- A1: The model is an image classifier trained with supervised labels, and the map is over its input
  pixels (Sec. 2, App. B, p. 3, p. 14).
- A2: The use of the map needs it to depend on the learned weights or on the link between inputs and
  labels, as in debugging a model (Sec. 1, p. 2).
- A3: Two maps count as alike by rank correlation, SSIM or HOG correlation (Sec. 2.2, p. 4).

## Claims

- C1: An edge detector, which uses no model or training data, gives pictures visually similar to some
  saliency maps, so visual inspection is a poor guide to whether a map depends on the model or data
  [A1] (Sec. 1, Fig. 1, p. 2).
- C2: Gradient maps are sensitive to model parameter randomization [A1, A3] (Sec. 3.1, p. 4).
- C3: GradCAM maps are sensitive to the weights when the randomised layers lie downstream of the
  last convolutional layer [A1, A3] (Sec. 3.1, p. 4).
- C4: Guided Backprop and Guided GradCAM are invariant to higher-layer weights; Guided Backprop maps
  stay visually and quantitatively similar to the trained model's until lower-layer weights (those
  closest to the input) are randomised [A1, A3] (Sec. 3.1, Fig. 2, Fig. 4, p. 4, p. 5).
- C5: Randomising one layer at a time agrees: Guided Backprop and Guided GradCAM ignore higher-layer
  weights, and once lower convolutional weights are random the Guided Backprop map changes but is
  still dominated by the input's structure [A1, A3] (Sec. 3.2, Fig. 3, p. 5, p. 6).
- C6: Under cascading randomization of Inception v3, gradient⊙input and IG maps still look like the
  original (the bird is visible after several blocks), as SSIM and absolute-value rank correlation
  reflect, while signed rank correlation drops to zero almost as soon as the top layers are random,
  because the signs change [A1, A3] (Sec. 3.1, Fig. 2, Fig. 4, Fig. 5, p. 5, p. 7).
- C7: With every layer random, absolute-value rank correlation with the trained model's map stays
  about 0.9 (Fashion MNIST CNN) and 1.0 (MNIST MLP) for gradient⊙input, against about 0.1 or less
  for the gradient; on Inception v3 the gap is much smaller, about 0.4 against 0.2 (read off the
  chart) [A1, A3] (Fig. 4, p. 7).
- C8: Under label randomization the gradient and SmoothGrad maps change substantially, and GradCAM
  maps break into disconnected patches [A1, A3] (Sec. 4, p. 6).
- C9: A network trained on random labels still gets Guided Backprop maps that highlight plausible
  parts of the input, such as most of a digit [A1] (Sec. 4, Fig. 6, p. 6, p. 8).
- C10: Under label randomization gradient⊙input and IG maps change in sign but keep the input's
  structure (strongest on sparse MNIST, also on Fashion MNIST), so by eye they could pass as
  legitimate [A1] (Sec. 4, p. 7).
- C11: Random-label against true-label MNIST CNN, absolute-value rank correlation is about 1.0 for
  IG and gradient⊙input, 0.6 for Guided Backprop and Guided GradCAM, 0.45 for IG with SmoothGrad,
  0.25 for SmoothGrad, 0.15 for gradient and 0 for GradCAM; signed, all are about 0.1 or below with
  wide error bars (read off the chart) [A1, A3] (Fig. 22, p. 22).
- C12: In an input⊙gradient product the input dominates: replacing the gradient by two unrelated
  random vectors gives similar maps, so methods approximating input⊙gradient mostly return the input
  where gradients look noisy [A1, A3] (Sec. 5.2, Fig. 19, p. 8, p. 9, p. 21).
- C13: On a linear model the gradient and SmoothGrad both equal the weights, so the gradient passes
  the check, while IG equals (input − baseline)⊙weights/2, a noisy copy of the input on a random
  model [] (Sec. 5.3, p. 9).
- C14: On a one-layer sum-pooled convolution several saliency methods act like edge detectors, since
  the gradient depends only on the local ReLU pattern; this suggests convolutional structure causes
  the edge-detector look [] (Sec. 5.3, Fig. 7, p. 9, p. 10).
- C15: A perturbation-based method on AlexNet loses its map under cascading randomization: rank
  correlation with the original falls from about 0.5 with the top layer random to about 0.05 with
  all layers random (read off the chart) [A1, A3] (Fig. 36, p. 29).
- C16: Of the methods tested, gradients and GradCAM pass the sanity checks; Guided Backprop and
  Guided GradCAM are invariant to higher-layer parameters and fail [A1, A3] (Sec. 1, p. 3).
- C17: Methods that fail these tests are inadequate for tasks that depend on the model or the data,
  such as finding outliers, explaining what input-output relationship was learned, or debugging the
  model [A1, A2] (Abstract, p. 1).

## Implementation notes

- What the authors recommend: run the two randomization tests as sanity checks before using a
  method on a task, and reject a method invariant to something the task needs (source: Sec. 1, p. 2).
- Maps are compared after normalising; absolute-value and signed variants are both reported
  (source: Sec. 2.2, p. 4).
- CNN weights are re-initialised from a truncated normal, mean 0, std 0.01 (source: App. B, p. 14).
- HOG with 16×16 pixel cells; SSIM with window 5; calibration on 50 ImageNet validation images
  gives near-zero similarity between a gradient map and random noise (source: App. B, p. 15).
- The number of SmoothGrad samples and its noise level are not stated (source: App. A.6, p. 14).
- Which perturbation method Fig. 36 uses is not stated (source: Fig. 36, p. 29).

## Limitations / open questions

- The authors call the work a step towards rigorous evaluation "rather than a verdict on existing
  methods"; other invariances remain to be tested (Sec. 6, p. 10).
- A method that ignores weights and data may still carry information about the architecture, useful
  only where the architecture alone suffices (Sec. 5.1, p. 8).
- Passing is necessary, not sufficient: the tests can rule a method out, and none of them checks
  that a region a map highlights is one the model relies on (reader's observation).
- Reader's observation, read off the charts: on Inception v3 the "passing" methods keep much of the
  map with every layer random: GradCAM's signed rank correlation stays about 0.65, and the
  gradient's absolute-value correlation about 0.2 (Fig. 4, p. 7).
- Reader's observation, read off the charts: Guided GradCAM's invariance depends on the metric. On
  Inception v3 signed rank correlation and SSIM stay high, but absolute-value rank correlation
  drops at once to about 0.55-0.6 (about 0.2 on the Fashion MNIST CNN) and HOG similarity to about
  0.7 (Fig. 4, Fig. 5, p. 7).
- Reader's observation: the "similar maps" of C12 are uneven. On ImageNet absolute-value rank
  correlation is about 0.35-0.4 and SSIM below 0.1, against about 0.9 rank correlation on Fashion
  MNIST (Fig. 19, p. 21).
- Fig. 36 (perturbation method) is in the appendix only and the text does not discuss it (p. 29).
- Internal inconsistencies: Fig. 6's caption calls its bottom-right chart an MLP result though the
  figure is headed CNN and includes GradCAM (p. 8); App. B describes a skeletal-radiograph
  Inception v4 and defines VarGrad, but this version shows no results for either (p. 14).
- Open question: how do these tests behave for reinforcement-learning policies, or on images with
  large flat areas such as game screens with icons?

## Related

- related [[greydanus2018visualizing]]: compares its blur-based Atari maps with untrained agents
  only by eye on single frames; this paper's perturbation result (C15) is on an image classifier
  with a method it does not name.
- related [[hewitt2019control]]: the matching control for probes, random labels assigned per word
  type, to show how much of a result comes from the method and not the model.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
