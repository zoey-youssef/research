---
id: aytar2018youtube
title: Playing hard exploration games by watching YouTube
authors: [Yusuf Aytar, Tobias Pfaff, David Budden, Tom Le Paine, Ziyu Wang, Nando de Freitas]
year: 2018
venue: NeurIPS 2018 (arXiv v2 read)
url: https://arxiv.org/abs/1805.11592
arxiv: 1805.11592
doi:
pdf_sha256: 424ba0f73fbc19ed162ea417bbfd5261b05ca8292b7d8ed444a28359fe39466a
tags: [imitation-from-observation, one-shot-imitation, reward-learning, self-supervised, temporal-distance, audio-visual, hard-exploration, domain-gap, atari, video]
area: imitation-from-video
area2: exploration
status: read
read: 2026-12-07
---

# Playing hard exploration games by watching YouTube

<!-- Read from arXiv v2 (2018-11-30), 15 PDF pages, all read: pp. 9-11 are references (p. 9 also holds Fig. 8 and Table 1), pp. 12-15 the supplementary material. PDF and printed page numbers agree. The linked YouTube videos were not watched. -->

## TL;DR

Learns a per-game frame embedding from three unaligned YouTube videos (predicting time gaps between
frames and between frame and audio), then rewards IMPALA for reaching checkpoints along one more
video. Above average human on Montezuma's Revenge, Pitfall! and Private Eye, even with no game reward.

## Problem

Sparse-reward games such as Montezuma's Revenge defeat naive exploration; intrinsic motivation
re-explores what was found but gives little guidance on where unfound states are (Sec. 1, pp. 1-2).
Imitation methods such as DQfD assume no domain gap between demonstrator and agent observations and
access to the demonstrator's exact actions and rewards, which restricts demonstrations to ones
collected specially in the agent's setup (Sec. 1, p. 2). Web gameplay video differs in size,
resolution, aspect ratio, colour and overlays (text, avatars), has no actions or rewards, and
different players' videos have no frame-by-frame alignment (Fig. 1, p. 2, Sec. 2, p. 3).

## Method

### Setup

- Per game, four YouTube videos of human play, 3 to 10 minutes: three train the embedding, one gives
  the demonstration (Sec. 6, p. 6). Montezuma's Revenge has one extra far-out-of-distribution video,
  used only to test alignment (App. 8.1, p. 12).
- Inputs to the method are video frames and audio; no demonstrator actions, rewards, frame alignment
  or class labels (Abstract, Sec. 1, p. 2).
- Pre-processing: videos are cropped to a listed window from a listed start time and resized to
  140×140; embedding training uses at most 9000 frames (10 min) per video, checkpoints the whole
  video (App. 8.1, p. 12).
- The listed videos' high scores (App. 8.1, p. 12): Montezuma's Revenge 242,900; 54,700; 72,700;
  6,100; 11,900 (five videos). Private Eye 101,800; 101,600; 101,500; 101,800. Pitfall! 113,332;
  64,275; 27,334; 114,000.

### Architecture and sizes

- Visual embedding φ: three padded 3×3 conv layers (32, 64, 64 channels) with 2×2 max-pooling, three
  64-channel residual blocks without down-sampling, then a 2-layer 1024-wide MLP; ReLU and batch norm;
  L2-normalised output. Input is a 128×128×3×4 random crop of four consecutive 140×140 RGB frames
  (Sec. 5, p. 6).
- Audio embedding ψ: four width-8 1D conv layers (32, 64, 128, 256 channels) with 2× max-pooling and
  one 1024-wide linear layer, on a width-137 ("6ms") sample of 256 STFT frequency channels;
  L2-normalised (Sec. 5, p. 6).
- Classifiers τ_tdc and τ_cmc (same shape, separate weights): element-wise product of the two
  embeddings, then an MLP of widths (1024, 6) with ReLU (Sec. 5, p. 6).
- Agent: IMPALA with 100 actors; the one change to the published network is that the 2-vector of
  distances to the next two checkpoints is concatenated to the flattened last conv output
  (Sec. 5, p. 6).

### Objective

- TDC: cross-entropy for which of K = 6 intervals {[0], [1], [2], [3-4], [5-20], [21-200]} holds the
  time gap between two frames of one video (Sec. 3.1, Eq. 1, p. 4).
- CMC: the same loss for the time gap between a video frame and an audio snippet (Sec. 3.2, pp. 4-5).
- Embedding loss L = L_tdc + λ·L_cmc; λ is not given (Sec. 3.2, p. 5).
- Imitation reward: checkpoints every N = 16 frames of one embedded video; 0.5 when the dot product
  of the zero-centred, L2-normalised agent and checkpoint embeddings exceeds α, else 0 (Eq. 2, p. 5).
  Checkpoints must be collected in soft order: the next one is among v(n+1) … v(n+1+Δt), Δt = 1.
  α = 0.5, but 0.92 for the pixel-only baseline (Sec. 4, pp. 5-6).
- The agent trains on the imitation reward, optionally plus the environment reward (Sec. 5, p. 6).

### Training and compute

- Embedding: sample a training video, an interval, a gap in it, then a frame pair with that gap;
  Adam, learning rate 1e-4, batch 32, 200,000 steps (Sec. 5, p. 6).
- Agent: 100 actors (Sec. 5, p. 6); learning curves run to the tick labelled 2G environment
  interactions on Montezuma's Revenge and Pitfall!, and to about 150M on Private Eye (Fig. 8, p. 9).
- Hardware and wall-clock time: not stated.

### Design choices

- Self-supervised tasks solved jointly across videos, to force a shared representation without labels
  or alignment (Sec. 3, p. 4); compared with pixels, single-view TCN and L3-Net (C1, C2, C3).
- Classifying time gaps instead of TCN's triplet ranking, which avoids tuning a neighbourhood size and
  margin (Sec. 2, p. 3); compared with TCN (C1, C5).
- Audio as a second signal, since Atari sounds mark salient events (Sec. 3.2, p. 4): combined vs
  TDC-only cycle-consistency (C1) and activation maps (C6).
- Cycle-consistency to compare embeddings (no ablation of the measure): v_i of V goes to its nearest
  neighbour in W and back to v_k, consistent if |i − k| ≤ 1; P_φ is the percentage consistent, P³_φ
  requires it along V→W→U→V and V→U→W→V (Sec. 3.3, p. 5).
- Checkpoint reward in embedding space, not pixels (C8, C9); no restarts from checkpoints (C15).

## Assumptions

- A1: Evaluation is on three single-player Atari 2600 games chosen as hard exploration problems with
  sparse rewards: Montezuma's Revenge, Pitfall! and Private Eye (Sec. 6, p. 6).
- A2: One embedding is trained per game, on three YouTube videos of that same game (Sec. 6.2, p. 8).
- A3: The videos are picked by the authors: four per game, of human play, with deliberately differing
  visual appearance (Sec. 6, p. 6, App. 8.1, p. 12).
- A4: Each video's game screen is spatially registered by one fixed per-video transform: a
  keypoint-based affine alignment from the first frame, or the listed crop window (Sec. 6, p. 7,
  App. 8.1, p. 12).
- A5: The videos carry audio that corresponds with salient game events (jumping, collecting items or
  points) (Sec. 3.2, p. 4).
- A6: Videos differ from the agent's environment in appearance (colour, resolution, aspect, overlays)
  but show the same game content, so the same places can be reached in both (reader's inference,
  Fig. 1, p. 2).
- A7: A single video exists that shows a long, successful trajectory through the game, and following
  its checkpoints in order is a good way to score (reader's inference, Sec. 4, p. 5, App. 8.1, p. 12).
- A8: The agent can interact with the environment at scale: distributed IMPALA with 100 actors, up to
  billions of interactions (Sec. 5, p. 6, Fig. 8, p. 9).
- A9: The policy network is also given its distance to the next two checkpoints as input
  (Sec. 5, p. 6).
- A10: The environment's variation is small enough that one demonstrated trajectory stays valid; the
  stated randomness is 1 to 30 no-op actions at the start of evaluation episodes, and no sticky
  actions are mentioned (reader's inference, Sec. 6.2, p. 8).

## Claims

- C1: Cycle-consistency (P_φ / P³_φ, in %) is: L2 pixel distance 30.5 / 8.4; single-view TCN
  32.2 / 15.9; TDC 42.0 / 23.0; L3-Net 27.3 / 10.9; CMC 41.7 / 23.6; combined TDC+CMC 44.2 / 27.5.
  P_φ is between the test video and the first training video, P³_φ between the test video and the
  first two; the TCN and L3-Net reimplementations were tuned for best P³_φ [A1, A2, A3, A4, A5, A6]
  (Sec. 6.1, Fig. 5, pp. 6-7).
- C2: TDC and CMC alone align better than TCN and L3-Net, particularly in deeper layers; combining
  them is best for both 2- and 3-way cycle-consistency, with no performance loss in the fully
  connected layers [A1, A2, A3, A4, A5, A6] (Sec. 6.1, Fig. 5, pp. 6-7).
- C3: In t-SNE projections of one path through Montezuma's Revenge's first room, raw pixels fail to
  align sequences from different sources, while the combined embedding aligns them, including the
  emulator frames and a YouTube video both held out of training [A1, A2, A3, A4, A5, A6]
  (Fig. 2, p. 3, Sec. 6.1, p. 7).
- C4: The purely cross-modal embeddings (L3-Net, CMC) give scattered, disjoint trajectories, likely
  due to sparse salient audio according to the text (the Fig. 6 caption says missing long-range
  dependencies); TDC and TDC+CMC are more globally consistent and less likely to give false positives
  under the checkpoint distance [A1, A2, A3, A4, A5, A6] (Sec. 6.1, Fig. 6, p. 7).
- C5: In the later layers TCN reduces the first-room trajectory (to the key and back) to a
  single curve, although the two halves should show some similarity [A1, A2, A3, A4, A6]
  (App. 8.4, Fig. 11, p. 13, p. 15).
- C6: Final conv-layer activations of φ concentrate on the player, enemies and inventory, not on
  distractors (moving sand) or video artifacts; CMC and combined embeddings emphasise items such as
  the key more, likely because of their pickup sounds [A1, A2, A3, A4, A5] (Sec. 6.1, Fig. 7, pp. 7-8).
- C7: IMPALA without an imitation reward collects none of the rewards in Montezuma's Revenge and
  Pitfall!, and only the first two in Private Eye [A1, A8] (Sec. 6.2, Fig. 8, p. 8).
- C8: With checkpoint rewards computed on pixel features instead of the learned embedding, the agent
  reaches 17k points in Private Eye but makes no progress in the other two games
  [A1, A3, A4, A7, A8, A9, A10] (Sec. 6.2, Fig. 8, p. 8).
- C9: The combined TDC+CMC embedding gives clearly better results than the pixel embedding, even when
  the agent gets only the imitation reward [A1, A2, A3, A4, A5, A6, A7, A8, A9, A10]
  (Sec. 6.2, Fig. 8, p. 8).
- C10: Best-policy mean scores over 200 episodes with 1-30 no-op starts, for Montezuma's Revenge /
  Pitfall! / Private Eye: imitation reward only 37,232.7 / 54,912.4 / 98,212.5; imitation plus
  environment reward 58,175.1 / 76,812.5 / 98,763.2
  [A1, A2, A3, A4, A5, A6, A7, A8, A9, A10] (Sec. 6.2, Table 1, pp. 8-9).
- C11: Against published numbers (DQfD 4,659.7 / 57.3 / 42,457.2; average human 4,743.0 / 6,464.0 /
  69,571.0), the agent is the first to convincingly exceed average human score on all three games,
  even without environment reward, the first to solve the whole first level of Montezuma's Revenge and
  Private Eye, and far above prior work on Pitfall! [A1, A2, A3, A4, A5, A6, A7, A8, A9, A10]
  (Sec. 6.2, Table 1, pp. 8-9).
- C12: On Montezuma's Revenge, agents trained from three different expert videos all clear the first
  level; expert 1 scores highest although it also has the biggest domain shift, so the authors
  conclude that domain shift in the expert video is not a significant factor
  [A1, A2, A3, A4, A5, A6, A7, A8, A9, A10] (Sec. 6.2, Fig. 8, pp. 8-9).
- C13: Replacing IMPALA's conv layers with the frozen φ (leaving two 256-wide linear layers, about 60%
  fewer trainable parameters) does not quite match end-to-end learning on Montezuma's Revenge but
  still significantly outperforms the previous state of the art
  [A1, A2, A3, A4, A5, A6, A7, A8, A9, A10] (App. 8.3, Fig. 10, p. 13).
- C14: With those frozen features, also giving the policy the next checkpoint's embedding
  significantly speeds up learning [A1, A2, A3, A4, A5, A6, A7, A8, A9, A10] (App. 8.3, Fig. 10, p. 13).
- C15: Restarting the agent from checkpoints recorded along its own trajectory gave minimal
  improvement, given the very long demonstrations
  [A1, A2, A3, A4, A5, A6, A7, A8, A9, A10] (Sec. 5, p. 6).
- C16: Third-person imitation combining GAIL with adversarial domain confusion made no progress with
  the very long YouTube demonstration trajectories [A3, A7] (Sec. 2, p. 3).
- C17: The audio in the YouTube footage made a substantial contribution to the learnt visual
  embedding, although the agent gets no audio from the emulator [A1, A2, A3, A4, A5] (Fig. 3, p. 4).

## Implementation notes

- The games, agent and scale of the GAIL attempt in C16 are not stated (source: Sec. 2, p. 3).
- Frame rate: 9000 frames are said to be 10 minutes, so videos are presumably sampled at 15 frames/s;
  the agent's frame skip is not stated (source: assumption from App. 8.1, p. 12).
- λ in L = L_tdc + λ·L_cmc, how intervals are weighted when sampled, how audio snippets are paired with
  frames for CMC, and the audio sample rate are not stated (source: Sec. 3.2, p. 5, Sec. 5, p. 6).
- CMC uses the same six classes as TDC (source: Fig. 3, p. 4, and Sec. 5, p. 6, τ output width 6).
- What the embeddings are zero-centred over for the reward is not stated (source: Eq. 2, p. 5); in the
  layer-wise evaluation features are centred and L2-normalised (source: Sec. 6.1, p. 7).
- The table of C1 matches the fc2 points of the layer plots, so it reports the final layer
  (source: assumption from Fig. 5, p. 6).
- The base agent is [[espeholt2018impala]]; its variant (shallow or deep encoder), hyperparameters,
  action set, episode termination, frame preprocessing for φ, and whether the pixel-feature agent
  also got the environment reward are not stated (source: Sec. 5, p. 6, Fig. 8, p. 9).
- Read by eye from Fig. 10, end points are about 80K end-to-end, 45K frozen, 51K conditioned; the
  conditioned curve leads end-to-end until about 500M (source: assumption from Fig. 10, p. 13).

## Limitations / open questions

- Inconsistency: the text says the pixel distance performs worst (Sec. 6.1, p. 7), but in the table
  L3-Net is below it on P_φ (27.3 vs 30.5), though above it on P³_φ (10.9 vs 8.4) (Fig. 5, p. 6).
- Inconsistency: Sec. 6 calls a keypoint (Harris corners) affine transform from the first frame the
  only pre-processing (p. 7); the supplement lists crop windows and resizing (App. 8.1, p. 12).
- Open question: Fig. 8's ticks 0, 400M, 800M, 1G, 2G are evenly spaced, so the last two look rounded
  and the true interaction budget is unclear (Fig. 8, p. 9).
- Open question: in the layer plots the baselines peak before the fully connected layers, and at res2
  TCN's P³_φ is about level with TDC's (Fig. 5, p. 6); how much of C1's margin is the layer choice?
- Open question: the paper doesn't say which game C1's table and Fig. 5 were measured on.
- Open question: which listed video is the demonstration, expert 1, 2 or 3, or the
  out-of-distribution one? Experts 2 and 3 are "two additional videos" of Montezuma's Revenge "from
  our set" (Sec. 6.2, p. 8), so φ may have been trained on them.
- Open question: C12's three videos also differ in score and play (App. 8.1, p. 12), so domain shift
  isn't separated from demonstration quality. In Fig. 8 the imitation-only agent (about 49K) ends
  above the full method with experts 2 and 3 (about 40K and 31K, read by eye).
- The only agent baseline on the embedding is pixels: no agent uses TDC-only, CMC-only, TCN or L3-Net
  features, so how much audio helps the RL result is not measured (reader's observation, Fig. 8,
  p. 9). No sweep of N, α, Δt or the checkpoint-distance input is reported.
- Scores are of the "best policy" with no seed count or variance (Table 1, p. 9); comparison numbers
  are quoted from other papers, not rerun (Sec. 6.2, p. 8).
- Videos are few and hand-picked (App. 8.1, p. 12), with no automatic way to find or filter them. All
  score above Table 1's average human (lowest: 6,100 vs 4,743.0, 101,500 vs 69,571.0, 27,334 vs
  6,464.0), so weaker demonstrations are untested; no player is called a record holder
  (reader's comparison of p. 12 with Table 1, p. 9).

## Related

- uses [[espeholt2018impala]]: the RL agent is IMPALA with 100 actors, plus checkpoint distances.
- related [[dwibedi2019cycle]]: label-free per-frame video embeddings that train on cycle consistency.
- related [[baker2022video]]: also uses web gameplay video, but labels it with actions by an IDM.
- related [[lee2022multigame]]: Atari from others' play, offline, with actions and returns, many games.
- related [[badia2020agent57]]: later beats the human baseline on these games without demonstrations.
- related [[zakka2021xirl]]: also an RL reward from action-free video via per-frame embeddings.
- related [[liu2018context]]: also imitates observation-only video across a visual domain gap.
- related [[gan2020noisy]]: also uses sound for hard-exploration Atari games, as an intrinsic reward.
- related [[dean2020hear]]: also learns frame-sound association in Atari, as a curiosity reward.
- related [[machado2018revisiting]]: recommends sticky actions; this paper reports no-op starts only.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
