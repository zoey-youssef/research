---
id: mnih2014recurrent
title: Recurrent Models of Visual Attention
authors: [Volodymyr Mnih, Nicolas Heess, Alex Graves, Koray Kavukcuoglu]
year: 2014
venue: NeurIPS 2014
url: https://arxiv.org/abs/1406.6247
arxiv: 1406.6247
doi:
pdf_sha256: e45f6f1030054d23b7849d39158e340e2a7898f707decbea98d4eecbdd070e03
tags: [hard-attention, glimpse, reinforce, recurrent-policy, partial-observability]
area: representation-learning
area2: memory
status: read
read: 2026-12-17
---

# Recurrent Models of Visual Attention

## TL;DR

A recurrent agent (RAM) sees an image only through small retina-like glimpses and learns by
policy gradient where to look next. It beats similar-sized convnets on cluttered MNIST and
learns to track the ball in a toy Catch game; its compute doesn't grow with image size.

## Problem

Convolutional networks cost at least linear in the number of pixels, and sliding-window detectors
apply a classifier to thousands of windows (Sec. 1, p. 1). Saliency models pick regions by fixed
low-level rules and don't integrate information across fixations (Sec. 2, p. 2).

## Method

### Setup

- A partially observed decision process: at each step the agent senses the image x_t only through
  a glimpse at l_{t-1}, updates an internal state, then emits the next location l_t and an action
  a_t (Sec. 3.1, p. 3, p. 4).
- Data: MNIST (28×28), Translated MNIST (60×60), Cluttered Translated MNIST (60×60 with 4 and
  100×100 with 8 random 8×8 patches of other digits), and a 24×24 binary Catch game (Sec. 4,
  p. 6, p. 7, p. 8).

### Architecture and sizes

- Glimpse sensor: k square patches centred on l, the first g×g pixels, each next twice as
  wide, all resized to g×g and concatenated (Sec. 4, p. 5).
- Glimpse network: 128-unit hidden layers for the glimpse and for the location, combined into
  g of size 256 (Sec. 4, p. 5).
- Core: a rectifier RNN with 256 units for classification; 256 LSTM units for the game
  (Sec. 4, Sec. 4.1, Sec. 4.2, p. 5, p. 6, p. 8).
- Location policy: Gaussian over (x, y) with fixed variance, mean linear in the state, origin at
  the image centre (Sec. 4, p. 5).
- Action head: linear softmax; classification decides only at the last step N (Sec. 4.1, p. 6).
- Glimpses used: 8×8 one scale (MNIST), 12×12 with 3 scales (60×60), 12×12 with 4 scales
  (100×100), 6×6 with 3 scales (Catch) (Table 1, Table 2, Sec. 4.2, p. 6, p. 7, p. 8).

### Objective

- Maximise expected total reward with REINFORCE minus a learned baseline b_t (squared error to
  the reward to come) (Sec. 3.2, Eq. 1, Eq. 2, p. 4, p. 5).
- Hybrid loss for classification: cross-entropy trains the action head, core and glimpse
  networks; REINFORCE trains the location network. Reward is 1 at the last step if correct,
  else 0 (Sec. 3.2, Sec. 4.1, p. 5, p. 6).

### Training and compute

- SGD with momentum 0.9; learning rate and location variance chosen by random search (values
  not stated) (Sec. 4.1, p. 6).
- Translated digits are generated on the fly (Sec. 4.1, p. 6).
- Catch: each agent trained for 20 million frames (Sec. 4.2, p. 8). Hardware and time not
  stated.

### Design choices

- A baseline for variance reduction, with no ablation (Sec. 3.2, p. 5).
- The hybrid supervised loss where labels exist, with no ablation (Sec. 3.2, p. 5).
- Continuous rather than discrete locations (C7).
- Number of glimpses, varied per task (C2, C3, C4, C5).

## Assumptions

- A1: The information the task needs is in a few small regions that glimpses can find
  (reader's inference, Sec. 1, p. 1).
- A2: The tasks are small synthetic ones: MNIST digits with translation and clutter, and a
  24×24 binary one-ball game (Sec. 4, p. 5, p. 6, p. 8).
- A3: Ground-truth labels exist for the final action, for the hybrid loss on classification
  (Sec. 3.2, p. 5).
- A4: One object of interest per image or screen (reader's inference, Sec. 4).

## Claims

- C1: The number of parameters and the computation of the model can be set independently of the
  input image size, unlike a convnet whose cost grows with pixels [] (Sec. 1, Sec. 5, p. 2,
  p. 8).
- C2: On centred MNIST with one 8×8 glimpse scale, test error is 42.85% with 1 glimpse, 6.27,
  2.7, 1.73, 1.55 and 1.29% with 2 to 6, and 1.47% with 7; a two-layer 256-unit fully
  connected net on the whole image gets 1.35% [A2, A3] (Table 1a, p. 6).
- C3: On 60×60 Translated MNIST, RAM with 4, 6 and 8 glimpses errs 2.29, 1.86 and 1.84%,
  against 2.31% for a two-layer convnet and 7.56% and 3.7% for fully connected nets with 64
  and 256 units [A1, A2, A3, A4] (Table 1b, p. 6).
- C4: On 60×60 Cluttered Translated MNIST, RAM with 4, 6 and 8 glimpses errs 7.1, 5.88 and
  5.23%, against 7.83% for the convnet and 28.96% and 13.2% for the fully connected nets
  [A1, A2, A3, A4] (Table 2a, p. 7).
- C5: On 100×100 Cluttered Translated MNIST, RAM with 4, 6 and 8 glimpses errs 14.95, 11.58
  and 10.83% against the convnet's 16.51%, with RAM's capacity and computation unchanged from
  60×60 [A1, A2, A3, A4] (Table 2b, Sec. 4.1, p. 7, p. 8).
- C6: Trained only on the final catch reward, the best agent of a hyperparameter search plays Catch
  with a 6×6, 3-scale retina, catching the ball roughly 85% of the time, and learns to track the
  ball near the bottom of the screen without being told to [A1, A2, A4] (Sec. 4.2, p. 8).
- C7: With a discrete location action, policies over more than 25 locations were hard to learn
  [A2] (footnote 2, p. 5).
- C8: The learned glimpse policy skips empty or noisy areas and explores around the digit
  [A1, A2, A4] (Fig. 3, p. 7).
- C9: In preliminary experiments an added stop action learns to stop once confident; no numbers
  are given [A2] (Sec. 5, p. 8).

## Implementation notes

- The location head reads the core state; the glimpse network takes l_{t-1}; the first
  location is random (source: Sec. 4, p. 5, Sec. 4.1, p. 6).
- Location variance, learning rate, batch size and number of training examples are not given
  (source: assumption that a reimplementation must search them).

## Limitations / open questions

- No numbers for Catch beyond one best agent's roughly 85%, and no baseline for it (Sec. 4.2,
  p. 8; the second point is the reader's observation).
- The convnet baseline is described with 8 filters in Table 1's caption (p. 6) and 16 in the
  text (Sec. 4.1, p. 6).
- Training is through REINFORCE on tiny inputs; the paper names large-scale object recognition
  and video as future work (Sec. 5, p. 8).
- Open question: with one glimpse per step, can it follow many independent hazards, as in a
  shoot-'em-up?

## Related

- related [[fry2026active]]: foveated tokens with a persistent spatial memory on a pretrained
  ViT; its fixations come from outside, where this paper learns them.
- related [[zhang2020atarihead]]: predicted human gaze, rather than a learned glimpse policy,
  used to help behaviour cloning on Atari (zhang2020atarihead#C6).
- related [[ryoo2021tokenlearner]]: a differentiable alternative that learns a few soft spatial
  attention maps to cut the tokens a model processes.
- related [[crawford2019spatially]]: also evaluated on scattered MNIST digits, but attends to all
  positions in parallel instead of one learned glimpse at a time.
- related (our setting): ours, untested. The closest of this batch to our agents (RL from pixels
  under partial observation, policy gradient with a baseline): "where to look" could be an extra
  action head beside the game actions in PPO. The paper's evidence is tiny toy tasks.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
