---
id: liu2024mobilellm
title: "MobileLLM: Optimizing Sub-billion Parameter Language Models for On-Device Use Cases"
authors: [Zechun Liu, Changsheng Zhao, Forrest Iandola, Chen Lai, Yuandong Tian, Igor Fedorov, Yunyang Xiong, Ernie Chang, Yangyang Shi, Raghuraman Krishnamoorthi, Liangzhen Lai, Vikas Chandra]
year: 2024
venue: ICML 2024
url: https://arxiv.org/abs/2402.14905
arxiv: 2402.14905
doi:
pdf_sha256: 0c78318505ec21b8b9a822e3bbbea92226216ea32470d8e902a11deb0a0c8fab
tags: [small-language-model, on-device-llm, model-architecture, weight-sharing, grouped-query-attention, mobile-latency]
area: distillation-compression
area2: memory
status: read
read: 2026-12-08
---

# MobileLLM: Optimizing Sub-billion Parameter Language Models for On-Device Use Cases

## TL;DR

Argues that architecture matters for sub-billion LLMs: SwiGLU, deep and thin layers, tied
embeddings and grouped-query attention beat earlier 125M/350M models, and repeating each block twice
adds accuracy with no extra weights and about 2.6% more execution time on an iPhone 13.

## Problem

Phones limit an app to a small share of 6-12 GB DRAM and a limited battery, so on-device LLMs need
fewer than a billion parameters; prevailing scaling laws suggest architecture barely matters at a
given size (Sec. 1, Fig. 2, Sec. 2.2.2, pp. 1-3). The paper tests that for small models.

## Method

### Setup

- Decoder-only language models pre-trained from scratch; the training corpus and tokenizer are not
  named (Sec. 2.1, Sec. 3.1, p. 3, p. 5).
- Evaluation: zero-shot ARC-easy, ARC-challenge, BoolQ, PIQA, SIQA, HellaSwag, OBQA and WinoGrande
  (averaged); TriviaQA and RACE; MT-Bench and AlpacaEval after chat fine-tuning; a synthetic
  API-calling set (Sec. 2.1, Sec. 3.3, p. 3, p. 7).

### Architecture and sizes

- Layers / heads / key-value heads / embedding / feed-forward width / parameters: 125M 30/9/3/576/
  1536/124.6M; 350M 32/15/5/960/2560/345.3M; 600M 40/18/6/1152/3072/603.1M; 1B 54/20/5/1280/3584/
  1.0B; 1.5B 54/25/5/1600/4352/1.5B (Table 9, App. A, p. 13).
- SwiGLU feed-forward, shared input and output embeddings, grouped-query attention (Sec. 2.2,
  pp. 3-5).
- MobileLLM-LS runs each block twice in a row with the same weights (30 distinct layers, 60
  executed at 125M) (Sec. 2.3, Fig. 6, Table 7, p. 5, p. 8).

### Objective

- Next-token labels. A distillation loss from LLaMA-v2 7B (cross-entropy over the vocabulary) was
  tried and not adopted (Sec. 3.5, App. G, Eq. 1, p. 7, pp. 15-16).

### Training and compute

- Adam, weight decay 0.1, initial learning rate 2e-3 with cosine decay, 32 A100 GPUs, batch 32 per
  GPU; exploration 120k iterations on 0.25T tokens, final models 480k iterations on 1T tokens
  (Sec. 2.1, Sec. 3.1, p. 3, p. 5).
- API task: 5,000 training and 2,500 test conversations of 8 turns on average; 4 epochs, Adam,
  learning rate 2e-5 with linear decay, weight decay 0.01 (Sec. 3.3.2, p. 7).
- Chat fine-tuning data and settings: not stated (Sec. 3.3.1, p. 7).
- A 125M run to 120k iterations takes 29 h and a 350M run 42 h (Table 16, p. 17).

### Design choices

- SwiGLU instead of an FC-ReLU-FC feed-forward (C11).
- More depth at fixed size (C5, C6).
- Tie input and output embeddings, spend the saving on layers (C7).
- Head size 64 with 3-5 query heads per key-value head in the released models (Table 9); 16 query
  and 4 key-value heads were best in the shallow-base ablation (C8).
- Immediate block-wise repetition, twice, over other sharing orders and repeat counts (C9, C10).
- No distillation (C16).

## Assumptions

- A1: Models of about 125M to 350M parameters (up to 1.5B in the appendix); conclusions are not
  shown for larger ones (Sec. 2, App. A, p. 2, p. 13).
- A2: Quality is measured by the mean of the eight zero-shot common-sense tasks unless a claim names
  another benchmark (Sec. 2.1, p. 3).
- A3: Ablations use models trained for 120k iterations on 0.25T tokens with the paper's unnamed
  corpus (Sec. 2.1, App. B, p. 3, p. 14).
- A4: Baselines are public checkpoints trained by others on their own data and token budgets
  (reader's inference, Sec. 3.2, p. 5).
- A5: The binding constraint is weight storage and movement, with SRAM large enough to hold about
  one block, so repeating a block immediately costs little (Sec. 2.3, p. 5).
- A6: Phone latency is for the 125M models in fp16 through ExecuTorch with the MPS backend on one
  iPhone 13, iOS 17.2.1 (Sec. 3.6, p. 8).
- A7: Chat scores come from GPT-4 as judge (App. H, p. 18).
- A8: API calling is a synthetic, language-model-generated dataset, scored after fine-tuning on it
  (Sec. 3.3.2, App. H, p. 7, p. 18).
- A9: The head-count and repeat-count ablations use shallow bases, 8 layers of width 896 (125M) and
  15 layers of width 1280 (350M), not the 30- and 32-layer MobileLLM (App. D, App. E, p. 14).
- A10: The sharing-order ablation uses the same shallow bases: its baseline rows equal the
  repeat-count ablation's (reader's inference, Table 2, Table 14, p. 6, p. 16).
- A11: The 125M distillation comparison runs on the 12-layer SwiGLU model, whose results its
  label-only row equals; the 350M base is not identified (reader's inference, Table 10, Table 16, p.
  14, p. 17).

## Claims

- C1: MobileLLM-125M / 350M average 46.3 / 51.3 on the eight zero-shot tasks (1T tokens), 2.7 and 4.3
  points above the previous best in each class (RWKV-169M 43.6; RWKV-430M 47.0)
  [A1, A2, A4] (Table 3, Abstract, p. 1, p. 6).
- C2: Immediate block-wise layer sharing adds 0.7 / 0.8 points at 1T tokens: MobileLLM-LS-125M 47.0,
  LS-350M 52.1, with the same parameter counts (124.6M, 345.3M)
  [A1, A2] (Table 3, Abstract, p. 1, p. 6).
- C3: TriviaQA F1 (1/5/64-shot) and RACE accuracy (middle/high): MobileLLM-125M 13.9/14.3/12.5,
  39.7/28.9; 350M 22.0/23.9/24.2, 45.6/33.8; LS-125M 14.2/14.8/14.6, 40.7/29.6; LS-350M
  21.4/22.5/22.6, 47.3/33.7; the listed baselines of each size (OPT, Pythia, BLOOM, Cerebras,
  GPT-Neo) score lower [A1, A4] (Table 4, Sec. 3.2, p. 6).
- C4: At 600M, 1B and 1.5B, MobileLLM averages 54.3, 57.3 and 59.4 on the zero-shot tasks, each
  above every listed model of its size group, the 1.5B group running up to 3B (best others:
  MobiLlama-800M 50.7, Falcon-1B 56.3, Qwen1.5-1.8B 56.5) [A2, A4] (Table 8, App. A, p. 13).
- C5: Deeper and narrower beats shallower and wider at a fixed size: at about 125M (9 configurations,
  0.25T tokens) averages for 4/6/8/12/18/24/30/42/62 layers are 43.3/42.3/43.0/43.9/43.9/44.8/44.8/
  44.5/44.7; at about 350M (10 configurations) 5/10/12/15/19/24/28/32/46/66 layers give 47.1/48.6/
  49.1/48.7/48.8/49.4/48.9/49.8/49.6/49.5. The authors put the optimum near 30 layers
  [A1, A2, A3] (Table 11, App. C, pp. 14-15).
- C6: Depth helps TriviaQA and RACE more clearly: 4 vs 30 layers at 125M give 1-shot F1 2.0 vs 6.2
  and RACE-high 26.0 vs 27.9; 5 vs 32 layers at 350M 5.6 vs 12.6 and 29.0 vs 32.2
  [A1, A3] (Table 12, Fig. 4, p. 4, p. 15).
- C7: Tying embeddings in a 30-layer, width-512 model removes 16M of 135M parameters for a 0.2-point
  drop (44.8 to 44.6); going to 32 layers (125M) gives 45.0 with 10M fewer parameters than untied
  [A1, A2, A3] (Table 1, Sec. 2.2.3, p. 4).
- C8: Grouped-query attention, on shallow base models: 16 query heads are best of 8, 16, 32; going
  from 16 to 4 key-value heads gives 44.6 to 44.7 at 125M (138.1M to 128.5M) and 49.6 to 49.4 at
  350M (386.7M to 349.8M); separately, in the design-by-design ladder of C11, grouped-query
  attention with width raised to keep size adds 0.4 / 0.7 points [A1, A2, A3, A9] (Table 13, Fig. 5,
  Sec. 2.2.4, App. B, pp. 4-5, p. 14, p. 16).
- C9: Sharing order (125M / 350M): no sharing 44.6 / 49.6, immediate block repeat 45.0 / 50.2,
  repeat-all-over 45.2 / 50.7, reverse 44.8 / 50.1. Immediate repeat is chosen for cache locality,
  not accuracy [A2, A3, A5, A10] (Table 2, Sec. 2.3, pp. 5-6).
- C10: Repeating blocks 2/3/4 times gives 45.0/45.0/45.3 at 125M (baseline 44.6) and 50.2/49.4/50.4
  at 350M (baseline 49.6), so gains diminish after two [A2, A3, A9] (Table 14, App. E, p. 14, p.
  16).
- C11: Adding one design choice at a time (0.25T), 125M: 12-layer baseline 42.6, SwiGLU 43.9, deep-thin
  44.8, tied embeddings 44.6, GQA 45.0, layer sharing 46.1; 350M: 47.4, 48.7, 49.8, 49.2, 49.9, 51.0
  [A1, A2, A3] (Table 10, App. B, p. 14).
- C12: Chat, MT-Bench score / AlpacaEval win % against text-davinci-001:
  MobileLLM-125M 2.33 / 24.07, LS-125M 2.52 / 23.79 (OPT-125M 1.21 / 3.91); 350M 3.28 / 47.08, LS-350M
  3.16 / 48.20 (best other 200M-1B: BLOOM-560M 1.73 MT-Bench, Pythia-410M 13.87 win), above listed
  1-1.3B models (best 2.54, 38.84) [A4, A7] (Table 5, Sec. 3.3.1, p. 7).
- C13: API calling, exact match intent / structure and Rouge-1 / Rouge-L: MobileLLM-350M 65.3/48.8,
  46.8/44.6; LLaMA-v2 7B 62.8/50.9, 56.5/54.3; OPT-350M 56.1/38.6; Pythia-410M 62.2/44.7; BLOOM-560M
  64.7/37.9. So the 350M model is close to the 7B on exact match, not on Rouge
  [A8] (Table 6, Sec. 3.3.2, p. 7).
- C14: On an iPhone 13 (iOS 17.2.1, ExecuTorch with MPS, fp16; batch and sequence length not stated;
  execution time averaged over 50 iterations), load / initialisation / execution: MobileLLM-125M
  39.2 / 1361.7 / 15.6 ms; LS-125M 43.6 / 1388.2 / 16.0 ms; a 60-layer unshared model 68.6 / 3347.7 /
  29.0 ms. Layer sharing costs 2.2% load-plus-init and 2.6% execution, against 143% and 86% for real
  extra depth [A5, A6] (Table 7, Sec. 3.6, p. 8).
- C15: Per-token min-max post-training W8A8 quantisation costs under 0.5 points (0.25T models),
  bf16 to W8A8: 125M 45.0 to 44.8, LS-125M 46.1 to 45.8, 350M 49.9 to 49.9, LS-350M 51.0 to 50.6
  [A2, A3] (Table 15, Sec. 3.4, p. 7, p. 17).
- C16: Distillation from LLaMA-v2 7B doesn't help: label-only / label+KD average 43.9 / 43.8 at 125M
  (29 h / 93 h) and 49.1 / 48.8 at 350M (42 h / 109 h), 2.6-3.2× slower [A2, A3, A11] (Table 16,
  App. G, pp. 15-17).
- C17: The introduction says the 125M model decodes at 50 tokens/s against 3-6 tokens/s for LLaMA 7B
  in the MLC Chat iPhone app (runtime of the 125M figure, and phone, precision, batch and sequence
  length of both, not stated) [] (Sec. 1, p. 2).

## Implementation notes

- Head size is kept near 64 and query heads near 4× key-value heads (source: App. B, App. D, p. 14).
- Repeated blocks are counted once for parameters; "layers" in Table 3 means distinct weights (source: Table 3, p. 6).
- Quantisation is per token, min-max, for both weights and activations (source: App. F, p. 15).
- Embedding sharing saves most at small sizes: the two embeddings are over 20% of a 125M model with width 512 and vocabulary 32k, 3.7% of LLaMA-7B (source: Sec. 2.2.3, p. 3).
- Phone energy and memory figures in the introduction (0.1 J per token per billion parameters, a 10% DRAM budget) are taken from other work, not measured here (source: Sec. 1, p. 2).
- Code (source: footnote 6, p. 2): https://github.com/facebookresearch/MobileLLM, not read.

## Limitations / open questions

- The pre-training data and tokenizer aren't named, so baseline gaps mix architecture and data (Sec. 2.1, Sec. 3.1, p. 3, p. 5).
- Latency is measured only for the 125M size, on one phone and backend (MPS GPU, not the Neural Engine), with batch and token count unstated (Sec. 3.6, p. 8).
- Inconsistency: Fig. 3 shows 47.1 for the 125M layer-shared model trained on 1T tokens, Table 3 and Table 10 give 47.0 (p. 3, p. 6, p. 14).
- The paper claims no new attention computation or hardware method (Sec. 4, p. 9).
- The abstract's "close correctness to LLaMA-v2 7B" on API calling holds for exact match only; Rouge is about 10 points lower (Table 6, p. 7).
- Open question: no seeds or error bars; many ablation differences are 0.2-0.6 points.

## Related

- uses [[hinton2014distilling]]: the soft-label distillation loss tried and rejected in C16.
- related [[dehghani2019universal]]: also reuses one block's weights across depth, there with one block for the whole network.
- related [[dehghani2022misnomer]]: weight sharing lowers parameter counts without lowering compute ([[dehghani2022misnomer#C2]]), which C14 measures on a phone.
- related [[xu2025npus]]: LLM prefill on a phone NPU; this paper changes the model and measures on an iPhone GPU backend.
- related [[tan2019efficientnet]]: depth, width and resolution scaling trade-offs in CNNs ([[tan2019efficientnet#C1]]), a vision counterpart of C5.
- related [[sanh2019distilbert]]: a small language model made by distillation, the route C16 finds unhelpful here.
- related [[qin2024mobilenetv4]]: also adopts shared key-value heads (multi-query attention) for phones, in vision hybrids.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
