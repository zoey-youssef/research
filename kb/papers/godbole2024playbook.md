---
id: godbole2024playbook
title: "Deep Learning Tuning Playbook"
authors: [Varun Godbole, George E. Dahl, Justin Gilmer, Christopher J. Shallue, Zachary Nado]
year: 2024
venue: GitHub (google-research/tuning_playbook)
url: https://github.com/google-research/tuning_playbook
arxiv:
doi:
pdf_sha256:
tags: [hyperparameter-optimisation, hyperparameters, quasi-random-search, practitioner-guidance, training-practice]
area: training-tuning
area2:
status: read
read: 2026-12-08
---

# Deep Learning Tuning Playbook

<!-- Web source, licence CC BY 4.0 (LICENSE). Read: README.md in full (2155 lines, all collapsed
sections and FAQs) and the images in assets/, at commit
7554a51f5d3002ba90308d39701b586f5a9b962e (committed 2024-06-13), fetched 2026-12-08. Not read: the
linked papers and tools, CONTRIBUTING.md. README SHA-256:
9ee275082cce3b7b1b49d1bfc7b1d6c0e2b4e6a415b6c67a73a72e2eedcd6187. The repo's CITATION.bib gives
year 2023, "Version 1". -->

## TL;DR

Five authors' opinions on tuning deep networks: start simple, improve in rounds, split settings
into studied, tuned and fixed, explore with quasi-random search, then exploit with Bayesian
optimisation. Practitioner guidance for supervised-like problems, not measured results.

## Problem

The recipes that get deep networks to work are rarely written down. The authors give their own
process, and say it is their opinion at the time of writing, not objective truth (Sec. 1).

## Method

Section numbers used below, in reading order: Sec. 1 audience and purpose; Sec. 2 starting a
project (2.1 architecture, 2.2 optimiser, 2.3 batch size, 2.4 initial configuration); Sec. 3
scientific approach (3.1 incremental tuning, 3.2 exploration and exploitation, 3.3 round goal,
3.4 experiment design, 3.5 reading results, 3.6 adopting a change, 3.7 after exploration); Sec. 4
number of steps (4.1 not compute-bound, 4.2 compute-bound); Sec. 5 pipeline (5.1 input, 5.2
evaluation, 5.3 checkpoints, 5.4 tracking, 5.5 batch norm, 5.6 multi-host); Sec. 6 FAQs (decay
schedules, Adam, quasi-random search, trial counts, instability, batch size), named in the text.
Fig. numbers are the README's. Claims that start "Advice" (or say they are suspicions or an
anecdote) are the authors' practitioner guidance, not measured results, including where a figure
illustrates them; the source marks open research questions with a robot emoji.

### Setup

- Assumes a supervised problem or one much like it, a working train and evaluation pipeline,
  chosen metrics, and capacity for several jobs in parallel (Sec. 1, Sec. 2, Sec. 3).

### Architecture and sizes

- Start from a well-established architecture, ideally one from a paper on a close problem, and
  from a small, fast configuration that gives a reasonable result (Sec. 2.1, Sec. 2.4).

### Objective

- Maximise the deployed model's utility; each round of experiments has one narrow goal
  (Sec. 3, Sec. 3.3).

### Training and compute

- Repeat: pick a goal; design and run studies; learn from them; decide whether to adopt the new
  best configuration (Sec. 3.1).
- Long trainings: tune in 1 to 3 rounds of rising step limits; as a start, one round of short runs
  for model and optimiser settings, then very few long runs (Sec. 4.2).

### Design choices

- Classify each hyperparameter per goal: scientific (its effect is being measured), nuisance (tuned
  so comparisons are fair) or fixed (a caveat on the conclusions) (Sec. 3.4; C3).
- Search non-adaptively while exploring and adaptively afterwards (Sec. 3.7, Sec. 6; C6, C7).
- Do not tune the batch size for validation performance, or the step count inside a study
  (Sec. 2.3, Sec. 4.1; C2, C11).

## Assumptions

- A1: The problem is supervised learning or close to it, for example self-supervised (Sec. 1).
- A2: A running pipeline, a reasonable starting configuration, representative metrics and enough
  compute for several parallel jobs exist (Sec. 2, Sec. 3).
- A3: A validation objective can be measured per trial with noise small enough to rank trials
  (reader's inference, Sec. 3.5, Sec. 3.6).
- A4: The examples behind the figures are supervised image classification and translation, none is
  RL or distillation (reader's inference, Sec. 3.5, Sec. 6, Fig. 8).

## Claims

- C1: Advice: use the most popular optimiser for the problem type and be ready to tune all its
  hyperparameters; a simpler form (fixed momentum, or Adam with fixed ε and betas) is fine at the
  start [A1] (Sec. 2.2).
- C2: Advice: batch size sets training time and should not be tuned for validation performance; the
  same final performance should be attainable at any batch size as long as the other settings are
  well tuned (mainly optimiser and regularisation) and the number of training steps is sufficient,
  with no convincing evidence otherwise (citing Shallue et al. 2018); often use the largest batch the
  hardware supports [A1] (Sec. 2.3, Sec. 6).
- C3: Advice: optimiser settings are mostly nuisance hyperparameters, tuned separately for each
  value compared; architecture settings are often scientific or fixed; fixing a hyperparameter that
  interacts with the studied one is what damages a comparison [A1, A2] (Sec. 3.4).
- C4: Advice: start simple, add one thing at a time with automated search inside each round, spend
  most effort on understanding, and adopt a change only on strong evidence, not one lucky
  configuration [A2] (Sec. 3.1, Sec. 3.2).
- C5: Advice: before reading a study's result, check that the best points are not at a search-space
  edge (widen it if so), that enough points were sampled, what share of trials is infeasible, and
  the training curves of the best trials [A2, A3] (Fig. 1, Sec. 3.5).
- C6: Advice: while exploring, use quasi-random search (low-discrepancy sequences) over Bayesian or
  evolutionary search: results can be re-scored after the fact, are reproducible, cover the space
  evenly and parallelise; plain random search is a slightly less efficient substitute, and grid
  search is acceptable only in 1 or 2 dimensions [A2] (Sec. 3.4, Sec. 6).
- C7: Advice: once the space and the settings worth tuning are known, run a final Bayesian
  optimisation with as large a budget as possible; it is also more attractive when few trials can
  run in parallel but many in sequence [A2, A3] (Sec. 3.7, Sec. 6).
- C8: Anecdote, not measured: it is very hard for an adaptive search to beat quasi-random search
  with twice its budget, especially with high parallelism. A footnote adds, about plain random search,
  that problems exist where good Bayesian optimisation far beats it at twice the budget
  [A2] (Sec. 6).
- C9: Advice for Adam by trials per study: under 10, tune only the learning rate; 10 to 25, add
  β1; 25 or more, add ε; substantially more, add β2 [A1] (Sec. 6).
- C10: ResNet-50 on ImageNet, 100 trials resampled by bootstrap: the spread of the best result is
  large with 6 trials and much smaller with 20; the authors say even with 20 the gap between lucky
  and unlucky studies likely exceeds seed-to-seed variation (about ±0.1% on about 23% error)
  [A4] (Sec. 6, Fig. 3).
- C11: Advice: when not compute-bound, never tune the maximum step count in a study; fix it, keep
  the best checkpoints, and adjust it from where the best step falls (first 10%: far too long; last
  25%: maybe train longer) [A1, A3] (Sec. 4.1, Sec. 5.3).
- C12: The authors' stated suspicions, pending research, on what carries from short to long runs:
  warmup length and initialisation very likely; architecture likely; optimiser settings,
  augmentation and regularisation might; the decay schedule unlikely to carry exactly; no guarantee
  for any [A1] (Sec. 4.2).
- C13: Advice: separate trial (seed) variance, study (search) variance and data-sampling variance;
  consider rerunning the best trial N times before adopting a change, without demanding certainty;
  study variance has been seen both larger and smaller than trial variance [A3] (Sec. 3.6).
- C14: Advice: compare values of a studied setting by the best trial over the nuisance settings for
  each (an isolation plot); the example sweeps weight decay for ResNet-50 on ImageNet, 20 learning
  rates per value, with a minimum near 3e-5 [A3, A4] (Fig. 2, Sec. 3.5).
- C15: Advice: keep a non-constant learning-rate schedule and tune it; linear or cosine decay are
  preferred defaults; which family is best is an open problem [A1] (Sec. 6).
- C16: Examples: instability forces small learning rates; in a 6-layer Transformer on WMT14 En-De,
  warmup raised the best learning rate for both post- and pre-LayerNorm, and in a WideResNet on
  CIFAR-10 with altered strides 1000 warmup steps removed the instability [A4] (Fig. 4, Fig. 8,
  Sec. 6).
- C17: Advice: when conclusions come from shorter runs (say 10% of production length), they may not
  hold at 20% or 100%; use short runs for quick insight and re-check at longer limits [A1] (Sec. 4.2).

## Implementation notes

- Instability check: sweep the learning rate and read loss curves just above the best; for early
  instability, run about 500 steps at twice the best rate, evaluating every step (source: Sec. 6).
- Warmup: ramp from 0 to a base rate about 10x the unstable one; sweep warmup steps over orders of
  magnitude, at most 10% of the maximum steps (source: Sec. 6).
- Gradient clipping: start from the 90th percentile of gradient norms; clipping more than half of
  updates counts as too aggressive, so lower the learning rate (source: Sec. 6).
- Evaluate at fixed step intervals, not time intervals (source: Sec. 5.2).
- Track per study: name, config, description, trial count, best validation result and how to
  reproduce it (source: Sec. 5.4).
- Quasi-random implementations pointed to: shifted, scrambled Halton in Open-Source Vizier and in
  mlcommons/algorithmic-efficiency (source: Sec. 6).

## Limitations / open questions

- Guidance, not evidence: apart from a few illustrative figures (single workloads, few details on
  seeds or settings) and cited papers, claims are not tested in the source (Sec. 1).
- Scope is supervised-like problems; the authors say only that some advice may apply elsewhere
  (Sec. 1). Open question for us: which of it survives RL's seed variance and non-stationary data,
  and teacher-student distillation?
- Assumes several parallel jobs; with one GPU, the case for quasi-random over adaptive search is
  weaker by the authors' own account (C7).
- The README's link to Fig. 3 (assets/have_we_sampled_enough.png) is broken at the commit read; the
  plot was matched to assets/validation_error_vs_num_trials.png (reader's inference), which shows 6
  to 20 trials and is titled ResNet, not ResNet-50.

## Related

- related [[li2018hyperband]]: cited for how strong random search at twice the budget is; offers
  early stopping to cut the cost per trial, which this source mostly avoids in favour of fixed
  budgets and best-checkpoint selection.
- related [[yang2021transfer]]: measured and theoretical account of which settings carry across
  model width, where this source only gives suspicions about carrying across training length.
- related [[henderson2018matters]]: measures seed variance in RL; C10 and C13 here treat the same
  concern for supervised tuning.
- related [[andrychowicz2021matters]]: large measured sweep for on-policy RL, where the learning
  rate also matters very strongly.
- related [[jaderberg2017population]]: adapts hyperparameters during training, giving schedules,
  where this source tunes fixed schedules over studies.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
