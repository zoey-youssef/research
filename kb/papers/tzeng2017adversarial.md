---
id: tzeng2017adversarial
title: "Adversarial Discriminative Domain Adaptation"
authors: [Eric Tzeng, Judy Hoffman, Kate Saenko, Trevor Darrell]
year: 2017
venue: CVPR 2017 conference paper (read as arXiv v1)
url: https://arxiv.org/abs/1702.05464
arxiv: 1702.05464
doi:
pdf_sha256: 4b301977f5c575351c6c0c86d0df6b6135d1f5eca140773e4e778dee8d3d4b8e
tags: [domain-adaptation, unsupervised-domain-adaptation, adversarial-training, gan-loss, untied-weights, cross-modality, digits, depth]
area: cross-domain-transfer
area2: representation-learning
status: read
read: 2026-12-19
---

# Adversarial Discriminative Domain Adaptation

<!-- Read from arXiv v1 (2017-02-17), 10 PDF pages, all read (pp. 9-10 are references). -->

## TL;DR

ADDA trains a source encoder and classifier, then adapts a separate (untied) target encoder to fool a
domain discriminator with a GAN loss. It beats the compared methods on 2 of 3 digit shifts (CoGAN
wins the third) and lifts an RGB-to-depth crop classifier from 13.9% to 21.1%.

## Problem

A classifier trained on a labeled source domain degrades on a shifted target that has no labels
(Sec. 1, pp. 1-2). Earlier adversarial methods either modelled images generatively (CoGAN), which
the authors could make converge only for small shifts, or tied all weights across the two domains
and did not use a GAN loss (abstract, p. 1; Sec. 4, p. 5). The paper puts these methods in one
framework and picks a combination that had not been tried.

## Method

### Setup

- Labeled source images (X_s, Y_s) and unlabeled target images X_t over the same K classes; the
  goal is a target encoder M_t whose output the source classifier C can label (Sec. 3, p. 3).
- Three stages (Fig. 3, p. 6): pretrain source encoder M_s and classifier C on labeled source;
  with M_s fixed, train target encoder M_t against a discriminator D that predicts the domain;
  at test time apply C to M_t(x_t).

### Architecture and sizes

- Digits: the modified LeNet shipped with Caffe; discriminator of 3 fully connected layers (two
  with 500 ReLU units, then the output) (Sec. 5.1, p. 6).
- NYUD: VGG-16 initialised from ImageNet; discriminator of 1024, 2048 and output layers, ReLU on
  the first two (Sec. 5.2, p. 7).
- M_t is initialised from the pretrained M_s (Sec. 4, p. 5).

### Objective

- Source: cross-entropy of C(M_s(x_s)) against y_s (Eq. 1, p. 3).
- Discriminator: binary cross-entropy, source features as 1 and target features as 0 (Eq. 2, p. 3).
- Target encoder: the inverted-label GAN loss -E[log D(M_t(x_t))] (Eq. 7, Eq. 9, p. 5). No loss
  weights appear; the stages are optimised one after the other (p. 5).

### Training and compute

- NYUD: source fine-tuning for 20,000 iterations and adaptation for another 20,000, batch 128
  (Sec. 5.2, p. 7).
- Digits: iterations, batch size, optimiser and learning rate are not stated. Data: 2000 MNIST and
  1800 USPS images for MNIST↔USPS, the full training sets for SVHN→MNIST (Sec. 5.1, p. 6).
- Hardware and wall-clock time: not stated.

### Design choices

- Discriminative rather than generative base model, on the hypothesis that the parameters needed to
  generate images are irrelevant to classification (Sec. 4, p. 5; C7).
- Untied source and target weights for domain-specific feature extraction, made safe by
  initialising from and then freezing the source model (p. 5; C3). No ablation isolates this.
- GAN loss rather than minimax or domain confusion (Sec. 3.2, pp. 4-5; C1, C2). No ablation
  isolates this either: the compared methods differ in several choices at once (Table 1, p. 4).

## Assumptions

- A1: Unsupervised domain adaptation: labeled source samples and unlabeled target samples, both available in training; no target labels (Sec. 3, p. 3)
- A2: Source and target share one set of K classes (Sec. 3, p. 3)
- A3: Once the two feature distributions are matched, the source classifier applies to target features directly (Sec. 3, p. 3)
- A4: Matching the feature distributions with a domain discriminator does not send target inputs of one class onto source features of another (reader's inference, Sec. 3, p. 3)
- A5: The source-pretrained encoder is a good enough starting point on target inputs that adversarial updates from it don't settle in a degenerate solution (reader's inference, Sec. 4, p. 5)
- A6: The shifts are changes of appearance or sensing modality between datasets of single-digit images or cropped objects, scored as classification (reader's inference, Sec. 5, p. 6)
- A7: The NYUD numbers are measured on the same unlabeled target crops used for adaptation (2,401 of them) (reader's inference, Sec. 5.2, p. 7, Table 3, p. 8)
- A8: The NYUD base network is VGG-16 pretrained on ImageNet, and the depth images are HHA-encoded into three channels (Sec. 5.2, p. 7)

## Claims

- C1: With the minimax mapping loss (the negated discriminator loss) the discriminator can converge quickly early in training and the mapping's gradient vanishes; the inverted-label GAN loss has the same fixed points but gives the target mapping stronger gradients [] (Sec. 3.2, pp. 4-5, Eq. 6-7).
- C2: When both feature distributions are changing, the GAN loss leads to oscillation, because at the optimum the discriminator can flip the sign of its prediction [] (Sec. 3.2, p. 5).
- C3: Untied weights allow more domain-specific feature extraction, but a target model without labels may quickly learn a degenerate solution unless it is initialised and trained with care; ADDA initialises it from the source model and keeps the source model fixed [A1] (Sec. 4, p. 5).
- C4: MNIST→USPS accuracy (modified LeNet, 2000 source and 1800 target images): ADDA .894±.002, source only .752±.016, gradient reversal .771±.018, domain confusion .791±.005, CoGAN .912±.008 (higher than ADDA) [A1, A2, A3, A4, A5, A6] (Table 2, p. 7).
- C5: USPS→MNIST accuracy (same protocol): ADDA .901±.008, source only .571±.017, gradient reversal .730±.020, domain confusion .665±.033, CoGAN .891±.008 [A1, A2, A3, A4, A5, A6] (Table 2, p. 7).
- C6: SVHN→MNIST accuracy (full training sets): ADDA .760±.018, source only .601±.011, gradient reversal .739 (quoted from its paper), domain confusion .681±.003, CoGAN did not converge [A1, A2, A3, A4, A5, A6] (Table 2, p. 7).
- C7: Image generation is largely irrelevant to effective adaptation: ADDA is comparable to CoGAN on MNIST↔USPS with a much simpler model, and the authors could not train coupled generators that converge on SVHN and MNIST [A1, A2, A3, A4, A6] (Sec. 5.1, p. 6, Sec. 4, p. 5).
- C8: NYUD RGB (train split, 2,186 labeled crops) → HHA depth (val split, 2,401 unlabeled crops), 19 classes, VGG-16: accuracy rises from 13.9% (source only) to 21.1% with ADDA, against 46.8% when trained on target labels; the paper calls these average per-category accuracies [A1, A2, A3, A4, A5, A6, A7, A8] (Table 3, p. 8, Sec. 5.2, p. 7).
- C9: On NYUD the gain is uneven: counter rises from 2.9% to 44.7%, pillow falls from 58.7% to 29.7% and night stand from 3.9% to 2.0%, and bathtub, dresser and toilet stay at zero (the text says three classes with no correct target example before adaptation are not recovered) [A1, A2, A6, A7, A8] (Table 3, p. 8, Sec. 5.2, p. 7).
- C10: On NYUD the source-only model predicts pillow for most of the data, while ADDA predicts a much wider variety of classes and many of its mistakes are reasonable ones, such as chair against table [A6, A7, A8] (Fig. 5, p. 8, Sec. 5.2, pp. 7-8).
- C11: ADDA outperforms all competing approaches in 3 of the 4 domain shifts and all but one in the remaining shift [A1, A2, A3, A4, A5, A6, A7, A8] (Sec. 5, p. 6).
- C12: ADDA representations resemble features learned with target labels much more closely than unadapted features do [A1, A2, A6, A7, A8] (Sec. 6, p. 8).

## Implementation notes

- Which VGG-16 and LeNet layers feed the discriminator, and which layers of M_t are updated, are not stated; "encoder up to the classifier input, all layers updated" is a guess (source: assumption).
- Optimiser and learning rates are not stated for any experiment (source: assumption: reader searched pp. 6-7).
- The unweighted mean of the 19 per-class values in Table 3 is about 6.1% source only and 12.3% ADDA, while the "overall" column matches the instance-weighted accuracy (source: assumption: reader's computation from Table 3, p. 8).

## Limitations / open questions

- Internal inconsistency: the caption of Table 3 and the text call 13.9% → 21.1% average per-category accuracy, but the column is weighted by instance count (see Implementation notes) (Table 3, p. 8, Sec. 5.2, p. 7).
- Internal inconsistency: the text names only pillow and night stand as losing accuracy, but in Table 3 desk (4.1% → 2.5%) and door (4.7% → 2.3%) fall too (Table 3, p. 8, p. 7).
- The text says three classes have no correct target image before adaptation; the source-only row has seven zeros, of which three (bathtub, dresser, toilet) stay at zero (Table 3, p. 8).
- NYUD compares only source only, ADDA and train-on-target: no other adaptation method is run there, so "3 of 4 shifts" counts one without a competitor (reader's observation, Table 3, p. 8).
- What the ± values are (spread over how many runs) is not stated (Table 2, p. 7).
- Open question: the target encoder is adapted with no label signal at all; with many games whose class or action frequencies differ, how often does it settle on a confident but wrong alignment?

## Related

- related [[ganin2016domain]]: the gradient-reversal baseline; ADDA replaces the shared encoder and minimax loss with untied encoders and a GAN loss.
- related [[long2015adaptation]]: aligns feature distributions with a kernel discrepancy (MMD) and shared convolutional layers instead of an adversary.
- related [[bendavid2010theory]]: its target-error bound carries the joint error of the best hypothesis, which A4 takes to stay small after alignment.
- related [[johansson2019support]]: shows that a domain-invariant representation with low source error can still have high target error.
- related [[zhao2019invariant]]: shows that matching feature distributions can force target error up when label distributions differ, the failure ADDA's A4 assumes away.
- related (our setting, untested): freeze the policy head and adapt only the frame encoder to a new game or renderer from its unlabeled frames; risk that action frequencies differ across games.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
