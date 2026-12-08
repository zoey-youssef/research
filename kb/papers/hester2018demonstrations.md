---
id: hester2018demonstrations
title: Deep Q-learning from Demonstrations
authors: [Todd Hester, Matej Vecerik, Olivier Pietquin, Marc Lanctot, Tom Schaul, Bilal Piot, Dan Horgan, John Quan, Andrew Sendonaris, Gabriel Dulac-Arnold, Ian Osband, John Agapiou, Joel Z. Leibo, Audrunas Gruslys]
year: 2018
venue: AAAI 2018 (arXiv v4 read)
url: https://arxiv.org/abs/1704.03732
arxiv: 1704.03732
doi: 10.1609/aaai.v32i1.11757
pdf_sha256: 2310fe122249324fdb107237fa7899d2801f3240bf2945dcc6939b6907711221
tags: [learning-from-demonstrations, dqn, prioritized-replay, offline-pretraining, human-demonstrations, atari]
area: rl-algorithms
area2: exploration
status: read
read: 2026-12-08
---

# Deep Q-learning from Demonstrations

<!-- Read from arXiv v4 (2017-11-22), all 12 PDF pages: p. 7 ends with the references' start, pp. 8-9 references, pp. 10-12 the supplementary material (parameters, Fig. 3, Table 2). PDF pages are cited. Linked videos not watched. -->

## TL;DR

DQfD pre-trains a DQN on a small set of human demonstrations (TD, margin and L2 losses), then keeps them
in prioritized replay while learning online. On 42 Atari games it beats PDD DQN over the first million
steps on 41, and reports state-of-the-art scores on 11.

## Problem

Deep RL needs very many interactions and performs poorly while learning, which rules out tasks where
the agent must learn on the real system with no accurate simulator (pp. 1-2). Such systems often have
logs from a previous controller. The aim is an agent that performs well from its first interaction and
can still improve beyond the demonstrator (p. 2). Pure imitation (e.g. DAGGER) cannot exceed the
expert; filling a replay buffer with demonstrations alone keeps neither initial performance nor the
data (pp. 2-3).

## Method

### Setup

- 42 ALE games, chosen at random; state is four stacked 84×84 greyscale frames; 18 actions in every
  game; discount 0.99; actions repeated for 4 frames; up to 30 no-op starts; scores are game scores
  (p. 4).
- Demonstrations: one human player played each game 3 to 12 times, each episode to termination or 20
  minutes; states, actions, rewards and terminations were logged. 5,574 to 75,472 transitions per game
  (p. 5).
- Rewards for all three algorithms are unclipped and mapped as r_agent = sign(r)·log(1+|r|) (p. 5).
- Compared: DQfD; PDD DQN (prioritized dueling double DQN) with n-step returns and no demonstrations;
  supervised imitation of the demonstrations with a cross-entropy loss, the same network and L2, no
  TD loss and no environment interaction (pp. 4-5). Each averaged over four trials (p. 4).

### Architecture and sizes

- The dueling convolutional network of Wang et al. for all three algorithms (p. 5); layer sizes are
  not restated.
- Replay: demonstrations are kept permanently; self-generated data overwrites only self-generated data
  once the buffer is full (p. 4, Alg. 1). Buffer capacity: not stated.
- Behaviour policy: ε-greedy with ε = 0.01 (Alg. 1, p. 4, p. 10).

### Objective

- J(Q) = J_DQ + λ1·J_n + λ2·J_E + λ3·J_L2: 1-step double-DQN loss, n-step (n = 10) double Q loss, a
  large-margin classification loss J_E = max_a[Q(s,a) + l(a_E,a)] − Q(s,a_E), and L2 on weights and
  biases (pp. 3-4). λ1 = 1.0, λ2 = 1.0, λ3 = 1e-5, margin l = 0.8 for a ≠ a_E (p. 10).
- All losses apply to demonstration data in both phases; the margin loss is off (λ2 = 0) for
  self-generated data (p. 4).
- Prioritized replay with small constants ε_a (agent) and ε_d (demonstration) added to the priorities,
  which controls how often each kind is sampled; α = 0.4, β0 = 0.6, ε_a = 0.001, ε_d = 1.0 (p. 4,
  p. 10).

### Training and compute

- Pre-training: k = 750,000 mini-batch updates on demonstration data alone; then online learning with
  the same losses on mixed mini-batches (Alg. 1, p. 4, p. 10).
- Target network copied every 10,000 steps (p. 10). Online scores are compared over 200 million steps
  (p. 5).
- Hyperparameters were tuned informally on six games and then fixed for all games; the coarse search
  over prioritization and n-step gave the same best values for DQfD and PDD DQN (p. 4).
- The authors note that DQN and DQfD receive three orders of magnitude more interaction data than
  demonstration data (p. 7).
- Batch size, learning rate, hardware and wall-clock time: not stated.

### Design choices

- Margin loss during pre-training grounds the values of actions the demonstrator never took (p. 3);
  ablated, and compared with a cross-entropy version, ADET (C11, C12).
- n-step returns (n = 10) to propagate values along demonstrated trajectories (p. 4); ablated (C11).
- Pre-training before any interaction, and keeping demonstrations in replay: compared with buffer
  spiking and HER (C12, C13).
- Prioritized replay sets the demonstration share automatically (C14); no ablation of fixed ratios.
- L2 against over-fitting the small demonstration set (p. 4): no ablation. Log-scaled unclipped
  rewards so the demonstrator and agent value rewards alike, e.g. Private Eye (p. 5): no ablation.

## Assumptions

- A1: Discrete actions in ALE Atari 2600 games, with the 18-action set, 4-frame action repeat and
  random no-op starts (p. 4).
- A2: The demonstrations are recorded in the agent's own environment, with its observations, the
  demonstrator's actions and the environment's rewards (p. 3, p. 5).
- A3: A small set of human demonstrations per game: one player, 3 to 12 episodes, 5,574 to 75,472
  transitions (p. 5).
- A4: After pre-training the agent can interact with the environment for many steps, here up to 200
  million (p. 5).
- A5: Rewards are unclipped and log-scaled for every compared algorithm (p. 5).
- A6: One hyperparameter set, tuned informally on six games, is used on all games (p. 4).
- A7: A separate agent and demonstration set per game (reader's inference, p. 5).
- A8: DQfD scores are the best 3-million-step window of online training, averaged over four seeds,
  while previously published numbers are a best agent at its best iteration over 100 episodes
  (Table 1, p. 6).

## Claims

- C1: DQfD scores better than PDD DQN over the first million steps on 41 of 42 games [A1, A2, A3, A5,
  A6, A7] (Abstract, p. 1, p. 5).
- C2: On average PDD DQN needs 83 million steps to catch up with DQfD's performance and never
  surpasses it in mean scores [A1, A2, A3, A4, A5, A6, A7] (p. 5).
- C3: DQfD beats pure supervised imitation in mean score on 39 of 42 games [A1, A2, A3, A4, A5, A6,
  A7, A8] (p. 2, Table 2, p. 12).
- C4: On 31 games DQfD starts out above pure imitation, which the authors credit to the added TD loss
  generalising the demonstration data better [A1, A2, A3, A5, A6, A7] (p. 5).
- C5: DQfD outperforms the worst demonstration episode it was given in 29 of 42 games, and by the
  text plays better than the best demonstration in 14: Amidar, Atlantis, Boxing, Breakout, Crazy
  Climber, Defender, Enduro, Fishing Derby, Hero, James Bond, Kung Fu Master, Pong, Road Runner and
  Up N Down; Table 2's means support 13 of these, Amidar's 2325.0 being below its best demonstration's
  2341 [A1, A2, A3, A4, A5, A6, A7, A8] (p. 5, Table 2, p. 12).
- C6: DQfD scores higher than any previously published deep RL result with no-op starts on 11 of 42
  games: Alien 4745.9, Asteroids 3796.4, Atlantis 920213.9, Battle Zone 41971.7, Gravitar 1693.2,
  Hero 105929.4, Montezuma's Revenge 4739.6, Pitfall 50.8, Private Eye 40908.2, Q-Bert 21792.7, Up N
  Down 82555.0 [A1, A2, A3, A4, A5, A6, A7, A8] (Table 1, p. 6).
- C7: DQfD also beats the best UNREAL results on 10 games, although UNREAL picks the best
  hyperparameters per game; of six sparse-reward hard-exploration games that count-based-exploration
  DQN was also run on, DQfD learns better policies on four [A1, A2, A3, A4, A5, A6, A7, A8] (p. 5).
- C8: With the human demonstrations DQfD exceeds every previously published result on Hero and
  Pitfall; on Hero it also beats all the human demonstrations, and on Pitfall no earlier approach had
  any positive reward [A1, A2, A3, A4, A5, A6, A7, A8] (p. 5, Fig. 1, p. 6).
- C9: On Road Runner, with the smallest demonstration set (5,574 transitions, human maximum 20,200)
  and a score exploit unlike human play, DQfD is above PDD DQN for the first 36 million steps and
  matches it afterwards [A1, A2, A3, A4, A5, A6, A7] (p. 5).
- C10: Pure imitation learning is worse than the demonstrator's performance in every game; in Table 2
  its mean is below the best demonstration episode in all 42, but at or above the worst one in 7
  (Atlantis, Bowling, Boxing, Double Dunk, Road Runner, Solaris, Video Pinball) [A1, A2, A3, A5, A7]
  (p. 5, Table 2, p. 12).
- C11: On Montezuma's Revenge and Q-Bert, pre-training without the supervised margin loss starts much
  lower and improves more slowly; removing the n-step TD loss has nearly as large an effect on initial
  performance [A1, A2, A3, A4, A5, A6, A7] (p. 6, Fig. 2).
- C12: On Montezuma's Revenge and Q-Bert, replay buffer spiking, Human Experience Replay and ADET
  (DQfD with a cross-entropy supervised loss), all given prioritized replay, n-step returns and the
  same demonstrations, are worse than DQfD; DQfD and ADET are much better than the other two, so a
  supervised loss is critical [A1, A2, A3, A4, A5, A6, A7] (p. 6, Fig. 2).
- C13: Naively adding the small demonstration set to pure deep RL (only pre-training, or only filling
  the replay buffer) does not give a similar benefit and can be detrimental [A1, A2, A3, A4, A5, A7]
  (p. 7).
- C14: Under prioritized replay, how much more often demonstration data is sampled than under uniform
  sampling rises over training on Pitfall and Montezuma's Revenge, and in most other games converges
  to a game-specific near-constant [A1, A2, A3, A4, A5, A6, A7] (p. 5, Fig. 1, p. 6).
- C15: In most games imitation learning cannot perfectly classify the demonstrator's actions even on
  the demonstration set; the authors say humans may play unlike an agent's policy and may use
  information the agent's state lacks [A1, A2, A3, A7] (p. 7).

## Implementation notes

- Weights, margin, priority constants, pre-training length, ε, n and target period: as under Method
  (source: p. 10).
- Demonstration size per game, summed over Table 2: 911,615 transitions in 218 episodes over the 42
  games, median 17,550.5 per game (source: Table 2, p. 12, reader's sums).
- Batch size, learning rate and replay capacity are not given; taking those of the prioritized dueling
  baseline papers is the natural choice (source: assumption).
- The "Training Iteration" axis of 0-200 matches the 200 million steps of the comparisons, so one
  iteration is presumably 1 million steps (source: assumption).
- The supervised imitation baseline is trained only on the pre-training data, with no interaction
  (source: p. 5).

## Limitations / open questions

- The authors name as future work measuring how demonstration and agent data differ, and continuous
  actions, where the classification loss would become a regression loss (p. 7).
- Inconsistency: Table 1 and Table 2 give different DQfD scores for some games (Alien 4745.9 vs
  4737.5, Montezuma's Revenge 4739.6 vs 4638.4, Private Eye 40908.2 vs 42457.2, Pitfall 50.8 vs
  57.3), and the text gives 394.0 as DQfD's best 3-million-step average on Pitfall (p. 5, Table 1,
  p. 6, Table 2, p. 12).
- Inconsistency: 14 games are listed as beating the best demonstration, but Table 2's DQfD means
  exceed the best demonstration score in 13; Amidar is 2325.0 against 2341 (p. 5, Table 2, p. 12).
- Inconsistency: the catch-up point is 83 million steps for PDD DQN in the abstract and results, and
  82 million for "DQN" in the discussion (p. 1, p. 5, p. 7).
- Reader's reading of Table 2: imitation's mean is below the best demonstration on all 42 games but at
  or above the worst one on Atlantis, Bowling, Boxing, Double Dunk, Road Runner, Solaris and Video
  Pinball, so C10 holds against the best episode (Table 2, p. 12).
- Reader's count: over the best 3-million-step window DQfD's mean is above PDD DQN's on 20 games and
  below it on 22 (Table 2, p. 12). On Alien, Asteroids, Battle Zone and Gravitar, four of the 11 games
  of C6, the paper's own PDD DQN scores higher than DQfD. The demonstration benefit the paper shows is
  mostly early performance and a few hard-exploration games.
- "A few minutes of gameplay" (p. 7) is the paper's description; at 15 transitions per second (60 Hz
  with 4-frame repeat, reader's assumption) 75,472 transitions would be about 84 minutes.
- Four seeds, no spread reported; the loss ablations and the related-method comparisons cover two
  games only (p. 4, p. 6). On Q-Bert the four compared curves end close together (reader's reading,
  Fig. 2, p. 6).
- No sticky actions; the environment is evaluated with no-op starts (p. 4).

## Related

- uses [[schaul2016prioritized]]: prioritized replay, which also sets the demonstration share.
- uses [[wang2016dueling]]: the dueling network used by all three algorithms.
- uses [[vanhasselt2016double]]: the double Q-learning target in the 1-step and n-step losses.
- extends [[mnih2015human]]: DQN with demonstrations, pre-training and a supervised loss.
- related [[ross2011reduction]]: DAGGER, the imitation method the paper contrasts itself with.
- related [[aytar2018youtube]]: drops DQfD's need for demonstrator actions and rewards; its quoted
  DQfD Montezuma's Revenge score, 4,659.7, matches neither table of the version read here.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
