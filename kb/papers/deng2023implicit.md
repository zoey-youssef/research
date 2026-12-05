---
id: deng2023implicit
title: Implicit Chain of Thought Reasoning via Knowledge Distillation
authors: [Yuntian Deng, Kiran Prasad, Roland Fernandez, Paul Smolensky, Vishrav Chaudhary, Stuart Shieber]
year: 2023
venue: arXiv preprint
url: https://arxiv.org/abs/2311.01460
arxiv: 2311.01460
doi:
pdf_sha256: 64ade4ae760210f58b26fd95708781222eb33cb082d2e55acb5eeb31dcabde50
tags: [implicit-cot, latent-reasoning, distillation, hidden-states, chain-of-thought, language-model, arithmetic]
area: memory
area2:
status: read
read: 2026-12-05
---

# Implicit Chain of Thought Reasoning via Knowledge Distillation

## TL;DR

Distils a teacher's chain-of-thought hidden states into one predicted vector per layer, so a GPT-2
answers directly: 5x5 multiplication rises from 2% (no CoT) to 96%, GSM8K from 17% to 22%, at
0.66-0.73 of no-CoT throughput. Explicit CoT stays far more accurate on GSM8K (41-45%).

## Problem

Explicit CoT makes the model write its intermediate steps token by token, which delays the answer.
The authors ask whether reasoning can instead happen "vertically", across the layers of one forward
pass, rather than "horizontally" across generated tokens (Sec. 1, pp. 1-2). No intermediate token is
sampled at test time, and nothing is fed back recurrently: the thought is a fixed stack of L vectors,
one per layer.

## Method

A teacher is finetuned for explicit CoT; then three steps (Sec. 3, Fig. 1, pp. 4-6):
1. **Mind-reading.** From the teacher's L layers x T intermediate-token hidden states, take one
   vector per layer on a (stretched) diagonal: layer l reads column t_l = min(floor(1 + D(l-1)), T),
   with D fixed or (T-1)/(L-1). A student with the same depth has these vectors (after a per-layer
   one-layer MLP) substituted for its own states right after the input, and learns to predict the
   answer, teacher frozen (Sec. 3.1, p. 5).
2. **Thought emulation.** An emulator with as many layers as the teacher predicts the L vectors from
   the input alone, by squared error (Eq. 1, p. 6). When several reasoning paths exist it predicts a
   per-layer mixture instead, with each component supervised to be the intermediate token at t_l, to
   avoid mode collapse (Eq. 2, p. 6).
3. **Couple and optimize.** Emulator output feeds the student, trained on answers only, with no
   intermediate steps needed: both parts on arithmetic, the emulator alone on GSM8K (student frozen;
   training only the student instead gives 13.0%, Sec. 6, p. 8). The mixture's argmax is relaxed by
   a softmax at temperature 0.05 (Sec. 3.3, App. D.3, p. 6, pp. 16-17).

Models are GPT-2 Small (12 layers) and Medium (24). Teacher states are normalised to zero mean and
unit variance per vector; the emulator adds an LSTM with self-attention over the layers; the mixture
is used for GSM8K only (Sec. 4.3, App. D, p. 7, p. 16). Data: 4x4 and 5x5 multiplication (808k
sampled training equations, BIG-bench test) and GSM8K-Aug (378k, mostly GPT-4 generated; original
test set) (Table 2, App. A, p. 7, p. 14). Median intermediate tokens: 47, 75 and 59 (Table 2, p. 7).
The implicit-CoT teacher sees equations only; the explicit-CoT baselines see natural-language steps
on GSM8K (App. A.2, p. 14).

## Assumptions

- A1: a teacher finetuned on explicit intermediate reasoning steps is available, with the training
  steps themselves, and the student matches its depth (Sec. 3, Sec. 3.1, Sec. 8, p. 5, p. 9)
- A2: the training set is large and mostly synthetic (378k to 808k examples); the authors found the
  approach needs this (Sec. 4.1, p. 7)
- A3: the tasks are math (multi-digit multiplication and grade-school word problems) with short final
  answers scored by exact match (Sec. 4.1, Table 3, p. 6, p. 8)
- A4: the base models are GPT-2 (12 to 36 layers), pretrained for token-by-token reasoning, finetuned
  on each task (Sec. 4.2, Sec. 5, pp. 7-8)
- A5: inference runs one example at a time (batch size 1), emulator layers not parallelised
  (Table 3, Sec. 5, p. 8)

## Claims

- C1: 5x5 multiplication, GPT-2 Medium: implicit CoT reaches 96% exact-answer accuracy vs 2% with no
  CoT and 100% with explicit CoT [A1, A2, A3, A4] (Table 3, Sec. 5, pp. 7-8)
- C2: 4x4 multiplication: implicit CoT gets 97% (Small) and 96% (Medium) vs 29% and 76% with no CoT;
  explicit CoT gets 100% [A1, A2, A3, A4] (Table 3, p. 8)
- C3: GSM8K-Aug: implicit CoT gets 20% (Small) and 22% (Medium) vs 13% and 17% for the same sizes
  with no CoT (17% is the best no-CoT GPT-2); explicit CoT gets 41-45% [A1, A2, A3, A4]
  (Table 3, Sec. 5, p. 8)
- C4: depth seems to matter: GPT-2 Small solves 4x4 (97%) but only 10% of 5x5, where the 24-layer
  Medium gets 96%; the authors suggest enough layers are needed for the intermediate calculations
  [A1, A2, A3, A4] (Table 3, Sec. 5, p. 8)
- C5: throughput relative to the same model with no CoT is 0.66-0.73 for implicit CoT and 0.08-0.17
  for explicit CoT (5x5 Medium: 0.73 vs 0.14) [A4, A5] (Table 3, p. 8)
- C6: which teacher states are kept matters: 4x4, GPT-2 Small, validation accuracy is 100.0% with the
  diagonal, 84.4% with the top row, 57.6% with the bottom row and 29.9% with the first column
  [A1, A3, A4] (Sec. 6, p. 8)
- C7: the mixture emulator is crucial on GSM8K-Aug: 11.2% validation accuracy without it, 20.2% with
  it (GPT-2 Small, D=2) [A1, A3, A4] (Sec. 6, p. 8)
- C8: the end-to-end step matters: on GSM8K-Aug (Medium, D=1) validation accuracy is 9.4% for the
  coupled parts without it and 21.9% after it; optimising only the student with the emulator frozen
  gives 13.0% [A1, A3, A4] (Sec. 6, p. 8)
- C9: before end-to-end optimisation the predicted mixture components read like the teacher's steps;
  afterwards they are no longer interpretable, and using them as words to derive the answer gets 0%
  [A1, A4] (Sec. 6, Table 5, App. F, pp. 8-9, pp. 17-18)

## Implementation notes

- AdamW, batch 32, learning rate 5e-5. Baselines: 30 (4x4), 40 (5x5), 15 (GSM8K) epochs; students:
  15, 40, 15; emulator 30; couple-and-optimize 10, 10, 20 (source: App. E, p. 17)
- D is searched over {1, 2, 3, dynamic}: dynamic is best for arithmetic, 2 for GSM8K Small, 1 for
  GSM8K Medium (source: App. D.1, p. 16)
- Per-layer MLP: H to 4H, ReLU, back to H (source: App. D.1, p. 16)
- Arithmetic steps write digits in reverse order, low digit first (source: App. A.1, p. 14)
- On GSM8K the student is frozen during couple-and-optimize to limit overfitting; arithmetic finetunes
  both (source: App. D.3, p. 17)
- Code, data and models: https://github.com/da03/implicit_chain_of_thought/ (source: Sec. 1, p. 2)

## Limitations / open questions

- The reasoning is not human-readable (Sec. 8, p. 9).
- The method depends heavily on the teacher's reasoning as a starting point (Sec. 8, p. 9).
- Accuracy lags explicit CoT by a large margin; the authors offer two possible reasons, GPT-2's
  pretraining for horizontal reasoning and too few layers for the number of steps (Sec. 5, p. 8).
- Inconsistency: Table 5's caption gives 11.2% task accuracy before couple-and-optimize; Sec. 6 gives
  9.4% for the same setting, which the caption instead gives for the mapped words (p. 17, pp. 8-9).
- Open question (reader's): compute at test time is fixed by the depth; there is no way to think
  longer on a harder input.
- Open question (reader's): for a real-time game policy, this is the cheap end (one pass plus an
  emulator), but it needs a reasoning teacher whose states are worth copying, which play data does
  not provide.

## Related

- related [[chevalier2023adapting]]: also replaces text with learned continuous vectors, to compress
  context rather than reasoning
- related [[mu2023learning]]: distils the effect of a text prompt into a few activations
- related: Deng et al. 2024, From Explicit CoT to Implicit CoT (deng2024implicit, a follow-up by the
  first author in a sibling batch, not on main yet)

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
