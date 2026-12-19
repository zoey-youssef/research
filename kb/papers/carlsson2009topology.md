---
id: carlsson2009topology
title: Topology and Data
authors: [Gunnar Carlsson]
year: 2009
venue: Bulletin of the AMS 46(2)
url: https://doi.org/10.1090/S0273-0979-09-01249-X
arxiv:
doi: 10.1090/S0273-0979-09-01249-X
pdf_sha256: 2de3d429436aebfa1f0b4fc88f5d2b6b24d4a8045354cb4ee517f7697da3972a
tags: [topological-data-analysis, persistent-homology, mapper, clustering, survey]
area: maths-foundations
area2:
status: read
read: 2026-12-17
---

# Topology and Data

## TL;DR

A survey of topological data analysis: persistent homology (which holes and loops of a point cloud
last across scales, drawn as barcodes), Mapper (a graph picture of the data), generalised forms of
persistence, and which clustering rules respect maps between data sets.

## Problem

Data arrives as long, noisy, high-dimensional vectors whose coordinates and distance measure are
often not meaningful, and results depend on arbitrary parameter choices. The survey argues that
topology, which studies qualitative shape, suits this (Sec. 1, pp. 1-3).

## Method

### Setup

- Input: a point cloud, a finite set of points with a distance, seen as a sample of a geometric
  object, perhaps with noise (Sec. 1, p. 1).
- Plain words: the k-th Betti number counts independent k-dimensional holes. β0 counts connected
  pieces, β1 loops, β2 enclosed voids; the letter B has β1 = 2, A has 1 (Sec. 2.1, p. 7).
- A simplicial complex is a set of points, edges, triangles and higher pieces closed under taking
  subsets; its homology is kernel modulo image of boundary matrices (Sec. 2.1, pp. 7-8).

### Architecture and sizes

- Čech complex: a simplex for points whose ε-balls all intersect. Vietoris-Rips: points pairwise
  within ε (only edge information needed). Witness complexes use a few landmark points, with the
  rest of the data as witnesses (Sec. 2.2, pp. 9-10).
- Persistence: compute homology for every ε at once, with the maps from smaller to larger ε. The
  result is a barcode, a set of intervals (birth, death) (Sec. 2.3, pp. 12-15).
- Mapper: choose a map from the data to a simple space (a filter such as density, eccentricity or a
  graph Laplacian eigenvector), cover that space with overlapping sets, cluster each preimage
  (single linkage at ε), and connect clusters that share points (Sec. 3.2, Sec. 3.3, pp. 30-33).
- Generalised persistence: several parameters at once (Sec. 4.1, pp. 36-39), zigzags of samples
  S0 → S0∪S1 ← S1 (Sec. 4.2, pp. 39-44), and tree-shaped covers to locate a feature
  (Sec. 4.3, pp. 44-46).

### Objective

- Nothing is trained. The goal is a qualitative summary of shape that is insensitive to the exact
  metric and independent of coordinates (Sec. 1, pp. 2-3).

### Training and compute

- none

### Worked examples from cited studies

These are results of other papers as the survey reports them, not claims of this note.

- Natural images [11]: about 4.5×10^6 high-contrast 3×3 patches, mean removed and contrast
  normalised, lie on a 7-dimensional ellipsoid, treated as S^7. With density estimated by the 300th neighbour,
  the densest 30% of
  a 5×10^4 sample show one long β1 bar (a circle of edge gradients); with the 15th neighbour, five
  (three circles). A Klein bottle (β0 = 1, β1 = 2, β2 = 1 mod 2) appears on 10^4 patches from the
  densest 10% only after adding data points nearest to 30 points of the theoretical model
  (Sec. 2.4, pp. 15-24).
- Primary visual cortex [59]: spike counts of the 5 most active neurons in 50 ms bins give clouds
  of 200 points in R^5; witness complexes on 35 landmarks most often have the Betti signature of a
  circle (1,1,0) or sphere (1,0,1). Under a Poisson null, β1 or β2 bars longer than 30% of the
  cloud's diameter have probability < .005; the authors do not yet know what causes the shapes,
  and saw no significant periodic peak (Sec. 2.5, pp. 24-27).
- Mapper: a 6-dimensional diabetes study of 145 patients shows a dense core and two flares (the two
  forms of diabetes); handwritten twos form a path of growing loop size, consistent with ISOMAP;
  RNA hairpin folding simulations show a small loop of distinct contact maps (Sec. 3.5,
  pp. 33-35).

### Design choices

- Persistence over a chosen threshold, since any one ε can be wrong (C1).
- Vietoris-Rips and witness complexes over Čech and Delaunay for cost (C3, C9).
- Single linkage is what functoriality picks out, at the price of ignoring density (C13).

## Assumptions

- A1: The data is a finite metric space regarded as a sample of a geometric object, perhaps noisy
  (Sec. 1, p. 1).
- A2: The sampling is dense enough relative to the object, without which its Betti numbers cannot
  be inferred (Sec. 2.3, p. 11).
- A3: Homology is taken with coefficients in a field F; Betti numbers can differ between fields
  (Sec. 2.1, p. 7).
- A4: The cover is by open sets, numerable, and every nonempty intersection of cover sets is
  contractible (Sec. 2.2, p. 8).
- A5: The space is a compact Riemannian manifold and ε is small enough (Sec. 2.2, p. 9).
- A6: The persistence object is tame: every space finite-dimensional and the maps isomorphisms
  from some index on (Sec. 2.3, p. 14).
- A7: A clustering rule must be functorial for all distance non-increasing maps: moving points
  closer never splits a cluster (Sec. 5, pp. 47-49).
- A8: The zigzag has finite length (indices m to n, or only zero spaces from some distance on)
  and every vector space in it is finite-dimensional (Sec. 4.2, p. 43).

## Claims

- C1: One fixed threshold can give the wrong homology: in the paper's noisy-circle example β1 is 3
  at one ε and 2 at a larger one, while the image of the first homology in the second keeps only
  the true loop [A1] (Sec. 2.3, pp. 11-12).
- C2: Long barcode intervals correspond to large-scale features and short ones to noise or poor
  sampling; what counts as long depends on the problem, and sometimes all scales matter
  [A1, A2] (Sec. 2.3, p. 15).
- C3: Vietoris-Rips is cheaper than Čech to store and sits between Čech complexes:
  Č(X,ε) ⊆ VR(X,2ε) ⊆ Č(X,2ε) [] (Prop. 2.6, p. 9).
- C4: The survey reports the nerve theorem (see Björner [5]): the nerve of such a cover is
  homotopy equivalent to the space [A4] (Thm. 2.3, p. 8).
- C5: On a compact Riemannian manifold the Čech complex of ε-balls is homotopy equivalent to the
  manifold for all small ε, and some finite set of centres already suffices for each such ε [A5]
  (Thm. 2.4, p. 9).
- C6: The survey reports the classification (see Zomorodian and Carlsson [64]) that a tame
  N-persistence vector space splits into interval modules, uniquely up to order, so it is
  classified by its barcode [A3, A6] (Thm. 2.10, Prop. 2.12, pp. 13-14).
- C7: The survey reports the observation of Zomorodian and Carlsson [64] that persistent homology
  of a finite point cloud is computable by Smith normal form over F[t], made simpler by the
  grading [A1, A3] (Sec. 2.3, p. 15).
- C8: Inferring a subspace's Betti numbers from samples is impossible in general; the sufficient
  conditions for Riemannian manifolds that the survey reports from Niyogi, Smale and Weinberger
  [52] usually cannot be checked on experimental data [A1] (Sec. 2.3, p. 11).
- C9: The Delaunay complex of a finite metric space is generically degenerate (no edges), which
  motivates witness complexes, whose simplices admit points almost equidistant from landmarks
  [A1] (Sec. 2.2, p. 10).
- C10: A Mapper complex depends on the filter, the cover, the clustering and ε, and its dimension
  is at most the covering dimension; features seen at several resolutions are presumed, by
  intuition and not by theorem, to be more intrinsic than those seen at one [A1]
  (Sec. 3.2, pp. 30-31).
- C11: The survey reports that with two or more persistence parameters there is no comparable
  classification (it is continuous and depends on the field), and, from Carlsson and Zomorodian
  [12], that the rank invariant, complete for one parameter (Prop. 4.4), is useful though not
  complete for more [A3] (Sec. 4.1, pp. 37-38).
- C12: The survey reports, as extractable from Gabriel and Roiter [29], that a zigzag persistence
  vector space of finite length splits, essentially uniquely, into interval pieces, so it has a
  barcode; the survey proposes, and does not show, its use for consistency across samples,
  landmark sets or time [A3, A8] (Thm. 4.5, p. 43, p. 44).
- C13: The survey reports the result of Carlsson and Mémoli [9] that under scale invariance the
  only persistent clustering functor over distance non-increasing maps that splits a two-point
  space at distance 1 exactly below scale 1 is single linkage; so average and complete linkage are
  not functorial [A7] (Thm. 5.2, p. 50).
- C14: For set-valued (one partition) functorial clustering, scale invariance leaves only the
  trivial rules, all points apart or all together (asserted as easy) [A7] (Sec. 5, p. 49).
- C15: A long bar is evidence of structure only if a null model cannot produce it; this is checked
  by simulation, and theorems on barcode distributions are still wanted, though some have begun
  to appear ([15], [16]) [A1] (Sec. 6, pp. 50-51).

## Implementation notes

- Exact algorithm for persistence over a field: Zomorodian and Carlsson [64], not given here
  (source: Sec. 2.3, p. 15).
- Landmarks by maxmin from a seed point (the V1 study tried every seed) (source: Sec. 2.5,
  pp. 25-26).
- Use the actual distance values at which the complex changes as the persistence steps; it is
  cheaper than a uniform grid and loses nothing (source: Sec. 2.3, p. 14).

## Limitations / open questions

- A survey: the worked examples rest on cited studies, several by the author's group
  (Sec. 2.4, Sec. 2.5, pp. 15-27).
- Čech and Rips complexes are expensive; standard Smith normal form can be very slow
  (Sec. 2.1, p. 8, Sec. 2.2, p. 9).
- Theorems on barcode significance under random sampling are still wanted; the survey says
  results have begun to appear ([15], [16]) (Sec. 6, pp. 50-51).
- The text has small slips ("β_i = 2" for β1 = 2, p. 23).

## Related

- related [[olshausen1996sparse]]: also studies the structure of small natural-image patches, and
  finds localised, oriented basis functions; here a cited study describes the patches' shape.
- related [[murugan2026renormalization]]: defines a renormalisation-group flow on persistence
  diagrams, with persistent entropy as its monotone; some of its formulas and statements don't
  hold as printed (see its Limitations).
- related (our setting, untested): no concrete connection found. The loose one: persistent homology
  or Mapper could describe the shape of our encoders' features or of agent states from pixels, but
  nothing here shows that this predicts play or memory, and the image-patch result is for
  photographs, not game sprites.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
