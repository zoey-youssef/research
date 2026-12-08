---
id: dosovitskiy2021image
title: "An Image is Worth 16x16 Words: Transformers for Image Recognition at Scale"
authors: [Alexey Dosovitskiy, Lucas Beyer, Alexander Kolesnikov, Dirk Weissenborn, Xiaohua Zhai, Thomas Unterthiner, Mostafa Dehghani, Matthias Minderer, Georg Heigold, Sylvain Gelly, Jakob Uszkoreit, Neil Houlsby]
year: 2021
venue: ICLR 2021
url: https://arxiv.org/abs/2010.11929
arxiv: 2010.11929
doi:
pdf_sha256: 8ce7b83971a14508ca711a27c875c9b6914c4f6767cf3150fb1ca6c07aa056d6
tags: [vision-transformer, image-classification, transfer-learning, scaling, pretraining]
area: representation-learning
area2:
status: read
read: 2026-12-08
---

# An Image is Worth 16x16 Words: Transformers for Image Recognition at Scale

## TL;DR

The Vision Transformer feeds linearly embedded image patches to a standard Transformer encoder.
It trails ResNets when pretrained on ImageNet alone, but pretrained on 14M-300M images it matches
or beats them after fine-tuning, for less pretraining compute.

## Problem

Transformers dominated language tasks while vision stayed with CNNs; attention models for images
either kept convolutions or used specialised attention patterns that had not been scaled well on
hardware (Sec. 1, Sec. 2, pp. 1-2). The paper asks how a Transformer applied almost unchanged to
images performs.

## Method

### Setup

- An image of H×W×C is cut into N = HW/P² patches of P×P pixels, each flattened and linearly
  projected to width D (the patch embedding) (Sec. 3.1, p. 3).
- Supervised classification pretraining on ImageNet (1.3M images, 1k classes), ImageNet-21k (14M,
  21k) or JFT-300M (303M, 18k; in-house), de-duplicated against downstream test sets; transfer to
  ImageNet (original and ReaL labels), CIFAR-10/100, Pets, Flowers-102 and the 19-task VTAB
  (1000 training examples per task) (Sec. 4.1, pp. 4-5).

### Architecture and sizes

- A learnable class token is prepended; its final state is the image representation; learned 1D
  position embeddings are added (Sec. 3.1, p. 3, Eq. 1-4, p. 4).
- Pre-norm blocks of multi-head self-attention and a two-layer GELU MLP with residuals
  (Sec. 3.1, pp. 3-4).
- ViT-B: 12 layers, D 768, MLP 3072, 12 heads, 86M parameters; ViT-L: 24 / 1024 / 4096 / 16 / 307M;
  ViT-H: 32 / 1280 / 5120 / 16 / 632M. "/16" is the patch size; sequence length grows as the inverse
  square of it (Table 1, Sec. 4.1, p. 5).
- Hybrid: patches taken from a ResNet-50 feature map instead of pixels (Sec. 3.1, p. 4).
- Classification head: MLP with one tanh hidden layer while pretraining, one linear layer when
  fine-tuning (Sec. 3.1, p. 3, App. D.3, p. 16).
- Higher-resolution fine-tuning keeps the patch size, giving longer sequences, and 2D-interpolates
  the position embeddings (Sec. 3.2, p. 4).

### Objective

- Supervised classification (Sec. 1, p. 1). The self-supervision experiment instead corrupts 50%
  of patch embeddings and predicts the 3-bit mean colour of each corrupted patch (App. B.1.2,
  p. 14).

### Training and compute

- Adam (β1 0.9, β2 0.999), batch 4096, weight decay 0.1, linear warmup (10k steps) and decay,
  resolution 224; JFT 7 or 14 epochs, ImageNet-21k 30 or 90, ImageNet 300 with cosine decay,
  weight decay 0.3, dropout 0.1 (Sec. 4.1, Table 3, p. 5, p. 13).
- Fine-tuning: SGD momentum 0.9, batch 512, 384 px unless stated; 512 (ViT-L/16) or 518 (H/14)
  with Polyak averaging for the Table 2 ImageNet numbers (Sec. 4.1, App. B.1.1, p. 5, pp. 13-14).
- Hardware: TPUv3; costs are reported in TPUv3-core-days and exaFLOPs (Sec. 4.2, Table 6, p. 5,
  p. 15).

### Design choices

- Follow the NLP Transformer as closely as possible so scalable implementations apply (Sec. 3,
  p. 3).
- Learned 1D position embeddings rather than 2D or relative ones (C11).
- A class token as in BERT; global average pooling works about as well with another learning rate
  (C12).
- Adam, also for the ResNet baselines (App. D.1, Table 7, pp. 15-16).
- Depth is the most useful dimension to scale (C13).

## Assumptions

- A1: Pretraining is supervised classification on labelled images, unless a claim says
  self-supervised (Sec. 1, p. 1).
- A2: Quality is measured on image classification after fine-tuning, or by a few-shot linear
  probe where a claim says so (Sec. 4.1, p. 5).
- A3: Pretraining data are natural-image collections of the stated size, up to JFT-300M, which is
  not public (Sec. 1, Sec. 4.1, p. 2, p. 4).
- A4: The CNN baselines are the paper's BiT-style ResNets (group norm, standardised convolutions)
  and the published numbers it cites (Sec. 4.1, Sec. 4.2, p. 5).
- A5: Compute comparisons count pretraining cost on TPUv3, not fine-tuning or deployment (Sec. 4.2,
  Sec. 4.4, p. 5, p. 8).
- A6: Models are pretrained with the paper's recipe: Adam, batch 4096, 224 px, high weight decay
  (Table 3, p. 13).

## Claims

- C1: A Transformer applied directly to sequences of image patches, with no convolutions, gives
  excellent classification results when pretrained on large datasets, matching or exceeding the
  state of the art on many benchmarks while being relatively cheap to pretrain [A1, A2, A3, A4, A5]
  (Abstract, Sec. 5, p. 1, p. 9).
- C2: Pretrained on JFT-300M at 224 px and fine-tuned at 384 px (ImageNet at 518 px with Polyak
  averaging; mean of 3 runs), ViT-H/14 reaches 88.55% ImageNet, 90.72% ImageNet-ReaL, 99.50%
  CIFAR-10, 94.55% CIFAR-100, 97.56% Pets, 99.68% Flowers-102 and 77.63% VTAB (19 tasks), ahead of
  BiT-L (ResNet152x4: 87.54, 90.54, 99.37, 93.51, 96.62, 99.63, 76.29); Noisy Student gets
  88.4/88.5% ImageNet and 90.55% ReaL [A1, A2, A3, A4, A6] (Table 2, p. 6).
- C3: ViT-L/16 pretrained on JFT-300M and fine-tuned (ImageNet at 512 px) scores 87.76, 90.54,
  99.42, 93.90, 97.32, 99.74 and 76.28% on the same seven benchmarks, which the paper says beats
  BiT-L on all tasks with substantially less compute (see Limitations for the two that don't) [A1,
  A2, A3, A4, A5, A6] (Table 2, Sec. 4.2, pp. 5-6).
- C4: Pretraining cost in TPUv3-core-days is 2.5k (ViT-H/14, JFT), 0.68k (ViT-L/16, JFT), 0.23k
  (ViT-L/16, ImageNet-21k, about 30 days on one 8-core cloud TPUv3), against 9.9k (BiT-L) and 12.3k
  (Noisy Student); the authors note that schedule, optimiser and weight decay also affect this [A3,
  A4, A5] (Table 2, Sec. 4.2, p. 6).
- C5: ViT-L/16 pretrained on the public ImageNet-21k and fine-tuned performs well on most
  benchmarks: 85.30% ImageNet, 88.62 ReaL, 99.15 CIFAR-10, 93.25 CIFAR-100, 94.67 Pets, 99.61
  Flowers and 72.72 VTAB [A1, A2, A3, A6] (Table 2, Sec. 4.2, p. 6).
- C6: Pretrained on ImageNet alone (with weight decay, dropout and label smoothing tuned) and
  fine-tuned to ImageNet at 384 px, ViT-L is worse than ViT-B (L/16 76.53 vs B/16 77.91%; L/32 71.16
  vs B/32 73.38%), and the BiT ResNets outperform ViT; with ImageNet-21k they are close (L/16 85.15,
  B/16 83.97; L/32 80.99, B/32 81.28) and only with JFT-300M does size pay off (L/16 87.12 vs B/16
  84.15%) [A1, A2, A3, A4] (Fig. 3, Table 5, Sec. 4.3, p. 6, p. 15).
- C7: Without strong regularisation, ViT trained on mid-sized data such as ImageNet is a few
  percentage points below ResNets of comparable size; the authors attribute this to missing
  convolutional biases (locality, translation equivariance), which large-scale data makes up for
  [A1, A2, A3, A4] (Sec. 1, Sec. 4.3, pp. 1-2, p. 7).
- C8: On random JFT subsets of 9M, 30M, 90M and 300M with fixed hyperparameters, no extra
  regularisation and early stopping, judged by 5-shot linear ImageNet accuracy, ViTs overfit more
  than ResNets of similar cost: ViT-B/32 is much worse than ResNet50 at 9M but better from 90M, and
  likewise ViT-L/16 against ResNet152x2 [A1, A2, A3, A4] (Fig. 4, Sec. 4.3, p. 7).
- C9: In the scaling study (JFT-300M pretraining, fine-tuned transfer), ViT needs about 2-4× less
  pretraining compute than ResNets for the same average transfer accuracy over 5 datasets, and shows
  no saturation in the range tried [A1, A2, A3, A4, A5, A6] (Fig. 5, Sec. 4.4, Table 6, pp. 7-8, p.
  15).
- C10: With JFT-300M pretraining and fine-tuned transfer, hybrids (ResNet features into ViT)
  slightly beat pure ViT at small compute budgets and the difference vanishes for larger models
  (Table 6 at 7 epochs: R50x1+ViT-B/32 84.90% ImageNet at 106 exaFLOPs, ViT-B/32 80.73% at 55) [A1,
  A2, A3, A6] (Fig. 5, Sec. 4.4, Table 6, pp. 7-8, p. 15).
- C11: On ViT-B/16 judged by 5-shot linear ImageNet, no position embedding is clearly worse (0.614)
  than 1D (0.642), 2D (0.640) or relative (0.640) ones, which barely differ; adding them at every
  layer changes little [A1, A2] (App. D.4, Table 8, pp. 17-18).
- C12: Global average pooling and the class token work about equally well (5-shot linear ImageNet);
  the first attempt at pooling looked much worse only because it needed a different learning rate
  [A1, A2] (App. D.3, Fig. 9, pp. 16-17).
- C13: Starting from an 8-layer, D 1024, patch-32 ViT, scaling depth gives the largest 5-shot gains
  (visible up to 64 layers, diminishing after 16), width the smallest, and smaller patches give
  robust gains without adding parameters [A1, A2] (App. D.2, Fig. 8, p. 16).
- C14: Self-supervised masked patch prediction on JFT lets ViT-B/16 reach 79.9% ImageNet, 2% above
  training from scratch and 4% below supervised pretraining; similar gains come from pretraining on
  ImageNet, with diminishing returns after 100k steps [A2, A3] (Sec. 4.6, App. B.1.2, pp. 8-9, p.
  14).
- C15: In supervised ViTs (ViT-L/32 embeddings, ViT-L/16 attention; pretraining set not stated
  there), the learned position embeddings encode image distance and row-column structure; in
  ViT-L/16 some heads attend across most of the image already in the lowest layers while others stay
  local there (less so in hybrids), and attention distance grows with depth [A1, A3] (Fig. 7, Sec.
  4.5, App. D.7, pp. 8-9, p. 20).
- C16: Attention rollout from the output token highlights image regions semantically relevant to the
  class (examples from supervised ViT-L/16, no quantitative measure) [A1, A3] (Fig. 6, Sec. 4.5,
  App. D.8, p. 8, p. 20).
- C17: ViT inference speed on TPUv3 is comparable to similar ResNets, and large ViTs fit clearly
  larger per-core batches than ResNets [A4] (App. D.5, Fig. 12, pp. 18-19).
- C18: ViT-H/14 on ObjectNet reaches 61.7% top-1 and 82.1% top-5 [A1, A2, A3] (App. D.9, p. 20).

## Implementation notes

- Which pretraining set the position-embedding, pooling and shape ablations (C11-C13) use is not
  stated beside them (source: App. D.2-D.4, pp. 16-18).
- Fine-tuning replaces the whole two-layer head with one zero-initialised linear layer
  (source: App. B.1.1, p. 14).
- Fine-tuning steps: ImageNet 20000, CIFAR 10000, Pets and Flowers 500, VTAB 2500; cosine decay,
  no weight decay, gradient clipping at norm 1, learning rate picked on a held-out split
  (source: Table 4, App. B.1.1, pp. 13-14).
- Strong regularisation was needed for ImageNet-only training from scratch (source: App. B.1,
  p. 13).
- Attention maps use Attention Rollout: head-averaged weights multiplied through the layers
  (source: App. D.8, p. 20).

## Limitations / open questions

- Detection, segmentation and other tasks are left to future work (Sec. 5, p. 9).
- Self-supervised pretraining stays far behind large-scale supervised pretraining; contrastive
  pretraining is not tried (Sec. 4.6, Sec. 5, p. 9).
- Internal inconsistency: the text says ViT-L/16 outperforms BiT-L on all tasks, but Table 2 gives
  ImageNet-ReaL 90.54 for both and VTAB 76.28 for ViT-L/16 against 76.29 for BiT-L (Sec. 4.2,
  Table 2, pp. 5-6).
- Further analysis of few-shot properties is left to future work (Sec. 4.3, p. 7).
- Open question: all data-scale findings are with supervised labels; how patch-token models behave
  on small or narrow data such as frames of one game is not tested.

## Related

- uses [[vaswani2017attention]]: the Transformer encoder, applied to patch embeddings.
- uses [[he2016deep]]: the ResNet baselines and the hybrid stem.
- related [[carion2020endtoend]]: an earlier combination of a CNN with a Transformer for
  detection, which the paper cites.
- related [[locatello2020slot]]: cited as attention applied to a CNN's output for object discovery.
- related [[he2021masked]]: pursues masked-patch self-supervision for ViT, which this paper only
  explores preliminarily.
- related [[oquab2024dinov2]]: self-supervised pretraining of ViTs at scale.
- related [[chen2020contrastive]]: the contrastive pretraining the paper leaves to future work.
- related [[ryoo2021tokenlearner]]: reduces the number of tokens a ViT processes.
- related [[bolya2023merging]]: merges ViT patch tokens to raise throughput.
- related [[liu2022convnet]]: revisits how far a modernised ConvNet gets against vision
  Transformers.
- related [[gong2021ast]]: applies the same patch-token design to audio spectrograms.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
