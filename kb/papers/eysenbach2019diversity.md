---
id: eysenbach2019diversity
title: "Diversity is All You Need: Learning Skills without a Reward Function"
authors: [Benjamin Eysenbach, Abhishek Gupta, Julian Ibarz, Sergey Levine]
year: 2019
venue: ICLR 2019 poster
url: https://arxiv.org/abs/1802.06070
arxiv: 1802.06070
doi:
pdf_sha256: af9965836b917def393670da0258d76c31787076c19ad7cbf46a7a7eda510624
tags: [skill-discovery, intrinsic-motivation, mutual-information, reward-free, soft-actor-critic]
area: hierarchical-rl
area2: exploration
status: read
read: 2026-12-21
---

# Diversity is All You Need: Learning Skills without a Reward Function

<!-- Read: arXiv v6 (9 Oct 2018 stamp), 22 pages. Venue from OpenReview's API (ICLR 2019 poster). -->

## TL;DR

DIAYN trains latent-conditioned skills with no task reward, each rewarded for visiting states a
discriminator can tie to it. On state-based control it finds running, hopping, flipping skills; they
speed finetuning and help hierarchical RL (ant navigation only with a hand-chosen feature).

## Problem

Rewards are costly to design, and sparse-reward or long-horizon tasks give no signal until the
agent reaches a goal by chance (Sec. 1, p. 1). Earlier skill-learning work either trains skills
and a meta-controller jointly on one known reward, or (VIC) learns skills without reward but
was shown only on gridworlds (Sec. 2, p. 2). The paper wants task-agnostic skills that scale to
continuous control and serve as a building block for later tasks.

## Method

### Setup

- Unsupervised phase: the agent interacts with the environment with no reward and learns N
  skills, a latent z ~ p(z) that conditions the policy; z is sampled once per episode and held
  fixed (Sec. 3.2, p. 4). A supervised phase may follow (Sec. 3, p. 3).
- Environments: 2D point navigation, InvertedPendulum, MountainCarContinuous, HalfCheetah, Hopper
  and Ant from OpenAI Gym (v1/v0 names), episodes at most 1000 steps (App. C, C.1, p. 14).
  State-based observations; no pixels.

### Architecture and sizes

- Soft actor-critic policy pi(a | s, z); z is concatenated to the state for policy, Q and value
  networks, all with 300 hidden units (instead of SAC's 128), which the authors found necessary
  for many skills (Sec. 3.2, p. 4, App. C, p. 14).
- A discriminator q_phi(z | s) trained with SGD on single states, not trajectories (Alg. 1,
  Fig. 1, p. 3). p(z) is categorical and fixed uniform (Sec. 3.1, p. 4).

### Objective

- F(theta) = I(S;Z) + H[A|S] - I(A;Z|S) = H[Z] - H[Z|S] + H[A|S,Z] (Eq. 1-2, p. 4), lower-bounded
  with the discriminator (Sec. 3.1, p. 4).
- Pseudo-reward r_z(s,a) = log q_phi(z | s) - log p(z) (Eq. 3, p. 4); the entropy term is the SAC
  entropy bonus scaled by alpha = 0.1 (Sec. 3.2, p. 4, App. C, p. 14). The -log p(z) offset keeps
  the reward non-negative, which stops the agent from ending episodes early (App. A, p. 12).

### Training and compute

- Up to 1000 epochs of 1000 episodes, at most 1 million steps in the plotted runs (App. C, p. 14);
  wall-clock is given only as an hours axis (Fig. 5, p. 6, Fig. 7, p. 7). Skill counts: 6 in the
  2D task (Sec. 4.1, p. 5), 20 in the half-cheetah objective plot (Fig. 12, p. 15), 50 in the
  imitation and learned-prior comparisons (App. E.2, G.1, pp. 18, 22).

### Design choices

- Discriminate on states, not actions, since actions the environment ignores are invisible to an
  outside observer (Sec. 3.1, p. 3).
- Maximum-entropy policy so skills spread apart instead of differing by tiny margins (Sec. 3.1,
  p. 3; App. D.2, pp. 15-16: larger alpha gives more state coverage, too large makes skills
  indistinguishable) (C7).
- Fixed uniform p(z) rather than learned: learning it collapses the effective number of skills
  (C6).
- Cooperative skill-discriminator game rather than adversarial, for stability (Sec. 3.3, p. 4).

## Assumptions

- A1: The agent has an unsupervised pretraining phase in which environment interaction is
  free and no reward is observed; pretraining cost is not counted against the downstream task
  (Sec. 3, p. 3, Sec. 4.2.1, p. 7).
- A2: Observations are low-dimensional proprioceptive state vectors from simulated robotics and
  classic-control tasks, with continuous actions and (near-)deterministic dynamics
  (reader's inference, App. C.1, p. 14).
- A3: Skills are distinguishable from the states they visit, with the discriminator reading the
  state the environment exposes (or a function f(s) of it) (Sec. 3.1, p. 3, Sec. 4.2.2, p. 8).
- A4: Skill count N is fixed in advance and p(z) is uniform (Sec. 3.1, p. 4).
- A5: Downstream tasks are evaluated on their own reward, which a hand-built wrapper supplies
  (task reward, hurdle, waypoints) (Sec. 4.2, p. 6, App. C.1, p. 14).
- A6: For imitation, the expert gives a state-only trajectory and the expert's skills are in the
  agent's skill set or close to it; the "experts" in the quantitative test are other seeds of
  DIAYN (App. G.1, p. 22).
- A7: For the ant-navigation result the discriminator is given a hand-chosen function of the
  observation, the agent's centre of mass (the "prior"); plain DIAYN is not (Sec. 4.2.2, p. 8).
- A8: The gridworld analysis uses 2 skills (the 4-skill case is said to be analogous), and
  assumes each skill's visited-state distribution in an episode equals its stationary
  distribution (App. B, p. 12).
- A9: Choosing the "best" skill for finetuning scores every skill on the downstream task
  reward first, so the task reward is used for selection (Sec. 4.2.1, p. 6).

## Claims

- C1: With no reward, DIAYN learns diverse locomotion skills on half cheetah, hopper and ant
  (running forwards and backwards, hopping, flipping, diving, curved ant walks) [A2, A3]
  (Sec. 4.1, p. 5, Fig. 3, p. 5).
- C2: On InvertedPendulum and MountainCar, learned skills include several distinct ways of
  solving the task, never given its reward; the number of high-reward skills grows over
  training [A2, A3] (Sec. 4.1, Fig. 2c, p. 5, App. F.1, pp. 18-19).
- C3: On hopper and half cheetah, many skills reach large benchmark reward without having
  seen it; on ant no skill runs straight, so none gets a large forward reward, as most move in
  arcs [A2, A3] (App. D.3, App. D.4, Fig. 15, p. 16).
- C4: Initialising a policy and its critic from the DIAYN skill with the highest task reward
  (found by scoring every skill on that reward) speeds up finetuning on cheetah, hopper and
  ant (averages of 5 seeds), with pretraining cost omitted; on ant the two curves meet by the end
  [A1, A2, A5, A9] (Sec. 4.2.1, Fig. 5, pp. 6-7).
- C5: A meta-controller that picks one of the skills every k steps (10 on cheetah hurdle, 100
  on ant navigation) with plain DIAYN skills reaches about 4 on cheetah hurdle against about 1-2
  for TRPO and VIME and about 0 for SAC; on ant navigation plain DIAYN reaches only about 0.5 of
  a maximum 5, level with or below TRPO and VIME (all values read from Fig. 7); on a 2D goal
  task reward rises with the number of skills (Fig. 6) [A2, A3, A5] (Sec. 4.2.2, Fig. 6, Fig. 7,
  p. 7).
- C6: Learning p(z) instead of fixing it makes the effective number of skills sampled collapse
  (about 10x lower, Fig. 17; VIC-style learning concentrates on a handful of skills in
  half cheetah, Fig. 4) [A2, A4] (Sec. 4.1, Fig. 4, p. 6, App. E.2, Fig. 17, p. 18).
- C7: Larger entropy regularisation makes skills cover more of the state space in a 2D point
  mass, until too much entropy makes them hard to discriminate; alpha = 0.1 was used throughout
  [A2, A4] (App. D.2, pp. 15-16, App. C, p. 14).
- C8: Conditioning the discriminator on a function f(s) of the observation (the centre of mass
  for ant) biases the skills, and with this "DIAYN+prior" the ant navigation reward climbs to
  about 2.3 of 5 (read from Fig. 7), the only variant that clearly beats the baselines there
  [A2, A3, A5, A7] (Sec. 4.2.2, p. 8, Fig. 7, p. 7).
- C9: Matching an expert's state trajectory to the skill whose discriminator likelihood is
  highest imitates 3 of 4 half-cheetah behaviours shown (the handstand fails); over 600
  synthetic imitation tasks it gets lower trajectory distance than the low-entropy, learned-p(z)
  and 5-skill baselines [A2, A3, A6] (Sec. 4.2.3, Fig. 9, p. 8, App. G.1, Fig. 22, p. 22).
- C10: On gridworlds the optimum splits states between skills with short borders (and at
  bottlenecks); the unregularised optimum is an even partition, within O(1/N) of optimal with
  entropy; shown for 2 skills [A4, A8] (App. B, Lemma B.1, Lemma B.2, pp. 12-13).
- C11: Five seeds of the Fig. 2 experiment show similar training dynamics, which the paper reads
  as robustness to the seed; Fig. 13 has one panel set (reward threshold 500, so the inverted
  pendulum), not both tasks, and the seeds differ in how fast high-reward skills appear
  [A2, A3] (Sec. 3.3, p. 4, App. D.1, Fig. 13, p. 15).
- C12: Skills learned without reward, scored on running, jumping and moving-away rewards on
  half cheetah, hopper and ant, include some that score high on each; a single VIME
  exploration policy scores low (the caption's words). In the histograms VIME's bars sit
  inside DIAYN's range, near its top on ant run (read from Fig. 16) [A2, A3] (App. D.4, Fig. 16,
  p. 17).

## Implementation notes

- SAC hyperparameters as Haarnoja et al. 2018 except 300 hidden units (source: App. C, p. 14).
- alpha = 0.1 for the entropy term, for every experiment (source: Sec. 3.2, p. 4).
- Epoch = 1000 episodes; cheetah hurdle boxes 0.25 m high, every 3 m from x = -1 m; ant
  waypoints at the corners of a 4 m square, +1 reward each within 0.5 m, one time each, max 5
  (source: App. C, C.1, p. 14).
- Ant gear ratio lowered to 30 for stability, following Pong et al. 2018 (source: App. C.1, p. 14).
- Hierarchical meta-controller sees the same observation as the skills and acts every k steps
  (source: Sec. 4.2.2, p. 7).
- Skill count per experiment differs (6, 20, 50) and is not stated for the locomotion runs of
  Fig. 3 (source: assumption).

## Limitations / open questions

- Skills are only discriminable by state; the paper says nothing on pixels, stochastic
  or partially observed settings, so none of the claims cover them (A2).
- The text and the Fig. 7 caption say "DIAYN" solves the ant navigation task; the figure shows
  that only DIAYN+prior, with the hand-chosen centre-of-mass feature, does (C5, C8; reader's
  reading of Fig. 7).
- Ant never learns a straight-running skill, so zero-shot reward is low there (App. D.4, p. 16).
- Overlapping skills are possible when they only become distinguishable later (Fig. 2b, p. 5).
- Imitation numbers are against synthetic experts from other DIAYN seeds, not humans (App. G.1,
  p. 22); the paper gives a qualitative result on one real-looking expert set (Fig. 9, p. 8).
- No failure analysis of reward hacking or noise sources: the objective rewards whatever makes
  states distinguishable (reader's inference). A noisy-TV state would likely be a cheap way to
  be discriminable if a skill could control it (reader's inference; untested).
- Open question: how many skills are needed in a game with a 10^4-frame episode and a pixel
  observation?

## Related

- related [[burda2019exploration]]: both reward the agent without a task reward; RND pays a
  prediction error on one policy, DIAYN a per-skill discriminability bonus over a set of skills.
- related [[campos2021behavior]]: Behavior Transfer reuses a reward-free pretrained policy
  to explore a new task; DIAYN's skills (C4, C5) are another form of reward-free pretraining
  to transfer, tested there only on state-based continuous control.
- related [[ecoffet2021return]]: both address hard exploration; reusable skills versus an
  archive of returned-to cells.
- related [[nachum2018hierarchical]]: a hierarchical-RL baseline with a trained low level; its pretrain-then-freeze
  result ([[nachum2018hierarchical#C5]]) is mixed; DIAYN's frozen skills help on cheetah hurdle
  (C5 here), and on ant navigation only with the hand-chosen prior (C8).
- related (our setting, untested): a shmup has a built-in score, so the question is not
  learning with no reward at all. DIAYN rewards what is distinguishable on screen, not what
  scores, and was shown on low-dimensional state only (A2), so at most it is an
  exploration-side option for the long-horizon-exploration-shmup question page, not a
  game-general reward. Its skills would still need a downstream reward (A5).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
