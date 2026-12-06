---
id: cheng2024compressed
title: "Compressed Chain of Thought: Efficient Reasoning through Dense Representations"
authors: [Jeffrey Cheng, Benjamin Van Durme]
year: 2024
venue: arXiv preprint
url: https://arxiv.org/abs/2412.13171
arxiv: 2412.13171
doi:
pdf_sha256: b84a6de508493107eb1dfd044c5556146b61378aae074c914882e17eb95a98ce
tags: [latent-reasoning, continuous-thought, contemplation-tokens, hidden-state-feedback, chain-of-thought, lora, language-model, test-time-compute]
area: memory
area2:
status: read
read: 2026-12-05
---

# Compressed Chain of Thought: Efficient Reasoning through Dense Representations

## TL;DR

CCoT generates a short chain of continuous "contemplation tokens" by feeding a middle-layer hidden
state back as the next input, trained to imitate a subset of CoT hidden states. LLaMA2-7B-chat on
GSM8K: 8.9% direct, 15.1%/17.9% at 20x/10x compression, 31.5% full CoT.

## Problem

CoT improves reasoning but generating it is slow. Filler and pause tokens add parallel computation
but carry no content and are decoded in parallel (Sec. 1-2, pp. 1-2). CCoT aims at tokens that are
contentful (derived from text reasoning), continuous, autoregressive and variable in number
(Table 1, p. 3).

## Method

Base LM theta; two LoRA-finetuned modules, CCoT (phi, rank 128) and DECODE (psi, rank 64)
(Sec. 4, Sec. 4.4, pp. 4-6). Layer l = 15 of LLaMA2-7B-chat is the feedback layer.
- **Targets.** Run theta on query + gold reasoning chain (m tokens). A linear scorer on layer T = 3
  picks k = ceil(r m) positions; their hidden states are the gold contemplation tokens, r in (0, 1)
  the compression ratio (Sec. 4.1, pp. 4-5).
- **Training CCoT.** Teacher forced: the input for token i is the gold layer-l state of token i-1
  (the first is the last query token's). Loss is MSE scaled by the target's variance, trained layer
  by layer, updating only layer i's parameters while training it (Sec. 4.1, p. 5). No gradient
  through the model's own generated chain is described.
- **Training DECODE.** CCoT now generates z_1..z_k autoregressively; psi is trained with answer
  cross-entropy. Also unfreezing phi's layers after l helps; unfreezing all of phi hurt (Sec. 4.2,
  pp. 5-6).
- **Stopping.** A binary classifier END on each generated token's final-layer state decides whether
  to go on, capped at h = 200r tokens (Sec. 4.2, p. 6).
- **Inference** (Alg. 2, Fig. 2, p. 5): like CoT, but the layer-l state of the last position is
  appended as the next input; the LM head is not applied and nothing is sampled until the answer.

Baselines: r = 0 (answer only), r = 1 (explicit CoT), and PAUSE (k learned pause tokens, no chain)
(Sec. 5.1, p. 6).

## Assumptions

- A1: gold reasoning chains in text exist for the training problems (GSM8K's own, calculator
  annotations removed) (Sec. 5.1, p. 6)
- A2: the task is GSM8K, scored by exact match with no in-context examples (Sec. 5.1-5.2, p. 6)
- A3: the base model is LLaMA2-7B-chat, adapted with LoRA (Sec. 4.4, p. 6)
- A4: the compression ratio r is fixed at training time for each CCoT model (Sec. 5.1, p. 6)
- A5: decode time is measured as wall-clock per query on one Nvidia A100 (Sec. 5.2, pp. 6-7)
- A6: Goyal et al.'s idealisations (Assumptions B.1-B.4): tasks are M depth-K compositions of a binary
  operator followed by an aggregation; a hidden state carries only (u_i, i); attention can select any
  two indices for the operator, or apply the aggregation; attention has at least 2T log T parameters,
  T >> N, so its capacity does not depend on input length (Sec. 6.2, App. B, p. 8, p. 10)

## Claims

- C1: GSM8K exact match rises from 0.089 with no contemplation tokens to 0.151 at r = 0.05 and 0.179
  at r = 0.10; explicit CoT (r = 1) reaches 0.315 [A1, A2, A3, A4] (Table 2, p. 7)
- C2: average decode time per query is 0.33 s (no tokens), 0.49 s (r = 0.05), 0.78 s (r = 0.10) and
  8.10 s (explicit CoT) [A2, A3, A4, A5] (Table 2, p. 7)
- C3: pause tokens at the same ratios only nominally help (0.092 at 20x, 0.099 at 10x, 0.35-0.37 s);
  the authors hypothesize GSM8K needs sequential more than parallel computation
  [A1, A2, A3, A4] (Table 2, Sec. 5.2, p. 7)
- C4: the feedback layer matters: at r = 0.05, accuracy is 0.087 with layer 3, 0.151 with layer 15
  and 0.092 with layer 31, against 0.089 with no tokens; the authors report l near L/2 is best
  [A1, A2, A3, A4] (Table 3, Sec. 6.1, p. 7, p. 10)
- C5: accuracy stops improving beyond about r = 0.2; the authors suspect accumulated approximation
  error from feeding approximated states back (no numbers given; the reported compressed runs are
  r = 0.05 and 0.10 only) [A1, A2, A3] (Sec. 5.1, Table 2, Sec. 6.1, pp. 6-7)
- C6: the learned scorer for choosing target states performs about the same as taking k evenly
  spaced tokens (no numbers given) [A1, A2, A3] (Sec. 6.1, p. 7)
- C7: an adapter decoding from gold (not generated) state subsets loses nothing against the full
  chain even at small r (no numbers given), so the gap lies in generating the states
  [A1, A2, A3] (Sec. 3.3, Sec. 6.1, p. 4, p. 7)
- C8: under idealised assumptions on what attention can compute (adopted from Goyal et al.), a
  2-layer Transformer decoding contemplation tokens autoregressively can represent depth-K function
  classes (K > 2, MK <= T) with MK - M tokens [A6] (Thm. 6.2, Thm. B.5, App. B, p. 8, pp. 10-11)

## Implementation notes

- LoRA ranks 128 (CCoT) and 64 (DECODE); T = 3, l = 15; h = 200r, said to truncate under 3% of
  chains (source: Sec. 4.2, Sec. 4.4, p. 6)
- The scorer checkpoint comes from the Dodo context-compression work (source: Sec. 4.1, p. 4)
- Learning rates, epochs, batch sizes and the END classifier's training are not given (source:
  assumption that the paper omits them; none found in Sec. 4 or the appendices)
- Even spacing can stand in for the scorer in a reimplementation (source: Sec. 6.1, p. 7)

## Limitations / open questions

- The abstract and conclusion say the gains can be adjusted on demand through the number of
  contemplation tokens, but r is a training-time choice (Sec. 5.1, p. 6) and no experiment varies
  the token budget of one trained model at test time (reader's observation).
- The plateau beyond r = 0.2 (C5) rests on no reported run: only r = 0.05 and 0.10 are trained
  besides the 0 and 1 baselines (Sec. 5.1, Table 2, pp. 6-7; reader's observation).
- Thm. 6.2 is stated as "if and only if", but Thm. B.5 and its proof show only that autoregressive
  decoding suffices (C8), not that it is necessary (p. 8, pp. 10-11; reader's observation).
- No code, error bars or seeds are reported (reader's observation).
- The grounding in text should allow decoding the chain for inspection, stated as future potential
  only (Sec. 2, p. 2).
- Open question (reader's): would training CCoT on its own generated states (scheduled sampling or
  truncated backprop through the chain) move the plateau of C5?
- Open question (reader's): for a real-time policy, the cost per thought token is a full forward
  pass, as for a sampled token; the saving is only in needing 10-20 times fewer of them.

## Related

- related [[deng2023implicit]]: distils CoT states too, but into one vector per layer in a single
  pass rather than an autoregressive chain
- related [[chevalier2023adapting]]: compresses known context into vectors; CCoT generates vectors
  for reasoning not yet written
- related [[yu2024distilling]]: output-only distillation, which got nothing on GSM8K
- related [[hao2025continuous]]: Coconut, continuous thoughts trained by a staged curriculum
- related [[goyal2024pause]]: pause tokens, learned filler tokens that give extra parallel computation before the answer

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
