---
id: chen2020contrastive
title: A Simple Framework for Contrastive Learning of Visual Representations
authors: [Ting Chen, Simon Kornblith, Mohammad Norouzi, Geoffrey Hinton]
year: 2020
venue: ICML 2020
url: https://arxiv.org/abs/2002.05709
arxiv: 2002.05709
doi:
pdf_sha256: e1b10db76adeb0d21a014b9abcf42f6a6af928540c223f010fa1d8c293d9d105
tags: [contrastive-learning, self-supervised, simclr, data-augmentation, imagenet]
area: representation-learning
area2:
status: read
read: 2026-12-08
---

# A Simple Framework for Contrastive Learning of Visual Representations

## TL;DR

SimCLR contrasts two augmented views of an image against the rest of the batch (NT-Xent on an MLP
head), with no memory bank. Composed augmentations, the head, large batches and long training
matter; linear probes on ImageNet reach 76.5% top-1 with ResNet-50 (4×).

## Problem

Self-supervised visual methods relied on heuristic pretext tasks, specialised architectures or
memory banks, and it was unclear which components make contrastive prediction learn good
representations (Sec. 1, pp. 1-2).

## Method

### Setup

- Unlabelled images; two augmented views of one image are a positive pair. Pretraining on ImageNet
  ILSVRC-2012, some on CIFAR-10 (Sec. 2.1, Sec. 2.3, pp. 2-3).
- Evaluation: linear classifier on frozen features (linear evaluation), fine-tuning with 1% or 10%
  of labels, and transfer to 12 datasets (Sec. 2.3, Sec. 6, p. 3, pp. 7-8).

### Architecture and sizes

- Encoder f: a ResNet, h = f(x) taken after average pooling (2048-d for ResNet-50, Fig. 8); widths
  1×, 2×, 4× (24, 94, 375 M parameters) (Sec. 2.1, Table 6, p. 2, p. 7).
- Projection head g: one hidden layer with ReLU, output 128-d in the default setting; discarded
  after pretraining, h is used downstream (Sec. 2.1, Sec. 2.3, pp. 2-3).
- Default augmentation: random crop and resize to 224×224 (area 0.08-1.0, aspect 3/4-4/3) with
  flip, colour distortion (jitter with probability 0.8, grayscale 0.2, strength 1) and Gaussian
  blur with probability 0.5 (App. A, pp. 12-13).

### Objective

- NT-Xent: for positive pair (i, j) among 2N views,
  −log exp(sim(z_i, z_j)/τ) / Σ_{k≠i} exp(sim(z_i, z_k)/τ), sim = cosine similarity, averaged over
  both orders of every pair (Eq. 1, Alg. 1, pp. 2-3).
- Negatives are the other 2(N−1) views in the batch; none are sampled separately (Sec. 2.1, p. 2).

### Training and compute

- LARS, learning rate 0.3 × BatchSize/256 (4.8 at the default 4096), weight decay 1e-6, 10-epoch
  linear warmup then cosine decay without restarts; default 100 epochs (Sec. 2.3, p. 3).
- Batch sizes 256-8192 (up to 32K in App. B.1); 32-128 TPU cores; ResNet-50 at batch 4096 for 100
  epochs takes about 1.5 h on 128 TPU v3 cores (Sec. 2.2, footnote 2, p. 3).
- Batch-norm mean and variance are aggregated over all devices ("global BN") (Sec. 2.2, p. 3).
- Headline comparisons train 1000 epochs (Sec. 6, p. 7).

### Design choices

- Compose augmentations, crop with colour distortion above all (C3, C4).
- Stronger colour distortion than supervised training uses (C5).
- A nonlinear head, and use the layer before it (C6, C7).
- Cosine similarity with a tuned temperature, and cross-entropy over logistic or margin losses
  (C8, C9).
- Large batches and long training (C10); global BN so the model cannot exploit local batch
  statistics to solve the task (Sec. 2.2, p. 3).
- In-batch negatives rather than a memory bank (Sec. 2.2, p. 3).

## Assumptions

- A1: Pretraining is on unlabelled ImageNet ILSVRC-2012 (Sec. 2.3, p. 3).
- A2: Representation quality is judged by classification: a linear classifier on frozen h, with
  test accuracy as proxy, unless a claim says fine-tuning (Sec. 2.3, p. 3).
- A3: The encoder is a ResNet (ResNet-50 unless stated) trained from scratch (Sec. 2.3, p. 3).
- A4: The default pretraining setting holds except where a claim varies it: NT-Xent, 128-d MLP head,
  LARS, batch 4096, 100 epochs, crop + colour distortion + blur (Sec. 2.3, p. 3).
- A5: Negatives come from the same batch and batch-norm statistics are shared across devices
  (Sec. 2.2, p. 3).
- A6: The downstream task does not need the information the augmentations make the loss invariant
  to, such as colour or orientation (reader's inference, Sec. 4.2, p. 6).
- A7: Transfer is measured on 12 natural-image classification datasets with hyperparameters tuned
  per model and dataset (Sec. 6, App. B.8, p. 8, pp. 17-18).

## Claims

- C1: Pretrained on ImageNet at 224 px for 1000 epochs and linearly evaluated on it, SimCLR reaches
  top-1 / top-5 69.3 / 89.0% with ResNet-50, 74.2 / 92.0% with ResNet-50 (2×) and 76.5 / 93.2% with
  ResNet-50 (4×); earlier methods reach at most 63.8% on ResNet-50 and 71.5% elsewhere, and the 4×
  figure matches a supervised ResNet-50 (1×) [A1, A2, A3, A4, A5, A6] (Table 6, Sec. 6, p. 1, p. 7).
- C2: Pretrained on unlabelled ImageNet and fine-tuned on 1% / 10% of its labels, top-5 is 75.5 /
  87.8% (ResNet-50), 83.0 / 91.2% (2×) and 85.8 / 92.6% (4×), against a supervised baseline's 48.4 /
  80.4% and CPC v2's 77.9 / 91.2% (ResNet-161); top-1 is 48.3 / 65.6, 58.5 / 71.7 and 63.0 / 74.4,
  where CPC v2's 52.7 / 73.1 beats the 1× model at both fractions and the 2× at 10% [A1, A3, A4, A5,
  A6] (Table 7, Table B.4, p. 7, p. 15).
- C3: With ResNet-50 pretrained on ImageNet and augmentations applied to one branch only (after a
  random crop and resize applied to both), no single transformation suffices although the model can
  almost perfectly identify positives: the single-transform linear top-1 is 33.1 (crop), 25.6
  (cutout), 18.8 (colour), 9.8 (noise), 4.0 (Sobel), 2.6 (blur) and 2.6% (rotate), and composing
  crop with colour distortion is best (56.3% / 55.8% in the two orders) [A1, A2, A3, A4, A6] (Fig.
  5, Sec. 3.1, pp. 4-5).
- C4: The authors conjecture crop alone fails because crops of one image share a colour histogram,
  which suffices to tell images apart; they show histograms with and without colour distortion, not
  an accuracy test of the shortcut [A1, A6] (Sec. 3.1, Fig. 6, p. 5).
- C5: On ImageNet, stronger colour distortion raises ResNet-50 linear top-1 (strength 1/8, 1/4, 1/2,
  1: 59.6, 61.0, 62.6, 63.2%; 64.5% with blur added; AutoAugment 61.1%), while a supervised
  ResNet-50 trained 90 epochs does not gain and mostly loses (77.0, 76.7, 76.5, 75.7, 75.4;
  AutoAugment 77.1) [A1, A2, A3, A4, A5, A6] (Table 1, Sec. 3.2, p. 5).
- C6: ImageNet linear evaluation of ResNet-50 with a nonlinear head is about 3% better than with a
  linear head, with similar results at any head output dimension from 32 to 2048, and more than 10%
  better than with no head (measured only at 2048-d, where z = h) [A1, A2, A3, A4, A5, A6] (Fig. 8,
  Sec. 4.2, p. 6).
- C7: With ResNet-50 pretrained on ImageNet, the layer h before the head is more than 10% better
  than z = g(h) after it; h keeps more about the applied transformation than g(h) of equal width:
  MLP accuracy for colour vs grayscale 99.3 vs 97.4 (chance 80), rotation 67.6 vs 25.6 (25),
  original vs corrupted 99.5 vs 59.6 (50), original vs Sobel 96.6 vs 56.3 (50) (for the last three,
  rotation, noise or Sobel was also added during pretraining); the authors conjecture the loss
  discards information because z is trained to be invariant [A1, A2, A3, A4, A5] (Table 3, Sec. 4.2,
  p. 6).
- C8: After tuning each loss, ResNet-50 ImageNet linear top-1 is 50.9 (margin triplet), 51.6
  (NT-Logistic), 57.5 and 57.9 (the same with semi-hard negative mining) and 63.9% (NT-Xent), all
  with ℓ2 normalisation and negatives from one view [A1, A2, A3, A4, A5] (Table 4, Sec. 5.1, App.
  B.10, pp. 6-7, p. 19).
- C9: NT-Xent needs ℓ2 normalisation and a suitable temperature: ResNet-50 ImageNet linear top-1 is
  59.7, 64.4, 60.7, 58.0% at τ = 0.05, 0.1, 0.5, 1 with normalisation, and 57.2, 57.0% for dot
  products at τ = 10, 100, which have higher contrastive-task accuracy (91.7, 92.1% against
  59.1-90.5%) but worse representations [A1, A2, A3, A4, A5] (Table 5, Sec. 5.1, p. 7).
- C10: Larger batches help most with few epochs: ResNet-50 ImageNet linear top-1 with linear
  learning-rate scaling is 57.5 vs 64.8% at batch 256 vs 8192 after 100 epochs and 66.6 vs 69.0%
  after 800; the gaps shrink or disappear with more steps (batches randomly resampled), and the
  authors credit the extra negatives [A1, A2, A3, A4, A5] (Fig. 9, Table B.1, Sec. 5.2, p. 7, p.
  13).
- C11: Square-root learning-rate scaling (0.075 × sqrt(BatchSize)) with LARS helps small batches and
  short ImageNet runs (batch 256, 100 epochs: 62.8 against 57.5%) and leaves batch 4096 about
  unchanged; under it, gains seem to saturate at batch 8192 (tested to 32K) while longer training
  (to 3200 epochs) still helps significantly [A1, A2, A3, A4, A5] (App. B.1, Table B.1, p. 13).
- C12: On ImageNet linear evaluation, deeper and wider ResNets help, and the gap between supervised
  and linearly evaluated self-supervised models shrinks as the model grows, so unsupervised learning
  benefits more from size (self-supervised points at 100 or 1000 epochs against supervised at 90)
  [A1, A2, A3, A4, A5] (Fig. 7, Sec. 4.1, p. 5).
- C13: ImageNet-pretrained and fine-tuned on all ImageNet labels (broader augmentation set in
  pretraining), ResNet-50 (4×) reaches 80.4 / 95.4% top-1 / top-5 against 78.4 / 94.2% from scratch
  with crop and flip, and 2× also beats scratch (79.1 / 94.8 vs 77.8 / 93.9); ResNet-50 (1×) gains
  nothing [A1, A3, A4, A5] (App. B.2, Table B.2, p. 14).
- C14: Adding Sobel, equalize, solarize and motion blur to the default policy raises 1000-epoch
  ImageNet linear top-1 to 70.0, 74.4 and 76.8% (1×, 2×, 4×) [A1, A2, A3, A4, A5, A6] (App. B.2, p.
  14).
- C15: Transfer of ImageNet-pretrained ResNet-50 (4×), fine-tuned: SimCLR is significantly better
  than the supervised baseline on 5 of 12 datasets, worse on 2 (Pets, Flowers) and tied on 5
  (permutation test over test images, not over training runs); with a linear classifier, by the bold
  marks, SimCLR alone is best on 4, supervised alone on 5, tied on 3 [A1, A3, A4, A5, A6, A7] (Table
  8, App. B.8, Sec. 6, p. 8, p. 17).
- C16: With ImageNet-pretrained standard ResNet-50 the supervised baseline keeps a clear advantage
  in transfer: higher linear accuracy on all 12 datasets, and the authors say fine-tuning too on
  most (see Limitations for the count) [A1, A3, A4, A5, A6, A7] (Table B.5, App. B.8, pp. 17-18).
- C17: On CIFAR-10 (ResNet-50 with 3×3 stem, no blur, colour strength 0.5) linear evaluation reaches
  94.0% (batch 1024) against 95.1% supervised; after more than 300 epochs τ = 0.5 is best of {0.1,
  0.5, 1.0} at every batch size, while τ = 0.1 improves as batches grow [A2, A5, A6] (App. B.9, Fig.
  B.7, Fig. B.8, pp. 18-19).
- C18: No single design choice explains SimCLR's lead over earlier methods; the composition does,
  and the framework differs from supervised ImageNet training only in augmentation, the nonlinear
  head and the loss [A1, A2, A3] (Sec. 7, Sec. 8, pp. 8-9).
- C19: Removing the random flip lowers 100-epoch ResNet-50 ImageNet linear top-1 from 64.5 to 63.4%,
  and removing blur gives 63.2% [A1, A2, A3, A4, A5] (App. A, pp. 12-13).

## Implementation notes

- The temperature of the default ImageNet setting is not stated; Table 5 finds 0.1 best among
  0.05, 0.1, 0.5, 1 (source: Table 5, p. 7).
- Linear evaluation: Nesterov momentum 0.9, batch 4096, learning rate 0.1 × BatchSize/256 (1.6),
  90 epochs, no regularisation, random crop and flip; test on a 224 centre crop of a 256 resize.
  Training the head alongside pretraining behind a stop-gradient performs similarly
  (source: App. B.6, p. 15).
- Fine-tuning on subsets: the same optimiser, learning rate 0.05 × BatchSize/256 (0.8), 60 epochs
  at 1% (about 12.8 images per class), 30 at 10% (source: App. B.5, Sec. 6, p. 8, p. 15).
- Blur: σ uniform in [0.1, 2.0], kernel 10% of the image side (source: App. A, p. 13).
- Supervised transfer baselines use the same augmentations and 1000 epochs (source: App. B.8, p.
  17).

## Limitations / open questions

- The paper's appendix prose says supervised ResNet-50 beats SimCLR on 10 of 12 datasets when
  fine-tuned; the table has supervised numerically higher on 9 and SimCLR on 3 (CIFAR10, Birdsnap,
  Aircraft), with supervised alone bold on 6 (App. B.8, Table B.5, pp. 17-18).
- App. B.8 gives a supervised ResNet-50 76.3% against 69.3% self-supervised, then calls the gap 6.8%
  (it is 7.0) (pp. 17-18).
- Supervised comparisons in Fig. 7 use 90 epochs; the paper reports no significant benefit from
  training supervised ResNets longer (App. B.3, Table B.3, p. 14).
- The significance test ignores run-to-run variation (App. B.8, p. 17); Fig. 9 bars are single runs
  (Fig. 9, p. 7).
- Whether contrastive methods succeed through mutual information or the loss's form is left open
  (Sec. 7, p. 8).
- Open question: every augmentation finding is for natural images and class labels; which
  invariances are harmless for control from game frames (colour and position may be the signal)
  is untested here (A6).

## Related

- extends [[vandenoord2019contrastive]]: uses a normalised, temperature-scaled form of the InfoNCE
  loss on two views, and drops CPC's patch grid and autoregressive context network.
- related [[srinivas2020curl]]: contrastive instance discrimination on augmented views for pixel
  RL.
- related [[khosla2020supervised]]: supervised contrastive loss, compared against SimCLR.
- related [[zakka2021xirl]]: uses SimCLR as a pretraining baseline for reward learning from video.
- related [[he2021masked]]: masked reconstruction instead of augmentation-based contrast.
- related [[oquab2024dinov2]]: a later self-supervised ViT pipeline.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
