---
id: child2019sparse
title: "Generating Long Sequences with Sparse Transformers"
authors: [Rewon Child, Scott Gray, Alec Radford, Ilya Sutskever]
year: 2019
venue: arXiv preprint
url: https://arxiv.org/abs/1904.10509
arxiv: 1904.10509
doi:
pdf_sha256: 5b6a655a493557f38d2a40fc6ed4f88f0f111ee32197cebddceb4f4fdd10b415
tags: [transformer, sparse-attention, long-context, autoregressive, generative-modeling]
area: memory
area2:
status: read
read: 2026-12-19
---

# Generating Long Sequences with Sparse Transformers

## TL;DR

Splits each autoregressive attention into strided or fixed sparse patterns (O(n√n) for two), adds a
deeper-network block, recomputation and block kernels, and reports new best bits per byte on
CIFAR-10, enwik8 (tied with a larger model) and ImageNet 64.

## Problem

Dense self-attention needs time and memory quadratic in the sequence length, which rules it out for
long raw-byte sequences of images, text and audio (Abstract, p. 1, Sec. 1, p. 2).

## Method

### Setup

- Autoregressive density modelling: a sequence of discrete tokens, typically raw bytes, with a
  softmax over the next one; the objective is log-probability (Sec. 3, p. 2, Eq. 1).

### Architecture and sizes

- Decoder-only transformer with p attention patterns, each position attending to a subset of the
  earlier ones of size about the p-th root of n. A pattern set is "valid" when every earlier position
  reaches every later one through a path of at most p+1 locations (Sec. 4.2, p. 4).
- Strided (p = 2): one head attends to the previous l positions, the other to every l-th position,
  with l close to √n (Sec. 4.3, p. 4, Fig. 3b).
- Fixed (p = 2): one head attends within the position's own block of length l, the other to the last
  c positions of each block (the paper's formula is written with t = l − c); typical l 128 or 256,
  c 8, 16 or 32, which costs c times more than strided. Several heads use different sub-blocks
  (Sec. 4.3, pp. 4–5, Fig. 3c).
- Three ways to place the patterns: one per residual block in turn, one "merged" head over their
  union, or multi-head with the key and query widths divided by the head count (Sec. 5.1, p. 5,
  Eq. 6–8).
- Pre-activation residual block: attention on the normalised input, then a GELU feed-forward on the
  normalised sum of input and attention output, both added to the block input; feed-forward 4× wide
  unless "half-size" (2×) (Sec. 5.2, p. 6, Eq. 9–14, Sec. 6, p. 7). The output projections W2 and Wp
  are scaled at initialisation by 1/√(2N) for N layers (Sec. 5.2, p. 6).
- Learned position embeddings: the data's own coordinates for images (row, column, channel), or two
  indices (row and column at the stride width) for text and audio (Sec. 5.3, p. 6, Eq. 15).
- Models: CIFAR-10 59M (128 layers, 2 heads, d = 256, half-size feed-forward and query-key
  projections); enwik8 95M (30 layers, 8 heads, d = 512, merged fixed, stride 128, c = 32); ImageNet
  64 152M (48 layers, 16 heads, d = 512, strided, stride 128) (Sec. 7.1-7.3, pp. 7–8, Table 1).

### Objective

- Next-token log-likelihood, reported in bits per byte (bits per dimension for images) (Sec. 3, p. 2,
  Table 1, p. 8).

### Training and compute

- Adam, 5,000-step linear warmup, gradient clipping 1.0, weight decay 0.01, cosine decay, 8 V100s
  unless noted; half-precision activations and gradients with dynamic loss scaling
  (Sec. 5.6, pp. 6–7, Sec. 6, p. 7).
- CIFAR-10: 48,000 train / 2,000 validation images, 120 epochs, learning rate 0.00035, dropout 0.25
  (Sec. 7.1, pp. 7–8). enwik8: first 90M bytes for training, context 12,288, 80 epochs, dropout 0.40
  (Sec. 7.2, p. 8). ImageNet 64: 70 epochs, dropout 0.01, 7 days on 64 V100s (Sec. 7.3, p. 8).

### Design choices

- Fixed patterns instead of strided for data without periodic structure (C5) (Sec. 4.3, p. 4).
- Recompute attention and feed-forward blocks in the backward pass (gradient checkpointing); dropout
  only at the end of each residual addition, not inside attention (C9) (Sec. 5.4, p. 6, Fig. 4).
- Block-sparse GPU kernels that never compute the masked upper triangle (C10) (Sec. 5.5, p. 6).
- The restructured block and initialisation are there to train very deep networks; no ablation
  isolates them (Sec. 5.2, pp. 5–6).

## Assumptions

- A1: the task is autoregressive modelling of discrete token sequences (raw bytes of images, text or
  audio), scored by log-likelihood (Sec. 3, p. 2)
- A2: the data has a periodic structure that lines up with the stride, as images or some music do
  (needed by the strided pattern) (Sec. 4.3, p. 4)
- A3: the patterns are combined over several attention steps so that every earlier position can still
  reach every later one (Sec. 4.2, p. 4)
- A4: data-centre training compute is available (8 to 64 V100 GPUs, with days of training for the
  largest run) (Sec. 6, p. 7, Sec. 7.3, p. 8)

## Claims

- C1: Valid factorised patterns keep a path from every input to every later output in a constant
  number of attention steps while cutting the effective computation to O(n times the p-th root of n)
  [A3] (Sec. 4.2, p. 4)
- C2: CIFAR-10: the 59M strided model reaches 2.80 bits per dim (2.798 ± 0.004 over 3 seeds) against
  2.85 for the previous best, PixelSNAIL [A1, A2, A3, A4] (Sec. 7.1, p. 8, Table 1, p. 8)
- C3: CIFAR-10 at context 3,072, bits per byte and time per iteration: strided 2.80 and 0.38, dense
  2.82 and 0.54, fixed 2.85 and 0.47 [A1, A2, A3] (Table 2, p. 8)
- C4: enwik8: the 95M fixed model (context 12,288) reaches 0.99 bits per byte (0.992 ± 0.001 over 3
  seeds) against 1.03 for Transformer-XL 88M, and equals Transformer-XL 277M at 0.99
  [A1, A3, A4] (Sec. 7.2, p. 8, Table 1, p. 8)
- C5: enwik8 at context 12,288, bits per byte and time per iteration: fixed 0.99 and 0.55, dense 1.00
  and 1.31, strided 1.13 and 0.35; strided fails on this text data and fixed beats dense [A1, A3]
  (Sec. 7.2, p. 8, Table 2, p. 8)
- C6: enwik8 test loss falls monotonically as the minimum context available at evaluation grows:
  0.9952, 0.9936, 0.9932, 0.9930, 0.9922, 0.9908 at 6,144, 9,216, 10,752, 11,904, 12,096 and 12,160
  of the 12,288 training tokens [A1, A3] (Sec. 7.2, p. 8, Table 3, p. 8)
- C7: ImageNet 64×64: the 152M strided model reaches 3.44 bits per dim (3.437, one run) against 3.52
  for SPN [A1, A2, A3, A4] (Sec. 7.3, p. 8, Table 1, p. 8)
- C8: Classical music at 12 kHz, largest strided model that fits one 16 GB V100: 65,536 steps with
  152M parameters gets 1.97 bits per byte, 262,144 with 25M gets 2.17, 1,048,576 with 3M gets 2.99; a
  4× longer sequence needs about 8× less capacity, and sample quality degrades quickly beyond 65,536
  [A1, A2, A3] (Sec. 7.4, p. 9, Table 4, p. 9)
- C9: Recomputation alone allows training dense-attention networks with hundreds of layers on
  sequences of length 16,384 [] (Sec. 5.4, p. 6)
- C10: A fused softmax kernel that reuses registers runs as fast as a simple nonlinearity, and not
  computing the upper triangle halves the operations [A1] (Sec. 5.5, p. 6)
- C11: In a 128-layer dense-attention CIFAR-10 network, most layers show sparse attention patterns on
  most data points, while several show global or data-dependent patterns that a fixed sparsity
  pattern would affect (visual inspection) [A1] (Sec. 4.1, p. 4, Fig. 2)
- C12: Unconditional ImageNet 64 samples at temperature 1.0 from a 300M model show no artifacts from
  the sparsity patterns and evidence of long-term structure in most images (visual assessment)
  [A1, A2, A3, A4] (Sec. 7.3, p. 9, Fig. 5)
- C13: Audio samples of 65,536 steps (about 5 seconds at 12 kHz) show global coherence over that
  period and a variety of playing styles and tones (qualitative) [A1, A2, A3, A4] (Sec. 7.4, p. 9)

## Implementation notes

- Time/Iter in Table 2 has no unit; read it as relative between rows of one dataset
  (source: assumption)
- The fixed pattern's second set is printed as j mod l in {t, t+1, ..., l} with t = l − c, which read
  literally includes a residue j mod l cannot take; take the last c positions of each block
  (source: assumption)
- Attention over a stride of k: transpose the matrix and compute a local window; fixed positions are
  gathered and computed in blocks (source: Sec. 5.5, p. 6)
- Cast queries and keys to single precision when sampling, since their product can overflow half
  precision (source: Sec. 5.6, p. 7)
- Initialisation: token embedding N(0, 0.125/√d), position embeddings N(0, 0.125/√(d·n_emb)),
  attention and feed-forward weights N(0, 0.125/√d_in), biases and output-logit weights 0
  (source: Sec. 6, p. 7)

## Limitations / open questions

- The authors say sparse patterns' lower loss may come from a useful inductive bias or from an
  optimisation problem with full attention; they do not separate the two (Sec. 7, p. 7, Table 2, p. 8)
- Inconsistency: Sec. 7 and the Table 2 caption say sparse patterns converged to lower loss than full
  attention, but on CIFAR-10 the fixed pattern (2.85) is worse than dense (2.82), and on enwik8 the
  strided one (1.13) is worse than dense (1.00) (Table 2, p. 8)
- No direct comparison on the music data, whose processing details were unavailable (Sec. 7.4, p. 9)
- Inconsistency: Sec. 7.4's "4× length needs about 8× less capacity" fits Table 4's 25M to 3M step;
  the 152M to 25M step is about 6× (reader's arithmetic, Table 4, p. 9)
- Open question: one run on ImageNet 64 and no seeds for the pattern comparison in Table 2.

## Related

- extends [[vaswani2017attention]]: factorises the decoder's masked self-attention into sparse
  patterns.
- related [[dai2019transformerxl]]: the other long-context route, cached segments instead of sparse
  attention; the baseline on enwik8 (C4).
- related [[katharopoulos2020transformers]]: also removes the quadratic cost of attention, by a
  feature map rather than sparsity.
- related [[gu2022efficiently]]: compares with this model on CIFAR-10 density and sampling speed.
- related (our setting), untested: none concrete. We train no model on sequences of tens of thousands
  of steps; block-sparse kernels and recomputation would matter only if a policy's context grew that
  long.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
