---
id: geiping2025recurrent
title: "Scaling up Test-Time Compute with Latent Reasoning: A Recurrent Depth Approach"
authors: [Jonas Geiping, Sean McLeish, Neel Jain, John Kirchenbauer, Siddharth Singh, Brian R. Bartoldson, Bhavya Kailkhura, Abhinav Bhatele, Tom Goldstein]
year: 2025
venue: NeurIPS 2025
url: https://arxiv.org/abs/2502.05171
arxiv: 2502.05171
doi:
pdf_sha256: 96f4543683a06a470ccb0b6b0db27a98f283fde9467d175e838f03a629a76c7b
tags: [recurrent-depth, latent-reasoning, looped-transformer, test-time-compute, truncated-backprop, early-exit, language-model]
area: memory
area2:
status: read
read: 2026-12-05
---

# Scaling up Test-Time Compute with Latent Reasoning: A Recurrent Depth Approach

<!-- Version read: arXiv v2. -->

## TL;DR

Huginn, a 3.5B language model that loops one block of layers a random number of times in training
(gradients through the last 8), runs more loops at test time to improve, saturating by about 32 or
less on most tasks; it beats a fixed-depth twin, most clearly on math, with no CoT training data.

## Problem

Test-time compute is usually scaled by generating longer chains of thought, which needs long
demonstrations and long contexts, and forces internal computation through one verbalised token at a
time (Sec. 1, p. 1, Sec. 2, p. 2). The paper asks whether a depth-recurrent model can be pretrained
at scale and improve by iterating in latent space.

## Method

- Prelude P embeds tokens: e = P(x). State s_0 ~ N(0, σ²I). Recurrent block R is applied r times,
  s_i = R(e, s_{i-1}); coda C decodes s_r (Sec. 3.1, Fig. 2, p. 3).
- e is injected at every iteration and s_0 is random, to keep the recurrence stable and path
  independent (Sec. 3.1, p. 3).
- Layers: causal attention with RoPE, gated SiLU MLP, RMSNorm in a "sandwich" arrangement; R begins
  with a 2h → h adapter on the concatenation [s, e] and ends with a norm (Sec. 3.2, p. 3, p. 4).
- Each token has its own state; the recurrence is in depth, not over time (Sec. 3.3, p. 4).
- Training: r is drawn per step from a log-normal Poisson (τ ~ N(log r̄ − σ²/2, σ), r ~ P(e^τ) + 1,
  σ = 1/2); only the last k = 8 iterations are backpropagated, so backward memory and compute don't
  depend on r; the prelude still gets gradients through e (Eq. 1, Eq. 2, Sec. 3.3, p. 4).
- Main model: (l_P, l_R, l_C) = (2, 4, 2), h = 5280, r̄ = 32, about 1.5B non-recurrent, 1.5B core and
  0.5B embedding parameters; at 32 loops an effective 132 layers (Sec. 3.2, p. 4, Sec. 4.1, p. 5).
- 800B tokens (47000 steps) of public data skewed to code and math, with instruction data mixed in
  (Sec. 4.1, p. 4, p. 5, Sec. 5, p. 7).

## Assumptions

- A1: A depth-recurrent model pretrained from scratch with randomly sampled loop counts and truncated backpropagation (Sec. 3.3, p. 4)
- A2: A language-modelling objective at 3.5B parameters and about 0.8T tokens, one training run, data skewed to code, math and science (Sec. 4.1, p. 4, p. 5)
- A3: The input embedding is injected at every iteration and the initial state is random (Sec. 3.1, p. 3)
- A4: The sandwich-norm layout, learned adapter, scaled initialisation and lowered peak learning rate of the successful run (Sec. 4.3, p. 6)
- A5: Evaluation is zero-shot or few-shot with lm-eval-harness style benchmarks and code benchmarks (reader's inference, Sec. 5, p. 7)

## Claims

- C1: Accuracy on reasoning benchmarks improves with more test-time loops, up to a compute load the authors equate to a 50B-parameter fixed-depth transformer [A1, A2, A3, A4, A5] (Fig. 1, p. 1, Sec. 5.1, p. 7)
- C2: At r = 32 the 3.5B model beats the Pythia models on most Table 1 tasks and is roughly comparable to OLMo-7B (ahead on ARC-E, MMLU, SciQ; behind on the other five, e.g. HellaSwag 65.21 vs 75.52), and well behind later OLMo models [A1, A2, A3, A4, A5] (Table 1, Sec. 5.1, p. 7)
- C3: GSM8k CoT (flexible/strict) 42.08/34.80 with a system prompt and 34.57/32.60 without, MATH 11.24 and 12.58: above every compared general model except OLMo-2 on these [A1, A2, A3, A4, A5] (Table 2, Sec. 5.2, p. 8)
- C4: HumanEval pass@1 23.17 at r = 32 is above the other general-purpose models (next 20.12), but below StarCoder2; MBPP 24.80 is just below OLMo-7B-0724's 25.60 [A1, A2, A3, A4, A5] (Table 3, p. 8)
- C5: At 180B tokens in the same setup, the recurrent model at r = 32 beats its one-pass fixed-depth twin on all nine Table 4 tasks (HellaSwag 48.80 vs 37.34; GSM8k CoT flexible 10.24 vs 2.20) [A1, A2, A3, A4, A5] (Table 4, p. 9, Sec. 5.3, p. 8)
- C6: Run with one loop, the model barely improves from the 180B to the 800B checkpoint (HellaSwag 29.19 to 29.34, GSM8k about 0), so the later gains are in the iterations, not the prelude or coda [A1, A2, A3, A4] (Table 4, p. 9, Sec. 5.3, p. 8)
- C7: Saturation depends on the task: HellaSwag is near peak at 8-16 loops, while GSM8k CoT and HumanEval keep gaining up to about 32 [A1, A2, A3, A4, A5] (Fig. 7, p. 8)
- C8: On ARC-challenge the saturation point grows with the context to reason over: about 8-12 loops zero-shot, 20 with one example, 32 with 25-50 examples [A1, A2, A3, A4, A5] (Fig. 9, p. 9, Sec. 5.3, p. 8)
- C9: Performance on the harder tasks grows almost linearly with training tokens when given enough test-time loops [A1, A2, A3, A4] (Fig. 8, p. 9)
- C10: Giving the relevant fact (open book) raises OpenBookQA from 38.2 to 49.2, near OLMo-2's 53.4, which the authors read as less memorised knowledge but good use of context [A2, A5] (Table 5, Sec. 5.3, p. 9)
- C11: An exponential moving average over late checkpoints raises GSM8k to 47.23% flexible (38.59% strict) at r = 64 [A1, A2, A3, A4] (Sec. 5.4, p. 9)
- C12: At scale, norm and initialisation choices decide whether recurrence works: one run collapsed to identical hidden states across tokens, a second learned to ignore the state (same perplexity at 1 and 32 loops), and only the third setup used the loops [A1, A2] (Fig. 5, Sec. 4.3, p. 6)
- C13: With no exit training, stopping a token when the KL between successive steps' predictions drops below 5e-4 gives per-token adaptive compute, with mean step counts that differ by category (12.7 high-school math, 16.2 moral scenarios) [A1, A2, A3, A4] (Sec. 6.1, Fig. 10, p. 10)
- C14: That early exit does not significantly change first-turn MT-Bench (5.562 vs 5.662 at 32 loops, standard errors about 0.39) [A1, A2, A3, A4] (Sec. 6.1, p. 10, Table 6, p. 24)
- C15: Later tokens can attend to a token's deepest cached keys and values, and one KV cache can be shared cyclically across loops (budgets 4, 8, 16) without a significant MT-Bench change [A1, A2, A3, A4] (Sec. 6.1, Sec. 6.2, p. 10, Table 6, p. 24)
- C16: Warm-starting each token's state from the previous token's final state lowers the mean steps to exit, by about 0.2 to 1.2 in the plotted categories (the text says 1-2) [A1, A2, A3, A4] (Sec. 6.3, p. 10, p. 11, Fig. 13, p. 22)
- C17: Fewer loops can draft tokens that more loops verify, reusing the drafted states, so speculative decoding needs no separate draft model; proposed, not measured [A1] (Sec. 6.4, p. 11)
- C18: Latent trajectories converge at token-specific rates; many tokens reach a fixed point, some orbit or drift, and re-initialising s_0 gives similar behaviour (path independence), shown on examples [A1, A2, A3, A4] (Sec. 7, p. 12, p. 13, Fig. 11, p. 11, Fig. 22, p. 32)
- C19: In preliminary small-scale ablations, adding noise each step did not help, and a block conditioned on the step number could not extrapolate to more loops [A3] (Sec. 3.1, p. 3)
- C20: On unfinetuned multi-operand addition, single-digit accuracy improves with loops and 2-3 digit problems need more than 16; two operands work to 4-5 digits, but 4-5 operands rarely [A1, A2, A3, A4] (App. A.1, Fig. 14, p. 23)

## Implementation notes

- k = 8; at small scale it did as well as sampling k uniformly (source: Sec. 3.3, p. 4).
- One r per micro-batch, synchronised across workers (source: Sec. 4.1, p. 5).
- Init: truncated normal with variance 2/(5h), output projections 1/(5hl) with l = 132, embedding output scaled by √h, s_0 variance 2/5 (source: Sec. 4.1, p. 5).
- Adam with decoupled weight decay, β = (0.9, 0.95), update clipping, no ε, gradient clip 1, warm-up over 4096 steps then constant (source: Sec. 4.1, p. 5).
- Peak learning rate: Sec. 4.1 says 5e-4, but the successful run used 4e-5 per Sec. 4.3 (source: Sec. 4.1, p. 5, Sec. 4.3, p. 6).
- Vocabulary 65536 (BPE), sequences of 4096, MLP width 17920, 55 heads of 96, RoPE base 50000, RMSNorm ε 1e-6 (source: Sec. 3.2, p. 3, Sec. 4.1, p. 5).
- Gradient checkpointing per loop iteration; mixed precision with truncated backprop gave correct PyTorch gradients only under compilation (source: App. A.2, p. 24).
- Model, code and data recipe: https://github.com/seal-rg/recurrent-pretraining, not inspected (source: Abstract, p. 1).

## Limitations / open questions

- A proof of concept: one medium-scale run on an untested data mix, learning rate never cooled
  down, less data than modern open models (Sec. 5.1, p. 7, Sec. 10, p. 14).
- Latent reasoning costs oversight compared with readable chains (App. A, p. 22).
- Open: post-training such as compressing the recurrence, RL, or internalising CoT into it
  (Sec. 9, p. 13).
- Inconsistencies: MT-Bench "standard: 5.63" in Sec. 6.1 is Table 6's cache-8 row (32 loops is
  5.662); "all other general-purpose models" on coding doesn't hold for MBPP; GSM8k zero-shot
  without a system prompt (28.05/28.20) is below OLMo-7B-0724 (28.66/28.73); OpenBookQA is 38.8 in
  Table 1 and 38.2 in Table 5.
- The 180B twin runs far fewer FLOPs per token than the looped model, so C5 is at equal data and
  parameters, not equal compute (reader's observation).
- For a real-time policy (reader's): loops are serial, so per-decision latency grows with r; the
  loop count can be set per decision (budget or KL exit) and state warm-started from the previous
  step. Neither latency nor warm-starting across observations is measured here.

## Related

- related [[hao2025continuous]]: the same aim by finetuning a fixed-depth model on CoT data to take its last hidden state as input; this pretrains for recurrence without CoT (Sec. 6.3, p. 11, Sec. 8, p. 13).
- related [[bulatov2022recurrent]]: truncated backpropagation through a recurrent transformer, there over segments (time), here over depth (reader's comparison).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
