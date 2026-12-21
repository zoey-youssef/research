---
id: laskin2021urlb
title: "URLB: Unsupervised Reinforcement Learning Benchmark"
authors: [Michael Laskin, Denis Yarats, Hao Liu, Kimin Lee, Albert Zhan, Kevin Lu, Catherine Cang, Lerrel Pinto, Pieter Abbeel]
year: 2021
venue: NeurIPS 2021 Datasets and Benchmarks track
url: https://arxiv.org/abs/2110.15191
arxiv: 2110.15191
doi:
pdf_sha256: 81f0342959c9855adb9afec252fc51a8c75a991f2307efc31e3f8bfdd1fe9d9b
tags: [benchmark, unsupervised-rl, intrinsic-motivation, reward-free, dmcontrol, pretraining]
area: rl-algorithms
area2: exploration
status: read
read: 2026-12-21
---

# URLB: Unsupervised Reinforcement Learning Benchmark

<!-- Read: arXiv v1 (28 Oct 2021), 24 pages including appendix; p. 13 (references) not read. Venue from the PDF's footer. -->

## TL;DR

URLB: DeepMind Control benchmark of reward-free pretraining (up to 2M steps), then 100K steps of
finetuning on 12 tasks in 3 domains, with 8 intrinsic-reward baselines on one DDPG/DrQ-v2 backbone.
None reaches the supervised asymptote (best 40-70%); random init is competitive on states.

## Problem

Unsupervised RL methods used different optimisers, tasks and evaluation, so they could not be
compared, and there was no shared codebase (Sec. 1, p. 2, Sec. 4, p. 4). URLB fixes the
pretraining and finetuning protocol, and the optimiser, and changes only the intrinsic reward.

## Method

### Setup

- Two phases: reward-free pretraining for N_PT environment steps with an intrinsic reward, then
  finetuning for N_FT = 100K steps with the extrinsic reward, from the pretrained actor, critic
  and encoder (Sec. 3.1, p. 3, Alg. 1, p. 5). Checkpoints at 100K, 500K, 1M and 2M pretraining
  steps (Sec. 3.1, p. 3).
- Evaluation is finetuning efficiency, not data diversity or zero-shot goal-conditioned
  performance (Sec. 3.2, p. 4).
- Domains and tasks: Walker (Stand, Walk, Flip, Run), Quadruped (Stand, Walk, Jump, Run), Jaco Arm
  (reach top left, top right, bottom left, bottom right); a task set is used only within its
  domain (Sec. 3.3, p. 4, Fig. 2, p. 3). Both state and pixel observations (Sec. 3.2, p. 4).
- Score: normalised by the asymptotic DDPG (states) or DrQ-v2 (pixels) performance after 2M
  steps of training with the task reward (Fig. 3, p. 6).

### Architecture and sizes

- Backbone: DDPG for states and DrQ-v2 for pixels; chosen over SAC, which is prone to entropy
  collapse on DMC (Sec. 4.1, p. 5). Hidden dim 1024; features 1024 (states) or 50 (pixels);
  batch 1024 (states) or 256 (pixels) (Table 2, p. 17).
- Eight baselines in three categories, differing only in the intrinsic reward (Table 1, p. 6,
  Sec. 4.2, p. 5): knowledge-based ICM, Disagreement, RND; data-based APT, ProtoRL;
  competence-based SMM, DIAYN, APS. Skill dim: DIAYN 16 one-hot, SMM 4, APS 10 (App. G, p. 24,
  Table 3, p. 18).

### Objective

- Pretraining reward is each method's intrinsic reward (Table 1, p. 6); the Bellman error and a
  deterministic actor loss are the backbone's (Eq. 1-2, p. 5). Finetuning uses the extrinsic
  reward only (Alg. 1, p. 5).

### Training and compute

- Up to 2 x 10^6 pretraining frames, 10^5 finetuning frames, action repeat 1 (states) and 2
  (pixels), replay 10^6 (Table 2, p. 17). Ten seeds per cell (Fig. 3, p. 6).
- Each algorithm run takes about 30 minutes to 12 hours; about 8,000 experiments (2 input
  types x 12 tasks x 8 algorithms x 10 seeds x 4 snapshots; this multiplies to 7,680), on about
  100 V100 GPUs in total; each algorithm runs on a single GPU (App. F, p. 23).

### Design choices

- Same optimiser and hyperparameters across baselines, with a per-method grid for
  algorithm-specific values only (Sec. 5, p. 6-7).
- Both states and pixels, to separate behaviour learning from representation learning
  (Sec. 3.2, p. 4).
- A solved benchmark means matching the asymptotic supervised score within 100K steps (Sec. 5,
  p. 7).

## Assumptions

- A1: The environments are DeepMind Control tasks with continuous actions, fixed-length episodes
  pretrained and finetuned within one domain (Sec. 3.3, p. 4, App. G, p. 24). The tasks' rewards
  are dense and shaped, except Jaco's reach (reader's inference).
- A2: Pretraining is free and long (up to 2M steps) and its cost is not counted; only the 100K
  finetuning steps are scored (Sec. 3.1, p. 3).
- A3: The downstream tasks and rewards are known to the evaluator and are only revealed at
  finetuning (Sec. 3.1, p. 3).
- A4: The agent finetunes by keeping the pretrained actor-critic weights and training on the
  extrinsic reward, with no other finetuning strategy (Sec. 5, p. 8).
- A5: Scores are normalised by the supervised asymptote of the same backbone, so the numbers
  measure closeness to that, not absolute returns (Fig. 3, p. 6).
- A6: DMC episodes have fixed length and do not end when the agent falls, unlike the Gym tasks
  where termination leaks task signal (App. G, p. 24).

## Claims

- C1: O1: after up to 2M pretraining steps and 100K finetuning steps, no baseline matches the
  supervised asymptote on most tasks; the best algorithms reach 40-70% normalised return, where
  "solved" means near 100% [A1, A2, A3, A4, A5] (Sec. 5, p. 7, Fig. 3, p. 6).
- C2: O2: finetuning from an unsupervised pretrained agent is not always better than random
  initialisation; from states a random initialisation is competitive, from pixels random
  initialisation degrades (e.g., Walker pixels about 20% against about 50% for knowledge-based,
  read from Fig. 3) [A1, A2, A4, A5] (Sec. 5, p. 7, Fig. 3, p. 6).
- C3: O3: most algorithms lose 20-50% when moving from states to pixels, most on Quadruped and
  Jaco [A1, A2, A4, A5] (Sec. 5, p. 8, Fig. 3, p. 6).
- C4: O4: no competence-based method reaches state-of-the-art mean performance on any URLB task;
  in aggregate they trail knowledge- and data-based methods. The tables disagree in part: in
  Table 4 APS has the best mean on 8 of 12 state tasks at 100K pretraining steps, 2 at 500K and
  Quadruped Run at 2M (465 against 462 and 461), counted by the reader. The authors'
  hypothesis (App. G): competence methods use small skill spaces (DIAYN 16-d one-hot, SMM 4-d,
  APS 10-d), and with fixed-length episodes the set of possible behaviours is much larger, so
  a small skill space ends up classifying different poses of the agent lying on the ground;
  untested [A1, A2, A4, A5, A6] (Sec. 5, p. 8, Table 4, p. 22, App. G, p. 24).
- C5: Per the tables, no single method leads. Reader's count of the best mean per task at 2M
  pretraining steps: on states (Table 4) Disagreement 6, RND 4 (the twelfth task, Jaco Reach top
  right, is a 140 tie), ProtoRL 1 (Jaco top left), APS 1 (Quadruped Run) and DDPG from scratch 1
  (Walker Flip), with APT on 0 (ties count for both); on pixels (Table 5) Disagreement 8 and RND
  4, ICM and APT 0. The text's O5 (APT and ProtoRL lead on states, ICM on pixels) disagrees
  with this; Fig. 5 (p. 19) is read as agreeing with the tables [A1, A2, A4, A5] (Table 4, p. 22,
  Table 5, p. 23, Sec. 5, p. 8, Fig. 5, p. 19).
- C6: O6: performance often decays rather than improves with pretraining steps: for 9 of 18
  experiments in Fig. 4 (categories x domains x states/pixels) it does not improve or gets
  worse [A1, A2, A4] (Sec. 5, p. 8, Fig. 4, p. 7).
- C7: Per-task numbers, pixels, 2M pretraining steps, mean ± standard error over 10 seeds
  ("scratch" is DrQ-v2 trained 100K steps with no pretraining):
  Walker Run: DrQ-v2 from scratch 41±11, ICM 98±11, Disagreement 154±9, RND 133±15, APT 25±2,
  ProtoRL 87±18, SMM 24±1, DIAYN 45±3, APS 30±3; Jaco Reach bottom left: scratch 23±10, ICM
  72±20, Disagreement 106±18, RND 39±3, APT 0±0, ProtoRL 21±5, SMM 1±1, DIAYN 7±2, APS 1±0
  [A1, A2, A4] (Table 5, p. 23).
- C8: States, 2M pretraining steps, Quadruped Walk (DDPG from scratch, 100K steps, 229±57): ICM 143±31,
  Disagreement 721±56, RND 826±19, APT 434±64, ProtoRL 403±91, SMM 184±26, DIAYN 406±64,
  APS 602±86 [A1, A2, A4] (Table 4, p. 22).
- C9: The benchmark has 12 tasks from 3 domains and 8 baselines from 3 categories, open-sourced
  with one optimiser [] (Sec. 1, p. 2, Sec. 4.2, p. 5, Table 1, p. 6).
- C10: The noisy-TV problem is described as affecting ICM and RND (prediction error keeps
  being high on stochastic elements), while Disagreement, a variance across an ensemble, is
  said not to be susceptible; the paper reports no experiment isolating it [] (App. A.1, p. 16).
- C11: With pixel input, APT scores below scratch on all 12 tasks at every one of the four
  pretraining snapshots (100K, 500K, 1M, 2M steps; reader's count over Table 5), while from
  states it is below scratch on 1, 1, 2 and 3 of 12 tasks; its Jaco pixel scores are 0±0 to
  1±1 at 2M. URLB's APT uses forward/inverse-dynamics representation losses, DrQ-v2 and up to
  2M pretraining steps [A1, A2, A4] (Table 5, p. 23, Table 4, p. 22, App. A.2, p. 16).

## Implementation notes

- Seed frames 4000; n-step returns 3; Adam, lr 1e-4; agent update every 2 steps; critic target
  EMA 0.01; exploration noise stddev 0.2, clip 0.3 (source: Table 2, p. 17).
- APT uses k = 12 nearest neighbours averaged over the top k, with a forward or inverse dynamics
  loss for the representation; ProtoRL has 512 prototypes, k = 3 (source: Table 3, p. 18).
- DIAYN: skill sampled every 50 steps (source: Table 3, p. 18).
- GPI, used for APS and VISR on Atari, is not implemented for the continuous control runs
  (source: footnote 3, p. 17).
- Reward transformation log(r + 1) for ICM, APT and APS (source: Table 3, p. 18).
- Code: https://github.com/rll-research/url_benchmark, commit not stated (source: Abstract, p. 1).

## Limitations / open questions

- The authors' own: tasks are far from real-robotics complexity; unsolved by all methods;
  data-diversity and goal-conditioned evaluation are not covered; one evaluation procedure
  (Sec. 7, p. 9).
- O6 (9 of 18 flat or falling lines in Fig. 4, categories x domains x states/pixels) is read from
  aggregated lines of 2 to 3 algorithms each; individual algorithms differ (Figs. 6-7,
  pp. 20-21). A second reading of Fig. 4 agrees with 9, though near-flat lines are judgement
  calls (reader's reading).
- The paper's O4 and O5 do not match its own Tables 4-5 (C4, C5): the text says no
  competence method leads on any task and APT and ProtoRL lead on states, ICM on pixels.
- The 8,000 experiments figure in App. F is rounded: the product of the factors listed is
  7,680 (reader's check).
- Results are on DMC locomotion and arm tasks; nothing about discrete-action games, Atari or
  shooters. The paper says nothing on reward hacking or farming beyond the noisy-TV remark.
- Paper's hypothesis for competence-based failure (App. G) is untested.
- DMC has no obvious stochastic distractor, so the noisy-TV remark (C10) is untested here
  (reader's inference).

## Related

- related [[eysenbach2019diversity]]: DIAYN is one of the eight baselines (competence-based);
  here it trails (C4) and is low on Jaco pixels (7±2 to 16±3 in Table 5, p. 23).
- contradicts [[liu2021behavior]]: APT's DMControl pixel gains over scratch do not reproduce
  here: APT is below scratch on all 12 pixel tasks at every snapshot (C11), and best on no state
  task at 2M steps (C5); the setups differ (encoder, backbone, 2M vs 5M steps, tasks), so it
  may not be a like-for-like conflict.
- related [[burda2019exploration]]: RND is a knowledge-based baseline; competitive on both
  states and pixels (C7, C8). [[burda2019exploration#C9]] reports a forward-dynamics bonus worse
  than RND on several Atari games; URLB has no such Atari comparison.
- related [[savinov2019episodic]]: tests noisy-TV robustness of ICM-style bonuses directly
  ([[savinov2019episodic#C7]]), which URLB only describes (C10).
- related [[campos2021behavior]]: cited by URLB among entropy-based methods (Sec. 6, p. 9);
  URLB's finetuning is only weight initialisation (A4, O7), the part BT replaces by reusing the
  frozen pretrained policy to explore (reader's reading).
- related (our setting, untested): a shmup agent works from pixels, where URLB's APT was below
  no-pretraining throughout (C11) and Disagreement and RND led (C5). URLB shows that on continuous control, reward-free
  pretraining gives 40-70% of the supervised level at best after 100K steps, and sometimes
  nothing over random initialisation. A shmup has a built-in score so reward-free pretraining
  would only be a warm start; its fixed-length-episode caveat (A6) differs from a shmup, which
  ends on death. Untested.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
