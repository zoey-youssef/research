---
id: hajij2026fundamentals
title: "Fundamentals of Topological Deep Learning: Domains, Operators, and Architectures"
authors: [Mustafa Hajij, Vincent P. Grande, Theodore Papamarkou, Tolga Birdal, Michael T. Schaub]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2612.26624
arxiv: 2612.26624
doi:
pdf_sha256: 87f17eef149548de11339218eb00c7e12ffcc6c15b2120448927946adfba28f9
tags: [topological-deep-learning, combinatorial-complexes, higher-order, message-passing, hypergraphs, sheaves, book]
area: maths-foundations
area2:
status: skimmed
read: 2026-12-27
---

# Fundamentals of Topological Deep Learning: Domains, Operators, and Architectures

<!-- A 206-page book, read in part. PDF pages read: 1-34 (preface, contents, introduction, Part I
opening), 39-43 (ranks and combinatorial complexes), 70 (marked-triangle example), 76-77 (attention, message passing opening), 90
(pooling opening), 113-117 (computation graphs, chapter 7 summary), 118-119 and 156-157 (sheaf
learning opening and perspective), 164-191 (liftings, the worked study, showcases). Everything
else, including the proofs and most of Parts II and III, was not read. -->

## TL;DR

A book on neural networks over data with more than pairwise structure: cells of several ranks
(vertices, edges, faces, groups) with features, updated along neighbourhoods between cells. It unifies
graphs, hypergraphs and complexes; its one worked study beats two baselines, without ablations.

## Problem

A graph keeps only pairwise relations, so it cannot tell one three-way event from three separate
pairwise ones, or a filled face from a hole, and it has nowhere to put quantities that live on edges,
faces or volumes (p. 7, p. 21). This is about graphs on the elementary entities: a bipartite graph
with auxiliary vertices can encode any finite relational structure (p. 20).

## Method

### Setup

- A model is three things: a domain (cells with ranks and incidences), the data (cochains: one
  feature vector per cell of a rank) and the computation (learned maps between cochains along
  neighbourhoods) (p. 16, p. 17, Fig. 1.1).
- A combinatorial complex (CC) is a finite vertex set, a collection of non-empty subsets (cells) and a
  rank function that never decreases under inclusion, with rank 0 exactly the single vertices; unlike
  a simplicial complex it need not contain every subset of a cell (p. 41, Sec. 3.1).
- Domains are native (a mesh, observed group events), lifted by a fixed rule from a graph or point
  cloud (cliques, cycles, Vietoris-Rips, k-nearest neighbours), or learned (p. 19, p. 20, p. 166,
  Sec. 1.1, Table 9.1).
- Plain example: three authors on one paper are one rank-2 cell {u, v, w}; three pairwise
  meetings give the same three edges in a graph, so only a complex keeps the difference (p. 21).
- Plain computation: to find triangles whose three edges are all marked, one layer pushes the edge
  marks up to the triangles (counting 0-3) and applies a sigmoid with two learned numbers, which
  learns a threshold between 2 and 3 (p. 70).

### Architecture and sizes

- The basic layer pushes a feature matrix of one rank to another: H' = sigma(G_N H_k W), G_N the
  neighbourhood matrix (incidence, adjacency or coadjacency), W learned (p. 17, Eq. 1.2).
- Networks (CCNNs) are diagrams of such pushes across ranks, with attention, pooling and message
  passing variants (p. 26, p. 27, Sec. 1.3).
- Cells carry their own local coordinates when needed: a linear map on each relation (quiver or sheaf)
  translates a source feature before it is used (p. 118, p. 119, p. 156).
- No model sizes are stated in the pages read.

### Objective

- The worked study: mean-squared error on three residual targets, weighted so that the two primary
  ones are equal and the auxiliary radial gradient has weight 0.25 (p. 172, p. 178).

### Training and compute

- The worked study trains from scratch with a weighted mean-squared-error loss, at most 30 epochs with
  patience 6, learning rate 7e-4, weight decay 2e-4 (p. 178, Sec. 10.4).
- No cost analysis of the networks was found: a text search of the whole book for complexity,
  computational cost, runtime, FLOPs and training time matched only three qualitative remarks
  (p. 40, p. 70, p. 76).

### Design choices

- A rank function over set-type relations combines hypergraph freedom with a hierarchy (p. 41, Sec. 3).
- Higher cells are only worth it when the cells, the feature placement, the message routes and the
  target fit together (C7, p. 190, p. 191).
- Data kinds the book shows methods for (Table 11.1, and Sec. 11.1-11.5, p. 181-190): trajectories on
  edges, physical fields on meshes and irregular points, rigid-body contacts, molecules (rings and
  functional groups as cells), temporal group events, documents and knowledge graphs, neural spike
  ensembles, patient cell point clouds, biomedical images, and triangle meshes. The results reported
  there belong to the cited works, which were not read.

## Assumptions

- A1: The data hold relations among three or more entities, or a ranked part-whole or boundary
  structure, that matters for the target (p. 7, p. 8, p. 190, p. 191).
- A2: The cells are fixed, observed or built by a chosen rule (a lifting); learned cells are a separate,
  harder case (p. 19, p. 20, p. 166).
- A3: Cells are subsets of the vertex set, so order within a cell and repeated cells are lost unless
  kept as extra data (p. 166).
- A4: Neighbourhood functions depend only on the structure of the complex (p. 25).
- A5: The worked study's data: patches of 128 cells from the public CosMx lung-cancer spatial
  transcriptomics set, held-out contiguous regions within eight known samples, scored on two primary
  targets (interface contact, sector asymmetry) standardised after regressing out cell abundance
  (p. 171, p. 172, p. 173, p. 179).

## Claims

- C1: A graph on the elementary entities cannot distinguish one three-way interaction from three pairwise
  ones, nor a filled face from an empty cycle; cells of rank two can [A1] (p. 21).
- C2: A higher-rank cell holding a group lets all its members exchange information in two steps, where a graph needs
  at least L steps between vertices L apart [A1] (p. 24, Fig. 1.7).
- C3: Without extra features, standard message-passing graph networks separate at most what the 1-WL
  test separates; lifting rings to 2-cells separates decalin from bicyclopentyl, which 1-WL cannot
  [A1, A2] (p. 24).
- C4: CCNNs whose neighbourhoods depend only on the complex's structure are equivariant to relabelling
  its cells, so they need not learn that symmetry from data [A4] (p. 24, p. 25).
- C5: Every CCNN computation can be carried out on an expanded computation graph whose vertices pair a
  diagram stage with a cell; a plain cell-level graph loses the stage, operator and rank labels
  [A2] (Thm. 7.17, p. 113, p. 115).
- C6: Lifting a dense graph to its clique complex, or a point cloud to a large-radius Vietoris-Rips
  complex, can create very many cells, so restricted or candidate-based liftings are often needed;
  hypergraphs, keeping only observed relations, can reduce memory and compute
  [A2] (p. 40, p. 165, p. 167, p. 169).
- C7: Which lifting to use is a modelling choice and an empirical matter, not a property of the data;
  whenever possible the lifting should be evaluated apart from the
  architecture, with graph baselines of comparable
  features and parameters [A1, A2] (p. 166, p. 169, p. 190, p. 191).
- C8: On the tissue study, for the two primary residual targets (interface contact, sector asymmetry),
  a cell-region CCNN reaches test R^2 0.3895 +- 0.1834 and MAE 0.5920, against 0.2553 +- 0.0846 and
  0.6801 for spatial graph attention and 0.2767 +- 0.0871 and 0.6711 for set pooling; +- is the
  population standard deviation over five spatial split rotations with one model seed [A1, A2, A5]
  (Table 10.3, p. 172, p. 179).
- C9: That comparison does not isolate the gain from higher-order structure, since there are no targeted
  ablations, and says nothing about new samples or other datasets [A5] (p. 173, p. 179).

## Implementation notes

- TopoX (github.com/pyt-team) implements several of the domains and operations (source: p. 28).
- Study domain: rank 0 cells (RNA plus coordinates), rank 1 nearest-neighbour edges (4 per cell),
  rank 2 threshold-cover regions and nearest-25/50/100 and angular regions; one cell and one region
  attention layer (source: Sec. 10.2, Sec. 10.3, p. 173, p. 174, p. 175, p. 176).
- For game states or images, this only helps if there are real groups (an enemy formation, a set of
  objects acting together) that pairwise relations miss; otherwise a plain graph or a grid should be
  tried first (source: assumption).

## Limitations / open questions

- The book's own study is small and one-seeded, within known samples (p. 179).
- In C8 the R^2 gaps over the baselines (0.13 and 0.11) are smaller than the CCNN's own spread over
  splits (0.18).
- No running-time or memory measurements for the networks in the pages read.
- Open question: on object-centric game states, do learned groups beat pairwise attention among
  objects? The book names learned groups (p. 186) but measures nothing of ours.

## Related

- related [[carlsson2009topology]]: topological data analysis of point clouds, which the book treats as
  distinct from learning on higher-order domains (p. 180).
- related [[kurin2021cage]]: a counter-case to imposing structure; there a transformer without the
  morphology graph beat a graph network ([[kurin2021cage#C3]]), which fits C7's call for baselines.
- related [[kondor2018equivariance]]: message-passing graph networks and permutation equivariance
  (kondor2018equivariance#C7), the graph case behind C3 and C4.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
