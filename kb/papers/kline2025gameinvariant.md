---
id: kline2025gameinvariant
title: Game-invariant Features Through Contrastive and Domain-adversarial Learning
authors: [Dylan Kline]
year: 2025
venue: arXiv preprint
url: https://arxiv.org/abs/2505.17328
arxiv: 2505.17328
doi:
pdf_sha256: 2ee6457055350454b9772c0271a3874ccedb677913075ecb457d1bb9802d5fe6
tags: [domain-adversarial, contrastive-learning, domain-invariance, video-games, visual-representation, generalization]
area: representation-learning
area2: generalization
status: read
read: 2026-12-07
---

# Game-invariant Features Through Contrastive and Domain-adversarial Learning

## TL;DR

A short preprint fine-tunes an ImageNet ConvNeXt on screenshots of 10 games with a SimCLR-style
loss plus a gradient-reversed game classifier. The game classifier's accuracy on the embeddings falls
to about 10-15% from nearly 100%; no unseen game or downstream task is evaluated.

## Problem

Encoders pretrained on broad data group game images by visual style, which the paper says hurts
transfer of downstream tasks such as glitch detection to new games (Sec. 1, p. 1). Earlier
contrastive game representations did not explicitly remove game identity (Sec. 2.1, p. 2).

## Method

### Setup

- Bingsu "Gameplay Images" (Hugging Face): 10,000 screenshots from gameplay videos of 10 games
  (Among Us, Apex Legends, Fortnite, Forza Horizon, Free Fire, Genshin Impact, God of War, Minecraft,
  Roblox, Terraria), 1,000 each, 640×360 (Sec. 3.1, p. 3).
- The only labels used are game titles, as domain labels (Sec. 3.1, p. 3).

### Architecture and sizes

- ImageNet-pretrained ConvNeXt encoder, a projection MLP for the contrastive loss and a game
  classifier behind a gradient reversal layer (Fig. 1, p. 3, Sec. 4.1.2, p. 4).
- ConvNeXt variant, head sizes and input resolution fed to the network: not stated.

### Objective

- L_total = L_con + λ·L_dom: NT-Xent contrastive loss between two heavily augmented views (random
  crops, color jitter "etc.") and the game classification cross-entropy, whose gradient is negated
  into the encoder and projection head (Eq. 1-3, p. 4).
- The values of λ and the temperature τ: not stated.

### Training and compute

- Stage 1: freeze the ConvNeXt, train only a 10-way game classifier on its embeddings of all 10k
  images, with an unstated train/validation split (Sec. 4.1.1, p. 3, p. 4). Stage 2: fine-tune the encoder and heads for "a small number of epochs"
  (Sec. 4.1.2, p. 4); the plotted result is epoch 3 (Fig. 3, p. 5).
- Batch size, optimiser, learning rate, hardware and time: not stated.

### Design choices

- Contrastive and adversarial terms together: adversarial training alone might collapse, contrastive
  alone might still cluster by game (Sec. 3, p. 2, p. 3). No ablation tests this.
- Stage 1 as a diagnostic of how much game identity pretrained features carry (C1).

## Assumptions

- A1: Images are screenshots from the 10 games of the Bingsu set, with the game title known as the
  domain label during training (Sec. 3.1, p. 3).
- A2: The encoder is an ImageNet-pretrained ConvNeXt (Sec. 4.1.1, p. 3).
- A3: Invariance is measured on screenshots of the same games the encoder was fine-tuned on; both
  t-SNE plots are titled "Train" (reader's inference, Sec. 4.1, p. 3, Fig. 2-3, p. 5).
- A4: Invariance is judged by one game classifier's approximate accuracy, possibly the adversarial head
  the encoder was trained against, and a t-SNE plot; no seeds or repeated runs, held-out game,
  downstream task or baseline are reported (reader's inference, Sec. 4.1.2, p. 4, Fig. 3, p. 5,
  Sec. 5, p. 6).

## Claims

- C1: Frozen ImageNet ConvNeXt embeddings are highly predictive of game identity: a classifier on them
  reaches high accuracy on training and validation sets (nearly 100%), and a t-SNE plot of them
  clusters by game [A1, A2] (Sec. 4.1.1, p. 4, Fig. 2, Sec. 5, p. 5, Sec. 5, p. 6).
- C2: After the contrastive plus domain-adversarial fine-tuning, the game classifier's accuracy on the
  embeddings falls to about 10-15% (chance is 10% for 10 games) from nearly 100% [A1, A2, A3, A4]
  (Sec. 5, p. 6).
- C3: At epoch 3 the t-SNE plot's game clusters have largely dispersed, which the paper reads as images
  now being grouped by visual patterns or content shared across games [A1, A2, A3, A4] (Fig. 3, p. 5,
  Sec. 5, p. 6).
- C4: The paper concludes that contrastive plus domain-adversarial training yields game-invariant
  features with minimal additional training, enabling robust generalisation across diverse games
  [A1, A2, A3, A4] (Abstract, p. 1, Sec. 6, p. 6).

## Implementation notes

- The gradient reversal layer is the identity forward and multiplies gradients by −1 backward (source:
  Sec. 4.1.2, p. 4).
- The Stage 2 domain classifier has the same architecture as Stage 1's, which is called lightweight
  but not specified (source: Sec. 4.1.2, p. 4, Sec. 4.1.1, p. 3).
- Dataset: https://huggingface.co/datasets/Bingsu/Gameplay_Images, CC BY 4.0 per the reference list
  (source: p. 6).
- Starting values for the missing hyperparameters would be SimCLR and DANN defaults (source:
  assumption).

## Limitations / open questions

- The only evidence offered for the generalisation conclusion (C4) is C2 and C3.
- Downstream tasks (glitch detection, game playing) and unseen games are left to future work, so the
  transfer benefit the abstract mentions is untested (Sec. 6, p. 6).
- No held-out game, baseline, ablation or table of results; the numbers are the two approximate
  accuracies in the text (Sec. 5, p. 6).
- Which images and which classifier give the 10-15% figure (the reversed training head or a freshly
  trained probe) is not stated. Open question: a freshly trained probe is needed to show the game
  label is no longer recoverable.
- Open question: a game classifier at chance and dispersed t-SNE points do not show that content
  information survived; no content measure is reported.
- The cross-game neighbour examples in Sec. 5 are worded as what "might" happen, not shown (p. 6).
- Fig. 2 is described as frozen features before any training but is titled and captioned "Epoch 1"
  (p. 5).
- Under review preprint by a single author (p. 1, p. 6).

## Related

- uses [[ganin2016domain]]: the gradient reversal layer and domain classifier are DANN's.
- uses [[liu2022convnet]]: the encoder is a ConvNeXt (variant not stated).
- related [[gulrajani2021search]]: on domain-generalisation benchmarks DANN did not beat a tuned ERM
  ([[gulrajani2021search#C3]]); this paper reports no downstream comparison that could show a gain.
- related [[zhao2019invariant]]: invariant features can force a large joint error when label
  marginals differ ([[zhao2019invariant#C8]]), a risk if games differ in content.
- related [[geirhos2019imagenettrained]]: ImageNet CNNs lean on texture, in line with the paper's
  reading that pretrained features separate games by style.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
