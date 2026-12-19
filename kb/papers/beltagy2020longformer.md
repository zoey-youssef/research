---
id: beltagy2020longformer
title: "Longformer: The Long-Document Transformer"
authors: [Iz Beltagy, Matthew E. Peters, Arman Cohan]
year: 2020
venue: arXiv preprint
url: https://arxiv.org/abs/2004.05150
arxiv: 2004.05150
doi:
pdf_sha256: 053756b54e2d3462d4690b3aed489c962f17df7c3531865e47374c4a651f526c
tags: [transformer, sparse-attention, long-context, pretraining, summarization]
area: memory
area2:
status: read
read: 2026-12-19
---

# Longformer: The Long-Document Transformer

## TL;DR

Replaces full self-attention with a sliding (optionally dilated) window plus global attention on a
few task-chosen tokens, linear in length. Best character-level LM at small size, beats RoBERTa on
six document tasks, and its encoder-decoder (LED) summarises long arXiv papers.

## Problem

Full self-attention costs time and memory quadratic in length, so pretrained models stop at 512
tokens and long documents are truncated or chunked (Sec. 1, p. 1, Sec. 2, p. 3). Earlier efficient
transformers were mostly evaluated on autoregressive language modelling only (Sec. 1, p. 2,
Table 1).

## Method

### Setup

- Three uses: character-level LM on text8 and enwik8; masked-LM pretraining continued from RoBERTa,
  then finetuning for question answering, coreference and classification; an encoder-decoder for
  summarisation (Sec. 4, pp. 4-5, Sec. 5, p. 6, Sec. 7, p. 9).

### Architecture and sizes

- Each token attends to w/2 tokens on each side, O(n·w); l layers reach about l·w (Sec. 3.1,
  pp. 3-4). Dilation d leaves gaps in the window, reaching l·d·w, set per head (Sec. 3.1, p. 4).
- Global attention: a few preselected positions attend to everything and everything attends to them,
  with their own query, key and value projections, initialised from the window's (Sec. 3.1, p. 4,
  Fig. 2d).
- LM models: 12 layers (small, 41M) or 30 layers (large, 102M), 8 heads, width 512, relative
  sinusoidal positions, pre-layernorm, GeLU; dilation 0 to 3 rising with depth, on 2 heads
  (App. B, p. 15, Table 12, Table 2, Table 3).
- Pretrained models: RoBERTa-base and large with window 512; position embeddings extended to 4,096
  by copying RoBERTa's 512 repeatedly (Sec. 5, p. 6).
- LED: BART's architecture with the encoder's attention replaced (window 1,024, global on the first
  token), a fully attending decoder, positions extended to 16K by copying; 6 or 12 layers each side
  (Sec. 7, p. 9).

### Objective

- LM: next-character log loss in bits per character (Sec. 4, p. 4). Pretraining: masked language
  modelling (Sec. 5, p. 6). Finetuning: per-task heads; LED uses teacher forcing and beam search at
  inference (Sec. 7, p. 9, App. D, pp. 14-17).

### Training and compute

- LM: five phases, doubling window and sequence length (2,048 to 23,040) and halving the learning
  rate each time; AdamW, dropout 0.2 (small) or 0.4 (large), clip 0.25, weight decay 0.01,
  gradient checkpointing. Small: 4 RTX8000 GPUs for 16 days; large: 8 for 13 days
  (Sec. 4.2, p. 5, App. B, p. 13, Table 12).
- Pretraining: 65K updates, length 4,096, batch 64, peak learning rate 3e-5, on Books, Wikipedia and
  parts of Realnews and Stories (about 6.5B tokens summed from Table 13) (Sec. 5, p. 6, App. C,
  p. 14, Table 13, p. 15).

### Design choices

- Window size growing with depth rather than shrinking or fixed (C5); dilation on two heads (C6)
  (Sec. 4.2.2, p. 6).
- Separate projections for global attention, and global attention itself (C11).
- Copy-initialised position embeddings (C7) (Sec. 5, p. 6).
- A chunked implementation for pretraining and a custom CUDA kernel for dilated LM (C2)
  (Sec. 3.2, p. 4, App. A, p. 13).

## Assumptions

- A1: the input is a text sequence in which local context matters most, so stacked local windows can
  carry what is needed further (Sec. 3.1, p. 3)
- A2: the positions that need the whole sequence can be chosen by hand from the task, and are few and
  independent of the length (Sec. 3.1, p. 4)
- A3: pretrained weights of the same architecture exist to start from (RoBERTa, BART)
  (Sec. 5, p. 6, Sec. 7, p. 9)
- A4: character-level autoregressive language modelling on Wikipedia text (Sec. 4, p. 4, App. B,
  p. 13)
- A5: training in phases that lengthen the window and sequence, since local context is learned first
  (Sec. 4.2, p. 5)
- A6: the task's documents are longer than 512 tokens often enough for more context to help
  (reader's inference, Sec. 6, p. 7, Table 6)

## Claims

- C1: The attention cost is linear in the sequence length (window plus a few global tokens), and
  memory grows linearly where full self-attention runs out of GPU memory on long sequences [A2]
  (Sec. 3.1, p. 4, Fig. 1, p. 1)
- C2: Of the implementations, the chunked one is fastest but uses twice the memory a perfect one
  would and lacks dilation; the custom CUDA kernel is the most memory-efficient and as fast as
  optimised full attention [] (App. A, p. 13, Fig. 1)
- C3: Small LM models: test 1.10 bpc on text8 (41M; next 1.11) and 1.00 on enwik8 (41M; next 1.02),
  evaluated at length 32,256 [A1, A4, A5] (Sec. 4.2, p. 5, Table 2)
- C4: Large enwik8 model: 102M gets 0.99 bpc, equal to Sparse Transformer (about 100M) and
  Transformer-XL 24 layers (277M), against 0.98 for Adaptive Span (209M) and 0.97 for Compressive
  (277M) [A1, A4, A5] (Table 3, p. 5)
- C5: Window sizes across layers, small text8 dev bpc at 150K phase-1 steps: rising 32 to 512 gives
  1.21, fixed 230 gives 1.23, falling 512 to 32 gives 1.24 [A1, A4] (Table 4, p. 6)
- C6: Dilation on 2 heads gives 1.20 dev bpc against 1.21 without, same setting [A1, A4]
  (Table 4, p. 6)
- C7: Masked-LM bpc on the dev set of the authors' own training corpus at length 4,096 (base): 10.299
  with random extra position embeddings, 1.957 with copied ones, 1.753 after 2K and 1.705 after 65K
  updates, against RoBERTa's 1.846 at 512; large follows the same pattern (8.738, 1.597, 1.414, 1.358
  against 1.496) [A3] (Sec. 5, p. 6, Table 5, p. 6)
- C8: Training only the new position embeddings, RoBERTa frozen, gets 1.850 (base) and 1.504 (large)
  bpc on the same dev set: better than the copied initialisation, worse than training all weights
  [A3] (Sec. 5, p. 7, Table 5, p. 6)
- C9: Longformer-base beats RoBERTa-base on dev sets: WikiHop 75.0 vs 72.4 (accuracy), TriviaQA
  75.2 vs 74.3 (F1), HotpotQA 64.4 vs 63.5 (joint F1), OntoNotes 78.6 vs 78.4 (F1), IMDB 95.7 vs
  95.3 (accuracy), Hyperpartisan 94.8 vs 87.4 (F1) [A1, A2, A3, A6] (Table 7, p. 8)
- C10: Longformer-large test leaderboard at May 2020: WikiHop 81.9 and TriviaQA 77.3 against the
  previous best 78.3 and 73.3; HotpotQA 73.2 against 74.2, all F1 [A1, A2, A3, A6] (Table 8, p. 8)
- C11: WikiHop dev ablation (base, 4,096, 5 epochs, 73.8): without separate global projections 72.2;
  without them and without global attention 65.5 [A1, A2, A3, A6] (Table 10, p. 9)
- C12: Same ablation: length 512 with full attention 71.7 (below RoBERTa-base's 72.4, so extra
  pretraining does not explain the gain), length 2,048 73.1, no MLM pretraining 73.2, pretraining
  only the position embeddings 73.5, 15 epochs 75.0 [A1, A2, A3, A6] (Sec. 6.5, p. 9, Table 10)
- C13: arXiv summarisation: LED-large at 16,384 tokens, initialised from BART with no further
  pretraining, gets ROUGE-1/2/L 46.63/19.62/41.83, against 46.63/19.02/41.77 for BigBird at 4,096
  and 44.40/17.94/39.76 for LED at 4,096 [A2, A3, A6] (Sec. 7, p. 9, Table 11, p. 10)
- C14: LED validation ROUGE-1/2 rises with input length: 35.21/11.54 at 1K, 44.48/17.99 at 4K,
  46.23/19.62 at 16K (values printed on the figure's points) [A3, A6] (Fig. 3, p. 10)
- C15: Adding dilation to some heads on the pretrained RoBERTa weights hurt, which the authors put
  down to incompatibility with those weights [A3] (Sec. 5, p. 6, footnote 6)
- C16: Coreference gains little because mentions are usually close, so chunked baselines can link
  them without cross-chunk interaction [A6] (Sec. 6.4, p. 8)

## Implementation notes

- Keep the attention computation in fp32: fp16 overflowed and gave NaNs late in training
  (source: App. B, p. 13, footnote 13)
- Chunked attention: split Q and K into blocks of size w overlapping by w/2, multiply, mask out the
  diagonals (source: App. A, p. 13)
- The LM code is Transformer-XL's with its memory disabled (source: App. B, p. 13)
- LM evaluation scores the last 512 tokens of overlapping 32,256-token windows stepped by 512
  (source: Sec. 4.2, p. 5)
- Table 12's phase windows are garbled (phase 1 "32 to 8,192", phase 5 top value missing) and the
  phase-5 learning rate lacks its decimal point; take them from the released code
  (source: assumption, App. B, p. 15, Table 12; code https://github.com/allenai/longformer not
  inspected)

## Limitations / open questions

- Longformer-large for WikiHop sees only the first 4,096-token sequence, for memory (App. D, p. 14)
- TriviaQA documents are truncated at 4,096 wordpieces (App. D, p. 15)
- BigBird later passed the leaderboard results; the authors note confounds such as 16× more
  pretraining compute (Sec. 6.4, p. 9, footnote 9)
- Inconsistency: App. D says the best HotpotQA learning rate is 3e-5, Table 14 lists 5e-5
  (App. D, p. 16)
- Open question: C5 and C6 are single runs stopped at 150K steps, and the authors say their final
  order will not agree with that at 150K (Sec. 4.2.2, p. 6, footnote 4)
- Open question: validation ROUGE-2 at 16K (19.62) equals the test value in Table 11 to two
  decimals (p. 10)

## Related

- extends [[vaswani2017attention]]: windowed plus global attention in place of full attention.
- related [[child2019sparse]]: the closest earlier pattern (a dilated window of blocks), and an
  enwik8 baseline (C4).
- related [[sukhbaatar2019adaptive]]: window sizes that differ by layer follow it; baseline in C3
  and C4.
- uses [[dai2019transformerxl]]: its code and relative positions; also a baseline.
- related [[rae2020compressive]]: keeps long context by compression; best large enwik8 row (C4).
- uses [[lewis2020bart]]: LED's architecture and initial weights.
- related [[gallouedec2024jack]]: its RL transformer uses Longformer-like attention.
- related (our setting), untested: a window plus a few global tokens is one cheap way to give a game
  policy a long history; nothing here is tested on control, and A2's task-chosen global tokens have
  no obvious counterpart there.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
