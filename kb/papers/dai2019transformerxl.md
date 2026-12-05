---
id: dai2019transformerxl
title: "Transformer-XL: Attentive Language Models Beyond a Fixed-Length Context"
authors: [Zihang Dai, Zhilin Yang, Yiming Yang, Jaime Carbonell, Quoc V. Le, Ruslan Salakhutdinov]
year: 2019
venue: ACL 2019
url: https://arxiv.org/abs/1901.02860
arxiv: 1901.02860
doi:
pdf_sha256: 6aa192b22820267309e8e7c501c514a3a3055256d9c8691b106c7f53f9098671
tags: [transformer, segment-recurrence, relative-position, language-modeling, long-context]
area: memory
area2:
status: read
read: 2026-12-05
---

# Transformer-XL: Attentive Language Models Beyond a Fixed-Length Context

## TL;DR

Caches each layer's hidden states from earlier segments (no gradient) as extra keys and values, and
adds a relative positional attention score. Best reported on WikiText-103 (18.3 PPL), enwik8
(0.99 bpc), text8, One Billion Word and unfinetuned Penn Treebank; up to 1,874x faster evaluation.

## Problem

A transformer language model trained on separate fixed-length segments cannot use dependencies longer
than a segment, and the first tokens of each segment lack context ("context fragmentation"). Its
evaluation slides the window one token at a time and recomputes everything, which is very expensive
(Sec. 1, p. 1, Sec. 3.1, p. 3, Fig. 1).

## Method

- **Segment-level recurrence.** For layer n and segment τ+1, the previous segment's layer n-1 states
  are passed through stop-gradient and concatenated before the current ones; keys and values come from
  this extended sequence, queries only from the current segment. The gradient stays within a segment
  (Sec. 3.2, p. 3, Fig. 2a).
- **Memory length M.** More than one old segment can be cached (m ∈ R^{M×d} per layer). Training uses
  M equal to the segment length; evaluation raises it several times (Sec. 3.2, p. 4).
- **Reach.** The dependency shifts one layer down per segment, so the longest possible dependency grows
  as O(N × L) for N layers and segment length L, unlike an RNN's same-layer recurrence. The authors call
  it analogous to truncated BPTT, but caching a sequence of states rather than the last one (p. 4).
- **Relative positional encoding.** Absolute encodings would give token j of two segments the same
  position. The attention score becomes q·k_E(x_j) + q·W_{k,R}R_{i-j} + u·k_E(x_j) + v·W_{k,R}R_{i-j}:
  content, content-dependent position, global content bias and global position bias. R is a fixed
  sinusoid table, u and v are learned, and content and position keys have separate projections
  (Sec. 3.3, pp. 4–5). Shaw et al.'s form keeps only the first two terms.
- **Per layer.** Memory-extended attention, then Linear plus residual with LayerNorm after it, then the
  position-wise feed-forward layer (Sec. 3.3, p. 5).
- **Cheap relative term.** i - j takes only M + L values, so those vectors are computed once and the
  L × (M+L) score matrix is obtained by row shifts (App. B, p. 12).
- **Cost against context (reader's derivation from Sec. 3.2).** Cached state is N × M × d per sequence
  and each layer's attention is L × (M+L), so both grow linearly with the context kept; nothing is
  compressed or dropped except states older than M.

## Assumptions

- A1: the task is autoregressive next-token prediction on text (words or characters), scored by
  perplexity or bits per character (Sec. 3, p. 2, Sec. 4.1, pp. 5–6)
- A2: segments come in corpus order, so the cached states are the true preceding context of the current
  segment (Sec. 3.2, p. 3)
- A3: what must be carried across segments can be learned with the gradient confined to the current
  segment, the cached states being fixed inputs (reader's inference, Sec. 3.2, p. 3)
- A4: the context a prediction needs fits in the M cached positions per layer; older states are
  discarded (reader's inference, Sec. 3.2, p. 4)

## Claims

- C1: WikiText-103 (attention length 384 training, 1600 evaluation): Transformer-XL Large (257M) gets
  perplexity 18.3 against 20.5 for the best previous result (247M, contemporary), and the 151M model
  24.0 against 33.0 for QRNN (151M) and 29.9 for Hebbian + Cache [A1, A2, A3, A4] (Table 1, p. 6)
- C2: enwik8: the 12-layer model (41M) gets 1.06 bpc against 1.11 for the 12-layer vanilla transformer
  (44M) and equals the 64-layer one (235M, 1.06) with about 17% of its parameters; 18 layers (88M) get
  1.03 and 24 layers (277M) 0.99, with attention length 784 training and 3800 evaluation and no
  auxiliary losses [A1, A2, A3, A4] (Table 2, p. 6)
- C3: text8, reusing the enwik8 model and hyperparameters without tuning: 24 layers (277M) get 1.08 bpc
  against 1.13 for the 64-layer vanilla transformer (235M) [A1, A2, A3, A4] (Table 3, p. 6)
- C4: One Billion Word, whose shuffled sentences leave only short-term dependency: Large (0.8B) gets
  21.8 and Base (0.46B) 23.5 against the best previous single-model 23.7 (1.0B) [A1, A2]
  (Table 4, p. 6, Sec. 4.1, p. 7)
- C5: Word-level Penn Treebank (1M training tokens, variational dropout and weight averaging): 54.52
  perplexity at 24M, the best without two-step finetuning (next 55.3); the finetuned AWD-LSTM-MoS
  (54.44) is still slightly better [A1, A2] (Table 5, p. 7)
- C6: WikiText-103 ablation at 128M, best perplexity: recurrence + their encoding 26.77; recurrence +
  Shaw encoding 27.94; their encoding without recurrence 29.02; the vanilla transformer setting of
  Al-Rfou et al. (without its two auxiliary losses) 31.16 [A1, A2, A3] (Table 6, p. 8)
- C7: A model trained with backpropagation length 128 can attend further at evaluation when it uses
  their encoding: the 151M model goes from 23.43 at the training length to 23.35, 23.16 and 23.09 at
  attention lengths 300, 450 and 640; no Shaw or absolute-encoding row improves on its training-length
  perplexity [A1, A2, A3] (Table 6, p. 8, Sec. 4.2, p. 7)
- C8: At equal GPU memory, recurrence with backpropagation length 128 beats no recurrence with a longer
  one: 26.77 vs 27.98 (length 176, full loss) and 28.33 vs 28.83 (128 vs 172, partial loss)
  [A1, A2, A3] (Table 10, App. A, p. 12)
- C9: Recurrence helps even where long dependency is absent, by removing context fragmentation: on One
  Billion Word a 20-layer model of about 0.3B (400K steps) gets 25.2, against 25.7 with Shaw encodings
  and 27.1 without recurrence [A1, A2] (Table 7, p. 8, Sec. 4.2, p. 7)
- C10: Relative effective context length (RECL) at r = 0.1 / 0.5 / 1.0 in the 151M group:
  Transformer-XL 900 / 800 / 700 words, QRNN 500 / 400 / 300, LSTM 400 / 300 / 200. In the 128M group:
  Transformer-XL 700 / 600 / 500, with Shaw encoding 400 / 400 / 300, without recurrence 300 at all r,
  vanilla transformer 128 at all r [A1] (Table 8, p. 8, Sec. 4.3, App. C, pp. 13–14)
- C11: Reusing cached states makes per-token evaluation on one GPU much faster than Al-Rfou et al.'s
  sliding window: 363x, 773x, 1,409x and 1,874x at attention lengths 800, 1800, 2800 and 3800
  [A1, A2] (Table 9, Sec. 4.5, p. 8)
- C12: With recurrence the longest possible dependency length grows linearly in both the number of
  layers and the segment length, O(N × L) [A2] (Sec. 3.2, pp. 3–4, Fig. 2b)
- C13: In the best WikiText-103 model (16 layers, 10 heads, memory 640) attention averaged over
  validation tokens concentrates on nearby tokens, but some heads spread over the whole memory
  [A1, A2] (App. D, pp. 14–15, Fig. 5, Fig. 6)
- C14: Trained on WikiText-103 only, the model continues a seed of at most 512 tokens with top-40
  sampling into coherent articles that keep section structure and topic, with invented content; shown by
  three non-cherry-picked samples of 500, 500 and 1,000 tokens [A1] (App. E, pp. 16–19, Sec. 4.4)

## Implementation notes

- The paper gives no optimiser, schedule, batch size, dropout or per-dataset architecture table; it
  points to the released TensorFlow and PyTorch code for hyperparameters (source: footnote 1, p. 1,
  Abstract; code github.com/kimiyoung/transformer-xl, not inspected)
- Training memory length equals the segment length; evaluation uses a multiple of it
  (source: Sec. 3.2, p. 4)
- Clear the memory at episode or game boundaries when the stream is gameplay rather than a corpus
  (source: assumption)
- Cached states were computed by earlier weights (during training) and are tied to that network; for RL
  replay or off-policy data, decide whether to recompute them or store them (source: assumption)
- For P2 (long-horizon memory in a cross-game policy): the cache buys context at linear memory and
  attention cost, and carries no gradient past one segment, so a cue-and-use gap longer than a segment
  is only learnable if the cue is already retained for other reasons (source: assumption)

## Limitations / open questions

- Gradients do not cross segments; only the forward pass carries information (Sec. 3.2, p. 3)
- Caching costs extra memory; the equal-memory comparison is one ablation on WikiText-103 (App. A, p. 12)
- Inconsistency: the Abstract's "80% longer than RNNs and 450% longer than vanilla Transformers"
  mixes RECL groups. 900 vs QRNN's 500 (151M group) is the 80%; against LSTM it is 125%. The 450%
  matches 700 vs 128 in the 128M group (447%). All are r = 0.1 (Table 8, p. 8)
- Inconsistency: Table 1's 151M model scores 24.0, while Table 6's 151M model scores 23.09–23.43; the
  split or run behind each is not stated (Table 1, p. 6, Table 6, p. 8)
- Inconsistency: Sec. 4.1 gives evaluation length 1600 for WikiText-103, while App. D says the SoTA
  model relies on memory 640 (p. 6, p. 14)
- The text says absolute encodings work well only with half losses, but Table 6 has no absolute
  encoding with full loss (Sec. 4.2, p. 7, Table 6, p. 8)
- Open question: no multiple seeds or error bars are reported for any result.
- Open question: all evidence is text language modelling; nothing is tested on control, games or
  delayed-reward credit.

## Related

- extends [[vaswani2017attention]]: adds segment recurrence and a relative-position attention score.
- related [[parisotto2020stabilizing]]: GTrXL stabilises this architecture as an RL agent's memory.
- related [[bulatov2022recurrent]]: replaces the per-layer cache with a few memory tokens trained by
  BPTT across segments, and uses Transformer-XL as the baseline.
- related [[cherepanov2026recurrent]]: reuses Transformer-XL cached states in an offline-RL
  Decision Transformer.
- related [[baker2022video]]: VPT's Minecraft policy uses Transformer-XL-style segment memory.
- related rae2020compressive (same branch, linked from its note): compresses the states this model
  discards.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
