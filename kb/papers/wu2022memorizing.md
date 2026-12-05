---
id: wu2022memorizing
title: Memorizing Transformers
authors: [Yuhuai Wu, Markus N. Rabe, DeLesley Hutchins, Christian Szegedy]
year: 2022
venue: ICLR 2022
url: https://arxiv.org/abs/2203.08913
arxiv: 2203.08913
doi:
pdf_sha256: 757462f39eb2b305a30738c6e96c5c3b8fb94a77f67284d900419607f14ae065
tags: [transformer, retrieval-memory, knn, external-memory, long-context, language-modeling]
area: memory
area2:
status: read
read: 2026-12-05
---

# Memorizing Transformers

## TL;DR

One transformer layer also attends to the top-k of a non-differentiable memory of up to 262K past
(key, value) pairs found by approximate kNN. Perplexity improves on five long-document corpora and
grows better with memory size; an 8K memory is worth about 5x more parameters on arXiv Math.

## Problem

Attention context is short, while books, code and proofs refer far back, and weights absorb new facts
only through slow training. Earlier long-range methods summarise or average distant tokens, or cost
too much to scale (Sec. 1, p. 1, Sec. 2).

## Method

- **Base.** A decoder-only transformer over 512-token (or 2048) subsequences of a long document, fed in
  order and not shuffled, optionally with a Transformer-XL cache of the previous step's keys and
  values under a sliding-window causal mask (Sec. 3, pp. 3–4, Fig. 3).
- **kNN layer.** One layer near the top also searches an external memory per head holding the last M
  (key, value) pairs of the document. Each query retrieves its own top-k pairs, softmaxes over them
  and sums their values; the step's own pairs are appended afterwards and the oldest are dropped
  (Sec. 3.1, p. 4, Fig. 2).
- **Gate.** V_a = V_m ⊙ g + V_c ⊙ (1 − g), g = σ(b_g), with b_g a learned scalar per head that does not
  depend on content; most heads learn to attend almost only to external memory (Eq. 1-2, p. 4).
- **No gradient into memory:** stored pairs are reused from earlier training steps instead of being
  recomputed (Sec. 1, pp. 1–2).
- **Positions.** T5 relative bias for local attention, none for retrieved entries (Sec. 3.1, p. 4).
- **Batching.** Each batch row is a different document with its own memory, cleared at each new
  document (p. 4).
- **Staleness.** Stored keys come from older parameters; queries and keys are normalised so magnitudes
  match (Sec. 3.2, pp. 4–5).
- **Search.** An approximate TPU kNN with about 90% recall of the true top k (Sec. 3.3, p. 5).
- **Setup.** 12 layers, width 1024, 8 heads of 128, FFN 4096, kNN at layer 9, k = 32, 32K
  sentence-piece vocabulary, Adafactor at 1.0, 1,000-step warmup then square-root decay, 500K steps
  (Isabelle 100K), 2^17 tokens per batch, 32 TPU cores (Sec. 4.2, p. 6).
- **Data.** arXiv Math (LaTeX), PG-19, C4 documents of 4,096+ tokens, GitHub repositories concatenated
  by directory, and 684 Isabelle theories ordered by import dependencies (Sec. 4.1, pp. 5–6).

## Assumptions

- A1: the task is next-token language modelling on long documents processed in order, scored by
  token-level perplexity (Sec. 3, p. 3, Sec. 4, p. 5)
- A2: what a prediction needs from the distant past was written earlier in the same sequence and can be
  found by content similarity to the current query (reader's inference, Sec. 4.6, p. 8)
- A3: stored pairs remain usable although computed by earlier parameters; staleness stays within what
  queries can adapt to (Sec. 3.2, pp. 4–5)
- A4: distant entries can be used without position information (Sec. 3.1, p. 4)
- A5: the memory fits on the accelerator and an approximate kNN with adequate recall is available
  (reader's inference, Sec. 3.3, p. 5)

## Claims

- C1: On all five corpora, adding memory improves perplexity for both the vanilla transformer and
  Transformer-XL: at context 512, memory 8192 takes C4 from 17.20 to 14.42 (vanilla) and 15.38 to
  14.04 (XL cache); with context and cache 2048, 8192 entries still improve arXiv 2.42 to 2.33, PG-19
  11.88 to 11.84, C4 14.03 to 13.80, GitHub 2.10 to 1.98, Isabelle 2.16 to 2.06
  [A1, A2, A3, A4, A5] (Table 4, p. 6, Sec. 4.3, pp. 6–7)
- C2: The best row everywhere is context 2048, cache 2048, memory 65K: arXiv 2.26, PG-19 11.37, C4
  13.64, GitHub 1.80, Isabelle 1.99, against 2.42 / 11.88 / 14.03 / 2.10 / 2.16 without memory
  [A1, A2, A3, A4, A5] (Table 4, p. 6)
- C3: A vanilla transformer with context 512 and memory 1536 is close to context 2048 without memory
  (arXiv 2.61 vs 2.69, PG-19 12.50 vs 12.37, C4 14.97 vs 14.81, GitHub 2.20 vs 2.22, Isabelle 2.33 vs
  2.39), though the memory is non-differentiable and in one layer [A1, A2, A3, A4, A5]
  (Table 4, p. 6, Sec. 4.3, p. 7)
- C4: The XL cache still helps next to external memory, by giving the first tokens of a segment local
  context (e.g. memory 8192, context 512, arXiv 2.49 to 2.37) [A1, A2, A3]
  (Table 4, p. 6, Sec. 4.3, p. 7)
- C5: Pretraining at 8192 or 65K and finetuning 20K steps on a larger memory keeps gaining to 262K on
  arXiv Math: context 512 goes 2.37 (8192) to 2.32, 2.30, 2.26 at 65K, 131K, 262K; context 2048 goes
  2.26 (65K) to 2.23 and 2.21 [A1, A2, A3, A4, A5] (Table 5, Sec. 4.5, p. 7)
- C6: Training from scratch with a large memory is sometimes unstable or worse than pretraining at 8192
  and finetuning larger, which the authors suggest may be staleness [A1, A3] (Sec. 3.2, p. 5,
  Sec. 4.5, p. 7)
- C7: On arXiv Math, a smaller model with an 8K memory matches a vanilla transformer with 5x the
  parameters, and memory keeps helping at 200M, 1B and 8B (context 2048, no XL cache)
  [A1, A2, A3, A4, A5] (Fig. 1, p. 2, Sec. 4.4, p. 7)
- C8: A pretrained 1B vanilla transformer finetuned with a 65K memory closes 85% of the gap to the 1B
  Memorizing Transformer in 20K steps (4% of pretraining) and all of it in 100K
  [A1, A2, A3, A4, A5] (Fig. 6, Sec. 4.5, p. 8)
- C9: At about 200M parameters on TPUv3, step time rises from 0.2s to 0.25s with an 8K memory and 0.6s
  with 65K [A5] (Sec. 4.2, p. 6)
- C10: Model quality did not degrade significantly with lower-quality approximate kNN
  [A1, A2, A5] (Sec. 4.2, p. 6)
- C11: Ablations on arXiv Math (context 512, cache 512, memory 8192): kNN at layer 3, 6, 9, 12 gives
  2.40, 2.36, 2.37, 2.43; k = 32, 128, 256 gives 2.38, 2.37, 2.37; a second kNN layer added no
  benefit [A1, A2, A3] (Table 14, Table 15, App. A.1, p. 15)
- C12: Over 3 seeds after 500K steps, Transformer-XL (512) gets 2.67 ± 0.01 and the memory-8192 model
  2.37 ± 0.005, so seed spread is far below the gap [A1] (Table 16, App. A.1, p. 15)
- C13: The gain from a 32K over an 8K memory on one 22K-token math paper is sparse: a few tokens improve
  a lot after token 8192 and some get worse [A1, A2] (Fig. 7, Sec. 4.6, pp. 8–9)
- C14: The largest gains are rare strings first used far back (names, citations, references, function
  and variable names); on Isabelle, 8 of 10 manually checked lemma-name predictions retrieved the
  lemma's body (model with two memory layers of 32K) [A1, A2, A4] (Sec. 4.6, pp. 8–9, Table 8,
  App. B, p. 16)

## Implementation notes

- Memory belongs to one layer, per head and per batch row; at 8 heads of 128 and M = 262K, keys plus
  values are about 5.4e8 scalars per sequence (source: assumption,
  the reader's arithmetic from Sec. 3.1, p. 4 and Sec. 4.2, p. 6)
- The kNN implementation is only called a simple TPU approximation; use Faiss or ScaNN elsewhere
  (source: Sec. 3.3, p. 5)
- The paper says it plans to release code (source: p. 10; not checked)
- Clear memory per episode and keep a separate memory per environment, as the paper does per document
  (source: assumption)
- PG-19 numbers here are token-level perplexities and are not comparable with the word-level ones that
  introduced PG-19 (source: Table 4, p. 6; [[rae2020compressive]])
- For P2: retrieval keeps exact old values at a context cost of k entries per query, but nothing trains
  what gets stored; a game cue that no later query resembles will not be retrieved
  (source: assumption)

## Limitations / open questions

- No gradient reaches memory, so no long-horizon credit flows through it; the authors conclude a
  differentiable memory matters less than one might suspect, from language modelling only
  (Sec. 4.3, p. 7)
- Stored pairs go stale as parameters change (Sec. 3.2, p. 4)
- Gains diminish with memory size; beyond a document's length none are expected (Sec. 5, p. 9,
  Sec. 4.5, p. 7)
- The retrieval study used a slightly older architecture without the gate (Sec. 4.6, p. 8)
- Inconsistency: Sec. 4.4's 1B Memorizing Transformer uses memory 8192, while the finetuned model said
  to close the gap to it uses 65K, so the two memory sizes differ (p. 7, p. 8, Fig. 6)
- Open question: the 262K results come only from finetuning, on one dataset.
- Open question: no wall-clock or device-memory figure is given for 131K or 262K.
- Open question: nothing is tested on control, observations or reward-driven learning.

## Related

- uses [[dai2019transformerxl]]: the XL cache for local context, and the main baseline.
- related [[rae2020compressive]]: compresses old activations; this keeps them exact and searches them.
- related [[vaswani2017attention]]: the base decoder and the attention being approximated.
- related [[bulatov2022recurrent]]: the opposite choice, a few memory tokens trained through BPTT.
- related [[zhang2024beacon]]: shrinks the keys and values kept instead of searching all of them.
- related hutchins2022block (same branch, linked from its note): recurrent state as the long memory.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
