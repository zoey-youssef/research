---
id: caron2021emerging
title: Emerging Properties in Self-Supervised Vision Transformers
authors: [Mathilde Caron, Hugo Touvron, Ishan Misra, Hervé Jégou, Julien Mairal, Piotr Bojanowski, Armand Joulin]
year: 2021
venue: ICCV 2021
url: https://arxiv.org/abs/2104.14294
arxiv: 2104.14294
doi: 10.1109/ICCV48922.2021.00951
pdf_sha256: aa464cfd59a428890190bea1065823a491a853478b4fb2a25f5eb44d442ce296
tags: [self-supervised, vision-transformer, dino, self-distillation, momentum-encoder]
area: representation-learning
area2: segmentation
status: read
read: 2026-12-08
---

# Emerging Properties in Self-Supervised Vision Transformers

## TL;DR

DINO trains a student ViT to match a momentum teacher's centred, sharpened outputs across multi-crop
views, without labels. ImageNet k-NN reaches 78.3% (ViT-S/8) and linear 80.1% (ViT-B/8), and the
class token's attention maps show object layout much more clearly than supervised ViT.

## Problem

Supervised ViTs were competitive with convnets without clear benefits over them: costlier, data
hungry and with no distinctive features. The paper asks whether image-level supervision is why, and
what self-supervision gives ViT features (Sec. 1, pp. 1-2).

## Method

### Setup

- Unlabelled images (ImageNet; Google Landmarks v2 for one retrieval model). From each image a set
  V of views: two global 224² crops covering more than 50% of the area and several local 96² crops
  covering less; BYOL's colour jitter, blur and solarisation (Sec. 3.1, Sec. 3.2, p. 3, p. 5).

### Architecture and sizes

- g = h ∘ f: backbone f (ViT or ResNet) and a head h used only in training: a 3-layer MLP (hidden
  2048, GELU), ℓ2 normalisation (bottleneck 256), a weight-normalised layer to K = 65536 outputs;
  no predictor, and no batch norm anywhere with ViT (Sec. 3.1, App. C, p. 4, p. 16).
- Student and teacher share the architecture (Sec. 3.1, p. 3).
- ViT-S: 12 blocks, width 384, 6 heads, 21M parameters; ViT-B: 768, 12 heads, 85M; patch 16 or 8
  (197 or 785 tokens at 224²) (Table 1, p. 4).

### Objective

- Cross-entropy H(P_t(x), P_s(x')) summed over each global view x (teacher) and every other view x'
  (student) (Eq. 3, p. 3). P is a softmax with temperature τ_s or τ_t (Eq. 1, p. 3).
- The teacher output has a centre c subtracted before the softmax; c is an EMA of the batch mean
  of teacher outputs, c ← m c + (1−m) mean (Eq. 4, p. 4); a stop-gradient is on the teacher
  (Fig. 2, p. 2).
- Teacher weights are an EMA of the student's: θ_t ← λθ_t + (1−λ)θ_s, λ rising from 0.996 to 1 on
  a cosine schedule (Sec. 3.1, p. 4).

### Training and compute

- AdamW, batch 1024 over 16 GPUs (ViT-S/16); learning rate 0.0005 × batch/256, 10-epoch warmup then
  cosine; weight decay cosine from 0.04 to 0.4; τ_s = 0.1, τ_t warmed from 0.04 to 0.07 over 30
  epochs (Sec. 3.2, p. 5).
- ViT-S/16 with 2×224² + 10×96² for 300 epochs takes 72.6 h on two 8-GPU machines (15.4 GB per GPU)
  (Table 8, p. 9).
- GPU model of the training runs: not stated (inference throughput is measured on a V100, Table 1,
  p. 4).

### Design choices

- Momentum teacher (C6, C7).
- Centring plus sharpening against collapse, instead of contrastive loss, predictor or batch norm
  (C8).
- Cross-entropy rather than MSE, no predictor (C9).
- Multi-crop (C10); small patches (C11).
- ℓ2 bottleneck, deep head, large K (C15).

## Assumptions

- A1: Pretraining is on ImageNet without labels, unless a claim names another set (Sec. 3.2, p. 5).
- A2: The backbone is a ViT in the DeiT implementation (ViT-S/16 for ablations), with no batch
  norm, unless a claim names ResNet-50 (Sec. 3.1, Sec. 3.2, Sec. 5, p. 4, p. 7).
- A3: Training uses the DINO recipe: momentum teacher, centring and sharpening, cross-entropy,
  multi-crop (Sec. 3.1, Sec. 3.2, pp. 3-5).
- A4: Features are judged frozen, by weighted 20-NN on the class token or a linear classifier on
  ImageNet, unless a claim says fine-tuning (Sec. 3.2, App. F, p. 5, pp. 17-18).
- A5: Evaluations are on natural-image datasets (reader's inference, Sec. 4, pp. 5-7).

## Claims

- C1: Self-supervised ViT features contain explicit information about scene layout and object
  boundaries, readable from the last block's class-token self-attention, which does not emerge as
  clearly in supervised ViTs or in convnets [A1, A2, A5] (Sec. 1, Fig. 1, p. 1, p. 2).
- C2: With ImageNet-pretrained ViTs, thresholding attention to keep 60% of the mass (the caption of
  Fig. 4 shows the best head), Jaccard similarity with PASCAL VOC12 val masks is 45.9 (DINO) against
  27.3 (supervised) and 22.0 (random weights) for ViT-S/16, and 44.7 against 23.7 and 21.8 for
  ViT-S/8; the maps are not optimised to give masks [A1, A2, A3, A5] (Fig. 4, Sec. 4.2.2, pp. 7-8).
- C3: The attention property is shared across ImageNet-pretrained self-supervised methods with
  ViT-S/16: MoCo-v2 46.3, BYOL 47.8, SwAV 46.8, DINO 45.9 (45.1 without multi-crop), against
  supervised 27.3 [A1, A2, A5] (App. D, p. 17).
- C4: Pretrained on ImageNet at 224² (plus 96² local crops) and probed frozen, ImageNet top-1 for
  DINO in k-NN / linear (ViT-S linear on the class tokens of the last 4 blocks, ViT-B linear on the
  class token plus average-pooled patches): ResNet-50 67.5 / 75.3, ViT-S/16 74.5 / 77.0, ViT-B/16
  76.1 / 78.2, ViT-S/8 78.3 / 79.7, ViT-B/8 77.4 / 80.1; on ViT-S, with 800 epochs for DINO, MoCo-v2
  and SwAV but 300 for BYOL, it beats all three by 3.5 points linear and 7.9 k-NN, while on
  ResNet-50 it ties SwAV linearly [A1, A3, A4] (Table 2, Sec. 4.1, App. D, App. F.2, pp. 5-6, p. 17,
  p. 19).
- C5: On ImageNet, k-NN accuracy nearly matching linear (74.5 vs 77.0 for ViT-S/16 at 800 epochs,
  linear on the last 4 class tokens) appears only with DINO on ViT, not with other self-supervised
  methods or with ResNet-50, and needs components such as the momentum encoder and multi-crop [A1,
  A2, A3, A4] (Sec. 1, Sec. 4.1, p. 2, p. 6, p. 17, p. 19).
- C6: Without a momentum teacher DINO collapses (ViT-S/16, ImageNet, 300 epochs: 0.1 k-NN and linear
  against 72.8 / 76.1); a student copy or previous-iteration teacher gives 0.1 k-NN, while a
  previous-epoch teacher does not collapse (66.6 against 72.8 momentum) [A1, A2, A3, A4] (Table 7,
  Fig. 6, Sec. 5.1, Sec. 5.2, pp. 8-9).
- C7: The momentum teacher outperforms the student throughout training, with ViT and ResNet-50,
  which the authors read as Polyak-Ruppert-style model ensembling guiding the student; other
  momentum methods had not shown this [A1, A3, A4] (Sec. 3.1, Sec. 5.2, Fig. 6, p. 4, p. 9, p. 17).
- C8: Centring alone and sharpening alone each collapse (teacher entropy goes to −log(1/K) without
  sharpening and to 0 without centring; KL to zero in both), and together they balance; with a
  momentum teacher this is enough to avoid collapse [A1, A2, A3] (Sec. 3.1, Sec. 5.3, Fig. 7, p. 4,
  p. 9).
- C9: In ImageNet ViT-S/16 300-epoch ablations, MSE instead of cross-entropy drops linear from 76.1
  to 62.4 (k-NN 52.6), Sinkhorn-Knopp changes little (76.0), and adding a predictor changes little
  (75.6) although BYOL collapses without one; DINO's centring lets BYOL's MSE setup avoid collapse
  without predictor or batch norm, at 52.6% linear [A1, A2, A3, A4] (Table 7, Table 14, Sec. 5.1,
  App. B, p. 8, pp. 14-15).
- C10: Multi-crop matters: removing it costs ImageNet-pretrained ViT-S/16 3.6 points linear (76.1 to
  72.5) and 4.9 k-NN; at 100 epochs adding 10×96² crops gives 74.6 linear in 24 h against 72.5 after
  46 h at 300 epochs without, a gap longer training of the two-crop setting does not close; going
  from 6 to 10 local crops adds only 0.2 at 300 epochs [A1, A2, A3, A4] (Table 7, Table 8, Sec. 5.4,
  p. 8, pp. 9-10).
- C11: Smaller patches improve k-NN a great deal without adding parameters (ViT-S and ViT-B, 300
  epochs) at a throughput cost: 5×5 patches run at 44 images/s against 180 for 8×8 [A1, A2, A3, A4]
  (Fig. 5, Sec. 5.1, p. 8).
- C12: Training does not need large batches: ViT-S ImageNet 100-epoch k-NN without multi-crop is
  57.9, 59.1, 59.6, 59.9 at batch 128, 256, 512, 1024; batch 8 reaches 35.2 after 50 epochs [A1, A2,
  A3, A4] (Table 9, Sec. 5.5, p. 10).
- C13: Collapse limits (ImageNet k-NN, ViT; epochs not stated beside the tables): teacher
  temperature above 0.06 (0.08: 0.1 k-NN) fails unless warmed up from a smaller value, τ_t 0 gives
  43.9 and 0.04→0.07 gives 69.7; centre momentum m of 0, 0.9 and 0.99 works (69.1, 69.7, 69.4) but
  0.999 collapses [A1, A2, A3, A4] (App. D, p. 17).
- C14: Longer training helps ViT-S (ImageNet k-NN 70.9, 72.8, 74.5 at 100, 300, 800 epochs), and
  more heads help (72.8 with 6 to 73.8 with 16) at some throughput cost [A1, A2, A3, A4] (App. D, p.
  17).
- C15: In 100-epoch ImageNet ViT-S/16 head ablations, without the ℓ2-normalisation bottleneck,
  training fails with 3 or 4 head layers (0.1 k-NN); with it accuracy rises with depth (62.2, 68.0,
  69.3 for 2-4 layers); K = 1024 gives 67.8 and 4096-262144 give 69.1-69.7 [A1, A2, A3, A4] (App. C,
  p. 16).
- C16: On DAVIS-2017 video object segmentation by nearest neighbours on frozen ImageNet-pretrained
  patch tokens at 480p, without any training on the task, (J&F)m is 61.8 / 62.3 (ViT-S/16, ViT-B/16)
  and 69.9 / 71.4 (ViT-S/8, ViT-B/8), against 66.0 for supervised ViT-S/8 and 81.8 for the
  supervised STM tracker [A1, A2, A3, A5] (Table 5, Sec. 4.2.2, p. 7).
- C17: Off-the-shelf retrieval: DINO ViT-S/16 on ImageNet scores mAP 41.8 / 13.7 (revisited Oxford M
  / H) and 63.1 / 34.4 (Paris) against supervised ViT-S/16 33.5 / 8.9 and 63.0 / 37.2; trained on
  Google Landmarks v2 it reaches 51.5 / 24.3 and 75.3 / 51.6 [A2, A3, A5] (Table 3, Sec. 4.2.1, p.
  6).
- C18: Copy detection (Copydays strong, whitened class token plus pooled patch tokens): DINO
  (ImageNet) ViT-B/16 at 224² gets 81.7 mAP and ViT-B/8 at 320² 85.5, against supervised ViT-B/16
  76.4 [A1, A2, A3, A5] (Table 4, Sec. 4.2.1, p. 6).
- C19: Fine-tuned, ImageNet-DINO-pretrained ViTs mostly transfer better than supervised ones:
  ImageNet 81.5 vs 79.9 (ViT-S/16) and 82.8 vs 81.8 (ViT-B/16), and CIFAR, Flowers, Cars and
  iNaturalist at or above supervised, except ViT-B/16 on iNaturalist 2018 (72.6 vs 73.2) [A1, A2,
  A3, A5] (Table 6, Sec. 4.2.3, pp. 7-8).
- C20: On frozen ImageNet-pretrained ViT-S/16 features with logistic regression and no augmentation,
  1% / 10% of ImageNet labels give 64.5 / 72.2% top-1, which the authors call on par with
  semi-supervised methods of similar size that fine-tune [A1, A3] (Table 12, App. A, p. 14).
- C21: DINO reaches 76.1% linear on ImageNet with ViT-S/16 on two 8-GPU servers in 3 days,
  outperforming self-supervised convnets of comparable size with much less compute [A1, A2, A3, A4]
  (Sec. 1, Sec. 5.4, p. 2, p. 10).

## Implementation notes

- Weighted k-NN: weight exp(similarity/0.07), k = 20 (source: App. F.1, p. 18).
- Linear evaluation: SGD, batch 1024, 100 epochs, no weight decay, learning-rate sweep, random
  resized crop and flip; central crop at test (source: App. F.2, pp. 18-19).
- The linear numbers use the concatenated class tokens of the last 4 blocks for ViT-S (76.1 with 1,
  77.0 with 4) and class token plus average-pooled patches for ViT-B (78.0 vs 78.2)
  (source: App. F.2, p. 19).
- BYOL in Table 2 is 300 epochs on ViT-S because longer training hurt it; SwAV, MoCo-v2 and DINO
  are 800 (source: App. D, p. 17).
- Centre momentum m is 0.9 in the highlighted setting (source: App. D, p. 17).
- Local crops: scale (0.05, s) at 96² and global (s, 1) at 224², best s about 0.3
  (source: App. E, p. 18).
- Attention visualisations use 480p inputs for ViT-S/8, 3601 tokens (source: Sec. 4.2.2, p. 7).

## Limitations / open questions

- The attention threshold is 60% of the mass in Sec. 4.2.2 and Fig. 4 but 80% in App. D, which
  prints the same 22.0 / 27.3 / 45.9 (pp. 7-8, p. 17).
- The text says DINO retrieval features outperform supervised ones, but ViT-S/16 DINO is below
  supervised on Paris Hard (34.4 vs 37.2) (Table 3, Sec. 4.2.1, p. 6).
- MoCo-v2 on ViT-S linear is 71.6 in Table 7 and Table 13 but 71.4 in Table 14 (p. 8, pp. 14-15).
- Adding multi-crop to BYOL did not work out of the box (59.8 k-NN vs 66.6); the authors leave it
  to future work (App. E, p. 18).
- Small batches would likely need retuned momentum rates (Sec. 5.5, p. 10).
- Pretraining on large uncurated image collections is future work (Sec. 6, p. 10).
- Open question: the attention-map evidence is on photographs; whether it holds on rendered game
  frames is not tested here.

## Related

- uses [[dosovitskiy2021image]]: the Vision Transformer backbone.
- uses [[he2016deep]]: ResNet-50 as the convnet comparison.
- related [[chen2020contrastive]]: a compared self-supervised baseline (SimCLR); DINO drops the
  contrastive loss and the large batches.
- related [[vandenoord2019contrastive]]: InfoNCE, the loss of the MoCo-v2 baseline that DINO
  replaces with cross-entropy.
- related [[he2021masked]]: a masked-reconstruction route to self-supervised ViT features.
- related [[oquab2024dinov2]]: scales DINO's self-distillation to curated large data.
- related [[darcet2024registers]]: reports that DINO ViT-B/16 lacks the high-norm artifact tokens
  that DINOv2 and other large ViTs show.
- related [[seitzer2023bridging]]: uses DINO features as reconstruction targets for object-centric
  learning.
- related [[assran2023joint]]: a later self-supervised ViT method with a momentum target encoder,
  compared against DINO.
- related [[srinivas2020curl]]: also trains against a momentum-updated encoder, with a contrastive
  loss, for RL from pixels.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
