---
id: wortsman2022robust
title: Robust fine-tuning of zero-shot models
authors: [Mitchell Wortsman, Gabriel Ilharco, Jong Wook Kim, Mike Li, Simon Kornblith, Rebecca Roelofs, Raphael Gontijo-Lopes, Hannaneh Hajishirzi, Ali Farhadi, Hongseok Namkoong, Ludwig Schmidt]
year: 2022
venue: CVPR 2022
url: https://arxiv.org/abs/2109.01903
arxiv: 2109.01903
doi:
pdf_sha256: 2c94c2d7741ecea77040176d3f01f65c06d789ddabb6934a67eb1f1b0e7c252a
tags: [fine-tuning, distribution-shift, clip, weight-averaging, ensembles, zero-shot]
area: generalization
area2: training-tuning
status: read
read: 2026-12-19
---

# Robust fine-tuning of zero-shot models

## TL;DR

WiSE-FT: fine-tune a zero-shot model (CLIP), then linearly interpolate the fine-tuned weights with
the original ones. With CLIP at α = 0.5 it gains about 8 points over end-to-end fine-tuning on five
ImageNet shifts while adding 0.6 on ImageNet, at no extra training or inference cost.

## Problem

Zero-shot models such as CLIP hold up well under natural distribution shift, but fine-tuning them
on a target dataset, which raises accuracy there, often loses that robustness; the hyperparameters
that keep it can't be picked from target-distribution accuracy (Sec. 1, pp. 1–2).

## Method

### Setup

- Input: a zero-shot classifier (parameters θ0, built from text embeddings of the class names) and
  a labelled training set from the reference distribution. Output: one set of weights
  (Sec. 2, p. 5, Sec. 3, pp. 5–6).
- Robustness is measured as accuracy on shifted test sets; the main ones are ImageNet-V2, -R,
  -Sketch, ObjectNet and ImageNet-A (Sec. 2, p. 4).

### Architecture and sizes

- Main model CLIP ViT-L/14@336px; also CLIP ViT-B/16 and the other CLIP models, ALIGN, BASIC-M and
  -L, and a ViT-H/14 pretrained on JFT-300M (Sec. 2, p. 5, Table 8, p. 37).
- Weight-space ensemble f(x, (1−α)θ0 + α θ1), all layers and the head (Eq. 1, p. 6, Alg. 1, p. 21).

### Objective

- Fine-tuning minimises cross-entropy plus a regulariser over either all parameters (end to end)
  or the linear head only (Sec. 3, p. 6). The interpolation itself optimises nothing.

### Training and compute

- End to end: head initialised from the zero-shot classifier; AdamW (β 0.9, 0.999, weight decay
  0.1), lr 3e-5 cosine with 500 warm-up steps, gradient clipping 1, 10 epochs, the largest batch
  that fits 8 GPUs (512 for ViT-B/16) (App. D.2, p. 46).
- Interpolating needs no training and no extra inference cost; trying another α needs no
  retraining (Sec. 3, p. 6, App. B, p. 21).

### Design choices

- Weight-space rather than output-space ensembling: similar curve at half the compute (C11).
- α = 0.5 as the default (C4).
- End-to-end rather than linear-probe fine-tuning as the second endpoint (C1).

## Assumptions

- A1: The pretrained model can classify the target task without training (CLIP-like zero-shot head)
  (Sec. 2, p. 5).
- A2: The fine-tuned model is initialised at the zero-shot weights, the head included, so the two
  stay connected by a low-loss linear path (Sec. 5.2, pp. 10–11, App. D.2, p. 46).
- A3: The task is image classification (Sec. 7, p. 12).
- A4: The shifts are natural ones, not synthetic or adversarial perturbations (Sec. 2, p. 4).
- A5: The zero-shot model, pretrained on large heterogeneous data, is itself robust to the shift
  (Sec. 1, p. 1, Sec. 2, p. 5).
- A6: Labelled training data from the reference distribution is available (Sec. 2, p. 4).

## Claims

- C1: With CLIP ViT-L/14@336, WiSE-FT at α = 0.5 (end to end) gets 86.8 on ImageNet and 76.9 on
  average over five shifts, against 86.2 and 68.6 for end-to-end fine-tuning, 85.2 and 72.6 for the
  authors' linear probe and 76.6 and 73.4 for zero-shot; the abstract's headline is 4 to 6 points
  more under shift than prior work with ImageNet up 1.6 points [A1, A2, A3, A4, A5, A6] (Abstract,
  Table 1, p. 7).
- C2: On ImageNet and the five shifts, the interpolated model is at least as accurate as the
  linear interpolation of the endpoints' accuracies for every α, and some α beats both endpoints
  [A1, A2, A3, A4] (Sec. 5.2, pp. 10–11, Fig. 6, p. 11).
- C3: On six further shifts, WiSE-FT at α = 0.5 gains 1.7 to 23.2 points over the fine-tuned model
  while losing at most 0.3 on the reference distribution; on the two video shifts the zero-shot
  model is still better than the ensemble [A1, A2, A3, A4, A5, A6] (Sec. 4, p. 6, Table 6, p. 27).
- C4: For CLIP ViT-B/16 and ViT-L/14@336, α = 0.5 is within 0.0 to 0.4 points of the best single α
  on the average of ImageNet and the shift average; on one dataset the gap reaches 2.4 points
  [A1, A2, A3, A4] (App. B, p. 21, Table 3, p. 22).
- C5: Moderate changes of learning rate or epochs change robustness a lot without showing on the
  reference set: for ViT-B/16 at 10 epochs, lr 3e-5 and 3e-6 differ by 0.3 points on ImageNet and
  as much as 8 under shift [A2, A3, A4, A5, A6] (Sec. 4, p. 7, Fig. 3, p. 8).
- C6: No varied fine-tuning hyperparameter (learning rate, epochs, optimiser, regulariser, early
  stopping) matches the WiSE-FT curve; only methods that average weights, WiSE-FT or an EMA of the
  iterates, reach it [A1, A2, A3, A4, A5, A6] (Sec. 4, p. 7, App. C.3.2, pp. 28–29).
- C7: At α = 0.5 WiSE-FT also raises reference accuracy over end-to-end fine-tuning on ImageNet,
  CIFAR-10, CIFAR-100, Cars, DTD, SUN397 and Food-101, by 0.6 to 2.8 points (a 4 to 49% cut in
  relative error, as the paper puts it) [A1, A2, A3, A6] (Sec. 4, p. 8, Table 2, p. 9).
- C8: BASIC-L at α = 0.5 gains 7.1 points over its fine-tuned model on the shift average and 0.4 on
  ImageNet [A1, A2, A3, A4, A5, A6] (Sec. 4, p. 8, Table 8, p. 37).
- C9: For ALIGN, BASIC-M and the JFT ViT-H/14, α = 0.5 also gains under shift but loses reference
  accuracy against end-to-end fine-tuning (by 1.9, 0.6 and 2.5 points); ViT-H at α = 0.8 gains 2.2
  under shift and stays within 0.2 on ImageNet [A1, A2, A3, A4, A5, A6] (Table 8, p. 37,
  Sec. 4, p. 8).
- C10: With k examples per class for a linear probe, at k = 1 the zero-shot model beats the probe
  and small α is best; larger k favours larger α, and the ensemble can improve on both
  [A1, A3, A6] (App. C.5, p. 31, Fig. 17, p. 33).
- C11: An output-space ensemble of the same two models traces a similar trade-off at twice the
  compute [A1, A2, A3, A4] (Fig. 10, p. 27, App. C.3.1, p. 27).
- C12: For linear probes, softmax ensembling matches WiSE-FT, while the regularised probes,
  distillation and regularising towards zero-shot mostly do worse
  [A1, A3, A4, A5, A6] (Fig. 13, p. 29, App. C.3.3, pp. 29–30).
- C13: On 16 images per class with CLIP ViT-B/16, end-to-end WiSE-FT beats CoOp on ImageNet and
  four shifts [A1, A2, A3, A4, A6] (Table 7, p. 30).
- C14: The zero-shot and linear-probe models make diverse predictions, far more than two probes
  trained on different halves of ImageNet, and each is more confident where it is better
  [A1, A3, A4, A5] (Sec. 5.1, pp. 9–10, Fig. 5, p. 10).
- C15: Output-ensembling zero-shot CLIP with an independently trained model also helps: with Noisy
  Student EfficientNet-B6 and -L2 it gains 13.6 and 6.9 points under shift without losing reference
  accuracy, as the paper's text states; its table shows
  small losses at α = 0.5 (see Limitations) [A1, A3, A4, A5] (App. C.8, p. 45, Table 13, p. 46).
- C16: If the model is linear in its parameters along the path between θ0 and θ1, the weight-space
  and output-space ensembles are identical [] (App. F, Prop. 1, p. 51).

## Implementation notes

- Zero-shot head: CLIP's learned temperature is folded into the text-embedding matrix, averaged
  over CLIP's 80 prompts (hand-written prompts for five datasets); image features stay
  normalised during fine-tuning (source: App. D.1-D.2, pp. 45–46).
- Interpolate every entry of the two state dicts, after checking the keys match
  (source: Alg. 1, p. 21).
- Code: https://github.com/mlfoundations/wise-ft (source: footnote on p. 1; not read).

## Limitations / open questions

- Image classification only; how to pick α for a given target distribution is left open
  (Sec. 7, pp. 12–13).
- The shape of the loss landscape behind C2 is not explained (Sec. 1, p. 3).
- Internal inconsistency: the abstract gives 0.8 to 3.3 points of gain over standard fine-tuning on
  seven datasets; those match Table 2's best-α row, while at α = 0.5 the gains are 0.6 to 2.8
  (Abstract, Table 2, p. 9).
- Internal inconsistency: the text says WiSE-FT beats CoOp on all five sets, but its linear-probe
  variant is 0.12 below CoOp on ImageNet-A (App. C.3.3, p. 30, Table 7, p. 30).
- Internal inconsistency: the text says the C15 gains come "without reducing performance on the
  reference dataset", which Table 13 does not show. B6's 13.6 points are the α = 0.5 row, where ImageNet goes from
  86.5 to 86.2. L2 gains 7.3 at α = 0.5 (ImageNet 88.3 to 87.4) and 6.8 at α = 0.4 (85.2); no row
  gives 6.9. The fixed α that loses nothing, 0.75, gains 10.6 (B6) and 5.0 (L2) (App. C.8, p. 45,
  Table 13, p. 46).
- Reader's note: the conclusion's "minimal or no loss" on the target distribution holds for CLIP
  and BASIC-L at α = 0.5, not for ALIGN or the JFT ViT-H (C9).

## Related

- related [[kumar2022finetuning]]: concurrent; fine-tunes a linear head first and then the whole
  network, against the same loss of robustness.
- related [[frankle2020connectivity]]: linear mode connectivity, which the paper offers as context
  for why interpolation works (C2).
- related [[dosovitskiy2021image]]: the ViT models and the JFT-pretrained ViT-H.
- related [[hinton2014distilling]]: distillation towards the zero-shot model is one of the
  alternatives compared (C12).
- related (our setting, untested): none concrete. We have no zero-shot model that already plays a
  game, and this is supervised classification. The nearest idea is interpolating a distilled or
  pretrained starting policy with its RL-fine-tuned weights and measuring both on held-out levels.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
