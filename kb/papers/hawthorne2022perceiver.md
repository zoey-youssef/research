---
id: hawthorne2022perceiver
title: "General-purpose, long-context autoregressive modeling with Perceiver AR"
authors: [Curtis Hawthorne, Andrew Jaegle, Cătălina Cangea, Sebastian Borgeaud, Charlie Nash, Mateusz Malinowski, Sander Dieleman, Oriol Vinyals, Matthew Botvinick, Ian Simon, Hannah Sheahan, Neil Zeghidour, Jean-Baptiste Alayrac, João Carreira, Jesse Engel]
year: 2022
venue: ICML 2022
url: https://arxiv.org/abs/2202.07765
arxiv: 2202.07765
doi:
pdf_sha256: dff1ac245e60743f88070788c9de0c86d64368e74a4856d96dbcd621ec215a5a
tags: [transformer, cross-attention, long-context, autoregressive, generative-modeling, audio]
area: memory
area2:
status: read
read: 2026-12-19
---

# General-purpose, long-context autoregressive modeling with Perceiver AR

## TL;DR

One causally masked cross-attention maps up to 100k+ inputs onto latents for the latest positions,
then a deep causal self-attention stack runs on the latents only. Best reported likelihood on
ImageNet 64 validation (tied) and PG-19 test, and test-time compute set by the number of latents.

## Problem

Decoder transformers cost compute quadratic in length and linear in depth, forcing a choice between
a long context and a deep model; Perceivers break that link but their latents attend to all inputs,
so they can't generate autoregressively (Sec. 1, pp. 1-2).

## Method

### Setup

- Autoregressive density estimation over token sequences: ImageNet 64×64 bytes, books and Wikipedia
  text, piano MIDI and SoundStream audio codes, and a synthetic copy task (Sec. 2, p. 3, Sec. 5,
  p. 5, Table 1, p. 3).

### Architecture and sizes

- Cross-attention Z = CrossAttend(X, X[-N:]): the queries are the last N inputs, one latent per
  target, each masked to inputs before it; then L causal self-attention layers on the N latents;
  cost O(MN) + O(LN²) for M inputs (Sec. 3, pp. 3-4, App. C, p. 15, Eq. 11-12).
- Pre-layernorm blocks, squared-ReLU MLPs 4× wide, rotary position encodings on a fraction of the
  dimensions; width 1024 and 16 heads by default (Sec. 5, p. 5, App. F.1, pp. 20-21,
  App. F.2, p. 21).
- Mostly 1,024 latents. ImageNet: 60 layers, 770.1M; PG-19: 60 layers, 974.6M; Books: 36 layers,
  498.9M; WikiText-103: 18 layers, 356.5-364.0M with learned latents as queries
  (App. F, pp. 21-22).

### Objective

- Next-token log-likelihood, with a small z-loss (1e-4) on the logits' normaliser
  (App. F.1, p. 20).

### Training and compute

- Adam (b1 0.1, b2 0.999), learning rate 3e-4, 10K warmup, clipping 1.0, cross-attend dropout 0.1,
  TPUv2/v3, unless a task says otherwise (App. F.1, pp. 20-21).
- ImageNet 750K steps; PG-19 about 200K steps at batch 2,048 (about 420B tokens); Books 500K steps at
  batch 256; MAESTRO symbolic 1M steps (Sec. 5.3, p. 7, Sec. 5.4, p. 8, Sec. 5.6, p. 9,
  App. F.4, p. 21).
- PG-19 uses 4,096-wide input embeddings, 128 cross-attend heads and cross-attend dropout 0.96875
  (4,096 context) or 0.875 (2,048) (Sec. 5.3, p. 7).

### Design choices

- One cross-attention over all inputs, not a fixed sparsity pattern or cached memory, so every latent
  reaches every earlier input directly (C1) (App. D, pp. 15-17).
- Latents tied to the most recent inputs, so inputs and targets share one stack with no separate
  encoder (Sec. 4.3, p. 5).
- Activation cache with periodic reset at generation, so no cached state depends on inputs further
  back than in training (C14) (App. E.3, pp. 19-20, Fig. 11).
- Cross-attend dropout (masking inputs before the softmax) against overfitting (C16)
  (App. E.2, p. 19).

## Assumptions

- A1: autoregressive next-token modelling of discrete sequences (Sec. 2, p. 3)
- A2: the input can be put in an order and causally masked (Sec. 3, p. 4)
- A3: the data has dependencies longer than the self-attention width that matter for the loss
  (reader's inference, Sec. 5.2.2, p. 7)
- A4: large accelerator budgets: models of hundreds of millions of parameters trained on TPUs
  (App. F, pp. 20-22)

## Claims

- C1: A 6-layer model with 1,024 latents learns to copy across up to 2^17 - 2 tokens: after 25K steps
  it predicts the mirrored half of 12 unseen 131,072-token sequences (786,432 tokens) with 100%
  accuracy [A1, A2, A3] (Sec. 5.1.1, p. 5)
- C2: On the copy task at context 8,192 with one self-attention layer, after 25K steps, 1,024 latents
  converge at batch 128 but not at batch 64 (under 1% accuracy), and 2,048 latents converge at both:
  more targets per sequence substitute for batch size [A1, A2] (Sec. 5.1.2, p. 5, Table 2, p. 5)
- C3: ImageNet 64×64 validation: 3.40 bits per dim (60 layers, 750K steps), against 3.42 to 3.57 for
  earlier autoregressive models and 3.40 for a diffusion model [A1, A2, A4] (Sec. 5.2, p. 6,
  Table 3, p. 6)
- C4: The ImageNet model trained with 1,024 latents can be evaluated with other latent counts,
  context unchanged: 16, 64, 512, 1,024, 1,536, 2,048, 4,096 latents give 3.5664, 3.4946, 3.4139,
  3.4025, 3.3986, 3.4018, 3.5569 validation bits per dim at 1.99, 2.02, 2.81, 3.68, 4.69, 5.88, 12.28
  minutes per image on a TPUv3 core [A1, A2, A4] (Sec. 5.2.1, p. 6, Table 4, p. 6)
- C5: With ImageNet reordered so all reds, then greens, then blues come (16 layers, 30K steps), a
  1,024-input model gets 4.63 bits per dim against 3.53 with the full 12,289; in raster order both
  get about the same (3.55, 3.54) [A1, A2, A3] (Sec. 5.2.2, p. 7, Table 5, p. 7)
- C6: PG-19 test perplexity with the same tokenisation: 60-layer models get 28.9 (context 2,048) and
  29.0 (4,096), against 33.2 Routing, 33.6 Compressive and 36.3 Transformer-XL, but their validation
  45.9 is worse than the 43.4 and 45.5 reported for the last two [A1, A4] (Table 6, p. 7,
  Sec. 5.3, p. 7)
- C7: On PG-19 there is no evidence of improvement from context beyond 2,000 tokens [A1]
  (Sec. 5.3, p. 7, Table 6, p. 7)
- C8: Internal Books data, 36 layers, 500K steps: perplexity 14.88, 14.60, 14.57, 14.56 at contexts
  1,024, 4,096, 8,192, 16,384, at 2.19 to 1.75 training steps per second [A1, A3, A4] (Sec. 5.4, p. 8,
  Table 7, p. 8)
- C9: Books, against Transformer-XL (context 1,024) matched in steps per second: 36-layer models at
  1,024 to 16,384 context get 14.006, 13.806, 13.791, 13.749 against 14.822, 14.719, 14.593, 14.276
  for 23, 24, 25, 28 layers [A1, A4] (Sec. 5.4, p. 8, Table 8, p. 8)
- C10: Books, deepest models that fit: every Perceiver AR (56-62 layers, 12.660 to 12.849) beats the
  42-layer Transformer-XL (13.253) [A1, A4] (Sec. 5.4, p. 8, Table 9, p. 8)
- C11: In the authors' code on TPUv3 a decoder transformer is limited to 2,048 context even at 6
  layers and Transformer-XL reaches 8,192 total at 6 layers, while Perceiver AR trains at 65,536 and
  loses much less speed as context and depth grow [A4] (Sec. 4.1, p. 4, Fig. 3)
- C12: WikiText-103 (18 layers): test perplexity 18.52, 18.35, 18.25, 18.37 at contexts 1,024 to
  8,192, on par with Transformer-XL (18.42 reimplemented, 18.2 published) and behind Compressive
  (17.1) and Routing (15.8) [A1] (Sec. 5.5, p. 8, Table 10, p. 8)
- C13: MAESTRO v1 symbolic: validation negative log-likelihood 1.82 (context 4,096, 2,048 latents,
  12 layers) against Music Transformer's 1.84 (6 layers, 2,048-token crops, with augmentation)
  [A1, A2, A3] (Sec. 5.6, p. 9, Table 11, p. 9)
- C14: With 1,024 latents on one TPUv3 core, activation caching with a periodic reset cuts generating
  a 12,289-token image from 7.93 to 3.68 minutes; naive caching degrades output when run past the
  latent count [A2] (App. E.3, pp. 19-20, Fig. 11)
- C15: SoundStream test negative log-likelihood, 32K-context against 8K-context models, the former
  about 1.6× larger (366.3M/391.5M/408.3M against 215.2M/240.4M/257.1M parameters at 12/18/22 kbps):
  the 32K model is better at 22 kbps (2.55 vs 2.60), worse at 12 kbps (2.31 vs 2.25) and near equal at
  18 kbps (2.52 vs 2.53) [A1, A3, A4] (App. I, pp. 22-24, Table 13, p. 22)
- C16: On MAESTRO v3 at context 4,096, cross-attend dropout (post-attention dropout held at 0.5)
  helps less as depth grows, with no effect at 48 layers, while post-attention dropout (cross-attend
  held at 0.7) helps more: 0.75 hurts at 12 layers and none overfits quickly at 48 (read off curves)
  [A1] (App. H, p. 23, Fig. 14, p. 22, Fig. 15, p. 23)
- C17: On Books, each doubling of context improves perplexity with diminishing returns at every
  evaluation stride; the 16,384 model's gain over 1,024 is 0.8 at stride 1,024 and 0.26 at stride 16
  [A1, A3, A4] (App. B, p. 14, Fig. 10)
- C18: ImageNet, symbolic-music and audio samples show long-range coherence (qualitative); in audio,
  lower codec bitrates buy longer structure at lower fidelity
  [A1, A2, A4] (Abstract, p. 1, App. A, p. 14, Sec. 5.6, p. 9, Sec. 5.7, p. 9)

## Implementation notes

- Cross-attention mask: latent n may not attend input m > n + M − N − 1 (source: App. C, p. 15)
- The cross-attention map (heads × inputs × latents) dominates memory; split heads into groups, or
  chunk, at some cost in throughput (source: App. E.1, p. 17)
- Cached generation: keep a buffer as wide as the training latents; when full, run a full pass with
  half as many latents and refill (source: App. E.3, p. 20)
- Evaluate with a stride of half the latent count (source: App. G, p. 23)
- Rotating only part of the channels (the first 50%, 25% in most music models) works better
  (source: App. F.2, p. 21, App. F.8, p. 22)
- Authors' code (source: authors' code https://github.com/google-research/perceiver-ar, not
  inspected)

## Limitations / open questions

- Context beyond 2,000 tokens did not help on PG-19, and contexts past 2,048 on WikiText-103 gave
  little or nothing (Sec. 5.3, p. 7, Table 10, p. 8)
- Audio models trade long-term structure against fidelity (Sec. 5.7, p. 9)
- Inconsistency: Sec. 5.5 says contexts 4,096 and 8,192 are harmful, but the 4,096 row has the best
  Perceiver AR test perplexity, 18.25 (p. 9, Table 10, p. 8)
- Inconsistency: Table 7 and Table 8 give different perplexities for 36-layer models at the same
  contexts (14.88 vs 14.006 at 1,024); the difference in evaluation is not stated (p. 8)
- Open question: on PG-19 the test lead comes with worse validation perplexity; the authors point to
  the few books in both splits (Sec. 5.3, p. 7)

## Related

- extends [[vaswani2017attention]]: a causal cross-attention into fewer latents before the decoder
  stack.
- related [[dai2019transformerxl]]: the main baseline; context through cached states without
  gradient, where here one cross-attention passes gradient to every input.
- related [[child2019sparse]]: a fixed sparsity pattern instead; the ImageNet baseline (C3).
- related [[rae2020compressive]]: compressed memory; the PG-19 baseline (C6).
- related [[hutchins2022block]]: a later long-context model that reports against this PG-19 result.
- related [[ryoo2023turing]]: also reads a large memory with a few latent queries.
- uses [[zeghidour2022soundstream]]: the audio tokens it models (C15, C18).
- related [[wu2022memorizing]]: a 65K external memory takes PG-19 perplexity from 11.88 to 11.37
  ([[wu2022memorizing#C2]], [[wu2022memorizing#C1]]), where C7 sees no gain past 2,000 tokens; models
  and setups differ.
- related (our setting), untested: a few latents for recent steps reading a long history, with compute
  set at test time, suits a fixed real-time budget in principle; our models are far smaller than
  these and nothing here is tested on control.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
