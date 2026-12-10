---
id: savinov2019episodic
title: Episodic Curiosity through Reachability
authors: [Nikolay Savinov, Anton Raichuk, Raphaël Marinier, Damien Vincent, Marc Pollefeys, Timothy Lillicrap, Sylvain Gelly]
year: 2019
venue: ICLR 2019 conference
url: https://arxiv.org/abs/1810.02274
arxiv: 1810.02274
doi:
pdf_sha256: 61d2093c3c554c1a8b7c47f5b0c90c230ad10c49022facab66bb1471cb040ba9
tags: [exploration, curiosity, episodic-memory, reachability, 3d-navigation, ppo]
area: exploration
area2:
status: read
read: 2026-12-10
---

# Episodic Curiosity through Reachability

## TL;DR

A curiosity bonus rewards an observation only if a learned reachability network says it takes more
than k steps to reach from every observation in the current episode's memory. On PPO it beats ICM
in VizDoom and DMLab mazes and stays ahead of it under randomized-TV noise, but its R-network is 13M parameters.

## Problem

Prediction-error curiosity (ICM) can be gamed by actions whose results are unpredictable (the
"couch-potato" or noisy-TV problem), and in sparse-reward 3D mazes the authors observe it
firing persistently rather than exploring (Sec. 1, p. 1, Sec. 4.2, p. 7).

## Method

### Setup

- Image observations. Environments: VizDoom MyWayHome (84x84 grayscale, 3 actions), DMLab
  procedurally generated mazes (84x84 RGB, 9 actions), a MuJoCo ant with a first-person camera
  (Sec. 3, p. 5, App. S1, p. 13). Action repeat 4 in VizDoom and DMLab.
- Base RL algorithm: PPO with CNN policies in VizDoom and DMLab (no LSTM), summed task and curiosity
  reward, so the augmented reward is dense; the ant's policy uses body-state features, and only the
  curiosity module sees the camera image (Sec. 2, p. 2, Sec. 3, p. 5, App. S1, p. 13).

### Architecture and sizes

- Reachability (R) network R(o_i, o_j) = C(E(o_i), E(o_j)): an embedding network E and a
  comparator C, siamese; each branch ResNet-18 with 512 outputs; C has four hidden layers of 512
  units; 160x120 RGB input (Sec. 2.1, p. 3, App. S2, p. 14). The R-network adds 13M trainable
  parameters, against 1.7M for PPO and 2M for PPO+ICM (App. S7, p. 20).
- Episodic memory M of embeddings of the current episode, capacity K (200 on DMLab and VizDoom,
  1000 for the ant); when full, a random entry is replaced by the new one (Sec. 2.1, p. 3;
  Table S2, Table S3, Table S4, p. 14, p. 15).
- Bonus: the current embedding is compared with every memory entry, the scores are aggregated by
  the 90th percentile (10th largest for the ant), b = alpha * (beta - C(M, e)), and the embedding
  is appended only if b exceeds a novelty threshold (0 in most settings) (Sec. 2.2, Eq. 1-3, p. 4).

### Objective

- R-network: logistic regression on pairs from an observation sequence, positive when the pair is
  at most k steps apart, negative when more than gamma*k apart, gamma not stated (Sec. 2.3, p. 4). The
  reported runs' k = 5 actions (each repeated 4 times) is the reader's inference from Table S8's
  default row (App. S5.1, Table S8, pp. 16-17).
- PPO on task reward plus bonus; the bonus scale alpha is tuned on one environment per platform.

### Training and compute

- Two variants: offline, R-network trained first on random-policy experience (2.5M 4-repeated
  steps in DMLab, 300K in VizDoom) and its steps counted in the budget; and online (ECO), where it
  is retrained on policy data every 720K steps with 10 epochs (Sec. 2.3, pp. 4-5, App. S2, p. 14).
- R-network training: batches of 64 pairs, Adam 1e-4, 50K iterations in VizDoom and 200K in DMLab
  (App. S2, p. 14). DMLab policy budget 20M 4-repeated steps, 30 seeds, 5 curves shown (Fig. 7,
  p. 8).
- PPO+EC is 1.84x slower than PPO; PPO+ICM 1.09x; the memory (200 entries of 512 floats) is 400
  KB (App. S7, p. 20).

### Design choices

- Reachability against prediction error as the novelty measure: C1, C3, C5.
- Comparator network needed; random embedding works worse than a trained one; k and memory size
  are not sensitive: C8, C9.
- Online variant ECO against offline EC: C2.

## Assumptions

- A1: Image observations from first-person 3D environments (maze navigation) where "number of
  steps between two observations" is informative about novelty (Sec. 3, p. 5).
- A2: Observation sequences are long enough, and the policy's action set small enough, to train a
  reachability classifier from temporal order alone, using a threshold k (Sec. 2.3, p. 4).
- A3: The memory is emptied every episode and has a small capacity (200 entries), with distance
  queries computed in parallel by mini-batching (Sec. 2, p. 2, App. S7, p. 20).
- A4: The same hyperparameters are re-used within a platform (VizDoom, DMLab) and were tuned on a
  single environment (the "Sparse" level for DMLab); alpha is assumed to transfer because
  task-reward ranges are similar; VizDoom is tuned on the same environment it is tested on
  (Sec. 3, p. 6, App. S3, p. 14).
- A5: The R-network is pre-trained on random-policy experience (offline EC) or trained alongside
  the policy (ECO); its training steps are counted in the budget (Sec. 2.3, pp. 4-5, Fig. 6, p. 7).
- A6: PPO with feed-forward CNN policies at 20M 4-repeated steps (DMLab) or 6M steps (VizDoom)
  (Sec. 3, p. 5, Fig. 6, Fig. 7, p. 7, p. 8).
- A7: In the MuJoCo ant the policy sees body-state features and only the curiosity module sees the
  first-person image; 10M steps, no action repeat, memory 1000, 30 seeds for "No Reward" and 10
  for "Escape Circle" (App. S1, p. 13, Table S4, Table S5, p. 15, Table S1, p. 14).

## Claims

- C1: On VizDoom MyWayHome (static maze, 3 sub-tasks Dense, Sparse, Very Sparse), the authors'
  re-implementation of ICM matches published results, and EC reaches 100% success on all three,
  at least 2 times faster than ICM once its curves are shifted by the R-network's training steps
  (3 runs per method); PPO alone, read off the curves, does not reach success on Sparse and Very Sparse
  [A1, A4, A5, A6] (Sec. 4.1, Fig. 6, pp. 6-7).
- C2: On three DMLab goal-reaching levels at 20M steps (30 seeds), mean reward Sparse / Very Sparse
  / Sparse+Doors is PPO 27.0 / 8.6 / 1.5, ICM 23.8 / 11.2 / 2.7, EC 26.2 / 24.7 / 8.5, ECO 41.6 /
  40.5 / 19.8, Grid Oracle (uses (x, y)) 56.7 / 54.3 / 29.4; on the Sparse level EC (26.2) is below PPO (27.0) (reader's comparison) [A1, A4, A5, A6] (Table 1, p. 9).
- C3: ICM learns a persistent firing behaviour in the sparse DMLab levels (entertaining itself
  by firing until out of ammunition), whereas the authors say they do not observe such dramatic firing
  for EC, since an observation right after firing is one step from the one before [A1] (Sec. 4.2, pp. 7-8).
- C4: With no task reward ("No Reward", scored by Grid Oracle reward as a measure of area covered),
  PPO 191, ICM 72, EC 475, ECO 472, Grid Oracle 796; with the Fire action removed, PPO 217, ICM
  87, EC 492, ECO 457, Grid Oracle 795. ICM's coverage peaks and then decreases over training
  [A1, A4, A6] (Sec. 4.3, Fig. 7, Table 1, pp. 8-9).
- C5: On two dense-reward DMLab tasks the authors say the curiosity bonus does not significantly
  deteriorate PPO: Dense 1 PPO 22.8, ICM 20.9, EC 19.9 (13% below PPO), ECO 22.9; Dense 2 PPO 9.41,
  ICM 9.39, EC 9.53, ECO 9.60
  [A1, A4, A6] (Sec. 4.4, Table 1, p. 9).
- C6: In the MuJoCo ant with first-person curiosity only, Grid Oracle reward after 10M steps
  with no task reward is PPO 1.4, PPO+1 1.7, EC 5.0; on the extremely sparse "Escape Circle" task
  PPO 0.59, PPO+1 0.45, EC 6.53 (10 seeds, large spread ±3.57) [A7] (App. S1, Table S1, pp. 13-14).
- C7: With a randomized-TV (noise or random images) in the lower right quadrant of the view, in
  almost all cases the performance of all methods deteriorates (authors), but EC and ECO stay ahead of
  PPO and ICM in every setting of Tables S12 and S13. On "Sparse": Noise PPO 11.6, ICM 7.7, EC 18.7,
  ECO 28.2; Noise Action PPO 9.8, ICM 7.6, EC 14.8, ECO 18.9; the original task 27.0, 23.8, 26.2,
  41.6. On "Very Sparse", PPO is level under Noise (8.7 against 8.6) and lower under Noise Action (6.1) while ECO falls
  from 40.5 to 26.0 (Noise) and 12.5 (Noise Action) [A1, A5, A6] (App. S6, Table S12, p. 19,
  Table S13, p. 20).
- C8: Ablations (No Reward / Very Sparse): the full EC is 475 / 24.7; a random untrained embedding
  392 / 16.2; no comparator network 48 / 5.8 (worse than PPO's 191 / 8.6 on No Reward); a
  single universal R-network trained on 10M interactions split over all 30 DMLab-30 levels, 348 / 19.3; training the R-network on
  one other level helps except from Dense 2 (43 / 0.8) [A1, A2, A5] (App. S4, App. S5.4, Table S6, Table
  S7, Table S11, p. 16, p. 18).
- C9: EC is not sensitive to the memory size (100/200/350/500 entries: No Reward 447/475/459/452)
  nor much to the positive threshold k (2 to 10: No Reward 378 to 475); an R-network trained on 1M
  environment interactions already gives good performance, with 100K worse (357 / 12.2) and 2.5M
  best (475 / 24.7) [A2, A3, A5] (App. S5.1, App. S5.2, App. S5.3, Table S8, Table S9, Table S10, pp. 16-17).
- C10: A simple dot-product comparator, sigmoid(e1 . e2), with the shared siamese branches gets
  78% validation accuracy for the R-network against 93% with a complex comparator; un-sharing the
  two branches restores 93% with the dot-product comparator [A2] (App. S5.5, p. 18).
- C11: Cost: EC runs 1.84 times slower than PPO (ICM 1.09), the R-network adds 13M parameters
  (PPO 1.7M, ICM 2M); the algorithm is "reasonably fast" at memory 200, and much larger memories
  would need better parallelised reachability queries [A3] (App. S7, p. 20).

## Implementation notes

- Bonus uses a 90th-percentile aggregation instead of max, because max is prone to outliers
  from the learned networks (source: Sec. 2.2, p. 4).
- beta = 0.5 for fixed-duration episodes and 1 when the episode length can vary, since beta fixes
  the sign of the reward (source: Sec. 2.2, p. 4).
- Both task and bonus rewards are scaled separately so that either can be switched off (source:
  App. S3, p. 14).
- Code: authors' repository (source: https://github.com/google-research/episodic-curiosity).

## Limitations / open questions

- The paper tests only 3D first-person navigation and a MuJoCo ant; no Atari or 2D game (Sec. 3,
  p. 5).
- The reachability network needs training on random or on-policy data, adding a pre-training
  budget or an online loop; the authors did not optimise the 13M-parameter ResNet-18 and say a
  simpler model may do (App. S7, p. 20).
- The memory is emptied each episode, so nothing carries across episodes; the authors raise using
  memory content at test time as future work (Sec. 6, p. 10).
- Open question: with a memory of 200 embeddings at the 20M-step budget, how the bonus behaves in
  episodes with thousands of steps (reader's question; the episode caps are 900 to 1800 steps,
  Sec. 4.2, 4.4, p. 7, p. 9).
- Open question: whether reachability in steps is informative for a game with a fixed camera and
  rapidly changing screens such as a shmup (reader's question).

## Related

- related [[badia2020never]]: NGU uses a kNN pseudo-count episodic bonus in place of a reachability network, and cites this paper's episodic bonus as its starting point.
- related [[burda2019exploration]]: both address the noisy-TV weakness of prediction-error curiosity, here by comparing to the past instead of predicting the future.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
