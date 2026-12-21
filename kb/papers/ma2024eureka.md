---
id: ma2024eureka
title: "Eureka: Human-Level Reward Design via Coding Large Language Models"
authors: [Yecheng Jason Ma, William Liang, Guanzhi Wang, De-An Huang, Osbert Bastani, Dinesh Jayaraman, Yuke Zhu, Linxi Fan, Anima Anandkumar]
year: 2024
venue: ICLR 2024 conference paper
url: https://arxiv.org/abs/2310.12931
arxiv: 2310.12931
doi:
pdf_sha256: aa3b6350a92e4e8b1d894d0879d0af72df2fe76b3fe5d9341151924cb5884f74
tags: [reward-design, llm, evolutionary-search, dexterous-manipulation, isaac-gym]
area: llm-agents
area2: rl-algorithms
status: read
read: 2026-12-21
---

# Eureka: Human-Level Reward Design via Coding Large Language Models

<!-- Version read: arXiv v2 (30 Apr 2024), which carries the ICLR 2024 header. -->

## TL;DR

A coding LLM (GPT-4) writes reward functions from environment code and a task sentence; a loop of
sampling, RL training and textual "reward reflection" refines them. On 29 Isaac Gym / Dexterity
tasks it matches or beats the human reward on 83% (strictly better on 66%, reader's recount).

## Problem

Reward functions are hard to design by hand: most surveyed RL practitioners report trial and
error, and most say their rewards are sub-optimal (Sec. 1, p. 2). Earlier LLM work on rewards
(L2R) needs task-specific prompts and reward templates, which limits what it can express (Sec. 1,
p. 3). The paper asks for a task-agnostic reward-design procedure that reaches human level,
including for dexterous manipulation.

## Method

### Setup

- Input: the task description string l and the raw environment source code M, without its reward
  (Sec. 2, Sec. 3.1, pp. 3-4). Output: reward code R, a Python function that returns the total
  reward and a dictionary of its components (Prompt 3, p. 16).
- The goal is to maximise the fitness F(A_M(R)), where A_M is the RL learner and F is a
  ground-truth scalar score of the trained policy that the designer can only query (Def. 2.1,
  p. 3). F exists for every benchmark task (App. B, pp. 16-19; App. H, p. 45).

### Architecture and sizes

- Three parts: environment as context, evolutionary search, reward reflection (Alg. 1, p. 4).
- Evolutionary search: each iteration samples K i.i.d. reward programs from the LLM, trains each,
  and keeps the best by F; the next iteration prompts from the best one plus its reflection
  (Sec. 3.2, p. 5). Used settings: N = 5 iterations, K = 16 samples, 5 independent restarts per
  environment (Sec. 3.2, p. 5).
- Reward reflection: a text summary of training, listing the values of every reward component
  and F at intermediate checkpoints, plus fixed advice on how to react (Sec. 3.3, p. 5; Prompt 2,
  p. 16).
- LLM: gpt-4-0314 unless stated (Sec. 4, p. 5). Only the last reward and its reflection stay in
  context (App. D, p. 24).
- Long environment code is cut by an automatic script to the parts exposing state and action
  variables (Sec. 3.1, p. 4).

### Objective

- No loss is optimised by Eureka itself. Each candidate is selected by F after one PPO run with
  default task parameters (App. D, p. 24). Policies are trained by PPO (Sec. 4.2, p. 6).

### Training and compute

- Intermediate rewards: 1 PPO run each. The final reward and every baseline reward: 5 PPO
  runs, reporting the average of the maximum task metric over 10 checkpoints (Sec. 4.2, p. 6;
  App. D, p. 24).
- PPO hyperparameters are the benchmarks' own, tuned so that the human rewards work well
  (Sec. 4.2, p. 6).
- Hardware: one 8-GPU A100 station; one Eureka run took under a day; each RL run needs at most
  8 GB of GPU memory (App. D.4, p. 25).
- Metric: human-normalized score (Method - Sparse) / |Human - Sparse| on Isaac; success rate on
  Dexterity (Sec. 4.2, p. 6). The score is clipped to [0, 3] per task before the 52% average
  (App. D, p. 24).

### Design choices

- Environment code as context rather than templates or examples: lets rewards be free-form
  (Sec. 3.1, p. 4); the L2R baseline, given templates, lags on high-dimensional tasks (C1, Fig. 4).
- Sampling many rewards per iteration because single samples are often not executable, and 16
  samples contained at least one executable program in the first iteration for all environments
  (Sec. 3.2, p. 5).
- Evolution over just sampling more: Eureka w/o Evolution (32 samples) stays below Eureka after 2
  iterations (C3, Fig. 5).
- Reward reflection over scalar F only: removing it lowers average normalized score (C4, Sec. 4.3,
  p. 7).

## Assumptions

- A1: A scalar fitness function F, computable per trained policy, exists and is used both to pick
  candidates and to report results (Sec. 2, p. 3, App. H, p. 45).
- A2: Environment source code exposing state and action variables is available as LLM context
  (Sec. 3.1, p. 4).
- A3: Many policy-training runs per task are affordable: up to 5 x 5 x 16 candidate rewards per
  environment, each trained by GPU-accelerated RL in simulation (Sec. 3.2, p. 5, App. D.4, p. 25).
- A4: The RL algorithm and its hyperparameters are fixed across methods, and were tuned for the
  human reward (Sec. 4.2, p. 6, App. F, p. 28).
- A5: Both benchmarks were released concurrently with or after GPT-4's knowledge cutoff, so the
  LLM is unlikely to know their human rewards (Sec. 4, pp. 5-6). The paper itself checks
  memorisation of widely used Isaac tasks only through reward correlation (App. F, p. 30).
- A6: Eureka's reported score is the maximum over its 5 independent restarts, against one
  hand-designed human reward per task, and p. 29 calls the maximum the metric of all other
  experiments (Sec. 3.2, p. 5, App. F, p. 29).
- A7: The tasks are simulated robot control with state-vector observations, not pixels (reader's
  inference, Sec. 4, p. 5).

## Claims

- C1: Over 29 tasks (9 Isaac, 20 Dexterity), Eureka's rewards match or exceed the human-written
  reward on 83% of tasks (24 of 29), with an average normalized improvement of 52% (scores clipped
  to [0, 3]). The abstract says "outperforms"; Sec. 4.3 says "exceeds or performs on par" on all
  Isaac tasks and 15 of 20 Dexterity tasks [A1, A2, A3, A4, A5, A6, A7] (Abstract, Sec. 4.3, p. 6,
  App. D, p. 24).
- C2: The L2R baseline, given the human reward's components as API primitives where possible and one
  round of 16 samples per run (Eureka gets 5 rounds), is comparable on low-dimensional Isaac tasks
  and lags far behind Eureka on high-dimensional ones; on Dexterity its mean success is 24.40%
  against Eureka's 55.30% (Fig. 4). The paper says L2R still trails Eureka's first iteration [A1,
  A2, A3, A4, A6, A7] (Sec. 4.1, p. 6, Sec. 4.3, pp. 6-7, Fig. 4, App. C, p. 20).
- C3: Eureka's best-so-far reward improves over its 5 iterations and ends above the human reward
  on both benchmarks. An ablation that only samples 32 first-iteration rewards (the budget of 2
  iterations) scores lower than Eureka after 2 iterations on both [A1, A2, A3, A4, A6, A7] (Fig. 5,
  Sec. 4.3, p. 7).
- C4: Removing reward reflection (feedback is only F's snapshot values) lowers the average
  normalized score on Isaac by 28.6%, with larger drops on higher-dimensional tasks. The metric is
  the average over restarts, not the maximum of the other results; AllegroHand slightly improves
  without reflection (1.41 to 1.48) [A1, A2, A3, A7] (Sec. 4.3, p. 7, Fig. 14, p. 30).
- C5: With GPT-3.5 in place of GPT-4, Eureka degrades but the paper says it still matches or exceeds
  human level on most Isaac tasks. Fig. 15 shows 8 of the 9 Isaac tasks (no Anymal): 3 at 1.00, 2
  above, and 3 well below (FrankaCabinet 0.02, Humanoid 0.54, Ant 0.76) [A1, A2, A3, A4, A6, A7]
  (Sec. 4.3, p. 7, Fig. 15, p. 30).
- C6: The paper says Eureka rewards are mostly weakly correlated with the human rewards while
  scoring higher, and that the harder the task, the less correlated. Per-task average correlations
  on Isaac (Fig. 16): Cartpole 0.88, BallBalance 0.95, Quadcopter 0.95, FrankaCabinet 0.47, Ant
  0.85, Humanoid 0.97, Anymal 0.38, AllegroHand 0.78, ShadowHand 0.09. In Fig. 6's scatter
  (single Eureka rewards, 45 points, counted from the legend): 27 Eureka wins, 8 human wins, 10
  ties; a few rewards are negatively correlated [A1, A2, A3, A4, A5, A7] (Sec. 4.3, p. 7, Fig. 6,
  Fig. 16, p. 30).
- C7: Starting from a human reward instead of the LLM's first sample ("Human Init."), Eureka
  beats both Eureka and the human reward on all 5 chosen Dexterity tasks, which were picked
  because Eureka and human rewards differed in their relative performance [A1, A2, A3, A4, A7]
  (Sec. 4.4, p. 8, Fig. 8, App. D.2, p. 24).
- C8: With a curriculum (pre-train on pen reorientation to random targets, then fine-tune on a
  pen-spinning waypoint sequence, both with Eureka rewards), a simulated Shadow Hand spins the pen
  for many cycles in a row (about 10, read from Fig. 7), while training from scratch or only the
  pre-trained policy completes not even one cycle [A1, A2, A3, A7] (Sec. 4.3, p. 8, Fig. 7,
  App. D.1, p. 24).
- C9: Human textual feedback replacing the automatic reflection (Eureka-HF, one reward sampled per
  iteration, Humanoid only) gives a policy preferred by 15 of 20 unfamiliar users over the
  original Eureka's, who compared one pair of videos, while its forward velocity is lower (5.58
  vs 7.53) [A2, A3, A7] (Sec. 4.4, p. 9, Fig. 9, App. D.3, p. 24).
- C10: On OpenAI Gym's Mujoco Humanoid (different observation format and syntax, same prompts
  apart from a numpy formatting tip), Eureka's reward gives forward velocity 7.68 vs 5.92 for the
  official human reward [A1, A2, A3, A6, A7] (App. E, Table 4, p. 25).
- C11: Averaged over restarts instead of the maximum, Eureka's Isaac scores are lower (Fig. 14
  average vs Fig. 4 maximum, human = 1.00): Ant 0.94 vs 1.66, Anymal 0.81 vs 1.02, Humanoid 1.28 vs
  2.06, AllegroHand 1.41 vs 2.07, ShadowHand 1.11 vs 1.42; Ant and Anymal average below human
  [A1, A2, A3, A4, A7] (Fig. 14, p. 30, Fig. 4, p. 6).
- C12: On Dexterity, Eureka's mean success is 55.30% against the human reward's 45.90% (L2R 24.40%,
  sparse 10.40%; mean of the maximum over 10 checkpoints, Fig. 4). The paper reports the
  probability that Eureka beats each baseline with 95% intervals, calls the improvement
  statistically significant, and plots IQM, median and mean with intervals (Fig. 10-12) [A1, A2,
  A3, A4, A6, A7] (Fig. 4, p. 6, Fig. 10, Fig. 11, Fig. 12, pp. 28-29).

## Implementation notes

- Reward programs must expose reward components as a dictionary, which the reflection needs; the
  system prompt, reflection prompt and formatting tips are in Prompts 1-3 (source: App. A,
  p. 16).
- Reward reflection feeds the LLM values of each component sampled every epoch_freq epochs, with
  max, mean and min (source: App. A Prompt 2, p. 16; App. G.1 example, p. 31).
- Each environment's description is the official one where available (source: Sec. 4, p. 5).
- Human reward given to the first iteration is refactored to Eureka's component-dictionary form
  and stripped of excess variables (source: App. D.2, p. 24).
- Pen spinning builds on the unmodified Shadow Hand environment with the cube swapped for a pen
  (source: App. D.1, p. 24).
- Code, prompts and generated rewards are released (source: https://eureka-research.github.io/,
  Sec. 1, p. 3).
- The number of LLM tokens or dollars per run is not reported (source: assumption, reader found no
  cost figure in the text read).

## Limitations / open questions

- Eureka needs a fitness function F that humans can write down; the paper offers the human-feedback
  variant for behaviours hard to specify (App. H, p. 45).
- Evaluation is in simulation (Isaac Gym, one RL algorithm, PPO) apart from App. E's Mujoco
  Humanoid. App. H says it has a "preliminary real-robot experiment in App. F" with real-world
  hopping through Sim2Real (App. H, p. 45); App. F of the version read (pp. 28-30) holds no such
  experiment, so the paper's real-robot claim is not supported in this version.
- The paper hypothesises that human designers know the relevant state variables but are less
  proficient at weighting them (Sec. 4.4, p. 8); it is a hypothesis, not tested.
- The paper states the PPO hyperparameters were tuned for the human rewards, which it uses to
  explain Eureka's rougher curves (App. F, p. 28).
- Reader's recount of the 83%: from Fig. 13 (Dexterity, 20 tasks) Eureka vs Human is 12 wins, 3 ties
  (DoorCloseInward 1.00/1.00, Switch 0.00/0.00, TwoCatchUnderarm 0.00/0.00) and 5 losses
  (DoorOpenInward, BottleCap, BlockStack, Pen, GraspAndPlace); on Isaac (Fig. 4), 7 tasks are above
  1.00 and 2 at 1.00 (Cartpole, BallBalance). So 24 of 29 is "matches or exceeds", and strictly
  better is 19 of 29 (66%) at the printed precision, which is more than the abstract's wording
  "outperforms" supports. Two of the ties are tasks where both score zero.
- The headline is the maximum over restarts of a reward selected and scored by the same F
  (A1, A6), against one human design; the restart average is lower (C11), and the paper gives no
  held-out metric and no human with an equal budget of trial and error. By eye, the median
  intervals of Eureka and Human overlap heavily and the aggregate training curves end close
  together on Dexterity (Fig. 10-11); P(Eureka > Human) is about 0.62 (Fig. 12).
- Inconsistency (reader's): the paper's trend "harder task, less correlated" (C6) sits oddly with
  Fig. 16, where six of nine task averages are at least 0.78 and Humanoid, a high-dimensional
  task, has the highest (0.97).
- Values read from figures rather than the text: Fig. 7's "about 10" cycles, Fig. 6 and Fig. 16
  per-task values, Fig. 12's 0.62, Fig. 14-15 bar labels (the labels are printed).
- The number of LLM tokens or dollars per run is not reported in the text read.

## Related

- uses [[schulman2017proximal]]: PPO is the RL learner every candidate reward is trained with
  (Sec. 4.2, p. 6).
- related [[henderson2018matters]]: cited for reward effectiveness depending on the RL algorithm and
  hyperparameters, a reason for reward reflection (Sec. 3.3, p. 5).
- related [[wang2024voyager]]: also an LLM writing code refined by environment feedback and execution
  errors (its C6 ablates the feedback types); there the code is a skill library, here a reward.
- related [[andrychowicz2021matters]]: RL results depend on implementation choices, which is the
  confound behind PPO hyperparameters tuned for human rewards (A4).
- related (our setting, untested): no reward function was ever generated here. For a game with an
  available score or progress signal as F, a Eureka-style loop could search shaped rewards;
  Eureka assumes cheap, parallel simulation (A3) and state-vector observations (A7), which pixel
  games with slow emulators may not meet.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
