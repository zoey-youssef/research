---
id: liu2025deliberation
title: Deliberation in Latent Space via Differentiable Cache Augmentation
authors: [Luyang Liu, Jonas Pfeiffer, Jiaxing Wu, Jun Xie, Arthur Szlam]
year: 2025
venue: ICML 2025 conference paper (read as arXiv v1)
url: https://arxiv.org/abs/2412.17747
arxiv: 2412.17747
doi:
pdf_sha256: 4b3451a1fea580d0030158d99d701c2ecf629e90503fe82379647a5511e4c80c
tags: [latent-reasoning, kv-cache, coprocessor, soft-tokens, asynchronous, frozen-model, language-model, test-time-compute]
area: memory
area2:
status: read
read: 2026-12-05
---

# Deliberation in Latent Space via Differentiable Cache Augmentation

## TL;DR

A coprocessor reads a frozen Gemma-2 2B's KV cache and appends latent embeddings, trained end to end
on next-token loss over pretraining text. With 64 latents GSM8K rises 21.38% to 31.43% and MMLU 52.0%
to 56.7%, with no task finetuning. Asynchronous use is argued for, not measured.

## Problem

"Think more" methods emit discrete intermediate tokens just before answering: slow, and hard to train
end to end (Sec. 1, p. 1). The paper wants extra computation that is differentiable, leaves the base
model unchanged, and could run apart from the decoding loop (Sec. 1, pp. 1-2).

## Method

- A coprocessor with the LLM's architecture, initialised from its weights, takes the frozen LLM's KV
  cache for input x plus N_L trainable soft tokens, and outputs N_L latent embeddings z in one
  forward pass, not sequentially. z is appended to the LLM's cache and decoding continues as normal
  (Eq. 1, Sec. 2.2, Fig. 1, pp. 2-3).
- Training: only the coprocessor and soft tokens are updated, maximising the frozen LLM's
  log p(y | x, z) (Eq. 2). At 128 random positions per 2048-token sequence it generates latents and
  predicts the next N_A = 16 tokens, teacher forced; one extended input with a custom attention mask
  trains all positions in one pass (Sec. 2.3, Fig. 2, Sec. 3, pp. 3-5).
- 100,000 steps, batch 1024, on the 2-trillion-token Gemma-2 pretraining mix; no task-specific
  training in the main results (Sec. 3, p. 5).
- Benchmarks call the coprocessor once, at the end of the prompt (Sec. 3.2, p. 6).
There is no recurrence: latents are not fed back to produce further latents, and no CoT traces or
curriculum are used.

## Assumptions

- A1: the base model is the frozen pretrained Gemma-2 2B, and the coprocessor has the same
  architecture with its own weights (Sec. 2.2, Sec. 3, p. 3, p. 5)
- A2: a very large training corpus and budget: the Gemma-2 pretraining mix, 100,000 steps at batch
  1024 and length 2048 (Sec. 3, p. 5)
- A3: language tasks scored with zero- or few-shot prompting, the coprocessor called once at the end
  of the prompt (Table 2, Sec. 3.2, pp. 6-7)
- A4: perplexity is measured on a proprietary validation set, augmenting at each token position
  (Sec. 3.1, pp. 5-6)

## Claims

- C1: augmentation lowers perplexity at every reported offset, more with more latents: next token
  -1.53/-2.48/-3.28/-3.94% for N_L = 8/16/32/64 [A1, A2, A4] (Table 1, p. 6)
- C2: the gain reaches past the 16 tokens trained on but decays: with 64 latents -3.94% at offset 1,
  -1.88% at 16 and -1.20% at 32 [A1, A2, A4] (Table 1, Fig. 3, pp. 5-6)
- C3: GSM8K 8-shot: 21.38% baseline; 22.67, 23.12, 24.72, 26.76 and 31.43% with 4, 8, 16, 32 and 64
  latents. MMLU 5-shot: 52.00 to 56.70% at 64; MATH 4-shot: 16.50 to 18.56%
  [A1, A2, A3] (Table 2, p. 7)
- C4: with 64 latents all 17 benchmarks improve on the baseline, some barely (SIQA +0.20, BBH +0.41);
  gains are not monotone for all, and small N_L sometimes loses (5 of 17 below baseline at 4 latents)
  [A1, A2, A3] (Table 2, p. 7)
- C5: against pause tokens trained the same way (32 embeddings): next-token perplexity 10.60 vs 11.63
  (baseline 10.96) and GSM8K 26.76% vs 22.37% (baseline 21.38%) [A1, A2, A3, A4] (Table 3, pp. 7-8)
- C6: on GSM8K 8-shot, 16 and 32 latents (24.72%, 26.76%) beat zero-shot "think step by step"
  prompting (23.20%) [A1, A2, A3] (Table 4, p. 8)
- C7: how the coprocessor is trained matters (GSM8K, 32 latents): full finetuning 26.76%, from
  scratch 25.78%, LoRA rank 128 24.03%, rank 64 23.35% [A1, A2, A3] (Table 5, p. 9)
- C8: giving the coprocessor only the frozen model's last-layer activations instead of the KV cache
  is worse: GSM8K 23.20% vs 26.76% (32 latents), perplexity 10.81 [A1, A2, A3, A4] (p. 10)
- C9: the number of tokens predicted ahead in training trades offsets: longer lookahead helps later
  tokens and often hurts earlier ones; GSM8K with 16 latents is 24.03, 24.11, 24.72 and 23.73% for
  N_A = 4, 8, 16, 32 [A1, A2, A3] (Sec. 3.4, Table 6, p. 10)
- C10: GSM8K accuracy rises and validation perplexity falls with more coprocessor training steps,
  20k to 100k (32 latents) [A1, A2, A3, A4] (Fig. 5, App. A.1, p. 17)
- C11: after rank-128 LoRA finetuning on GSM8K and MATH training data, adapting the coprocessor keeps
  improving (about 27% to 36% GSM8K over 5000 steps, read from the plot) while adapting the base LLM
  peaks near 26% and falls to about 16% [A1, A2, A3] (Fig. 6, App. A.2, pp. 17-18)

## Implementation notes

- N_A = 16, 128 augmentation positions per sequence, length 2048, batch 1024, 100k steps
  (source: Sec. 3, p. 5)
- Latent groups and their ahead tokens attend only to original tokens before their insertion point
  and within their own group (source: Sec. 2.3, Fig. 2, pp. 4-5)
- Optimiser, learning rate and soft-token initialisation are not given (source: assumption that the
  paper omits them; none found)
- A separate model appears to be trained per N_L (source: Fig. 3, p. 5; the count is inferred from
  its separate training curves)

## Limitations / open questions

- No latency, FLOPs or memory measurement, and no experiment where the coprocessor actually runs
  asynchronously or where the decoder proceeds with stale latents; asynchrony is offered as a
  possibility (Sec. 2.2, Sec. 5, p. 3, p. 12; reader's observation on what is missing).
- Larger models, several coprocessors and other architectures are future work (Sec. 5, p. 12).
- Inconsistency: Sec. 3.3.3 says from-scratch training improves all downstream tasks, but Table 7 has
  entries at or below baseline (e.g. HumanEval +0.00 at 64 latents) (p. 8, p. 18).
- Inconsistency: the KV-cache perplexity with 32 latents is 10.60 in Table 3 but 10.69 in the
  last-layer comparison; 10.69 matches Table 1's 16-latent reduction (p. 6, p. 8, p. 10).
- Open question (reader's): the cost per call is a forward pass of a second 2B model over N_L tokens
  with the whole cache as context; is that better than a base model twice the size?
- Open question (reader's): for a real-time game policy, this is the relevant design: a fast frozen
  actor plus a slower deliberator whose latents arrive late. C2's decay with offset suggests, but
  does not show, how stale a thought can be before it stops helping.

## Related

- related [[mu2023learning]]: gist tokens, learned soft tokens in the KV cache, there to compress
- related [[chevalier2023adapting]]: vectors produced by a model and attended to by a decoder
- related [[zhang2024beacon]]: a trained plug-in that adds cache entries to a frozen LLM
- related [[cheng2024compressed]]: also latent thought, but autoregressive and trained to imitate CoT
- related [[hao2025continuous]]: Coconut, continuous thought states
- related [[zelikman2024quiet]]: Quiet-STaR, a short sampled text thought after every token, learned by REINFORCE

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
