---
id: li2018hyperband
title: "Hyperband: A Novel Bandit-Based Approach to Hyperparameter Optimization"
authors: [Lisha Li, Kevin Jamieson, Giulia DeSalvo, Afshin Rostamizadeh, Ameet Talwalkar]
year: 2018
venue: JMLR 18 (2018)
url: https://arxiv.org/abs/1603.06560
arxiv: 1603.06560
doi:
pdf_sha256: 81b7aa7f62d5bdaf0636c938fa726b92b748e24053aca76adb13bd6cc0681c70
tags: [hyperparameter-optimisation, hyperparameters, successive-halving, early-stopping, bandits, random-search]
area: training-tuning
area2:
status: read
read: 2026-12-08
---

# Hyperband: A Novel Bandit-Based Approach to Hyperparameter Optimization

<!-- Read arXiv v4 (18 Jun 2018, the JMLR 18 version, CC-BY 4.0), all 52 PDF pages: main text
pp. 1-33, appendices pp. 34-48 (the proofs on pp. 39-48 were read, not checked step by step). -->

## TL;DR

Speeds up random search by giving random configurations growing resource (iterations, data,
features) and dropping the worst, over several brackets that trade configuration count for
resource. Beats Bayesian optimisers on most of its supervised benchmarks, often by 5x or more.

## Problem

Bayesian optimisation chooses configurations better but trains each fully; successive halving
stops poor ones early but needs the number of configurations n fixed in advance, and for a budget B
it is unclear whether to try many with little resource or few with much (the "n versus B/n"
problem) (Sec. 1, pp. 2-3, Sec. 3.1, pp. 6-7).

## Method

### Setup

- Inputs: the maximum resource R per configuration, the elimination factor η (default 3), a sampler
  of configurations (uniform here), and a function that trains a configuration for r units and
  returns validation loss (Alg. 1, pp. 8-9).
- Resource can be iterations, wall-clock time, data subsample size or number of random features
  (Sec. 3.4, pp. 9-10).

### Architecture and sizes

- s_max = ⌊log_η R⌋ and B = (s_max + 1) R. For s from s_max down to 0: draw
  n = ⌈(B/R) η^s / (s+1)⌉ configurations with r = R η^−s; each round i trains n_i = ⌊n η^−i⌋ of them
  for r_i = r η^i and keeps the best ⌊n_i/η⌋ (Alg. 1, p. 8).
- One run uses (s_max + 1) B; s = 0 is plain random search (Sec. 3.2, p. 8).
- With R = 81, η = 3 the brackets start at 81, 27, 9, 6, 5 configurations with 1, 3, 9, 27, 81
  units as printed (Table 1, p. 9; Alg. 1 gives other counts, see Limitations).
- Infinite-horizon version: doubles B and tries growing n, with no R (Sec. 3.5, pp. 10-11).

### Objective

- Find a configuration with small terminal validation loss using as little total resource as
  possible (pure-exploration non-stochastic infinite-armed bandit) (Sec. 5.1, Sec. 5.2, pp. 22-23).

### Training and compute

- CNN benchmark: CIFAR-10 (40k/10k/10k), MRBI (10k/2k/50k), SVHN (about 600k/6k/26k); batch 100;
  one unit is 100 iterations; R = 300 (CIFAR-10, MRBI) or 600 (SVHN); η = 4; each searcher gets 50R
  and 10 trials; over 1 GPU-year on NVIDIA GRID K520 (Sec. 4.1, p. 13).
- 117 OpenML data sets with 110 hyperparameters: 1 hour per searcher and data set, 20 trials, over
  a CPU-year (Sec. 4.2.1, p. 16).
- Kernel least squares: 10 trials; Hyperband ran two outer loops, bracket s = 4 was repeated 10
  times and the other searchers ran 12 hours. Random features: 10 trials of 12 hours
  (Sec. 4.2.2, p. 18, Sec. 4.3, p. 19).
- Compared with SMAC, TPE and Spearmint (default settings; Spearmint left out where hyperparameters
  are conditional), SMAC with learning-curve early stopping, random search, random search with
  twice the budget, and repeating only the most exploratory bracket (not on the 117 data sets)
  (Sec. 4, pp. 12-13, footnote 6).

### Design choices

- Run several brackets instead of one successive-halving setting, at about s_max + 1 times the work
  of the best one (Sec. 3.2, p. 8; C1, C9).
- η of 3 or 4; the bounds favour e, and results are said to be insensitive (Sec. 3.6, p. 11).
- R reasonable for the problem but large enough for early stopping to help; η giving about 5
  brackets, at least 3 (Sec. 4, p. 13).
- Cap n with n_max, or skip the least exploratory brackets, when per-configuration overhead or long
  training make them too costly (Sec. 3.5, Sec. 3.6, p. 11).

## Assumptions

- A1: Each configuration's loss has a limit as resource grows (Sec. 5.2, p. 23).
- A2: Configurations are drawn independently, with bounded i.i.d. terminal losses from a fixed
  distribution (Sec. 2.1, p. 5, Sec. 5.2, p. 23).
- A3: Cost grows at least linearly with the resource, and per-configuration overhead (setup,
  reload, validation) is small against training (Sec. 4.4.1, p. 20, App. A.3, p. 37).
- A4: Performance at small resource indicates performance at large: configurations that converge
  much more slowly are not the ones that end up better, and good hyperparameter values do not
  depend on the resource (Sec. 4.4.3, p. 21, Sec. 6, p. 33).
- A5: One training run per configuration stands for it; run-to-run (seed) variation is not
  modelled beyond the loss sequence observed (reader's inference, Sec. 5.1, p. 22).
- A6: The measured comparisons are supervised classification: images, tabular data and kernel
  methods (reader's inference, Sec. 4, p. 12).

## Claims

- C1: On LeNet/MNIST with R = 81 epochs, η = 3 (average of 70 trials), Hyperband does nearly as
  well as the best bracket (s = 3) and beats random search (s = 0); neither the most nor the least
  aggressive bracket was best [A4, A6] (Fig. 3, Sec. 3.3, pp. 9-10).
- C2: CNN on CIFAR-10: Hyperband is over an order of magnitude faster than the competitors; on
  MRBI over an order of magnitude faster than the standard configuration-selection methods and 5x
  faster than SMAC with early stopping; progress counted in iterations as multiples of R
  [A3, A4, A6] (Fig. 4, Sec. 4.1, pp. 14-15).
- C3: On SVHN, Hyperband finds a good configuration sooner, but Bayesian methods are competitive
  and SMAC with early stopping outperforms it [A6] (Fig. 4, Sec. 4.1, p. 15).
- C4: Across those three data sets only Hyperband and SMAC (early) consistently beat random search
  at 2x budget; Hyperband is over 20x and SMAC (early) at most 7x faster than random search, and
  Hyperband's first result (5R) is often competitive with others' after 50R, with less variation
  between trials [A3, A4, A6] (Sec. 4.1, p. 15).
- C5: On all 117 data sets (1 hour each) Hyperband beats random search in average test-error rank
  (but not validation rank), Bayesian methods beat both on test error, and random search at 2x
  budget beats all; differences in test error are small, nearly all within ±0.5% of random search
  [A6] (Fig. 5, Fig. 6, Sec. 4.2.1, pp. 16-18).
- C6: On the 21 of those data sets where 8x downsampling gave at least 3x speedup on average,
  Hyperband ranks best on test error, beating random 2x by a very small margin [A3, A6]
  (Fig. 5c, Sec. 4.2.1, pp. 16-17).
- C7: Kernel least squares on CIFAR-10 (data subsample as resource, R = 400, η = 4): the first
  bracket (about 20 minutes, over 250 configurations against 3 for competitors) reaches an error
  the others do not reach on average in 12 hours; over 30x faster than Bayesian methods and 70x than
  random search [A3, A4, A6] (Fig. 7, Sec. 4.2.2, pp. 18-19).
- C8: Random-features kernel approximation (features as resource, R = 1000, 3 hyperparameters):
  Hyperband is about 6x faster than Bayesian methods and random search, and random 2x beats the
  Bayesian methods [A3, A4, A6] (Fig. 8, Sec. 4.3, p. 19).
- C9: The authors say that except for LeNet and the 117 data sets, the most exploratory bracket
  (s = 4) alone did better than full Hyperband, and that aggressive early stopping is generally safe
  for neural networks in their experience. Their other pages qualify the first part: s = 4 was not
  run on the 117 data sets, ends level with Hyperband on kernel least squares and performs similarly
  on random features [A4, A6]
  (Sec. 4.4.2, p. 21, footnote 6, Sec. 4.2.2, pp. 18-19, Sec. 4.3, p. 19).
- C10: With linear training time the most Hyperband can gain over random search is about
  R / (⌊log_η R⌋ + 1), about 50x for their settings; observed 6x to 70x, depending on how training
  time scales, per-configuration overhead and how hard good configurations are to find
  [A3] (Sec. 4.4.1, pp. 20-21).
- C11: Where a maximum resource is known, finite-horizon Hyperband is better than the
  infinite-horizon version, which was worse within 50R on CIFAR-10 [A3, A6] (Fig. 4a, Sec. 4.1, p. 15).
- C12: Infinite-horizon successive halving (halving, no maximum resource) returns a configuration
  within ε/2 of the best of n once the budget is large enough, set by how fast losses converge and
  how far terminal losses are apart; the finite-horizon version with factor η and maximum R has the
  matching bound. Hyperband, knowing neither quantity, needs only log factors more
  [A1, A2] (Thm. 1, Sec. 5.3, p. 25, Thm. 8, p. 30, Sec. 3.7, p. 12).
- C13: In the stochastic infinite-armed bandit case, Hyperband's error matches known lower bounds
  up to polylog factors [A1, A2] (Sec. 5.3.3, p. 29).
- C14: Hyperparameters whose best value depends on the resource (e.g. tree depth with more data)
  mute the benefit of early stopping; the authors recommend removing the dependence, e.g. by
  normalising the regulariser by data size [] (Sec. 4.4.3, p. 21).
- C15: Infinite horizon, with losses converging as j^(−1/α) and the chance of a near-best
  configuration growing as ε^β: after total budget T, Hyperband's excess terminal loss shrinks as
  T^(−1/max(α,β)) up to log factors, against T^(−1/(α+β)) with uniform allocation in its place
  [A1, A2] (Thm. 5, Sec. 5.3.3, p. 29).
- C16: With losses converging as j^(−1/α) and K distinct terminal-loss levels, infinite-horizon
  Hyperband finds an arm in the best
  q fraction with sample counts that, in the stochastic case, match known upper and lower bounds up
  to log factors for the best arm [A1, A2] (Thm. 7, Sec. 5.3.3, p. 30).

## Implementation notes

- Search spaces and scales (log or linear) per benchmark: LeNet learning rate 1e-3 to 1e-1, batch
  10 to 1000, kernel counts; CNN learning rate 5e-5 to 5, four L2 penalties, 0-3 decay steps and
  two normalisation settings (source: Table 2, Table 3, pp. 34-35).
- The output is the configuration with the smallest intermediate loss seen so far; repeat the
  outer loop indefinitely (source: Alg. 1, p. 8, Sec. 3.2, p. 8).
- One resource unit can be redefined (e.g. 100 or 1000 iterations) so that R is the ratio of
  maximum to minimum resource (source: Sec. 3.5, p. 11).
- Brackets are independent and can run on separate machines asynchronously (source: Sec. 6, p. 32).
- Promotion needs resumable training or retraining; the paper counts resume cost as overhead
  without prescribing either (source: Sec. 4.4.1, p. 20).

## Limitations / open questions

- Table 1's bracket sizes for R = 81, η = 3 (81, 27, 9, 6, 5) do not follow from Alg. 1's formula,
  which gives 81, 34, 15, 8, 5 (reader's arithmetic); check which an implementation uses
  (Alg. 1, p. 8, Table 1, p. 9).
- Configurations with very different convergence rates, such as different learning-rate decay or
  network sizes, are an open problem: slower ones can be dropped although they end up better
  (Sec. 6, p. 33).
- Speedups are counted in iterations on the CNN benchmarks, ignoring overhead, said to be under 5%
  for Hyperband there (Sec. 4.1, p. 14).
- Non-random sampling (quasi-random, priors, Bayesian selection) is left as future work
  (Sec. 6, p. 33).
- The intro says "5× to 30×" faster than Bayesian optimisers (p. 3); the experiments report from
  none (SVHN, 117 data sets) to over 30x (Sec. 4, pp. 15-19).
- Nothing is tested on RL or non-stationary training. Open question: RL learning curves are noisy
  across seeds and can reorder late, which would break A4 and A5; how aggressive can halving be for
  our runs?

## Related

- related [[jaderberg2017population]]: PBT also moves compute from poor to good configurations
  during training, on RL, but copies weights and changes hyperparameters, giving schedules.
- related [[yang2021transfer]]: a smaller proxy model as the cheap evaluation; that paper calls the
  two complementary, since Hyperband is not zero-shot.
- related [[henderson2018matters]]: RL runs with one setting can differ significantly across seeds,
  which bears on judging a configuration from one short run (A5).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
