---
id: pathak2017curiosity
title: Curiosity-driven Exploration by Self-supervised Prediction
authors: [Deepak Pathak, Pulkit Agrawal, Alexei A. Efros, Trevor Darrell]
year: 2017
venue: ICML 2017
url: https://arxiv.org/abs/1705.05363
arxiv: 1705.05363
doi:
pdf_sha256: b4aecfcc48bc98c95cc17aedcc46af05aa4ad455b3fdd4cc17dff81f9d54dff5
tags: [intrinsic-motivation, curiosity, icm, reward-free, noisy-tv]
area: exploration
area2:
status: read
read: 2026-12-21
---

# Curiosity-driven Exploration by Self-supervised Prediction

## TL;DR

ICM: reward = error of a forward model predicting the next state's features, learned only by inverse
dynamics so uncontrollable scenery is ignored. With A3C it solves sparse-reward VizDoom; with no
reward it explores VizDoom rooms and crosses just over 30% of Mario Level-1; transfer is partial.

## Problem

Extrinsic rewards are sparse or absent in many tasks, and random exploration rarely reaches a goal
(Sec. 1, p. 1). Prediction error in pixel space is hard to learn and rewards unpredictable but
irrelevant things such as leaves in a breeze or a screen of white noise (Sec. 1, pp. 1-2; Sec. 2.1,
p. 3). Counts and novelty bonuses suffer from the same trap (Sec. 2.1, p. 3).

## Method

### Setup

- Policy π maximises r_t = r^i_t + r^e_t, with the extrinsic part "mostly (if not always) zero"
  (Sec. 2, p. 2). Three settings: sparse extrinsic reward, no reward, transfer to new scenarios
  (Sec. 1, p. 2).
- VizDoom "DoomMyWayHome-v0": 9 rooms, 4 discrete actions, +1 on reaching the vest, episode ≤ 2100
  steps; "dense", "sparse", "very sparse" settings differ in how far the spawn room is from the goal
  (17 random spawn points; Room-13 about 270 steps; Room-17 about 350 steps) (Sec. 3, p. 4;
  Sec. 4.1, p. 6). Super Mario Bros., 14 reparametrised actions, no reward from the game (Sec. 3, p. 5).

### Architecture and sizes

- Inputs: grayscale 42x42, current frame plus 3 previous; action repeat 4 (VizDoom) and 6 (Mario)
  in training, none at inference (Sec. 3, p. 5).
- A3C: four conv layers (32 filters, 3x3, stride 2, ELU), LSTM with 256 units, two FC heads
  (Sec. 3, p. 5).
- ICM: features φ from four such conv layers (288-d); inverse model: concatenated φ(s_t), φ(s_{t+1})
  through a 256-unit FC and a 4-way output; forward model: [φ(s_t), a_t] through FC layers of 256 and 288
  units (Sec. 3, p. 5; Fig. 2, p. 3).

### Objective

- Inverse model â_t = g(s_t, s_{t+1}; θ_I) with loss L_I (Eq. 2-3); forward model
  φ̂(s_{t+1}) = f(φ(s_t), a_t; θ_F) with L_F = ½‖φ̂(s_{t+1}) − φ(s_{t+1})‖² (Eq. 4-5);
  intrinsic reward r^i_t = η/2 ‖φ̂(s_{t+1}) − φ(s_{t+1})‖² (Eq. 6, p. 4).
- Joint objective min [ −λ E[Σ r_t] + (1−β) L_I + β L_F ] (Eq. 7, p. 4), β = 0.2, λ = 0.1 (Sec. 3,
  p. 5).

### Training and compute

- 20 asynchronous A3C workers, Adam, learning rate 1e-3 (Sec. 3, p. 5). VizDoom curves run to about
  9-20M steps, three runs each (Fig. 5, p. 6; Fig. 6, p. 7). Mario fine-tuning 1.5M iterations
  against 1.5M-5M from scratch (Table 1, p. 9). η isn't stated in the text read.

### Design choices

- Features learned by inverse dynamics rather than pixels or an autoencoder, so that things the agent
  can't affect are not encoded (C1, C2; Sec. 2.2, pp. 3-4).
- Baselines: A3C with ε-greedy, ICM-pixels (forward model in pixel space, no inverse model) and
  VIME with TRPO (Sec. 3, pp. 5-6).

## Assumptions

- A1: Environments are visual, 3-D or side-scrolling games from pixels with discrete actions
  (4 in VizDoom, 14 in Mario) (Sec. 3, pp. 4-5).
- A2: The agent's actions have visible effects that the inverse model can recover; features
  encode (1) controllable things and (2) things that affect the agent, and exclude (3) things that
  affect neither it nor the agent (Sec. 2.1, p. 3).
- A3: Dynamics are not stochastic in a way the agent controls: the paper's noise tests add
  uncontrollable noise, not noise the agent can trigger, and the paper warns that a noisy TV
  breaks novelty-seeking schemes (reader's inference, Sec. 1, p. 2, Sec. 4.1, p. 6).
- A4: Pre-training and test scenarios share global appearance for zero-shot transfer: Mario 1-1 to
  1-3 (day world) works as is, 1-2 (different look) does not (Sec. 4.3, pp. 8-9).
- A5: Three runs per setting, no seed tuning; mean ± standard error (Fig. 5, p. 6).
- A6: The task has a fixed goal location in VizDoom and rewards reached with terminal reward only
  (Sec. 3, p. 4).
- A7: How the no-reward runs handle episode termination (death in Mario) is not stated, so the learned
  dodging may owe something to the termination signal, which Burda et al. 2019 (burda2019largescale, not on main yet) says leaks
  information about the reward (reader's inference, Sec. 4.2, p. 8).

## Claims

- C1: VizDoom navigation, mean extrinsic reward per episode: with a "sparse" goal the baseline A3C
  never solves it while ICM+A3C and ICM-pixels+A3C both reach about 1.0; with the "very sparse"
  goal A3C and ICM-pixels never succeed while ICM achieves a perfect score in 66% of random runs (three runs, so presumably 2 of 3, the reader's inference)
  [A1, A5, A6] (Sec. 4.1, p. 6, Fig. 5, p. 6).
- C2: With 40% of the observation replaced by white noise (an uncontrollable distractor), ICM
  still reaches a perfect score in the "sparse" setting while ICM-pixels, which had succeeded
  without noise, suffers significantly [A1, A2, A5] (Sec. 4.1, pp. 6-7, Fig. 6, p. 7).
- C3: On the "sparse" VizDoom setting, ICM+A3C converges to 100% (median 100%) of runs against
  26.0% (0.0%) for TRPO, 0.0% (0.0%) for A3C and 46.1% (27.1%) for VIME+TRPO; the TRPO numbers
  follow Fu et al. 2017's setup and hyperparameters, not the same setup as A3C [A1, A5, A6]
  (Sec. 4.1, p. 7).
- C4: With no extrinsic reward, the VizDoom agent explores many rooms and far rooms in 2100 steps,
  against a random-exploration agent that gets stuck against walls (Fig. 7 shows 5 episodes) [A1, A2, A7]
  (Sec. 4.2, pp. 7-8, Fig. 7, p. 8).
- C5: With no extrinsic reward, the Mario agent learns to cross more than 30% of Level-1, to kill or
  dodge enemies without being rewarded for it; the authors attribute this to dying leaving it seeing
  little of the game, and say a pit at 38% of the level needing a specific 15-20 key-press sequence
  blocks further progress [A1, A2, A7] (Sec. 4.2, p. 8, Sec. 6, p. 9).
- C6: Mario transfer, mean distance (Table 1): the Level-1 policy run as is, reaches 319.3 ± 9.7 on
  Level-3 but 31.9 ± 4.2 on Level-2; fine-tuning with curiosity only on Level-2 for 1.5M
  iterations gives 466 ± 37.9, above 399.7 ± 22.5 from scratch at 1.5M and 455.5 ± 33.4 from scratch at
  3.5M (the 466 against 455.5 is within one standard error); fine-tuning on Level-3 gives 97.5 ± 17.4,
  below running as is [A1, A4, A5] (Sec. 4.3, pp. 8-9, Table 1, p. 9).
- C7: Pre-training with curiosity only on a VizDoom map, then fine-tuning with the extrinsic reward
  on the "very sparse" test map with new textures, learns faster and higher than ICM trained from
  scratch there; ICM-pixels fails completely in both [A1, A4, A5] (Sec. 4.3, p. 9, Fig. 8, p. 9).
- C8: Sanity check: replacing the curiosity network with uniform, Gaussian or Laplacian random
  reward sources in the "sparse" setting never reached the goal [A1, A6] (Sec. 4.1, p. 7).

## Implementation notes

- The reward and the loss weights are in Eq. 6-7 and Sec. 3 (β = 0.2, λ = 0.1); the scale η is
  not given in the text (source: Eq. 6, p. 4; Sec. 3, p. 5).
- TRPO and VIME numbers were taken from concurrent work with its own hyperparameters, so C3's
  comparison isn't like for like (source: Sec. 4.1, p. 7).
- Code and videos are on the project page (source: Sec. 1, p. 1).

## Limitations / open questions

- The agent can't cross a pit needing a long exact key sequence; with no reward it gets no signal
  beyond it (Sec. 6, p. 9).
- Fine-tuning a Level-1 policy to Level-3 got worse than running it as is: the paper's explanation is
  a "curiosity blockade", with almost no intrinsic reward the policy slowly degenerates
  ("boredom") (Sec. 4.3, p. 9).
- The approach doesn't extend to settings where interactions are rare; the authors suggest saving
  such events in a replay memory as future work (Sec. 6, p. 9).
- Only uncontrollable noise was tested, not a noisy source the agent controls (that is what
  Burda et al. 2019 (burda2019largescale, not on main yet) later tested): reader's note.
- Open question: Table 1's ">200 distance" column is higher for scratch (88.2%) than for the
  fine-tuned policy (64.2%) on Level-2 while the mean is lower; the paper reads the means.

## Related

- related Burda et al. 2019 (burda2019largescale, not on main yet): a large-scale study of this method's prediction-error bonus on 54
  environments with no reward and no done signal, which finds random features competitive with IDF
  and a controllable noisy TV that stalls it.
- related [[burda2019exploration]]: RND, a later bonus using a fixed random target rather than a learned
  forward model.
- related [[savinov2019episodic]]: re-implements ICM on VizDoom MyWayHome (matches the published results) and
  compares it with an episodic reachability bonus, including randomized-TV settings
  ([[savinov2019episodic#C1]], [[savinov2019episodic#C7]]).
- related [[badia2020never]]: uses an inverse-dynamics (action-prediction) embedding as the basis of its
  novelty in NGU ([[badia2020never#C1]]).
- related (our setting, untested): ICM needs only pixels, actions and a few million steps in the
  paper's environments, and its tests use games where reaching new states is what is rewarded; in a
  shmup the screen is full of bullets and scrolling backgrounds that the agent's actions only
  partly cause, so whether the inverse-dynamics features filter these out is untested (reader's
  question).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
