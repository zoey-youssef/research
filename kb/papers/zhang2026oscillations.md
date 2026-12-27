---
id: zhang2026oscillations
title: Emergent oscillations as a phase code for sequential memory in recurrent networks
authors: [Songhan Zhang, ShiNung Ching]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2612.40120
arxiv: 2612.40120
doi:
pdf_sha256: 18eb69825a06c1e71dc77cc8c90ec726eae07a62d994bcdb60090f70d1b1ff93
tags: [working-memory, recurrent-networks, sequence-memory, phase-code, dynamical-systems]
area: memory
area2:
status: read
read: 2026-12-27
---

# Emergent oscillations as a phase code for sequential memory in recurrent networks

## TL;DR

RNNs with no oscillatory prior, trained to recall sequences of 10 symbols with random durations, grow
oscillations; in a local linear fit, item duration and category sit in the phases of rotating modes and
survive retention, and theory says telling two orders apart favours sustained rotation over decay.

## Problem

Oscillation-based models of memory mostly assume the oscillation (through the architecture, the
inputs or the training targets), and attractor models of working memory hold one item, not an ordered
sequence. The paper asks whether a network with no oscillatory prior finds oscillations on a task
with no periodic structure, and what they buy (Sec. 1, p. 1, p. 2).

## Method

### Setup

- Task: a sequence of 10 symbols from 10 one-hot categories (drawn uniformly), each held U{10,30}
  steps, after a U{30,50}-step hold; then a blank retention of U{240,400} steps; then a go cue
  (an 11th input channel, 0 to 1), after which the network reproduces the sequence in order, with
  each item's duration. All inputs carry Gaussian noise N(0, 0.01²) at every step (Fig. 1, p. 3).
- Out-of-distribution tests: 5-15 symbols, and durations of 31-45 steps (Fig. 2, p. 4).

### Architecture and sizes

- A discrete-time leaky RNN, x[k+1] = (1-α)x[k] + α tanh(Σ W x[k-d] + W_in u[k] + b), softmax
  linear readout, N = 256 units, α = 0.2 (Eq. 14, p. 15, Fig. 1, p. 3).
- Optional fixed transmission delay per connection, d_ij uniform on {0..d_max}; d_max = 0 is the
  standard RNN, d_max 1..20 the delayed ones; 21 trained models in all (p. 4, p. 15).

### Objective

- Gradient descent on recall error over W_rec, W_in, W_out, b, b_out; only the last 80% of each
  item's recall window is supervised (p. 15). The form of the loss is not stated.

### Training and compute

- 40,000 training and 100,000 test sequences; early stop when accuracy on 1,000 validation
  sequences has not improved for 20 epochs (p. 15).
- Curriculum on retention length: 60-100 steps, then doubled, tripled, quadrupled, up to 240-400.
  With AdamW (instead of Muon on W_rec), first a curriculum on sequence length: 4, 5, 6, 7, 8, 10
  symbols (p. 15).
- Batch size, learning rate, initialisation, epochs, hardware and time: not stated.

### Design choices

- Transmission delays as a substrate that allows but does not impose oscillation; compared against
  the delay-free network (C3, C4, C5).
- The analysis: per task epoch and per family of inputs (one item's duration or category swept from
  a reference sequence), fit a linear system with dynamic mode decomposition (PyDMD, 80 modes, with
  delay embedding), x[k+1] = Ax[k] + Bu[k], and follow each complex mode z = Φ†x, which turns by
  θ and scales by r per step (Eq. 1-2, p. 7, p. 16; fit quality C7, C8).
- Held item j rotates each mode about a fixed point set by its category, z* = (I-Λ)⁻¹β_j; its
  duration sets how far it turns (Eq. 3-4, p. 7).
- Phase retention between two times: the length of the mean over trials of
  exp(i × phase difference), averaged over modes weighted by each mode's variance at sequence end
  (Eq. 15-17, p. 15).

## Assumptions

- A1: The task is a synthetic ordered recall: symbols from 10 one-hot categories with random
  durations, low input noise, a blank retention period and then a go cue (Fig. 1, p. 3).
- A2: The network is a 256-unit leaky tanh RNN with leak 0.2, with or without fixed random
  transmission delays, trained by gradient descent with a curriculum (p. 15).
- A3: The network is one that learned the task; runs that failed are not analysed (reader's
  inference, p. 4, p. 14).
- A4: The network's responses to a family of similar input histories from one initial state, within
  one task epoch, are well described by a linear time-invariant system; the conclusions are local
  (App. A, p. 23).
- A5: Only stable modes, with eigenvalue magnitude at most 1, are considered (App. A.3, p. 25).
- A6: The two sequences compared by an order swap hold their two items for the same duration, at
  least 10 steps (App. A.2.3, p. 24, App. A.3.3, p. 26).
- A7: Modes are compared at a fixed input drive (and, for duration, a fixed state before the item),
  as the eigenvalue varies (reader's inference, Eq. 8, p. 12).

## Claims

- C1: Networks trained on 10-symbol sequences recall 5 to 15 symbols; accuracy falls beyond 10 and
  at 15 symbols is about 0.6 without delays and up to about 0.8 with them (read off the figure),
  against chance 1/15 [A1, A2, A3] (Fig. 2, p. 4).
- C2: Trained on durations of 10-30 steps, they recall durations up to 45 above chance (0.1); at
  41-45 steps about 0.2 without delays and about 0.4-0.57 with them (read off the figure)
  [A1, A2, A3] (Fig. 2, p. 4).
- C3: Delayed networks outperform the delay-free one at every tested sequence length and duration,
  although at length 5 the margin
  is within the error bars (read off the figure: about 0.91 without delays against about 0.92 for the
  lowest delayed model, bars overlapping) [A1, A2, A3] (Fig. 2, p. 4).
- C4: Delayed networks were easier to train: without delays the task was learned only with Muon,
  reaching about 90% accuracy, and failed with AdamW; with delays both optimisers learned it and
  exceeded 97%. The authors hypothesise that delays make oscillatory solutions easier for gradient
  descent to find [A1, A2] (p. 14).
- C5: Trained networks, with and without delays, show narrow-band oscillations during retention at
  frequencies that untrained networks with matched delays lack (their power is at low frequencies);
  longer delays go with a broader spread of frequencies [A1, A2, A3] (Fig. 4, p. 6).
- C6: Every network that learned the task showed oscillations during retention (the count is left
  as "n = N"), and they were present at every stage of the retention curriculum [A1, A2, A3]
  (p. 14, p. 15).
- C7: Replacing the state at the end of the stimulus and of retention with its linear
  reconstruction, and reading recall from the reconstructed trajectory, gives recall accuracy
  0.969 ± 0.034 (mean ± std), range 0.765 to 1.000 [A1, A2, A3, A4] (p. 7, App. C).
- C8: Reconstructions from the real (non-rotating) modes alone lose most of the recall (in the
  recall epoch at most about 0.3, in the earlier epochs at most about 0.8, read off the figures), so
  the oscillatory modes are necessary [A1, A2, A3, A4] (Fig. 10, Fig. 11, App. C, p. 29, p. 30,
  p. 31).
- C9: An item's duration is written as phase: holding the 6th item longer (10-30 steps) rotates a
  mode further about that item's fixed point, and in the modes whose end states vary most across
  trials the phase differences persist to the end of the sequence; variance-weighted phase
  retention is near 0.9 or higher in all 21 models, against a chance line near 0.2
  [A1, A2, A3, A4] (Fig. 6, p. 7, p. 9).
- C10: An item's category is written as a position in a constellation of points in each mode's
  complex plane that keeps its shape, approximately, to the end of the sequence; sweeping the 8th
  item's category, variance-weighted retention of phase relative to the centroid is about 0.8 or
  higher in all 21 models, against a chance line near 0.28 [A1, A2, A3, A4] (Fig. 7, p. 8, p. 10).
- C11: Phases written by the stimulus survive retention: retention between its onset and offset is
  near 1 in the duration sweep; in the category sweep medians are about 0.8-1.0, lower and more
  spread at longer delays, with whiskers down to about 0.45 [A1, A2, A3, A4] (Fig. 8, p. 8, p. 11).
- C12: Recall tolerates retention lengths of 240-400 steps because the recall-epoch modes whose
  phase varies with that length contribute little to the output logits; contribution-weighted phase
  dispersion stays at about 0.2 cycles or less in all 21 models (read off the figure)
  [A1, A2, A3, A4] (Fig. 9, p. 8, p. 11).
- C13: For telling apart two sequences that swap two items' categories (order), no non-oscillatory
  mode (real eigenvalue in [0,1]) maximises the separation of the end states; the best stable mode
  lies on the unit circle with non-zero angle, a sustained oscillation, and the best angle depends on
  the items' spacing and duration, so covering many needs a bank of frequencies
  [A4, A5, A6, A7] (Eq. 8-10, p. 12, p. 13, App. A.3.3).
- C14: With a single item, its category is best separated by a non-decaying non-oscillatory mode
  (eigenvalue 1), and so is a lengthening Δℓ ≥ 2 of its duration when the mode starts near zero (at
  Δℓ = 1 every mode on the unit circle ties); when the mode's state before the item is larger than
  2Δℓ times the drive, some oscillatory mode (angle π/Δℓ) beats every real one in [0,1]
  [A4, A5, A7] (Eq. 11-13, p. 13, App. A.3.1, p. 25, App. A.3.2).
- C15: Learned oscillatory modes are weakly damped, mostly with magnitude above 0.95 rather than 1
  [A1, A2, A3, A4] (p. 14).
- C16: Predicted, not tested: learned eigenvalues should move towards the unit circle as the number
  of categories (at fixed network size) and the sequence length grow [A2, A4, A5, A6, A7] (Eq. 9,
  p. 12, p. 14).
- C17: One linear system fits acceptably when one or two sequence positions vary jointly and
  degrades with three or more, though the network still recalls those combinations
  [A1, A2, A3, A4] (p. 14).
- C18: Oscillation tracks task success across training runs and is most robust with transmission
  delays [A1, A2] (p. 3).
- C19: The order and duration of items are written as phase, whereas item identity is carried by the
  direction of the input drive: in the fitted linear model the category determines which modes are
  driven, and duration and order determine the phase advance [A1, A2, A3, A4]
  (p. 3, Eq. 4, p. 7, p. 13).

## Implementation notes

- The loss is presumably a per-step cross-entropy on the softmax output over supervised steps
  (source: assumption).
- A recalled symbol is the largest output ("winner takes all") (source: Fig. 1, p. 3).
- Fig. 2 reports standard deviations over 10 random seeds with 10,000 evaluation trials per seed; we
  take these to be evaluation seeds on one trained model per d_max, since 21 models are reported for
  d_max 0-20 (source: assumption).
- The state-injection and real-modes-only checks look like they are on one example model (210
  points per panel is 10 categories × 21 durations) (source: assumption).

## Limitations / open questions

- The analysis is a switching linear one fitted around a reference sequence: it describes a local
  code, not the global combinatorial one, and cannot rule out that strongly nonlinear networks get
  the same generalisation without oscillating; how the regimes compose is left open (p. 14).
- One synthetic task and one architecture family with 256 units. Nothing tests another task, a
  gated RNN, a transformer or an agent; the link to brains is offered as a possible explanation
  (p. 13).
- Order, the dimension this note's reader cares about most, is not swept in any experiment: the
  sweeps vary one item's duration (Fig. 6) or category (Fig. 7), and none swaps two items. That
  order is held as phase (C19) is argued, not shown: it rests on the recall results, the fitted
  linear model (Eq. 4, Eq. 7) and the theory of C13, which assumes that fit (reader's reading,
  Fig. 6, Fig. 7, p. 7, p. 12).
- The paper is loose about category: p. 3 says identity is carried by the direction of the input
  drive, while the section on the category sweep is headed "Category is also encoded as phase"
  (compare C10; p. 3, p. 8).
- "Overwhelmingly" and C18 come with no count of runs, no success rate and no spectra of failed
  runs; the trainability numbers give no seeds or run counts, and the count in "(n = N)" is missing
  (Abstract, p. 3, p. 14).
- The delayed networks' "exceed 97%" does not match Fig. 2, where the smallest-delay models sit
  near 0.95 at the trained length (reader's reading of the figure, Fig. 2, p. 4, p. 14).
- The networks in Fig. 2 are described as trained only on 10-symbol sequences, but AdamW training
  includes a curriculum over 4-8 symbols; which optimiser each plotted model used is not stated
  (Fig. 2, p. 4, p. 15).
- C13 compares mode gains for a fixed drive and equal durations; it says what maximises end-state
  separation, not that gradient descent finds it, and its link to recall assumes noise margin is
  what limits (reader's reading, Eq. 8-10, p. 12, App. A.3, p. 25).
- Open question: would a network that is given ordered events during play, with rewards in place of
  supervised recall, hold order the same way, or with a counter or point attractors?

## Related

- related [[hochreiter1997long]]: the temporal-order benchmarks and copy-style long-lag tasks this task
  descends from; that paper solves order with gated cells, this one analyses how a leaky RNN holds it.
- related [[pascanu2013difficulty]]: trainability of plain RNNs on temporal order through long lags; here
  delays and the Muon optimiser play that part (C4).
- related [[diazortiz2026recurrent]]: theory of what recurrent learning does to the eigenvalues; in
  delayed recall they cluster around the multiple pole (C8 there), and outliers near a teacher show
  for a single pulse and in erf networks (C7, C12 there; compare C13, C15 here).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
