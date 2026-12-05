---
id: schwarzschild2021algorithm
title: "Can You Learn an Algorithm? Generalizing from Easy to Hard Problems with Recurrent Networks"
authors: [Avi Schwarzschild, Eitan Borgnia, Arjun Gupta, Furong Huang, Uzi Vishkin, Micah Goldblum, Tom Goldstein]
year: 2021
venue: NeurIPS 2021
url: https://arxiv.org/abs/2106.04537
arxiv: 2106.04537
doi:
pdf_sha256: d58225163fa501ac78797b36ff27ce1c5f3b16254380dfa05805ab99b57c39e2
tags: [test-time-compute, recurrent-networks, weight-sharing, extrapolation, easy-to-hard, latent-reasoning]
area: generalization
area2: memory
status: read
read: 2026-12-05
---

# Can You Learn an Algorithm? Generalizing from Easy to Hard Problems with Recurrent Networks

## TL;DR

Weight-tied residual networks trained on easy problems solve harder ones better when run for more
iterations at test time, beating feed-forward nets of matched depth on prefix sums, mazes and chess
puzzles. The gain is large for sums and mazes, under half a point for chess.

## Problem

Feed-forward networks have a fixed sequential compute budget, so after training on easy instances
they cannot spend more steps on harder ones, as a classical algorithm would (Sec. 1, pp. 1-2).

## Method

- A convolutional encoder, a recurrent module (one four-layer residual block with shared weights)
  and a three-layer convolutional head; effective depth = 4 × iterations + encoder and head layers
  (Sec. 3, p. 4). The feed-forward baseline is the same net without weight sharing.
- Fully convolutional, no batch norm or bias terms (Sec. 3, App. A.2, p. 4, pp. 13-14). The state
  between iterations is a feature map; nothing is decoded into tokens.
- Train with a fixed iteration count on easy instances, with per-output cross-entropy; test on
  harder ones with extra iterations (Sec. 1, Sec. 3, p. 2, p. 4).
- At test, the output used is from the iteration with the highest confidence (Sec. 4, pp. 4-5);
  for mazes the confidence is the mean over pixels (Sec. 4.2, p. 6).
- Tasks: prefix sums mod 2 (train 32 bits; test 36-48); mazes (train 50,000 9×9, test 10,000
  13×13); Lichess puzzles (train 600,000 rated below 1,385, test 100,000 above) (Sec. 2, pp. 3-4).

## Assumptions

- A1: Inputs and targets share a grid layout and the whole network is convolutional, so one set of
  weights applies to any size (Sec. 2, Sec. 3, App. A.2, pp. 3-4, pp. 13-14).
- A2: Difficulty is measurable and is a matter of scale or rating: string length, maze size,
  puzzle rating (Sec. 2, Sec. 5, pp. 3-4, p. 9).
- A3: Supervised training with a full per-position label on every example (Sec. 3, p. 4).
- A4: The test answer is chosen by the network's own confidence, which is taken to track
  correctness (Sec. 4, pp. 4-5).
- A5: Prefix-sum models are kept only if they reach 100% training accuracy (App. A.3, p. 14).
- A6: A deterministic, fully observed input with a single correct answer, held fixed across
  iterations (reader's inference, Sec. 2, pp. 3-4).

## Claims

- C1: Recurrent networks trained on easy problems with few iterations solve harder problems by
  running more iterations at test, with no added parameters or retraining [A1, A2, A3, A4, A6]
  (Abstract, Sec. 1, pp. 1-2).
- C2: Standard feed-forward networks cannot extend their reasoning this way, because their layers
  behave layer-specifically and cannot be repeated [] (Sec. 1, p. 2).
- C3: Prefix sums, 32-bit training, 40-bit test, matched depth 40/44/48 (9/10/11 iterations):
  recurrent 24.96 ± 2.96, 31.02 ± 2.56, 35.22 ± 3.34% against feed-forward 22.17 ± 0.85,
  24.78 ± 1.65, 22.79 ± 1.32% [A1, A2, A3, A5, A6] (Table 1, p. 5).
- C4: Models trained with 10 iterations on 32 bits exceed 90% on 40- and 44-bit strings with more
  test iterations (chart: 40-bit about 31% at 10 to about 100% at 13; 44-bit about 14% to 97% at
  14), while the best feed-forward nets of comparable depth stay near 37% and 19%
  [A1, A2, A3, A4, A5, A6] (Sec. 4.1, Fig. 4, p. 5).
- C5: Feed-forward nets of depth 132, 264 and 528 fit the 32-bit data but reach at best 53% on
  40-bit and 27% on 44-bit [A1, A2, A3, A5] (App. B.1, p. 15).
- C6: The gain from extra iterations is not just a larger receptive field: the feed-forward
  baselines have the receptive field of the 16-iteration recurrent model [A1, A5] (Sec. 4.1, p. 6).
- C7: In an example, the prefix-sum model resolves early bits first and later bits in later
  iterations, like a sequential algorithm [A1, A5, A6] (Sec. 4.1.1, Fig. 5, p. 6).
- C8: Small-to-large mazes at matched depth 20/24/28/36/44: recurrent 12.66, 14.02, 19.95, 22.96,
  29.72% against feed-forward 7.94, 12.43, 14.67, 17.71, 22.53% [A1, A2, A3, A6] (Table 2, p. 7).
- C9: Maze models trained with 20 iterations (depth 84) go from about 50% on large mazes to above
  70% with about 5 more iterations, then flatten or dip slightly by 27; the best feed-forward is
  near 28% [A1, A2, A3, A4, A6] (Fig. 6, Sec. 4.2, pp. 6-7).
- C10: With dilated convolutions, at depth 20/24/28/32/36: recurrent 33.60, 40.49, 33.91, 40.56,
  50.50% against feed-forward 19.73, 21.59, 24.18, 25.82, 26.54% [A1, A2, A3, A6] (Table 3, p. 7).
- C11: On hard chess puzzles, 20-iteration models gain only slightly from extra iterations (chart:
  about 74.4% at 20 to 74.8% at 22-23), against about 63% for the best feed-forward
  [A1, A2, A3, A4, A6] (Sec. 4.3, Fig. 8, pp. 8-9).
- C12: In distribution, both families reach over 99% (prefix sums) and over 97% (mazes); extra
  iterations only lower these by tenths of a percent. Chess: 92% recurrent, 84% feed-forward
  [A1, A3, A4, A5] (App. B.2, p. 15).
- C13: Trained directly on the harder datasets, recurrent and feed-forward models differ little
  [A1, A3, A5] (App. B.2, p. 15).
- C14: Prefix-sum models trained on 44 bits with 10 iterations solve 100% of 16-bit tests in only
  4 iterations [A1, A3, A5] (App. B.2, p. 15).
- C15: Dilated filters let prefix-sum models fit N-bit data with fewer than N layers, which
  non-dilated ones cannot, suggesting the learned algorithm depends on the receptive field and
  that iterations scale linearly with input length [A1, A5] (App. B.4, p. 15).

## Implementation notes

- Widths: prefix sums 120 channels (head 60, 30, 2), mazes 128 (head 32, 8, 2), chess 512
  (source: App. A.2, p. 14). Sec. 4.2 says the maze networks have 512 channels (p. 6).
- Prefix sums: Adam, weight decay 2e-4, clip 1.0, 500 epochs, lr 0.001 halved at 100, 200, 300,
  batch 150, inputs shifted by −0.5 (source: App. A.3, p. 14).
- Mazes: SGD momentum 0.9, 200 epochs, lr 0.001 divided by 10 at 175, batch 50, padded to 32×32;
  chess: SGD, 140 epochs, lr 0.1 divided by 10 at 100 and 110, batch 300 (source: App. A.3, p. 14).
- Loss is on the final training iteration's output only, with backpropagation through all
  iterations: the paper does not say (source: assumption).
- Code: https://github.com/aks2203/easy-to-hard (source: footnote 1, p. 4); not read here.

## Limitations / open questions

- No definitive answer is claimed to whether networks learn algorithms; examples are
  representative cases (Sec. 5, p. 9).
- Puzzle ratings may be weak surrogates for algorithmic complexity (Sec. 5, p. 9).
- Whether performance can only improve with more compute is left open; correct answers can be
  lost with further iterations (Sec. 5, Sec. 4.2.1, p. 10, p. 7).
- Prefix-sum training is unstable (App. A.3, p. 14).
- Appendix chess splits gain only about 0.5 points from extra iterations (reader's reading of
  Fig. 12, p. 16).
- Channel widths for mazes disagree between Sec. 4.2 (512) and App. A.2 (128) (reader's
  observation, p. 6, p. 14).
- Open question (for a real-time game policy): all gains are on static inputs; a frame stream
  changes the input between iterations.

## Related

- related [[graves2017adaptive]]: learns the number of steps instead of setting it by hand at test;
  the prefix-sum data is inspired by its parity task (Sec. 2, p. 3).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
