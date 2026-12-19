---
id: yuan2022pretrained
title: Pre-Trained Image Encoder for Generalizable Visual Reinforcement Learning
authors: [Zhecheng Yuan, Zhengrong Xue, Bo Yuan, Xueqian Wang, Yi Wu, Yang Gao, Huazhe Xu]
year: 2022
venue: NeurIPS 2022
url: https://arxiv.org/abs/2212.08860
arxiv: 2212.08860
doi:
pdf_sha256: eb1bb1a59a927d924e1fcb68092cad9313e8f7359afd85d68a104b04149f651f
tags: [visual-rl, imagenet-pretraining, frozen-encoder, zero-shot-generalization, batch-norm, drqv2]
area: generalization
area2: representation-learning
status: read
read: 2026-12-19
---

# Pre-Trained Image Encoder for Generalizable Visual Reinforcement Learning

## TL;DR

PIE-G trains DrQ-v2 on a frozen ImageNet ResNet's second-layer features, with batch-norm statistics
left updating. It generalises zero-shot to new colours, backgrounds, textures and weather better
than augmentation methods, on average 55% above the best of them with hard video backgrounds.

## Problem

Visual RL agents overfit the look of their training environment; augmentation only perturbs
observations of that environment, which gives too little diversity for large visual gaps. The paper
asks whether features pretrained on real-world images serve instead (Sec. 1, pp. 1–2).

## Method

### Setup

- Train on one environment, evaluate zero-shot on variants with the same dynamics and structure but
  different observations (a Block MDP) (Sec. 3, p. 3).
- Benchmarks: DMControl Generalization Benchmark (colour jitter, video easy, video hard), DeepMind
  manipulation (colours, shapes), Drawer World (textures), CARLA (weather)
  (Sec. 5.1, p. 5, App. A, p. 17).
- Input: 84×84 frames, 3 stacked, no proprioception (Sec. 4.2, p. 4, Table 8, p. 17).

### Architecture and sizes

- A torchvision ResNet18 pretrained on ImageNet, frozen; each frame is encoded separately, the
  layer-2 feature maps are flattened and passed through one more fully connected layer
  (Sec. 4.1, p. 4, Sec. 5.1, p. 5).
- Batch-norm running mean and standard deviation keep updating during policy training, and at
  evaluation statistics come from the observations seen (Sec. 4.1, p. 4, Sec. 5.4, p. 9).

### Objective

- DrQ-v2: two Q functions with n-step targets and a deterministic actor maximising their minimum;
  no gradient reaches the encoder (Eq. 1, Eq. 2, Sec. 4.2, p. 4).
- For generalisation, an SVEA-style extra critic term on augmented observations
  (Eq. 3, App. B, p. 17).

### Training and compute

- 500k interaction steps (250k on Drawer World), Adam, lr 1e-4 (5e-5 Drawer World), γ 0.99,
  random-shift padding 4; 100 evaluation episodes (50 on CARLA) (Table 8, p. 17, Sec. 5.1, p. 5).
- Augmentation: random overlay on DMControl, random convolution on Drawer World, none on the
  manipulation tasks (App. B, pp. 17–18).
- One GTX 3090 and an EPYC 7H12 CPU (App. B, p. 17).

### Design choices

- Layer-2 features rather than the last layer (C8); batch norm kept updating (C9); frozen rather
  than fine-tuned (C10); ResNet18 for speed, as ResNet34/50 are no better (C12).

## Assumptions

- A1: Test environments share dynamics and structure with training and differ only in observations
  (Sec. 3, p. 3).
- A2: Continuous control with the off-policy DrQ-v2 learner (Sec. 4.2, p. 4).
- A3: The encoder is a frozen ImageNet-pretrained ResNet read at its second layer
  (Sec. 4.1, p. 4).
- A4: Batch-norm statistics keep adapting to the observations, test ones included
  (Sec. 4.1, p. 4, Sec. 5.4, p. 9).
- A5: Actor and critic inputs get strong augmentation during training, on the benchmarks where the
  paper applies it (App. B, pp. 17–18).
- A6: The environments are simulated, rendered scenes (Sec. 6, p. 10).
- A7: Small image inputs: 84×84 frames, encoded one at a time (Sec. 4.1, p. 4, Table 8, p. 17).

## Claims

- C1: With hard video backgrounds, PIE-G beats the best of DrQ, DrQ-v2, SVEA and TLDA on all 6
  DMControl tasks, by 2.0% to 127% and 55% on average
  [A1, A2, A3, A4, A5, A6, A7] (Table 2, p. 6, Sec. 5.2, p. 6).
- C2: Over the video easy and hard settings PIE-G is better or comparable in 9 of 12 cases; in
  video easy it is well behind the best on cartpole swingup (587 vs SVEA's 782) and cheetah run
  (287 vs TLDA's 366) [A1, A2, A3, A4, A5, A6, A7] (Table 2, p. 6).
- C3: With jittered colours the paper reports PIE-G better or comparable in "9 of 10" settings; its
  table has 9 rows (5 DMControl tasks; 4 manipulation rows, one the unmodified training setting),
  with cartpole swingup clearly behind (749 vs SVEA's 837) [A1, A2, A3, A4, A5, A6, A7] (Table 1,
  p. 5).
- C4: In CARLA under four unseen weathers SVEA and TLDA collapse (mostly near zero return) while
  PIE-G keeps a return of roughly 140–215 [A1, A2, A3, A4, A5, A6, A7] (Fig. 3, p. 7).
- C5: On Drawer World's unseen textures PIE-G is better or comparable than SAC, DrQ-v2 and SVEA,
  24% higher on average [A1, A2, A3, A4, A5, A6, A7] (Table 3, p. 7, Sec. 5.2, p. 7).
- C6: With the Jaco arm's or the brick's shape deformed, PIE-G keeps far more return than DrQ-v2,
  SVEA and TLDA [A1, A2, A3, A4, A6, A7] (Fig. 5, p. 8).
- C7: In training PIE-G is better or comparable to DrQ-v2 in sample efficiency and final return on
  7 of 8 DMControl and manipulation tasks (worse on cheetah run), and above the same encoder frozen
  at random weights [A2, A3, A4, A6, A7] (Sec. 5.3, p. 8, Fig. 6, p. 8).
- C8: Layer-2 features generalise and learn best; layer 1 is close, layer 3 is close on the two
  walker tasks but behind on cheetah run (294 vs 369), and layer 4 is much worse [A1, A2, A3, A4,
  A5, A6, A7] (Table 4, p. 9, Fig. 8, p. 10).
- C9: Keeping batch-norm statistics updating improves generalisation return in the hardest
  settings over using the ImageNet training statistics, and both beat SVEA
  [A1, A2, A3, A5, A6, A7] (Sec. 5.4, p. 9, Fig. 9, p. 9).
- C10: Fine-tuning the pretrained encoder instead of freezing it lowers both sample efficiency and
  generalisation [A1, A2, A3, A4, A5, A6, A7] (Table 6, p. 10, Fig. 11, p. 19, App. C.4, p. 19).
- C11: CLIP weights do about as well as ImageNet ones; Ego4D-pretrained ones do worse, which the
  authors put down to the first-person view while calling them comparable to prior methods (walker
  stand's 647 is below SVEA's 834 in Table 2; see Limitations); MoCo-v2 weights are comparable
  [A1, A2, A3, A4, A5, A6, A7] (Table 2, p. 6, Table 5, p. 9, Table 7, p. 10).
- C12: ResNet18, 34 and 50 give comparable sample efficiency and generalisation
  [A1, A2, A3, A4, A5, A6, A7] (App. C.3, p. 18, Table 10, p. 18, Fig. 12, p. 19).
- C13: RRL, a pretrained-ResNet method reimplemented on DrQ-v2, barely generalises on DMC-GB
  (e.g. walker walk 46 vs 600) [A1, A2, A5, A6, A7] (Table 9, p. 18, App. C.1, p. 18).
- C14: The difference between feature maps of the same state on two backgrounds has 50.9% lower
  mean intensity with PIE-G than with SVEA [A1, A3, A4, A6, A7] (Sec. 5.2, p. 7, Fig. 2, p. 6).

## Implementation notes

- The layer-2 features go through an additional fully connected layer before actor and critic
  (source: Sec. 5.1, p. 5); its width is not stated (source: Sec. 5.1, p. 5).
- Drawer World rewards are scaled by 0.01 to stop Q divergence, with action repeat 4
  (source: App. B, p. 18).
- Pretrained weights come from torchvision, the MoCo, CLIP and R3M repositories
  (source: App. B, p. 17); the Ego4D model is therefore presumably R3M (source: assumption).
- Code: https://anonymous.4open.science/r/PIE-G-EF75/ (source: App. B, p. 17; not read).

## Limitations / open questions

- Simulated environments only (Sec. 6, p. 10).
- Internal inconsistency: Table 4's walker stand row gives 964±7 for layer 2, which is Table 1's
  ball-in-cup catch figure; walker stand is 960±15 there (Table 4, p. 9, Table 1, p. 5).
- Internal inconsistency: PIE-G's video-hard cheetah run is 154±17 in Table 2 and 150±19 in
  Table 6, and Table 9's walker stand is 856±51 against Table 2's 852±56 (Table 2, p. 6,
  Table 6, p. 10, Table 9, p. 18).
- Internal inconsistency: the text and Table 1's caption say 9 of 10 colour-jitter settings, but
  Table 1 has 9 rows (Sec. 5.2, p. 5, Table 1, p. 5).
- Internal inconsistency: Table 5 gives SVEA walker stand as 441±15, Table 2 as 834±46 for the
  same video-hard task; the other three SVEA cells match, and 441±15 is also Table 5's Ego4D
  walker walk cell, so it looks like a copy error. C11's "comparable to SVEA" is weaker than
  Table 5 alone makes it look (Table 2, p. 6, Table 5, p. 9).
- Reader's note: the paper does not say whether the RRL reimplementation of C13 was trained with
  random overlay (App. C.1, p. 18).
- Reader's note: batch-norm adaptation at test time uses test observations, which the
  augmentation baselines don't get; C9 shows PIE-G without it above SVEA on three tasks only.
- Open question: which matters on the hardest setting, the ImageNet features or the adaptation
  of the statistics? A scratch encoder with updating batch norm is not tested.

## Related

- contradicts [[hansen2023pretraining]]: it finds frozen pretrained encoders fragile to colour and
  video shifts, behind augmented learning from scratch ([[hansen2023pretraining#C4]]); PIE-G's
  frozen encoder beats augmented baselines there. PIE-G differs in reading layer 2 with adapting
  batch norm, and hansen2023pretraining tested PVR, MVP and R3M. The same holds for training
  performance: it has augmented learning from scratch clearly ahead of frozen encoders under
  DrQ-v2 on DMControl ([[hansen2023pretraining#C3]]), against C7's frozen encoder better than or
  comparable to DrQ-v2 on 7 of 8 tasks.
- uses [[hansen2021stabilizing]]: SVEA's augmented critic term, and SVEA as the main baseline.
- uses [[kostrikov2021augmentation]]: random shift, through DrQ-v2.
- related [[parisi2022pvr]]: also finds early layers of pretrained networks matter for control.
- related [[xiao2022masked]]: frozen image-pretrained encoder for control, without a test of
  visual shift beyond distractor objects.
- related [[wang2022vrl3]]: the opposite choice on fine-tuning, where a slow encoder learning rate
  helps training ([[wang2022vrl3#C8]]); there generalisation is not tested.
- related [[cobbe2020procedural]]: the zero-shot generalisation problem in discrete-action games.
- related (our setting, untested): a frozen early-layer encoder with adapting statistics is a
  cheap thing to try for look changes between versions of a game. The evidence is continuous
  control with rendered 3D-like scenes and colour frames; game sprites, grey frames and PPO are
  outside it.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
