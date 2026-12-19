---
id: kondor2018equivariance
title: "On the Generalization of Equivariance and Convolution in Neural Networks to the Action of Compact Groups"
authors: [Risi Kondor, Shubhendu Trivedi]
year: 2018
venue: ICML 2018
url: https://proceedings.mlr.press/v80/kondor18a.html
arxiv: 1802.03690
doi:
pdf_sha256: 7f454ca24a78f68e3f0339549651cb54fba651fb90912bb3ee1da447310e2f01
tags: [theory, equivariance, group-convolution, representation-theory]
area: maths-foundations
area2: representation-learning
status: read
read: 2026-12-17
---

# On the Generalization of Equivariance and Convolution in Neural Networks to the Action of Compact Groups

<!-- Read: the proceedings paper (9 pages) and its supplement kondor18a-supp.pdf (5 pages, sha256
897795612c1330ab3b1d78ab2af74d7744c085df9cb367996faf243645607011). "App. N" below is section N
of the supplement; page numbers are the main paper's. -->

## TL;DR

States that a network on quotient spaces of a compact group is equivariant exactly when each linear
layer is a group convolution; "if" is proved, the "only if" proof has a gap (see Limitations).
A CNN's translations are the familiar case; a general recipe, with no experiments.

## Problem

A CNN shifts its activations when the image shifts ("equivariance") because it convolves. Many
works extended this to spheres, graphs and rotations with differing notions of convolution, and it
was not settled which notion is right or whether convolution is necessary (Sec. 1, p. 1).

## Method

### Setup

- A group G is a set of invertible transformations; it acts on an index set X (pixel positions,
  points on a sphere) and so on functions on X, which are a layer's activations (Sec. 3.1, pp. 2-3).
- A layer map is equivariant if transforming the input then applying it equals applying it then
  transforming the output; invariance is the special case where outputs don't move
  (Sec. 3.2, p. 3).
- A homogeneous space is a set where the group can move any point to any other; it equals G/H,
  the group divided by the subgroup H that fixes a chosen origin (Sec. 4, p. 4).

### Architecture and sizes

- Network: linear maps between functions on X_0..X_L, each followed by a pointwise nonlinearity
  (Def. 1, Sec. 3, p. 2).
- Group convolution (f*g)(u) = sum over v in G of f(u v^-1) g(v), extended to quotient spaces
  (Eq. 7-8, Sec. 4, p. 4). A G-CNN is a network whose linear maps are all such convolutions, with
  filters on the double coset space H_(l-1) \ G / H_l (Sec. 5, p. 6).
- In Fourier space (one matrix per irreducible representation of G) convolution is matrix
  multiplication (Prop. 2, p. 6).

### Objective

- none

### Training and compute

- none

### Design choices

- Argue for representing activations in Fourier space for continuous symmetries such as
  rotations (Sec. 7, p. 8) (C9).

## Assumptions

- A1: The group is compact; the proofs take it finite or countable and call the continuous case
  straightforward (Sec. 4.1, p. 4)
- A2: A feed-forward network of linear maps each followed by a pointwise nonlinearity
  (Sec. 3, p. 2)
- A3: Each layer's index set is a homogeneous space G/H of the group (Sec. 5, p. 6)
- A4: The group acts on every layer by moving the index set, leaving each point's channel vector
  unchanged (Sec. 3.2, p. 3)
- A5: Equivariance of a layer with its nonlinearity implies equivariance of its linear map; the
  supplement asserts this because the nonlinearity is pointwise (reader's inference, App. 5,
  Sec. 5)

## Claims

- C1: Such a network is equivariant to G if and only if every linear map in it is a generalised
  (group) convolution [A1, A2, A3, A4, A5] (Thm. 1, p. 6, App. 5)
- C2: Sufficiency: every G-CNN is equivariant, also with vector-valued channels
  [A1, A2, A3, A4] (Sec. 5, pp. 6-7)
- C3: A filter mapping functions on G/H to functions on G/K can be taken, without loss, to live
  on the double coset space H\G/K [A1, A3] (Sec. 4.1, p. 5)
- C4: Fourier matrices of functions on quotient spaces are sparse in fixed patterns: only the
  rows or columns matching the subgroup's trivial representation are nonzero
  [A1, A3] (Prop. 1, pp. 5-6, App. 3)
- C5: On compact groups, the Fourier transform of a convolution is the matrix product of the
  transforms [A1] (Prop. 2, p. 6, App. 4)
- C6: Spherical functions have only the middle column of each SO(3) Fourier matrix nonzero; the
  spherical CNN of Cohen et al. is an instance, whose authors did not prove necessity
  [A1, A3] (Sec. 6.2, p. 7)
- C7: Message-passing graph networks are group-convolutional over the permutation group, and
  permutation equivariance leaves only l+1 scalar weights per single-channel layer, still a
  richer form than summing neighbours' labels (the count is stated without derivation, the
  permutation group's representation theory being beyond the paper's scope) [A1, A2, A3, A4] (Sec. 6.3, p. 8)
- C8: Any equivariant network can be made invariant by adding a last layer equivariant in the
  trivial sense, such as averaging or a histogram [] (Sec. 3.2, p. 3)
- C9: The theory prescribes how to design networks for data with non-trivial symmetries, and the
  authors argue for Fourier-space representations [A1, A2, A3, A4] (Sec. 7, p. 8)

## Implementation notes

- none

## Limitations / open questions

- No new algorithm, architecture or experiment (Sec. 1, p. 2)
- Non-compact groups are mostly outside the theory; translations of the plane are handled only
  with small modifications (footnote 1, p. 4)
- Harmonic networks' different nonlinearity is outside the analysis (Sec. 6.1, p. 7)
- Open question (reader): the necessity proof steps from "nonlinearity of linear map is
  equivariant" to "linear map is equivariant". For a non-injective nonlinearity such as ReLU this
  does not follow by itself (a constant nonlinearity hides any linear map), so C1's "only if" is
  safest read as a statement about the linear maps being equivariant (App. 5)

## Related

- related [[raghu2017svcca]]: its block-diagonal Fourier form for convolutional channels is the
  translation case of the Fourier view here (reader's inference).
- related (our setting): untested idea (reader's inference). A vertically scrolling shooter's
  playfield and controls are roughly left-right mirrored; asking a pixel policy to respect that
  two-element group would mean mirrored filter sharing and swapping left and right action outputs.
  A HUD, asymmetric stages or sprites would break it, and nothing here measures any gain.
- related (our setting): untested. A set of Gaussian splats has no natural order, so layers over
  splats would need the permutation case (C7); the paper does not discuss graphics. No concrete
  connection to memory, PPO or GPU kernels.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
