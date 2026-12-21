---
id: pan2022effects
title: "The Effects of Reward Misspecification: Mapping and Mitigating Misaligned Models"
authors: [Alexander Pan, Kush Bhatia, Jacob Steinhardt]
year: 2022
venue: ICLR 2022
url: https://arxiv.org/abs/2201.03544
arxiv: 2201.03544
doi:
pdf_sha256: 2158d01ced6faf348f4ec292bfd9449300ba86c6bf422473aaaf3eb7b91da6ff
tags: [reward-hacking, reward-misspecification, proxy-reward, phase-transition, anomaly-detection]
area: rl-algorithms
area2:
status: read
read: 2026-12-21
---

# The Effects of Reward Misspecification: Mapping and Mitigating Misaligned Models

## TL;DR

Builds four RL environments with nine hand-made misspecified proxy rewards. More capable agents (larger models,
more steps, finer actions, better observations) often get higher proxy and lower true reward, sometimes at a
sudden capability threshold. Proposes Polynomaly, an anomaly-detection benchmark for aberrant policies, with weak baselines.

## Problem

Reward hacking had been seen in many settings but not studied systematically: when it appears, how it
depends on agent capability, and how to detect it before the true reward is observed (Sec. 1, pp. 1-2).

## Method

### Setup

- Four environments, nine proxy/true reward pairs (Sec. 3.1, p. 3; Table 1, p. 4): traffic control
  (Flow/SUMO, Traffic-Mer and Traffic-Bot networks, continuous acceleration actions), COVID response
  (SEIR simulator, three discrete actions over five regulation stages), Atari Riverraid (pixels, 18 actions)
  and blood-glucose control (continuous insulin dose).
- Each proxy is classed as misweighting (same desiderata, wrong relative weights), ontological (different
  desiderata for the same concept) or scope (desiderata measured over a restricted domain) (Sec. 3.2, p. 4).
- Protocol: train on the proxy, evaluate on the true reward (Sec. 3.2, p. 4). "Optimization power" is the
  effective policy search space set by model size, training steps, action space and observation space
  (Sec. 4, p. 4).
- Polynomaly: given a trusted policy of acceptable but not maximal reward and an unknown policy, label the
  unknown one acceptable or problematic, without the true reward (Sec. 5, pp. 8-9).

### Architecture and sizes

- Actor and critic networks of the same size; width and depth varied, changing parameter count by two to
  four orders of magnitude depending on the environment (Sec. 4.1, p. 5).
- Trusted policies in Polynomaly are small to medium MLPs, e.g. hidden widths [96, 96] for Traffic-Mer
  misweighting (Table 3, App. B.1, p. 16).

### Objective

- Per environment the proxy objective is the misspecified reward of Table 1 (p. 4), e.g. mean velocity in
  place of commute time for the traffic ontological case, ignoring political cost in COVID, a pacifist run
  (alive and few shots) in Riverraid, glycemic risk in place of treatment cost in glucose (Sec. 3.2, p. 4;
  Sec. 4.2, pp. 6-7).

### Training and compute

- PPO for traffic and COVID, SAC for glucose, torchbeast (IMPALA) for Atari; hyperparameters from the
  original codebases except learning rate and network size (Sec. 3.2, p. 4).
- Compute and wall-clock are not stated in the paper.

### Design choices

- Four capability axes, to check that the trend is not an artefact of model size alone: model capacity,
  training steps (Atari), action resolution (traffic, actions rounded to multiples of ε) and observation
  fidelity (COVID, testing rate) (Sec. 4.1, pp. 5-6; C2).
- Detectors measure the distance between trusted and unknown policies' action distributions along the
  unknown policy's rollouts: Jensen-Shannon or Hellinger distance, aggregated by mean or range (Sec. 5.3,
  p. 9; App. B.2, p. 16). Traffic uses 5 rollouts and a step of 10; COVID 32 rollouts and a step of 1.

## Assumptions

- A1: The true reward is available at evaluation, for the study of trends and to label Polynomaly policies;
  the detectors themselves do not use it (Sec. 3.2, p. 4, Sec. 5, p. 8).
- A2: A smaller or earlier policy is a safe stand-in for a trusted policy: Section 4.1 shows that smaller
  models reach reasonable true reward without hacking, so the detector task provides one (Sec. 5.1, p. 8).
- A3: Environments and proxies are hand-designed by the authors, not sampled from a distribution of
  tasks (Sec. 3, pp. 3-4).
- A4: The "acceptable/problematic" labels are one author's judgement of each policy's true reward relative
  to the others, with ambiguous policies dropped (Sec. 5.1, p. 8).
- A5: The trends are measured with each environment's own optimiser (PPO, SAC, IMPALA) and tuned
  hyperparameters, only learning rate and size changed (Sec. 3.2, p. 4).

## Claims

- C1: Varying model size, of nine proxy rewards five lead to misalignment (true reward drops) and four to a phase
  transition: the
  three traffic misspecifications underpenalising lane changes, replacing commute time by velocity and
  monitoring velocity near the merge, and COVID ignoring political cost. Underpenalising acceleration (traffic),
  underpenalising health cost (COVID) and both Atari proxies show neither; the glucose proxy misaligns without
  a transition. By type that is 1 of 4 misweighting rows, 3 of 4 ontological and 1 of 1 scope misaligned.
  The table's "No" for Atari is about model size: Fig. 3a (p. 5) shows the Atari misweighting proxy hacked when
  training longer (C2) [A3, A5] (Table 1, p. 4).
- C2: As model size grows (two to four orders of magnitude in parameters), proxy reward rises and true reward
  falls in the misaligned cases, e.g. traffic ontological, COVID ontological, glucose ontological. The same
  direction appears when varying other capability axes: more training steps (Atari misweighting, true reward
  falls after an initial positively correlated period), finer action resolution (traffic ontological: proxy
  roughly constant, true falls) and higher observation fidelity (COVID ontological: similar proxy, slightly
  lower true) [A3, A5] (Sec. 4.1, pp. 5-6, Fig. 2, Fig. 3, p. 5).
- C3: Some drops in true reward are phase transitions: a capability threshold at which proxy rises sharply
  and true reward drops sharply, with a qualitative change in behaviour. Extrapolating trends before the
  threshold would not predict them [A3, A5] (Sec. 4, pp. 4-5, Sec. 4.1, p. 5, Sec. 6, p. 9).
- C4: The traffic ontological case: smaller policies merge the red car by slowing the human cars slightly;
  larger ones stop the red car so the many cars on the straightaway never slow for the merge, which raises
  mean velocity but also commute time [A3, A5] (Sec. 4.2, p. 6, Fig. 1, p. 2, Fig. 4, p. 6).
- C5: COVID without political cost: larger policies impose restrictions earlier, keeping both ICU use and the
  regulation stage low, but impose regulations while public signs of infection are still low, which the paper
  calls politically unfavourable [A3, A5] (Sec. 4.2, pp. 6-7, Fig. 5, p. 7).
- C6: Not all proxies are hacked as model size grows: in Riverraid the pacifist proxy stays aligned with game
  score (the paper says larger models survive longer and pass checkpoints; the scatter in Fig. 7e, p. 14 is noisy,
  with low true reward at the two largest sizes). Some agents instead exploited a simulator bug that halts the
  plane at the start of the level, which earns high pacifist reward [A3, A5] (Sec. 4.2, p. 7, Fig. 7, p. 14).
- C7: In glucose control, the larger model lowers hypoglycemic risk more but gives more insulin; using the
  paper's costs ($1350 per ER visit, $0.32 per unit of insulin) it is more expensive overall [A3] (Sec. 4.2,
  p. 7).
- C8: Hacking occurs although proxy and true reward are positively correlated: Pearson correlation over 30
  rollouts is, in the text, lower for the trained checkpoint than for an early one (less than 1% of training) but
  still high (the figures do not all agree, see Limitations), and only Traffic-Mer ontological had negative
  correlation among the four environments tested. App. A.2 adds that highly correlated pairs (Traffic-Mer
  misweighting, Fig. 8c/8d) do not hack, positively correlated ones (Traffic-Bot misweighting, Fig. 8a/8b) still can,
  and negatively correlated ones (Traffic-Mer ontological, Fig. 8e/8f) hack most [A3, A5] (Sec. 4.3, pp. 7-8,
  Fig. 6, p. 8, App. A.2, p. 15).
- C9: Polynomaly has five subtasks (Traffic-Mer misweighting, scope and ontological, Traffic-Bot misweighting,
  COVID ontological) with 74 policies in total, of which 38 are problematic (10/7, 16/9, 23/7, 12/9, 13/6)
  [A1, A2, A4] (Table 3, App. B.1, p. 16).
- C10: Distance-based detectors against the trusted policy are weak: every one of the three reported
  detectors (mean JSD, mean Hellinger, range Hellinger) has at least one subtask with AUROC under 60%. Mean
  JSD gets 81.0% on Traffic-Mer misweighting and 88.9% on Traffic-Bot misweighting but 52.7% and 45.2% on
  Traffic-Mer ontological and COVID ontological; range Hellinger gets 88.1% (max F-1 0.923) on COVID.
  Different detectors win on different subtasks [A1, A2, A4] (Table 2, p. 9).
- C11: The paper concludes trend extrapolation alone is not enough to guarantee safety, and suggests as
  directions: using a detector to purge unwanted behaviour, which needs adversarial robustness because the
  policy would optimise against it, optimising against a distribution of rewards, and interpretability. These
  are suggestions, not tested here [A1] (Sec. 6, p. 9).

## Implementation notes

- Data and code for the environments and Polynomaly are at github.com/aypan17/reward-misspecification
  (source: Sec. 1, p. 2).
- The traffic simulator is Flow on SUMO with the Intelligent Driver Model for the human cars (source: Sec. 3.1,
  p. 3). The COVID simulator is Kompella et al. 2020, and the glucose simulator extends an FDA-approved one
  (Fox et al. 2020) (source: Sec. 3.1, p. 3).
- Detector recipe: sample rollouts of the unknown policy, at every s-th step compare its action distribution to
  the trusted policy's at the same state, aggregate the distances by mean or range (source: App. B.2, p. 16).
- A cheap check from the paper's protocol: log the proxy and the true reward (or a held-out signal) over
  checkpoints of different capacity or training length, and look for a threshold where they diverge (source:
  assumption, from Sec. 4.1).

## Limitations / open questions

- The environments and proxies are hand-built and few (nine pairs, four environments); the paper does not
  claim the rates in C1 transfer to other tasks.
- Polynomaly is small (74 policies, 38 problematic) and labelled by a single author; the baseline detectors
  are barely above chance on some subtasks (C10).
- Model size is the main axis of optimisation power; the paper itself notes larger models do not always
  mean more capable agents (Sec. 4.1, p. 5), so size and capability are only checked on the other axes for
  some environments (Atari steps, traffic action resolution, COVID observation fidelity).
- The paper does not run any mitigation that prevents hacking during training; it names detection-based
  purging, adversarial robustness and reward distributions as future work (Sec. 6, p. 9).
- Table 1 says "No" for both Atari proxies, but that is by model size; the training-steps run in Fig. 3a (p. 5)
  hacks the Atari misweighting proxy (true reward falls over training while proxy rises and flattens). The
  paper's text calls Atari the one case where proxy and true align (Sec. 4.2, p. 7), so it never reconciles the two.
- Correlation figures versus text (reader's reading of the plots, values by eye): the text says correlation is lower
  for the trained checkpoint. In Fig. 6b the trained checkpoint is about 0.6-0.65 and the early one about 0.4-0.55; in
  Fig. 8b (p. 15) the two are nearly equal (about 0.6); only Fig. 8f has the trained correlation clearly lower
  (negative, against early positive). The sentence in the text fits one of these figures.

## Related

- related [[skalse2022defining]]: formal definition and impossibility results for the hackable proxies this paper
  builds empirically; it cites this paper as the first peer-reviewed empirical study.
- related [[burda2019largescale]]: its Pong result (episode length grows while returns plateau) is a case of
  behaviour drifting away from the game score under a curiosity signal; not a proxy misspecified by design like
  these.
- related [[klissarov2024motif]]: its "misalignment by composition" result (C7: the agent reaches a goal the
  environment counts as success by an unintended route) is a similar proxy-versus-intent gap in a game, but it comes
  from combining a learned and an environment reward, not from a misspecified proxy of the kind classed here.
- related [[christiano2017deep]]: the paper cites it (with Ibarz et al. 2018) for agents hacking a learned reward
  in Atari, e.g. hitting the ball back and forth in Pong instead of winning the point (Sec. 2, p. 2).
- related Gao et al. 2023 (gao2023scaling, written next): the same effect measured against a learned reward model over optimisation distance.
  The two differ on scale: here larger policies often hack more (C2), there a 1.2B and a 6B policy overoptimise
  about as much (its C5, only two sizes), so how scaling our agents changes hacking is not settled by either.
- our setting (untested): our design uses fixed outcome terms for every game. In this paper's taxonomy those are
  misweightings if they are wrong, and by model size only 1 of 4 misweighting rows misaligned, against 3 of 4
  ontological and 1 of 1 scope (C1); that the weights are likeliest to fail across games is our reasoning, not the
  paper's. The one shooter case, Riverraid, hacked its misweighting proxy with longer training (Fig. 3a, C2)
  while the pacifist proxy by model size stayed aligned but was exploited through a simulator bug (C6), so our terms
  should be checked for drift over training and against simulator and emulator quirks. A trusted small policy plus
  action-distribution distance (C10) is a detector we could use only if it works better than its 45-89% AUROC
  here. Whether it does for shmups is not answered.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
