---
id: ni2022recurrent
title: Recurrent Model-Free RL Can Be a Strong Baseline for Many POMDPs
authors: [Tianwei Ni, Benjamin Eysenbach, Ruslan Salakhutdinov]
year: 2022
venue: ICML 2022
url: https://arxiv.org/abs/2110.05038
arxiv: 2110.05038
doi:
pdf_sha256: 9086edbe748f53c609f3a6f675b58a8b095c3499336c1f6fb4b6c6d54454d1f0
tags: [partial-observability, recurrent-policy, off-policy, meta-rl, robust-rl, baselines]
area: rl-algorithms
area2: memory
status: read
read: 2026-12-26
---

# Recurrent Model-Free RL Can Be a Strong Baseline for Many POMDPs

## TL;DR

A tuned off-policy recurrent actor-critic (separate RNNs, TD3 or SAC) is at least comparable to
specialised methods on 18 of 21 environments from 6 benchmarks. Which RNN inputs, RL algorithm
and context length work best depends on the task.

## Problem

A recurrent policy on a model-free algorithm applies to any POMDP, yet earlier work reported it
doing poorly against specialised methods for meta-RL, robust RL, generalisation and temporal
credit assignment. The paper asks whether implementation choices explain this
(Sec. 1, pp. 1-2).

## Method

### Setup

- Agent inputs are some of past observations, actions, rewards and done flags, written o, a, r,
  d (Sec. 4, p. 4).
- 6 benchmarks, 21 environments: PyBullet locomotion with velocities ("-P") or positions ("-V")
  removed (8); meta-RL from off-policy variBAD (3) and on-policy variBAD (3); robust RL (3)
  and generalisation (2) with hidden dynamics parameters; Delayed-Catch and Key-to-Door with
  pixel observations and discrete actions (2) (App. D, pp. 18-20).
- References in the plots: an oracle policy given the hidden state (an MDP), a memoryless
  "Markovian" policy on the current observation, and a random policy (Sec. 5.1, p. 6).

### Architecture and sizes

- Separate actor and critic, each with its own embedders and a 1-layer LSTM or GRU of 128 units;
  the current observation also goes straight to the MLP, past the RNN (App. B, pp. 16-17,
  Table 5, p. 18).
- Embedders: observation 32, previous action 16, reward 16; MLP [256, 256] ([128, 128, 128] for
  meta-RL, [128, 128] and a 2-layer CNN observation embedder for the pixel tasks); the critic has
  two Q heads (Table 5, p. 18, Fig. 7, p. 16).

### Objective

- The off-the-shelf TD3 or SAC (SAC-Discrete for the pixel tasks) objectives over sequences
  (Sec. 4, p. 5, Sec. 5.1, p. 8).

### Training and compute

- Adam, learning rate 3e-4, γ = 0.99, target smoothing 0.005, replay 1e6, batch 64 (32 for
  meta-RL and pixel tasks), orthogonal RNN initialisation (Table 5, p. 18).
- Environment / gradient steps: meta-RL 5M / 0.1M, standard POMDP 1.5M / 1.5M, robust and
  generalisation 3M / 0.6M, credit assignment 5M / 1.25M (Table 5, p. 18; the per-environment
  steps differ in Table 7, p. 21).
- Sampled sub-sequences of the context length, zero-padded, zero initial hidden state (App. B,
  p. 17).
- RTX 2080 Ti and Xeon Gold 6148; runs fit in 72 h; 4 seeds per variant; final performance is
  the average over the last 20% of steps (App. A.2, p. 15, App. B, p. 16, App. C, p. 17).

### Design choices

- Separate rather than shared actor and critic RNN (C10).
- Off-policy backbone (TD3 or SAC) rather than PPO or A2C (C4, C11).
- LSTM or GRU (C12).
- Context length per task, 64 as the starting point (C13, C14).
- Past actions and rewards as inputs where they reveal the hidden state (C15).
- One best variant per benchmark, chosen by normalised return, with no per-task tuning
  (Sec. 5.1, p. 6, App. C, p. 17).

## Assumptions

- A1: Recurrent off-policy actor-critic (TD3, SAC or SAC-Discrete) with a replay buffer and zero
  initial hidden state (Sec. 4, p. 5, App. B, p. 17).
- A2: Actor and critic have separate RNNs, and the current observation bypasses the RNN
  (App. B, pp. 16-17).
- A3: Tasks are simulated control with low-dimensional state-vector observations, apart from two
  small pixel gridworlds with discrete actions (App. D, pp. 18-20).
- A4: The hidden variable is fixed within an episode (meta-RL, robust RL, generalisation)
  (Table 1, p. 4).
- A5: The hidden variable is the removed velocity or position part of the state (standard POMDP
  tasks) (App. D.1, p. 18).
- A6: The reported variant is picked per benchmark from the tuning options, using the same 4 seeds
  it is reported on (reader's inference, App. C, p. 17).
- A7: Methods are compared at equal or stated environment steps, not at equal wall-clock time
  (reader's inference, Sec. 5.1, p. 7).

## Claims

- C1: One variant per benchmark is at least comparable to prior specialised methods on 18 of 21
  environments, with greater sample efficiency and asymptotic performance
  [A1, A2, A3, A6, A7] (Abstract, Sec. 5.1, p. 6).
- C2: On the velocity- or position-removed tasks the recurrent agent beats the memoryless policy on
  6 of 8 (e.g. Cheetah-P 2693 against about 900, Hopper-P 2133 against about 500, Hopper-V 1495
  against about 230) but not on Ant-P (348 against about 1100) or Walker-V (121 against about 220);
  memoryless values read from the curves [A1, A2, A3, A5, A6] (Table 7, p. 21, Fig. 9, p. 22, Fig.
  10, p. 23).
- C3: It outperforms the model-based POMDP method VRM on most of the 8 occlusion environments,
  with VRM trained for 0.5M steps (both at 0.5M in Fig. 22), training about 5 times faster and able
  to reduce RAM use by 200 times [A1, A2, A3, A5, A6, A7]
  (Sec. 5.1, p. 6, App. A.2, p. 15, App. E.4, p. 20, Fig. 22, p. 33).
- C4: It outperforms the popular recurrent PPO-GRU and A2C-GRU implementations on most occlusion
  tasks, but on Ant-P PPO-GRU reaches about 2000 and A2C-GRU about 900 against its 348, and PPO-GRU
  is also higher on Walker-V [A1, A2, A3, A5, A6] (Fig. 1, p. 1, Fig. 9, p. 22, Fig. 10, p. 23).
- C5: It beats off-policy variBAD on Semi-Circle (94 against about 82) and Wind (63 against about
  47, curve readings) and is at least comparable on Cheetah-Vel, where the memoryless policy stays
  far below [A1, A2, A3, A4, A6, A7] (Sec. 5.1, p. 7, Fig. 11, p. 24).
- C6: Against on-policy variBAD it is better on Cheetah-Dir but worse on Ant-Dir and Humanoid-Dir,
  which the authors put down to on-policy methods doing better on the fully observed versions
  [A1, A2, A3, A4, A6, A7] (Sec. 5.1, pp. 6-7, Fig. 12, p. 25).
- C7: On the robust tasks it has better worst-case return than MRPO, which optimises the worst
  case, and over 80% better sample efficiency, but is 17.5 times slower in wall-clock time for the
  same steps [A1, A2, A3, A4, A6, A7] (Sec. 5.1, p. 7, Table 4, p. 15).
- C8: In generalisation to new dynamics it is on par with EPOpt-PPO-FF in interpolation and better
  in extrapolation, without access to the dynamics parameters
  [A1, A2, A3, A4, A6] (Sec. 5.1, p. 7, Fig. 14, p. 27).
- C9: On Delayed-Catch and Key-to-Door it solves the tasks (39.8 of 40; success 0.996) with 100
  times fewer samples than IMPALA+SR [A1, A2, A3, A6] (Sec. 5.1, p. 8, Table 7, p. 21).
- C10: Sharing one RNN between actor and critic fails to learn on Semi-Circle, with much larger RNN
  gradient norms, and does worse on Pendulum-V, where the shared norm is about that of the separate
  critic and large only against the separate actor's; the authors suggest the critic's gradient
  dominates [A1, A3] (Sec. 5.2, p. 8, Fig. 6, p. 8, App. E.3, p. 20, Fig. 21, p. 32).
- C11: Off-policy TD3 or SAC backbones generally do better than on-policy ones in recurrent
  model-free RL; TD3 is the best in 4 of 5 benchmarks, while SAC beats TD3 on harder dynamics (Ant-P
  310.7 to 2123.5); Walker-V and Ant-Dir are exceptions where on-policy wins [A2, A3] (Sec. 5.2, pp.
  8-9, Table 3, p. 9).
- C12: LSTM and GRU generally do not differ significantly, though GRU raises Walker-Robust's
  worst return from 765.9 to 931.3 [A1, A2, A3] (Sec. 5.2, p. 9, Table 3, p. 9).
- C13: The best context length is task-specific: 64 is in most benchmarks' best variant, yet 400
  improves Cheetah-Vel by 14% and 5 gives 1.4 times Hopper-Generalize and 2.2 times Walker-V
  [A1, A2, A3] (Sec. 5.2, p. 9, Table 3, p. 9).
- C14: With velocities hidden (the 4 "-P" tasks), context length 5 ends far below 64 (curve
  readings at 1.5M steps, averaged over other factors: Ant-P about 400 against 1300, Cheetah-P
  1200 against 2300, Hopper-P 500 against 2000, Walker-P 500 against 1200)
  [A1, A2, A3, A5] (App. E.2, p. 20, Fig. 16, p. 28).
- C15: Adding past rewards to the inputs raises Walker-P from 981.6 to 1345.0; conditioning on
  past information beyond observations and actions can add up to 30%
  [A1, A2, A3, A5] (Sec. 4, p. 4, Table 3, p. 9).
- C16: Policies given the hidden state often do worse than the recurrent agent when they share its
  hyperparameters; the authors expect tuning would put them above
  [A1, A3] (Sec. 5.1, p. 8).

## Implementation notes

- A two-dimensional replay buffer of transitions with episode ends and on-the-fly masks, so no
  zero padding is stored (source: App. A.1, p. 15).
- Gradient steps per environment step are a setting, usually 1.0 or less for speed
  (source: App. A.1, p. 15).
- Entropy temperature is tuned automatically for SAC; 0.1 for SAC-Discrete on the pixel tasks
  (source: Table 5, p. 18).
- Authors' code (source: p. 1): https://github.com/twni2016/pomdp-baselines
- For a recurrent PPO the paper gives no tuned settings; its PPO-GRU is a shared-encoder
  implementation taken from Kostrikov (2018) (source: Table 2, p. 5, Fig. 1, p. 1).

## Limitations / open questions

- Slower than the on-policy comparisons in wall-clock time (Sec. 5.1, p. 7).
- The paper's counts disagree: the text says it beats VRM on 6 of 8 environments (p. 6), Fig. 22's
  caption says 7 of 8 at 0.5M steps (p. 33); 18 of 21 adds up only with 7 (reader's count).
- The text says hyperparameters are not tuned per task within a benchmark (p. 6), but Table 7
  lists three input variants in the off-policy variBAD benchmark (`ord` Semi-Circle, `oad` Wind,
  `oard` Cheetah-Vel) (p. 21).
- On Cheetah-Vel the recurrent agent's and variBAD's bands overlap at the end and variBAD's curve
  is above until about 3-4M steps, so the better sample efficiency the Fig. 11 caption asserts is
  not visible there (p. 24).
- Sec. 5.2 says the shared architecture failed to learn both test tasks (p. 8), but Fig. 21 shows
  it learning partly on Pendulum-V (p. 32).
- Table 3's starting values differ slightly from Table 7's for some environments (Cheetah-Vel
  -85.2 against -84.7) (p. 9, p. 21).
- Open question (reader): no comparison against stacked frames; the memoryless baseline sees one
  observation, and context length 5 is a truncated RNN, not a stacked input.
- Open question (reader): the standard POMDP observations are vectors, so how the findings carry to
  image input and PPO is not tested.
- Open question (reader): no critic gets the hidden state; the oracle's policy and critic both do,
  so asymmetric critics are not studied.

## Related

- related [[hausknecht2015deep]]: recurrent Q-learning on Atari, where stacked frames were compared
  with recurrence.
- related [[ni2023decoupling]]: same first author; separates memory length from credit-assignment
  length and returns to these occlusion tasks with transformers.
- related [[kapturowski2019recurrent]]: studies zero against stored initial hidden states in replay,
  where this paper uses zeros for simplicity.
- related [[morad2023popgym]]: benchmarks many memory models under recurrent PPO.
- related [[pleines2025memorygym]]: recurrent PPO (GRU and Transformer-XL) with pixel input, the
  on-policy setting this paper does not tune.
- related [[grigsby2024amago]]: a later off-policy in-context agent that compares with a recurrent
  off-policy baseline on Half-Cheetah velocity ([[grigsby2024amago#C4]]).
- related [[baisero2022unbiased]]: which critic is valid when it may see the state.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
