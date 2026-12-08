---
id: ryoo2021tokenlearner
title: "TokenLearner: What Can 8 Learned Tokens Do for Images and Videos?"
authors: [Michael S. Ryoo, AJ Piergiovanni, Anurag Arnab, Mostafa Dehghani, Anelia Angelova]
year: 2021
venue: NeurIPS 2021
url: https://arxiv.org/abs/2106.11297
arxiv: 2106.11297
doi:
pdf_sha256: 0fb0c26d6162837c9c9aae5e7f77a3119cb1bd97bbfa1ec4e188757a62031e38
tags: [vision-transformers, video-transformers, token-reduction, learned-tokenization, action-recognition, efficient-inference]
area: distillation-compression
area2: representation-learning
status: read
read: 2026-12-08
---

# TokenLearner: What Can 8 Learned Tokens Do for Images and Videos?

<!-- Read: arXiv v4 (2022-04-03), the 16-page full version that extends the NeurIPS 2021 paper,
adding the image experiments and ablations (Sec. 1, p. 2). The conference paper is "TokenLearner:
Adaptive Space-Time Tokenization for Videos" (its reference [16], p. 14). Numbers here are v4's. -->

## TL;DR

TokenLearner learns spatial attention maps that pool each frame into 8–16 tokens, so the layers
after it cost far less. Inserted mid-network it halves GFLOPs with accuracy kept at ViT-L and ViViT-L
scale; at ViT-B/16 the same depth loses about 1 point.

## Problem

Vision and video transformers process every uniformly split patch token at every layer, and
attention cost and memory grow quadratically with the token count: 1024 tokens for a 512×512
image, tens of thousands for video (Sec. 1, p. 1).

## Method

### Setup

- Input: an image or intermediate feature map, or per-frame slices X_t (H×W×C) of a video tensor;
  output: S tokens per frame, S·T for a video (Sec. 2.1, p. 2).
- Image data: ImageNet-1K and ReaL, pretrained on JFT-300M; video: Kinetics-400/600, Charades,
  AViD (Sec. 3.2, p. 4, Sec. 5.2, p. 8, Sec. 6.1.1, p. 9).

### Architecture and sizes

- Each token is z_i = ρ(X_t ⊙ γ(α_i(X_t))): a H×W×1 weight map α_i, broadcast over channels,
  multiplied in and spatially average-pooled; S such maps per frame (Eq. 1, Sec. 2.1, p. 2).
- α: first version, convolutional layers then a sigmoid; "version 1.1", an MLP of two dense layers
  with GELU (Sec. 2.1, p. 2). Image experiments: four 3×3 conv layers with GELU, S channels
  (Sec. 3.1, p. 3). Bottleneck video model: a single conv2d layer (Sec. 6.1, p. 9).
- TokenFuser (optional): a learned ST×ST linear mix over tokens, then per frame
  X^{j+1} = β(X^j) Y_t + X^j (a linear layer plus sigmoid) maps S tokens back to H×W
  (Eq. 2, Sec. 2.2, p. 3).
- Model (a): TokenLearner once, mid-network (e.g. after layer 6 of 12), later layers run on S
  tokens. Model (b): later layers are repeated TokenLearner–Transformer–TokenFuser blocks
  (Fig. 3, Sec. 3.1, pp. 3–4).
- ViT-S/B have 12 layers, ViT-L 24; inputs 224, 384 or 512 px (196, 576 or 1024 tokens); default
  S = 8 or 16 (Sec. 3.1, p. 3). Some variants add layers after the module ("24+11") (Table 2, p. 6).
- Video, ViViT: module inserted in ViViT-L as in ViT; 16×16×2 tubelets (Sec. 5.1, p. 8).
- Video, bottleneck: an X3D-M-sized (2+1)D CNN whose last block's temporal convolutions are
  replaced by TokenLearner, a vector transformer (one head per channel) and TokenFuser; input to
  the module 8×8×64, S = 8, d = 432 (Fig. 9, Sec. 6.1, p. 9, App. A, p. 13).

### Objective

- Supervised classification; the module is trained with the rest of the network by the ViT or
  ViViT recipe (App. B.1, App. B.2, p. 13). No auxiliary loss is described.
- Charades is multi-label (mAP); AViD uses label smoothing 0.2 (Sec. 6.1.1, p. 9, App. B.3, p. 13).

### Training and compute

- Images: pretrain on JFT-300M (300M images) at 224 px, fine-tune on ImageNet (1.1M images) at
  384 px (S, B) or 512 px (L), with ViT's hyperparameters (Sec. 3.2, Sec. 3.4, p. 4, App. B.1, p. 13).
- Kinetics: JFT-pretrained weights inflated as ViViT does, then 30 epochs, base learning rate 0.05,
  momentum optimiser, ViViT's settings (Sec. 5.2, p. 8).
- Bottleneck models: from scratch, 224×224×64 training and 256×256×64 testing, 100k iterations,
  cosine decay, batch 4 (Charades) or 8 (AViD) per TPU core; about 16 hours on 32 TPU v3, limited
  by the data pipeline (Sec. 6.1, p. 9, App. B.3, p. 13).

### Design choices

- Spatial attention rather than other ways of making tokens: ablation against a fixed grid, a dense
  layer and pooling plus MLP (Sec. 6.3.3, pp. 10–11; C18).
- Learned tokens rather than spatial pooling to reduce tokens (Table 6, p. 7; C9).
- Placement mid-network or later; very early placement loses accuracy (Fig. 4, p. 5; C2).
- TokenFuser rather than unpooling or a re-projection layer (Fig. 7, p. 6; C10).
- Vector transformer with TokenFuser in the bottleneck model (Table 14, p. 14; C19).

## Assumptions

- A1: Image and ViViT models are pretrained on JFT-300M (Sec. 3.2, p. 4, Sec. 5.2, p. 8).
- A2: The module is part of the network during pretraining and fine-tuning: it is learned, not
  applied to a finished model (Sec. 3.4, p. 4, Sec. 5.2, p. 8).
- A3: The task is classification of a whole image or clip (reader's inference, Sec. 3, p. 3, Sec. 6,
  p. 9).
- A4: The layers after the module are attention layers whose cost grows quadratically with the
  token count, so they dominate what is saved (Sec. 2.1.1, p. 2).
- A5: The bottleneck results use the X(2+1)D backbone with a vector transformer on 64 frames,
  trained from scratch (Sec. 6.1, p. 9, Table 10, p. 10).
- A6: What the task needs from a frame fits in a few spatially pooled tokens (reader's inference,
  Sec. 1, p. 2).

## Claims

- C1: With S tokens (e.g. 8 instead of 1024) the transformer layers after the module cost almost
  nothing next to those before it, so computation after the module barely grows when layers are
  added [A4] (Sec. 2.1.1, p. 2, Sec. 3.1, p. 3).
- C2: ImageNet 5-shot with JFT pretraining, model (a): placing the module at 0.5 or 0.75 of the depth
  matches or beats the base model at fewer GFLOPs; at position 0 (before any layer) accuracy collapses
  to roughly a third to a half of the base (bars read off the chart) [A1, A2, A3] (Fig. 4, p. 5).
- C3: ImageNet fine-tuning at 384 px, same depth, module mid-network: B/16 falls from 84.73 at 55.6
  GFLOPs to 83.65 at 28.7; S/32 from 77.87 at 3.4 to 76.13 at 1.9 [A1, A2, A3] (Table 1, p. 4).
- C4: With added layers after the module, accuracy beats the base at lower or similar GFLOPs: S/32
  (22 layers) 79.42 at 3.3 vs 77.87 at 3.4; B/32 (20) 82.74 at 11.5 vs 80.69 at 19.8; B/16 (21) 85.21
  at 47.1 and with 16 tokens 85.45 at 47.7 vs 84.73 at 55.6 [A1, A2, A3, A4] (Table 1, p. 4).
- C5: ImageNet at 512 px, ViT-L/16 (87.35, 363.1 GFLOPs): 16 tokens at layer 12 gives 87.68 at 178.1;
  with 11 more layers 87.47 at 186.8; 8 tokens at layer 18 (24+6) 88.11 at 274.2; L/14 with 16 at
  layer 18 (24+11) 88.37 at 361.6 [A1, A2, A3] (Table 2, p. 6).
- C6: Measured ImageNet throughput at 512 px is 1400 images/s for base ViT-L/16 against 2000 for
  L/16 with TokenLearner, less than the FLOP ratio because of bottlenecks such as data loading
  (hardware, batch size and TokenLearner variant not stated) [A1, A2] (Sec. 3.4.1, pp. 5–6).
- C7: ImageNet at 384 px, L/16 with 16 tokens after layer 2 / 3 / 6 gets 83.89 / 85.40 / 86.44 at
  20.91 / 28.66 / 51.92 GFLOPs; at layer 3 it beats ViT-B/16 (84.73, 55.63) at about half the compute
  [A1, A2, A3] (Table 4, p. 6).
- C8: TokenLearner L/10 and L/8 (24+11 layers, 460M parameters) reach 88.5 and 88.87 ImageNet, 90.75
  and 91.05 ReaL, against ViT-H/14 (654M) 88.55 / 90.72 and ViT-G/14 (1843M) 90.45 / 90.81 [A1, A2,
  A3] (Table 3, p. 6).
- C9: Learned tokens beat spatial pooling at similar compute (L/16, ImageNet): 16 tokens at layer 12
  87.68 at 184.6 GFLOPs vs 4×4 pooling at 12 83.93 at 184.4, 2×2 pooling at 12 and 18 86.41 at 187.2,
  at 9 and 18 85.63 at 144.3; base 87.35 at 363.1 [A1, A2, A3] (Table 6, p. 7).
- C10: On B/16, unpooling with the TokenLearner maps does worse than TokenFuser; a re-projection
  transformer layer does about as well but needs more FLOPs [A1, A2, A3] (Fig. 7, Sec. 3.5.3, p. 6).
- C11: Adding TokenFuser changes ImageNet top-1 by 0 to +0.7 points for 0.2 to 7.9 more GFLOPs across
  five ViT configurations (e.g. B/16 16 tokens at 6: 83.2 to 83.9, 28.7 to 29.1) [A1, A2, A3]
  (Table 5, p. 7).
- C12: Kinetics-400, same pretraining and settings as ViViT-L/16 (their run 83.4, 308M, 1446 GFLOPs
  per view): 16 tokens at layer 12 gives 83.5 at 766; 8 at layer 18 84.5 at 1105 (383M); L/14 with 16
  at 18 84.7 at 1621; L/10 85.4 at 4076 [A1, A2, A3] (Table 7, p. 8).
- C13: Kinetics-400 with 6 views instead of 12, the 16-at-12 and 8-at-18 L/16 models drop from 83.5
  to 82.1 and 84.5 to 83.2 [A1, A2, A3] (Table 8, p. 8).
- C14: Kinetics-600, 12 views: 16-at-12 L/16 84.4 at 766 GFLOPs per view and 8-at-18 86.0 at 1105,
  against ViViT-L/16 84.3 at 1446; L/10 with TokenFuser 86.3 at 4100 [A1, A2, A3] (Table 9, p. 9).
- C15: Charades at 12 fps, RGB, no pretraining: 66.3 mAP against 62.7 for the X(2+1)D-M backbone and
  63.2 for MoViNets [A2, A3, A5, A6] (Table 10, p. 10).
- C16: AViD (887 classes), from scratch: 53.8 accuracy at 487 GFLOPs, against 48.6 at 532 for the
  backbone and 50.6 at 493 for disjoint space and time transformers [A2, A3, A5, A6]
  (Table 11, p. 10).
- C17: Module for module on the same backbone, TokenLearner (8×64 tokens) beats joint space-time
  attention (8×8×64) at less module compute: Charades-6fps / -12fps / AViD 58.8 / 63.4 / 53.8 at 3.4
  GFLOPs vs 57.9 / 64.0 / 53.3 at 22.0; with Conv2D 59.6 / 66.3 / 53.7 at 17.2 vs 58.6 / 62.5 / 52.5 at
  35.8; without Conv2D the joint model is ahead on Charades-12fps [A3, A5] (Table 12, p. 11).
- C18: On Charades-6fps the learned spatial attention (59.6) beats a fixed 8-way grid split (58.8),
  pooling plus MLP (58.6) and a dense layer producing tokens (56.6) [A3, A5] (Sec. 6.3.3, pp. 10–11).
- C19: Component ablation on Charades-6fps: MHSA 58.4, vector transformer 58.1, vector transformer
  plus TokenFuser 59.0, TokenLearner plus MHSA plus TokenFuser 59.0, TokenLearner plus vector
  transformer plus TokenFuser 59.6 [A3, A5] (Table 14, App. D.1, p. 14).
- C20: Among space-time modules on Charades-6fps, Conv2D plus TokenLearner is best (59.6, 17.2
  GFLOPs); TokenLearner alone (58.8, 3.4) ties spatial plus temporal transformers (58.8, 5.5) and
  beats Conv2D plus Conv1D (56.6, 18.3) [A3, A5] (Table 13, p. 11).
- C21: In JFT-pretrained 5-shot evaluation at 224 px (196 tokens in the baseline), the TokenLearner
  models don't lose accuracy against their ViT counterparts [A1, A2, A3] (Fig. 6, Sec. 3.4, p. 5).

## Implementation notes

- Which α (conv stack or the version-1.1 MLP) produced the ViViT results is not stated; the image
  section's four 3×3 convolutions are the likely choice for the ViT-derived video models (source:
  assumption).
- A video's tokens stay per frame (S·T total); the module does not merge across time (source:
  Sec. 2.1, p. 2, Sec. 8, p. 13).
- Kinetics views: 12 means 4×3 (source: Table 8, p. 8).
- Module GFLOPs in Tables 12 and 13 are for an 8×8×64×492 input, one module, not the network (source:
  Sec. 6.3.1, p. 10, Table 12, p. 11).
- Authors' code: https://github.com/google-research/scenic/tree/main/scenic/projects/token_learner
  (source: Abstract, p. 1); not read.

## Limitations / open questions

- The module finds spatial tokens within frames; learning space-time tokens over volumes is left
  open (Sec. 8, p. 13).
- Sec. 3.3 and 3.4 say that mid-network insertion keeps accuracy while halving compute, but on S/32
  and B/16 at the same depth the tables show drops of 1.1–1.7 points (C3, Table 1); it holds on
  L/16 and ViViT-L (C5, C12).
- The 16-tokens-at-12 L/16 model costs 178.1 GFLOPs at 87.68 in Table 2 and 184.6 in Tables 5 and 6.
- "Run time around half" of B/16 (Sec. 3.4.2) rests on GFLOPs in Table 4; no timing is given for it.
- The throughput figure (C6) names no hardware, batch size or TokenLearner variant.
- Accuracy comparisons with other methods mix pretraining data (JFT vs ImageNet-21K) and settings
  (Sec. 5.3, p. 8); no error bars anywhere.
- Open question: with the module trained in from pretraining (A2), what does adding it to a frozen or
  already trained encoder cost? Not tested.
- Open question: the attention maps are per frame and input-conditioned, so a token index has no fixed
  location; does that suit a policy that must localise small objects? Not tested (classification only).

## Related

- related [[ryoo2023turing]]: its memory read and write summarisers follow TokenLearner, applying the
  learned token reduction over time.
- related [[dehghani2022misnomer]]: a case where FLOPs overstate the speed-up (C6).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
