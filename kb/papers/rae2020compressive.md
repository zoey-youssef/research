---
id: rae2020compressive
title: Compressive Transformers for Long-Range Sequence Modelling
authors: [Jack W. Rae, Anna Potapenko, Siddhant M. Jayakumar, Chloe Hillier, Timothy P. Lillicrap]
year: 2020
venue: ICLR 2020
url: https://arxiv.org/abs/1911.05507
arxiv: 1911.05507
doi:
pdf_sha256: 0c650936864a36739c8c34f4860e64fa01ab146c21494e0ebd3a701b4f608768
tags: [transformer, compressive-memory, long-context, auxiliary-loss, language-modeling, rl-memory, speech]
area: memory
area2:
status: read
read: 2026-12-05
---

# Compressive Transformers for Long-Range Sequence Modelling

## TL;DR

Instead of discarding Transformer-XL's oldest cached activations, compresses them by rate c into a
second FIFO memory, trained by an attention-reconstruction loss. Gets 17.1 PPL on WikiText-103 and
0.97 bpc on enwik8, adds the PG-19 books benchmark, and shows speech and one RL memory task.

## Problem

Transformers keep every past activation (depth × memory × dimension), so attention compute and storage
grow with context. Sparse attention cuts compute but not storage and often needs custom kernels;
Transformer-XL simply discards activations older than its memory (Sec. 1, pp. 1–2, Sec. 2).

## Method

- **Two FIFO memories per layer** on a Transformer-XL base with its relative positions: n_m recent
  activations and n_cm compressed ones; attention reads both. After a segment of n_s steps, the n_s
  oldest memories are compressed to floor(n_s / c) vectors and pushed into compressed memory; the
  oldest compressed entries fall off. Memories start at zero (Sec. 3.1, p. 3, Alg. 1, Fig. 1).
- **Compression functions f_c:** max or mean pooling (kernel and stride c), 1D convolution (same),
  dilated convolution, and "most-used" (keep the memories with the highest average attention). Only
  the convolutions have parameters (Sec. 3.2, p. 4).
- **Training f_c:** either task gradients through BPTT (needs long unrolls for old memories) or a local
  loss: auto-encoding, ||old_mem − g(new_cm)||₂ with learned g, or **attention reconstruction**,
  ||attn(h, old_mem) − attn(h, new_cm)||₂ per layer, using content-only attention with the layer's
  weights, stop-gradient on h, old_mem and those weights. The latter is lossy and worked best.
  Compression gradients never reach the main network, so no loss-mixing weight is needed
  (Sec. 3.2, p. 4, Alg. 2).
- **Cost and range.** Transformer-XL with memory n over l layers reaches l × n at attention cost
  O(n_s² + n_s·n); here the reach is l × (n_m + c·n_cm) at O(n_s² + n_s(n_m + n_cm)). With
  n_m = n_cm = n/2 and c = 3 the reach doubles at equal attention cost (Sec. 3.3, p. 4).
- **PG-19:** 28,752 Project Gutenberg books published before 1919, 10.9GB, average 69K words, open
  vocabulary; 28,602 / 50 / 100 books train / valid / test. Perplexity is normalised per word with the
  paper's word counts, whatever the tokeniser (Sec. 4, pp. 4–6, Table 1, Table 2).
- **Optimisation:** Adam; linear warmup 1e-6 to 3e-4 and cosine decay; 4,000 warmup and 100,000 decay
  steps for character models, 16,000 and 500,000 for word models; gradient norm clipped at 0.1
  ("crucial"); after 60,000 iterations updates are applied only every 4 steps (Sec. 5, p. 6).

## Assumptions

- A1: long contiguous sequences are processed in segment order with the state carried over and never
  reset in training (Sec. 3.1, p. 3, App. E, p. 16)
- A2: the task contains long-range structure; without it the model is unlikely to help
  (Sec. 6, p. 10)
- A3: what later steps need from old activations survives a fixed-rate, once-only compression
  (reader's inference, Sec. 3.1, p. 3)
- A4: the task is next-step prediction on a single data stream (text or raw audio) scored by likelihood
  (reader's inference, Sec. 5, pp. 6–9)
- A5: the agent learns online with IMPALA from visual observations in a simulated 3D environment, with
  the model replacing its LSTM (Sec. 5.7, p. 10)

## Claims

- C1: WikiText-103 test perplexity: 18-layer Compressive Transformer 17.1, against 18.1 for the
  authors' Transformer-XL and 18.3 for the published one; without tuning memory sizes on validation it
  gets 17.6 (n_s = n_m = n_cm = 512, convolution) [A1, A2, A3, A4] (Table 6, p. 8, Sec. 5.3, p. 7)
- C2: With naive dynamic evaluation (one more training epoch on the test set, using its labels) it gets
  16.1, against a published 16.4 for a more elaborate method on Transformer-XL [A1, A2, A3, A4]
  (Sec. 5.3, p. 7)
- C3: By training-set word frequency (>10K, 1K–10K, 100–1K, <100), WikiText-103 perplexity is 7.6,
  55.9, 158, 937 against Transformer-XL's 7.8, 61.2, 188, 1,123: the gain is larger on rare words; the
  paper's relative gains are 2.6%, 9.5%, 21%, 19.9% (5.8% overall) [A1, A2, A3, A4] (Table 7, p. 8)
- C4: enwik8: 24-layer Compressive Transformer 0.97 bpc, against 0.98 for the authors' Transformer-XL
  and the Adaptive Transformer and 0.99 for the published Transformer-XL. Training used memory 768 +
  compressed 1152 at c = 3 (Transformer-XL: memory 2304); evaluation compressed memory 3072
  (Transformer-XL: 4096) [A1, A2, A3, A4] (Table 4, p. 6, Sec. 5.2, pp. 6–7)
- C5: PG-19, 36 layers: valid / test word perplexity 43.4 / 33.6 against Transformer-XL's 45.5 / 36.3
  (window, memory and compressed memory 512, c = 2; Transformer-XL: window 512, attention window 1024)
  [A1, A2, A3, A4] (Table 3, p. 6, Sec. 5.1, p. 6)
- C6: enwik8 bpc by compression function and loss, best rate of 2, 3, 4 per row: conv + attention loss
  0.973, dilated conv + attention 0.977, most-used 0.980, mean pooling 0.982, conv + auto-encoding
  0.984, max pooling 0.986, conv + BPTT only 0.996 (unroll doubled, batch halved)
  [A1, A3, A4] (Table 5, p. 6, Sec. 5.2, p. 7)
- C7: Test performance is best at an intermediate compressed-memory size: enwik8 bpc 1.01, 0.99, 0.98,
  0.97, 1.00 at 512, 1024, 2048, 3072, 4096; WikiText-103 perplexity 18.2, 17.9, 17.6, 17.1, 17.7 at
  256, 512, 1024, 1536, 2048 [A1, A3, A4] (Table 8, Table 9, App. B, p. 15)
- C8: On enwik8, average attention rises from the oldest regular-memory bucket to the compressed memory
  (most attention stays on the current segment), which the authors take as evidence that salient
  information is preserved [A1, A4] (Fig. 2, Sec. 5.5, pp. 8–9)
- C9: Attention-reconstruction loss is about ten times lower on enwik8 than on WikiText-103; layer 1 is
  highly compressible and there is no clear trend with depth [A1, A4]
  (Fig. 6, App. A, p. 15, Sec. 5.4, p. 7)
- C10: For long-context training, lowering the learning rate to (near) zero mid-training degrades even
  training performance for both models, and applying updates less often helps: the Transformer-XL
  enwik8 baseline went from 0.995 to 0.984 bpc with updates every 4 steps, at negligible extra cost
  [A1, A4] (Sec. 5.5.1, pp. 8–9, Fig. 3)
- C11: On 24kHz unconditional speech (24.6 hours; about 40M parameters each), a 20-layer Compressive
  Transformer (c = 4) has slightly lower test NLL than a 30-layer WaveNet and beats a 20-layer
  Transformer-XL; the attention models train at half WaveNet's speed, and training stopped before
  convergence (at most a week) [A1, A3, A4] (Fig. 4, Sec. 5.6, p. 9)
- C12: On DMLab rooms_select_nonmatching_object (memory and compressed memory 64, 3 seeds), the best
  compressive agents solve the task at human level, c = 1 does not reach the same proficiency, and
  c = 4 is best; speed and stability of learning tend to rise with c up to a limit
  [A2, A3, A5] (Fig. 5, Sec. 5.7, p. 10)
- C13: PG-19 samples from short prefixes are slightly out of distribution, since the model is trained
  without state resets and its memories are then empty; quality usually improves toward the end of a
  sample [A1, A4] (App. E, p. 16)

## Implementation notes

- enwik8 best model: width 1024, 8 heads, 24 layers, MLP 3072, window 768, memory 768, 1D-convolution
  compression at rate 3; split 90MB / 5MB / 5MB (source: App. B, p. 15, Sec. 5.2, p. 6)
- WikiText-103 model: width 1024, 16 heads, 18 layers, MLP 4096, adaptive inputs, window and memory
  512; 64 TPU v3, batch 128, a little over 12 hours (source: App. B, p. 15, Sec. 5.3, p. 7)
- PG-19: 32,000-subword vocabulary (tfds SubwordTextEncoder), 256 TPU v3 cores, batch 512, about 100
  billion subword tokens (source: Sec. 5.1, p. 6)
- RL: IMPALA framework and agent otherwise unchanged, fixed learning rate 1.5e-5, entropy cost 2e-3
  (source: Sec. 5.7, p. 10)
- The layers, kernel details and initialisation of the dilated convolution and of the auto-encoder g,
  and how the compression optimiser is configured, are not given (source: Sec. 3.2, p. 4)
- Reset both memories at game or episode boundaries, and train with such resets if deployment starts
  from empty memory, given C13 (source: assumption)
- For P2: the attention-reconstruction loss needs no long-horizon gradient, but it keeps what current
  queries attend to, not what a later reward will need; check it on a delayed-cue task before relying
  on it (source: assumption)

## Limitations / open questions

- Added complexity, with little expected benefit on tasks without long-range reasoning
  (Sec. 6, p. 10)
- The conclusion argues it is beneficial not to compress the past immediately (Sec. 6, pp. 10–11)
- Long-horizon credit: the compressor learns from a local loss and no task gradient reaches it, except
  in the BPTT row, which did worst (Sec. 3.2, p. 4, Table 5, p. 6)
- Inconsistency: Sec. 5.3 reports c = 4 and tuned memory 500 / compressed 1500 for the 17.1 result;
  App. B says the best model used rate 3, memory 512, compressed 1536; Table 6 labels both models
  M=1024 (p. 7, p. 8, p. 15)
- Inconsistency: Table 7's 1K–10K and <100 gains match the difference divided by the Compressive score (9.5%, 19.9%), the >10K one
  rounds the same either way, and 100–1K (188 vs 158) gives 19.0% that way or 16.0% relative to TXL,
  not 21%. Relative to TXL the 1K–10K and <100 gains are 8.7% and 16.6% (p. 8)
- Inconsistency: "≈5% higher probability" over the prior 18.3 does not match 18.3 / 17.1 = 1.07
  (reader's arithmetic, Sec. 5.3, p. 7)
- Inconsistency (speech): 3840 samples at 24kHz are 160ms, not "roughly 80ms"; "768 memory + 768
  compressed" is 1536, not the stated total 1,568 (Sec. 5.6, p. 9)
- The speech comparison is not converged and the RL evidence is one DMLab task with 3 seeds, not video
  or Atari (Sec. 5.6, Sec. 5.7, pp. 9–10)
- Open question: in the RL task, does c > 1 help only because it lengthens the window? The c = 1 agent
  has the same slot count and a shorter reach (Sec. 5.7, p. 10)

## Related

- extends [[dai2019transformerxl]]: keeps its memory and relative positions, and compresses what it
  would discard.
- related [[parisotto2020stabilizing]]: the other transformer-as-agent-memory line on DMLab, which
  changes the block for RL stability rather than the memory.
- related [[zhang2024beacon]]: compresses context into added beacon tokens for a frozen LLM.
- related [[bulatov2022recurrent]]: carries a few memory tokens across segments, trained by BPTT.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
