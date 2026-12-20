---
id: huang2026accelerating
title: Accelerating Neural Network Training with Augmented Koopman Dynamics
authors: [Jingyi Huang, Keyan Miao, Kostas Margellos, Paul Goulart]
year: 2026
venue: NeurIPS 2026 poster
url: https://arxiv.org/abs/2612.18399
arxiv: 2612.18399
doi:
pdf_sha256: 9f6b7a9597c39029f8f5bb43906459e4781b8307a34608a7004108636bddb9c4
tags: [koopman, dmd, training-acceleration, optimisers, adam, dynamical-systems]
area: maths-foundations
area2: training-tuning
status: read
read: 2026-12-20
---

# Accelerating Neural Network Training with Augmented Koopman Dynamics

<!-- arXiv v1, 11 Dec 2026, read as the arXiv PDF (its p. 1 footer names NeurIPS 2026, authors listed).
Venue from the NeurIPS 2026 virtual papers page (neurips.cc/virtual/2026/papers.html, poster 149064, exact
title match), docs/intake.md "Venue lookup" source 4. -->

## TL;DR

Fits a linear Koopman/DMD model to strided snapshots of parameters plus optimiser state (Adam moments)
to jump past backprop steps; a safeguard keeps a jump only if it lowers the loss on a fresh mini-batch.
Reports 11-61% shorter time-to-target on MNIST, CIFAR-10, ResNet-50/ImageNet.

## Problem

Training cost is dominated by repeated backpropagation. Earlier Koopman/DMD accelerators fit a linear
model to the parameter trajectory alone (Intro, p. 2). The paper argues that this fits adaptive
optimisers poorly: parameters are not a closed Markov state when updates depend on momentum or
moment estimates, mini-batch noise makes one-step fits unreliable, and dense snapshot histories cost
memory (Sec. 1, p. 2). In its Fig. 1 the parameter-only baseline (Dogra and Redman 2020) goes unstable
after prediction on CIFAR-10 / AlexNet / Adam (p. 2).

## Method

### Setup

- Input: any network and optimiser; output: the trained network. Training is a map on the augmented
  state x_t = (θ_t, s_t), with s_t the optimiser state (Adam: m_t, v_t, so x_t is 3N-dimensional)
  (Eq. 10-12, Sec. 3.2, p. 5).
- Training alternates warm-up, a data-collection window [t1, t2] with standard updates, then one
  Koopman prediction phase (Alg. 1, p. 7). Koopman steps can cover only a subset of parameters
  (Alg. 1, p. 7).

### Architecture and sizes

- Strided multi-step operator K_d with x_{t+d} ≈ K_d x_t, from snapshots every d optimiser steps
  (Eq. 15, 18-19, Sec. 3.3, p. 6). Fitted by ridge-regularised DMD (Eq. 20, p. 6).
- Rollout x̂_{h+1} = K_d x̂_h to horizon H, parameters read by the projection P_θ (Eq. 22-23, p. 6).
- Safeguard: candidates θ̂_0..θ̂_H (θ̂_0 is the current iterate) are scored on a fresh random
  mini-batch of the training set, and the lowest-loss one is kept, ties to the shortest horizon
  (Eq. 24, Sec. 3.4, p. 6; App. A.4, pp. 15-16). Training then resumes from it.
- Settings: MNIST d=8, H=100, d_eval=10, λ=1e-4, 500 safeguard samples; CIFAR-10 d=2 (ConvNet) or 4
  (AlexNet), H=50, d_eval=5, λ=1e-3; ImageNet d=100, H=20, d_eval=2, λ=1e-3, 5000 safeguard samples
  (App. B, pp. 19-20).

### Objective

- DMD least squares plus a ridge term, ||G' - K_d G||_F^2 + λ||K_d||_F^2 (Eq. 20, p. 6). No other
  loss; the safeguard loss is the mean training loss on the safeguard mini-batch (App. A.4, p. 16).

### Training and compute

- MNIST: 22 epochs, batch 64; CIFAR-10: 40 epochs, batch 128; ResNet-50 on ImageNet-1K: 65 epochs,
  batch 128, SGD momentum 0.9, lr 0.05, snapshots over a three-epoch window (App. B, pp. 19-20).
- One RTX 4090 for the profiling runs (App. A.5, p. 16; App. B, p. 18).
- Reported wall-clock includes snapshot collection, fitting and safeguard evaluation (Sec. 4, p. 8).

### Design choices

- Augmenting the state with optimiser state lets prediction be accepted at all under Adam (C5).
- Striding cuts snapshot memory by d and raises acceptance (C5, C6).
- Ridge DMD cuts fitting time (C5). The safeguard gives the convergence guarantee (C4).

## Assumptions

- A1: Optimiser state is part of the dynamics and is given as a vector the same size as the parameters
  (Adam: m, v), so the augmented state is 3N-dimensional (Sec. 3.2, p. 5).
- A2: Koopman estimation is applied to the full parameter vector, or to a chosen subset with the rest
  frozen during the prediction phase (Alg. 1, p. 7).
- A3: The convergence argument uses full-batch gradient descent with a fixed step η ≤ 1/L on an
  L-smooth objective bounded below, and a safeguard loss equal to that objective (App. A.3, p. 14).
- A4: Image classification on MNIST, CIFAR-10 and ImageNet-1K with the listed small architectures and
  ResNet-50, trained on RTX 4090 GPUs (profiling on a single one) (Sec. 4, p. 8, App. B, p. 18).
- A5: The time-to-target metrics use the standard optimiser's own best training loss or best test
  accuracy as the target, and "not reached" targets get no reduction (Sec. 4, p. 8, p. 9).
- A6: Speed-ups are single runs unless a multi-seed table says otherwise; the paper does not state the run
  count of Tables 1, 2 and 5 (reader's inference, Table 1, p. 8, Table 6, p. 18).

## Claims

- C1: Across four MNIST and CIFAR-10 settings (FCN/AdamW, FCN-dropout/Adam, ConvNet/AdamW, AlexNet/Adam), the method reaches the optimiser's best training loss 24.1%, 29.1%, 38.6% and 30.8%
  sooner and its best test accuracy 11.4%, 56.4%, 32.9% and 25.4% sooner, including all Koopman
  overhead; the parameter-only baseline reaches the target in only two of the eight cases (ConvNet,
  both targets, taking 266.081 s and 257.989 s) [A4, A5, A6] (Table 1, p. 8).
- C2: On MNIST with other optimisers (Table 2) reductions in training-loss and test-accuracy time are
  SGD (FCN) 15.7% and not reached, AdamW (FCN) 11.4% and 26.0%, Adam (FCN) not reached and 17.2%,
  AdaDelta (FCN-dropout) 60.7% and 53.6%, Adam (FCN-dropout) 29.1% and 56.4%, AdamW (FCN-dropout)
  21.7% and 38.9%; the baseline reaches a target only for AdaDelta (66.352 s, 47.881 s)
  [A4, A5, A6] (Table 2, p. 8, Sec. 4.1, p. 9).
- C3: Applied to a subset of ResNet-50 parameters on ImageNet-1K with SGD momentum, the method reaches
  the optimiser's best loss in 41199 s against 64250 s (35.88% less) and its best top-1 and top-5
  accuracy in 41425 s against 62290 s (33.50% less); the net peak GPU overhead is 15 MB (5755.23 to
  5770.23 MB) and one acceleration process takes 62.19 s, of which safeguard evaluation is 59.24 s
  [A2, A4, A5, A6] (Table 3, p. 9, Table 4, p. 10).
- C4: Under the A3 conditions, one full Koopman process (collection plus safeguarded prediction)
  cannot raise the objective, whatever the operator's accuracy, so the method converges to
  first-order stationarity (the gradient norm tends to zero) [A3] (App. A.3, pp. 14-15).
- C5: In a cumulative ablation (MNIST, FCN-dropout, Adam) the parameter-only baseline stops
  early from numerical instability in DMD fitting (94.04% accuracy, 4 attempts); adding the
  safeguard gives 98.25% accuracy in 157.23 s with 0% of attempts accepted; adding optimiser state,
  98.21% in 136.49 s (16.7% accepted); adding striding, 98.31% in 123.27 s (66.7%); adding ridge
  DMD, 98.27% in 111.82 s (83.3%) [A4, A6] (Table 5, p. 17).
- C6: Over five seeds the mean ± std runtime reductions are 36.51 ± 1.99% (loss) and 38.71 ± 12.71%
  (accuracy) for ConvNet/AdamW, and 15.40 ± 4.69% and 33.71 ± 17.80% for FCN-dropout/Adam, where
  the baseline reached the target in only 2 of 5 runs [A4, A5] (Table 6, p. 18).
- C7: Snapshot stride d on MNIST (three seeds) leaves test accuracy at 98.0-98.1% for d = 1 to 16,
  divides CPU snapshot memory from 1772.96 MB (d=1) to 110.81 MB (d=16), and gives the shortest
  runtime at d=8 (113.2 s against 149.6 s at d=1) [A4] (Table 9, p. 19, App. A.8, p. 18).
- C8: Final performance holds up: at the same number of standard optimiser updates the method often has lower
  training loss and higher test accuracy; on MNIST FCN-dropout with Adam it reaches the optimiser's best
  loss in 3104 steps (30.9% fewer) and best accuracy in 5898 steps (57.2% fewer); FCN with SGD tops out at
  98.22% against the optimiser's 98.23%, and FCN with Adam reaches the optimiser's best accuracy 17.2% sooner
  and then exceeds it [A4, A5, A6] (Sec. 4.1, p. 9, Fig. 3, p. 8)
- C9: At full state, memory overhead is large: CIFAR-10 ConvNet (about 3.85M parameters, AdamW) needs
  5622 MB extra peak GPU memory (1090 MB to 6712 MB) and 11.6 GB CPU for snapshots; MNIST
  FCN-dropout needs 253.52 MB extra GPU and 110.81 MB CPU [A1, A4] (Table 7, p. 18, App. B.2, p. 19).

## Implementation notes

- Snapshots are kept as NumPy arrays in CPU memory; GPU memory is measured with
  `torch.cuda.max_memory_allocated()` (source: App. A.5, p. 16).
- Candidate horizons are evaluated every d_eval steps, not at every horizon (source: App. A.7, p. 18).
- The safeguard mini-batch is drawn after the candidates are generated, and anew for each process
  (source: App. A.4, pp. 15-16).
- Code is linked from the paper as "Accelerating-NN-Training-with-Augmented-Koopman"; no URL or commit
  is printed in the text layer (source: Sec. 4, p. 8).
- The warm-up length t_s, the window [t1, t2] and the number of Koopman attempts per run are only
  partly given: three-epoch windows, 3-6 attempts (source: App. B, pp. 19-20; Table 8, p. 18).
- The rollout is a repeated K_d application, O(B H n_b^2) for operator size n_b (source: App. A.2, p. 14).

## Limitations / open questions

- Scaling to very large models needs structured or low-rank operator estimation; the method also
  depends on heuristics for when to invoke Koopman steps (Sec. 5, p. 10).
- The ImageNet run does not remove the state-dimension scalability trade-off; it applies Koopman to a
  subset of parameters (Sec. 4.1, p. 9).
- Run counts for Tables 1, 2 and 5 are not stated (probably single runs). In the five-seed table the FCN-dropout/Adam reduction
  is 15.40% (loss) and 33.71% (accuracy), against 29.1% and 56.4% in Table 1 (Table 1, p. 8; Table 6,
  p. 18). Reader's note: the single-run figures look optimistic, and the spread is wide.
- Inconsistency: Table 8 lists d_eval=5 and H=50 for MNIST FCN-dropout, while App. B.1 gives d_eval=10
  and H=100 for MNIST (Table 8, p. 18; App. B.1, p. 19).
- CIFAR-10 AlexNet test accuracy is measured after training, so its runtime excludes evaluation, and
  absolute runtimes across settings are not comparable (Sec. 4.1, p. 9).
- The convergence result (C4) is for full-batch gradient descent with the safeguard on the full
  objective; the experiments use mini-batch optimisers and a 500-5000 sample safeguard batch, which
  the proof does not cover (App. A.3, p. 14; App. A.4, p. 16). Reader's note.
- Open question: the target is each optimiser's own best loss or accuracy; does the speed-up hold at
  matched held-out accuracy under a tuned learning-rate schedule?
- Open question: does the safeguard's cost (59.24 s of the 62.19 s per process at ImageNet scale)
  shrink with a smaller safeguard set without losing acceptance?

## Related

- related [[tang2026koopman]]: also a Koopman-operator paper (spectral theory and learning on
  Banach spaces); this one uses plain DMD with a ridge term, so only the framework is shared.
- related (our setting, untested): the safeguarded-jump idea (accept a predicted state only if a fresh
  batch's loss is lower than the current iterate's) could be tried on our policy-training runs'
  optimiser dynamics; nothing here is tested on RL or on our setup.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
