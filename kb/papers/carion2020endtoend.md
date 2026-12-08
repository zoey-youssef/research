---
id: carion2020endtoend
title: End-to-End Object Detection with Transformers
authors: [Nicolas Carion, Francisco Massa, Gabriel Synnaeve, Nicolas Usunier, Alexander Kirillov, Sergey Zagoruyko]
year: 2020
venue: ECCV 2020
url: https://arxiv.org/abs/2005.12872
arxiv: 2005.12872
doi: 10.1007/978-3-030-58452-8_13
pdf_sha256: d4b846bd44896e1d21527f48eddc422c263c9a4f8a3fa4be249750956882698d
tags: [detr, object-detection, set-prediction, hungarian-matching, object-queries, transformer, panoptic-segmentation]
area: segmentation
area2: object-centric
status: read
read: 2026-12-08
---

# End-to-End Object Detection with Transformers

Version read: arXiv v3 (28 May 2020), 26 pages including the appendix.

## TL;DR

DETR predicts a fixed set of 100 boxes with a transformer, trained by a bipartite-matching set loss:
no anchors or NMS. On COCO val the R50 model ties a tuned Faster R-CNN-FPN+ at 42.0 AP (better on
large, worse on small objects) but trains 500 epochs against about 109; a mask head adds panoptic.

## Problem

Detectors solve set prediction indirectly, through proposals, anchors or window centres, and their
performance depends on post-processing that removes near-duplicates and on hand-designed anchor
sets and target-assignment rules (Sec. 1, p. 1; Sec. 2.3, p. 4). Earlier direct set predictors
added other prior knowledge or were not shown competitive on hard benchmarks (p. 1).

## Method

### Setup

- Input: an image. Output: N predictions, each a class label (with a "no object" class) and a box
  (centre, height, width, relative to the image size), in one decoder pass. N is fixed and
  well above the typical object count; N = 100 in all experiments (Sec. 3.1, p. 5, App. A.4,
  p. 23).
- Data: COCO 2017 detection and panoptic, 118k training and 5k validation images, 7 instances per
  image on average, up to 63 (Sec. 4, p. 8).

### Architecture and sizes

- CNN backbone (ResNet-50 or ResNet-101) giving C = 2048 channels at 1/32 resolution; a 1x1 conv
  to d channels; a transformer encoder over the HW features with fixed sine spatial encodings added
  at every attention layer; a decoder turning N learned "object queries" into N output embeddings
  in parallel (Sec. 3.2, pp. 6-7, App. A.3, p. 22).
- Base model: 6 encoder and 6 decoder layers, width 256, 8 heads; 41.3M parameters, 23.5M in
  ResNet-50 and 17.8M in the transformer (Sec. 4.1, p. 10).
- Heads shared over queries: a 3-layer ReLU MLP (hidden d) for the box and a linear softmax layer
  for the class (Sec. 3.2, p. 7).
- DC5 variants dilate the last backbone stage and drop a stride, doubling feature resolution
  (Sec. 4, p. 8).
- Panoptic: a mask head attends each query's embedding over the encoder output (M heads), then an
  FPN-like CNN upsamples to stride 4; a per-pixel argmax merges the masks (Sec. 4.4, pp. 15-16,
  Fig. 8).

### Objective

- Step 1, matching: find the permutation of the N predictions with the lowest total pairwise cost
  against the ground truth padded with "no object" to size N, using the Hungarian algorithm
  (Eq. 1, p. 5).
- Matching cost for a real object (class c_i, box b_i): minus the predicted probability of c_i
  (a probability, not a log-probability) plus the box loss; a "no object" target costs a constant
  (Sec. 3.1, pp. 5-6).
- Step 2, Hungarian loss over the matched pairs: -log p(c_i) for all N, plus the box loss for real
  objects; the log-probability term is down-weighted by a factor of 10 when the target is "no
  object" (Eq. 2, pp. 5-6).
- Box loss: lambda_L1 times the L1 distance of the 4 box numbers plus lambda_iou times
  (1 - generalized IoU), with lambda_L1 = 5 and lambda_iou = 2 (App. A.2, Eq. 9-10, p. 21,
  App. A.4, p. 23). The class term has weight 1 as written (Sec. 3.1, pp. 5-6).
- Losses are normalised by the number of objects in the batch, summed over all GPUs
  (App. A.2, p. 21).
- Auxiliary: prediction heads (shared weights) and the Hungarian loss after every decoder layer
  (Sec. 3.2, pp. 7-8).
- Panoptic masks: DICE/F-1 and focal losses, each mask supervised independently (Sec. 4.4, p. 15,
  App. A.2, Eq. 11, p. 21).

### Training and compute

- AdamW; learning rate 1e-4 (transformer) and 1e-5 (backbone), weight decay 1e-4, gradient norm
  clipped at 0.1, dropout 0.1, Xavier init for the transformer; ImageNet-pretrained backbone with
  frozen batch norm (Sec. 4, p. 8, App. A.4, p. 23).
- Augmentation: shortest side 480-800, longest at most 1333; with probability 0.5 a random crop,
  resized again to 800-1333 (Sec. 4, p. 8).
- Ablation schedule: 300 epochs, learning rate divided by 10 after 200; the baseline takes 3 days
  on 16 V100 GPUs at 4 images per GPU (batch 64). Schedule for the Faster R-CNN comparison: 500
  epochs, drop after 400 (Sec. 4, p. 9).
- Panoptic: train DETR for boxes on stuff and things classes, freeze it, then train the mask head
  for 25 epochs; joint training gives similar results (Sec. 4.4, pp. 15-16).

### Design choices

- One-to-one matching with parallel decoding instead of anchors, proposals, NMS or autoregressive
  RNN decoding (Sec. 2, pp. 3-4; NMS ablation C8).
- Probability instead of log-probability in the matching cost, to be commensurate with the box
  loss; the authors observed better performance, no numbers given (p. 6).
- L1 plus generalized IoU, since L1 alone scales with box size (p. 6; C11).
- Auxiliary decoding losses help the model output the right number of objects per class (p. 7);
  no ablation reported.
- Encoder self-attention (C7), several decoder layers (C8), FFNs (C9) and positional encodings
  (C10).

## Assumptions

- A1: Training images come with a box and a class label for every object, the target of the set
  loss (Sec. 3.1, p. 5).
- A2: Each image holds fewer objects than the N query slots (100 here) (Sec. 3.1, p. 5,
  App. A.5, p. 24).
- A3: COCO 2017 natural photographs: 118k training images, 7 instances per image on average, at
  most 63 in a training image (Sec. 4, p. 8).
- A4: The backbone is an ImageNet-pretrained ResNet with frozen batch norm (Sec. 4, p. 8).
- A5: Training runs for hundreds of epochs (300 for ablations, 500 for the comparison) with
  AdamW, dropout and random-crop augmentation (Sec. 4, pp. 8-9).
- A6: Panoptic training has ground-truth segment masks and boxes for both things and stuff
  (53 stuff and 80 thing categories) (Sec. 4.4, p. 15).

## Claims

- C1: COCO val, ResNet-50, similar parameter count: DETR (500 epochs; 41M; 86 GFLOPs, 28 FPS) gets
  AP 42.0, AP50 62.4, AP75 44.2, APS 20.5, APM 45.8, APL 61.1, against the strengthened Faster
  R-CNN-FPN+ (9x schedule, about 109 epochs; 42M; 180 GFLOPs, 26 FPS) at 42.0, 62.1, 45.5, 26.6,
  45.4, 53.4; FPS measured with TorchScript models, GPU and test image size not stated [A1, A3,
  A4, A5] (Table 1, p. 9, Sec. 4.1, pp. 9-10, App. A.4, p. 23).
- C2: COCO val, other backbones, AP / APS / APL (GFLOPs, FPS): DETR-DC5 43.3 / 22.5 / 61.1 (187,
  12); DETR-R101 43.5 / 21.9 / 61.8 (152, 20); DETR-DC5-R101 44.9 / 23.7 / 62.3 (253, 10);
  Faster R-CNN-R101-FPN+ 44.0 / 27.2 / 56.0 (246, 20) [A1, A3, A4, A5] (Table 1, p. 9).
- C3: DETR is on par with Faster R-CNN in accuracy and run time on COCO, much better on large
  objects and worse on small ones; DC5's higher resolution raises small-object AP (APS 20.5 to 22.5 on R50) but stays well
  behind Faster R-CNN's [A1, A3, A4, A5] (Abstract, p. 1, Sec. 4.1, p. 10, Table 1, p. 9,
  Sec. 5, p. 17).
- C4: GIoU box loss, random-crop augmentation and the 9x schedule add 1-2 AP to the Detectron2 3x
  Faster R-CNN baselines on COCO val (R50-FPN 40.2 to 42.0, DC5 39.0 to 41.1, R101-FPN 42.0 to
  44.0) [A1, A3, A4] (Sec. 4.1, pp. 9-10, Table 1, p. 9).
- C5: Convergence cost: DETR needs an extra-long schedule. The R50 baseline's 300 epochs take 3
  days on 16 V100s (batch 64), and 500 epochs add 1.5 AP over that shorter schedule (COCO val);
  the 9x Faster R-CNN baseline it is compared with trains about 109 epochs [A1, A3, A4, A5]
  (Sec. 1, p. 2, Sec. 4, p. 9, App. A.4, p. 23).
- C6: The DC5 modification raises encoder self-attention cost 16x and overall computation about
  2x, in exchange for better small-object performance [A3, A4] (Sec. 4, p. 8).
- C7: Encoder depth (R50, 6 decoder layers, COCO val), AP with 0 / 3 / 6 / 12 encoder layers:
  36.7 / 40.1 / 40.6 / 41.6 (APL 54.2 / 58.6 / 60.2 / 61.9; GFLOPs 76 / 81 / 86 / 95; FPS 28 / 25
  / 23 / 20; parameters 33.4M / 37.4M / 41.3M / 49.2M) [A1, A3, A4, A5] (Table 2, p. 10).
- C8: AP and AP50 rise after every decoder layer, by 8.2 and 9.5 points from first to last
  (long-schedule baseline, COCO val). NMS helps the first layer's outputs, helps less with depth,
  and at the last layers costs a little AP by removing true positives (NMS at 0.7 still raises
  AP50 slightly): DETR needs no NMS
  [A1, A3, A4, A5] (Sec. 4.2, pp. 10-11, Fig. 4, p. 12).
- C9: Removing the FFNs from the transformer layers (41.3M to 28.7M parameters, 10.8M left in the
  transformer) costs 2.3 AP on COCO val [A1, A3, A4, A5] (Sec. 4.2, p. 11).
- C10: Positional encodings (COCO val AP; baseline sine at every attention layer plus learned
  object queries, 40.6): no spatial encoding at all, queries only at decoder input, 32.8; sine and
  queries added once at input 39.2; learned spatial encodings at attention 39.6; no spatial
  encoding in the encoder, sine at attention in the decoder 39.3 [A1, A3, A4, A5] (Table 3,
  p. 13, Sec. 4.2, pp. 11-12).
- C11: Box-loss terms (COCO val, R50, same weights throughout), AP / APS / APM / APL: class + L1
  35.8 / 13.7 / 39.8 / 57.9; class + GIoU 39.9 / 19.9 / 43.2 / 57.9; class + L1 + GIoU 40.6 /
  19.9 / 44.3 / 60.2. The classification term cannot be switched off [A1, A3, A4, A5] (Table 4,
  p. 13, Sec. 4.2, pp. 12-14).
- C12: Test-time scoring: replacing a slot's "no object" prediction with its second-highest class
  and that confidence adds 2 AP over filtering empty slots out (COCO) [A1, A3, A4, A5] (Sec. 4, pp. 8-9).
- C13: Random-crop augmentation adds about 1 AP to DETR on COCO [A1, A3, A4, A5] (Sec. 4, p. 8).
- C14: On COCO val (20 of the 100 slots plotted), each query slot learns several modes over image
  areas and box sizes, and almost all have a mode for image-wide boxes; one synthetic image with 24 giraffes (no training image has more
  than 13 giraffes) is fully detected, which the authors read as no strong class specialisation per query
  [A1, A3, A4, A5] (Sec. 4.3, p. 14, Fig. 5, p. 12, Fig. 7, p. 14).
- C15: Near the slot limit DETR saturates: on synthetic 10x10 grids repeating one image of a
  class (cells masked to vary the count, 100 maskings), it finds essentially all instances up to
  about 50 visible and then misses more and more, detecting only 30 of 100 on average, fewer than
  when 50 are visible; the authors call the test out-of-distribution by design [A1, A2, A3, A4,
  A5]
  (App. A.5, p. 24, Fig. 12, p. 25).
- C16: COCO val panoptic, PQ / PQ things / PQ stuff: DETR-R50 43.4 / 48.2 / 36.3, DETR-DC5 44.6 /
  49.4 / 37.3, DETR-R101 45.1 / 50.5 / 37.0, against PanopticFPN++ (DETR's augmentation, 18x
  schedule) R50 42.4 / 49.2 / 32.3 and R101 44.1 / 51.0 / 33.6, and UPSNet-M R50 43.0 / 48.9 /
  34.1 (UPSNet-M: multiscale test-time augmentation over UPSNet's 1x schedule); the authors say DETR outperforms the published results and their PanopticFPN baseline
  [A3, A4, A5, A6] (Table 5, p. 16, Sec. 4.4, p. 16).
- C17: DETR is especially strong on stuff classes; its mask AP on things is 5.8-6.7 points below
  same-backbone PanopticFPN++ (R50 31.1 and DC5 31.9 vs 37.7, R101 33.0 vs 39.7), yet its things
  PQ stays competitive; the paper also reports 46 PQ on the COCO test set [A3, A4, A5, A6]
  (Table 5, p. 16, Sec. 4.4, p. 16).

## Implementation notes

- d = 256, 6 + 6 layers, 8 heads, 100 queries, 92 class logits in the listing (91 classes + 1)
  (source: Listing 1, p. 26).
- Transformer FFN inner width is not stated; Listing 1 builds `nn.Transformer` without one, so it
  takes PyTorch's default, which this reader takes to be 2048 (source: assumption).
- The listing is a simplification: learned spatial encodings added at the input only, no
  batching; not the configuration of the tables (source: App. A.6, p. 25, Listing 1, p. 26).
- Decoder queries start at zero and the object queries are added at every attention layer; the
  first decoder self-attention layer can be skipped (source: App. A.3, p. 22).
- Spatial encoding: d/2 sine and cosine channels per coordinate, concatenated (source:
  App. A.4, p. 23).
- Matching cost weights: the paper writes one L_box (with lambda_L1 = 5, lambda_iou = 2) for
  both matching and loss and no separate class weight; the authors' released code was not
  consulted (source: Sec. 3.1, pp. 5-6, App. A.4, p. 23).
- Images in a batch are zero-padded to the largest (source: footnote 2, p. 6).
- Panoptic inference: drop detections below 85% confidence, per-pixel argmax, merge masks of one
  stuff class, drop masks under 4 pixels (source: Sec. 4.4, p. 16).
- FLOPs are averaged over the first 100 COCO val images (source: App. A.3, p. 23).
- Reported AP is from the last epoch for the Faster R-CNN comparison and the median of the last 10
  epochs for ablations (source: Sec. 4, p. 8).
- Code and models: github.com/facebookresearch/detr (source: Abstract, p. 1); not consulted.

## Limitations / open questions

- Long training, optimisation difficulties and small objects are the stated open problems
  (Sec. 5, p. 17).
- No more detections than query slots are possible (App. A.5, p. 24).
- The text's gap to Faster R-CNN, APL +7.8 and APS -5.5, does not match Table 1 against
  R50-FPN+ (61.1 - 53.4 = +7.7, 20.5 - 26.6 = -6.1) (Sec. 4.1, p. 10, Table 1, p. 9).
- The base R50 model runs at 28 FPS in Table 1 and the ablation text but at 23 FPS in the 6-layer
  row of Table 2 (Table 1, p. 9, Table 2, p. 10, Sec. 4.2, p. 10).
- The longer schedule is said to add 1.5 AP, while the quoted short and long AP are 40.6 and
  42.0 (Sec. 4, p. 9, Sec. 4.2, p. 10).
- The text puts DETR's things mask-AP deficit at "up to 8 mAP"; no same-backbone pair in Table 5
  differs by that much (only cross-backbone ones, e.g. 39.7 - 31.9 = 7.8) (Sec. 4.4, Table 5,
  p. 16).
- The text defers mask-head training details to a supplement; this version's appendix gives only
  the DICE loss (Sec. 4.4, p. 16, App. A.2, p. 21).
- Open question: no training curves are given, so how AP grows with epochs, or how early the
  matching stabilises, cannot be read from the paper.
- Open question: GPU type and input size behind the FPS column are not stated, so the speeds are
  only comparable within Table 1.
- Open question: C15's saturation is at half the slot count on synthetic grids; how it behaves for
  many tiny sprites in a game frame is untested.

## Related

- related [[cheng2022masked]]: Mask2Former keeps queries with a set-prediction loss, restricts each
  query's cross-attention to its previous mask, and converges far faster than MaskFormer
- related [[locatello2020slot]]: its supervised set-prediction setup also matches slot outputs to
  targets with the Hungarian algorithm

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
