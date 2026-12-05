---
id: anil2022path
title: Path Independent Equilibrium Models Can Better Exploit Test-Time Computation
authors: [Cem Anil, Ashwini Pokle, Kaiqu Liang, Johannes Treutlein, Yuhuai Wu, Shaojie Bai, Zico Kolter, Roger Grosse]
year: 2022
venue: NeurIPS 2022
url: https://arxiv.org/abs/2211.09961
arxiv: 2211.09961
doi:
pdf_sha256: baa84cb5fcea897439258b4e37e33e4ef994667fa4b90a6fe44f1aba2f66b44a
tags: [deep-equilibrium, path-independence, test-time-compute, extrapolation, fixed-point, truncated-bptt, latent-reasoning]
area: generalization
area2: memory
status: read
read: 2026-12-05
---

# Path Independent Equilibrium Models Can Better Exploit Test-Time Computation

## TL;DR

Weight-tied, input-injected networks that end in the same state whatever their initial state ("path
independent") are the ones that gain from more test iterations on harder problems; training with
random initial states or depths promotes this, and a cosine "AA score" measures it without labels.

## Problem

Some equilibrium and recurrent models improve with more inference compute on harder instances and
others do not; what decides it was unclear (Sec. 1, pp. 1-2).

## Method

- Equilibrium model here: any net solving z* = f(x, z*), whether trained by implicit gradients or by
  unrolled backpropagation (Sec. 2, footnote 3, pp. 2-4).
- Path independence: the iteration reaches the same limiting behaviour (fixed point or limit cycle)
  from any initial state (Sec. 4, p. 4).
- AA score: solve from the training initialisation, then again from the final state of a different
  input in the batch; average the cosine similarity of the two results (Alg. 1, Sec. 4.2, p. 6).
- Hypothesis: of models that fit the training distribution, path-independent ones exploit more test
  iterations better (Sec. 1, Sec. 4, p. 2, p. 5).
- Interventions: mixed initialisation (half zeros, half Gaussian noise), randomised forward depth,
  and a penalty on alignment of fixed points from different noise (Sec. 6, p. 8; App. B.6.1, p. 21).
- Tasks: prefix sums (train 32 bits), mazes (train 9×9); appendix: blurry MNIST, matrix inversion,
  edge copy (Sec. 3, p. 4; App. H-J, pp. 25-29).

## Assumptions

- A1: The cell is weight-tied (Sec. 4.1, p. 5).
- A2: The input is injected at every application (Sec. 4.1, p. 5).
- A3: The model fits the training distribution (Sec. 1, p. 2).
- A4: Harder instances need more iterations, as in scale-type difficulty (Sec. 3, p. 4).
- A5: Main results rest on 1D and 2D convolutional ResNet cells on prefix sums and mazes
  (App. B.1, App. B.2, App. C, pp. 17-18, p. 21).
- A6: The test iteration budget is large, far above the training depth (Sec. 5, App. D, p. 7, p. 22).
- A7: The input is fixed while the solver runs (reader's inference, Sec. 4, p. 4).

## Claims

- C1: Weight tying and input injection are both necessary for a model to be path independent while
  using its input [A3] (Sec. 4.1, p. 5).
- C2: Equilibrium and progressive nets trained on 9×9 mazes generalise to 13-59 far better than a
  non-weight-tied, non-injected net; more inference depth consistently improves performance,
  especially on harder instances (on prefix sums, Fig. 2b shows this for high-AA models, while
  low-AA ones decay) [A1, A2, A4, A5, A6] (Sec. 3, Fig. 2a, Fig. 2b, pp. 4-5).
- C3: AA score correlates strongly with accuracy on a mix of in- and out-of-distribution data when
  inference depth is large enough, across solvers, gradient estimators, weight norm, depth and (on
  prefix sums only) learning rate [A1, A2, A4, A5, A6] (Sec. 5, Fig. 4, p. 7).
- C4: Models that are not path independent degrade in distribution at deeper inference and
  generalise poorly to harder instances [A1, A2, A4, A5] (Sec. 5, p. 7).
- C5: Adversarial initial states move low-AA networks but not high-AA ones: maze AA 0.32 → 0.09,
  accuracy 87.12% → 0%; prefix sum AA 0.62 → 0.18, 66.66% → 0%; path-independent nets stay at 100%
  [A1, A2, A5] (Table 1, p. 7).
- C6: Mixed initialisation and randomised depth raise AA scores and in- and out-of-distribution
  accuracy on prefix sums (12 retrained unroll+backprop networks)
  [A1, A2, A4, A5, A6] (Sec. 6.1, Fig. 3, p. 6, p. 8).
- C7: Penalising fixed-point alignment lowers AA scores, and accuracy falls along the same trend
  line [A1, A2, A4, A5] (Sec. 6.2, Fig. 3, p. 6, p. 8).
- C8: Training-time convergence is not needed: a phantom-gradient DEQ has in-distribution residual
  11.83 (IFT: 1.4) yet AA 0.96 / 0.99 and accuracy 99.96 / 99.88% in / out of distribution
  [A1, A2, A5, A6] (Table 2, Sec. 7, pp. 8-9).
- C9: Very shallow nets trained with mixed initialisation, far from converged at training depth,
  reach perfect in-distribution and near-perfect 64-bit accuracy with more test iterations
  [A1, A2, A4, A5, A6] (Sec. 7, App. E, p. 8, p. 22).
- C10: Test-time convergence to one fixed point is not needed either: a maze net settles into
  different limit cycles under two solvers yet scores 99.98% and 99.97%
  [A1, A2, A5] (Fig. 5a, Sec. 7, p. 9).
- C11: Per instance, AA score is high on correct predictions and low on wrong ones (prefix sums,
  mixed-init nets), so it can serve as a label-free check [A1, A2, A5, A7]
  (Fig. 5b, Sec. 8, p. 9).
- C12: With only the training-time forward budget, all models do very poorly on longer prefix sums
  [A4, A5] (App. D, p. 22).
- C13: In path-independent nets, a sample that lacks path independence almost always has a
  diverging solver [A1, A2, A5] (App. F, p. 22).
- C14: The correlation also appears on blurry MNIST, matrix inversion and edge copy
  [A1, A2, A6] (App. H, App. I, App. J, pp. 25-29).
- C15: The authors report that implicit updates, like input injection, improve both path
  independence and accuracy [A1, A5] (Sec. 1, Fig. 4, p. 2, p. 7).

## Implementation notes

- Prefix sums: Adam, 30,000 steps, batch 150, lr in {1e-3, 1e-4, 1e-5}, ×0.5 at half and
  three-quarters, clip 1, depth 6 or 32; input added (not concatenated) in residual blocks; state
  starts at zero (source: App. B.1, p. 17).
- Prefix-sum truncated BPTT keeps gradients only for the last half of the iterations; IFT's Jacobian
  term is scaled by 0.8 (source: App. B.1, p. 17).
- Mazes: Adam 1e-3, batch 50, ×0.1 at epoch 100, 150 epochs, 8 or 32 layers, weight norm helps, no
  normalisation layers; IFT models pretrained 150 epochs then 100 more (source: App. B.2, p. 18).
- Test budgets: 512 Anderson iterations for prefix sums; 50, 100, 400, 600, 800 for maze sizes 9,
  13, 25, 31, 59 (source: App. B.5.1, App. B.4.1, pp. 19-20).
- Randomised depth: uniform in 3-63 for six networks, 32-64 for the other six; alignment penalty
  uses k = 3 noise starts (source: App. B.6.1, p. 21).
- AA averages 10 initialisations per example (source: App. B.5.1, p. 20).

## Limitations / open questions

- Main results use only prefix sums and mazes; which tasks benefit from test-time compute is
  unclear, least so for perception (App. C, p. 21).
- Broyden-trained networks struggle to find fixed points with plain iteration (App. C, p. 21).
- No metric here verifies global path independence (Table 3, p. 17).
- The correlation alone is not causal; the interventions are the causal test (Sec. 6, p. 8).
- C15's implicit-update half is not shown as a controlled comparison: in Fig. 4 the implicit-gradient
  variants do not all beat their backprop counterparts (reader's reading of the chart, p. 7).
- The text varies prefix-sum learning rates over {0.01, 0.001, 0.0001} (Sec. 5) and
  {0.001, 0.0001, 0.00001} (App. B.1); matrices are 10×10 in Sec. 3 and 20×20 in App. I
  (reader's observation, p. 4, p. 7, p. 17, p. 27).
- Open question (for a real-time policy): path independence makes warm-starting from the previous
  frame's state safe in the limit, but with a few iterations per frame does it still hold?

## Related

- uses [[bai2019equilibrium]]: implicit gradients and root solvers for the cell.
- extends [[bansal2022overthinking]]: explains its recall and progressive nets by path independence.
- related [[schwarzschild2021algorithm]]: source of the easy-to-hard tasks.
- related [[graves2017adaptive]]: learns when to stop; this paper does not penalise steps (Sec. 9,
  p. 10).
- related [[banino2021pondernet]]: same contrast (Sec. 9, p. 10).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
