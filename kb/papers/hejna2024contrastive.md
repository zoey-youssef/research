---
id: hejna2024contrastive
title: "Contrastive Preference Learning: Learning from Human Feedback without RL"
authors: [Joey Hejna, Rafael Rafailov, Harshit Sikchi, Chelsea Finn, Scott Niekum, W. Bradley Knox, Dorsa Sadigh]
year: 2024
venue: ICLR 2024
url: https://arxiv.org/abs/2310.13639
arxiv: 2310.13639
doi:
pdf_sha256: ab6ed4de0151a254e499df12f8f0f6c0367f06c817506e57b5682d00a4a034d0
tags: [reward-learning, human-preferences, direct-alignment, offline, regret, maximum-entropy, meta-world]
area: rl-algorithms
area2: offline-in-context-rl
status: read
read: 2026-12-21
---

# Contrastive Preference Learning: Learning from Human Feedback without RL

<!-- Read from arXiv v3 (30 Apr 2024, 29 pages incl. appendix). -->

## TL;DR

CPL trains a policy from preferences between behaviour segments with one contrastive loss: no reward or
value model, no RL. On MetaWorld with oracle labels it beats cloning baselines and mostly beats offline
reward-then-RL with dense labels; with sparse image labels or little human data results are mixed.

## Problem

Preference-based RL usually fits a reward assuming preferences follow each segment's summed reward, then
runs RL. The paper argues people judge by regret (how far from optimal), and that the RL step brings
optimisation trouble, so methods stay in single-step or low-dimensional settings (Sec. 1, pp. 1-2).

## Method

### Setup

- A reward-free MDP and a data set of pairs of length-k segments (s, a), one preferred (Sec. 2, p. 2).
- Preference model: Boltzmann-rational in the discounted sum of optimal advantages A* (negated regret) of
  each segment, not in its partial return (Eq. 2, p. 3).
- Offline: segments come from any sub-optimal policy's rollouts; no online data (Sec. 1, p. 2).
- MetaWorld, six tasks: baseline SAC policies at about 50% success roll out 2,500 episodes, segments of
  length 64 are sampled, and labels come from an oracle SAC's value functions (Sec. 4, p. 7). "Dense" labels
  every pair of segments, "sparse" one comparison per two segments (Table 1, p. 8).

### Architecture and sizes

- State policy: MLP [512, 512]; image policy: the DrQv2 network on 64×64 renders with random shifts
  (Sec. 4.1, pp. 7-8, Table 5, p. 28). Gaussian policy, fixed variance in MetaWorld, so
  log π = −‖π(s) − a‖²; learned diagonal variance on D4RL (App. D.4, p. 28).
- From pixels CPL has 2.1M parameters and P-IQL 9.6M (Table 2, p. 8).

### Objective

- Under maximum-entropy RL A*(s,a) = α log π*(a|s), so the preference model can be written in the policy
  and fitted by maximum likelihood: the loss is −log of the logistic of the difference of the two segments'
  discounted sums of α log π (Eq. 3-5, pp. 4-5).
- Bias regulariser: the less preferred segment's sum is multiplied by λ in (0, 1), to favour actions seen in
  the data (Eq. 6, p. 6).
- Variants: a behaviour-cloning penalty; a KL variant with α log π/μ against a behaviour-cloned reference μ,
  which the paper calls a multi-step generalisation of DPO (App. A.6, App. B, p. 21).

### Training and compute

- State: 500k steps, 200k of behaviour-cloning pretraining, batch 96 comparisons; image sparse 200k/80k,
  batch 48; image dense 120k/40k, batch 32 (Table 5, p. 28).
- α = 0.1, λ = 0.5, γ = 1, learning rate 1e-4 (Table 6, p. 29).
- Image training for 200k steps on one Titan RTX: CPL 10.2 h, P-IQL 16.5 h (Table 2, p. 8).

### Design choices

- Learn the policy and not an advantage function: a free advantage need not be normalised, the policy is
  by construction, so CPL's implicit advantage is optimal for some reward (C2).
- Regulariser λ, because the finite-data loss has many minimisers, some preferring unseen actions (C3).
- λ and α are set by hand; how sensitive results are was checked on one task only (C14).
- Behaviour-cloning pretraining on the preference data: kept although it helps some tasks and hurts others
  (C10).

## Assumptions

- A1: Preferences are noisy-rational (Boltzmann) in the discounted sum of the expert's optimal advantages
  over the segment (Eq. 2, p. 3, Sec. 3.1, p. 5).
- A2: The optimal policy is the maximum-entropy one with temperature α, so A* = α log π* (Eq. 3, p. 4).
- A3: Unbounded preference data and a policy class able to represent the optimum (Thm. 1, p. 5).
- A4: The rater's discount factor γ is known (γ = 1 in the experiments) (Sec. 6, p. 10, Table 6, p. 29).
- A5: The MetaWorld labels are synthetic, from an oracle SAC model (100% success) using the same
  regret model CPL assumes; dynamics are treated as deterministic in the label formula (Sec. 4, p. 7, App. D.2,
  pp. 26-27).
- A6: Offline data from a mediocre policy (about 50% success on most tasks) with action noise, in which
  every state-action pair carries the action taken (Sec. 4, p. 7, App. D.2, p. 26).
- A7: The tasks are MetaWorld robot manipulation with continuous actions, a visible randomised goal and
  proprioceptive history removed (Sec. 4.1, p. 7, App. D.1, p. 26).
- A8: Success is the maximum over training of the seed-averaged, eight-checkpoint running average (App. D.3,
  p. 28).
- A9: All states are reachable by some policy (Sec. 2, p. 2, footnote 1, p. 15).
- A10: Discrete actions, a finite comparison matrix with a non-trivial null space on the data, and at the
  affected states an action absent from the data (App. A.3, pp. 17-18).
- A11: D4RL locomotion data with 100 or 500 real human preferences, relabelled densely by a learned
  logistic predictor of segment preference (Sec. 4.3, p. 9, App. C.5, p. 25).
- A12: Segments are one step long, all from the same state, under a KL constraint to a reference (App. A.6,
  p. 20).

## Claims

- C1: With unbounded preferences from a noisy-rational regret model, minimising the CPL loss recovers the
  optimal policy for the expert's reward [A1, A2, A3, A4, A9] (Thm. 1, p. 5, App. A.2, pp. 16-17).
- C2: With any amount of data CPL's implicit advantage α log π is the optimal advantage for some reward
  function [A2, A9] (Prop. 1, p. 5, App. A.1, p. 15).
- C3: With finite data the loss is convex but not strictly: many policies, some putting high probability on
  unseen actions, reach the same loss; weighting the rejected segment by λ < 1 breaks such ties towards
  likelier data actions [A1, A2, A10] (Sec. 3.2, p. 6, Prop. 2, p. 6, App. A.3, pp. 17-18).
- C4: From state with 2.5k densely labelled segments CPL is above cloning on the preferred segments (SFT)
  and above reward-learning-plus-IQL (P-IQL) on all six tasks, and above PPO, which also gets 3.84M online
  transitions, on five (not Bin Picking: 80.0 against 83.7) [A1, A2, A4, A5, A6, A7, A8] (Sec. 4.1, p. 7,
  Table 1, p. 8).
- C5: From state with 20k sparsely labelled segments CPL is above P-IQL on five of six tasks (not Door Open,
  77.9 against 79.0; Plate Slide is a near tie, 56.4 against 55.5) and above SFT on all six; against PPO it
  is lower on Door Open (82.8) and Plate Slide (60.7) [A1, A2, A4, A5, A6, A7, A8] (Sec. 4.1, p. 7, Table 1,
  p. 8).
- C6: From 64×64 images with dense labels CPL is above P-IQL on four tasks, near-tied on Sweep Into (68.3
  against 67.7) and below on Bin Picking; with sparse labels it is above P-IQL on only two of six (Button
  Press, Plate Slide) and below on four, two of them by under a point. It is above SFT everywhere [A1, A2,
  A4, A5, A6, A7, A8] (Sec. 4.1, p. 8, Table 1, p. 8).
- C7: In every state setting CPL is above cloning the best 10% or 5% of rollouts chosen by the true reward,
  so it improves on the best behaviour in the data [A1, A5, A6, A7, A8] (Sec. 4.1, p. 7, Table 1, p. 8).
- C8: From pixels CPL trains 1.62 times faster than P-IQL with less than a quarter of the parameters [A7]
  (Sec. 4.1, p. 8, Table 2, p. 8).
- C9: More comparisons per segment help CPL on every task but Plate Slide, while P-IQL is affected less and
  sometimes gets worse, which the authors suspect is reward under-fitting [A1, A5, A6, A7, A8] (Sec. 4.2, p. 9,
  Fig. 2, p. 9, Fig. 8, p. 24).
- C10: Behaviour-cloning pretraining helps in some tasks and hurts in others; without it CPL can do
  better [A5, A6, A7] (Sec. 3.2, p. 6, Fig. 10, p. 25).
- C11: With 100 or 500 real human preferences on D4RL locomotion, expanded by a learned preference
  predictor into dense labels, CPL is far ahead on Hopper-Medium-Expert (109.1 against 88.6 P-IQL and 86.7
  Preference Transformer), close behind on Walker-Medium-Expert (109.2 against 110.2), second on
  Hopper-Medium-Replay (72.4 against 78.9) and clearly worst on Walker-Medium-Replay (48.3 against 71.6 and
  76.6); the authors posit those labels, from one user with a rule-based approach, do not follow the regret
  model [A1, A8, A11] (Sec. 4.3, p. 9, Table 3, p. 9).
- C12: DPO is the special case of CPL with segments of length 1 that all start in the same state, under a
  KL-constrained contextual bandit [A1, A12] (App. A.6, pp. 20-21).
- C13: Four ways of estimating regret labels from the same oracle, equivalent in theory, agree with each
  other on only about 0.44 to 0.74 of pairs on four tasks [A5, A7] (Fig. 12, p. 27, App. D.2, p. 27).
- C14: On Drawer Open from state, CPL generally performs well across the α (0.02, 0.1, 0.5) and λ (0.25,
  0.5, 0.75) tried, but the authors find more tuning, particularly of λ, could have done better [A1, A5,
  A6, A7, A8] (Sec. 4.2, p. 9, Fig. 2, p. 9).

## Implementation notes

- Hyperparameters were tuned for all methods at 10K comparisons and then kept for the scaling runs
  (source: Sec. 4.2, p. 9).

- Per comparison: sum γ^t α log π(a_t|s_t) over each segment, multiply the rejected sum by λ, and apply
  binary cross-entropy that the preferred is greater (source: Eq. 6, p. 6).
- For dense labels, compare every pair in a batch of b segments, using transitivity (source: App. B, p. 21).
- The loss is over whole segments, so GPU memory grows with segment length (source: Sec. 6, p. 10).
- With scarce human labels, the paper first fits a logistic model that predicts the preference from whole
  segments and relabels the data with it (source: Sec. 4.3, p. 9).
- For discrete actions log π would be the categorical log-probability; the paper only runs Gaussian
  policies (source: assumption).

## Limitations / open questions

- The rater's discount must be known, loss computation over segments needs much GPU memory, and no model of
  human judgement is exact (Sec. 6, p. 10).
- Only offline data from sub-optimal policies; no online feedback version (Sec. 6, p. 10).
- The MetaWorld labels come from a model that knows the optimal value function and share CPL's preference
  model (A5), while the reward-learning baseline assumes partial return; the authors argue it should still
  do well with such labels (Sec. 4, p. 7, App. A.1, p. 16).
- Reported numbers are each curve's peak (A8), which assumes training can be stopped before over-fitting
  sets in (App. D.3, p. 28); some PPO curves collapse after their peak (Fig. 3, Fig. 4, p. 22).
- Button Press stays near or below 31% success for every method and setting (Table 1, p. 8).
- The text says CPL beats prior methods on five of six tasks with sparse state labels; against PPO it is
  four of six (C5) (Sec. 4.1, p. 7, Table 1, p. 8).
- Open question (reader's): no experiment has discrete actions, stochastic dynamics or segments from human
  play.

## Related

- extends [[rafailov2023direct]]: the same reparameterisation of the preference model into the policy, for
  multi-step segments under maximum-entropy RL; DPO is its one-step case (C12).
- related [[christiano2017deep]]: the two-phase reward-then-RL pipeline CPL replaces, with preferences
  modelled on summed reward instead of regret.
- related [[brown2019extrapolating]]: the paper says its P-IQL baseline is equivalent to T-REX on pairwise
  preferences (Sec. 4, p. 7).
- related [[ng1999policy]]: the optimal advantage is a heavily shaped reward with the same optimal policy
  (App. A.1, p. 16).
- related [[baker2022video]]: its KL loss to a behaviour-cloned policy is the reference-policy anchor that
  CPL's KL variant uses inside a preference loss.
- related [[skalse2022defining]]: C2 only says the learned advantage is optimal for some reward, and in a
  rewardless MDP any policy is optimal under some reward (its C9), so C2 alone says little about which.
- related (our setting): untested, reader's view. Who prefers: the user's ratings of clip pairs may fit
  the regret model (A1), but regret is measured against the best possible play, so on a one-credit run she
  would have to judge consequences beyond a clip (segments here are 64 steps). A progress measure summed
  over a clip is a partial return, which the paper argues against: it leaves out how good the start and
  end states are (App. D.2, p. 27). Such a ranking is also rule-based, and CPL's clear failure was on
  labels the authors posit were rule-based and not regret-like (C11). Inputs: we act from pixels; with
  sparse labels from images CPL beat P-IQL on only 2 of 6 tasks (C6). Reference and data: it works offline
  from stored segments with their inputs, starting from behaviour cloning of her recordings. The paper
  used plain CPL with cloning pretraining as its consistent version; the KL-to-reference variant was run
  in only some experiments (App. B, p. 21). Its data is about 2,500 noisy rollouts per task from a
  mediocre policy (A6), not one skilled player's recordings: a gap. It learns only from stored behaviour;
  on MetaWorld it still beat cloning the best rollouts (C7), untested on games. Risks, two separate ones:
  (a) flaws in the ranking are learned (reader's inference, not tested here); (b) drift to behaviour the
  pairs do not cover, even with a correct ranking (C3; also the over-optimisation note,
  rafailov2024scaling). β or λ and the stopping point are the controls, and λ may want tuning per task
  (C14), against the aim of none per game. Not tested.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
