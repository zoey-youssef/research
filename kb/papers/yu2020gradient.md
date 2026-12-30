---
id: yu2020gradient
title: Gradient Surgery for Multi-Task Learning
authors: [Tianhe Yu, Saurabh Kumar, Abhishek Gupta, Sergey Levine, Karol Hausman, Chelsea Finn]
year: 2020
venue: NeurIPS 2020
url: https://arxiv.org/abs/2001.06782
arxiv: 2001.06782
doi:
pdf_sha256: 4b960b81a001f376e8cb551c61c5578129dd99a9d1ff147be5ea56b9e578cbdf
tags: [multi-task, pcgrad, gradient-conflict, sac, meta-world]
area: rl-algorithms
area2: training-tuning
status: read
read: 2026-12-30
---

# Gradient Surgery for Multi-Task Learning

## TL;DR

PCGrad projects a task gradient off any other task's gradient that points against it. It raises
20-task CIFAR-100 accuracy from 67.7% to 71% and improves multi-task SAC on Meta-World a lot, at
more training time and GPU memory.

## Problem

Training one network on many tasks is often worse and less data-efficient than training them
separately (Sec. 1, p. 1). The paper blames a "tragic triad": conflicting gradients together with
large differences in gradient size and high curvature (Sec. 2.2, p. 3).

## Method

### Setup

- A model conditioned on a task encoding z, with one loss per task (Sec. 2.1, p. 2).
- Supervised: MultiMNIST, CityScapes, CelebA (40 tasks), CIFAR-100 (20 tasks), NYUv2 (3 tasks)
  (Sec. 5.1, pp. 6-7).
- RL: Meta-World MT10 and MT50 with SAC, and goal-conditioned pushing (Sec. 5.2, p. 8,
  App. F, p. 22).

### Architecture and sizes

- RL: actor and critic are 6-layer fully connected networks with 160 (MT10), 300 (MT50) or 200
  (goal-conditioned) units per layer (App. J.2, pp. 24-25).
- CIFAR-100: 3 convolutions of 160 3x3 filters and 2 fully connected layers of 320; NYUv2 uses a
  SegNet backbone (App. J.1, p. 24).

### Objective

- PCGrad (Alg. 1): for each task i, visit the other tasks j in random order; if g_i · g_j < 0, set
  g_i to g_i − (g_i · g_j / ‖g_j‖²) g_j. The update is the sum of the altered gradients, passed to
  any optimiser (Sec. 2.3, pp. 3-4). No new hyperparameters (Sec. 5, p. 6).
- Only shared parameters are altered (Sec. 3, p. 5, App. C, p. 21).
- RL: applied to both SAC critic and actor gradients; entropy temperature learned per task
  (App. C, p. 21).

### Training and compute

- RL: each collection step gathers 600 samples per task into per-task replay buffers; each
  training step samples 128 per task (App. C, p. 21, App. J.2, pp. 25-26).
- Supervised: within 12 h with PCGrad and 8 h without on a TITAN RTX (App. J.1, p. 24). Times and memory: C19 (RL), C20 (supervised).

### Design choices

- Project only conflicting pairs, leaving positive ones to share (C14).
- Change direction and magnitude together (C13).
- Random task order (C15).

## Assumptions

- A1: The tasks share parameters and each task's gradient can be computed separately (Sec. 3, p. 5).
- A2: Two convex, differentiable losses, a Lipschitz gradient and step size at most 1/L
  (Sec. 2.4, p. 4).
- A3: Off-policy SAC with a replay buffer per task and an equal amount of data per task in each
  batch (App. C, p. 21).
- A4: The network is told which task it is on, as a one-hot or goal encoding (Sec. 2.1, p. 2).
- A5: The RL tasks share one simulated table-top arm (App. J.2, p. 25).
- A6: The RL inputs are low-dimensional states read by fully connected networks, not images
  (reader's inference, App. J.2, p. 24).

## Claims

- C1: For two convex tasks, PCGrad with step size at most 1/L converges either to the optimum of
  the summed loss or to a point where the two gradients are exactly opposed [A1, A2] (Thm. 1, p. 4).
- C2: For two differentiable losses whose summed gradient is Lipschitz, one PCGrad step ends at a
  loss no higher than a plain step when the gradients conflict enough relative to their magnitude
  similarity, the curvature along the joint gradient is high enough and the step is large enough
  [A1] (Thm. 2, p. 5).
- C3: On 20-task CIFAR-100, a shared network with PCGrad reaches 71% against 67.7% for separate
  networks; adding PCGrad to routing networks raises 74.7% to 77.5% [A1, A4] (Table 2, p. 7).
- C4: On CelebA (40 attribute tasks) PCGrad's average error is 8.69 against 8.95 for Sener and
  Koltun [A1] (Table 3, p. 7).
- C5: On MultiMNIST PCGrad beats Sener and Koltun by 0.13 (left digit) and 0.55 (right digit)
  points [A1] (Table 4, p. 22, App. E, p. 21).
- C6: On NYUv2, MTAN with PCGrad has the best score among the compared methods in 8 of 9 metrics
  [A1] (Table 1, Sec. 5.1, pp. 7-8).
- C7: On CityScapes, MTAN with PCGrad beats equal-weighted MTAN in 3 of 4 scores (not depth
  absolute error) [A1] (Table 5, p. 22).
- C8: On NYUv2, adding PCGrad to Cross-Stitch and to Dense improves all four reported metrics
  [A1] (Table 6, p. 24).
- C9: On NYUv2, PCGrad trains at a similar rate to MTAN but has lower validation loss on 2 of 3
  tasks; the authors read its supervised effect as regularisation, unlike in RL [A1]
  (App. B, p. 20).
- C10: SAC with PCGrad learns all 10 MT10 tasks and about 70% of the 50 MT50 tasks
  [A1, A3, A4, A5, A6] (Sec. 5.2, Fig. 3, p. 8).
- C11: A single SAC policy and a multi-head SAC policy each acquire under half the skills in MT10
  and MT50 [A1, A3, A4, A5, A6] (Sec. 5.2, Fig. 3, p. 8).
- C12: Independent SAC agents reach the same level (all of MT10, 70% of MT50) but need about 2M
  and 15M more samples than SAC with PCGrad [A1, A3, A4, A5, A6] (Sec. 5.2, p. 8).
- C13: On MT10, applying only PCGrad's direction change or only its magnitude change does worse
  than both together, magnitude-only much worse and comparable to GradNorm
  [A1, A3, A4, A5, A6] (Sec. 5.2, Fig. 3, p. 8).
- C14: On MT10, PCGrad far outperforms regularising task-gradient cosines towards 0
  [A1, A3, A4, A5, A6] (App. G, Fig. 7, pp. 22-23).
- C15: On MT50, a random task order in PCGrad does significantly better than a fixed order
  [A1, A3, A4, A5, A6] (App. H, Fig. 8, pp. 23-24).
- C16: On MT10, multi-head SAC with PCGrad far outperforms multi-head SAC alone
  [A1, A3, A4, A5, A6] (App. I, Fig. 9, p. 23, p. 25).
- C17: In goal-conditioned pushing, SAC with PCGrad gets closer to the goal and learns with less
  data than SAC [A1, A3, A4, A5, A6] (App. F, Fig. 6, pp. 22-23).
- C18: On two Meta-World tasks, the theorem's conflict condition and an implication of its
  curvature condition hold in most conflicting iterations while the second task gives no reward,
  and hold less often once PCGrad starts to solve it [A1, A3, A4, A5, A6]
  (Sec. 5.3, Fig. 4, p. 9).
- C19: PCGrad with SAC converges in 1 day (MT10, 5M steps) and 5 days (MT50, 20M) against 12 h and
  3 days for SAC, using 1 GB and 6 GB of GPU memory against 0.5 and 3 GB [A1, A3, A5, A6]
  (App. J.2, p. 25).
- C20: In the supervised experiments PCGrad converges within 12 h against 8 h without it on a
  TITAN RTX, and uses at most 10 GB of GPU memory against 6 GB [A1] (App. J.1, p. 24).

## Implementation notes

- Algorithm 1 needs one backward pass per task to get g_k before projecting (source: Alg. 1, p. 4).
- Cosines between all task pairs are computed from stored gradients, without further backward
  passes (source: Sec. 3, p. 5).
- Code (source: authors' code https://github.com/tianheyu927/PCGrad, commit not recorded).

## Limitations / open questions

- Theorem 1 covers convex two-task losses, and slow convergence is possible when the cosine stays
  near −1 (Sec. 2.4, p. 4).
- Table 5's caption gives PCGrad+MTAN the best segmentation scores, but in the full Table 7 MTAN
  with uncertainty weights has the higher mIoU (53.86 against 53.59) (p. 22, p. 26).
- The NYUv2 row for PCGrad uses uncertainty weights and the CityScapes one equal weights
  (Table 1, p. 7, Table 5, p. 22).
- Open question: nothing is tested from pixels or with an on-policy method. Sec. 3 says it applies
  to policy gradients, but the RL experiments use SAC only (p. 5, p. 20).

## Related

- related [[hessel2019popart]]: handles task imbalance in multi-game Atari by normalising value
  targets, not gradients.
- related [[teh2017distral]]: multi-task RL through distillation from task policies, the other
  route the introduction names.
- related [[parisotto2016actor]]: distils several game teachers into one network instead of
  training jointly from reward.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
