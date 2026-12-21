---
id: burda2019largescale
title: Large-Scale Study of Curiosity-Driven Learning
authors: [Yuri Burda, Harri Edwards, Deepak Pathak, Amos Storkey, Trevor Darrell, Alexei A. Efros]
year: 2019
venue: ICLR 2019 poster
url: https://arxiv.org/abs/1808.04355
arxiv: 1808.04355
doi:
pdf_sha256: 281286c46691742b94e901aa0ff1eada4a16738854191c051ed12849b18d8005
tags: [intrinsic-motivation, curiosity, reward-free, atari, noisy-tv]
area: exploration
area2:
status: read
read: 2026-12-21
---

# Large-Scale Study of Curiosity-Driven Learning

<!-- Read: arXiv v1 (13 Aug 2018, "Preprint. Work in progress"). Venue from OpenReview's API
(ICLR (Poster) 2019, title match); the ICLR camera-ready was not read. -->

## TL;DR

Curiosity-only PPO agents (forward-dynamics error bonus, no extrinsic reward or done signal) in 54
environments, 48 of them Atari: they beat a random agent in about 70% of the games (the only baseline
plotted), random features rival learned ones, and a noisy TV stalls learning.

## Problem

Dense extrinsic rewards need hand design per environment, which doesn't scale. Curiosity had been
used mainly to supplement an extrinsic reward, and there was no systematic study of learning with
the intrinsic reward only (Sec. 1, p. 1). The paper also asks which feature space the dynamics
model should predict in (Sec. 2.1, p. 3).

## Method

### Setup

- An agent sees x_t, takes a_t, reaches x_{t+1}. The reward is the surprisal of the next
  embedding under a learned forward model, r_t = -log p(φ(x_{t+1}) | x_t, a_t), implemented as the
  squared error ‖f(x_t, a_t) − φ(x_{t+1})‖² (Sec. 2, p. 3).
- In the curiosity-only runs there is no extrinsic reward and no "done" signal: death is a
  transition, the return is never truncated at episode end, and extrinsic score is logged for
  evaluation only (Sec. 2.3, pp. 4-5, Sec. 3.1, p. 6). The mixed extrinsic-plus-curiosity Atari runs
  do use the end-of-episode signal (App. B.1, p. 13).
- Environments (Sec. 3.1, p. 5; Fig. 1, p. 2): 48 Atari games, Super Mario Bros., 2 Roboschool
  scenarios (Ant, Juggling), two-player Pong, 2 Unity mazes (with and without a TV controlled by the
  agent). That is 48+1+2+1+2 = 54.

### Architecture and sizes

- Policy and embedding network share the standard Atari conv architecture; the embedding is the
  512-d layer with no nonlinearity; forward and inverse-dynamics nets are heads with extra
  512-d FC layers. Input: 84x84 greyscale, stack of the last 4 frames, frameskip 4 for Mario and
  Atari (App. A, p. 13).
- Feature spaces φ compared (Sec. 2.1, pp. 3-4): pixels (φ(x)=x), random features (RF; a fixed
  randomly initialised conv net), VAE mean, inverse-dynamics features (IDF; features trained to
  predict a_t from x_t, x_{t+1}).

### Objective

- Intrinsic reward = the forward-model error above, maximised by PPO; the forward model and (for
  VAE and IDF) the features are trained online by their own losses (Sec. 2, 2.1, pp. 3-4).
- With extrinsic reward (sparse-reward tests only): extrinsic coefficient 1.0 plus intrinsic 0.01,
  untuned (Sec. 3.3, p. 9; Table 2, p. 14).

### Training and compute

- PPO; 128 parallel environments by default, 32 for Unity and Roboschool, 2048 for the large-batch Mario
  run; rollouts of 128 steps (512 for Unity); learning rate 1e-4; 3, 6 or 8 optimisation epochs per
  rollout by experiment (App. A, p. 13). Curves are means of 3 seeds, plotted to 400M frames
  (Fig. 2, p. 5), 200M frames for the 48-game Fig. 8 (p. 14).
- Stabilisers: reward divided by a running std of the discounted return sum, advantage
  normalisation, observation normalisation from 10 000 random steps, batch-norm in the embedding
  network (Sec. 2.2, p. 4; App. A, p. 13 names batch-norm only for the Unity and Mario
  generalisation runs).

### Design choices

- Features: pixels are bad everywhere, VAE is unstable, RF and IDF are the two kept (C4).
- Removing the "done" signal so that the agent can't gain from the death signal itself (C2, C12).
- More parallel actors stabilise training (Sec. 2.2, p. 4); the large-batch Mario run (C6).

## Assumptions

- A1: In the curiosity-only runs there is no extrinsic reward and no end-of-episode signal; the return
  is bootstrapped across deaths and episode resets; extrinsic score is measured only for evaluation
  (Sec. 2.3, pp. 4-5, Sec. 3.1, p. 6).
- A2: The policy and the feature network see raw pixels (greyscale, 84x84, 4-frame stack), not game
  state (App. A, p. 13).
- A3: Training uses PPO with many parallel environments (128 by default, 32 for Unity and
  Roboschool, up to 2048 for one Mario run) and up to hundreds of millions of frames
  (Sec. 2.2, p. 4, App. A, p. 13, Fig. 2, p. 5).
- A4: The games' extrinsic reward is positively correlated with exploring new states; the paper
  offers game designers' curriculum design as a possible explanation, not a tested one
  (Sec. 3.1, p. 6).
- A5: The environment's randomness is small or learnable: the paper says the stochasticity limit
  did not show in the games (its Sec. 5 claim) and demonstrates it only with an added TV
  (Sec. 5, p. 10).
- A6: Results are the mean of 3 seeds per setting (Sec. 3, p. 5, Table 2, p. 14).
- A7: The mixed extrinsic-plus-curiosity Atari runs use the end-of-episode signal; the Unity maze
  runs may too, which the paper doesn't state (reader's inference, App. B.1, p. 13).

## Claims

- C1: Agents trained with curiosity only, on pixels, with no extrinsic reward or end-of-episode
  signal, were run in 54 environments (48 Atari, Mario, 2 Roboschool, two-player Pong, 2 Unity)
  [A1, A2, A3] (Sec. 3.1, p. 5, Fig. 1, p. 2).
- C2: In most Atari curves the extrinsic score still rises during curiosity-only training; the
  paper's explanation for Breakout is that the agent avoids the reset of the bricks, and it removes
  the "done" signal because a +1-per-step alive reward alone already gives high scores in some games
  [A1, A4] (Sec. 2.3, pp. 4-5, Sec. 3.1, p. 6, Fig. 2, p. 5, Fig. 8, p. 14).
- C3: Against a random agent, IDF-curious agents collect more game reward in 75% of the Atari
  games and RF in 70% (text), with IDF better than RF in 55%; the caption of Fig. 8 gives 71% (IDF)
  and 67% (RF) for the 48 games, "for the majority of the training process", not at its end; the
  random agent is the only baseline plotted [A1, A2, A3, A6] (Sec. 3.1, p. 6, Fig. 8, p. 14).
- C4: Feature spaces: curiosity on raw pixels does badly in all environments tried, VAE features are
  at best comparable to RF and IDF (the caption's wording) and somewhat unstable, and random features
  are a strong baseline that the paper expects to work where visual observations are simple, as in
  Atari [A1, A2, A6] (Sec. 3.1, p. 6, Fig. 2, p. 5).
- C5: Curiosity-only agents do worse than a random agent in some games (Atlantis and IceHockey are
  named) when the extrinsic reward correlates little with exploration or the agent explores
  inefficiently [A1, A4] (Sec. 3.1, p. 6, Fig. 8, p. 14).
- C6: On Mario, with RF features, raising the number of parallel environments from 128 to 2048 (the
  legend of Fig. 3a says 1024) improved curiosity-only exploration: the agent discovered 11 levels,
  including secret rooms and bosses, and reached better scores in fewer gradient updates; the
  authors say this is not a claim about sample efficiency, since the x-axis counts gradient updates
  and the larger batch used far more frames [A1, A3] (Sec. 3.1, pp. 6-7, Fig. 3a, p. 7, Fig. 9, p. 15).
- C7: Without extrinsic reward, agents trained from pixel observations learn juggling in Roboschool
  (ball bounces rise), walking-like gaits for Ant (shown in video only, not measured), and long
  rallies when both paddles in two-player Pong are curious; rallies grew long enough to crash the
  emulator (episode length as a proxy) [A1, A2] (Sec. 3.1, p. 7, Fig. 3b, Fig. 3c).
- C8: Mario transfer, curiosity-only in both stages: pre-training on level 1-1 helps 1-2 (same day
  look) for both IDF and RF; for 1-3 (day to night) transfer is weaker and only IDF features transfer,
  RF do not, which the paper reads as suggestive that learned features generalise better, to be
  confirmed on more environments [A1, A2, A6] (Sec. 3.2, p. 8, Fig. 4, p. 8).
- C9: In a 9-room Unity maze with a terminal +1 reward, extrinsic-only PPO never found the goal in
  any trial (curve at zero); the text says extrinsic plus curiosity (RF or IDF) typically converges
  to reaching it every time, while in Fig. 5 the RF mean levels off near 0.8 and IDF reaches about
  0.95 by the end of the plot (about 8M frames) [A2, A6, A7] (Sec. 3.3, pp. 8-9, Fig. 5, p. 8).
- C10: A noisy TV that the agent can switch (added to that maze) slows learning drastically: in
  Fig. 6 both TV runs stay near zero to the end of the plot (RF about 0, IDF about 0.05); the text
  adds that with long enough runs the agents sometimes converge to the extrinsic reward, which no
  curve shows [A2, A6] (Sec. 5, p. 10, Fig. 6, p. 10).
- C11: Adding curiosity (0.01) to extrinsic reward (1.0), with the end-of-episode signal, on 5
  sparse-reward Atari games for 100M frames, 3 seeds: by the means in Table 2 it is higher in 3
  (Gravitar 999.3 ± 220.7 to 1165.1 ± 53.6, Venture 0 ± 0 to 416 ± 416, Montezuma's Revenge
  1783 ± 691.7 to 2504.6 ± 4.6) and lower in 2 (Freeway 33.3 ± 0.6 to 32.8 ± 0.3, PrivateEye
  5020.3 ± 395 to 3036.5 ± 952.1); the paper says 4 of 5 improved, and also "We don't observe a large
  difference between the settings", likely for lack of tuning [A2, A3, A6, A7] (Sec. 3.3, p. 9,
  Table 2, p. 14, App. B.1, p. 13).
- C12: Although the death signal is removed, in practice the agent avoids dying in the games, since
  dying sends it back to the start of the game, an area it has already seen many times and predicts
  well; the paper says earlier reward-free results neglected this leak [A1, A4] (Sec. 2.3, p. 5).
- C13: On Pong the curiosity-only agents' episode length keeps growing while the returns plateau,
  which the paper says shows the agent maximises ball bounces rather than the reward [A1, A2]
  (App. B.1, p. 13, Fig. 7, p. 13).
- C14: The paper says curiosity-only agents with no extrinsic reward or end-of-episode signal reach
  scores "comparable in some cases to learning with the extrinsic reward"; no extrinsic-only or human
  score is plotted beside the curiosity-only curves [A1, A4] (Sec. 3.1, p. 6, Fig. 8, p. 14).

## Implementation notes

- 128-step rollouts, lr 1e-4 and the epoch counts per experiment are in App. A (source: App. A,
  p. 13); architectures beyond the 512-d layer are in the authors' code, not the paper (source:
  App. A, p. 13).
- Whether Atari used sticky actions or other stochasticity is not stated (source: assumption; not
  in App. A, p. 13).
- Random features need the observation normalisation from 10 000 random steps; batch-norm keeps the
  intrinsic reward scale comparable (source: Sec. 2.2, p. 4; App. A, p. 13 names it for Unity and the
  Mario generalisation runs).
- Roboschool actions were discretised; for Juggling to 5 bins per dimension, 25 actions (source:
  Sec. 3.1, p. 7).

## Limitations / open questions

- Prediction-error curiosity rewards stochastic transitions (entropy of the transition): the paper
  shows it only by an artificial TV and says it did not observe it in the games (Sec. 5, p. 10);
  [[burda2019exploration#C9]] reports a forward-dynamics agent oscillating between two Montezuma's
  Revenge rooms under sticky actions, a noisy-TV failure in a real game.
- Score is only a proxy for exploration: the extrinsic return in Ant is not a good measure and
  success in Pong is read from episode length (Sec. 3.1, pp. 6-7).
- Paper inconsistencies: the 75%/70% (p. 6) against 71%/67% (p. 14 caption) of Atari games beating
  random; "4 of 5" sparse games improved (p. 9) against 3 by the means of Table 2 (p. 14); batch
  2048 (p. 7 text) against 1024 in the legends of Fig. 3a and Fig. 9; the Fig. 2 caption says VAE
  is the same or worse than RF and IDF, but its curves (read off) show VAE well ahead on BeamRider and
  highest on SpaceInvaders (p. 5).
- Shooters, read off the Fig. 8 curves (p. 14), not stated in the text: both IDF and RF end below the
  random agent on DemonAttack, ChopperCommand, Gravitar and WizardOfWor (TimePilot at or just below
  it) and above it on SpaceInvaders, BeamRider, Riverraid, StarGunner and Zaxxon.
- The Mario level names differ between notes: here 1-2 is a day level and 1-3 a night level (p. 8),
  while [[pathak2017curiosity]] has Level-2 as night and Level-3 as day (p. 8); the Fig. 4 titles say
  "world 2 level 1" and "world 3 level 1".
- Count-based methods were not scaled up; the paper says it didn't get existing implementations
  working at this scale (Sec. 4, p. 9).
- Table 2 uses an untuned mix and the paper says it isn't the study's focus (Table 2, p. 14).
- Open question: curiosity-only score rises because many human-designed games reward novelty (A4);
  the paper doesn't test a game built so that they disagree beyond the Atari failures.

## Related

- uses [[pathak2017curiosity]]: the ICM forward-dynamics bonus and inverse-dynamics features (IDF)
  are the method studied here (Sec. 2.1, pp. 3-4).
- related [[burda2019exploration]]: RND, from the same first author, drops the learned forward model and
  predicts a fixed random network's output on the observation itself; it reports the forward-dynamics
  bonus's noisy-TV behaviour in real Atari games ([[burda2019exploration#C9]]) and intrinsic-reward-only
  runs on Montezuma's Revenge ([[burda2019exploration#C2]], [[burda2019exploration#C13]]).
- related [[campos2021behavior]]: reports reward-free human-normalised medians on Atari-57 (NGU 81.72, RND
  40.86, [[campos2021behavior#C1]]), the scale this paper lacks.
- related [[dean2020hear]]: compares reward-free agents on 12 Atari games with future-prediction
  curiosity as a baseline ([[dean2020hear#C1]]).
- related [[savinov2019episodic]]: re-tests ICM (the IDF variant here) in randomized-TV settings and finds an
  episodic reachability bonus ahead of it ([[savinov2019episodic#C7]]).
- related [[badia2020never]]: in Random Disco Maze an inverse-dynamics embedding explores far more than a
  fixed random projection ([[badia2020never#C1]]), in a setting built to punish random features;
  on Atari here RF is a strong baseline and IDF is better in 55% of games (C3).
- related (our setting, untested): the one-credit shmup also restarts from the beginning on game over, as
  the Atari games here do. The paper finds that the agents avoid dying even with no done signal, because
  the restart is predictable and boring (C12): an implicit death penalty through the reset, not an
  explicit one. It also finds a farming-like failure, Pong bounces instead of score (C13). Whether
  either carries over to a shmup is untested (reader's note).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
