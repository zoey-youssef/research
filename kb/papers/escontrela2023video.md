---
id: escontrela2023video
title: Video Prediction Models as Rewards for Reinforcement Learning
authors: [Alejandro Escontrela, Ademi Adeniji, Wilson Yan, Ajay Jain, Xue Bin Peng, Ken Goldberg, Youngwoon Lee, Danijar Hafner, Pieter Abbeel]
year: 2023
venue: NeurIPS 2023 conference
url: https://arxiv.org/abs/2305.14343
arxiv: 2305.14343
doi:
pdf_sha256: cab5d1a72d6fa39804f21b2456007d23f117f262f6b224ebbad1e6cb502f72ee
tags: [video-rewards, reward-learning, likelihood-reward, atari, dreamerv3, mode-collapse]
area: imitation-from-video
area2: world-models
status: read
read: 2026-12-21
---

# Video Prediction Models as Rewards for Reinforcement Learning

<!-- Read: arXiv v2 (30 May 2023, "Preprint. Under review" on its first page). Venue NeurIPS 2023
from Crossref (container "Advances in Neural Information Processing Systems 36"). -->

## TL;DR

VIPER trains an autoregressive video model on expert videos and rewards an RL agent with the model's
next-frame log-likelihood plus an exploration bonus, with no task reward. Suite aggregates are near
the oracle on DMC and Atari, but it fails on some games (Atari Zaxxon about 0, below AMP; Assault far below the oracle).

## Problem

Writing a reward by hand is laborious and often gives undesired behaviour (Sec. 1, p. 1).
Earlier video-based rewards compare the current observation to the expert distribution, so they
miss temporally meaningful behaviour, and adversarial ones tend to mode collapse (Sec. 1, p. 1).
Inverse-dynamics approaches need rollouts plus an action labeller (Sec. 2, p. 2). The paper wants
a reward from action-free expert video that sees temporal context and trains stably.

## Method

### Setup

- Input: videos of expert behaviour only; no task rewards, no actions, no state. The agent sees
  raw pixels (Sec. 3, p. 3, Sec. 4, p. 5).
- Expert videos come from converged task-oracle RL agents with state and dense task rewards: the
  top 50 (DMC) or top 100 (Atari) of 1000 rollouts per task; RLBench uses 100 motion-planner
  demos per task (Sec. 4.1, p. 5).
- Tasks: 15 DMC, 7 Atari (Assault, Atlantis, Boxing, Freeway, Kangaroo, Pong, Zaxxon), 6 RLBench
  (Sec. 4, p. 5, Fig. 10, Fig. 11, p. 17).

### Architecture and sizes

- Video model: a VQ-GAN encodes each 64×64 frame to discrete codes (8×8 for DMC, 16×16 for Atari
  and RLBench; codebook 1024), then a VideoGPT-like autoregressive transformer models the codes
  in raster order (Sec. 3.1, Sec. 4.1, p. 5, Table 1-2, p. 14).
- Transformer: 8 layers, 8 heads, hidden 256 (DMC, RLBench single-task) or 512 (Atari, RLBench
  multi-task); context 16 frames (DMC, Atari) or 4 with frame skip 4 (RLBench) (Table 2, p. 14).
- One video model per suite, with a one-hot task label for DMC, Atari and the RLBench multi-task model; RLBench also has single-task models without labels (Sec. 4.1, p. 5-6, Table 2, p. 14).
- Exact likelihood over code combinations is intractable, so the per-code conditionals
  p(z_t | z_{1:t-1}) approximate it (Sec. 3.1, p. 4).
- RL agents: DrQ (with RND exploration) and DreamerV3 (with Plan2Explore) (Sec. 4.2, p. 6,
  Table 3-4, pp. 15-16).

### Objective

- Reward r^VIPER_t = ln p(x_{t+1} | x_{1:t}), approximated with a sliding window of k frames
  (Eq. 4 and 7, pp. 3-4).
- Most-likely is not typical, so the paper minimises KL(q(x_{1:T}) ‖ p(x_{1:T})); that splits into
  the likelihood reward plus an entropy ("exploration") term, giving r^KL = r^VIPER + β r^expl
  (Eq. 5-6, p. 4). β = 1 is equal weighting (Sec. 4.4, p. 8).
- Algorithm 1: act, step, fill reward by the frozen video model, store the transition, train any
  RL algorithm on the replay buffer (Alg. 1, p. 3).

### Training and compute

- VQ-GAN: batch 128, lr 1e-4, 200k steps. Transformer: batch 32, lr 1e-4, 500k steps (Table 1-2,
  p. 14). Video models trained on TPUv3-8 (about 4 V100s) (Sec. 4.1, p. 6).
- RL: DMC agents on one V100, Atari and RLBench on one A100; 3 seeds per curve (Sec. 4.2, p. 6,
  Fig. 10-12, pp. 17-18). Atari and DMC runs go to 10M and 15M steps in the appendix curves.

### Design choices

- Exploration (entropy) term: without it (β = 0) the policy collapses; more weight improves
  results (Fig. 9, p. 8; C5).
- Autoregressive VideoGPT over MaskGIT (noisier likelihoods, 8 forward passes per frame, about 8×
  slower rewards and 2.5× slower RL) and over BYOL (deterministic, agents sit in a stationary
  pose) (Sec. 4.4, pp. 8-9; C6).
- Context length k: Fig. 9 tests k = 2, 8, 16 on DMC; longer is better with diminishing returns
  (k = 8 ends close to k = 16). k = 0 was not run: the authors argue it "would lead to" stationary
  behaviour (Sec. 4.4, p. 9; C7).
- Mask the Atari scoreboard before video-model training (Fig. 6, p. 7; C4).
- Subsample RLBench video by 4 so that near-static frames don't get high likelihood (Sec. 4.2,
  p. 7; C8).

## Assumptions

- A1: Expert videos come from the same environment and look as the agent will see it (in-domain),
  collected by task-oracle agents or a planner with state access (Sec. 4.1, p. 5, Sec. 5, p. 9).
- A2: Environments are close to deterministic with clean demonstrations; stochasticity or noisy
  demos may make the agent prefer low-uncertainty states (Sec. 5, p. 9).
- A3: The VQ code size and context length are large enough to represent the task-relevant
  objects (e.g. the ball in Breakout) and avoid myopic behaviour (Sec. 5, p. 9).
- A4: A reward-free, action-free video set of expert behaviour on the task exists, at least 50 top
  episodes per task here (Sec. 4.1, p. 5).
- A5: Task outcome is visible in pixels, so a video-likelihood can encode it (reader's
  inference, Sec. 4, p. 5).
- A6: Images are small (64×64) and the environments have a fixed task per label (reader's
  inference, Table 1, p. 14).

## Claims

- C1: On 15 DMC tasks the aggregate of VIPER from pixels without task reward is near the task
  oracle (slightly below) and above multi-task AMP with DrQ and DreamerV3, and above single-task
  AMP with DreamerV3 (the DrQ panel shows no single-task AMP curve). Per task, read from curves, it
  ends far below the oracle on pointmass_hard, reacher_hard, pointmass_easy and pendulum_swingup,
  and below AMP on pointmass_easy [A1, A4, A5] (Fig. 3, p. 4, Sec. 4.2, p. 6, Fig. 12, p. 18).
- C2: On 7 Atari games VIPER approaches the sparse-reward oracle and beats AMP on the
  human-normalised mean; Atlantis (about 60) is far above the other games (at most about 8), so it
  dominates that mean (reader's inference from the axes) [A1, A3, A4] (Fig. 3, p. 4, Fig. 11,
  p. 17, Sec. 4.2, p. 6).
- C3: Per game, read from Fig. 11 (no table), VIPER is not at oracle level everywhere: on Zaxxon it
  ends near 0.0, below AMP (about 0.2) and the oracle (about 1.4); on Assault about 0.7 against AMP
  about 0.4 and oracle about 4.4. It is above the oracle on Freeway and Kangaroo [A1, A3]
  (Fig. 11, p. 17).
- C4: Masking the scoreboard when training the video model makes Atari Pong learning faster and
  steadier; unmasked, the agent still reaches about 1.0 by 10M steps. The authors say the demos
  contain the opponent's score only at 0, so the agent acts erratically once the opponent scores,
  a score the model hasn't seen [A1, A4] (Fig. 6, p. 7, Sec. 4.2, p. 7).
- C5: Without the exploration term (β = 0) DMC agents fail (return near 0); β = 1 learns faster
  than β = 0.5, which ends at about the same return [A1] (Fig. 9, Sec. 4.4, p. 8).
- C6: Among video models, VideoGPT beats BYOL and MaskGIT on DMC returns; BYOL agents often end
  in a stationary pose [A1] (Fig. 9, Sec. 4.4, pp. 8-9).
- C7: Context k = 16 and k = 8 end close on DMC and k = 2 lower (Fig. 9); the paper argues, without
  running it, that k = 0 (unconditional likelihood) would lead to stationary behaviour, and calls
  short contexts myopic [A3] (Fig. 9, Sec. 4.4, p. 9, Sec. 5, p. 9).
- C8: On 6 RLBench tasks VIPER outperforms the sparse-reward oracle, but the oracle stays near zero
  on most of them and VIPER itself ends near 0 on Reach target; the video model had to be trained
  at a reduced frame rate (subsampled by 4), otherwise it gave high likelihood to stationary
  trajectories [A1, A4] (Fig. 3, p. 4, Sec. 4.2, p. 7, Fig. 10, p. 17).
- C9: In one example (a DMC-style body, 40 trajectories) the reward is high for reference
  sequences and low for random ones, with positive correlation between VIPER return and task
  return across the two clusters; it doesn't show ranking of intermediate policies [A1, A5]
  (Fig. 5, Sec. 4.2, p. 6).
- C10: A task-conditioned model trained on 23 Sawyer and 30 Panda tasks assigns higher likelihood
  to expert than random trajectories for one unseen arm/task combination (saucepan, Panda), and an
  agent trained with that reward learns it (success rising to about 0.5, read from the plot) with
  no demos for it [A1, A4] (Sec. 4.3, p. 7, p. 8, Fig. 7-8, pp. 7-8).
- C11: AMP's multi-task variant largely fails and the single-task variant is below VIPER; the
  authors attribute it, without a test, to discriminator mode collapse [A1] (Fig. 3, p. 4,
  Sec. 4.2, p. 6).

## Implementation notes

- Reward computed in batches across envs on the replay buffer's transitions, so the extra cost
  is small (source: Sec. 4.2, p. 6).
- Sliding-window context of k frames for the reward (source: Eq. 7, p. 4).
- RLBench input to the model is strided in time: p(x_t | x_{t-4}, x_{t-8}, …) (source: Sec. 4.2,
  p. 7).
- BYOL variant reward is r_t = −ℓ_t, the summed latent prediction losses (source: App. A.1,
  p. 13).
- DreamerV3 and DrQ hyperparameters are in Table 3-4 (source: Table 3-4, pp. 15-16).
- Code and data: project page https://escontrela.me/viper (source: Abstract, p. 1).

## Limitations / open questions

- Needs in-domain expert data, not a readily available source in the real world (Sec. 5, p. 9).
- On stochastic environments or noisy demos the agent may prefer states that minimise the video
  model's uncertainty, which can be sub-optimal (Sec. 5, p. 9).
- VQ code size and context length have a significant effect; small codes miss small objects
  like the Breakout ball and short contexts give myopic behaviour (Sec. 5, p. 9).
- Results use 3 seeds and curves, no numeric table; per-task numbers are readable only from the
  plots (Fig. 10-12, pp. 17-18).
- The Atari mean is dominated by Atlantis (C2, reader's inference), and Zaxxon and Assault are weak (C3).
- Open question: the Pong erratic play on unseen scores (C4) is an out-of-distribution event for the
  likelihood; for a game where life loss or game over never appears in the expert video, the
  reward gives no penalty signal (reader's question, not tested here).
- Open question: how the reward behaves when the agent finds states the expert never visits but
  the model scores as likely (no adversarial case is reported).

## Related

- related [[aytar2018youtube]]: another reward from expert game video (imitation by embedding
  alignment), where VIPER uses a likelihood from a generative model.
- related [[zakka2021xirl]]: learns a reward from video of task progress; VIPER's reward is the
  video model's likelihood, not progress.
- related [[baker2022video]]: the inverse-dynamics route for action-free video that this paper
  contrasts with (Sec. 2, p. 2).
- related [[klissarov2024motif]]: another learned reward for game agents; its C7 is an agent
  exploiting the reward, whereas VIPER's Pong case (C4) is a noisy out-of-distribution signal.
- related [[brown2019extrapolating]]: T-REX learns an Atari reward from ranked suboptimal demos
  with the score hidden (its A5), where VIPER uses expert-only video and also hides the score.
- related [[christiano2017deep]]: a reward model fitted from labels and then optimised, with the
  Atari score blanked (its A5, C6); VIPER's model is fitted once and frozen.
- uses [[burda2019exploration]]: RND is the exploration term for the DrQ agents (Sec. 4.2, p. 6).
- related (our setting, untested): outcome terms with fixed weights are explicit and cannot be
  mis-scored by a model, whereas a video-likelihood reward would need expert shmup video per game
  and would see unseen events (life lost, a new score) as improbable; VIPER's Zaxxon and Assault
  results (C3), the games closest to shmups, show it can fail there.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
