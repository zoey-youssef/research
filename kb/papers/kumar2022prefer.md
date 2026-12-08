---
id: kumar2022prefer
title: When Should We Prefer Offline Reinforcement Learning Over Behavioral Cloning?
authors: [Aviral Kumar, Joey Hong, Anikait Singh, Sergey Levine]
year: 2022
venue: ICLR 2022 (arXiv v1 read)
url: https://arxiv.org/abs/2204.05618
arxiv: 2204.05618
doi:
pdf_sha256: 4b203b051bd037dbf426e420e3b3d7d4982ea6df366ec39e8533a026a2109e16
tags: [offline-rl, behaviour-cloning, theory, cql, atari, sparse-reward]
area: offline-in-context-rl
area2: rl-algorithms
status: read
read: 2026-12-08
---

# When Should We Prefer Offline Reinforcement Learning Over Behavioral Cloning?

## TL;DR

Bounds and experiments on when offline RL beats BC: with few "critical" states, or with noisy-expert
data on long horizons, offline RL can win even against BC on the same amount of expert data. Tuned
CQL beats BC on many but not all sparse-reward tasks; untuned CQL on expert data often does not.

## Problem

Offline RL clearly helps on highly suboptimal data, but whether it beats supervised imitation when
the data looks like demonstrations was unclear; earlier empirical studies disagreed (Sec. 1,
Sec. 2, pp. 1-2).

## Method

### Setup

- Infinite-horizon discounted MDP, effective horizon H = 1/(1-gamma); dataset of N transitions
  drawn i.i.d. from mu(s,a); suboptimality is the expected return gap to the optimal policy
  (Eq. 1, Sec. 3, p. 3).
- Empirical domains: 10x10 gridworlds (10% action noise, sparse reward), D4RL AntMaze and Adroit,
  simulated WidowX drawer-and-grasp manipulation from images, and 7 sticky-action Atari games
  (Asterix, Breakout, Seaquest, Pong, SpaceInvaders, Q*bert, Enduro) (Sec. 5, p. 9, App. E,
  pp. 32-34).

### Architecture and sizes

- Theory: BC copies the empirical dataset action frequencies and acts uniformly on unseen states;
  conservative offline RL is value iteration minus a Bernstein-style count bonus; a
  policy-constraint variant is in the appendix (Sec. 4.1, pp. 3-4, Eq. 2, Alg. 1, Alg. 2, p. 16).
- Practice: CQL as the offline RL method, one-step policy improvement (BC-PI, SARSA Q then
  advantage weighting) as the reward-aware BC (Sec. 5, pp. 9-10, App. F, p. 36).
- BC networks: AntMaze MLP of 3 or 6 layers of 256 (picked by online performance); Adroit Gaussian
  policy (256 x 4) with dropout 0.2; Atari and manipulation an IMPALA ResNet without layer norm
  (App. F, p. 36).

### Objective

- CQL tuned "offline": Q-trend diagnostics decide whether to add dropout (overfitting, Adroit) or
  the DR3 regulariser (underfitting, AntMaze and Atari), and the checkpoint is picked from the Q
  curve (Sec. 5, p. 9, App. F, pp. 35-36).

### Training and compute

- Data: Atari expert = DQN-replay buffer 49 (1M samples); noisy-expert = 0.5M from buffer 49 plus
  0.5M sampled from the first 5 buffers. AntMaze 500k transitions from scripted policies.
  Manipulation 5000 trajectories per task per quality (expert: only successes; noisy: about
  40-50% drawer success, 70% grasp, 70% placing) (App. E, pp. 33-35).
- CQL alpha: 0.1 on Atari, 1.0 on manipulation, and for AntMaze and Adroit the smallest of
  {0.01, 0.1, 0.5, 1, 5, 10, 20} without eventually diverging Q-values; Q lr 3e-4, policy lr 1e-4
  (App. F, p. 35).
- Hardware, wall-clock time and batch size: not stated.

### Design choices

- Offline tuning of CQL rather than defaults: it is what changes the expert-data comparison (C10,
  C11); no ablation separates dropout, DR3 and checkpoint selection.
- Dropout p = 0.4 chosen among {0.1, 0.2, 0.4} by the Q trend; DR3 weight 0.03, not tuned
  (App. F, pp. 35-36).
- BC is reported at its best checkpoint, which the paper calls an unfair advantage to BC (Sec. 5,
  p. 9).

## Assumptions

- A1: The dataset is i.i.d. from mu(s,a), with finite concentrability C*, the largest ratio of the
  optimal policy's occupancy to mu (Sec. 3, p. 3).
- A2: The discounted return of every trajectory is at most 1, as with a single success signal
  (Sec. 3, p. 3).
- A3: The theory is tabular, with no function approximation or generalisation to unseen states
  (Sec. 6, p. 10).
- A4: Critical states are rare: any policy spends at most p_c = 1/H of its occupancy in them, other
  states having many near-optimal actions (Sec. 4.2, pp. 5-6).
- A5: The dataset covers the optimal policy: mu(s,a) >= b wherever the optimal occupancy is at
  least b/H, with b in [log H / N, 1) (Sec. 4.3, p. 7).
- A6: Experiments use sparse rewards whose trajectory return is much smaller than the horizon
  (Sec. 5, p. 9).
- A7: CQL hyperparameters, regularisers and checkpoint are tuned by the offline workflow, and BC
  is reported at its best checkpoint (Sec. 5, p. 9, App. F, pp. 35-36).
- A8: Expert data come from a scripted policy (AntMaze, manipulation), human demonstrations
  (Adroit) or a late DQN buffer (Atari); noisy-expert data from noisy scripted policies or early
  replay buffers (Sec. 5, p. 9, App. E, pp. 33-35).

## Claims

- C1: BC's suboptimality is at most about (C* - 1)H/2 + |S|H·iota/N (iota polylogarithmic), so
  data that is not from the optimal policy costs a term that does not vanish with N [A1, A2, A3]
  (Thm. 4.1, p. 4).
- C2: A conservative (lower-confidence-bound) offline RL algorithm attains suboptimality at most
  about sqrt(C*|S|H·iota/N) + C*|S|H·iota/N [A1, A2, A3] (Thm. 4.2, p. 4).
- C3: With pure expert data (C* = 1) every offline learner has worst-case suboptimality at least
  about |S|H/N, which BC attains, so without further structure offline RL and BC do equally
  poorly [A1, A2, A3] (Thm. 4.3, p. 5).
- C4: With C* = 1 + O(1/N), full state coverage matching the optimal state marginal, at least n0
  samples of every state-action, and few critical states, a policy-constraint offline RL algorithm
  has suboptimality no worse than BC's; extending this to other offline RL algorithms is a
  conjecture [A1, A2, A3, A4] (Sec. 4.2, p. 6, App. B.3, pp. 23-26).
- C5: Under the coverage condition, conservative offline RL on noisy suboptimal data attains
  suboptimality O(sqrt(H)) in the horizon (taking b about sqrt(H)/N), against O(H) for BC on the
  same amount of expert data [A1, A2, A3, A5] (Sec. 4.3, p. 7).
- C6: Filtered BC (the top fraction of trajectories) has a worse bound than BC when C* = 1; on
  suboptimal data it can beat BC but still carries O(H) suboptimality, where offline RL can reach
  O(sqrt(H)) [A1, A2, A3, A5] (Sec. 4.4, p. 8).
- C7: Under the coverage condition and a softmax policy, k steps of advantage-weighted policy
  improvement beat one step by a lower-bounded margin, growing with the horizon (k = O(H)) when the
  behaviour policy is highly suboptimal; the paper expects this where trajectories can be
  stitched [A1, A3, A5] (Thm. 4.4, Sec. 4.4, p. 8, App. B.5, pp. 27-28).
- C8: Gridworlds: BC is best when C* = 1, conservative and policy-constraint offline RL are much
  better when C* > 1 (initial state distribution changed), and one-step BC-PI beats BC there but
  not full offline RL [A6] (Fig. 3, Sec. 5, pp. 8-9).
- C9: Gridworld "Multiple Critical" with data interpolated toward a random policy: offline RL does
  much better than all BC methods, and multi-step BC-PI beats one-step on noisy data [A6]
  (Fig. 3, pp. 8-9).
- C10: Table 1 (3 seeds, success rates, expert data): untuned ("naive") CQL is below BC on 9 of
  the 11 AntMaze, manipulation and Adroit tasks, above on close-open-grasp and tied on
  relocate-human; the paper's summary is comparable or worse [A6, A8] (Table 1, p. 10).
- C11: Table 1, tuned CQL vs BC at its best checkpoint, expert data: CQL is higher on 8 of 11
  tasks: AntMaze medium 55.9% vs 53.2%, medium diverse-start 67.0% vs 55.2%, large diverse-start
  5.1% (±6.9) vs 1.3%; pick-place-open-grasp 23.5% vs 14.5%, close-open-grasp 49.7% vs 17.4%, open-grasp
  51.9% vs 33.2%; hammer-human 78.1% vs 71.0%, pen-human 74.1% vs 73.0%. BC is higher on AntMaze
  large (4.83% vs 0.0%) and door-human (86.3% vs 79.1%); relocate-human is 0 for both
  [A6, A7, A8] (Table 1, p. 10).
- C12: AntMaze with diverse initial states (so C* is not 1 although the behaviour policy is the
  same expert): tuned CQL does better than BC, whereas on the large maze with the default start BC
  is better [A6, A7, A8] (Table 1, Sec. 5, pp. 9-10).
- C13: Table 2, simulated image-based manipulation (seed count not stated): CQL on noisy-expert data vs BC on the same amount of expert data
  scores 85.7% vs 14.5% (pick-place-open-grasp), 90.3% vs 17.4% (close-open-grasp) and 92.4% vs 33.2%
  (open-grasp), also above CQL on expert data only [A6, A8] (Table 2, p. 9).
- C14: Atari (7 sticky-action games, expert = 1M samples from the last DQN-replay buffer, seed count and
  normalisation reference points not stated): naive CQL is
  comparable to BC, tuned CQL (DR3) is better in aggregate (median, IQM, mean, optimality gap);
  per game tuned CQL beats BC on 5 of 7, BC winning Pong (109.78 vs 105.84) and Q*bert (121.48 vs
  98.52) [A6, A7, A8] (Fig. 4, Table 3, p. 10, p. 35).
- C15: Atari: CQL on noisy-expert data (half expert, half early-buffer samples, equal total size)
  significantly outperforms BC on expert data in the aggregate metrics [A6, A8] (Fig. 4, p. 10,
  p. 35).
- C16: The paper states the gap in favour of offline RL on noisy-expert data grows with horizon:
  open-grasp (H = 40), pick-place-open-grasp (H = 80), Atari (H = 27000) [A5, A6, A8] (Sec. 5, p. 10).
- C17: Atari noisy-expert data (1M samples, 7 games, seed count not stated): BC-PI, with its temperature tuned using online rollouts, is
  significantly worse than CQL in aggregate; per game (Table 4) CQL is higher on 5 of 7, BC-PI on
  Pong (100.03 vs 94.48) and Q*bert (106.06 vs 88.72) [A6, A8] (Fig. 4, Table 4, p. 10,
  p. 35).
- C18: Practitioner guidance: if many states along a trajectory allow several good actions or easy
  recovery, or the data is (or can be made) noisy-expert, offline RL should be preferred, or at
  least tried, over collecting expert data and running BC [A4, A5] (App. D.3, p. 32).

## Implementation notes

- Atari scores are normalised returns in percent; the reference points are not stated
  (source: App. F, p. 36).
- Figure 4 IQM, read from the chart and approximate: BC-PI noisy about 0.6, BC expert 0.7, naive
  CQL 0.75, tuned CQL 0.87, CQL noisy 1.0 (source: Fig. 4, p. 10).
- CQL alpha picked as the smallest value not causing eventual Q divergence over 1M steps
  (source: App. F, p. 35).
- Adroit rewards are binarised at per-task thresholds: hammer 70, door 9, pen 47, relocate 18, on
  the D4RL dense reward, using the longhorizon environments (source: Eq. 16-19, App. E.4,
  p. 34).
- BC-PI: temperature from {0.005 to 3.0} and advantage clipping; best was 0.005 with clipping to
  [-10, 2], one setting for all games (source: App. F, p. 36).
- Seed counts for Tables 2-4 and the Atari aggregates are not stated (source: Table 1, p. 10 gives
  3 seeds for itself only).

## Limitations / open questions

- No function approximation in the theory; other real-world data distributions are open; the paper
  studies only cases where offline RL is expected to win, not where BC should (Sec. 6, p. 10).
- Offline tuning does not solve all tuning issues, and naive offline RL generally does worse than
  BC without it (Sec. 5, p. 9).
- The critical-state result is proved for one policy-constraint algorithm under full coverage
  (Sec. 4.2, p. 6); the appendix states it as Theorem B.1 for "conservative" offline RL (p. 24).
- Conditions on critical-state volume and coverage are hard to check in practice (App. D.3, p. 32).
- Reader's observations: in Fig. 3 left, conservative offline RL is below BC on Cliffwalk; in Fig. 3
  right the offline RL curves stay roughly flat (about 0.68-0.70) while BC drops off the axis, so
  the "improves with noise" reading is of the gap (Fig. 3, p. 9).
- Reader's observation: in Fig. 3 right, multi-step BC-PI stays within about 0.03 of the offline RL
  curves, so "much better than all BC methods" is strongest against plain BC (Fig. 3, p. 9).
- Reader's observation: Atari rewards are used unmodified, so the bounded-return condition of the
  theory is assumed rather than shown for them (App. E.5, p. 34).
- Inconsistency: App. F says BC-PI attains 118% normalized return on Q*bert, 78% on Enduro and
  31.7% on SpaceInvaders (p. 36), but Table 4 gives 106.06, 68.56 and 31.45 (p. 35).
- Reader's observation: the noisy-data buffers are given both as "buffers 0-5" and "the first 5"
  (App. E, p. 35).
- Reader's observation: on manipulation the noisy-minus-expert gap is 59.2 points for open-grasp
  (H = 40) and 71.2 for pick-place-open-grasp (H = 80), and Atari uses another metric, so C16 rests on little
  (Table 2, p. 9).

## Related

- uses [[kumar2020conservative]]: CQL is the offline RL method evaluated (Sec. 5, p. 9).
- uses [[agarwal2020optimistic]]: Atari data are DQN-replay buffers (App. E.5, p. 34).
- related [[chen2021decision]]: cited as filtered ("percentile") BC, a generalised BC the theory
  compares with (Sec. 4.4, p. 7).
- related [[mediratta2024generalization]]: on Procgen new levels BC beats offline RL even with
  mixed data ([[mediratta2024generalization#C3]]), while on a single level offline RL on mixed
  data is comparable or better ([[mediratta2024generalization#C4]]).
- related [[munos2003error]]: one of the error-propagation analyses with concentrability
  coefficients that the theory builds on (Sec. 2, p. 2).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
