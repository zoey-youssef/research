---
id: muslimani2025alignment
title: "Towards Improving Reward Design in RL: A Reward Alignment Metric for RL Practitioners"
authors: [Calarina Muslimani, Kerrick Johnstonbaugh, Suyog Chandramouli, Serena Booth, W. Bradley Knox, Matthew E. Taylor]
year: 2025
venue: Reinforcement Learning Journal 2025
url: https://arxiv.org/abs/2503.05996
arxiv: 2503.05996
doi:
pdf_sha256: 2540525eb08fe80586b7a00abadade14dffc7571fdf6de4e37eb858feb806aa6
tags: [reward-design, reward-evaluation, preference-ordering, kendall-tau, potential-based-shaping, user-study]
area: rl-algorithms
area2:
status: read
read: 2026-12-21
---

# Towards Improving Reward Design in RL: A Reward Alignment Metric for RL Practitioners

<!-- Read: arXiv v2 (2025-07-24), all 26 pages with the supplement, which the paper says was not
necessarily peer reviewed (p. 16). -->

## TL;DR

Scores a reward and discount by how well its ranking of trajectories matches a person's (Kendall's
tau-b). In an 11-person study on a 4x4 gridworld, showing the score helped people pick the better of
two rewards (0.93-0.96 right against 0.66); the "expert" ranking came from the task metric itself.

## Problem

There is no standard way to tell whether a reward says what a stakeholder wants. Training and watching
is costly and can tune the reward to one learner; reward distances need a ground-truth reward; other
checks give only yes or no (Sec. 1, p. 3).

## Method

### Setup

- Input: a person's preferences over pairs of trajectories, or of distributions over trajectories, and
  a candidate (r, γ). The ranking may be partial (Sec. 4.1, pp. 6-7).
- The reward side ranks each pair by expected discounted return (Def. in Sec. 3, Eq. 3.2, p. 5).

### Architecture and sizes

- σ_TAC = (P - Q) / sqrt((P+Q+X0)(P+Q+Y0)): P concordant and Q discordant pairs, X0 and Y0 pairs tied
  only under the reward or only under the person; from -1 to 1 (Eq. 4.1, p. 6).
- Trajectories should behave differently; the study took 12 from partly trained Q-learning agents, 4
  each with returns in [1,30), [30,60) and 60 or more, from one fixed start state (Sec. 4.3, pp. 9-10,
  App. A.1, p. 16).

### Objective

- none

### Training and compute

- Study testbed: Hungry-Thirsty, a 4x4 gridworld, episodes cut at 200 steps, reward a value for each
  of the 4 hunger and thirst combinations; the metric is steps not hungry (Sec. 5, p. 10, App. D, p. 25).
- A reward's performance: Q-learning, SARSA and Expected SARSA agents over a grid of learning rate
  and epsilon, 10 seeds, 10000 episodes, γ 0.99 (Sec. 5, p. 11, Table 3, p. 17).
- Study: 11 self-described RL practitioners, within subjects, about 90 minutes, 3 conditions: reward
  only; plus σ_TAC; plus σ_TAC and a plot of the two rankings. 4 pairwise choices each (Sec. 5, pp. 10-11,
  Table 4, p. 21).

### Design choices

- Rank correlation over pairs rather than yes-or-no alignment, so that rewards with the same optimal
  policy but different orders of the rest differ, which the authors argue matters for online RL
  (Sec. 1, p. 3).
- Compare distributions that share a start-state distribution, for invariance to shaping (C2).
- Sample diverse behaviour, since trajectories from one region hide misalignment elsewhere (Sec. 4.3, p. 9).

## Assumptions

- A1: The person's preferences are transitive (Sec. 4.1, p. 6).
- A2: Those preferences are what the person truly wants; if not, the score can mislead
  (p. 14).
- A3: The setting is infinite-horizon with discounted returns (Thm. 4.5, Thm. 4.6, p. 9).
- A4: The two sides of every compared pair share one start-state distribution (Thm. 4.5, p. 9).
- A5: The ranking that stands for the person's preferences, in the study and in the subset test, was
  made from the task's evaluation metric, not by a person (Sec. 5, p. 10, App. A.2, p. 16).
- A6: The domain is Hungry-Thirsty with tabular learners (Sec. 5, pp. 10-11).

## Claims

- C1: σ_TAC needs no ground-truth reward, only preferences over trajectory distributions, and measures
  the degree of agreement, not just its presence [A1] (Sec. 4.1, p. 6, Table 1, p. 4).
- C2: σ_TAC is unchanged by any potential-based shaping if and only if the two sides of each compared
  pair share a start-state distribution [A3, A4] (Thm. 4.5, p. 9).
- C3: σ_TAC is unchanged by positive linear transformations of the reward [A3] (Thm. 4.6, p. 9,
  App. C, pp. 24-25).
- C4: In Hungry-Thirsty, Kendall's tau between σ_TAC from smaller trajectory sets and σ_TAC from
  1200 trajectories is 0.795 (standard deviation 0.131) for 10, 0.828 (0.105) for 12, 0.930 (0.036)
  for 25, 0.979 (0.009) for 100 and 0.992 (0.005) for 500, over 54 rewards and 50 draws. The sets were
  not random games: they came from partly trained agents with one fixed start state, drawn equally
  from low, medium and high return groups [A5, A6] (Table 2, p. 17, App. A.1, App. A.2, p. 16).
- C5: For 11 people, overall NASA-TLX workload on a 1-7 scale was 1.97 with σ_TAC and 1.83 with σ_TAC
  and the plot, against 3.19 with the reward only (p = 0.003 and 0.02); the paper calls this a 1.5x
  reduction [A5, A6] (Sec. 5, p. 11, Sec. 6, p. 12).
- C6: The share of choices that picked the reward giving better trained policies was 0.93 with σ_TAC
  and 0.96 with the plot too, against 0.66 with the reward only (p = 0.01 and 0.008), 11 people; the
  abstract gives this as a 41% higher success rate [A5, A6] (Abstract, p. 2, Sec. 6, p. 12,
  Fig. 5, p. 13).
- C7: With the reward only, 6 of the 11 participants chose no better than chance [A5, A6]
  (Sec. 6, p. 12, Fig. 5, p. 13).
- C8: Mean selection time was 661 s with the reward only, 334 s with σ_TAC and 393 s with the plot too;
  the differences were not significant after Bonferroni correction (p = 0.04 and 0.07), and the time
  to produce the ranking is not counted [A5, A6] (Sec. 6, p. 12).
- C9: All participants said an alignment condition made deciding easier, 91% that it improved their
  understanding and lowered mental demand, and 82% that it gave the most useful information (each p
  at most 0.009); the abstract words the last as the metric being preferred by 82% of users [A5, A6]
  (Abstract, p. 2, Sec. 6, p. 12, Fig. 4, p. 13).

## Implementation notes

- Ties are handled by the tau-b form; a pair the person did not rank is left out (source: Sec. 4.1, pp. 6-7).
- The same formula compares two (reward, discount) pairs with each other (source: Sec. 4.1, p. 7).
- Episodic tasks that end at different times are outside the theorems: adding a constant to every step
  then changes returns by different amounts, so check C3 does not carry over (source: assumption; the
  proof uses the sum to infinity, App. C, p. 25).

## Limitations / open questions

- One small gridworld and 11 participants (Sec. 5, p. 10).
- The "expert" ranking and the success measure share the same evaluation metric, so the test favours
  the score; it doesn't show how it does with a real person's ranking. The measure itself is the final
  return and area under the curve of trained agents (reader's observation on Sec. 5, pp. 10-11).
- Not everyone gained: participants 1 to 3 were right every time with the reward only, and 1 and 3
  fell to 0.75 with σ_TAC alone (Sec. 6, p. 12, Fig. 5b, p. 13).
- Internal inconsistency: App. A.1 says 12 trajectories and lists 11 returns (p. 16).
- Reader's count of Table 4 (p. 21): 12 reward pairs; in 11 of them the first reward's mean final
  return is about 30 to 52 and the other's about 1.1 to 1.6, so most choices were between a working and
  a failing reward. The standard deviations are about as large as the better means.
- Internal inconsistency: 3.19 against 1.97 and 1.83 is a ratio of 1.6 to 1.7, not the stated 1.5
  (Sec. 6, p. 12).
- Internal inconsistency: the epsilon grid is {0.01, 0.05, 0.15} in Sec. 5 (p. 11) and {0.05, 0.10,
  0.15} in Table 3 (p. 17).
- Two participants saw an earlier interface with somewhat different reward pairs (App. B, p. 21).
- The method is for choosing among given rewards; designing from scratch is future work (Sec. 7, p. 13).

## Related

- related [[knox2023reward]]: a graded score for the kind of preference-order mismatch that paper's
  second check looks for; this paper says it builds on a later account by Knox and MacGlashan (2024),
  and cites the driving study as an investigation of reward design (Sec. 2, p. 4).
- related [[ng1999policy]]: proves when the score is unchanged by the potential-based shaping defined there.
- related [[skalse2022defining]]: its claim C11 recalls the same telescoping of a fixed potential, there stated through
  policy returns; that paper's hackability is a different, formal notion of two rewards disagreeing.
- related [[christiano2017deep]]: also uses preferences over trajectories, to fit a reward and not to score one.
- related [[pan2022effects]]: cited for agents exploiting shortcuts in a shaped reward.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
