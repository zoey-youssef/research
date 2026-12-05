---
id: bansal2022overthinking
title: "End-to-end Algorithm Synthesis with Recurrent Networks: Logical Extrapolation Without Overthinking"
authors: [Arpit Bansal, Avi Schwarzschild, Eitan Borgnia, Zeyad Emam, Furong Huang, Micah Goldblum, Tom Goldstein]
year: 2022
venue: NeurIPS 2022
url: https://arxiv.org/abs/2202.05826
arxiv: 2202.05826
doi:
pdf_sha256: a1c913ccc456cf6c20b909f9194558d21da491783a188e0077bcb6c54baf641d
tags: [test-time-compute, recurrent-networks, deep-thinking, truncated-bptt, overthinking, extrapolation, latent-reasoning]
area: generalization
area2: memory
status: read
read: 2026-12-05
---

# End-to-end Algorithm Synthesis with Recurrent Networks: Logical Extrapolation Without Overthinking

## TL;DR

Recurrent conv nets that re-read the input every iteration ("recall") and are trained partly from
random intermediate states without gradient ("progressive loss") keep improving over hundreds to
thousands of test iterations: trained on 9×9 mazes or 32-bit sums, they solve far larger ones.

## Problem

Weight-tied "Deep Thinking" networks ([[schwarzschild2021algorithm]]) extrapolate only modestly and
degrade when iterated far past training, which the paper calls overthinking (Sec. 1, p. 2).

## Method

- f(x; m) = head(r^m(embed(x))), r a shared four-layer residual block; m is fixed in training, with
  backpropagation through the unrolled net, and raised at test (Sec. 3, Eq. 1, p. 4).
- Recall: the raw input is concatenated to the features at every iteration and mapped back to the
  feature shape by a conv layer (Sec. 3.1, Eq. 2, p. 4).
- Progressive loss: draw n ~ U{0, m−1} and k ~ U{1, m−n}; run n iterations without gradients, then
  k with gradients, and score the output. Loss = (1−α)·(full m-iteration loss) + α·(progressive
  loss) (Sec. 3.2, Alg. 1, p. 5). The authors call it an analogue of truncated BPTT with random
  start and end. α = 0 is plain full backpropagation (App. A.3, p. 12).
- Both losses are per-pixel cross-entropy against the final solution (App. A.3, Eq. 3-5, p. 12).
- Tasks: prefix sums (train 32 bits), mazes (train 9×9), chess puzzles (train the easiest 600K,
  test 700K-1.1M in the text, p. 6; Table 5 also reports 600K-700K, p. 15); m = 30 (Sec. 3.3, Sec. 4,
  pp. 5-7). No curriculum over sizes (reader's inference).
- Baselines: DT without recall (reported with a maximum-confidence exit) and feed-forward ResNets
  matched to 30 iterations (Sec. 4, footnote 2, p. 6).

## Assumptions

- A1: Fully convolutional, with outputs the same shape as inputs, so one net runs on any size
  (Sec. 3.3, p. 5).
- A2: Supervised training on the full solution of each easy instance (App. A.3, p. 12).
- A3: Harder instances are larger or higher-rated versions of the same problem (Sec. 3.3, pp. 5-6).
- A4: The input is held fixed and re-readable throughout the iterations (Sec. 3.1, p. 4).
- A5: Reported averages exclude runs below 99% training accuracy (App. A.5, p. 14).
- A6: The checkpoint with the best accuracy on a 20% validation split is tested (App. A.4, p. 13).
- A7: A deterministic, fully observed problem with a single correct answer (reader's inference,
  Sec. 3.3, pp. 5-6).

## Claims

- C1: With recall and progressive loss, models avoid overthinking and converge toward a fixed point
  over thousands of iterations, so no stopping rule is needed [A1, A2, A4, A5, A6, A7] (Sec. 1,
  Sec. 6, p. 2, p. 9).
- C2: Prefix sums, 32-bit to 512-bit: DT-Recall peaks at 97.12 ± 1.88% (237 iterations) with
  progressive loss and 96.19 ± 3.73% (466) without; DT without recall reaches 11.26 ± 6.90% with
  the loss and 0% without; feed-forward 0% [A1, A2, A3, A5, A6] (Table 3, Fig. 3, p. 6, p. 14).
- C3: On 512-bit data DT-Recall without progressive loss needs about twice the iterations to reach
  the same accuracy [A1, A3, A5, A6] (Sec. 4, p. 7).
- C4: Mazes, 9×9 to 59×59: DT-Recall reaches 97.30 ± 0.68% with α = 0.01 and 82.72 ± 15.14% with
  α = 0 (peaks near 1000 iterations); DT without recall and feed-forward solve none
  [A1, A2, A3, A5, A6] (Table 4, Fig. 4, p. 6, p. 14).
- C5: The models solve 74% of 201×201 mazes (of the 100, 20 have one pixel wrong and none has more
  than seven mistakes); an example of that size is solved with 2,000 iterations [A1, A3, A4] (Sec. 4, footnote 4, p. 7).
- C6: Chess, tested on puzzles 600K-700K: peak 82.69 ± 0.27% (DT-Recall, α = 0.5), 82.32 ± 0.10%
  (DT, α = 0.5), 82.12 ± 0.69% (DT-Recall, α = 0), 78.81 ± 1.04% (DT, α = 0), 61.17 ± 1.76%
  (feed-forward) [A2, A3, A5, A6] (Table 5, p. 15).
- C7: On chess only recall plus progressive loss keeps accuracy with more iterations; the other
  variants decay (DT-Recall without the loss soon after 30) [A2, A3, A4, A5] (Sec. 4, Fig. 5, p. 7).
- C8: On the milder shifts (48-bit sums, 13×13 mazes) only models with recall avoid decaying with
  more iterations; DT without recall peaks then collapses [A1, A3, A4, A5] (Sec. 5, Fig. 6, p. 8).
- C9: Drawing n at random matters: always using n = 0 gives 90.27 ± 5.95% on 512-bit sums against
  97.12 ± 1.88% [A1, A5] (Sec. 4, App. A.4, p. 7, p. 14).
- C10: A loss that penalises run time with weights increasing by iteration generalises worse:
  72.45 ± 8.91% on 512-bit sums, no 59×59 mazes (preliminary) [A1, A2] (App. A.3, p. 13).
- C11: With recall, maze models recover from Gaussian noise or zeros in the features and from
  features swapped in from another maze; without recall they do not. Clean / noise / zeros / swapped
  mean iterations to solution (peak accuracy), DT-Recall with the loss: 22.10 (100%), 25.10 (100%),
  22.48 (100%), 28.79 (100%) [A1, A4] (Table 7, Sec. 5.1, p. 8, p. 19).
- C12: Recall models self-correct when the input changes mid-run (a flipped bit, a moved maze end);
  bit-flip recovery time falls linearly with the flipped bit's index [A1, A4, A7] (Sec. 5.2, Fig. 7,
  p. 9).
- C13: The feature change between iterations shrinks for recall models and grows exponentially for
  DT without recall, where it explodes (log axis to about 1e10) [A1, A4] (Sec. 5.3, Fig. 7, p. 9).
- C14: m = 30 is enough for 512-bit sums, and accuracy rises with width up to about 400 [A1, A5]
  (Fig. 8, App. A.4, p. 13).
- C15: Models trained on 32-bit sums solve 24-bit sums in fewer iterations than the training
  maximum, and those without recall still overthink [A1] (App. A.7, Fig. 10, p. 15).

## Implementation notes

- Widths / head channels: sums 400 / 400, 200, 2; mazes 128 / 32, 8, 2; chess 512 / 32, 8, 2
  (source: Table 1, p. 12).
- Sums: Adam 1e-3, decay ×0.01 at 60 and 100, 150 epochs, clip 1.0; mazes: Adam 1e-3, 50 epochs;
  chess: SGD 0.01, ×0.01 at 100 and 110, 120 epochs; weight decay 2e-4, exponential warm-up
  (10 epochs, chess 3) (source: Table 2, App. A.4, p. 13).
- Best α: 1 for sums, 0.01 for mazes, 0.5 for chess (source: Sec. 4, pp. 6-7).
- Training cost on RTX 2080Ti: sums under 1 h, mazes up to 8 h, chess 24-48 h on four GPUs
  (source: App. A.2, p. 12).
- Code: https://github.com/aks2203/deep-thinking (source: footnote 3, p. 6); not read here.
- For a game policy, recall maps to re-injecting the current observation into every latent
  iteration (source: assumption).

## Limitations / open questions

- Findings are limited to the domains tested (Sec. 6, p. 10).
- The paper does not say which models the 201×201 result (C5) uses, or whether the run and checkpoint
  selection of A5 and A6 applies to them (reader's observation, p. 7).
- Chess has an apparent ceiling on much harder puzzles (about 72% and 54% on the later splits,
  read from Fig. 9) (App. A.5, pp. 14-15).
- Many runs are filtered: 6 of 20 progressive-loss non-recall sum models, 1 in 5 recall maze models
  and about half of all chess models did not converge (App. A.5, p. 14).
- The chess "4% improvement" is against DT with neither change; DT with the loss alone peaks within
  0.4 points of the full method (reader's reading of Table 5, p. 7, p. 15).
- For 801×801, the text gives 20,000 iterations and Fig. 19 says 10,000, both as 100,004 layers; the
  result is a single example (reader's observation, p. 7, p. 20).
- On 48-bit sums, DT with the loss has the same 97.73 ± 1.80 in Table 3 (peak) as its in-distribution
  validation accuracy in Table 6, where the other recurrent models reach 100 (reader's observation,
  p. 14, p. 16).
- Open question (for a real-time policy): hundreds of iterations per answer, and the observation
  changes every frame; does a state warm-started from the previous frame converge in a few steps?

## Related

- extends [[schwarzschild2021algorithm]]: adds recall and progressive loss to its networks and tasks.
- related [[graves2017adaptive]]: learned halting; this paper argues convergent models need none.
- related [[banino2021pondernet]]: cited as outperforming ACT on logical extrapolation for prefix sums (Sec. 2, p. 3).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
