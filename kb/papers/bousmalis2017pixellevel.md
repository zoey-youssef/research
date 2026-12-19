---
id: bousmalis2017pixellevel
title: "Unsupervised Pixel-Level Domain Adaptation with Generative Adversarial Networks"
authors: [Konstantinos Bousmalis, Nathan Silberman, David Dohan, Dumitru Erhan, Dilip Krishnan]
year: 2017
venue: CVPR 2017 conference paper (read as arXiv v2)
url: https://arxiv.org/abs/1612.05424
arxiv: 1612.05424
doi: 10.1109/cvpr.2017.18
pdf_sha256: 321710f7855fb7a16cf9a0c5018a88180cce6eff62c2af144a2aebd662825d4f
tags: [domain-adaptation, unsupervised-domain-adaptation, gan, image-translation, sim-to-real, synthetic-data, pose-estimation]
area: cross-domain-transfer
area2: representation-learning
status: read
read: 2026-12-19
---

# Unsupervised Pixel-Level Domain Adaptation with Generative Adversarial Networks

<!-- Read from arXiv v2 (2017-08-23), 15 PDF pages, all read including the supplement
(pp. 11-15). The title is printed with an en dash in "Pixel-Level". -->

## TL;DR

PixelDA trains a GAN to repaint labeled source images so they look like the unlabeled target, then
trains the task network on them. It reaches 98.2% on MNIST to MNIST-M, and on synthetic-to-real
LineMod halves the pose error of the best compared method (23.5 against 53.27 degrees).

## Problem

Classifiers trained on rendered images often fail on real ones, and earlier unsupervised adaptation
tied the adaptation to one task network and one label space (Sec. 1, pp. 1-2). The paper instead
adapts in pixel space, without paired images.

## Method

### Setup

- Labeled source images x_s, y_s and unlabeled target images x_t; the differences are assumed to be
  mainly low-level (noise, resolution, illumination, colour) rather than object types or geometry
  (Sec. 3, p. 3).
- Generator G(x_s, z) makes an adapted image, discriminator D says whether an image is from the
  target, task network T predicts labels (Fig. 2, p. 4).

### Architecture and sizes

- G: residual CNN keeping the input resolution, 3x3 kernels, 64 filters; 6 residual blocks for
  MNIST-M and USPS, 4 for LineMod. The noise z (10 values, uniform on [-1, 1]) passes a fully
  connected layer into an extra input channel (Sec. 4.1, p. 6, App. B, p. 12).
- D: convolutional, a stride-1 layer then stride-2 layers until 4x4 or smaller, filters doubling
  from 64; dropout and Gaussian noise (std 0.2) on every layer (Sec. 4.1, p. 6, App. B, p. 12).
- T: the small CNNs of DANN and DSN (two 5x5 conv and pooling stages, then fully connected), with
  a private first stage for the image type and shared later layers; LineMod has an 11-way class
  head and an angle head (Fig. 3, p. 15).

### Objective

- min over G and T, max over D, of α L_d(D, G) + β L_t(G, T) + γ L_c(G) (Eq. 1, Eq. 4, pp. 3-4).
- L_d: the GAN loss (Eq. 2, p. 3). L_t: cross-entropy on both adapted and original source images
  (Eq. 3, p. 3); for LineMod plus a quaternion pose loss on both (Eq. 6, p. 5).
- L_c: masked pairwise mean squared error on foreground pixels, using the renderer's z-buffer mask
  (Sec. 3.2, p. 4, Eq. 5). Used for LineMod only (Sec. 4.1, p. 6).
- Weights are per experiment, e.g. LineMod with masked loss: discriminator 0.0088, generator 0.011,
  class 1.0, pose 0.29, masked PMSE 22.9 (App. B, p. 13).

### Training and compute

- TensorFlow, Adam with β1 = 0.5, batch 32 per domain, base learning rate 2e-4 to 1e-3 with step
  decay, weight decay 1e-5; D and T updated in one step, G in the other (Sec. 3.1, p. 4, App. B,
  pp. 12-13).
- MNIST: 50,000 source training images. LineMod: 109,208 rendered source images, 9,673 real target
  images for adaptation, 1,000 validation, 2,655 test (Sec. 4, p. 5).
- LineMod runs on a cluster of 10 TensorFlow workers; adapting one image takes 30 ms on a K80
  (App. B.3, p. 12). Iteration counts and wall-clock time: not stated.
- Hyperparameters are tuned with about 1,000 labeled target images, used for every method compared
  (Sec. 4.2, p. 6).

### Design choices

- Adapt pixels, not features, so the task network can be changed without redoing adaptation and the
  output can be inspected (Sec. 1, p. 2; C1).
- Train T on original as well as adapted source images, so G cannot permute classes (Sec. 3.1,
  pp. 3-4; C7).
- Content-similarity loss to anchor the foreground (Sec. 3.2, p. 4; C7).

## Assumptions

- A1: Unsupervised domain adaptation: a labeled source set and an unlabeled target set; no paired images (Sec. 1, p. 2, Sec. 3, p. 3)
- A2: The domains differ mainly at low level (noise, resolution, illumination, colour), not in object types or geometry (Sec. 3, p. 3)
- A3: The images show one foreground object, the object of interest, in both domains (Sec. 1, p. 2, Sec. 3.2, p. 5)
- A4: A renderer provides a foreground mask for source images, used by the content loss (Sec. 3.2, p. 4)
- A5: About 1,000 labeled target examples are available to choose hyperparameters (Sec. 4.2, p. 6)
- A6: The benchmarks are MNIST to MNIST-M, MNIST to USPS and synthetic to real Cropped LineMod with 11 objects (Sec. 4, pp. 5-6)
- A7: The task networks are the small CNNs used by DANN and DSN (Sec. 4.1, p. 6, Fig. 3, p. 15)

## Claims

- C1: Because adaptation maps images to images, the task network architecture can be changed without re-training the adaptation component [A1, A2] (Sec. 1, p. 2, Sec. 3, p. 3).
- C2: MNIST→USPS accuracy: PixelDA 95.9%, against source only 78.9, CORAL 81.7, MMD 81.1, DANN 85.1, DSN 91.3, CoGAN 91.2; target only 96.5 [A1, A2, A3, A5, A6, A7] (Table 1, p. 6).
- C3: MNIST→MNIST-M accuracy: PixelDA 98.2%, against source only 63.6, CORAL 57.7, MMD 76.9, DANN 77.4, DSN 83.2, CoGAN 62.0; it exceeds the target-only baseline of 96.4 [A1, A2, A3, A5, A6, A7] (Table 1, p. 6, Sec. 4.2, p. 7).
- C4: Synthetic→real LineMod (RGB-D): mean pose angle error 23.5° against source only 89.2°, MMD 70.62°, DANN 56.58°, DSN 53.27° and target only 6.47°; classification 99.98% against source only 47.33, DANN 99.90 and DSN 100.00 [A1, A2, A3, A5, A6, A7] (Table 2, p. 7).
- C5: With RGB only, PixelDA improves over source only with black backgrounds (accuracy 47.33→94.16%, angle 89.2→55.74°) and with random ImageNet backgrounds (91.15→96.95%, 50.18→36.79°) [A1, A2, A3, A5, A6, A7] (Table 3, p. 7).
- C6: With the generator trained on only 6 of the 11 LineMod objects, then frozen to adapt the full source training set (all 11 objects) for training the task network, that network reaches 98.98% and 31.69° on all samples of the 5 objects the generator never saw, and 99.28% and 32.37° on the full 11-object test set [A1, A2, A3, A5, A6, A7] (Table 4, p. 8, Sec. 4.4, p. 8).
- C7: The task and content losses don't improve overall performance but greatly stabilise training: the standard deviation over 10 runs of accuracy and angle error is 23.26 and 16.33 with neither, 22.32 and 17.48 with the task loss on adapted images only, 2.04 and 3.24 with it on source and adapted images, and 1.60 and 6.97 with the content loss added [A1, A2, A3, A4, A5, A6, A7] (Table 5, p. 8, Sec. 4.4, p. 8).
- C8: With 1,000 labeled target samples added to the task network's training, PixelDA reaches 99.93% and 13.31°, against 99.51% and 25.26° for those samples alone and 99.89% and 23.50° for synthetic data plus them [A2, A3, A5, A6, A7] (Table 6, p. 8, Sec. 4.5, p. 8).
- C9: The generator is not memorising target images: its outputs differ from their nearest neighbours in pixel space in the target training set [A2, A3, A6] (Fig. 3, Fig. 4, pp. 5-7, Sec. 4.4, p. 7).
- C10: Interpolating the noise vector changes style while each digit's content stays, so the model separates style from content on MNIST-M [A2, A3, A6] (App. A, p. 11).
- C11: PixelDA outperforms the earlier unsupervised adaptation methods on these classification and pose scenarios, more than halving the previous best pose error on LineMod [A1, A2, A3, A5, A6, A7] (Sec. 5, p. 8, Sec. 4.2, p. 7).

## Implementation notes

- MNIST-M and USPS use no content loss; loss weights and learning rates differ per scenario (source: App. B, pp. 12-13).
- For LineMod the task network is not trained on synthetic images in the Table 2 and masked-loss parameter lists, and its loss weight in the generator step is 0 (source: App. B, p. 13).

## Limitations / open questions

- The assumption that domains differ mainly at low level limits the method; the Office benchmark is left out for its high-level variation (Sec. 3, p. 3, footnote 1, p. 5).
- No universal way to tune hyperparameters without target labels, so about 1,000 labeled target images are used, which the authors call an upper bound of a satisfactory validation metric (Sec. 4.2, p. 6).
- Internal inconsistency: both LineMod parameter lists, unmasked (Table 2) and masked (labelled Table 5), say the task classifier is not trained on synthetic images, but the method text trains it on source and adapted images and Table 5's only row with the content loss ticks the source-image loss (App. B, p. 13, Sec. 3.1, pp. 3-4, Table 5, p. 8).
- Internal inconsistency: Sec. 4.1 says LineMod optimises Eq. 4, which has the content loss, while the parameters for Table 2 list no similarity loss (Sec. 4.1, p. 6, App. B, p. 13).
- DSN beats PixelDA on LineMod classification accuracy (100.00 against 99.98) (Table 2, p. 7).
- Open question: the content loss needs a renderer's mask and a single object; what anchors content in a full game frame with many small moving objects?

## Related

- related [[ganin2016domain]]: PixelDA compares with DANN and adapts pixels instead of features.
- related [[long2015adaptation]]: the MMD feature-alignment baseline in its tables cites this work among others.
- related [[tzeng2017adversarial]]: the other adversarial route, a feature-space target encoder; both use GAN losses.
- related [[zhu2017unpaired]]: unpaired image-to-image translation by cycle consistency, without labels or a task loss.
- related [[gatys2016style]]: style transfer toward one image; PixelDA contrasts it with replicating a whole domain's style (Sec. 2, p. 3).
- related [[tobin2017domain]]: the other way to use renderers for sim-to-real, randomising the renderer instead of adapting images.
- related (our setting, untested): translating one look of a game into another's before the encoder, so that one policy serves both; the paper's single-object content loss does not carry over to full frames.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
