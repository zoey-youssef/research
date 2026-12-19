---
id: sukhbaatar2019adaptive
title: "Adaptive Attention Span in Transformers"
authors: [Sainbayar Sukhbaatar, Edouard Grave, Piotr Bojanowski, Armand Joulin]
year: 2019
venue: ACL 2019
url: https://arxiv.org/abs/1905.07799
arxiv: 1905.07799
doi: 10.18653/v1/p19-1032
pdf_sha256: 0060fbd8a756f0e6096a93dd63bf878d3925c34d0c4c911dc86ba12a5bde0cd0
tags: [transformer, attention-span, long-context, language-modeling, adaptive-computation]
area: memory
area2:
status: read
read: 2026-12-19
---

# Adaptive Attention Span in Transformers

## TL;DR

Each attention head learns how far back to look, through a soft mask with an L1 penalty on its span.
With span limits up to 8,192 characters the average stays in the hundreds, and the models set new
best bits per character on text8 and enwik8 with fewer parameters and FLOPs.

## Problem

Attention costs time and memory per token in proportion to its span, and every head of a transformer
shares one span, although some heads use only recent history and others the whole context
(Sec. 2.1, Sec. 2.2, p. 2, Fig. 1).

## Method

### Setup

- Character-level language modelling on text8 and enwik8 (100M characters each), in the setting of
  Al-Rfou et al., scored in bits per character (Sec. 3, p. 3).

### Architecture and sizes

- Decoder transformer with Shaw et al.'s relative position embeddings (one set shared by all heads)
  and Transformer-XL's caching (Sec. 2.1, p. 1, Sec. 3, p. 3, Eq. 1).
- Per head, a span z in [0, S] and a mask m_z(x) = clip((R + z − x)/R, 0, 1) on distance x: the
  attention weights are multiplied by it and renormalised (Sec. 2.2, p. 2, Fig. 2).
- Dynamic variant: z_t = S·sigmoid(v·x_t + b), a span that depends on the current input
  (Sec. 2.2, p. 3).
- Small: 12 layers, width 512, feed-forward 2048. Large: 24 layers, width 768, feed-forward 4096.
  Both 8 heads per layer (Sec. 3, p. 3).

### Objective

- Negative log-likelihood plus (λ/M) Σ z_i over the spans, M the number of heads per layer
  (Sec. 2.2, p. 2). λ = 2×10⁻⁶ and R = 32; λ = 0.5×10⁻⁶ at S = 8192 (Sec. 3, p. 3).

### Training and compute

- Adagrad, batch 64, blocks of 512 characters, learning rate 0.07 after 32k linear warm-up steps,
  per-module gradient clipping at 0.03 (Sec. 3, p. 3).
- Small models: dropout 0.3, 600K steps (900K at S = 8192), about 2-3 days on 8 V100s. Large:
  dropout 0.4 until validation stops improving (250K steps text8, 150K enwik8), then 20K more at a
  tenth of the learning rate (Sec. 3, p. 3).

### Design choices

- A learned span per head instead of one shared span (C5, C6, C9) (Sec. 2.2, p. 2).
- A soft, differentiable mask, so z is trained with the other weights (Sec. 2.2, p. 2).
- z is reparameterised as S·z' with z' starting at 0; the dynamic bias starts at −4, so spans start
  short (Sec. 3, p. 3).
- Input-dependent spans do no better than per-head constants on text8 (C10).

## Assumptions

- A1: the task is character-level next-token prediction on text (Sec. 3, p. 3)
- A2: heads need very different amounts of history, most of them little and a few much
  (Sec. 2.2, p. 2)
- A3: earlier states are cached and positions are relative, so attending further back needs no
  recomputation (reader's inference, Sec. 2.1, p. 1)
- A4: the penalty weight λ is set for the span limit, so that spans can grow where they help
  (Sec. 3, p. 3)

## Claims

- C1: text8, small models: the 12-layer adaptive model (38M, limit 8192, average span 314) gets test
  1.11 bpc against 1.18 for Al-Rfou et al.'s 12-layer model (44M, span 512) [A1, A2, A3, A4]
  (Table 1, p. 4)
- C2: text8, large models: the 24-layer adaptive model (209M, average span 245, 179M FLOPs per step)
  gets test 1.07 bpc against 1.08 for Transformer-XL (277M, span 3800, 438M) and 1.13 for the
  64-layer model (235M, span 512, 120G) [A1, A2, A3, A4] (Table 1, p. 4)
- C3: enwik8, small models at limit 8192: adaptive (39M, 41M FLOPs) gets test 1.02 bpc against 1.06
  for Transformer-XL (41M, 64M) and 1.11 for T12 (44M, 22G) [A1, A2, A3, A4] (Table 2, p. 4)
- C4: enwik8, large models: the 24-layer adaptive model (209M, 181M FLOPs) gets test 0.98 bpc against
  0.99 for Transformer-XL 24 layers (277M, 438M), 1.03 for 18 layers (88M) and 1.06 for the 64-layer
  model [A1, A2, A3, A4] (Table 2, p. 4)
- C5: Dev bpc of the small models falls as the span limit S grows, for fixed and adaptive spans, and
  the adaptive model gains more from long spans; no fixed-span model was trained at 8192 for lack of
  memory [A1, A2, A3, A4] (Sec. 3, p. 3, Fig. 3)
- C6: The FLOPs of one-step inference grow almost linearly with S for fixed spans and stay nearly
  constant for adaptive ones, a reduction of up to 70% at large spans [A1, A2, A3, A4]
  (Sec. 3, p. 3, Fig. 3)
- C7: In the fixed-span small model the feed-forward layers are 62% of the FLOPs at S = 256, while
  attention is 82% at S = 8192 [] (Sec. 3, p. 4)
- C8: The largest fixed span that fits in training memory is 2,048, at about 550 ms per batch (4,096
  needed split batches); an adaptive model with limit 8,192 fits and takes a similar time per batch
  [A2, A3, A4] (Sec. 3, pp. 4-5)
- C9: In a 12-layer model with limit 4096 the lowest 5 layers keep the smallest span (R = 32) and a
  few heads in higher layers exceed several thousand; span tends to rise with depth, not
  monotonically [A1, A4] (Sec. 3, p. 3, Fig. 4)
- C10: text8, limit 1024: dynamic spans and adaptive spans both reach dev 1.08 bpc, at average spans
  of 149 and 123 [A1, A3, A4] (Table 3, p. 5)
- C11: The average dynamic span rises at the beginning of words and in the middle of compound words
  (one example) [A1] (Sec. 3, p. 5, Fig. 5)
- C12: All heads of a layer read the same state vectors, so the longest span in each layer sets the
  memory use, and the FLOPs too when the heads are computed together [] (Sec. 3, p. 4)

## Implementation notes

- The span-limit sweep (C5) is probably on text8, since its values fit Tables 1 and 3; neither the
  text nor the figure names the dataset (source: assumption)
- The released code is the reference for details the paper omits
  (source: footnote 1, p. 1; authors' code https://github.com/facebookresearch/adaptive-span, not
  inspected)
- To save memory or time in practice, cache and compute per layer up to the layer's longest head span
  (source: Sec. 3, p. 4)
- With the small mask, a head's span cannot fall below about R characters, so R sets the floor cost
  (source: Sec. 3, p. 3)
- Whether the penalty is on z or on z' = z/S after reparameterisation is not said; check the code
  before reusing λ (source: assumption)

## Limitations / open questions

- Only character-level language modelling on two related corpora (Sec. 3, p. 3)
- The paper reports no seeds or error bars, and the 0.98 against 0.99 and 1.07 against 1.08 margins
  are 0.01 (Table 1, p. 4, Table 2, p. 4)
- The FLOPs gap to T12 and T64 (G against M) probably comes mostly from the baselines not caching,
  not from the spans (reader's inference, Table 1, p. 4, Table 2, p. 4)
- Figure 3 draws the fixed-span values at 8192 dashed, though no such model was trained; whether the
  "up to 70%" rests on that extrapolation is not said (Sec. 3, p. 3, Fig. 3)

## Related

- extends [[vaswani2017attention]]: gives each head its own learned span.
- uses [[dai2019transformerxl]]: its state caching; also the strongest baseline (C2, C4).
- related [[rae2020compressive]]: keeps long context by compressing old states instead; cites this
  model's enwik8 result.
- related [[child2019sparse]]: cuts attention cost with a fixed sparsity pattern rather than a
  learned span.
- related [[graves2017adaptive]]: the adaptive computation idea behind the dynamic span.
- related (our setting), untested: a learned per-head span could show how much history a game policy
  uses and cap the cache it keeps; nothing here is tested on control.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
