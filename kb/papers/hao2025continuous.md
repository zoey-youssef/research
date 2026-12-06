---
id: hao2025continuous
title: "Training Large Language Models to Reason in a Continuous Latent Space"
authors: [Shibo Hao, Sainbayar Sukhbaatar, DiJia Su, Xian Li, Zhiting Hu, Jason Weston, Yuandong Tian]
year: 2025
venue: COLM 2025
url: https://arxiv.org/abs/2412.06769
arxiv: 2412.06769
doi:
pdf_sha256: 27db5069d4361a607f02133ab4da4d9dae601bfbff0677191b3ba7febe2f987c
tags: [coconut, latent-reasoning, continuous-thought, chain-of-thought, curriculum, test-time-compute, thinking-tokens]
area: memory
area2:
status: read
read: 2026-12-05
---

# Training Large Language Models to Reason in a Continuous Latent Space

<!-- Version read: arXiv v4 (dated August 2026). -->

## TL;DR

Coconut feeds the last hidden state back as the next input instead of sampling a token, trained by
a curriculum swapping CoT steps for latent thoughts. GPT-2: beats CoT on two logic tasks with fewer
tokens, not on GSM8k; without the curriculum, no better than no-CoT (far worse on ProntoQA).

## Problem

Chain of thought must express every reasoning step as word tokens, spending similar compute on every
token although many serve only fluency and a few need real planning (Sec. 1, p. 1). The paper asks
whether a model can reason in its own latent space.

## Method

- Two modes. Between <bot> and <eot> (latent mode) the last hidden state, after the final norm,
  replaces the next token's input embedding; outside it the model decodes as usual. No next-token
  distribution is defined for latent positions, though the LM head can probe them (Sec. 3, p. 4).
- Curriculum from CoT data: stage 0 trains on plain CoT; at stage k the first k steps are replaced by
  k × c latent thoughts (c per step), and the optimizer state is reset at each switch (Fig. 2,
  Sec. 3, p. 4).
- Loss is the usual negative log-likelihood, masked on the question and the latent thoughts. Latent
  thoughts are not trained to compress the removed text, only to help predict what follows
  (Sec. 3, p. 4).
- Gradients flow through the latent thoughts. n latent thoughts need n + 1 sequential forward
  passes (a KV cache avoids repeated work, but the passes do not parallelise) (Sec. 3, p. 4, p. 5).
- Inference: <bot> follows the question; <eot> comes either from a classifier on latent thoughts or
  after a fixed number of them. Both worked comparably; the fixed number is used (Sec. 3, p. 5).
- Tasks: GSM8k (math, c = 2), ProntoQA and the new ProsQA (path finding in a random DAG of "is a"
  facts, c = 1). Base model GPT-2 (Sec. 4.1, p. 5, Sec. 5.1, p. 9, App. A.2, p. 15).
- Baselines: CoT, No-CoT, iCoT (staged removal of CoT tokens), pause tokens; variants without the
  curriculum, without thoughts (curriculum only), and with <pause> as thoughts (Sec. 5.2, p. 9,
  p. 10).

## Assumptions

- A1: Training data has step-by-step language reasoning chains to supervise the staged curriculum (Sec. 3, p. 4, Sec. 5.3, p. 11)
- A2: The base model is a pretrained GPT-2, finetuned per dataset (Sec. 4.1, p. 5)
- A3: A problem-solving setting: a question, then reasoning, then an answer, with greedy decoding (Sec. 3, p. 4, Sec. 5.1, p. 9)
- A4: The number of latent thoughts at inference is set by hand to match the final training stage, unless varied on purpose (Sec. 5.1, p. 9)
- A5: Tasks need short chains: at most 6 steps in the logic datasets (Sec. 5.1, p. 9)
- A6: The tasks are synthetic or grade-school benchmarks: GSM8k, ProntoQA and ProsQA (reader's inference, Sec. 5.1, p. 9)

## Claims

- C1: GSM8k accuracy: CoT 42.9 ± 0.2, Coconut 34.1 ± 1.5, iCoT 30.0 (taken from Deng et al.), No-CoT 16.5 ± 0.5, pause tokens 16.4 ± 1.8; CoT generates 25.0 tokens, Coconut 8.2, the direct methods 2.2 [A1, A2, A3, A4, A6] (Table 1, p. 9)
- C2: ProntoQA: Coconut 99.8 ± 0.2 (9.0 tokens) against CoT 98.8 ± 0.8 (92.5), No-CoT 93.8 and iCoT 99.8; the no-thought and pause-as-thought variants reach 99.9 and 100.0 [A1, A2, A3, A4, A5, A6] (Table 1, p. 9)
- C3: ProsQA: Coconut 97.0 ± 0.3 (14.2 tokens) against CoT 77.5 ± 1.9 (49.4) and No-CoT 76.7; iCoT scores 98.2, pause-as-thought 96.6 and no-thought 95.5 (8.2 tokens each) [A1, A2, A3, A4, A5, A6] (Table 1, p. 9)
- C4: Without the curriculum Coconut does no better than No-CoT (GSM8k 14.4 vs 16.5, ProntoQA 52.4 vs 93.8, ProsQA 76.1 vs 76.7) [A2, A3, A6] (Table 1, p. 9, Sec. 5.3, p. 11)
- C5: On GSM8k, latent thoughts beat the same curriculum with none (21.6) or with <pause> tokens (24.1), so the extra compute of chained thoughts matters there; on the two logic tasks it does not appear to be the bottleneck [A1, A2, A4, A6] (Table 1, p. 9, Sec. 5.3, p. 10)
- C6: Pause tokens trained without CoT supervision do not help over No-CoT in this setup (16.4, 77.7 ± 21.0, 75.9) [A2, A3, A6] (Table 1, p. 9)
- C7: On GSM8k, accuracy rises steadily as c goes from 0 to 1 to 2 [A1, A2, A6] (Fig. 8, Sec. 5.3, p. 10)
- C8: c = 3 gives a slight drop with more variance: adding three thoughts at once spikes the training loss, especially at the last stage switch [A1, A2, A6] (App. C.1, p. 17)
- C9: On GSM8k, as language steps are removed, curriculum CoT models lose accuracy quickly while Coconut (two latent thoughts per removed step) loses much less [A1, A2, A6] (Fig. 8, Sec. 5.3, p. 10)
- C10: On ProsQA, forcing more latent thoughts (k from 0 to 6, same weights) before switching to language raises final-answer accuracy overall (k = 1 about equal to k = 0, about 86-87%; k of 3 or more about 96-97%) and the share of correct reasoning, with fewer hallucinated edges and wrong targets [A1, A2, A3, A5, A6] (Fig. 3, Sec. 4.2, p. 6)
- C11: Probing suggests a breadth-first-like search: a latent thought keeps several candidate next nodes (top-1 to top-3 gaps are wide after the first thought and narrow after the second), and the model is not trained to do this [A2, A5, A6] (Fig. 5, Fig. 6, Sec. 4.3, p. 7, p. 8, p. 3, Sec. 1)
- C12: The probed "value" of a node separates correct from incorrect candidates better for nodes of lower height (nearer the leaves), which the authors give as why delaying decisions helps [A2, A6] (Fig. 7, Sec. 4.4, p. 8)
- C13: Decoding the first latent thought with the LM head on a GSM8k problem often gives plausible intermediate results [A2, A6] (Fig. 9, Sec. 5.3, p. 10)
- C14: Per-example inference time at batch size 1 on an A100: No-CoT 0.03, 0.03, 0.08 s; CoT 0.26, 0.85, 0.47 s; Coconut 0.09, 0.11, 0.15 s (GSM8k, ProntoQA, ProsQA), roughly proportional to generated tokens [A2, A4] (Table 4, App. B, p. 17)
- C15: With c = 1 on GSM8k, Coconut over No-CoT: Llama 3.2-3B 31.7 vs 26.0, Llama 3-8B 43.6 vs 42.2, smaller gains than with GPT-2; the authors suggest language-focused pretraining as a possible reason [A1, A3, A6] (Table 5, App. C.2, p. 17, p. 18)

## Implementation notes

- GPT-2, learning rate 1e-4, effective batch 128 (source: Sec. 4.1, p. 5).
- GSM8k: 6 epochs in stage 0, 3 per later stage, 3 curriculum stages plus one more that keeps 3c thoughts and removes all remaining text; training data is the synthetic set of Deng et al. 2023 (source: Sec. 5.1, p. 9).
- Logic tasks: 6 stages after stage 0, 5 epochs each (source: Sec. 5.1, p. 9).
- All stay in the last stage up to 50 epochs; the checkpoint is picked on validation accuracy (source: Sec. 5.1, p. 9).
- A chain shorter than k steps loses all its language steps; <bot> and <eot> don't count towards c (source: footnote 1, Sec. 3, p. 4).
- Llama runs: 3 epochs at stage 0, 1 per later stage (source: App. C.2, p. 17).
- Train/validation/test: GSM8k 385620/500/1319, ProntoQA 9000/200/800, ProsQA 17886/300/500 (source: Table 3, App. A.3, p. 17).
- ProsQA graphs average 23 nodes, 36 edges, shortest path 3.8 (source: Table 2, p. 16, Alg. 1, p. 16).
- "# Tokens" appears to count the latent positions (Coconut = direct + 6) (source: assumption).
- Code: https://github.com/facebookresearch/coconut, not inspected (source: Abstract, p. 1).

## Limitations / open questions

- The aim is to show properties of latent reasoning; it does not beat CoT on GSM8k, and the authors
  think doing so generally needs latent-space pretraining (App. C.2, p. 18).
- Better ways to learn latent reasoning, especially without language chains, are needed
  (Sec. 5.3, p. 11). Training is sequential and its efficiency is left open (Sec. 3, p. 5).
- iCoT still edges out the curriculum-only variant, perhaps from its finer removal schedule
  (Sec. 5.3, p. 11).
- Inconsistencies: Fig. 3's ProsQA baseline bars look a few points off Table 1; Fig. 8's c = 0 point
  (about 25) differs from the no-thought variant (21.6); node height is the longest distance to a
  leaf in Fig. 5 and the shortest in Sec. 4.4.
- Open questions (reader's): the search interpretation rests on forced language readouts, mostly one
  worked example plus aggregate curves; there is no test of more thoughts than trained.
- For a real-time policy (reader's): each latent thought is a serial forward pass, so latency grows
  with their number; and a game dataset has no language chain for the curriculum, so some other
  intermediate supervision would be needed.

## Related

- uses [[goyal2024pause]]: pause tokens are a baseline and a variant (Sec. 5.2, p. 9, p. 10).
- related [[pfau2024dot]]: filler tokens, cited as not extending expressivity the way CoT does (Sec. 2, p. 3).
- related [[geiping2025recurrent]]: latent-space pretraining, which the authors say beating CoT likely requires (App. C.2, p. 18).
- related [[bulatov2022recurrent]]: also carries continuous state forward, across segments instead of as reasoning steps (Sec. 2, p. 3).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
