---
id: katharopoulos2020transformers
title: "Transformers are RNNs: Fast Autoregressive Transformers with Linear Attention"
authors: [Angelos Katharopoulos, Apoorv Vyas, Nikolaos Pappas, François Fleuret]
year: 2020
venue: ICML 2020
url: https://arxiv.org/abs/2006.16236
arxiv: 2006.16236
doi:
pdf_sha256: 2e655ef4a8d85428b576c8e0827d68f1c97950318ba03c9887c5b019a9a332fd
tags: [linear-attention, kernel-feature-map, recurrent-inference, long-context, efficient-transformer, sequence-model]
area: memory
area2:
status: read
read: 2026-12-12
---

# Transformers are RNNs: Fast Autoregressive Transformers with Linear Attention

## TL;DR

Replaces softmax attention with a kernel feature-map dot product, linear in sequence length; with
causal masking each layer is an RNN with a fixed-size state. On CIFAR-10, 4,462x the throughput of
uncached softmax (over 50x cached) at similar bits/dim; speech error is worse (8.08 vs 5.12).

## Problem

Softmax attention costs time and memory quadratic in the sequence length, which limits context. In
autoregressive inference each step also has to attend over all earlier steps, so the cost per step
grows with length. Earlier efficient attention (sparse factorisation, Reformer's hashing) made
long sequences cheaper to train but did not speed up autoregressive inference (p. 1).

## Method

### Setup

A transformer layer is T_l(x) = f_l(A_l(x) + x), with A_l the self-attention over N vectors and
f_l a per-position two-layer network (Eq. 1, p. 3). Attention is rewritten as a weighted average
with any non-negative similarity, V'_i = Σ_j sim(Q_i, K_j) V_j / Σ_j sim(Q_i, K_j) (Eq. 3, p. 3).
Experiments: a synthetic copy task, attention benchmarks, pixel-by-pixel image generation (MNIST,
CIFAR-10) and speech recognition (WSJ), against softmax and Reformer (Sec. 4, p. 5).

### Architecture and sizes

- **Linear attention:** take sim(q, k) = φ(q)^T φ(k) and regroup the matrix products:
  V'_i = φ(Q_i)^T [Σ_j φ(K_j) V_j^T] / φ(Q_i)^T [Σ_j φ(K_j)]. Both sums are computed once and
  reused for every query (Eq. 4-6, p. 3). The experiments use φ(x) = elu(x) + 1 (Eq. 7, p. 4).
- **Causal and recurrent form:** the sums run over j ≤ i (Eq. 8-12, p. 4). Per layer:
  s_0 = 0, z_0 = 0, s_i = s_{i-1} + φ(x_i W_K) (x_i W_V)^T, z_i = z_{i-1} + φ(x_i W_K),
  y_i = f_l(φ(x_i W_Q)^T s_i / (φ(x_i W_Q)^T z_i) + x_i) (Eq. 16-20, p. 5).
- **Sizes:** MNIST 8 layers, 8 heads, embedding 256 (32 per head), feed-forward 4x, mixture of 10
  logistics output; CIFAR-10 the same layer with 16 layers (p. 6, p. 7). Speech 9 layers, 6 heads
  (p. 8). Copy task 4 layers, 8 heads (p. 6).

### Objective

Autoregressive likelihood for images, reported as bits per dimension (p. 6, p. 7); CTC loss on
per-frame phonemes for speech, which is not autoregressive (p. 7); cross-entropy on the copy task
(Fig. 2, p. 6).

### Training and compute

- Images: RAdam, learning rate 1e-4. MNIST 250 epochs, batch 10 for all methods. CIFAR-10 7 days
  per method; softmax at batch 1 (all that fits an NVidia P40, 24 GB), linear and Reformer at
  batch 4 (p. 7).
- Speech: WSJ, 80 hours, 40 mel filterbanks, 800 frames per sequence on average, 2,400 at most;
  RAdam 1e-4, halved when validation error stops improving; trained to convergence
  (p. 8, p. 12).
- Speech Bi-LSTM baseline: 3 layers of hidden size 320, Adam at 1e-3, reduced when validation
  error stops decreasing (Sec. 4.3, p. 8). The RAdam settings above are the transformers'.
- Copy task: length up to 128, 10 symbols, batch 64, RAdam 1e-3, then 1e-4 after 3,000 updates
  (p. 5, p. 6).
- The constant-memory gradient is about 200 lines of CUDA; the rest is PyTorch (p. 5).

### Design choices

- **A positive finite feature map instead of softmax's kernel:** the exponential kernel's feature
  map is infinite-dimensional (Sec. 3.2.1, p. 3); C7. The paper cites Tsai et al. 2019 for a
  polynomial kernel working as well as exponential or RBF; degree 2 costs O(N D^2 M), favourable
  when N > D^2 (p. 3).
- **elu + 1, not relu:** to avoid zero gradients for negative inputs; argued, not ablated (p. 4).
- **Own backward pass** for constant-memory cumulative sums: C6.
- **Keep the state between steps** instead of recomputing attention: C3, C4.

## Assumptions

- A1: attention is causally masked, so position i is influenced only by positions up to i
  (Sec. 3.3, p. 4)
- A2: the similarity is φ(q)^T φ(k) for a finite-dimensional feature map with non-negative
  scores, elu(x) + 1 in the experiments, in place of softmax's exponential kernel
  (Sec. 3.2, Sec. 3.2.1, p. 3, p. 4)
- A3: baselines are PyTorch's default softmax transformer and a PyTorch reimplementation of
  Reformer without reversible layers; linear attention has its own CUDA gradient (Sec. 4, p. 5)
- A4: the softmax baseline of the main tables recomputes attention at inference and keeps no
  key/value cache (Sec. 4.2, p. 6)
- A5: image models generate pixel by pixel: MNIST (784 pixels, 8 layers) and CIFAR-10 (3,072
  values, 16 layers), embedding 256, 8 heads (Sec. 4.2, p. 6, p. 7)
- A6: image throughput is for many images generated in parallel on one GPU, where a method's
  memory use limits how many (reader's inference, Sec. 4.2.1, p. 7)
- A7: CIFAR-10 models get equal wall-clock time (7 days), not equal epochs or batch size
  (Sec. 4.2.2, p. 7)
- A8: speech is non-autoregressive CTC on WSJ, 9 layers and 6 heads (Sec. 4.3, pp. 7-8)
- A9: the convergence test is a synthetic copy task of length up to 128 with 10 symbols, 4 layers
  (Sec. 4.1.1, p. 5, p. 6)
- A10: time and memory benchmarks are one forward and backward pass of the attention on synthetic
  input, on a GTX 1080 Ti (11 GB), reported per sample (Sec. 4.1.2, p. 6)

## Claims

- C1: A feature-map similarity plus matrix associativity cuts attention's time and memory from
  quadratic to linear in the sequence length N: O(NCM) multiply-adds for C feature dimensions and
  M value dimensions, against O(N^2 max(D, M)) for softmax attention with key size D, which also
  has to store the full attention matrix for gradients [A2] (Sec. 3.2, Sec. 3.2.1, p. 3)
- C2: With causal masking, linear attention needs only two running sums, each updated from its
  previous value in constant time, so it stays linear in N [A1, A2] (Eq. 9-12, Sec. 3.3, p. 4)
- C3: A causally masked linear-attention layer is an RNN over time with two hidden states, an
  attention memory and a normaliser, updated by one input at a time; the authors say the same
  rewriting applies to any causal transformer, in theory also softmax [A1, A2] (Sec. 3.4, Eq. 16-20,
  p. 5)
- C4: At inference the linear transformer's time and memory per prediction are constant, while the
  paper gives a transformer's cost per step as growing with the square of the current length,
  because attention is computed for all previous steps [A1, A2, A4] (Sec. 3.3.2, p. 4)
- C5: A softmax transformer that caches keys and values is also a recurrent model, but its state
  grows in proportion to the length and its complexity stays quadratic in it; the linear model's
  state has fixed dimensions and computing state i costs the same for every i [A1, A2]
  (App. C.1, p. 12)
- C6: Computing the gradients as cumulative sums gives causal linear attention O(NCM) time and
  O(N max(C, M)) memory in the forward and backward passes; a naive autograd version stores every
  intermediate sum and uses max(D, M) times more memory [A1, A2]
  (Sec. 3.3.1, Alg. 1, App. A, p. 4, p. 5, pp. 11-12)
- C7: Exact softmax attention cannot be linearised this way, because the feature map of the
  exponential kernel is infinite-dimensional [] (Sec. 3.2.1, p. 3)
- C8: In the synthetic benchmark linear and Reformer attention scale linearly and softmax
  quadratically in time and GPU memory; linear is faster and uses less memory than softmax and
  Reformer (1, 4, 8 hash rounds) in every configuration. Softmax fits up to length 4,096, Reformer
  with 4 or 8 rounds up to 16,384 [A2, A3, A10] (Sec. 4.1.2, Fig. 1, p. 6)
- C9: On the copy task linear attention converges smoothly and reaches the same loss as softmax,
  lower than Reformer's [A2, A3, A9] (Sec. 4.1.1, Fig. 2, p. 6)
- C10: MNIST generation (bits/dim; images per second): softmax 0.621; 0.45, LSH-1 0.745; 0.68,
  LSH-4 0.676; 0.27, linear 0.644; 142.8, which is 317x softmax [A2, A3, A4, A5, A6]
  (Table 1, p. 7)
- C11: CIFAR-10 generation (bits/dim; images per second): softmax 3.47; 0.004, LSH-1 3.39; 0.015,
  LSH-4 3.51; 0.005, linear 3.40; 17.85, which is 4,462x softmax. Linear completes 3 times more
  epochs than softmax in the same 7 days [A2, A3, A4, A5, A6, A7] (Table 2, p. 7)
- C12: Against softmax with cached keys and values, linear throughput is 142.8 vs 7.56 images/s on
  MNIST and 17.85 vs 0.32 on CIFAR-10 (the paper: more than 50x faster on CIFAR-10)
  [A2, A3, A5, A6] (App. C.1, Table 4, p. 12, p. 13)
- C13: One image at batch size 1, seconds on GPU: MNIST linear 7.3, softmax 10.2, cached softmax
  10.4; CIFAR-10 linear 61.3, softmax 300.1, cached softmax 70.4. On CPU: MNIST 5.5, 72.6, 7.4;
  CIFAR-10 45.1, 8,651.4, 71.9. Reformer (1 or 4 rounds) is slower than linear in all four
  settings [A2, A3, A4, A5] (App. C.2, Table 5, p. 13)
- C14: At batch size 1 linear is the only method faster on CPU than on GPU on both datasets; the
  authors attribute it to attention being so cheap that the loop over the sequence becomes the
  bottleneck [A2, A3, A4, A5] (App. C.2, p. 13)
- C15: On MNIST only the states s_i and z_i are kept between pixels, so generation memory is
  constant in the length and 10,000 images can be generated at once on one GPU; softmax and
  Reformer need memory that grows with the length [A1, A2, A3, A4, A5] (Sec. 4.2.1, p. 7)
- C16: WSJ speech recognition (validation phoneme error rate; seconds per epoch): Bi-LSTM 10.94;
  1,047, softmax 5.12; 2,711, LSH-4 9.33; 2,250, linear 8.08; 824. Linear beats the Bi-LSTM and
  Reformer on both and is over 3x faster per epoch than softmax, which has lower error
  [A2, A3, A8] (Table 3, Sec. 4.3, p. 8)
- C17: In training curves linear converges faster than Reformer and, in the autoregressive image
  experiments, on par with softmax; on speech softmax converges significantly better than both
  [A2, A3, A5, A7, A8] (App. B, Fig. 5, p. 12)

## Implementation notes

- State per layer and head: s is C x M and z is C numbers. With elu + 1, C equals the head's key
  size, so the image models' 8 heads of 32 give 8 x (32 x 32 + 32) = 8,448 numbers per layer
  (source: assumption, worked out from Eq. 18-19, p. 5 and the sizes on p. 6 and p. 7)
- The sums include the current input, so a position attends to itself (source: Eq. 18-20, p. 5)
- A new sequence or episode starts from s = 0 and z = 0 (source: Eq. 16-17, p. 5)
- No epsilon in the denominator and no numeric precision for the sums are given; elu + 1 is
  positive, so add a small epsilon only against underflow (source: assumption)
- The paper states no positional encoding; POPGym found one necessary when it used the model as
  its FART baseline (source: [[morad2023popgym]])
- Dropout and the feed-forward activation of the experiments are not stated (source: assumption
  that the authors' code settles them)
- Code: https://linear-transformers.com/ (source: p. 5); not read
- Venue: ICML 2020 (source: arXiv comment and the footer on p. 1). Copy read: arXiv v3,
  under arXiv's non-exclusive licence (source: arXiv abstract page, 2026-12-12)

## Limitations / open questions

- Exact softmax is out of reach (C7), so weights trained with softmax attention are not reused;
  the authors suggest random Fourier features for an RBF kernel might allow it (p. 8).
- Accuracy is below softmax on speech (C16) and on MNIST bits/dim (C10). On CIFAR-10 linear's
  better score than softmax comes at equal wall-clock time, with more epochs and a larger batch,
  and LSH-1 is slightly better still (C11).
- The headline speed-ups compare against softmax without a key/value cache at large parallel batch.
  Against cached softmax at batch 1 the gain in C13 is 1.42x (MNIST) and 1.14x (CIFAR-10) on GPU,
  and 1.3x and 1.6x on CPU, at these lengths.
- Reader's reading of the costs in C4 and C5: without a cache softmax attention costs on the order
  of the length squared at one step and cubed over a sequence; with cached keys and values, linear
  in the length at one step and quadratic over a sequence. C5's "quadratic" is the latter total.
- Reader's approximate reading of Fig. 2 (log scale, p. 6): softmax is roughly ten times or more
  below linear from about step 3,000 to 6,000, then rises; the two come together only late in
  training. The only Reformer plotted is LSH-4.
- Reader's reading of Fig. 5b (CIFAR-10, p. 12): per epoch, softmax is well ahead of linear until
  it stops near epoch 20, and linear is not visibly ahead of LSH-1 or LSH-4. This sits uneasily
  with the caption's "on par with softmax" and "consistently faster than Reformer".
- Internal inconsistency: Table 2's caption says 4,000x faster than "the baselines"; the table's
  4,462x is against softmax, and against LSH-1 it is about 1,190x (reader's arithmetic).
- Internal inconsistency: App. C.2 says almost 6.6x faster than softmax for one CIFAR-10 image;
  Table 5 gives 4.9x on GPU and 191.8x on CPU. 300.1 / 45.1 (softmax GPU over linear CPU) is
  about 6.65 (reader's arithmetic, p. 13).
- "Constant memory" for the gradient (Sec. 3.3.1) is about the running sums; the stated total is
  O(N max(C, M)) (p. 4).
- Sec. 4.3 gives the speech models 6 heads with "the same embedding dimensions" as the image
  models, whose 256 does not divide by 6 (p. 8).
- Open question: s and z only accumulate, with no forgetting or gating. What an old input still
  contributes after very many steps, and the numerics of the growing sums, are not studied.
- Open question: the paper has no reinforcement-learning, control or recall-over-long-gaps
  experiment; its longest real sequences are 3,072 steps. POPGym tests the model in RL, with poor
  results ([[morad2023popgym#C3]], [[morad2023popgym#C4]]).

## Related

- extends [[vaswani2017attention]]: keeps the architecture and replaces softmax attention with a
  kernel feature-map dot product.
- related [[dai2019transformerxl]]: extends context by caching past segments, which the paper
  notes keeps the vanilla asymptotic cost (p. 2).
- related [[gu2022efficiently]]: S4's comparison puts Linear Transformer at least level on training
  speed and lower on memory ([[gu2022efficiently#C4]]); both can run as a fixed-state recurrence.
- related [[gu2024mamba]]: a later fixed-state recurrence in which each token also sets how much
  of the state is kept, which these running sums cannot do.
- related [[morad2023popgym]]: runs this model as its FART baseline, with an added positional
  encoding, as a memory under PPO: mean MMER 0.138 against GRU's 0.349
  ([[morad2023popgym#C3]]), among "the worst contenders" ([[morad2023popgym#C4]]).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
