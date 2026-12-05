---
id: hutchins2022block
title: Block-Recurrent Transformers
authors: [DeLesley Hutchins, Imanol Schlag, Yuhuai Wu, Ethan Dyer, Behnam Neyshabur]
year: 2022
venue: NeurIPS 2022
url: https://arxiv.org/abs/2203.07852
arxiv: 2203.07852
doi:
pdf_sha256: a9e62ba73566215946c8122a1679454a1e80a35e6242115fa3af85362fe11449
tags: [transformer, recurrent-state, gating, sliding-window, long-context, language-modeling]
area: memory
area2:
status: read
read: 2026-12-05
---

# Block-Recurrent Transformers

## TL;DR

A sliding-window layer carries 512 gated state vectors from block to block, at about one extra
layer's cost. On PG-19, arXiv and GitHub it beats a 13-layer model and Transformer-XL 2048 (twice
as fast), and recalls a book's title and author over 60K tokens.

## Problem

Self-attention is quadratic in length and sees nothing outside its window, while LSTM-style RNNs
train slowly token by token, bottleneck history in one vector and lose signal over a few hundred
tokens (Sec. 1, p. 1).

## Method

- **Base.** Documents are cut into segments of N = 4096 tokens, one per training step. Attention is a
  causal sliding window of W = 512, computed block by block (W × 2W tiles), so it is linear in N. The
  last block's keys and values are cached without gradient for the next step; with N = W this is
  Transformer-XL (Sec. 3, pp. 3–4, Fig. 2).
- **Recurrent cell.** Inputs are W token embeddings and S = 512 state vectors. Vertically it is a
  decoder-style layer: self-attention over tokens and cross-attention to states, in parallel,
  concatenated and projected, then an MLP. Horizontally the states self-attend and cross-attend to the
  tokens, with gates in place of residuals. Keys and values are shared between directions; the four
  query sets are not (Sec. 3.1, pp. 4–5, Fig. 1).
- The state is updated once per block and the final state is cached into the next segment
  (Sec. 3.1, p. 4).
- **State IDs** (learned per-slot embeddings) stop the states computing the same thing. T5 relative
  bias on vertical self-attention only; queries and keys normalised (Sec. 3.2, p. 5).
- **Gates.** *Fixed:* c' = c ⊙ g + z ⊙ (1 − g) with z linear in the input and g = σ(b_g) a learned
  constant vector, an exponential moving average. *LSTM:* input and forget gates depending on the
  input (Eq. 1-7, p. 5). *Configurations:* dual (two gates), single (no projection and its gate), skip
  (no MLP and its gate) (Sec. 3.5, p. 6).
- **Initialisation.** Gate biases from N(0, 0.1) (standard deviation 0.1), weights truncated normal
  with std sqrt(0.1 / fan-in), plus constants −1 and +1 on the input and forget gates
  (Sec. 3.4, p. 6, App. B, p. 15).
- **Placement and cost.** One recurrent layer (layer 10 of 12). Attention per recurrent layer is
  O((W² + S² + 2SW) · N/W) against O(W · N) for sliding-window attention (Sec. 3.6, p. 6,
  App. A.1, p. 14).
- **Block feedback** variant: every layer cross-attends to the recurrent layer's states
  (Sec. 4.4, p. 8, App. E, p. 17).

## Assumptions

- A1: the task is next-token language modelling over long documents processed segment by segment in
  order (Sec. 3, p. 3, Sec. 4, p. 6)
- A2: gradients flow through the recurrence only within a segment (4096 tokens, 8 blocks); state and
  keys and values are cached without gradient across segments (Sec. 3, pp. 3–4, Sec. 3.1, p. 4)
- A3: the gates start biased to remember, with an initialisation matched to the optimiser (Adafactor)
  (Sec. 3.4, p. 6, App. B, p. 15)
- A4: compared models share tokenizer, vocabulary and training settings (App. C.3, p. 17)
- A5: S = W = 512 and, in the 12-layer comparisons, one recurrent layer per stack (Sec. 3.1, p. 4,
  Sec. 3.6, p. 6, App. A.1, p. 14)

## Claims

- C1: Bits per token on PG-19 bytes / PG-19 tokens / arXiv / GitHub: the best recurrent configuration,
  fixed:skip, gets 0.952 / 3.53 / 1.24 / 0.976 against the 13-layer sliding-window model's 0.989 /
  3.58 / 1.42 / 1.17 [A1, A2, A3, A4, A5] (Table 1, p. 7)
- C2: fixed:skip also beats Transformer-XL with a 2048 window (0.990 / 3.58 / 1.31 / 1.01) at relative
  step time 0.99 against 2.11 [A1, A2, A3, A4, A5] (Table 1, p. 7, Sec. 4.2, pp. 7–8)
- C3: A 12-layer model with one recurrent layer has almost the same parameters, FLOPs
  and decoding cost as a 13-layer model without recurrence (151M for 12 layers, 164M for 13 or
  recurrent; relative step times 0.99-1.06) [A5] (Sec. 3.6, p. 6, Sec. 4.1, p. 7, Table 1, p. 7)
- C4: Making a sliding window differentiable over 4096 tokens (12-layer, window 512) gives a modest
  gain over Transformer-XL 512: 0.989 vs 1.01, 3.60 vs 3.62, 1.43 vs 1.45, 1.19 vs 1.21
  [A1, A4] (Table 1, p. 7, Sec. 3, p. 4)
- C5: Among the five baselines and six recurrent configurations, fixed:skip is best on bytes, arXiv
  and GitHub, and on PG-19 tokens its 3.53 is within the ±0.01 error of fixed:dual's 3.52; the LSTM
  gate tends to lag the fixed gate [A1, A2, A3, A4] (Table 1, p. 7, Sec. 4.2, pp. 7–8)
- C6: Without the initialisation scheme the model can learn to ignore the recurrent state, falling to
  non-recurrent performance and not recovering [A1, A3] (Sec. 3.4, p. 6, App. B, p. 15)
- C7: Doing state self-attention and cross-attention one after the other, which adds a third gate,
  gave worse perplexity than in parallel [A1] (Sec. 3.1, p. 4)
- C8: On PG-19 at 40.6M, 81.2M, 162M, 325M, 650M and 1.3B parameters the recurrent model gets 3.96,
  3.79, 3.59, 3.44, 3.29, 3.22 bits per token against 4.03, 3.86, 3.67, 3.51, 3.39, 3.31 for a
  Transformer-XL of equal FLOPs (13 layers, or 26 against 24 layers with two recurrent at the two
  largest) [A1, A2, A3, A4] (Table 4, App. F, p. 18, Fig. 3, Sec. 4.2, p. 8)
- C9: The 1.3B 24-layer model reaches word-level perplexity 26.50 on PG-19 and the 650M one 28.46,
  against published 28.9 (Perceiver AR), 33.2 (Routing Transformer) and 33.6 (Compressive
  Transformer); the authors warn these settings differ [A1] (Table 2, Sec. 4.5, p. 9)
- C10: Two adjacent recurrent layers (9, 10) did not help; two far apart (4, 10) helped no more than
  another non-recurrent layer [A1, A2, A3] (Sec. 4.3, p. 8)
- C11: PG-19 tokens with 128, 256, 512, 1024, 2048 states: 3.54, 3.535, 3.53, 3.51, 3.55
  [A1, A2, A3] (Table 3, App. D, p. 17)
- C12: A smaller window hurts less with recurrence: at window 128, 256, 512 the recurrent model gets
  3.58, 3.54, 3.53 and the 12-layer sliding model 3.69, 3.64, 3.60 [A1, A2, A3]
  (Table 3, App. D, p. 17)
- C13: Block feedback adds about 35-40% step time and parameters, and helps in most cases (PG-19 tokens
  3.49 vs 3.53 for fixed:skip; arXiv unchanged at 1.24), most for the LSTM gate
  [A1, A2, A3] (Table 1, p. 7, App. E, p. 17)
- C14: Against a Memorizing Transformer with 64K memory under identical settings, fixed:skip gets 3.53
  vs 3.53 (PG-19 tokens), 1.24 vs 1.22 (arXiv), 0.952 vs 0.950 (bytes) at step time 0.99 vs 1.94;
  relative speed depends on the kNN implementation [A1, A2, A3, A4, A5] (Table 1, p. 7, Sec. 4.5, p. 9)
- C15: Over 5 random PG-19 books, of the 20 tokens (top 4 per book) most improved over the 13-layer
  Transformer-XL, 17 are proper names, 2 chapter titles, 1 a foreign word; 19 do not occur within the
  512-token window [A1, A2, A3] (Sec. 4.6, p. 9, App. G, pp. 18–20)
- C16: Clearing the state at each segment mostly loses names and titles; the full model recalls a
  book's title and author over 60,000 tokens or more [A1, A2, A3] (Sec. 4.6, p. 9, App. G.1, p. 21)
- C17: Cumulative PG-19 cross-entropy is comparable to Transformer-XL for the first few thousand
  tokens and better for longer documents [A1, A2, A3] (Fig. 6, App. H, pp. 22–23)
- C18: The tokenizer alone changes PG-19 word-level perplexity for one architecture: 39.36 to 51.61
  across vocabularies of 256 to 128K, and 40.08 to 42.23 across four 32K vocabularies, so such numbers
  compare only under the same tokenizer [A1] (Table 5, App. I, pp. 23–25)

## Implementation notes

- 12 layers, width 1024, 8 heads of 128, MLP 4096 with ReLU (source: Sec. 4.1, p. 7)
- PG-19: Adafactor at 1.0 with inverse square-root decay, 1,000 warmup steps, dropout 0.05, 500K
  steps, 32 TPU v4 replicas, about 48 hours (source: App. C, pp. 15–16)
- arXiv uses rate 0.5 after instabilities; GitHub uses 4x the batch, cosine decay (max 0.005), 250K
  steps and reports validation, the others test (source: App. C, p. 16)
- Code and scaling configs are in Meliad, github.com/google-research/meliad (source: reference 1,
  p. 11, App. F, p. 18; not inspected)
- For P2: the state is a fixed S × d per recurrent layer, plus every layer's window cache, whatever
  the history length, so it suits long episodes; reset it at episode and game boundaries
  (source: assumption)
- For P2: a cue-to-use gap longer than a segment gets no gradient; choose the segment length against
  the longest delay that must be learned (source: assumption)

## Limitations / open questions

- No downstream tasks are evaluated (Sec. 6, p. 10)
- The authors read the state as mostly summarising names, not doing complex reasoning: the best cell
  is a moving average without the MLP, and training it to use more needs further work (Sec. 5, p. 10)
- Error bars (3 runs, 0.002-0.007) exist only for PG-19 token headline numbers (App. C, p. 16)
- arXiv and GitHub data are not public (App. C.1, p. 16)
- Whether recurrence suits subtle context and kNN memory precise lookups is a hypothesis the authors
  say needs downstream tests (App. A.2, pp. 14–15)
- Inconsistency: "reliably outperforms all five baselines" and "other gate configurations also
  outperform the 13-layer" do not hold for every row: fixed:single ties 3.58 on PG-19 tokens;
  against Transformer-XL 2048's GitHub 1.01, lstm:single's 1.03 is worse and lstm:dual's 1.01 ties;
  lstm:skip's GitHub 1.10 is worse than Transformer-XL 1024 and 2048 (1.08, 1.01) and its arXiv 1.31
  ties Transformer-XL 2048 (Table 1, p. 7, Sec. 4.2, pp. 7–8)
- Inconsistency: the LSTM gate is said to lag the fixed gate in all experiments, but lstm:dual beats
  fixed:dual on arXiv, and lstm:single beats fixed:single on bytes (0.962 vs 0.966) and PG-19 tokens
  (Table 1, p. 7, Sec. 4.2, p. 8)
- Inconsistency: recurrence is said to beat doubling the parameters at larger sizes; this holds for
  650M recurrent (3.29) vs 1.3B baseline (3.31), not 162M vs 325M (3.59 vs 3.51) or 325M vs 650M
  (3.44 vs 3.39) (Sec. 4.2, p. 8, Table 4, p. 18)
- Inconsistency: the text gives the two largest baselines 26 layers, but Table 4 labels the baseline
  XL:512:13-layer at every size and Fig. 3's caption says 12-layer vs 13-layer (p. 8, p. 18)
- Inconsistency: Table 5's caption names Rec:bias:skip, App. I.2 says Rec:fixed:skip
  (p. 24, p. 25)
- Open question: all evidence is language modelling; nothing tests control or reward-driven credit.

## Related

- extends [[dai2019transformerxl]]: sliding-window attention with its cache, plus a gated state.
- related [[wu2022memorizing]]: compared directly; recurrent summary against exact retrieval.
- related [[rae2020compressive]]: compresses old activations into a FIFO instead of a recurrent state.
- related [[bulatov2022recurrent]]: also passes a block of memory vectors between segments.
- related [[parisotto2020stabilizing]]: gating to stabilise transformer memory, in RL.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
