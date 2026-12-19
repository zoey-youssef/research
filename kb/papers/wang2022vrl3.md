---
id: wang2022vrl3
title: "VRL3: A Data-Driven Framework for Visual Deep Reinforcement Learning"
authors: [Che Wang, Xufang Luo, Keith Ross, Dongsheng Li]
year: 2022
venue: NeurIPS 2022
url: https://arxiv.org/abs/2202.10324
arxiv: 2202.10324
doi:
pdf_sha256: 4adf8f3bfb5ade70371f5c31b882fcc7c01a4e157a2342155bb2192271117624
tags: [visual-rl, imagenet-pretraining, offline-to-online, demonstrations, drqv2, fine-tuning]
area: representation-learning
area2: offline-in-context-rl
status: read
read: 2026-12-19
---

# VRL3: A Data-Driven Framework for Visual Deep Reinforcement Learning

## TL;DR

Three stages for visual RL: ImageNet-pretrain a small conv encoder, run conservative offline RL on a
few demonstrations (fine-tuning it), then off-policy online RL with a capped Q target. On visual
Adroit it needs about 1/7.8 of RRL's frames to reach 90% success; on DMControl the gain is small.

## Problem

Sample-efficient visual RL mostly used one data source at a time: ImageNet features (usually not
combined with offline RL), demonstrations for behaviour cloning or contrastive pretraining, or
online data only. Sparse-reward hand manipulation from realistic images stayed hard, and switching
from offline to online RL destabilises Q values (Sec. 1, p. 2, Sec. 2, pp. 3–4).

## Method

### Setup

- Visual control: camera frames (plus hand sensor values in Adroit) to continuous actions; 4 Adroit
  tasks (door, hammer, pen, relocate, sparse reward) and 24 DMControl tasks (Sec. 3, p. 4, Sec. 4,
  p. 5).
- Data: ImageNet-1k (stage 1); 25K offline transitions per task, expert human demonstrations for
  Adroit and trained DrQv2 agents for DMControl (stage 2); online frames (stage 3)
  (Sec. 3, p. 4, App. A.2, p. 20).

### Architecture and sizes

- Encoder: 5 convolutional layers with batch norm, 32 channels in the first, 84×84 input, 0.40M
  parameters, feature dimension 50. Policy (3.0M) and twin Q networks (6.0M): MLPs with 2 hidden
  layers of 1024, plus target Q networks (App. A.2, p. 20, App. B.2, p. 34).
- Convolutional channel expansion (CCE): for m stacked frames the first ImageNet layer's weights
  are repeated m times and scaled by 1/m, giving 3m input channels (Sec. 5.1, p. 7).

### Objective

- Stage 1: ImageNet classification, images shrunk to 84×84 (Sec. 3, p. 4).
- Stage 2: DrQv2's n-step twin-Q loss plus the CQL conservative term, updating Q and encoder; the
  policy maximises min Q and its gradient does not reach the encoder (Sec. 3, pp. 4–5).
- Stage 3: the same without the conservative term, the buffer keeping the offline data (Sec. 3,
  p. 5).
- Safe Q target (stages 2, 3): if the target y exceeds Qmax + 1 it becomes Qmax + (y − Qmax)^η;
  rewards are rescaled so the per-step maximum is 1 (Sec. 3, p. 5, App. A.2, p. 20).
- Random shift augmentation; encoder learning rate = scale × the other networks' (Sec. 3, pp. 4–5).

### Training and compute

- Adam 1e-4, batch 256, γ 0.99, n-step 3, action repeat 2, target smoothing 0.01, replay 1e6;
  30,000 conservative updates in stage 2; exploration std fixed at 0.01 on Adroit (Table 2, p. 20).
- Encoder learning-rate scale 0.01 for relocate, 1 otherwise; safe-Q threshold 200, factor 0.5
  (Table 2, p. 20).
- One V100 runs about 68 frames/s on door and 47 on relocate; Tesla P40, P100 and V100 used
  (App. B.3-B.4, p. 35). Adroit curves are 4M frames; VRL3's averages use 10 seeds (Fig. 2, p. 6).

### Design choices

- ImageNet pretraining (C9, C10) with CCE rather than per-frame encoding (C5).
- Conservative offline RL rather than behaviour cloning or contrastive learning (C6, C11), and
  dropping the conservative term online with a safe Q target (C7).
- A slower encoder learning rate (C8); a shallow encoder rather than a ResNet34 (C3, C14).

## Assumptions

- A1: Actions are continuous and bounded (Adroit, DMControl), with an off-policy DrQv2-style
  actor-critic and replay buffer (App. A.5, p. 27, Sec. 3, p. 4).
- A2: Some offline data with rewards exists for the target task: 25K transitions of expert
  demonstrations or of a trained agent (App. A.2, p. 20).
- A3: The task's visuals are realistic enough for ImageNet features to help; the authors say it is
  unclear whether stage 1 helps under a larger domain gap (Sec. 6, p. 10).
- A4: Rewards can be rescaled to a known per-step maximum, which gives a bound on Q (Sec. 3, p. 5).
- A5: Random shift augmentation is applied in stages 2 and 3 (Sec. 3, p. 4).
- A6: Adroit results are on 4 sparse-reward hand-manipulation tasks in simulation, with hand sensor
  values given alongside the images (Sec. 3, p. 4, Sec. 6, p. 10).
- A7: The encoder is the small 5-layer conv net on 84×84 input (Sec. 3, p. 4, Sec. 5.1, p. 7).

## Claims

- C1: On visual Adroit, VRL3 reaches 90% success with fewer frames than RRL by factors of 6.4
  (door), 8.9 (hammer), 3.7 (pen; a lower bound, as RRL never reached 90%) and 12.2 (relocate, 900K
  against 11,000K), 7.8 on average, and 24.4 on relocate with a 64-channel encoder (450K) [A1, A2,
  A3, A4, A5, A6] (Table 3, p. 33, Sec. 4, p. 6).
- C2: VRL3 reaches 90% success in less wall-clock time than RRL on all four tasks (ratios 0.19,
  0.14, 0.33, 0.09 for door, hammer, pen, relocate) though it is 1.13–1.22× slower per 4M frames
  [A1, A2, A3, A4, A5, A6, A7] (Table 5, p. 35).
- C3: VRL3's encoder has 0.40M parameters against RRL's 21.28M, and the whole agent 9.4M against
  25.28M (0.37×) [A7] (Table 4, p. 34).
- C4: Over 24 DMControl tasks VRL3 is best early, but DrQv2 with demonstrations and the authors'
  contrastive-stage-2 variant reach the same performance at 1M frames; all three beat DrQv2, whose
  numbers come from its authors, and no new state of the art is claimed
  [A1, A2, A4, A5, A7] (Sec. 4, p. 6, Fig. 2c, p. 6).
- C5: CCE adapts a single-image encoder to stacked frames with no extra computation; CCE, a random
  first layer and three per-image encoding variants perform about the same on Adroit, and the
  per-image variants are about 4× slower per update [A1, A2, A3, A4, A5, A6, A7] (Sec. 5.1, p. 7,
  App. A.9, p. 31).
- C6: Averaged over Adroit, behaviour cloning alone in stage 2 does no better than disabling stage
  2, and both fall well short of conservative offline RL [A1, A2, A3, A4, A5, A6, A7]
  (Sec. 5.2, p. 7, Fig. 3a, p. 8).
- C7: Naive RL in stage 2 or no safe Q target leads to overestimation and a performance drop in
  stage 3, and keeping the conservative term online leads to underestimation and is worse still;
  per task, without safe Q the other three tasks learn but relocate fails
  [A1, A2, A4, A5, A6, A7] (Sec. 5.2, p. 7, Fig. 11, p. 24).
- C8: A frozen ImageNet encoder still gives useful features, but fine-tuning it with a reduced
  learning rate does better; on relocate scales 0.1 and 0.01 are best and the frozen encoder or
  scale 1 much worse [A1, A2, A3, A4, A5, A6, A7] (Sec. 5.2, p. 8, Fig. 12, p. 25).
- C9: On the Adroit average, stage 1 improves sample efficiency (all stages beat stages 2+3) and
  stage 2 cannot be replaced by the others (all stages and stages 2+3 beat stages 1+3)
  [A1, A2, A3, A4, A5, A6, A7] (Sec. 5.3, p. 8, Fig. 4a, p. 8).
- C10: With the encoder trained in one stage only, online training beats ImageNet pretraining,
  which beats offline training on the limited data; training it in more stages always helped
  [A1, A2, A3, A4, A5, A6, A7] (Sec. 5.3, pp. 8–9, Fig. 4b, p. 8).
- C11: Offline RL in stage 2 helps more than contrastive representation learning there; adding
  contrastive learning to VRL3 changes nothing [A1, A2, A3, A4, A5, A6, A7] (Sec. 4, p. 6,
  Sec. 5.3, p. 9, Fig. 2a, p. 6).
- C12: Stage 1 pretraining helps the harder tasks (relocate, hammer) and matters little on door;
  on pen, stages 1+3 are not better than stage 3 alone [A1, A2, A3, A4, A5, A6, A7]
  (Sec. 5.4, p. 9, Fig. 13, p. 25).
- C13: Of 16 components and hyperparameters studied, 9 matter; 6 of those are robust and 3
  sensitive (learning rate, action noise std, encoder learning-rate scale), and random shift
  augmentation is critical [A1, A2, A3, A4, A6, A7] (Sec. 5.4, p. 9, Fig. 6, p. 18).
- C14: Deeper and wider ResNet encoders also learn relocate; 64 channels in the small net is better
  still, ResNet18 is weaker at default settings, and deeper encoders are more sensitive to the
  encoder learning rate [A1, A2, A3, A4, A5, A6] (App. A.7, p. 29).
- C15: Three contrastive ImageNet pretraining variants (60 epochs) also beat no stage 1 on
  relocate, slightly behind classification [A1, A2, A3, A4, A5, A6, A7] (App. A.10, p. 32).
- C16: Whether batch-norm layers run in train or eval mode, or get gradients, during fine-tuning
  makes little difference on Adroit [A1, A2, A3, A4, A5, A6, A7] (App. A.4, p. 26).
- C17: VRL3 at 4M frames and RRL at 12M end at similar success; the advantage is mainly sample
  efficiency [A1, A2, A3, A4, A5, A6] (App. A.6, p. 28, Fig. 17, p. 28).

## Implementation notes

- Pretanh penalty: weight 0.001, threshold 5, on DMControl; not needed on Adroit
  (source: App. A.5, p. 27).
- DMControl uses a fixed action std of 0.1 (source: App. A.2, p. 20).
- Per-step reward divisors for Adroit: hammer 100, door 20, pen 50, relocate 30
  (source: App. A.2, p. 20).
- Batch-norm layers are in eval mode without further gradient updates by default
  (source: App. A.4, p. 26).
- Code is linked from the project page https://sites.google.com/nyu.edu/vrl3 (source: footnote 2,
  p. 3; the code was not read).

## Limitations / open questions

- Simulation only; model-based methods untried (Sec. 6, p. 10).
- Internal inconsistency: the main text derives Qmax = 100 (γ 0.99, maximum reward 1), the default
  threshold is 200 (Sec. 3, p. 5, Table 2, p. 20).
- Internal inconsistency: App. A.1.2 says VRL3 uses no BC loss, yet App. A.1 also lists
  default BC settings (5000 stage-2 updates, initial stage-3 weight 0.001) (App. A.1, p. 17,
  App. A.1.3-A.1.4, p. 19).
- Internal inconsistency: Table 2 sets relocate's encoder scale to 0.01 and Fig. 12 finds 0.1 about
  as good or better; Fig. 7's caption says RRL needs more than 12M frames on relocate, Table 3
  gives 11,000K (Table 2, p. 20, Fig. 7, p. 21, Table 3, p. 33).
- Reader's note: RRL's numbers are the RRL authors' logs on a ResNet34 on-policy learner, so C1
  compares whole systems; the paper words the 7.8 average as "780% better"; the paper's own stronger
  baselines, built on VRL3, narrow the gap on all tasks but relocate (Fig. 7, p. 21).

## Related

- uses [[kumar2020conservative]]: the conservative Q loss in stage 2.
- uses [[kostrikov2021augmentation]]: random shift augmentation, through its successor DrQv2.
- related [[kumar2022finetuning]]: another account of fine-tuning distorting pretrained features;
  here the remedy is a small encoder learning rate.
- related [[schwarzer2021pretraining]]: also finds reduced learning rates beat both freezing and
  naive fine-tuning of a pretrained encoder in RL ([[schwarzer2021pretraining#C8]]).
- related [[parisi2022pvr]]: frozen pretrained encoders for control, imitation only.
- related [[hansen2023pretraining]]: studies frozen and fine-tuned pretrained encoders on Adroit
  and DMControl with augmentation.
- related [[xiao2022masked]]: self-supervised pretraining on images with a frozen ViT, no
  demonstrations.
- related [[hester2018demonstrations]]: demonstrations to pretrain and seed off-policy online RL,
  in discrete-action Atari.
- related [[stooke2021decoupling]]: pretrains the encoder on environment data by contrastive
  learning and freezes it, the route C11 finds weaker than offline RL.
- related [[kumar2022prefer]]: asks when offline RL beats behaviour cloning; here it does as a
  stage before online RL (C6).
- related (our setting, untested): the pieces that could carry over to our PPO are a slower
  learning rate on a pretrained encoder and the frame-stack weight copy (CCE, or its grayscale
  analogue). The rest rests on continuous actions, an off-policy learner and realistic visuals,
  none of which our game setting has.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
