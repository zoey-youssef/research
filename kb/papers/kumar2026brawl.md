---
id: kumar2026brawl
title: "Brawl Lab: From Imitation to Reinforcement Learning"
authors: [Sagar Chethan Kumar, Rohith Kanathur]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2612.31968
arxiv: 2612.31968
doi:
pdf_sha256: a652f1c8bc3d9c2c98111578a5c52ad5ff3556430f0a692d7adafa93a40ff7ff
tags: [imitation-learning, behavioral-cloning, ppo, kl-penalty, self-play, fighting-game, game-state]
area: game-agents
area2: rl-algorithms
status: read
read: 2026-12-27
---

# Brawl Lab: From Imitation to Reinforcement Learning

<!-- Read from arXiv v1 (2026-12-19), all 16 PDF pages including appendices A-E. -->

## TL;DR

A transformer reading Brawlhalla's game state copies its strongest built-in bot (91% next-button
accuracy, 2 of 300 wins vs the three hardest). PPO from the copy wins 290 with a KL pull, 279 without;
from scratch (no pull) 0 after the same games, with 14.3M actions against 48.0M.

## Problem

How far does copying a scripted expert get an agent in a platform fighting game, and what does it
gain from its own games? The concern is that a cloned policy's own mistakes take it to states the
expert rarely showed (Sec. 1, p. 1, Sec. 2, p. 3).

## Method

### Setup

- Observation per 16 ms tick is the game state, not the screen: position, velocity, damage, lives,
  weapon and recent buttons of both fighters, items on stage, stage layout, attacks in progress,
  dodge cooldowns, next weapon spawn and time left (Sec. 3, p. 3).
- Action: one of 2^10 = 1,024 combinations of the game's ten buttons, about 60 decisions per second
  of game time, sampled from the policy's probabilities (Sec. 3, pp. 3-4).
- Data: 36,007 games of the bot Chosen against the bots Weak through Chosen, split 32,417 train,
  1,834 validation, 1,756 test; only Chosen's buttons are targets (Sec. 3, p. 3).
- Offline environment that waits for each decision (Sec. 1, p. 2, Sec. 6, p. 8).

### Architecture and sizes

- Entity encoder (each fighter, object and the global state to a vector, two self-attention layers),
  then the two fighter vectors and global vector concatenated and projected; causal transformer of
  8 layers, 8 heads, width 256, rotary positions, over the last 32 ticks (about 0.5 s) (Sec. 4, p. 4,
  Table 4, p. 16).
- Four linear heads predict the next four button combinations; only the first is used in play.
  10.5M parameters; median per-game median CPU decision time 8.4 ms (Sec. 4, p. 4).
- Value head for PPO: one hidden layer of 256 units on the transformer feature (Table 4, p. 16).

### Objective

- Imitation: cross-entropy over the four heads with weights 0.4, 0.2, 0.2, 0.2 (Eq. 2, p. 4).
- Reward: 0.01 × (damage dealt − taken) + (lives taken − lost) − 1 for a life lost with under 50
  damage (Eq. 3, p. 4). GAE with γ = 0.995, λ = 0.95 (Sec. 4, p. 4).
- PPO: clipped objective (ε = 0.2) plus β = 0.02 × KL(π_θ ‖ π0), π0 the fixed imitation policy;
  advantages standardised per iteration; an iteration stops when the minibatch estimate of
  KL(π_old ‖ π_θ) exceeds 0.01 (Eq. 5-6, p. 5).

### Training and compute

- Imitation: AdamW, lr 3e-4 after 100 warm-up steps, weight decay 0.1, 128 sequences of 256 ticks,
  54,573 updates, 3 h 55 min on one H100, 1.35 billion target decisions with repeats (Table 4, p. 16).
- PPO starts from the imitation weights: 512 iterations of 8 games (Medium, Hard, Extreme, Chosen,
  both slots); 4,096 games, 49.0M actions, 23,531 updates. AdamW lr 1e-5, no weight decay, gradient
  clip 1, at most 2 passes and 64 updates per iteration, minibatches of 32 windows of 128 actions.
  Value head fitted 64 steps of 512 samples per iteration at lr 3e-4 (Sec. 4, p. 5, Table 4, p. 16).
- The first 2,048 PPO games took about 29 hours on eight CPU game instances, with a GPU update after
  each iteration (Table 4, p. 16).
- Self-play: 4 rounds of 32 iterations (1,024 games), same settings and π0, each round against a
  frozen copy from the round's start (Sec. 4, p. 5).
- Evaluation: 700 fixed test games (50 setups × 7 opponents × 2 fighter slots), 70 development
  games; a setup fixes stage, characters, opponent and seed; a win is 1 match point, a draw 0.5
  (Sec. 3, pp. 3-4).

### Design choices

- Entity attention instead of pooling (C4); 32 ticks of history instead of 64 (C4); width 256
  instead of 512 for decision time, with similar play (C3); four hours of imitation, unweighted (C3).
- Start PPO from the clone (C9) and pull towards it with a KL term (C8); PPO lr 30 times below
  imitation's (Table 4, p. 16), not ablated.
- A penalty for low-damage deaths, which are usually falls (Sec. 4, p. 5), not ablated.

## Assumptions

- A1: The policy reads the exact game state, including both fighters' recent buttons, not screen
  pixels (Sec. 3, p. 3).
- A2: The environment waits for each decision, so there is no action delay (Sec. 6, p. 8).
- A3: The demonstrations come from one scripted expert, the built-in bot Chosen, with its state and
  buttons at every tick (Sec. 3, p. 3).
- A4: Opponents are the game's built-in bots or frozen copies of the policy, never humans
  (Sec. 3, p. 3, Sec. 4, p. 5).
- A5: Reward is shaped from damage, lives taken and lost and a low-damage death penalty, read from
  the game (Eq. 3, p. 4).
- A6: PPO's opponents (Medium to Chosen) are among the test opponents (Sec. 3, p. 3, Sec. 4, p. 5).

## Claims

- C1: On 57,128 ticks of 128 validation games, the four-hour clone's most probable action matches
  Chosen's on 91%, against 85.8% for repeating the previous buttons; on the 8,105 ticks where Chosen
  changes buttons (14.2% of ticks, 81.9% of errors) it gets the new combination 48.3% of the time
  [A1, A3] (Sec. 5.1, p. 6).
- C2: On the 700 test games the clone wins 361, draws 14, loses 325, scoring 100, 96.5 and 74 of 100
  points against Weak, Easy and Medium and 1, 1.5 and 0 against Hard, Extreme and Chosen: 2 wins of
  300 against the three hardest [A1, A2, A3, A4] (Sec. 5.1, p. 5, Table 3, p. 11).
- C3: Training the clone 6 or 8 hours instead of 4 lowers validation loss slightly without better
  play, and success-weighted examples or width 512 do not fix it either (on the pooled 64-tick
  network widths 256 and 512 win 174 and 173 of 350 games, with median CPU decision times of 6.3 and
  17.9 ms); all nine imitation variants
  lose all 30 development games against the three hardest bots [A1, A2, A3, A4]
  (Sec. 5.1, p. 6, Fig. 4, p. 10).
- C4: On the 70 development games, entity attention instead of pooling raises points from 36.5 to
  38.5 and net damage per game by 41 (95% CI 12 to 70) at about the same parameter count; 32 instead
  of 64 ticks of history makes little difference (36 to 36.5 points) [A1, A2, A3, A4] (Sec. 5.1, p. 6).
- C5: Hiding loose weapons from the clone lowers its development score from 38.5 to 34 points
  (change −4.5, 95% CI −7.5 to −1); hiding the opponent's buttons gives 36.5 [A1, A2, A3, A4]
  (Sec. 5.1, p. 6).
- C6: In 524 test games the clone spends 10.5% of active time in states rare for Chosen (its least
  visited 5% plus never seen), against 5.3% in matched Chosen games, and loses a life within 2 s of
  11.4% of rare-state observations against 1.9% of others; Chosen shows the same pattern, 3.3%
  against 0.7% [A1, A2, A3, A4] (Sec. 5.1, p. 6, Fig. 6, p. 11).
- C7: A small DAgger pilot (Chosen labels the learner's states in 160 games, 500 updates) raises
  agreement with Chosen from 60.0% to 62.2% but not play: 1 win of 90 against the three hardest bots,
  6 for the control trained on expert games alone [A1, A2, A3, A4] (Sec. 5.1, p. 6).
- C8: Removing the KL pull to the clone (β = 0), PPO from the clone wins 666 of 700 and 279 of 300
  against the three hardest after 4,096 games, against 677 and 290 with it; one run each
  [A1, A2, A3, A4, A5, A6] (Sec. 5.2, p. 6, Sec. 6, p. 8).
- C9: PPO from random weights, without the KL pull, wins 12 of 700 and none of 300 against the three
  hardest after 4,096 games; the run like it from the clone (C8, also without the pull) wins 279 of
  300. The games match but the actions do not: 14.3M from scratch against 48.0M, as its games were
  shorter. After 8,192 games (37.7M actions) it wins 15 of 700 and 1 of 300; one run each
  [A1, A2, A4, A5, A6] (Sec. 5.2, p. 6, Sec. 6, p. 8).
- C10: After 4,096 PPO games (with the KL pull) the policy wins 677 of 700 test games (11 draws, 12
  losses) and 290 of 300 against the three hardest, 96 of 100 against Chosen itself, the bot it
  copied; Chosen scores 70, 68 and 50 points against Hard, Extreme and Chosen
  [A1, A2, A3, A4, A5, A6] (Sec. 5.2, p. 6, Table 3, p. 11).
- C11: PPO's gain shows in damage before wins: after 128 games net damage per development game is up
  44 (95% CI 14 to 75) and points by 2 (CI 0 to 5); wins against the three hardest are 27, 28 and 27
  of 30 at 2,048, 3,072 and 4,096 games [A1, A2, A3, A4, A5, A6] (Sec. 5.2, pp. 6-7, Fig. 3, p. 7).
- C12: The second 2,048 PPO games add 14.5 test match points (95% CI 2.5 to 26.5), 10 of them against
  Chosen; on 100 new games against Chosen they cut damage taken by 83 and end games 40 s sooner, with
  wins 89 against 84 (score change +4, CI −6 to 14) [A1, A2, A3, A4, A5, A6] (Sec. 5.2, p. 7).
- C13: On the 524 games of C6, PPO lowers rare-state time from 10.5% to 7.1% and the share of rare
  observations followed by a lost life from 11.4% to 6.1%; against the three hardest bots rare-state
  time falls from 13.0% to 6.5% [A1, A2, A3, A4, A5, A6] (Sec. 5.2, p. 6, Abstract, p. 1).
- C14: Each self-play checkpoint reported beats an earlier one over 100 games: 66 wins (256 games vs
  PPO 4,096) and 61 (512 vs 256), each against the policy it trained against, and 72 with 3 draws
  (1,024 vs 512; its last round trained against 768, not 512) [A1, A2, A3, A4, A5]
  (Sec. 4, p. 5, Sec. 5.3, p. 7, Table 1, p. 5).
- C15: Self-play shows no clear gain in points against common opponents: from 512 to 1,024 games the
  test score goes 684 to 681 (95% CI of change −12.5 to 6.5) and points against PPO 4,096 82 to 83.5
  (CI −8 to 11). Net damage moves both ways: against PPO 4,096 it rises 163 to 231 (+68, CI 33 to
  103), against the bots it falls 356 to 343 (CI −24 to −2) [A1, A2, A3, A4, A5, A6]
  (Sec. 5.3, p. 7, Table 2, p. 7).
- C16: PPO narrows play: the four attack types it uses most are 85% of its attacks, against 54% for
  the clone and 42% for Chosen on the same four; on development games it picks up a weapon on 58% of
  visits against 44% for the clone [A1, A2, A3, A4, A5, A6] (Sec. 5.4, p. 8, Fig. 14, p. 15, Fig. 15, p. 15).
- C17: From PPO 2,048 to 4,096, lives lost at under 50 damage rise from 63 to 103 over the test games,
  26 of the 40 extra against Dummy, Weak and Easy (not trained on), while total lives lost fall from
  399 to 342 [A1, A2, A3, A4, A5, A6] (Sec. 5.4, p. 8, Sec. 6, p. 8).

## Implementation notes

- The value loss does not train the transformer trunk, as written: the policy objective has no value
  term, and the algorithm fits V_φ and updates θ on that objective in separate steps
  (source: Eq. 5, p. 5, Alg. 1, p. 16).
- The other three action heads are used only as extra targets during imitation (source: Sec. 4, p. 4).
- How the value head is initialised when PPO starts is not stated (source: assumption).
- PPO had used 27,441,168 actions by 2,048 games and 48,998,746 by 4,096 (source: Table 4, p. 16).
- The GPU used for PPO updates and the total PPO and self-play wall-clock are not stated; only the
  first 2,048 games' 29 hours (source: Table 4, p. 16).
- The demonstrations' hours and distinct ticks are not stated, only games and target decisions with
  repeats (source: Table 4, p. 16).
- Code and results are public at github.com/Sagar-CK/brawlab; not read for this note
  (source: footnote 1, p. 1).

## Limitations / open questions

- One training run per condition; the intervals cover variation across matchups only (Sec. 3, p. 4,
  Sec. 6, p. 8). No intervals are given for the β = 0 and from-scratch runs.
- The offline game gives the state and waits; the authors expect worse play live from the screen with
  delay (Sec. 6, p. 8). Screen pixels were not tried.
- Dummy, never trained on (nor in the demonstrations' opponents), gets all 11 of PPO 4,096's draws;
  the authors think the policy "likely" specialised to its training opponents (Sec. 6, p. 8).
- Each self-play round trains against one frozen opponent (Sec. 6, p. 8).
- Reader's note: rare-state time against Weak and Easy rises under PPO in the figure, though it
  falls overall (Fig. 6a, p. 11).
- Reader's note: apart from the variant with loose weapons hidden, which picks up fewest, the three
  pooled imitation variants pick up weapons far less often than the entity-attention ones in the
  figure; the text doesn't discuss it (Fig. 4c, p. 10).
- Open question: the β = 0 pair separates the warm start from the KL pull at matched games, but not
  at matched actions, and no run trains from scratch with a pull; β and PPO's learning rate are not
  varied.
- Reader's comparison, not the paper's: fewer actions alone don't explain the from-scratch gap, since
  the main run (with the pull) had 27.4M actions at 2,048 games and already scored 275.5 of 300 points
  against the three hardest, more actions than scratch's 14.3M but fewer than its 37.7M at 8,192
  games (Table 3, p. 11, Table 4, p. 16, Sec. 6, p. 8).

## Related

- uses [[ross2011reduction]]: its DAgger is run as a small pilot, with the bot labelling the learner's states (C7).
- related [[li2026teams]]: cloning then PPO on a game, there from a human replay corpus on Pokémon doubles.
- related [[tuyls2024scaling]]: clones bot experts in other games and finds return scales with compute; here longer and wider cloning did not improve play.
- related [[baker2022video]]: also RL from a cloned policy with a KL term towards it; VPT clones from pixels on Minecraft.
- related [[schmitt2018kickstarting]]: a KL-style pull towards a teacher during RL; here the teacher is the clone and the weight is fixed.
- related [[wolczyk2024forgetting]]: compares ways of keeping a pre-trained policy's skills during PPO-style fine-tuning, cloning loss included.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
