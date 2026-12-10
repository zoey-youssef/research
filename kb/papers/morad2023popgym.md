---
id: morad2023popgym
title: "POPGym: Benchmarking Partially Observable Reinforcement Learning"
authors: [Steven Morad, Ryan Kortvelesy, Matteo Bettini, Stephan Liwicki, Amanda Prorok]
year: 2023
venue: ICLR 2023 conference
url: https://arxiv.org/abs/2303.01859
arxiv: 2303.01859
doi:
pdf_sha256: b816188b34bb95450ca0f815380b1a35dc1ef1c161c68e7555cf15746940c58d
tags: [memory, benchmark, pomdp, ppo, recurrent, rllib]
area: memory
area2: rl-algorithms
status: read
read: 2026-12-10
---

# POPGym: Benchmarking Partially Observable Reinforcement Learning

## TL;DR

POPGym: 15 small partially observable environments and 13 memory baselines on RLlib, run with PPO.
In its 1700-trial study GRUs are the best general memory model, an MLP wins almost all navigation
tasks, and S4D, DNC and the linear-attention models are among the worst.

## Problem

Partially observable RL benchmarks are mostly 3D first-person navigation: slow, pixel-based, and
with one kind of POMDP; and RL libraries offer at most frame stacking and an LSTM, so there was no
large comparison of memory models in RL (Sec. 1, p. 1; Sec. 1.1, p. 2; Sec. 2.3-2.4, pp. 3-4).

## Method

### Setup

- 15 environments, each with at least three difficulties and randomly generated levels, tagged
  diagnostic, control, noisy, game or navigation; per-episode reward is bounded in [-1, 1]
  (Sec. 1.1, p. 2; Sec. 3, p. 4). Observations are low-dimensional (vectors or small grids), not
  pixels (Abstract, p. 1).
- Environments: Repeat First, Repeat Previous, Autoencode, Stateless Cartpole, Stateless
  Pendulum, their noisy variants, Multiarmed Bandit, Higher Lower, Count Recall, Concentration,
  Battleship, Mine Sweeper, Labyrinth Explore and Labyrinth Escape (Sec. 3.1, pp. 5-6).
- Maximum episode length 1024 (Table 2, p. 15).

### Architecture and sizes

- 13 memory baselines behind one API (`memory_forward`, `initial_state`): MLP, positional MLP,
  Elman, LSTM, GRU, IndRNN, DNC, FART, FWP, frame stacking, TCN, LMU and S4D (Sec. 4, pp. 6-7).
- One outer model for all: observation projected to 128, a linear layer plus LeakyReLU of 128, the
  memory model, then actor and critic MLP heads of width 128; recurrent state capped at 256
  dimensions for every model, so tensor-product models (FWP, FART, S4D) have fewer parameters
  (App. A, p. 15). Frame stacking and TCN use a window of 4; LMU window 64 (App. A.2, p. 15).

### Objective

- PPO (via RLlib) for everything: batch 65536, minibatch 8192, learning rate 5e-5, 30 SGD
  iterations, GAE lambda 1.0, gamma 0.99, entropy coefficient 0.0, BPTT truncation unlimited
  (Table 2, p. 15). The metric is the max-mean episodic reward (MMER): the maximum over epochs of
  the mean episode reward (Sec. 5, p. 8).

### Training and compute

- 3 trials for each model and each of 3 difficulties on each environment, over 1700 trials, 15M
  environment steps each (Sec. 5, p. 8; App. B, p. 16). The abstract says many baselines converge
  within two hours on one consumer GPU (p. 1).
- Hyperparameters were found by trial and error on Repeat First and Repeat Previous only, then made
  more conservative (App. A, p. 15).

### Design choices

- Low-dimensional observations to cut compute: C1, C2, C9.
- Cap on recurrent state size so models are compared at equal storage (App. A, p. 15): C3.
- Navigation tasks kept but reported with and without: C3, C5.

## Assumptions

- A1: PPO is the only algorithm run, with one set of hyperparameters chosen on Repeat First and
  Repeat Previous, with unlimited BPTT truncation and episodes capped at 1024 steps (Sec. 5, p. 8,
  Table 2, p. 15, App. A, p. 15).
- A2: Environments are small, low-dimensional-observation POMDPs with random level generation
  (Sec. 1.1, p. 2).
- A3: Every memory model gets a recurrent state of at most 256 dimensions (App. A, p. 15).
- A4: Scores are MMER, the best epoch's mean episode reward, so the numbers are selected maxima,
  with 3 trials per setting (Sec. 5, p. 8).
- A5: 15M environment steps per trial (App. B, p. 16).
- A6: The environments have low-dimensional observations and test memory capacity or duration; the
  paper contrasts them with 3D benchmarks trained for hundreds of billions of timesteps (Sec. 2.3, p. 3).
- A7: The efficiency figures use random inputs, a recurrent state of 256, batch 64, episode length 1024,
  a 3 GHz Xeon Gold CPU and a 2080 Ti GPU, mean and 95% interval over 10 trials (Fig. 2, p. 7).

## Claims

- C1: POPGym has 15 environments, each with at least 3 difficulty settings and random levels, and
  13 memory baselines in RLlib, which the authors call the most in one RL library [A2] (Abstract, p. 1,
  Sec. 1.1, p. 2).
- C2: Environment throughput in frames per second on a Colab free tier and a Macbook Air (2020),
  e.g. Autoencode 121,756 and 251,997, Repeat First 23,895 and 155,201, Stateless Pendulum 8,168 and
  26,358, Labyrinth Escape 1,399 and 41,122, Labyrinth Explore 1,374 and 30,611 [A2] (Table 1, p. 6).
- C3: Averaged over all environments, the mean MMER (raw, in [-1, 1]; the table beside Fig. 3's
  normalised box plot) is GRU 0.349, IndRNN 0.259, LSTM 0.255, Elman 0.249, TCN 0.233, LMU 0.229, frame
  stack 0.190, FART 0.138, FWP 0.112, MLP 0.067, DNC 0.065, PosMLP 0.064, S4D -0.180; without the
  Labyrinth tasks GRU 0.326 stays best, then IndRNN 0.302, LSTM 0.294 [A1, A3, A4, A5] (Fig. 3, p. 8).
- C4: Models that surpass LSTM and GRU on supervised sequence tasks (IndRNN, LMU, FART, S4D, DNC,
  TCN, as the paper cites) mostly do not in POPGym: GRU, IndRNN (0.259, at or above LSTM's 0.255),
  LSTM and Elman lead, while FWP (0.112), FART (0.138), DNC (0.065) and S4D (-0.180) are "some of
  the worst contenders"; S4D is unstable and often crashed from exploding weights; the authors say the
  cause of the gap is unclear [A1, A3, A4, A5] (Sec. 6, p. 8, Fig. 3, p. 8).
- C5: On the navigation tasks the memory-free MLP gets the highest score on almost all of them,
  beating every memory model (Fig. 4); in the per-environment table (MMER in [-1, 1], 3 trials), on
  Labyrinth Explore Hard MLP 0.858, GRU 0.796, TCN 0.559, LSTM -0.206, and on Labyrinth Escape Hard
  MLP -0.245 (σ 0.948) against between -0.733 and -0.907 for every other model, while on Escape Medium
  GRU scores 0.230 against MLP's -0.093; the authors say this fits their wall-following hypothesis,
  "raises doubts" about models evaluated only on navigation, and ask whether new methods win "just
  because" they have more trainable parameters [A1, A2, A3, A4, A5] (Sec. 2.3, p. 3, Sec. 6, pp. 8-9, Fig. 4, p. 9,
  Table 3, pp. 29-30).
- C6: The positional MLP (current timestep as input) nearly solves Stateless Cartpole Easy, notably
  better than the MLP, and regularly beats the MLP elsewhere outside masked control; the authors
  recommend it as a standard baseline [A1, A3, A4, A5] (Sec. 6, p. 9, Fig. 4, p. 9).
- C7: On Autoencode and Battleship, all 13 models converge to nearly the same reward, and memory
  models do not noticeably outperform the MLP, which the authors suspect is a limitation of PPO and
  not of the memory models [A1, A4, A5] (Sec. 6, p. 9, Fig. 4, p. 9).
- C8: Elman networks perform on par with LSTM and have some of the best parameter and memory
  efficiency of any model; the authors recommend GRUs for performance and Elman nets for
  efficiency [A1, A3, A4, A5, A7] (Sec. 6, p. 8, Fig. 2, p. 7).
- C9: Cost: partially observable environments with pixel observations often take about 10 times
  longer to converge than fully observable counterparts, and 3D benchmarks need hundreds of
  billions of timesteps or multiple weeks of GPU training; the authors give this as the
  motivation for low-dimensional environments [A2, A6] (Sec. 2.3, p. 3).
- C10: Many of the baselines converge within two hours of training on a single consumer-grade GPU on
  POPGym's environments [A2, A5] (Abstract, p. 1, Sec. 1.1, p. 2).

## Implementation notes

- Memory API: implement `memory_forward` and `initial_state`; built on RLlib with PPO, IMPALA and
  DQN hookable (source: Sec. 4, p. 6; Sec. 5, p. 8).
- FART and FWP need a positional encoding that the original papers omit (source: Sec. 4, p. 7).
- Code at https://github.com/proroklab/popgym; experiments on commit e397e5e (DiffNC runs: 33b0995,
  10M steps) (source: App. B, p. 16).
- A tensor-product recurrent state of 256^2 dimensions was deliberately not allowed, because that
  would let FWP/FART store every observation without compression (source: App. A, p. 15).

## Limitations / open questions

- Only PPO is run for compute reasons; the authors suggest ablating R2D2 and other algorithms
  (Sec. 5, p. 8; Sec. 6, p. 9).
- Hyperparameters are not optimised per model; S4D may need further tuning (Sec. 6, p. 8; App. A,
  p. 15).
- The paper's navigation environments are 2D discrete mazes: it does not test pixel or 3D memory.
- Open question: episodes are capped at 1024 steps, so POPGym does not test the thousands-of-steps
  horizons of Memory Maze (reader's observation, Table 2, p. 15).
- Open question: scores are max-over-epochs means with 3 trials, which favours high-variance
  models (reader's observation, Sec. 5, p. 8).

## Related

- related [[ni2023decoupling]]: also separates memory from credit assignment; POPGym cites an earlier Ni et al. 2022 study of recurrent model-free baselines (not in the KB).
- related [[kapturowski2019recurrent]]: R2D2 is the off-policy recurrent method POPGym suggests ablating against PPO.
- related [[pasukonis2023mazes]]: a 3D memory benchmark with episodes of 1000 to 4000 steps, against POPGym's cap of 1024.
- related [[cherepanov2026recurrent]]: evaluates a recurrent transformer on the 48 POPGym tasks.
- related [[grigsby2024amago]]: reports a GRU baseline on nine recall-intensive POPGym environments far below an AMAGO transformer, a counterpoint to C3's GRU ranking under PPO.
- related [[pleines2025memorygym]]: another memory benchmark, with endless task variants.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
