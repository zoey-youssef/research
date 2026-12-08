---
id: raghu2017svcca
title: "SVCCA: Singular Vector Canonical Correlation Analysis for Deep Learning Dynamics and Interpretability"
authors: [Maithra Raghu, Justin Gilmer, Jason Yosinski, Jascha Sohl-Dickstein]
year: 2017
venue: NIPS 2017
url: https://arxiv.org/abs/1706.05806
arxiv: 1706.05806
doi:
pdf_sha256: 9e243daf1ca56bba04721ee129f92cf5f5faa25d0a0dba88b76a76d82ec01f0a
tags: [representation-similarity, svcca, cca, training-dynamics, freeze-training, compression, interpretability]
area: representation-learning
area2:
status: read
read: 2026-12-08
---

# SVCCA: Singular Vector Canonical Correlation Analysis for Deep Learning Dynamics and Interpretability

## TL;DR

SVCCA compares two sets of neurons by SVD (keeping 99%) then canonical correlation analysis, giving
a similarity score. On CIFAR-10 networks it finds that few directions carry a layer's accuracy, that
layers broadly converge from the bottom up, and motivates freezing lower layers during training.

## Problem

Comparing learned representations across layers, networks and training time needs a measure that
does not depend on neurons lining up one to one; earlier work matched neurons by permutation or
trained auxiliary networks (Sec. 1, Sec. 4.1, p. 1, p. 6).

## Method

### Setup

- A neuron is the vector of its outputs over a fixed dataset of m inputs (from training or
  validation data), and a layer is the subspace its neuron vectors span (Sec. 2, pp. 2-3).
- Inputs: two sets of neurons (any layers, networks or checkpoints) on the same data. Outputs:
  pairs of aligned directions with correlations ρ_i, plus the SVD directions and singular values
  (Sec. 2, p. 3).
- Data: mostly CIFAR-10 with random translations; a toy regression (1-D input, 4-D output); an
  ImageNet ResNet for class sensitivity; a stacked LSTM on Penn Treebank language modelling
  (Sec. 1, Sec. 4.3, App. G, p. 2, p. 6, p. 17).

### Architecture and sizes

- Step 1: SVD of each neuron set, keeping the smallest number of directions whose singular values
  sum to at least 99% of their total (Sec. 2, App. A, p. 3, p. 11).
- Step 2: CCA on the two reduced sets, finding linear maps that maximise correlations (Sec. 2,
  App. A, p. 3, p. 11).
- Similarity: the mean correlation, (1 / min(m1, m2)) Σ ρ_i, with m1 and m2 the layer sizes
  (Eq. 1, Sec. 4.1, p. 6).
- Convolutions: the same layer across checkpoints or seeds is compared as c vectors of length
  h·w·d (d examples); different layers as h·w·c neurons of length d (Sec. 3, p. 5).
- DFT speed-up: take each channel's 2-D discrete Fourier transform, then work block by block on the
  block-diagonal covariance (Sec. 3.1, App. C.5, p. 5, p. 15).
- CIFAR-10 networks: a convnet (conv-conv-bn-pool-conv-conv-conv-bn-pool-fc-bn-fc-bn-out) and a
  residual network (conv, three stacks of ten blocks, bn, fc) (footnote 1, p. 2). The probed layers
  p2, fc1, fc2 have 4096, 512 and 256 neurons (Fig. 2, p. 4).
- Toy net: four hidden layers of 200 (Fig. 1, p. 2).

### Objective

- CCA maximises a^T Σ_XY b / (sqrt(a^T Σ_XX a) sqrt(b^T Σ_YY b)), solved as an eigenvalue problem
  (App. A, p. 11).

### Training and compute

- Network training settings, dataset sizes used for the activations and compute are not stated.
  Freeze Training curves are averaged over ten runs (Fig. 5, p. 7).

### Design choices

- SVD before CCA, so that noise directions are removed and CCA coefficients of a mostly-noise layer
  are not confused with those of a layer with many useful directions (C5) (Sec. 2.1, App. B, p. 4,
  pp. 11-12).
- CCA for invariance to affine transforms, so different layers and architectures can be compared
  without a natural alignment (C1) (Sec. 2.1, p. 4).
- DFT preprocessing, which preserves CCA up to a rotation, to make convolutional comparisons
  affordable (C6) (Sec. 3.1, App. C, p. 5, p. 13).
- Freeze Training: freeze each convnet layer after the fraction (layer number / number of layers)
  of training time, each residual block after (block number / number of blocks) (C10)
  (Sec. 4.2, p. 6).

## Assumptions

- A1: both neuron sets are evaluated on the same finite dataset, and the similarity is relative to
  that data (Sec. 2, p. 2)
- A2: SVD truncation at 99% separates the important directions from noise (Sec. 2, App. A, p. 3,
  p. 11)
- A3: the networks are the paper's supervised CIFAR-10 convnet and ResNet with random-translation
  augmentation (Sec. 1, p. 2)
- A4: every layer below the compared ones is convolution or pooling with circular boundary
  conditions (Sec. 3.1, p. 5)
- A5: the image dataset contains all translations of its images (Def. 1 and the second condition of
  the theorem) (Sec. 3.1, p. 5)
- A6: the important directions are found by comparing two networks trained from different
  initialisations, or a layer against the logits (Sec. 2.1, App. F, p. 4, p. 17)

## Claims

- C1: SVCCA compares two representations invariantly to affine transforms (so across layers and
  networks) and is quick to compute; the invariance comes from CCA [A1] (Abstract, Sec. 2.1, App. B, p. 1, p. 4, p. 11)
- C2: SVCCA is a subspace method with no preference for neuron-aligned representations, and its top
  directions matter far more to the network than neuron axes: on the CIFAR-10 convnet the first 25
  directions give nearly the accuracy of all 512 neurons of a fully connected layer, with no
  retraining, while random or max-activation neurons need far more
  [A1, A2, A3, A6] (Sec. 2.1, Fig. 2a, pp. 3-4)
- C3: At least some useful directions are distributed over neurons: 100 fc1 neurons cannot keep the
  accuracy of the first 20 SVCCA directions, suggesting each spreads over 5 or more neurons on
  average [A1, A2, A3, A6] (Sec. 2.1, Fig. 2b, p. 4)
- C4: Trained layers have an intrinsic dimensionality below their width, in some cases showing
  needless over-parameterisation [A1, A2, A3, A6] (Abstract, Sec. 1, p. 1)
- C5: CCA alone can give identical coefficients for a layer that is 50 useful directions plus 150
  noise and one with 200 useful ones of which 50 match; SVD first distinguishes them
  [A2] (App. B, pp. 11-12)
- C6: With a translation-invariant image dataset and circular convolutions, the covariance of
  DFT-transformed channels is block diagonal with c×c blocks, allowing exact SVCCA block by block,
  at about k n log n + n^2 k^2.5 for the covariance instead of (k n^2)^2.5 for k channels of n×n
  [A1, A4, A5] (Thm. 1, Sec. 3.1, App. C, p. 5, p. 15)
- C7: Networks broadly converge bottom up: layers near the input settle into their final
  representation first, except the very top layers, in both the CIFAR-10 convnet and ResNet
  [A1, A2, A3] (Sec. 4.1, Sec. 4.2, Fig. 4, App. D, p. 6, p. 7, p. 16)
- C8: Batch-norm layers have nearly perfect similarity to the layer before them, from scaling
  invariance; the ResNet matrix shows stripes because skip connections make layers similar to
  earlier ones [A1, A2, A3] (Fig. 4, p. 7)
- C9: A stacked LSTM trained on Penn Treebank language modelling also converges bottom up: lower
  layers reach their final representation faster [A1, A2] (Sec. 5, App. G, p. 8, p. 17)
- C10: Freeze Training, freezing lower layers progressively, saves their gradient and update
  computation and appears to help generalisation: test accuracy is higher than normal training for
  both CIFAR-10 networks (curves averaged over ten runs) [A3] (Sec. 4.2, Fig. 5, pp. 6-7)
- C11: CCA similarity (DFT form) between class logits and layers of an ImageNet ResNet reflects class
  semantics: firetruck differs clearly from two pairs of similar-looking dog breeds, greater
  sensitivity to it appears in lower layers, and each pair's curves stay close [A1, A4, A5]
  (Sec. 4.3, Fig. 6, p. 6, p. 8)
- C12: Lower layers of a CIFAR-10 ResNet and convnet are noticeably similar and higher ones less so;
  the highest ResNet layers are least similar to the convnet's lower layers
  [A1, A3, A4, A5] (Sec. 4.4, Fig. 7, pp. 7-8)
- C13: Two initialisations of the same CIFAR-10 convnet converge to similar first and last layers,
  with middle layers differing [A1, A2, A3] (App. E, p. 16)
- C14: Projecting the weights onto the top k SVCCA directions of an n-neuron layer reduces its
  parameters and inference cost to about k/n of the original (the paper's "by a factor ∼ k/n"), and
  top layers can be compressed one after another, in one case each to 0.35 of its size, hardly
  affecting accuracy; directions found against the logits do better than those from two networks
  [A1, A2, A3, A6] (Sec. 4.4, App. F, pp. 7-8, p. 17)
- C15: In a toy regression, two networks from different seeds have very different most-active neurons
  but nearly identical top SVCCA directions (up to sign), and 30 directions of 200 reproduce an
  output very similar to the full layer's [A1, A2, A6] (Fig. 1, Fig. 3, p. 2, p. 5)

## Implementation notes

- Keep directions up to 99% of the sum of singular values, as App. A writes it; the main text calls
  this 99% of the variance, which would use squared singular values (source: App. A, Sec. 2, p. 3,
  p. 11).
- Centre each neuron's activations before SVD and CCA. The paper does not say to; its covariance
  form of CCA implies it for CCA only (source: assumption, App. A, p. 11).
- Whether the denominator min(m1, m2) in Eq. 1 counts neurons before or after truncation is
  unclear; correlations exist for min(m1', m2') directions (source: Eq. 1, Sec. 2, p. 3, p. 6).
- Fig. 4's colour bar is labelled "Weighted SVCCA", but no weighting is defined (source: Fig. 4,
  p. 7).
- Code: https://github.com/google/svcca (source: arXiv listing comment).
- Compression read off Fig. App.5: with the five top layers at 0.35 (logit directions) test accuracy
  goes from about 0.856 to about 0.845 and train accuracy from about 0.98 to 0.92; at 0.22 test
  falls to about 0.825 (source: App. F, p. 17).
- Freeze Training read off Fig. 5: final test accuracy about 0.87 against 0.86 (convnet) and 0.88
  against 0.865 (ResNet) (source: Fig. 5, p. 7).

## Limitations / open questions

- The DFT result needs a translation-invariant dataset and circular boundaries; the paper reports
  only approximate diagonality for raw ImageNet (Sec. 3.1, App. C, p. 5, p. 13).
- The paper does not say that the networks of Fig. 6-7 use circular boundaries or that their data
  contain all translations, the two conditions of the DFT theorem (Sec. 3.1, Sec. 4.3, p. 5, p. 6).
- Appendix B is headed as a proof of orthonormal and scaling invariance but argues the orthonormal
  case only; nothing is proved for the truncation step, and [[kornblith2019similarity#C3]] states
  SVCCA is invariant to invertible maps only if the retained subspace is unchanged (App. B, p. 11).
- The paper's own Fig. 4 caption reports a slight drop in similarity across batch norm because it
  changes which SVD directions capture 99% (Fig. 4, p. 7).
- [[kornblith2019similarity#C5]] reports that SVCCA identifies corresponding layers across
  initialisations at 15.1% at best, against 99.3% for linear CKA (a different network, Tiny-10).
- Internal inconsistency: in Fig. 2a the max-activation baseline for fc2 is close to SVCCA, so the
  need for far more directions shows for p2, not for every layer tested (Fig. 2a, p. 4).
- Open question (reader): a high mean correlation over directions weights a tiny-variance direction
  like a large one, and it does not say whether a given variable is decodable from either layer.
- Open question (reader): no seeds or error bars for the similarity plots, and no baseline of the
  similarity two random networks would give at each layer, apart from the 0% training panel of
  Fig. 4, which compares to the same network's final layers.

## Related

- related [[alain2017probes]]: probes layers with trained linear classifiers, which this paper calls
  costlier than SVCCA for comparing every layer over training.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
