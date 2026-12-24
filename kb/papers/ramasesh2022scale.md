---
id: ramasesh2022scale
title: "Effect of model and pretraining scale on catastrophic forgetting in neural networks"
authors: [Vinay Ramasesh, Aitor Lewkowycz, Ethan Dyer]
year: 2022
venue: ICLR 2022
url: https://openreview.net/forum?id=GhVS8_yPeEa
arxiv:
doi:
pdf_sha256: a4d3f2219c0cefe390452e72b3fca68eb4c3932da4534b7cdc816e1169b70c84
tags: [forgetting, continual-learning, model-size, pretraining, fine-tuning, scaling-laws]
area: training-tuning
area2: cross-domain-transfer
status: read
read: 2026-12-23
---

# Effect of model and pretraining scale on catastrophic forgetting in neural networks

## TL;DR

In supervised sequential fine-tuning, pretrained ResNets and ViTs forget the earlier task less the
larger they are and the more they were pretrained; from scratch, size doesn't help. They still lose
much of the pretraining task. No reinforcement learning is tested.

## Problem

Networks trained on tasks in sequence lose performance on earlier ones. How this depends on model
and pretraining scale was not known (Sec. 1, p. 2, Abstract, p. 1).

## Method

### Setup

- Task A then task B, mostly split CIFAR-10 (5 + 5 classes); also 10 and 50 class splits of CIFAR-100,
  a single-head CIFAR-100 input-distribution shift, two-task splits of Pets, Flowers, SVHN, Birds, Cars
  and Clipart, and IMDb then Wikipedia for language models (Sec. 2, p. 2, App. B.1, p. 15, App. B.4,
  p. 22).
- Forgetting frontier: task A and task B test accuracy over task-B steps and several learning rates.
  The scaling plots use the best average of the two errors (Sec. 3.1, p. 3, Fig. 1).

### Architecture and sizes

- ViT-xS, -S, -B (5.7M, 19.6M, 86.7M parameters); ResNet26, 50, 101, 152, 200 (14.0M to 62.6M) with
  group normalisation and weight standardisation; decoder-only Transformers of 57M to 8.6B (Sec. 2,
  p. 3, Table 2, p. 14, App. B.1, p. 15).

### Objective

- Supervised classification (next-token prediction for language), one output head per task in the
  split settings, no replay, regulariser or other mitigation (Sec. 2, pp. 2-3, App. A.1.2, p. 13).

### Training and compute

- Pretraining: supervised on ImageNet21k (about 14M images) for 90 epochs, Adam, batch 4096 (Sec. 2,
  p. 3, App. A.1.1, p. 13); SimCLR ResNets on ImageNet1k in one appendix experiment (App. B.2, p. 16).
- Fine-tuning: SGD with momentum 0.9, gradient clipping at 1, batch 512, a few hundred steps per task
  (500 for split CIFAR-10); from-scratch ResNets 15,000 steps per task (App. A.2, pp. 14-15).

### Design choices

- Frontiers over several learning rates rather than one setting, for a fair comparison (Sec. 3.1,
  p. 3); the power law also shows at one fixed rate and step (C2).
- Pretrained ResNets are fine-tuned for fewer steps to match the from-scratch task A accuracy, to
  separate forgetting from better accuracy (Sec. 3.3, pp. 4-6).

## Assumptions

- A1: Supervised learning on a sequence of distinct tasks with no replay or other mitigation (Sec. 2,
  pp. 2-3).
- A2: The model is pretrained on a large, diverse dataset before the task sequence (Sec. 2, p. 3,
  Sec. 3.3, p. 6).
- A3: Each later task is trained briefly (hundreds of SGD steps for the pretrained vision models)
  (App. A.2, pp. 14-15).
- A4: Performance is the best over task-B learning rates and stopping steps, chosen on test accuracy
  (reader's inference, Sec. 3.1, p. 3, Fig. 1).
- A5: In the split settings each task has its own output head, so task identity is given (Sec. 2,
  pp. 2-3, App. A.1.2, p. 13).

## Claims

- C1: On two-task split CIFAR-10 with ImageNet21k pretraining, forgetting falls with model size: the
  5.7M ViT-xS loses about 6.5% task A accuracy while learning task B, the 86.7M ViT-B under 0.5%. For
  comparison the authors cite their earlier ResNet18 results without pretraining: close to 40% with no
  mitigation, 5% with a replay buffer, 20% with EWC [A1, A2, A3, A5] (Sec. 3.1, p. 3).
- C2: The best average error falls as a power of parameter count, exponent -1.14 for ResNets and -0.98
  for ViTs on split CIFAR-10, also at one fixed learning rate and step (-1.29 and -0.86) [A1, A2, A3,
  A4, A5] (Fig. 1, p. 3, App. C.4, p. 28, p. 31).
- C3: Larger pretrained models also do better on the 10-task and 50-class CIFAR-100 splits, the
  single-head distribution shift and six other two-task datasets, including ones unlike the
  pretraining data, at varying exponents (-0.31 to -1.53 on the six); pretrained ViT-B learns 10 tasks
  losing 1.8% on average and 2.9% at most per task. The distribution shift is the single-head case (no
  task identity); the splits give each task a head. On the datasets beyond CIFAR the authors say the
  behaviour is less clean, especially for smaller ResNets [A1, A2, A3, A4] (Sec. 3.1, p. 4, Fig. 2,
  p. 5, Fig. 3, p. 6, p. 22).
- C4: With task A accuracy matched, ResNets trained from scratch forget significantly more than
  pretrained ones, and their frontier and best average error don't improve with size (exponent -0.04
  against -1.14). For ResNet200 where task B reaches about 0.9, task A keeps about 0.70 from scratch;
  pretrained it keeps about 0.95 (read from the plot). The from-scratch models also train far longer,
  15,000 steps per task against a few hundred, so the comparison is not only of pretraining [A1, A4,
  A5] (Sec. 3.3, p. 6, Fig. 6, p. 7, App. A.2, p. 15, App. C.1, Fig. 19, p. 25).
- C5: Longer pretraining and more pretraining data improve the frontier. For a ViT-S, where task B is at
  about 0.97, task A goes from about 0.96 after 50k pretraining steps to about 0.98 after 250k (read
  from the plot); pretrained on 1/16 of ImageNet21k it loses only about 3% on split CIFAR-10 [A1, A2,
  A3, A5] (Sec. 3.4, p. 7, Fig. 7, Fig. 8, p. 8).
- C6: Training task A for about ten times the steps needed to saturate doesn't increase forgetting
  (ViT-B, ResNet101, 100 to 5,000 steps) [A1, A2, A3, A5] (Sec. 3.4, p. 8, Fig. 8).
- C7: SimCLR pretraining on ImageNet1k also gives resistance that grows with ResNet size [A1, A3, A5]
  (App. B.2, p. 16, Fig. 12).
- C8: In sequential language modelling, best joint token accuracy improves with size, but far more
  slowly (best average error ∝ N^-0.04) [A1, A2, A4] (App. B.1, pp. 15-16, Fig. 11).
- C9: Fine-tuning still loses much of the pretraining task: ImageNet21k top-1 after CIFAR-10 falls from
  0.3787 to 0.1233 for ResNet26 and 0.4459 to 0.2080 for ResNet200, and after SVHN to 0.0001 and
  0.0027; ViT-B goes from 0.4765 to 0.4300 and 0.3022. Drops are much larger after SVHN [A1, A2, A3]
  (App. B.5, Table 7, p. 24).
- C10: Cross-class representation overlap (trace overlap) is far lower in pretrained than from-scratch
  ResNets (0.466 against 0.907 for ResNet101) and falls with size in pretrained models only (from the
  smallest to the largest, pretrained ResNets about 0.61 to 0.45, ViTs 0.44 to 0.33, read from the
  plot); the authors suggest it partly explains the resistance [A2] (Sec. 3.5, pp. 8-9, Eq. 1, Fig. 9).

## Implementation notes

- "Best average error" is read here as the smallest mean of the task A and task B errors over the
  logged learning rates and steps (source: assumption).
- Trace overlap S_AB uses penultimate-layer features of one batch per class, after task A (source:
  Eq. 1, p. 8, Fig. 9, p. 9).

## Limitations / open questions

- No reinforcement learning: the introduction only mentions that forgetting occurs in RL for games
  (p. 1). Nothing here says a larger policy network forgets less under PPO (reader's observation).
- The smallest model is 5.7M parameters, and task A is measured only across a task switch with a new
  output head, except for the distribution-shift and language settings (reader's observation).
- The authors call the representation-overlap account partial, and leave the cause of the power law
  open (Sec. 3.5, p. 9, Sec. 4, p. 9).
- The exponent table lists Clipart as -0.38/-0.62 and Cars as -0.40/-0.47 (ViT/ResNet, p. 4); the
  plots give those pairs the other way round (p. 5).
- The fixed-rate plot's title says learning rate 0.001, the text 0.0001 (p. 28, p. 31).
- The appendix's per-figure settings use figure numbers that don't match the figures (p. 15).

## Related

- related [[wolczyk2024forgetting]]: forgetting in fine-tuned RL policies and the methods against it;
  its NetHack model is large and pretrained and still forgets without them.
- related [[schwarzer2021pretraining]]: naive fine-tuning damages pretrained representations in RL.
- related [[dohare2024plasticity]]: the other failure over long training, losing the ability to learn.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
