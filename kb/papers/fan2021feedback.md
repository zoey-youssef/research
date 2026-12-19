---
id: fan2021feedback
title: "Addressing Some Limitations of Transformers with Feedback Memory"
authors: [Angela Fan, Thibaut Lavril, Edouard Grave, Armand Joulin, Sainbayar Sukhbaatar]
year: 2021
venue: arXiv preprint
url: https://arxiv.org/abs/2002.09402
arxiv: 2002.09402
doi:
pdf_sha256: 113687a11f534748bafcf974350f799ec67a2605f71ee0f277e2b8e79212ad63
tags: [transformer, feedback, memory, state-tracking, reinforcement-learning]
area: memory
area2:
status: read
read: 2026-12-19
---

# Addressing Some Limitations of Transformers with Feedback Memory

## TL;DR

Each past step's hidden states from all layers are merged into one memory vector that every layer
attends to, so lower layers see the past's top-level results, at the price of step-by-step
computation. Shallow models gain on toy, translation and RL tasks; 0.96 bits per byte on enwik8.

## Problem

A transformer's layer reads only the same or lower layers of the past, and it applies a number of
transformations bounded by its depth, which the authors argue limits tracking a frequently updated
state (Sec. 1, p. 1, Sec. 3.2, pp. 3-4).

## Method

### Setup

- Autoregressive sequence tasks: toy algorithmic tasks, language modelling, translation and
  summarisation (feedback in the decoder only), and A2C reinforcement learning in grid mazes
  (Sec. 4, pp. 5-9, Sec. 6, p. 13).

### Architecture and sizes

- Memory per step: m_t = Σ_l softmax(w)_l · x_t^l over layers l = 0..L (l = 0 the embeddings), w
  learned scalars and the only new parameters; every layer's attention takes its context from
  m_{t−τ..t−1} (Sec. 3.3, p. 4, Eq. 1).
- On large datasets the key and value projections are shared by all layers, so each step stores one
  key and value: O(T) instead of O(L·T) memory per token for context T (Sec. 3.3, p. 4,
  Sec. 4, p. 5).
- Language modelling adds Transformer-XL caching, relative positions, adaptive span and
  pre-normalisation (Sec. 7.6, pp. 17-18).
- Sizes: toy tasks 4 layers, width 256, 3.2M; char-PTB 6 layers, 10.7M; enwik8 12 layers, width 512,
  77M; WikiText-103 4 layers 44M and 8 layers 139M (Table 9, p. 17). The WikiText-103 test row is
  126M (Table 3, p. 9).

### Objective

- Next-token negative log-likelihood for the language and toy tasks; A2C for RL
  (Sec. 7.1, p. 15, Sec. 7.2, p. 16).

### Training and compute

- Adam, the same hyperparameters for both architectures, then finetuning at a tenth of the learning
  rate; enwik8 100K updates plus 10K, WikiText-103 200K plus 10K, with BPTT 128 (enwik8) or 256
  (Sec. 7.6, p. 18, Table 9, p. 17).
- WikiText-103 training takes 3.5 days against 1.2 for the transformer (Sec. 4.3.3, p. 8).
- RL: maze navigation 2 layers, width 256, BPTT 100, batch 1024, span 200; water maze 2 layers,
  width 64, 500M steps (Sec. 7.2, Sec. 7.3, p. 16).

### Design choices

- A weighted sum of all layers as memory: close to using the top layer only, and better than
  recurrence-style memory or a single layer from 1 to 4 (C9) (Sec. 4.3.2, p. 8, Sec. 6.4, p. 14).
- Shared key and value projections, to win back speed and memory lost to sequential computation (C12)
  (Sec. 3.3, p. 4).

## Assumptions

- A1: autoregressive prediction, one step after another (Sec. 1, p. 1)
- A2: the task needs information far back or a state that is updated at many steps
  (Sec. 3.2, pp. 3-4)
- A3: losing parallelism across time is acceptable, or the input is processed step by step anyway,
  as in generation and online RL (Sec. 3.3, p. 4)
- A4: in sequence-to-sequence models only the decoder uses feedback; the encoder stays parallel
  (Sec. 4.2.1, p. 6)
- A5: the RL results are for online A2C in small partially observed grid worlds with discrete
  actions (reader's inference, Sec. 4.2.2, p. 7, Sec. 6.1, p. 13)

## Claims

- C1: A transformer can apply only as many transformations to its state as it has layers, so it
  cannot keep a frequently updated internal state for long; a feedback memory removes that bound
  [A1, A2] (Sec. 3.2, p. 4, Sec. 3.3, p. 4)
- C2: Corridor RL task (recall a colour at the far end): the transformer's success falls as its
  memory size shrinks (read off Fig. 3, success against memory size: about 0.49 at 5, 0.86 at 100),
  while the feedback transformer stays about 0.81 to 0.90 at every size [A2, A3, A5]
  (Sec. 4.1.1, p. 5, Fig. 3)
- C3: Copy and reverse, trained at length 40 and tested at 400, transformer vs feedback: copy 59.1 vs
  76.2 (characters) and 6.2 vs 23.6 (sequences), reverse 50.2 vs 74.8 and 5.9 vs 29.2
  [A1, A2] (Sec. 4.1.1, p. 5, Table 1)
- C4: Counting, transformer vs feedback: 99.6 vs 99.7 at length 50, 82.4 vs 95.3 at length 1,000
  [A1, A2] (Sec. 4.1.1, pp. 5-6, Table 1)
- C5: Tracking position in a grid from 100 random actions: transformer 68% accuracy, feedback 100%
  [A1, A2] (Sec. 4.1.2, p. 6, Table 1)
- C6: Executing 100-statement programs with 3 and 5 variables: a 4-layer transformer gets 33.7 and
  37.5, the 4-layer feedback model 99.1 and 92.6; an 8-layer transformer gets 47.4 and 29.1, an LSTM
  82.8 and 32.1 [A1, A2] (Sec. 4.1.2, p. 6, Table 1, p. 5, Table 9, p. 17)
- C7: WMT14 En-De with layers removed from the decoder only: at one layer 28.3 BLEU against 27.3 for
  the transformer, 4.2× faster decoding for a loss of 1 BLEU; a 12-layer encoder with 2-layer
  feedback decoder gets 29.0 [A1, A4] (Sec. 4.2.1, pp. 6-7, Fig. 4)
- C8: WMT En-De test BLEU: feedback transformer 29.5 against 29.3 and 28.4 for two published
  transformers, 28.9 and 28.4 for hybrid recurrent models and 28.5 for RNMT+ [A1, A4]
  (Table 2, p. 8)
- C9: char-PTB (6 layers) dev bpc: memory from all layers is best, top-layer-only close behind, and
  recurrent-style memory much nearer the plain transformer; as a single memory layer, layers 1 to 4
  are worse than the top, layer 5 about equals it, and the first is about as the transformer (read off
  Fig. 8, dev bpc against layer) [A1] (Sec. 4.3.2, p. 8, Fig. 5, Sec. 6.4, p. 14, Fig. 8)
- C10: WikiText-103 test perplexity: feedback (126M) 18.3, equal to Transformer-XL (257M), against
  19.9 for the authors' 140M transformer and 15.8 for the best existing (Routing Transformer)
  [A1, A2] (Sec. 4.3.3, pp. 8-9, Table 3)
- C11: enwik8: a 12-layer, 77M feedback model with adaptive span gets 0.96 bits per byte against 0.97
  (Compressive, 277M) and 0.99 (Transformer-XL, 277M) [A1, A2] (Sec. 4.3.3, p. 9, Table 4)
- C12: Speed, transformer vs feedback: WikiText-103 at fixed model size and attention span trains at
  296K vs 84.4K words/s and infers at 592 vs 2,176; WMT En-De with 6 encoder and 2 decoder layers
  280K vs 126K and 3,190 vs 5,410; maze-navigation RL (20 CPU cores, 1 GPU) trains at 22.3K frames/s
  for both; inference on 1 GPU [A1, A3, A4] (Table 5, p. 9)
- C13: Maze navigation with turn actions and limited view: the feedback transformer converges to a
  higher average reward than the transformer, over 10 trials [A2, A3, A5] (Sec. 4.2.2, p. 7,
  Fig. 4)
- C14: In the easier maze with four cardinal moves the transformer is not far behind and an LSTM is
  much worse; in the water maze the feedback transformer converges highest [A2, A3, A5]
  (Sec. 6.1, p. 13, Fig. 6)
- C15: IWSLT De-En and CNN-DailyMail: feedback does better than the transformer in shallow decoders,
  and at every depth tested on summarisation ROUGE-L [A1, A4] (Sec. 6.2, Sec. 6.3, p. 13,
  Fig. 7)
- C16: With parameters held constant, the transformer improves with depth on char-PTB and
  WikiText-103 while feedback depends much less on it, reaching its best char-PTB result at 2 layers
  [A1] (Sec. 6.4, pp. 14-15, Fig. 9)
- C17: WikiText-103 dev perplexity without finetuning: the transformer goes from 22.9 (no pre-norm
  with higher learning rate, adaptive span or growing BPTT) to 20.6 (the first two, no growing BPTT),
  feedback from 19.7 (none) to 19.0 (all three); growing BPTT alone changes little, and the gap
  between the models persists [A1, A2] (Sec. 6.4, p. 14, Table 6, p. 15)
- C18: With one shared memory and shared key and value projections, the memory needed to process a
  token falls from O(L×T) to O(T) for L layers and context T, and the authors report the overall
  model is 2× smaller in GPU memory [A1] (Sec. 1, p. 2, Sec. 3.3, p. 4)

## Implementation notes

- Dropout on attention and ReLU activations; WikiText-103 also on the embeddings and the last
  sublayer output (source: Sec. 7.6, p. 18)
- enwik8 uses adaptive span limited to 8,192 with penalty 0.0000005, and BPTT 64 for the first half of
  training (source: Sec. 7.6, p. 18; [[sukhbaatar2019adaptive]])
- WikiText-103 models were trained without end-of-line symbols and then finetuned with them, worth
  about 1 perplexity point (source: Sec. 7.6, p. 18)
- Head dimension is 2d/h, twice the usual, for enwik8 and small WikiText-103
  (source: Table 9, p. 17)
- How gradients flow through the memory across BPTT blocks is not stated; follow Transformer-XL's
  no-gradient cache (source: assumption)

## Limitations / open questions

- Time steps must be computed one after another, which costs training speed (C12)
  (Sec. 3.3, p. 4)
- Inconsistency: Sec. 3.3 says it is not much slower to train, but Table 5 shows 3.5× lower training
  speed for language modelling and 2.2× for translation (reader's arithmetic, p. 4, p. 9)
- Inconsistency: Sec. 4.3.4 credits shared key and value projections with almost 3× inference speed
  and depth with the remaining 10%, while Table 5 fixes model size (p. 9)
- Inconsistency: the text says doubling the transformer's layers helps a little on the program task,
  yet the 5-variable accuracy falls from 37.5 to 29.1 (Sec. 4.1.2, p. 6, Table 1, p. 5)
- Parameter counts differ between Table 3 (126M) and Table 9 (139M) for the large WikiText-103 model
  (p. 9, p. 17)
- Open question: RL curves are shown without final numbers, on the authors' own small tasks.

## Related

- extends [[vaswani2017attention]]: replaces each layer's self-attention context by a shared memory
  of all layers.
- uses [[dai2019transformerxl]]: caching and relative positions; baseline in C10 and C11.
- uses [[sukhbaatar2019adaptive]]: adaptive attention span for enwik8.
- related [[rae2020compressive]]: the previous best enwik8 result it passes.
- related [[child2019sparse]]: source of the pre-normalisation used here.
- related [[parisotto2020stabilizing]]: another change to the transformer for RL memory tasks.
- related [[dehghani2019universal]]: recurrence over depth, where this paper recurs over time.
- related [[bulatov2022recurrent]]: also measures memory on copy and reverse tasks.
- related (our setting), untested: one memory vector per step shrinks the cache by the layer count,
  and online on-policy RL is sequential anyway; training on recorded play would lose the
  parallelism over time.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
