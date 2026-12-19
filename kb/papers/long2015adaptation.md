---
id: long2015adaptation
title: "Learning Transferable Features with Deep Adaptation Networks"
authors: [Mingsheng Long, Yue Cao, Jianmin Wang, Michael I. Jordan]
year: 2015
venue: ICML 2015 conference paper (read as arXiv v2)
url: https://arxiv.org/abs/1502.02791
arxiv: 1502.02791
doi:
pdf_sha256: 323ee48f44cff160c834a49330c6e3afa1f17d54530f9cc758bc7551761e5dee
tags: [domain-adaptation, unsupervised-domain-adaptation, maximum-mean-discrepancy, multi-kernel, fine-tuning, alexnet, office-31]
area: cross-domain-transfer
area2: representation-learning
status: read
read: 2026-12-19
---

# Learning Transferable Features with Deep Adaptation Networks

<!-- Read from arXiv v2 (2015-05-27), 9 PDF pages, all read (p. 9 is acknowledgments and
references). Figure 3 values are read off a 360 dpi crop. -->

## TL;DR

DAN fine-tunes AlexNet on a labeled source while matching source and target in the three FC layers
with a multi-kernel MMD penalty, estimated in linear time. It averages 72.9% on Office-31 (plain
AlexNet 70.1%, DDC 70.6%) and 87.3% on Office-10 + Caltech-10 (84.0%, 84.6%).

## Problem

Deep features move from general to task-specific with depth, so their transferability drops in the
higher layers as the domain discrepancy grows (Sec. 1, pp. 1-2). The earlier deep method DDC adapts
one layer with a single-kernel MMD whose cost is quadratic (Sec. 2, p. 2).

## Method

### Setup

- n_s labeled source and n_t unlabeled target examples, from distributions p and q; learn a
  classifier with low target risk. Semi-supervised variant: a few labeled target examples
  (Sec. 3, p. 3).

### Architecture and sizes

- AlexNet (conv1-conv5, fc6-fc8) from Caffe, pretrained on ImageNet 2012. conv1-conv3 frozen,
  conv4-conv5 and fc6-fc7 fine-tuned, fc8 trained from scratch (Fig. 1, p. 3, Sec. 4.1, p. 6).
- The MMD penalty applies to the hidden representations of fc6, fc7 and fc8 (l1 = 6, l2 = 8)
  (Sec. 3.1, p. 4).
- Kernel: a convex combination of m Gaussian kernels with bandwidths from 2^-8 γ to 2^8 γ in
  steps of a factor 2^(1/2), γ the median pairwise distance (Eq. 2, p. 3, Sec. 4.1, p. 6).

### Objective

- min over Θ: mean cross-entropy on labeled examples + λ Σ_{l=6..8} d_k²(D_s^l, D_t^l), λ > 0
  (Eq. 4, p. 4). d_k² is the squared distance between the two mean embeddings in the kernel's
  RKHS (Eq. 1, p. 3).
- Linear-time unbiased estimate of d_k² over quadruples (two source, two target points)
  (Sec. 3.2, p. 4).
- Kernel weights β maximise d_k² σ_k^-2 as printed (σ_k² the estimation variance), solved as a
  quadratic program with regulariser ε = 1e-3, alternating with SGD on Θ (Eq. 7-8, p. 5).

### Training and compute

- SGD, momentum 0.9, Caffe's learning-rate annealing; base rate cross-validated between 1e-5 and
  1e-2 in steps of a factor 10^(1/2); fc8 at 10 times the base rate (Sec. 4.1, p. 6).
- λ chosen on a validation set of source-labeled and target-unlabeled examples from the source
  classifier's and the two-sample classifier's test errors (p. 6).
- Batch size, iteration count, hardware and time: not stated.

### Design choices

- Adapt several layers, not one, because fc6-fc8 are all task-specific (Sec. 3.1, p. 4; C8).
- Several kernels, not one, because the test power depends on the kernel (p. 4; C7).
- Freeze conv1-conv3, fine-tune conv4-conv5, because the lower features are general and the
  datasets small (Sec. 3.1, p. 4, Sec. 4.1, p. 6). No ablation.
- Linear-time estimator for mini-batch SGD (Sec. 3.2, p. 4; C10).

## Assumptions

- A1: Unsupervised domain adaptation: labeled source and unlabeled target examples are both available in training (Sec. 3, p. 3)
- A2: Source and target share one set of classes (reader's inference, Sec. 4.1, p. 6)
- A3: Some hypothesis has low risk on both domains; the bound's constant includes that ideal hypothesis's risk (Sec. 3.3, p. 5)
- A4: Matching feature distributions across the adapted layers and classifier also aligns the class-conditional distributions; the paper says it "could essentially bridge" both (Sec. 3.1, p. 4)
- A5: The network starts from an ImageNet-pretrained AlexNet whose lower layers already transfer (Sec. 3.1, pp. 3-4)
- A6: The tasks are object classification on small image datasets, Office-31 (31 classes, 4,652 images) and Office-10 + Caltech-10 (10 shared classes) (Sec. 4.1, p. 6)
- A7: Hyperparameters are chosen without target labels: λ on source-labeled and target-unlabeled validation data (Sec. 4.1, p. 6)
- A8: The classic protocol randomly down-samples the source examples; its semi-supervised variant also adds 3 labeled target examples per class (Sec. 4.1, p. 6)
- A9: The bound takes the two-sample hypothesis to be a kernel (Parzen window) classifier (Sec. 3.3, Eq. 11, p. 5)

## Claims

- C1: Office-31, unsupervised, averaged over six transfer tasks: DAN 72.9% against AlexNet fine-tuned on source 70.1%, LapCNN 69.5% and DDC 70.6%; DAN is the best method on five of the six tasks (LapCNN has 99.1 against 99.0 on W→D) [A1, A2, A4, A5, A6, A7] (Table 1, p. 7).
- C2: On the hard shift Amazon→Webcam, DAN reaches 68.5±0.4% against 61.6±0.5% for the source-fine-tuned AlexNet and 61.8±0.4% for DDC; on the similar pairs D→W and W→D it is about on par (96.0 and 99.0 against 95.4 and 99.0 for AlexNet) [A1, A2, A4, A5, A6, A7] (Table 1, p. 7, Sec. 4.2, p. 6).
- C3: Office-10 + Caltech-10, unsupervised, averaged over six tasks: DAN 87.3% against AlexNet 84.0%, LapCNN 83.9% and DDC 84.6%; DAN is the best on five of the six (LapCNN has 92.1 against 92.0 on C→A) [A1, A2, A4, A5, A6, A7] (Table 2, p. 7).
- C4: Under the classic protocol on A→W, D→W and W→D, DAN averages 84.9% against DDC's 81.2% unsupervised, and 93.1% against 91.9% semi-supervised [A1, A2, A4, A5, A6, A8] (Table 3, p. 7).
- C5: The deep methods beat the shallow transfer methods by a large margin: Office-31 averages are 27.3% (TCA) and 27.8% (GFK) against 70.1% for plain fine-tuned AlexNet [A1, A2, A5, A6] (Table 1, p. 7, Sec. 4.2, p. 6).
- C6: Semi-supervised LapCNN gives no improvement over the plain CNN (69.5 against 70.1 on Office-31, 83.9 against 84.0 on Office-10 + Caltech-10) [A1, A2, A5, A6] (Table 1, Table 2, p. 7).
- C7: Multi-kernel MMD on a single layer beats DDC's single-kernel adaptation: averages of fc7-only and fc8-only DAN are 71.1 and 71.3 (Office-31) and 85.4 and 86.4 (Office-10 + Caltech-10), against DDC's 70.6 and 84.6 [A1, A2, A4, A5, A6, A7] (Table 1, Table 2, p. 7, Sec. 4.2, pp. 6-7).
- C8: Adapting all three FC layers with several kernels does best: full DAN 72.9 and 87.3, against the single-kernel three-layer variant 71.5 and 85.5 and the single-layer multi-kernel variants of C7 [A1, A2, A4, A5, A6, A7] (Table 1, Table 2, p. 7, Sec. 4.2, p. 7).
- C9: The expected target risk is at most the source risk plus twice the MK-MMD between the domains plus a constant for the hypothesis space's complexity and the risk of an ideal hypothesis on both domains [A1, A2, A3, A9] (Thm. 1, Eq. 9, p. 5).
- C10: The linear-time unbiased estimate of MK-MMD costs O(n) rather than O(n²), so it works with mini-batch SGD [] (Sec. 3.2, p. 4).
- C11: In t-SNE plots of C→W, target points are better separated by class and the classes better aligned with the source under DAN features than under DDC features [A1, A2, A4, A5, A6] (Fig. 2, p. 8, Sec. 4.3, p. 8).
- C12: The proxy A-distance (kernel SVM domain classifier) is larger on both CNN and DAN features than on raw inputs, and smaller on DAN than on CNN features; read off Fig. 3a (A-distance axis), about 1.53, 1.97 and 1.71 for raw, CNN and DAN on A→W and 1.61, 1.88 and 1.73 on C→W [A1, A2, A5, A6] (Fig. 3a, Sec. 4.3, p. 8).
- C13: Accuracy against λ in {0.1, 0.4, 0.7, 1, 1.4, 1.7, 2} on A→W and C→W rises then falls, peaking at λ = 1 (read off Fig. 3b, accuracy axis; on C→W at λ = 0.1 it is below the best baseline) [A1, A2, A5, A6] (Fig. 3b, Sec. 4.3, p. 8).
- C14: DDC computes MMD within each mini-batch, a biased estimate that leads to lower adaptation accuracy [A1, A2, A5, A6] (Sec. 4.2, p. 7).

## Implementation notes

- Base learning rate and λ are selected per task; the selected values are not reported (source: Sec. 4.1, p. 6).
- The bandwidth range in steps of a factor 2^(1/2) gives 33 kernels (source: assumption: reader's count from Sec. 4.1, p. 6).
- The labeled examples in each quadruple are the two source points in the unsupervised case (source: Sec. 3.2, p. 5).

## Limitations / open questions

- Adaptation is applied only to the FC layers; the boundary between general and specific layers, and adapting convolutional layers, are left as future work (Sec. 5, p. 8).
- The ablation changes one thing at a time only partly: DDC also differs from the DAN variants in its extra adaptation layer and biased estimator (Sec. 4.1, p. 6, Sec. 4.2, p. 7).
- The bound holds for a kernel two-sample (Parzen window) classifier, and its constant hides the ideal joint risk, which can't be measured without target labels (Sec. 3.3, p. 5; the last point is the reader's).
- Internal inconsistency (reader's observation): Eq. 7 divides d_k² by the variance σ_k², while the quadratic program of Eq. 8 corresponds to dividing by the standard deviation (p. 5).
- Open question: with many domains, is pairwise MMD to one source enough, and how do the costs scale?

## Related

- uses [[krizhevsky2012imagenet]]: DAN fine-tunes the ImageNet-pretrained AlexNet.
- related [[ganin2016domain]]: the adversarial alternative for measuring and reducing domain discrepancy; it reports these Office-31 numbers as a baseline.
- related [[bendavid2010theory]]: the H-divergence bound the analysis starts from, with the joint-error term that A3 needs small.
- related [[johansson2019support]]: argues invariance objectives can raise the joint error, and shows RBF-kernel MMD ranking two adaptation problems wrongly.
- related [[mansour2009domain]]: domain-adaptation bounds that the analysis cites for the source-risk-plus-discrepancy form.
- related [[zhao2019invariant]]: shows that matching marginals can force target error up when label distributions differ, which A4 assumes away.
- related (our setting, untested): an MMD penalty between frame features of two looks of one game is a discriminator-free alignment loss to compare with an adversarial one; none of the paper's tasks involve control.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
