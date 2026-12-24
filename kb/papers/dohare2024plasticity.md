---
id: dohare2024plasticity
title: "Loss of plasticity in deep continual learning"
authors: [Shibhansh Dohare, J. Fernando Hernandez-Garcia, Qingfeng Lan, Parash Rahman, A. Rupam Mahmood, Richard S. Sutton]
year: 2024
venue: Nature 2024
url: https://www.nature.com/articles/s41586-024-07711-7
arxiv: 2306.13812
doi: 10.1038/s41586-024-07711-7
pdf_sha256: 273b70522c1c428744b1e9abf2f7523c08845a2d5ecb3ee0959c825eefdadccd
tags: [plasticity, continual-learning, continual-backpropagation, dormant-neurons, network-capacity, ppo, weight-decay]
area: rl-algorithms
area2: training-tuning
status: read
read: 2026-12-23
---

# Loss of plasticity in deep continual learning

<!-- The published open-access Nature article was read (26 pages with Methods and Extended Data), not
the arXiv preprint 2306.13812, whose title is "Maintaining Plasticity in Deep Continual Learning". -->

## TL;DR

Standard backprop slowly loses the ability to learn over long task sequences and long PPO runs, ending
no better than a linear model or with a collapsed policy. L2 decay helps; reinitialising a few
low-use units continually ("continual backpropagation") helps most. It does not address forgetting.

## Problem

Deep networks are usually trained once and frozen. Whether they can keep learning from a changing
stream was unsettled (Abstract, p. 1).

## Method

### Setup

- Continual ImageNet (a sequence of two-class tasks), class-incremental CIFAR-100, Online Permuted
  MNIST, Slowly-Changing Regression, and PPO on simulated locomotion: Ant with friction changed every
  2M steps, stationary Ant, Hopper and Walker (pp. 1-5, pp. 8-10, p. 13).

### Architecture and sizes

- ImageNet: 3 convolutional and 3 fully connected layers (p. 24). CIFAR-100: an 18-layer ResNet (p. 9,
  p. 22). MNIST: 3 hidden layers of 100 to 10,000 units (p. 10). Regression: 5 hidden units (p. 25).
- PPO: separate policy and value MLPs of 2×256 ReLU units; Adam step 1e-4, buffer 2,048, 10 epochs,
  minibatch 128, clip 0.2, γ 0.99, λ 0.95, no input normalisation, no gradient clipping (p. 13,
  p. 26).

### Objective

- The task's usual loss, plus, for continual backpropagation, a generate-and-test step: each unit has
  a utility, a running mean (decay 0.99) of |output| times the sum of |outgoing weights|; in each layer
  a small fraction (replacement rate) of units older than a maturity threshold, those of lowest
  utility, get fresh incoming weights and zero outgoing weights (Eq. 1, Alg. 1, p. 8).

### Training and compute

- 30 runs for most results, 100 for changing-friction Ant; PPO runs of 20M to 100M steps (Fig. 3,
  Fig. 4, p. 4, p. 5, p. 21). The authors say such a study needs 3 to 4 orders of magnitude more
  compute than training one network (p. 2). No time cost of continual backpropagation is stated.

### Design choices

- Zero outgoing weights so a new unit doesn't change the function; a maturity threshold so it isn't
  replaced at once (p. 8).
- In PPO, continual backpropagation is run with light L2 because without it results were very
  sensitive to settings (p. 5).
- Adam β1 = β2 = 0.99 ("tuned PPO") to avoid large weight changes (C8) (p. 13).

## Assumptions

- A1: Learning goes on over a long changing stream, or far past the usual run length: thousands of
  tasks, or tens of millions of steps (p. 6, p. 13).
- A2: The measure is the ability to learn what is current; the benchmarks mostly don't test retention
  of earlier tasks (p. 14).
- A3: The networks are the ones tested: small ReLU conv nets and MLPs, a ResNet-18 (p. 9, p. 22,
  p. 24).
- A4: The RL results are PPO with 2×256 MLPs on state-based MuJoCo locomotion (p. 13, p. 26).
- A5: The learner has no large replay buffer (p. 14).

## Claims

- C1: In Continual ImageNet, backpropagation reaches up to 88% on early tasks and by task 2,000 has
  lost much of that at every step size, ending between about 74% and 78.5% against 77% for a linear
  network (read from the plot) [A1, A2, A3] (Fig. 1, p. 2).
- C2: In class-incremental CIFAR-100, the incrementally trained ResNet-18 beats one trained from scratch
  up to 40 classes, then falls behind, 5% lower at 100 classes; Shrink and Perturb loses less and
  continual backpropagation not at all [A1, A3] (p. 3, Fig. 2, p. 3).
- C3: Wider networks lose plasticity more slowly but still lose it: on Online Permuted MNIST with 100,
  1,000 and 10,000 units per layer the loss is largest for the small ones, and even the largest show
  some (width 100 falls from about 93% to below 88% within 150 tasks, width 10,000 by under half a
  point from its peak, read from the plot) [A1, A2, A3] (p. 10, p. 19).
- C4: The loss occurs across step sizes, rates of distribution change and six activation functions
  (sigmoid, tanh, ELU, leaky ReLU, ReLU, Swish); it is severe for ReLU and tanh and milder for ELU
  [A1, A2, A3] (p. 10, p. 18, p. 19).
- C5: It goes with three measurable changes: a rising share of dead or dormant units, a growing average
  weight magnitude, and a falling rank of the representation; the authors say each only partly explains
  it [A1, A3] (p. 11, p. 19).
- C6: Adam, Dropout and online normalisation worsen the loss on Online Permuted MNIST; L2 reduces it,
  and Shrink and Perturb almost removes it, but both help only in a narrow range of settings; continual
  backpropagation shows no loss [A1, A3] (p. 12, p. 13, Fig. 1, p. 2, p. 20).
- C7: Standard PPO on Ant with friction changed every 2M steps does well at first, then does worse and
  worse; tuned Adam helps but still declines; L2 and continual backpropagation with L2 largely keep
  performance (100 runs). At 20M steps reward is about 2,700 for tuned PPO and over 4,000 for both L2
  methods; standard PPO is at 0 from about 10M (read from the plot) [A1, A4, A5] (pp. 4-5, Fig. 3,
  p. 4).
- C8: Standard Adam (β1 0.9, β2 0.999) makes PPO's largest weight changes much larger than β1 = β2 =
  0.99 does, and PPO with the latter performs much better [A4] (p. 13, p. 21).
- C9: On stationary Ant, standard PPO rises for about 3M steps and then collapses, failing every episode
  after 20M; tuned PPO collapses later. Both end with about 55-60% of units dormant against about 5%
  with L2 or continual backpropagation; stable rank falls from about 95 to 25 or below (about 70 with
  L2, 83 with continual backpropagation); mean absolute weight grows from about 0.055 to 0.115
  (standard) and 0.105 (tuned), against about 0.01 (L2) and 0.03 (continual backpropagation) (read
  from the plot, 30 runs) [A1, A4, A5] (p. 5, Fig. 4, p. 5).
- C10: With L2, stationary Ant holds at about 4,000 reward; continual backpropagation with L2 keeps
  improving to nearly 5,000, with few dormant units (under about 5%), high stable rank and steady
  weights (read from the plot) [A1, A4, A5] (p. 5, Fig. 4, p. 5).
- C11: In PPO, L2 alone avoided degradation only at weight decay 1e-3, which left the agent stuck at a
  suboptimal policy; with continual backpropagation a decay of 1e-4 sufficed. The combination is
  sensitive to the replacement rate, not to the maturity threshold or decay [A1, A4, A5] (p. 13).
- C12: In a preliminary comparison on Ant, PPO with ReDo and L2 beats standard PPO but still degrades
  and ends below PPO with L2 alone: at 100M steps about 3,500 for ReDo with L2, 4,000 for L2 and 5,000
  for continual backpropagation with L2 (read from the plot) [A1, A4, A5] (p. 13, p. 21).
- C13: PPO's drop in a stationary environment has two causes: forgetting (the good policy once learned
  is gone) and loss of plasticity (it can't be relearned) [A1, A4, A5] (p. 13).
- C14: Continual backpropagation does not address forgetting: its utility only counts usefulness for
  current data [] (p. 14).
- C15: Loss of plasticity accumulates over tasks and may not appear with few of them, so for one round
  of fine-tuning the authors don't expect a large gain from these methods [A1] (p. 6, p. 14).
- C16: In stationary Ant the logged signals move before reward does, at different levels in different
  runs: tuned PPO has about 35% dormant units and stable rank about 35 by 5M steps with reward still
  near its peak of about 4,000, while standard PPO's reward starts falling at about 3M with only about
  5-10% dormant (read from the plot) [A1, A4, A5] (Fig. 4, p. 5).
- C17: A falling rank or more dead units does not by itself mean more loss. On Online Permuted MNIST,
  L2 ends with more dead units than plain backpropagation (about 24% against 19%) and lower effective
  rank (about 8 against 28, scaled to 100) yet loses less accuracy (read from the plot); Dropout's
  worse loss is not explained by the three measures, and the authors say a falling rank is not in
  itself necessarily a problem [A1, A3] (p. 11, p. 12, p. 20).
- C18: Without mitigation up to 25% of units die after 800 MNIST tasks at step size 0.01; with Adam the
  share of dead units rises early to about 60% [A1, A3] (p. 11, p. 12).
- C19: On Continual ImageNet, L2, Shrink and Perturb and continual backpropagation keep improving over
  5,000 tasks, to about 89%, 89% and 90.5% (read from the plot) [A1, A2, A3] (Fig. 1, p. 2).
- C20: On Hopper and Walker, standard PPO degrades; L2 alone still degrades in one of the two (Hopper
  in the plot and its caption, Walker in the text), continual backpropagation with L2 in neither
  [A1, A4, A5] (p. 13, p. 21).

## Implementation notes

- Signals to log: share of dead or dormant units (here: active less than 1% of the time), stable or
  effective rank of the penultimate layer, mean absolute weight (source: Fig. 2, p. 3, p. 11,
  Eq. 2, p. 11).
- Stable rank: the smallest k whose top singular values hold over 99% of the sum (source: p. 9).
- PPO settings for continual backpropagation: replacement rate 1e-4, maturity threshold 1e4, weight
  decay 1e-4 (source: p. 13). Using the instantaneous utility of a minibatch works about as well as the
  running mean (source: p. 21).
- How to apply the utility to convolutional filters or an LSTM core is not given in this article
  (source: assumption).
- Code: github.com/shibhansh/loss-of-plasticity, not opened (source: p. 15).

## Limitations / open questions

- Stated: the utility is a heuristic; which properties of initialisation matter is unclear (p. 14).
- No RL experiment varies network size; the width result (C3) is supervised (reader's observation).
- No single level of dormancy or rank separates a healthy run from a failing one in C16, so these
  signals are read as trends within a run (reader's inference).
- The abstract says plasticity is kept indefinitely only by algorithms that continually inject
  diversity (p. 1), yet L2, which adds no randomness, keeps improving in Continual ImageNet (C19) while
  it falls short in MNIST and in one locomotion task (reader's observation).
- Forgetting in PPO is named (C13) but never measured apart from loss of plasticity (reader's
  observation).
- The text says L2 alone showed some degradation in Walker-v3 (p. 13); the Extended Data caption and
  plot show it in Hopper-v3 (p. 21).
- Open question: does any of this show within about 1M steps of a PPO run? Here the decline takes
  millions of steps (reader's question).

## Related

- related [[sokar2023dormant]]: dormant units and recycling in value-based RL. Its C18 finds ReDo's and
  continual backprop's selection metrics similar in DQN on a shared fixed schedule; C12 here has ReDo
  and L2 behind in PPO.
- related [[wolczyk2024forgetting]]: retention methods against forgetting in fine-tuning, the problem
  C14 leaves open.
- related [[andrychowicz2021matters]]: PPO settings on MuJoCo at 1-2M steps, far shorter than here.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
