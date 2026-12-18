---
id: cohen2016group
title: "Group Equivariant Convolutional Networks"
authors: [Taco S. Cohen, Max Welling]
year: 2016
venue: ICML 2016
url: https://arxiv.org/abs/1602.07576
arxiv: 1602.07576
doi:
pdf_sha256: f99aa84fcd750c5f99ce700c635a2128cd741142d3df96d9794645c9cb199570
tags: [equivariance, symmetry, convolution, weight-sharing, sample-efficiency]
area: representation-learning
area2: generalization
status: read
read: 2026-12-17
---

# Group Equivariant Convolutional Networks

## TL;DR

Generalises convolution from translations to discrete groups with 90° rotations and reflections
(p4, p4m). Replacing planar layers at about equal parameter count cuts error on rotated MNIST
(5.03% to 2.28%) and CIFAR-10 (ResNet44: 9.45% to 6.46%).

## Problem

Convolutional weight sharing exploits translation symmetry only: feature maps shift with the
input, but do not transform predictably under rotation or reflection, so a network must learn
rotated copies of its filters (Sec. 1, p. 1, Sec. 5, p. 5).

## Method

### Setup

- A layer Φ is equivariant if transforming the input and then applying Φ equals applying Φ and
  then transforming the output; invariance is the special case where the output transform is the
  identity (Sec. 2, Eq. 1, p. 2).
- Groups used: p4 (integer translations and 90° rotations) and p4m (p4 plus mirror reflections)
  on the square pixel grid (Sec. 4, p. 3).
- Data: rotated MNIST (10,000 train, 2,000 validation, 50,000 test) and CIFAR-10 (40k/10k/10k,
  32×32), plain and with flips and small translations (CIFAR10+) (Sec. 8, pp. 7-8).

### Architecture and sizes

- First layer: correlate the image with each filter at every group element (translation and
  rotation or reflection), giving a feature map that is a function on the group; later layers
  correlate over the whole group, with filters that are also functions on the group (Sec. 6,
  Eq. 10, Eq. 11, p. 5).
- Implementation: transform the filter bank (a fixed permutation of filter entries, using a
  precomputed index), then run an ordinary planar convolution (Sec. 7, Eq. 18, pp. 6-7).
- Pointwise nonlinearities commute with the group action; pooling over cosets of a subgroup
  gives invariance to it (Sec. 6, pp. 5-6).
- Bias and batch-norm scale are shared per group feature map; residual sums stay equivariant
  (Sec. 6, p. 5).
- Z2CNN baseline: 7 layers of 3×3 (4×4 last), 20 channels, ReLU, batch norm, dropout, max
  pooling after layer 2. P4CNN divides the filters by 2, drops dropout and max-pools over
  rotations after the last convolution (Sec. 8, p. 7).
- CIFAR: All-CNN-C and ResNet44 (k = 32, 64, 128; 11, 23, 45 for p4m); filters divided by 2
  for p4 and about 3 (√8) for p4m to keep parameters about equal (Sec. 8, pp. 7-8).

### Objective

- Standard classification training; no extra loss (reader's reading of Sec. 8).

### Training and compute

- Rotated MNIST: Adam, architecture chosen on validation (Sec. 8, p. 7).
- ResNets: SGD, learning rate 0.05, momentum 0.9, divided by 10 at epochs 50, 100 and 150, 300
  epochs; All-CNN follows its original recipe (Sec. 8, p. 8).
- Compute and wall-clock time: not stated beyond the claim that overhead is negligible (C7).

### Design choices

- Keep rotation information through the depth rather than pooling it away early (C2).
- Keep parameters equal by narrowing each layer, so the internal representation grows (C3).
- Filter transformation as indexing, so existing fast planar convolutions are reused (C7).

## Assumptions

- A1: The group is discrete and small enough to enumerate all its transformations (Sec. 9, p. 8).
- A2: The group acts as a symmetry of the pixel grid: translations, 90° rotations and mirrorings
  (Sec. 4, p. 3).
- A3: The task is image classification whose labels are unchanged, at least partly, under the
  group's transformations (reader's inference, Sec. 1, p. 1).

## Claims

- C1: A G-convolution layer is equivariant to its group, as are pointwise nonlinearities,
  pooling and (with per-feature-map parameters) batch norm and residual sums, so layers stack to
  any depth; ordinary convolution is equivariant to translation but not to rotation [A1, A2]
  (Sec. 5, Sec. 6, pp. 4-6).
- C2: On rotated MNIST, pooling over rotations after every layer (3.21% test error) beats the
  planar Z2CNN (5.03%) but is significantly worse than P4CNN, which keeps orientation through
  the depth (2.28%) [A1, A2, A3] (Table 1, Sec. 8, p. 7).
- C3: P4CNN almost halves the previous best error on rotated MNIST (2.28% against 3.98%) at about
  the parameter count of the planar baseline [A1, A2, A3] (Table 1, Sec. 8, p. 7).
- C4: On CIFAR-10 at about equal parameters, All-CNN error goes 9.44 (planar, 1.37M), 8.84 (p4,
  1.37M), 7.59 (p4m, 1.22M), and ResNet44 9.45 (planar, 2.64M) to 6.46 (p4m, 2.62M) [A1, A2, A3]
  (Table 2, p. 8).
- C5: With flips and translations added (CIFAR10+), the same five go 8.86, 7.67, 7.04, 5.61,
  4.94: augmentation consistently improves the p4 and p4m CNNs and they keep their lead; the authors
  say G-CNNs benefit from augmentation as convolutional networks do, as long as it comes from a group
  larger than G [A1, A2, A3] (Table 2, Sec. 8, Sec. 9, p. 8).
- C6: A 26-layer wide ResNet with augmentation reaches 4.19% with p4m against 5.27% planar,
  which with 7.2M parameters is comparable to a reported 4.17% from a 36.5M-parameter wide ResNet
  [A1, A2, A3] (Sec. 8, p. 8).
- C7: For p4 and p4m the cost is about that of a planar convolution with a filter bank of the
  expanded size; the filter transformation itself is negligible [A1, A2] (Sec. 7, p. 6).
- C8: Full symmetry of the data is not needed for a gain: CIFAR objects mostly appear upright,
  yet accuracy rises substantially [A1, A2] (Sec. 9, p. 8).

## Implementation notes

- The filter array has shape K_l × K_(l-1) × S_(l-1) × n × n, with S = 1, 4 or 8 for Z², p4,
  p4m; the transformed bank is reshaped to S_l·K_l × S_(l-1)·K_(l-1) × n × n for a planar
  convolution (source: Sec. 7, pp. 6-7).
- The backward pass of the filter permutation sums gradients into the source cells and needs
  atomic adds on a GPU, or a precomputed permutation matrix instead (source: App. B, p. 11).
- At equal parameters a p4m layer has an orientation axis of 8 and about √8 ≈ 2.8 times fewer
  channels, so about 8/√8 ≈ 2.8 times the activations of the planar layer (source: assumption, the
  reader's arithmetic from Sec. 8).

## Limitations / open questions

- Reader's observation: p4m already contains the horizontal flips, and both groups the integer
  translations, which sits uneasily with the authors' "larger than G" condition in C5.
- Only discrete groups; continuous ones are hard to approximate equivariantly, and enumerating a
  large group may not be feasible (Sec. 9, p. 8).
- Table 1 prints standard deviations of 0.0004 to 0.0020 across seeds without the number of seeds
  (Table 1, p. 7).
- Open question: in a game, rotating or mirroring the screen changes what each direction button
  does; a policy would need action outputs that permute with the input, which the paper (only
  invariant class labels) does not treat.

## Related

- related [[geirhos2019imagenettrained]]: the other route to a chosen invariance, through the
  training data (texture) where this builds it into the layers.
- related [[kostrikov2021augmentation]]: augmentation gets invariance statistically in pixel RL;
  this gets equivariance by construction.
- related [[locatello2020slot]]: builds in permutation symmetry over slots, as this does over
  rotations and reflections.
- related [[huang2020modular]]: another architectural sharing of weights across a structure.
- related (our setting): a mirror-equivariant (left-right) network is the one case that plausibly
  fits vertical shooters, with left and right actions swapped; rotations do not fit (gravity,
  scroll direction, HUD). The filter transform is a fixed index permutation, a small GPU kernel.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
