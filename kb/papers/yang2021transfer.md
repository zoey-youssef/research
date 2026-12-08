---
id: yang2021transfer
title: "Tensor Programs V: Tuning Large Neural Networks via Zero-Shot Hyperparameter Transfer"
authors: [Greg Yang, Edward J. Hu, Igor Babuschkin, Szymon Sidor, Xiaodong Liu, David Farhi, Nick Ryder, Jakub Pachocki, Weizhu Chen, Jianfeng Gao]
year: 2021
venue: NeurIPS 2021
url: https://arxiv.org/abs/2203.03466
arxiv: 2203.03466
doi:
pdf_sha256: 62d1d70dac7d66038505fa7eaa371c45e9c7d2242e62a5a240e43e8fab39134e
tags: [hyperparameter-transfer, mup, parametrization, scaling, transformer, resnet, hyperparameters]
area: distillation-compression
area2: representation-learning
status: read
read: 2026-12-08
---

# Tensor Programs V: Tuning Large Neural Networks via Zero-Shot Hyperparameter Transfer

<!-- Read arXiv v2 (28 Mar 2022), all 48 PDF pages, appendices included (pp. 19-21 are the contents
lists, pp. 14-18 references). The venue is NeurIPS 2021; the arXiv version may differ from it. -->

## TL;DR

Under the Maximal Update Parametrization (µP), good optimiser, init and multiplier settings stay
near-optimal as width grows, so they can be tuned on a small proxy and copied (µTransfer). Shown on
Transformers and ResNets in supervised and language-model training, never on RL.

## Problem

Tuning large networks is too expensive, and in the standard parametrization (SP, framework
defaults) the optimal hyperparameters move with width, so values found on a small model do not
carry over (Sec. 1, p. 1, Sec. 3, p. 4).

## Method

### Setup

- Procedure: put the target model in µP, tune a narrower and/or shallower proxy, copy the
  hyperparameters (Alg. 1, p. 2).
- A "parametrization" is a rule for how initialisation, learning rate and multipliers change when
  widths change, not a value at any one width (App. A, p. 22).
- Tuning objective is training loss; the WMT search selects on validation loss, and the CIFAR-10 and
  ImageNet ResNets on validation accuracy (App. A, p. 22, App. F.2, p. 31, App. G.1.1, p. 34,
  App. G.1.2, p. 37).

### Architecture and sizes

- µP rules, width taken from fan_in or fan_out: init variance 1/fan_in for input and hidden
  weights and 1/fan_in² for output weights; Adam learning rate 1 for input weights and biases and
  1/fan_in for hidden and output weights; SGD fan_out for input, 1 for hidden, 1/fan_in for output
  (Table 3, p. 5). Table 8 is an equivalent form that allows tied input/output weights (p. 23).
- Transformers also use 1/d instead of 1/√d attention scaling (Sec. 4, p. 6).
- Constants at a base width n0 make µP equal SP there (Eq. 4, p. 5).
- Proxies: IWSLT 4M for a 40M target; WMT 15M for 211M; BERT-prototype 13M (10 layers) for
  BERT-base 110M and BERT-large 350M; GPT-3 width-256 40M for 6.7B (32 blocks, width 4096)
  (Sec. 7, pp. 8-10, App. F, pp. 31-32).

### Objective

- The usual task loss of each model; µP changes scaling, not the loss (Sec. 4, p. 5).
- Zero-shot transfer is defined by the optimal hyperparameters under a metric converging as width
  goes to infinity (App. A, p. 22).

### Training and compute

- Sweeps: 2-layer, 4-head pre-layernorm Transformer on Wikitext-2, 10k steps, width 256, batch 20,
  sequence 256 unless swept, 5 seeds (Fig. 4, p. 6, Sec. 6.1, p. 8).
- BERT: 256 random samples on the proxy at 10^5 steps; the target trains 10^6 (Sec. 7.3, p. 10).
- GPT-3: 467 proxy runs, 350 at 4B tokens (286 without divergence) and 117 at 16B (80), against
  300B target tokens (App. F.4, p. 33).
- All experiments on V100 GPUs (Sec. 7, p. 8).

### Design choices

- Reparametrize every transferable hyperparameter, not just the learning rate (Sec. 2, p. 4; C2).
- Zero-initialise output layers and attention query projections (App. D.2, p. 27; C14).
- Replace non-essential squashing activations with ReLU (App. D.3, pp. 27-28; C14).
- Keep d_k large (e.g. 32) in a narrow proxy (App. D.4, p. 28; C14).
- Check the implementation by "coordinate checking": activation sizes over a few steps must not
  grow or vanish with width (App. D.1, p. 27).

## Assumptions

- A1: The model is in µP, all its width-dependent hyperparameters reparametrized together (and 1/d
  attention in Transformers) (Sec. 2, p. 4, Sec. 4, p. 6).
- A2: Regularisation is not the bottleneck for test performance; transfer is argued for training
  loss (Sec. 1, p. 2, App. A, p. 22).
- A3: Scale dimensions other than width are at or above minimums and within the tested range: for
  language-model Transformers e.g. width 256, depth 4, batch 32, sequence 128, 5000 steps
  (Sec. 6.1, p. 8).
- A4: Proxy and target share data, task and architecture family, differing only in scale
  (reader's inference, footnote 3, p. 2).
- A5: Training data is a fixed supervised or self-supervised distribution; no experiment has a
  non-stationary or policy-dependent one (reader's inference, Sec. 7, p. 8).
- A6: The optimiser is SGD or Adam-like with negligible Adam ε (App. B.3, p. 26).

## Claims

- C1: In SP the optimal learning rate shifts with width, by about an order of magnitude for a
  2-hidden-layer MLP from width 256 to 8192 on CIFAR-10 with SGD (20 epochs), and the smallest
  model's optimum does very badly or diverges on the largest; in µP it is more stable
  [A1, A4, A5, A6] (Fig. 3, p. 4, Sec. 4, p. 5).
- C2: Reparametrizing only the learning rate is not enough: wide SP models still underperform µP
  ones even with the learning rate tuned [A1, A4, A5, A6] (Fig. 1, p. 1, Sec. 2, p. 4).
- C3: Optimiser settings (learning rate, momentum, Adam beta, schedule), per-layer init variance and
  parameter multipliers transfer; regularisation (dropout, weight decay) does not
  [A1, A2, A4] (Table 1, Table 2, pp. 2-3, App. E.1, p. 29).
- C4: Transfer across width is theoretically justified; transfer across depth, batch size, sequence
  length and training time is validated only empirically, and only on Transformers
  [A1, A3] (Table 1, p. 2, App. E.1, p. 29).
- C5: For language modelling on Transformers, learning rate, output multiplier, init std and schedule
  generally transfer across the swept scales once the minimums of A3 are met; the optimum can shift
  slightly, usually with little effect on loss (widths 128-4096 and depths 2-32 swept, 5 seeds)
  [A1, A2, A3, A4, A5] (Fig. 4, p. 6, Sec. 6.1, p. 8, Fig. 19, p. 39).
- C6: Exceptions: the best init std does not transfer well across depth, and depth transfer works
  only for pre-layernorm Transformers; fixing init std and tuning the rest worked in practice
  [A1, A3, A5] (Sec. 6.1, p. 8, App. G.2.2, p. 37).
- C7: IWSLT14 De-En at equal total compute (1x), validation BLEU at the 25th/50th/75th/100th
  percentile of 25 whole searches: tuning the 40M target with 5 samples 33.62/35.00/35.35/35.45;
  µTransfer from 0.25x width with 64 samples 35.27/35.33/35.45/35.53; naive (SP) transfer diverged;
  fairseq default 35.40 [A1, A2, A4, A5] (Table 4, p. 9).
- C8: On IWSLT, µTransfer's median BLEU against compute dominates direct tuning at every budget
  tried; for the same number of samples, tuning the target is slightly better, a gap that seems to
  vanish with more samples [A1, A2, A4, A5] (Fig. 6, p. 9).
- C9: WMT14 En-De (211M, proxy 15M), best/median/worst of 3 searches: µTransfer 64 samples
  26.42/26.34/25.94; tuning the target with 3 samples best 25.69, other two diverged; naive transfer
  diverged; fairseq default 26.40 [A1, A2, A4, A5] (Table 5, p. 10).
- C10: BERT, one 13M proxy tuned for both sizes at about the cost of one BERT-large pretraining:
  test loss 1.970 vs 1.995 (base) and 1.683 vs 1.731 (large) against Megatron defaults; MNLI
  matched/mismatched 84.3/84.8 vs 84.2/84.2 and 87.0/86.5 vs 86.3/86.2; QQP 90.8 vs 90.6 and 91.4
  vs 90.9; naive transfer diverged. Total speedup over direct tuning 40x and 220x
  [A1, A2, A4, A5] (Sec. 7.3, pp. 9-10, Table 6, p. 10).
- C11: GPT-3 6.7B tuned on a 40M proxy at 7% of pretraining cost: validation loss 1.98 against 2.03
  for the authors' rerun; of the 6 LAMBADA and HellaSwag rows it beats the published 6.7B on 5 (not
  LAMBADA few-shot, 74.7 vs 79.1) [A1, A2, A4, A5]
  (Sec. 7.4, p. 10, Table 7, p. 11, App. F.4, p. 33).
- C12: In the GPT-3 proxy search, learning rate and initialisation scale mattered most (chosen 0.006
  and 2.5); other hyperparameters seemed negligible and stayed at 1, except the embedding multiplier,
  set to 10. Results at 4B and 16B tokens agreed [A1, A4, A5] (Fig. 14, p. 33, App. F.4, p. 33).
- C13: In practice tuning only the global learning rate and init plus the input, output and attention
  multipliers (not every per-layer value) gives good results [A1] (App. D.7, p. 28).
- C14: Proxy and target optima match more closely with zero-initialised output and query layers;
  squashing activations (tanh, softmax) reduce transfer quality (shown for tanh MLPs on CIFAR-10);
  a small d_k makes the attention multiplier's landscape noisy (IWSLT); and non-Gaussian init can
  make wider models worse than narrower ones [A1] (App. D.2, App. D.3, App. D.4, App. D.5, pp. 27-28,
  Fig. 9, Fig. 10).
- C15: For a given hyperparameter setting, wider µP models do at least as well as narrower ones
  throughout training (output layer zero-initialised), unlike SP; a 4-layer GPT-3 Transformer from
  width 256 to 32768 held this except briefly around 10^8 tokens (1 seed)
  [A1, A5] (Fig. 7, Fig. 8, Sec. 8, p. 11).
- C16: ResNet on CIFAR-10 (SGD, 10 epochs, 15 seeds): SP and µP each grid-searched learning rate and
  output multiplier at 0.5x width (best rate 0.707 in SP, 0.5 in µP; multiplier 4 in both), and at 8x
  width µP reaches 95.29% against 94.86% for SP [A1, A2, A4, A5]
  (App. G.1.1, p. 34, Table 12, p. 37).
- C17: Wide ResNet on ImageNet (50 epochs, 64 random samples): the search at 0.125x width picked the
  same four values for SP and µP (learning rate 32.768, output multiplier 0.625, weight decay
  0.000015, momentum 0.4375); copied to 1x they give 77.16% top-1 in µP against 76.75% in SP
  [A1, A2, A4, A5] (Table 13, App. G.1.2, p. 37).
- C18: A large model's training instability can be reproduced on a small µP model by transferring
  its hyperparameters back down; a 6B model's blow-up was reproduced at 100M and fixed by retuning
  the small one [A1] (App. I, pp. 41-42, Fig. 21).
- C19: Transformers of varying width on Wikitext-2 trained with Adam: in SP the widths do not share
  an optimal learning rate and wider is not always better; in µP the optimum is stable and training
  loss improves monotonically with width [A1, A4, A5, A6]
  (Fig. 1, p. 1, Sec. 3, pp. 4-5, Sec. 4, p. 6).
- C20: The authors say the µTransfer-tuned GPT-3 6.7B is comparable to the published GPT-3 13B,
  twice its size, across their evaluation tasks (the comparison also differs in attention type and
  precision, see Limitations) [A1, A2, A4, A5] (Sec. 7.4, p. 10, Table 11, p. 36).

## Implementation notes

- The `mup` PyTorch package sets base shapes and rescales init and per-tensor learning rates; it
  implements Table 8, and currently users must recreate the base model shape at each new depth,
  since the parameter count changes with depth (source: App. H, pp. 38-41).
- Attention logits with a base head size: α_attn √(d_head,0) / d_head × qᵀk
  (source: App. B.1, p. 24).
- Gradient clipping is compatible with a width-independent clip value; momentum and weight decay
  don't scale with width; AdamW works for weight decay, µP Adam with weight decay does not
  (source: App. B.3, pp. 25-26).
- Search spaces used: IWSLT and WMT sweep learning rate, α_output and α_attn on powers of 2; GPT-3
  samples learning rate from 10^U(-4,-1) and multipliers log-uniformly
  (source: App. F, pp. 31-32).

## Limitations / open questions

- µTransfer may be insufficient where regularisation matters, such as finetuning on small data
  (Sec. 1, p. 2); the BERT finetuning settings were hand-picked, not transferred (App. F.3, p. 32).
- Initialisation does not transfer well across depth, and depth transfer fails for post-layernorm
  Transformers (Sec. 11, p. 13). Smaller models' optima still shift slightly (Sec. 11, p. 13).
- Reuse across a model family may not hold for different data or tasks (footnote 3, p. 2).
- Why a proxy small enough to be cheap yet large enough to share the optimum exists is unexplained
  (Sec. 9, p. 12).
- The GPT-3 comparison is confounded: the µP model trained in FP32 with a linear decay and relative
  attention, the rerun in FP16 with the original cosine schedule and, by mistake, absolute
  attention (Sec. 7.4, p. 10, Fig. 15, p. 34). The µP model also trails mid-training (Fig. 15).
- App. F.4 lists two differences between the rerun and the published 6.7B settings on p. 32 and
  calls the decay "the only difference" on p. 33.
- IWSLT and WMT medians under µTransfer (35.33, 26.34) are below the fairseq defaults (35.40,
  26.40) (Table 4, Table 5, pp. 9-10).
- Open question: nothing is tested on RL, on policy distillation, on student-teacher losses or on
  convolutional policies smaller than the minimum widths; whether µTransfer holds for 60 Hz game
  students is untested.

## Related

- related [[henderson2018matters]]: there a large PPO policy collapses under settings used for a
  (64, 64) one; here that mismatch is what a parametrization is meant to remove (not tested on RL).
- uses [[vaswani2017attention]]: the large WMT14 Transformer is the 211M target of C9.
- related [[radosavovic2020designing]]: reports learning rate and weight decay trends stable across
  flop regimes for convolutional networks under its own recipe, without µP.
- related [[dollar2021scaling]]: how to grow width, depth and resolution; here how to carry
  hyperparameters while growing.
- related [[andrychowicz2021matters]]: sweeps width and learning rate for MuJoCo on-policy agents in
  standard parametrization.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
