---
id: liu2021behavior
title: "Behavior From the Void: Unsupervised Active Pre-Training"
authors: [Hao Liu, Pieter Abbeel]
year: 2021
venue: NeurIPS 2021 spotlight
url: https://arxiv.org/abs/2103.04551
arxiv: 2103.04551
doi:
pdf_sha256: fd8e7ae1d544f069be34c59893aeb845cb1f75349fd4b3cedc0a25457f039514
tags: [unsupervised-pretraining, intrinsic-motivation, particle-entropy, reward-free, atari, dmcontrol, drq]
area: exploration
area2: representation-learning
status: read
read: 2026-12-21
---

# Behavior From the Void: Unsupervised Active Pre-Training

<!-- Read: arXiv v4 (28 Oct 2021), 19 pages including appendix. Venue: arXiv comment and the PDF's footer. -->

## TL;DR

APT pretrains a pixel agent with no task reward (a kNN "particle entropy" bonus in a contrastive
latent space), then finetunes its actor-critic on the task reward. After 250M reward-free steps
per game, Atari-26 at 100K steps: median human-normalized 47.5 (DrQ 26.8). URLB's pixel runs differ.

## Problem

Existing reward-free pretraining either maximizes a mutual information between a skill variable
and states (DIAYN, VISR), which has no explicit exploration term, or has only worked on
state vectors (Sec. 2, p. 3). Count bonuses on pixels need a density model, which is hard, and
ImageNet-pretrained encoders did not beat DrQ from scratch (Sec. 1, p. 1, Fig. 1, p. 2). The paper
wants unsupervised pretraining that explores and works from pixels.

## Method

### Setup

- Two phases: a long reward-free pretraining (the MDP has no reward), then a short test phase
  with the environment reward in which the pretrained model is finetuned (Sec. 2, p. 2-3, Sec. 5,
  p. 6-7).
- DMControl: pretrain 5M steps on Cheetah, Walker or Hopper, then finetune on tasks of that
  body (Sec. 5, p. 7, App. A, p. 16). Atari: pretrain 250M environment steps, test 100K steps
  (400K frames), following VISR (Sec. 5, pp. 7-8, App. A, p. 16).

### Architecture and sizes

- DrQ base agent (actor-critic for DMControl, Double-DQN-style Q network for Atari) with a conv
  encoder f_theta (3 conv layers, 32/64/64 channels, for Atari; a shared encoder with 32 channels
  for DMControl) ending in an FC layer with LayerNorm and Tanh, output dimension reduced from 50 to 15 (Sec. 3.2, p. 5,
  App. A, App. B, Tables 7-9, pp. 16-18). Projection head: 2-layer MLP, hidden 128, output 64
  (App. A, p. 16).

### Objective

- Intrinsic reward: the log of c plus the mean distance (to the n_z-th power) from a
  state's latent to its k nearest neighbours in the minibatch, a particle-based entropy
  estimate (Eq. 4-5, p. 4); c = 1; k searched in {3, 5, 10} (Table 8, p. 17). Normalised by a
  running mean of the reward (Sec. 3.1, p. 4).
- Encoder trained with a SimCLR-style contrastive loss on two augmented views, temperature 0.1
  (Sec. 3.2, p. 5, App. A, p. 16). The intrinsic reward and the Q-learning both use the encoder.

### Training and compute

- 5M pretraining steps on DMControl; 250M on Atari (App. A, p. 16). Atari finetuning 100K steps,
  evaluation on 125K steps; DMControl 3 seeds, Atari-26 10 seeds in Table 2, 3 seeds in Table 4
  (Fig. 3, p. 7, Table 2, p. 8, Table 4, p. 9). Two gradient steps per environment step
  (Sec. 5, p. 6). The paper calls the pretraining computationally intensive (Sec. 6, p. 10);
  hardware and hours aren't given. Reader's arithmetic from the paper's own conversion (100K steps =
  400K frames, Sec. 5, p. 7): 250M Atari pretraining steps are about 1B frames per game.

### Design choices

- Particle entropy in a representation space rather than pixel density: the baseline count
  bonus on pixels fails (C1).
- Averaging over all k neighbours rather than the k-th alone, for stability (Eq. 3-4, p. 4).
- Contrastive encoder rather than random: a fixed random encoder drops median 47.50 to 33.24
  (Table 4, p. 9) (C6).
- k-nearest-neighbour rather than random neighbours: median 20.80 (C6).
- Keep the pretrained value head: it beats a re-initialised head (C7).

## Assumptions

- A1: There is a long reward-free pretraining phase in the same environment as the downstream
  tasks (the same game or body), 5M steps on DMControl and 250M on Atari, and its cost is not
  charged to the downstream task (Sec. 2, p. 2, Sec. 5, p. 7).
- A2: Downstream tasks provide an environment reward, used only in a short test phase
  (100K Atari steps; 0.5M to 2M DMControl steps in the plots) (Sec. 5, p. 7).
- A3: The pretraining reward is a function of the agent's visited states only: the aim is to
  see as many distinct states (in latent space) as possible. Reward-free mode has episodes that
  end in the usual game-over (Atari terminal on life loss) (reader's inference, Table 7, p. 17).
- A4: Atari uses 26 easy games (selected by above-random performance of agents in prior work)
  and the 57-game suite; DMControl uses locomotion tasks of three bodies (Sec. 5, p. 7).
- A5: Intrinsic and extrinsic rewards are on a similar scale; the paper's discussion says
  finetuning works best then (Sec. 6, p. 10).
- A6: The intrinsic reward is computed in the minibatch from the replay buffer and is
  non-stationary and non-additive (Sec. 3.1, p. 4, Sec. 6, p. 10).
- A7: Prop. 1 needs an episodic MDP with a finite state space, a deterministic encoder and a
  policy that is optimal for the intrinsic reward (Prop. 1, App. D, p. 16).

## Claims

- C1: On DMControl, with 5M reward-free pretraining steps, the paper says APT beats DrQ from
  scratch and a count-based bonus on every task (six dense and six sparse: Cheetah, Hopper and
  Walker Jump Sparse, Cheetah and Hopper Reach Sparse, Walker Escape Sparse). In Fig. 3 (read
  from the figure) the three methods end about level on Cheetah Run, Cheetah Flip Backward and
  Walker Walk, so the gain there is early speed; the final gain is clear on Hopper Hop, Walker
  Run and the sparse Jump and Reach tasks; on Walker Escape Sparse the count-based bonus reaches
  about 0.75 against about 1.0. 3 seeds [A1, A2, A4] (Sec. 5, Fig. 3, p. 7).
- C2: On the Atari-26 subset after 250M reward-free steps per game and 100K finetuning steps
  (10 seeds; DrQ and SPR in the table have no such pretraining), APT reaches median human-normalized
  score 47.50 and mean 69.55 with 7 superhuman games, against DrQ 26.8, 35.7, 2 and SPR
  41.5, 70.4, 7; SPR's mean is higher than APT's [A1, A2, A4, A5] (Table 2, p. 8).
- C3: On the full 57 games (same 250M-step pretraining) APT has median 33.41, mean 47.73 and 12
  superhuman games, against VISR 6.81, 102.31 and 11 in Table 3; Table 10's rows give VISR
  9.41 and 68.42 and, counted by the reader, 10 superhuman games for VISR and 11 for APT (its
  footer says 11 and 12) [A1, A2, A4] (Table 3, p. 9, Table 10, p. 19).
- C4: With pixel input, the state-based unsupervised methods DIAYN and MEPOL, with or without
  contrastive learning, score far below APT on Atari-26 (medians: DIAYN 1.34, DIAYN w/ CL
  1.76, MEPOL 0.34, MEPOL w/ CL 1.05, APT 47.50; DIAYN means 25.39 and 28.44 against 69.55)
  [A1, A2, A4] (Table 3, p. 9).
- C5: Against VISR, APT has the higher median in both tables (47.50 vs 9.50 on 26 games in
  Table 3; 33.41 vs 6.81 on 57); VISR's mean is higher in Table 3 (128.07 vs 69.55; 102.31 vs
  47.73) but lower in Table 2 (64.31 vs 69.55). The authors attribute APT's advantage to
  hard-exploration games and VISR's to dense-reward games [A1, A2, A4] (Table 2, p. 8, Table 3,
  p. 9, Sec. 5, p. 9).
- C6: Ablations on Atari-26 (Table 4: 3 seeds; median / mean): full APT 47.50 / 69.55; without the
  optimisation change 41.50 / 60.10; without the architecture change 45.71 / 67.82; with random
  neighbours 20.80 / 24.97; with a fixed random encoder 33.24 / 41.08; APT without contrastive
  learning scores 21.23 median, 28.12 mean (Table 3, seed count not stated) [A1, A2, A4] (Table 4, p. 9, Table 3, p. 9).
- C7: Finetuning the pretrained actor-critic head beats re-initialising it on all 5 Atari
  games in Table 5 (Alien 2614.8 vs 1755.0; Freeway 29.9 vs 15.2; Qbert 17671.2 vs 2138.3;
  Private Eye 96.1 vs 61.3; MsPacman 2827.1 vs 1724.9; 3 seeds); the text says 4 of 5
  [A1, A2, A5] (Table 5, p. 10).
- C8: A "Pos Reward APT" variant given a constant positive "do not die" reward and no entropy
  reward visits about 27 times fewer unique RAM states than APT in MsPacman (5M pretraining steps; 3
  seeds); its zero-shot reward is 363.7 versus 687.1 for APT [A1, A4] (Sec. 5, p. 9).
- C9: For a fixed encoder and finite state space the intrinsic reward goes to zero as the
  number of visits grows, for an optimal policy for the intrinsic reward in an episodic MDP
  [A3, A7] (Prop. 1, App. D, p. 16).
- C10: The authors state that APT, using a small fraction of the samples, matches or is
  competitive with fully supervised canonical RL (Abstract and Sec. 6, pp. 1, 10), and surpasses
  DQN trained on hundreds of millions of steps (Sec. 5, p. 8). The sample count excludes the
  pretraining (C2) and Table 2 has no DQN column [A1, A2, A4] (Abstract, Sec. 5, p. 8, Sec. 6, p. 10).

## Implementation notes

- DrQ augmentation: pad 4 pixels, random crop to 84 x 84; contrastive learning rate 0.001
  (source: App. A, p. 16). App. A also gives replay 100K, batch 512 and an IMPALA-style encoder
  without LSTM, while Table 7 (p. 17) gives minibatch 32, unbounded memory and a 3-conv Q network
  (32/64/64 channels) for Atari: the paper does not reconcile them, likely DMControl versus Atari
  (reader's guess; source: assumption).
- Atari: frame stack 4, action repeat 4, reward clipping [-1, 1], terminal on life loss,
  Double Q, dueling, n-step 10, epsilon-greedy with decay 2500 (source: Table 7, p. 17).
- DMControl action repeat: Cheetah 4, Walker 2, Hopper 2; frame stack 3 (source: Table 6, 9, pp. 16, 18).
- Sparse DMControl tasks: Jump Sparse (reward 1 above a height), Reach Sparse (reward 1 at a
  target), Walker Turnover Sparse (reward 1 when flipped upright); episode ends at the goal
  (source: App. E, p. 18).
- Code: the URLB repository (source: App. A, p. 16, authors' code
  https://github.com/rll-research/url_benchmark).
- Atari MsPacman unique-state counts use the RAM-state measure of Anand et al. 2019
  (source: Sec. 5, p. 9).

## Limitations / open questions

- The paper's limits: works best when intrinsic and extrinsic rewards have similar scale,
  has trouble in dense-reward games, intrinsic reward is non-stationary; pretraining is
  compute-heavy and the whole pretrained model can forget (Sec. 6, p. 10).
- The text's numbers do not match its tables in places (reader's check; claims use the
  tables). Superhuman games: the text says 15 on the full suite against at most 12 before and
  eight on Atari-26 (Sec. 5, p. 8); Table 3 gives 12 against 11 and Table 2 gives 7 (its rows
  give 7), and Table 10's footer says 12 and 11 where its rows give 11 and 10. Gains over DrQ:
  the text reports +54% median and +73% mean, Table 2 gives +77% (47.50 vs 26.8) and +95%
  (69.55 vs 35.7). The introduction's "3x" a median above prior unsupervised RL and DQN is about
  the 57-game suite (p. 2); Table 3 gives 33.41 against VISR's 6.81. VISR on Atari-26: Table 2 has
  median 12.36, mean 64.31 and 6 superhuman games, Table 3 has 9.50, 128.07 and 7. APT's own
  scores differ between Tables 2 and 10 (Gopher 2590.4 and 2190.4, Ms Pacman 2827.1 and 2527.1,
  Demon Attack 5071.8 and 6871.8). Table 4's APT row (3 seeds) equals Table 2's (10 seeds).
- APT's raw scores on the hardest Atari games in Table 10 are small (Montezuma's Revenge 0.2,
  Pitfall -12.8, Private Eye 96.1, Venture 231.0), so strong exploration is not visible there
  (reader's observation, selection of games is the reader's).
- The sample counts leave out the pretraining (C10, C2); the paper gives no wall-clock cost.
- URLB (laskin2021urlb, a later note on this branch) reports APT from pixels below
  no-pretraining on all 12 DMControl tasks at every pretraining snapshot, which conflicts with
  C1; its APT uses forward/inverse-dynamics representations instead of this contrastive encoder,
  DrQ-v2, 2M rather than 5M pretraining steps, and different tasks.
- No discussion of noisy-TV or other uncontrollable randomness: a kNN bonus in a learned
  latent space could be drawn to random pixels (reader's inference; the contrastive encoder
  with augmentation may suppress some of it; untested here).
- Comparisons use the best number per game from other papers (Table 2 caption, p. 8) and a
  VISR reimplementation (Table 10 caption, p. 19); not the same code.
- Open question: how much of the DMControl gain comes from 5M steps of pretraining versus the
  finetune budget? The scratch baseline is not given the same 5M steps.

## Related

- related [[burda2019exploration]]: RND is a different novelty bonus (prediction error of a
  random network); APT's bonus is a kNN distance in a learned latent, with no learned predictor.
- related [[badia2020never]]: NGU also uses a kNN novelty bonus on embeddings (episodic); APT
  cites a Badia et al. kNN count bonus for Atari (Sec. 4, p. 6) without naming which paper.
- related [[campos2021behavior]]: also reward-free pretraining on Atari then transfer; BT keeps the
  pretrained policy frozen as an explorer, APT finetunes its actor-critic. That note's
  [[campos2021behavior#C1]] compares against APT's 33.41 Atari-57 median (Table 3 here) and
  reports higher reward-free medians for NGU and RND policies.
- related [[eysenbach2019diversity]]: APT's baseline family (DIAYN), which it says lacks explicit
  exploration and works only from states (Sec. 2, p. 3, Table 1, p. 5).
- related [[savinov2019episodic]]: another novelty bonus with a learned embedding; APT does not
  use a reachability network.
- laskin2021urlb (later note on this branch, linked from there): runs APT from pixels on 12
  DMControl tasks and finds it below no-pretraining at every snapshot (see Limitations).
- related (our setting, untested): APT is the one reward-free method here that works from pixels
  and on Atari with finetuning on the game reward; a shmup score reward would be the downstream
  reward. Its Atari gains came after 250M reward-free steps per game, were on easy games, hard-exploration
  games stayed near zero (Table 10), and URLB's pixel runs of APT were below scratch. Untested for
  a shmup.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
