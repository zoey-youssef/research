---
id: lingsch2026ariadne
title: "Ariadne: Discrete Tokenization for the Physical Sciences on Arbitrary Domains"
authors: [Levi Lingsch, Sepehr Mousavi, Laura De Lorenzis, Siddhartha Mishra]
year: 2026
venue: arXiv preprint (v1, 12 Dec 2026)
url: https://arxiv.org/abs/2612.19893
arxiv: 2612.19893
doi:
pdf_sha256: 64ce25545de96787a13dc79d4a12f927932394d8f2196eb28440f05f39174b5d
tags: [tokenization, vector-quantization, autoencoder, physical-fields, point-clouds, meshes, geometry-compression, graph-neural-network, neural-field]
area: representation-learning
area2:
status: read
read: 2026-12-17
---

# Ariadne: Discrete Tokenization for the Physical Sciences on Arbitrary Domains

<!-- Read from arXiv v1, all 78 PDF pages (main text pp. 1-14, references, appendices A-I pp. 22-78). The released code and weights were not opened. PDF kept local, note paraphrases. -->

## TL;DR

One 14.3M-parameter autoencoder turns physics fields and shapes on grids, meshes, surfaces and point
clouds into 23-bit tokens (11-27× smaller than float32 values). It usually beats its grid and point-set
baselines; the encoder's choice of token, not quantization, is its largest error source.

## Problem

Discrete tokenizers mostly assume regular grids, while simulation data lives on meshes, surfaces and
point clouds; the paper wants one shared token vocabulary for all of them (Sec. 1, p. 1, p. 2).

## Method

### Setup

- Field values at arbitrary points, normalized per dataset and field by fixed constants, with an asinh
  compression (c = 32) for fields whose normalized values exceed 100 (Sec. B.1, pp. 25-26).
- 29 public PDE datasets (22 for training, 7 held out) in five data types, plus shape corpora for
  geometry; the largest samples are subsampled to 262,144 points (Sec. 3.1, p. 7, App. A, pp. 22-25).
- Metric: relative L1 error at the data points; compression is against float32 values, without entropy
  coding and without counting point coordinates (Sec. 3.1, p. 7, Table 1, p. 9).

### Architecture and sizes

- Patches: fixed blocks on grids (4×4 pixels in 2D, 2³ cells in 3D); off grids a quadtree or octree
  with at most n_max points per leaf, n_max in {16, 32, 64} in training (Sec. B.2, p. 26, Sec. C.1, p. 30).
- Intra-patch encoder: 3 message-passing layers of width 64 on the fully connected patch graph, then
  pooling (0.1M parameters). Inter-patch encoder: 2 layers of width 512 over the 12 nearest patches
  (Sec. B.3, Sec. B.4, p. 26, Table 4, p. 30).
- Quantizer: a 9-channel code, 8 "morphology" channels matched by cosine to a learned codebook of
  8,192 unit vectors (13 bits) and 1 "amplitude" channel with 1,024 scalar levels (10 bits)
  (Sec. 2.2, p. 5, Sec. B.5, p. 27).
- Decoder: 4 message-passing layers over patches (width 512), then a FiLM neural field per patch that
  outputs f = m + e^s g; overlapping patches are blended by a partition of unity (Sec. B.6,
  Sec. B.7, p. 29, Eq. 2, p. 6).
- Geometry is coded as a signed-distance field divided by the leaf size, on a 3×3×3 lattice per octree
  leaf, with the same encoder, codebooks and decoder (Sec. D.1, p. 32).
- 14.3M parameters used to tokenize and decode (Table 4, p. 30).

### Objective

L1 error of the blended reconstruction, plus 0.1× an L1 loss tying the token-only patch mean and log
standard deviation to the true ones, plus a commitment loss (β = 0.25); geometry adds surface and
gradient terms. Codes are updated by moving average (γ = 0.99), with dead codes restarted
(Sec. B.5, p. 27, Eq. 8, p. 30, Sec. D.3, p. 33).

### Training and compute

- AdamW, 300,000 steps: 10,000 steps of a patch-local tokenizer, then end to end with the patch mixers;
  about 66 hours at the speed of one RTX 4090 (the actual run was a chain of jobs on two GPU types)
  (Sec. C.3, Sec. C.4, p. 31).
- "Optimized tokens": gradient descent through the frozen decoder over a soft mixture of the 16 nearest
  codes, then a discrete local search; 50 steps and one sweep for Table 1, 1.2-2.4 minutes per large
  point-cloud item on an RTX 4090 (Sec. E.2, pp. 41-42, Sec. E.5, p. 43).

### Design choices

- Message passing between patches, mostly in the decoder, and width matter most (C5).
- A learned codebook rather than finite scalar quantization for morphology (C5).
- A separate scalar amplitude code; which token part carries patch mean versus spread is learned, not
  imposed: the amplitude level mostly tracks the mean, the morphology code the log spread (Sec. B.5,
  p. 27, p. 29).

## Assumptions

- A1: inputs are physical fields or shapes whose normalization constants are known; a new dataset needs
  a small calibration split to compute them (Sec. 3.3, p. 8, Sec. B.1, p. 25).
- A2: point coordinates, patch tree and side information are known to the decoder or not counted; the
  headline rates count field tokens only, and with float32 coordinates a CFD surface sample shrinks
  only 1.9-2.2× (Table 1, p. 9, Sec. D.6, p. 39).
- A3: quality is relative L1 of values at the data points (Eq. 3, p. 7); downstream learning on the
  tokens is not tested (Sec. 5.3, p. 14).
- A4: evaluation data are simulations and shape collections of the listed kinds, mostly from the
  training datasets' own test splits (App. A, pp. 22-25).
- A5: each ablation variant is trained once, so differences don't include run-to-run variation
  (Table 23, p. 62).
- A6: baselines are trained, fitted or set up by the authors (SP, GAOT autoencoder, Phaedra, the
  per-sample SIREN and NeurComp fits, the codec settings, a re-implemented and fine-tuned
  SparsePCGC), so the gaps depend on that tuning (reader's inference, Sec. D.5, p. 34, p. 36,
  Sec. G.4, p. 57).

## Claims

- C1: At 23 bits per token Ariadne stores fields 11-27× smaller than float32 and is more accurate than
  the grid tokenizer Phaedra on 9 of 11 grid datasets (Phaedra's error 1.2× in geometric mean) and than
  a supernode-perceiver baseline on 26 of 29 datasets (1.7×) [A2, A3, A6] (Sec. 3.2, p. 8, Table 1,
  p. 9).
- C2: Against a SIREN fitted to each sample at the same bits, on test subsets of 29 datasets: Ariadne
  fine-tuned per dataset is more accurate on 12 and with optimized tokens on 19; SIREN's error is on
  average 0.85× that of the fine-tuned models, at 20-8,000× slower encoding, and optimized tokens are
  also 17× (2D) and 1.1× (3D) faster than SIREN [A2, A3, A6] (Sec. 3.2, p. 8, Table 1, p. 9).
- C3: On a 24-dataset subset, counting errors within 3% as level: on the grids and 2D meshes whether
  SIREN or the fine-tuned Ariadne wins follows the spectral slope β_eff (Ariadne on 11 of the 13 with
  β_eff < 2.5, one level; SIREN on 3 of the 4 smoother ones, one level); on surfaces and volumes the
  slope does not predict it and SIREN wins 6 of 7, one level [A3, A6] (Sec. 4.1, p. 12, Sec. G.4,
  p. 57).
- C4: With the decoder frozen, optimizing the tokens alone cuts error to 0.61× that of the encoder's
  tokens (28 datasets, geometric mean), more than removing quantization from the same encoder outputs
  (0.86×); optimized continuous latents reach 0.26× [A3] (Sec. 4, p. 11, Table 11, p. 46).
- C5: Ablations at 100,000 steps, error relative to the control on 28 datasets: quarter width 2.04×,
  patch-local decoder only 1.54×, no decoder patch messages 1.47×, 4× wider intra-patch encoder 1.22×
  (worse), FSQ morphology 1.08×, no encoder patch messages 1.05×, one patch size 1.05×; continuous
  latents 0.72× [A3, A5] (Sec. 3.5, p. 10, Table 23, p. 62).
- C6: For the same latents decoded by the same decoder, none of the continuous or scalar-quantized
  storage formats reaches the 23-bit tokens' error at the same rate at any compared leaf size; this
  covers six datasets and formats applied after training [A3] (Sec. F, pp. 46-49, Table 15).
- C7: Changing n_max at test time, without retraining, trades rate for error: leaves of 16 instead of
  32 points cost 1.6-3.8× the tokens and lower error 20-26% (geometric mean per data type) [A3]
  (Sec. H.3, pp. 62-63, Table 25, p. 64).
- C8: Seven datasets held out from training are tokenized without retraining; four fall within the
  error range of the training datasets of the same data type, while a pump surface starts at 11%
  error and fine-tuning cuts it by 37% [A1, A4] (Sec. 3.3, p. 8).
- C9: Geometry at leaves of 32 points takes about 2.3-2.6 bits per surface point on three shape
  corpora and has lower surface error than G-PCC, Draco and a fine-tuned SparsePCGC at the same bits on
  all six geometry sets, including a held-out aircraft; the encoder reads a signed distance computed
  from the source mesh where one exists. With a field built from points and normals only, the paper
  reports optimized tokens still 1.3-3.0× better than the best codec (geometric mean of per-item
  ratios) and encoder tokens about level on ABC [A2, A6] (Table 1, p. 9, Sec. D.5, p. 34, p. 36,
  Table 8, p. 37).
- C10: Storing geometry and fields of 23 aircraft and car surface samples entirely as tokens takes
  8.4-10.5 bits per point at geometry leaves of 32, 21-25× less than float32; the geometry error
  adds 4-21% to the field error [A2] (Sec. 3.4, p. 10, Sec. D.6, p. 39, Table 9, p. 40).

## Implementation notes

- Rounding the continuous optimum to the nearest code is worse than the encoder's own token, so token
  search must go through the decoder (source: Sec. E.2, p. 41).
- On one RiemannCurved density field 94% of tokens change under optimization (source: Sec. E.6, p. 43).
- Test-set token entropy is 12.1-20.6 of 23 bits and 2,873-8,191 of 8,192 morphology codes are used per
  dataset (source: Table 3, p. 28).
- Half precision loses almost nothing on the latents; 8-bit floats lose on the amplitude channel
  (source: Sec. F, p. 48).
- Released code and weights: github.com/LeviLingsch/Ariadne, not read (source: Sec. 1, p. 2).
- With the field built from points and normals, the mean errors Table 8 lists for ABC are higher than
  the best codec's (optimized 0.53-0.61, encoder 0.57-0.72, codec 0.17-0.31), unlike the
  per-item geometric-mean ratio beside them (source: Table 8, p. 37; reader's comparison).

## Limitations / open questions

- A gap remains between the encoder's token and the best token for the decoder; scaling the encoder
  naively did not close it (Sec. 5.2, p. 13).
- Patches adapt to point density, not to how complex the field is, and are fixed on grids (Sec. 5.2,
  p. 13).
- Learning on the tokens (surrogates, generation) is future work (Sec. 5.3, p. 14).
- Open question: does the "optimize the code through the decoder" gap appear as strongly in image or
  game-frame tokenizers, where the objective is not L1 on values?

## Related

- uses [[vandenoord2017discrete]]: learned codebook with straight-through gradients, commitment loss and
  moving-average updates.
- related [[kumar2023rvqgan]]: also matches low-dimensional (8) L2-normalised codes by cosine, there with
  gradient-trained codes and several codebooks.
- related [[esser2021taming]]: a convolutional VQ tokenizer for images on fixed grids, the setting this
  paper generalizes away from.
- related (our setting): no direct link to game agents, PPO or long-horizon memory; nothing here is tested on
  images of games or on control. Possible connections (reader's inference): patch mean/spread sent
  apart from patch shape could suit sprite frames that differ mostly in palette or brightness;
  adaptive quadtree patches would spend tokens where sprites and bullets are; the signed-distance
  geometry coding is only loosely related to splat or graphics work.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
