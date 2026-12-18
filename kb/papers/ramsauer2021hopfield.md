---
id: ramsauer2021hopfield
title: "Hopfield Networks is All You Need"
authors: [Hubert Ramsauer, Bernhard Schäfl, Johannes Lehner, Philipp Seidl, Michael Widrich, Thomas Adler, Lukas Gruber, Markus Holzleitner, Milena Pavlović, Geir Kjetil Sandve, Victor Greiff, David Kreil, Michael Kopp, Günter Klambauer, Johannes Brandstetter, Sepp Hochreiter]
year: 2021
venue: ICLR 2021
url: https://arxiv.org/abs/2008.02217
arxiv: 2008.02217
doi:
pdf_sha256: 48cecc1d10cea553538fe8d1e2f1bf7378bed6b1233b2857384f5081ac2f7579
tags: [associative-memory, hopfield-network, attention, storage-capacity, multiple-instance-learning]
area: memory
area2:
status: read
read: 2026-12-17
---

# Hopfield Networks is All You Need

## TL;DR

A Hopfield network with continuous states whose update rule is transformer attention: it can store
exponentially many patterns in the dimension and retrieves well-separated ones in one step.
Built into layers, it gives strong results on multiple instance, small tabular and drug datasets.

## Problem

Classical and binary modern Hopfield networks have binary states, so they cannot be used as
differentiable layers; the paper wants a continuous associative memory that keeps the large storage
capacity and fast convergence (Sec. 1, pp. 1–2, Sec. 2, p. 3).

## Method

### Setup

- N stored patterns X = (x_1..x_N) in R^d with largest norm M, and a query state ξ (Sec. 2, p. 3).

### Architecture and sizes

- Energy E = −lse(β, Xᵀξ) + ½ξᵀξ + β⁻¹ log N + ½M², with lse the log-sum-exp; update
  ξ_new = X softmax(β Xᵀξ) (Eq. 2, Eq. 3, p. 3).
- With learned projections W_Q, W_K, W_V and β = 1/√d_k the update times W_V is transformer
  attention (Eq. 10, p. 5).
- Three layers: `Hopfield` (queries and stored patterns from inputs, two sets), `HopfieldPooling`
  (static, learnable queries), `HopfieldLayer` (a fixed or learned memory, such as the training set
  or prototypes) (Sec. 3, pp. 6–7).
- Extras the layers expose: repeated updates, free β, the association-space dimension and pattern
  normalisation (Sec. 3, pp. 7–8).
- Forgetting: subtract γ(t − i) from the softmax logit of the pattern stored at time i; defined,
  with no experiment (App. A.1.8.2, p. 61).
- Gaussian averaging heads, a learned location and scale per token instead of softmax attention
  (2N parameters per head), proposed for heads that average widely; no task results reported
  (App. A.5.1.5, p. 75, p. 78).

### Objective

- No loss of its own: the layers are trained by backpropagation inside each task's network
  (Sec. 3, p. 5, App. A.5, pp. 80–82).

### Training and compute

- BERT-small for the learning dynamics (12 layers, 4 heads, sequence length 128): 1.45 million
  updates, about four days on one V100 (App. A.5.1.2, p. 73).
- MIL benchmarks: AdamW, 160 epochs, manual hyperparameter search (App. A.5.2.2, p. 80). UCI: grid
  search, SGD, 100 epochs, batch 4, per dataset (App. A.5.3.3, p. 81). Drug sets: Adam, 4 epochs
  where applicable, batch 1 (Table A.4, p. 82).

### Design choices

- The ½ξᵀξ term keeps the state norm and the energy bounded once states are continuous
  (C1) (Sec. 2, p. 3).
- β and the pattern norm set whether a head averages widely or retrieves few patterns (C4)
  (App. A.6.2, pp. 85–86).

## Assumptions

- A1: Capacity is counted for randomly drawn patterns on a sphere of radius M = K√(d−1), with a
  failure probability p and a lower bound on the base c (Thm. 3, p. 4).
- A2: One-step retrieval needs the target well separated from the other patterns (separation
  Δ_i = x_iᵀx_i − max_j x_iᵀx_j) and a query near it (Thm. 4, Thm. 5, p. 4, Eq. 165, p. 30).
- A3: The attention-head classes rest on the number k of largest softmax values summing to 0.90,
  with class borders at median k = N/2, N/8 and N/32 (Sec. 4, p. 8).
- A4: The MIL and UCI baseline numbers are copied from earlier papers (for MIL, whichever of two
  sources is higher), not rerun (Table 1, p. 9, App. A.5.3.4, p. 82).
- A5: Drug-set baselines are another paper's test ROC AUC over 50 random splits, while the Hopfield
  model was selected by validation AUC over five splits; comparing them assumes the two protocols
  match, which the paper does not show (reader's inference, Table A.5, p. 83, App. A.5.4.1, p. 82).

## Claims

- C1: The update lowers the energy and converges globally: E(ξ_t) tends to the energy of a
  stationary point, and limit points are stationary points (local minima or saddle points), though
  the states themselves need not converge to one point [] (Thm. 1, Thm. 2, p. 3, p. 4).
- C2: The number of random patterns that can be stored is exponential in the dimension,
  N ≥ √p c^((d−1)/4), shown for c ≥ 3.1546 (β=1, K=3, d=20, p=0.001) and c ≥ 1.3718 (β=1, K=1,
  d=75, p=0.001) [A1] (Thm. 3, p. 4).
- C3: After one update the distance to the fixed point, and the retrieval error, are exponentially
  small in the pattern's separation [A2] (Thm. 4, Thm. 5, p. 4).
- C4: The fixed points are of three kinds: near one pattern when it is well separated, a metastable
  average of a similar subset, or a global average of all patterns when none is separated [A2]
  (Sec. 2, p. 5).
- C5: The update rule equals the transformer's key-value attention at β = 1/√d_k [] (Eq. 10, p. 5).
- C6: In the pre-trained bert-base-cased model, wide-averaging heads are abundant in lower layers,
  large and small metastable states are often seen in middle layers, and medium ones predominate in
  the last layers [A3] (Sec. 4, p. 8, Fig. A.3, p. 74).
- C7: In BERT-small training, heads that end in the small-metastable-state class commit to it early
  (middle layers often switch at about 9,000–10,000 steps) and stay almost unchanged afterwards
  [A3] (App. A.5.1.3, App. A.5.1.4, p. 75).
- C8: With `HopfieldPooling`, MIL ROC AUC is 91.3 (Tiger), 94.9 (Elephant) and 89.5 (UCSB), the
  highest of the listed methods (next best 91.0, 94.4, 88.0, from path encoding), and 64.05 on Fox,
  below MILES 73.8, path encoding 71.2 and MInD 70.4 [A4] (Table 1, p. 9).
- C9: On immune repertoires of about 300,000 sequences each, DeepRC with Hopfield pooling gets
  AUC 0.832±0.022 on the real CMV data against 0.825±0.022 for an SVM with MinMax kernel and
  0.699±0.041 for a burden test, and the best average over the simulated sets among learned methods
  (0.846 vs 0.827; a baseline told the true motif gets 0.890) [] (Sec. 4, p. 9, Table A.1, p. 79).
- C10: On 75 UCI datasets under 1,000 samples, the Hopfield network has the best average rank
  difference (−3.92; SVM −3.23, p = 0.15; SNN −2.85, p = 0.10; random forest −2.79, p = 0.05), with
  no significant difference from those three by a Wilcoxon signed-rank test; it sets a new state of
  the art on 10 datasets [A4] (Table 2, p. 9, p. 10).
- C11: With `HopfieldLayer` over the training set, ROC AUC is the highest listed on SIDER
  (0.672±0.019) and BACE (0.902±0.023; GCN 0.898±0.019), but not on HIV (0.815 vs GCN 0.834) or
  BBBP (0.910 vs random forest 0.927) [A5] (Table A.5, p. 83).

## Implementation notes

- β = 1/√d_k reproduces attention; the layer allows any β > 0, which the authors call possibly
  crucial for an application (source: App. A.6.2, p. 85).
- The layer's default is layer normalisation of the input patterns and none after projection
  (source: Fig. A.7, p. 87).
- Repeated updates add no parameters; their number can be set per head or stopped on a threshold
  on the change of ξ (source: App. A.6.2, p. 85).
- Choose the association dimension by how many patterns must be told apart and how many should be
  averaged (source: App. A.6.2, p. 85).
- UCI grid: β in {1.0, 0.1, 0.001}, 1 or 32 heads, 1 or 8 stored patterns per class (source:
  Table A.3, p. 82).
- Code: PyTorch layers, including drop-in encoder and decoder layers (source:
  https://github.com/ml-jku/hopfield-layers, App. A.6, p. 83, p. 86).

## Limitations / open questions

- The capacity and one-step results are for random or well-separated patterns (Thm. 3, p. 4,
  App. A.1.6, p. 44); how separated learned keys are is not measured beyond the head analysis
  (reader's inference).
- The abstract's "first layers average globally, higher layers partially" is coarser than the
  body, which has large and small metastable states in the middle layers and medium ones last
  (Abstract, p. 1, Sec. 4, p. 8).
- Sec. 3 says the UCI experiments use the layer `Hopfield` (also App. A.5.3.1), Sec. 4 says
  `HopfieldLayer` (p. 6, p. 9, p. 81).
- The BACE margin over GCN (0.902±0.023 against 0.898±0.019) is inside one standard deviation,
  and the split protocols differ (A5) (reader's observation, Table A.5, p. 83).
- Open question: no experiment tests a memory carried over time, forgetting, or repeated updates
  against one update on the same task.

## Related

- related [[vaswani2017attention]]: its scaled dot-product attention is this network's update at
  β = 1/√d_k (C5).
- related [[katharopoulos2020transformers]]: linear attention replaces the softmax with a feature
  map, so the softmax retrieval analysed here (C3) does not carry over (reader's inference).
- related [[gu2020hippo]]: another memory module for networks, a fixed-size state projected onto a
  basis instead of a set of stored patterns (reader's comparison).
- related (our setting): the framing fits a key-value memory over past frame tokens, and the
  γ(t − i) recency penalty on the logit is a cheap way to add forgetting (defined, never tested);
  no connection to the graphics work. Untested (reader's inference).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
