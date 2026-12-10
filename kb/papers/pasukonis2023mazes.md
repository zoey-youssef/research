---
id: pasukonis2023mazes
title: Evaluating Long-Term Memory in 3D Mazes
authors: [Jurgis Pasukonis, Timothy Lillicrap, Danijar Hafner]
year: 2023
venue: ICLR 2023
url: https://arxiv.org/abs/2210.13383
arxiv: 2210.13383
doi:
pdf_sha256: 544f6f4839c232eece74f0bfc1ca0f4986f8cfd4a6ea50b1b32da370ae0d32b3
tags: [memory, benchmark, 3d-maze, dreamer, impala, probing]
area: memory
area2: rl-algorithms
status: read
read: 2026-12-10
---

# Evaluating Long-Term Memory in 3D Mazes

## TL;DR

Memory Maze is a randomized 3D scavenger-hunt benchmark (1000 to 4000 steps per episode) that needs
object and layout memory, with a human baseline, offline data and probing. After 100M steps Dreamer
with truncated backprop is best on 9x9 and 11x11, IMPALA on 13x13 and 15x15, all far below the human on 15x15.

## Problem

Most RL benchmarks mix long-term memory with exploration and credit assignment, so progress in
memory cannot be isolated; existing memory tasks (DMLab subsets, DM Memory Suite) need only one bit
or one coordinate, or have an exploration problem (Sec. 1, Sec. 2, pp. 2-3).

## Method

### Setup

- Task: a randomly generated 3D maze with coloured objects; the border colour of the image names
  the target object; touching it gives +1 and a new random target; wrong objects do nothing;
  layout and objects are fixed for the episode, and the episode has a fixed length, so the return
  is the number of targets found (Sec. 3.1, p. 3).
- Four sizes, from Table 1 (p. 4): 9x9 has 3 objects, 3-4 rooms, 1000 steps, oracle mean score 34.8;
  11x11 has 4 objects, 4-6 rooms, 2000 steps, 58.0; 13x13 has 5 objects, 5-6 rooms, 3000 steps,
  74.5; 15x15 has 6 objects, 9 rooms, 4000 steps, 87.7 (steps at 4 Hz; room size 3-5, 3 on 15x15).
- Observation: 64x64 RGB first-person image, MuJoCo with dm_control; the offline dataset also
  stores the last action (6, one-hot) and last reward (Sec. 3.1, p. 3; Table 2, p. 5).
- Offline datasets: Memory Maze 9x9 and 15x15, 30 thousand 1000-step trajectories each (29k train,
  1k eval), from a scripted MPC planner doing breadth-first search under action noise; with the
  maze layout, positions and object locations (Sec. 3.2, p. 4; Table 2, p. 5).
- Probing: wall layout (accuracy) or agent-centric object positions (MSE) are decoded from a
  frozen representation by a 4-layer 1024-unit MLP; scored on the second half (500 steps) of each
  trajectory (Sec. 3.3, p. 4).

### Architecture and sizes

- Baselines: DreamerV2 (RSSM, recurrent state 2048, 32x32 discrete latent, 1000 hidden units,
  replay buffer 10M steps, batch 32 sequences of length 48, 8 environments, 25 env steps per
  update); Dreamer (TBTT), which carries the RSSM state across batches; IMPALA (V-trace) with
  an LSTM of 256, 128 parallel environments, batch 32 sequences of 100; an oracle that sees the maze
  layout; and a human (Sec. 4, pp. 5-6; Table E.1, Table E.2, p. 15).

### Objective

- Dreamer: world-model, actor and critic losses with discount 0.995 (KL scale 1.0, raised from 0.1)
  (Table E.1, p. 15). Dreamer (TBTT + probe loss) adds an object-location probe loss whose
  gradients reach the RSSM; it uses privileged data, so it is not a baseline (Sec. 4, p. 6).

### Training and compute

- All online agents: 100M environment steps, 5 seeds. One Dreamer run took 14 days on one GPU
  learner with 8 CPU actors; an IMPALA run took 20 hours with 128 CPU actors (Sec. 4, p. 6).
- Offline probing models: 1M gradient steps, 3 seeds (Table 4, p. 8).
- Human: one person with first-person game experience, several practice episodes, then 10 recorded
  episodes per maze size (Sec. 4, p. 5).

### Design choices

- Isolating memory: random layouts mean an agent sometimes spawns near the target, which gives an
  easy bootstrap and avoids a hard exploration problem (Sec. 3.1, p. 3): C1, C2.
- A 4-layer MLP probe rather than a linear one (Sec. 3.3, p. 4; App. D, p. 14): C6.

## Assumptions

- A1: First-person 64x64 pixel observations in a 3D maze whose layout and object positions are
  fixed within an episode (Sec. 3.1, p. 3).
- A2: Reward is sparse-ish but easy to bootstrap: random layouts occasionally spawn the agent near
  the target (Sec. 3.1, p. 3).
- A3: A budget of 100M environment steps per agent for online results (Sec. 4, p. 6).
- A4: The human baseline is one person with first-person game experience and 10 episodes per
  size (Sec. 4, p. 5).
- A5: The probe network is a 4-layer MLP of 1024 units on the frozen state plus position and
  orientation, and offline scores are taken over the second half of each 1000-step trajectory
  (Sec. 3.3, p. 4).
- A6: Offline data come from a scripted exploring planner, not from a trained agent (Sec. 3.2, p. 4).
- A7: Dreamer uses 25 environment steps per update, "at some expense to the sample efficiency" (Sec. 4, p. 5).
- A8: IMPALA uses 128 parallel environments, which the authors call important for its performance on the larger mazes, with one GPU learner (Sec. 4, p. 6).

## Claims

- C1: A human's reward per 100 steps rises within an episode (slow collection early, while the
  layout is unknown, faster after) and the human averages about 75% of the oracle score on all four
  sizes (26.4, 44.3, 55.5, 67.7 against 34.8, 58.0, 74.5, 87.7), showing the task needs memory
  [A1, A4] (Sec. 4, p. 6, Table 3, p. 6, Fig. B.1, p. 13).
- C2: After 100M steps the scores (9x9 / 11x11 / 13x13 / 15x15) are IMPALA 23.4 / 28.2 / 27.5 /
  17.7, Dreamer 28.2 / 20.4 / 11.6 / 4.1, Dreamer (TBTT) 33.2 / 31.4 / 21.4 / 5.6; the agents beat
  the human on 9x9 (26.4) with Dreamer and Dreamer (TBTT), and fall far below it on 15x15 (67.7)
  [A1, A2, A3, A7, A8] (Table 3, Fig. 3, p. 6).
- C3: Training Dreamer with truncated backpropagation through time (TBTT, carrying the recurrent
  state across batches) improves it on all four sizes (9x9 28.2 to 33.2; 11x11 20.4 to 31.4; 13x13 11.6
  to 21.4; 15x15 4.1 to 5.6); the authors call it "a clear boost" across all sizes [A1, A3, A7] (Sec. 4, Table 3, p. 6, p. 7).
- C4: Dreamer (TBTT) beats IMPALA on 9x9 and 11x11 but IMPALA is best on 13x13 and 15x15; the
  authors speculate that a model-free objective makes the encoder and RNN keep only task-relevant
  information, while the world model tries to remember everything [A1, A3, A7, A8] (Sec. 4, Fig. 3, pp. 6-7).
- C5: Adding an auxiliary object-location probe loss to Dreamer (TBTT) raises scores to 33.9 / 44.5 /
  37.3 / 14.7 (from 33.2 / 31.4 / 21.4 / 5.6), the authors take this as evidence that memory is the
  bottleneck; it is privileged and not a baseline [A1, A3] (Fig. 4, Table 3, pp. 6-7).
- C6: Offline probing: models do better than a no-memory VAE but, in the authors' words, "fall short of perfect memory";
  wall accuracy 9x9 / 15x15 and object MSE 9x9 / 15x15 are VAE 84.1 / 78.7 / 17.2 / 56.2, RSSM 89.0 /
  80.0 / 8.3 / 39.5, VAE+GRU (TBTT) 90.0 / 80.2 / 7.8 / 34.9, RSSM (TBTT) 94.0 / 80.5 / 6.2 / 33.8,
  oracle 99.7 / 88.5 / 0.3 / 9.2 (constant baseline 80.8 / 78.3 / 23.9 / 64.8); on 15x15 Walls
  the trained models barely beat the no-memory baseline [A5, A6] (Table 4, p. 8).
- C7: In probing, a linear probe performs poorly, accuracy rises up to 4 layers, and a 4-layer MLP
  probe on a random untrained RSSM is only marginally above the constant baseline (80.8%) [A5]
  (App. D, p. 14, Fig. D.1).
- C8: Compute: Dreamer takes 14 days per run on one GPU learner with 8 CPU actors and IMPALA 20 hours with
  128 CPU actors and one GPU learner, for 100M steps each [A3, A7, A8] (Sec. 4, p. 6).
- C9: Trained for 400M steps, IMPALA makes steady progress beyond 100M steps on 15x15, reaching 27.7±0.2,
  but it is "flattening out far below the Human baseline" (67.7) [A1, A8] (Fig. A.2, p. 12).
- C10: In probing, TBTT gives a significant boost over plain RSSM (wall accuracy 94.0 against 89.0 on
  9x9 Walls), and the authors conclude that TBTT and the stochastic bottleneck are both helpful [A5, A6]
  (Table 4, p. 8, Sec. 5, Sec. 6, pp. 8-9).

## Implementation notes

- Dreamer hyperparameter changes from the DreamerV2 Atari model: RSSM recurrent state 600 to 2048,
  replay 1M to 10M steps, env steps per update 4 to 25, KL scale 0.1 to 1.0 (source: Table E.1, p. 15).
- Plain Dreamer RSSM state is reset to zero every 48 steps in training (sequence length 48), TBTT
  carries it over (source: Sec. 5, p. 7).
- IMPALA: LSTM 256, 128 environments, discount 0.99, entropy scale tuned, from the DMLab-30 settings
  of Espeholt et al. 2019 (source: Table E.2, p. 15).
- Code and datasets: https://github.com/jurgisp/memory-maze (source: Sec. 3.1, p. 3).

## Limitations / open questions

- Transformer and episodic-memory agents (MRA, GTrXL) were not evaluated because their code was
  not public (Sec. 4, p. 6).
- The human baseline is a single person (Sec. 4, p. 5).
- Memory Maze's return depends on both memory and navigation efficiency; the probing protocol and
  the object-probe auxiliary loss are the paper's way of testing memory directly (Sec. 4-5, pp. 6-8).
- Open question: the Dreamer (TBTT) 15x15 gain (4.1±1.2 to 5.6±1.9) is within the reported
  spreads (reader's observation, Table 3, p. 6).
- Open question: the online curves stop at 100M steps (400M for IMPALA only), so scores at much lower
  budgets are read off the curves only (reader's observation, Fig. A.1, p. 12).

## Related

- related [[hafner2024mastering]]: the model-based baseline is DreamerV2, an earlier version of that agent, whose recurrent state resets every 48 steps unless TBTT is used.
- related [[kapturowski2019recurrent]]: TBTT with a stored recurrent state is the motivating fix, from R2D2.
- related [[samsami2024mastering]]: R2I reports Memory Maze results against this paper's Dreamer (TBTT) and IMPALA baselines.
- related [[pleines2025memorygym]]: a later memory benchmark that also separates memory from exploration, with Memory Gym's own tasks.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
