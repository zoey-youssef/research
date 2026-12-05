---
id: bellemare2016increasing
title: "Increasing the Action Gap: New Operators for Reinforcement Learning"
authors: [Marc G. Bellemare, Georg Ostrovski, Arthur Guez, Philip S. Thomas, Rémi Munos]
year: 2016
venue: AAAI 2016 (read as arXiv v1)
url: https://arxiv.org/abs/1512.04860
arxiv: 1512.04860
doi:
pdf_sha256: 5adc6a154fda152e25bb2b16bf646e5bf268b013b021bc3a1ebe33137d0d9a83
tags: [action-gap, advantage-learning, bellman-operator, q-learning, dqn, atari, overestimation]
area: rl-algorithms
area2:
status: read
read: 2026-12-05
---

# Increasing the Action Gap: New Operators for Reinforcement Learning

## TL;DR

Operators that lower suboptimal Q-values keep the optimal policy and widen the action gap. Swapping
only DQN's learning rule for advantage or persistent advantage learning is statistically better on 37
and 35 of 60 Atari games (paired t-test, 99%; sticky actions).

## Problem

The Bellman operator's values for suboptimal actions describe non-stationary policies, and where
the action gap is small, approximation or estimation error can flip the greedy action (Sec. 1,
p. 1; pp. 2-3).

## Method

- Bellman operator: TQ(x,a) = R(x,a) + gamma E max_b Q(x',b) (Eq. 1, p. 2).
- Optimality-preserving: max_a Q_k(x,a) converges to V*(x) and suboptimal actions stay below it.
  Gap-increasing: liminf [V_k(x) - Q_k(x,a)] >= V*(x) - Q*(x,a) (Def. 1 and 2, Eq. 6, p. 3).
- Consistent operator: on a self-transition x' = x, bootstrap from Q(x,a) (the same action) in
  place of max_b (Eq. 5, p. 3). Also defined over aggregation schemes (Eq. 8, p. 3) and, for
  Q-value interpolation, as the min of the interpolated Bellman and consistent updates (Eq. 10,
  p. 4).
- Theorem 1: any T' with TQ - alpha [V(x) - Q(x,a)] <= T'Q <= TQ, alpha in [0,1), is
  optimality-preserving and gap-increasing (p. 5; proof App., pp. 9-10).
- Advantage learning (AL): T_AL Q = TQ - alpha [V(x) - Q(x,a)], after Baird's operator (p. 6).
- Persistent AL (PAL): max{T_AL Q, R + gamma E Q(x',a)} (p. 6).
- Lazy operator: keeps Q(x,a) when Q <= TQ <= alpha V + (1 - alpha) Q, else TQ (p. 6).
- DQN form: Delta_AL = Delta - alpha [V(x) - Q(x,a)];
  Delta_PAL = max{Delta_AL, Delta - alpha [V(x') - Q(x',a)]}, Delta the DQN TD error (p. 6). Note
  that alpha weights the persistent term here, "compare with" T_PAL (p. 6).
- Atari settings (p. 6, p. 11): Stochastic Minimal (sticky actions p = 0.25 per frame, no life
  signal, minimal action set, 100M frames, 10 trials on the 55 non-tuning games); Original DQN
  (deterministic controls, life loss ends the episode, 200M frames, 3 trials).

**Table 1** (p. 12), Original DQN setting (p. 11): raw scores, 60 games, "highest performance achieved" per operator, no random
or human scores, so human-normalised means or medians can't be computed from this paper. Reader's
recount of all 60 rows: times best (ties counted for each) Bellman 12, AL 21, PAL 31, as printed;
AL above Bellman on 45 games (2 ties, 13 below), PAL above Bellman on 42 (2 ties, 16 below), PAL
above AL on 35 (2 ties, 23 below). Video Pinball: Bellman 611840.72, AL 543504.00, PAL 542052.00.

## Assumptions

- A1: finite action space, bounded rewards, discount gamma < 1 (p. 2)
- A2: Q-functions are represented exactly (tabular), with the operator applied repeatedly (p. 5)
- A3: for the consistent operator to increase the gap, the transition graph has direct self-loops
  (p. 3)
- A4: a DQN agent on Atari 2600 through ALE, acting every four frames, one agent per game, with the
  correction terms computed from the target network (p. 6, p. 11, p. 13)
- A5: alpha chosen on five games (Asterix, Beam Rider, Pong, Seaquest, Space Invaders) and then
  held fixed (reader's inference, p. 13)
- A6: bicycle domain with multilinear interpolation on a coarse grid, value iteration with sampled
  next states, modified reward, gamma 0.99 (p. 4, pp. 10-11)
- A7: Stochastic Minimal setting: sticky actions (p = 0.25 per frame), no life signal, per-game
  minimal action set, 100M frames, 10 trials on the 55 non-tuning games (p. 6, p. 11)
- A8: Original DQN setting: deterministic controls, a lost life ends the episode, 200M frames,
  3 trials (p. 6, p. 11)

## Claims

- C1: The consistent Bellman operator is optimality-preserving and, with direct self-loops,
  gap-increasing; so is its Q-value interpolation form [A1, A2, A3] (pp. 3-5)
- C2: Any operator satisfying Theorem 1's two bounds with alpha in [0,1) is optimality-preserving
  and gap-increasing, without needing to be a contraction or to have a fixed point [A1, A2]
  (Thm. 1, p. 5)
- C3: Violating either bound (above TQ, or below TQ minus the full gap) allows a single-state MDP
  where the optimal value is not recovered; alpha = 1 is left open [A1, A2] (p. 5)
- C4: Advantage learning with alpha in [0,1) converges to a unique value limit V_AL = V*
  [A1, A2] (p. 6)
- C5: On the bicycle domain, greedy policies from the consistent operator stop falling and reach the
  goal after fewer value-iteration steps than the Bellman operator's, which initially circle the
  goal [A6] (Fig. 3, pp. 4-5)
- C6: On the bicycle domain, AL and PAL (alpha 0.1) also outperform the Bellman operator, though
  slightly less stably on the 8-per-dimension grid [A6] (Fig. 6, p. 11)
- C7: In the Stochastic Minimal setting, AL and PAL are statistically better than DQN (paired
  t-test, 99% CI) on 37 and 35 of 60 games, and each is worse on one [A4, A5, A7] (p. 6)
- C8: PAL is statistically better than AL on 16 games and worse on 6 [A4, A5, A7] (p. 6)
- C9: In the Original DQN setting, the score improvement over DQN is 8.4% (AL) and 9.1% (PAL) at
  the median and 27.0% and 32.5% on average [A4, A5, A8] (p. 6)
- C10: On one Space Invaders trajectory from a trained DQN, the AL and PAL Q-functions have much
  larger action gaps and lower value estimates than DQN's [A4, A5, A8] (Fig. 5, p. 7)
- C11: Hypothesis, not tested: the lower values reflect reduced max-operator overestimation, as
  with Double Q-learning, since that bias is strongest when Q-values are close [A4] (p. 7)
- C12: The operators do worse when the correction term is computed from the online (policy) network
  instead of the target network [A4, A5] (p. 13)

## Implementation notes

- The correction term uses the target network, updated every 10,000 time steps (source: p. 13)
- alpha was swept over 0, 0.1, 0.3, 0.5, 0.7, 0.9, 1.0 and picked by hand by highest score; the
  chosen Atari values are not stated in this PDF (source: p. 13, Fig. 7, p. 14)
- The sweep used the Original DQN setting (source: p. 13)
- Network and other DQN settings follow DQN (source: [[mnih2015human]])
- The bicycle runs average value iteration with step eta = 0.1 and one next-state sample
  (source: p. 11)
- Licence: arXiv non-exclusive distribution licence; this note paraphrases and quotes numbers only
  (source: https://arxiv.org/abs/1512.04860)

## Limitations / open questions

- Under approximation the new operators are in general not contractions, and Theorem 1's guarantees
  assume exact representation (p. 5).
- With several optimal actions only one of them is guaranteed to be valued correctly (footnote 3,
  p. 5).
- Left open by the authors: weaker conditions than Theorem 1, statistical efficiency, and whether a
  best optimality-preserving operator exists (p. 7).
- The formula behind C9's percentages is not given. Reader's check on Table 1 (relative raw-score
  change (X - Bellman)/|Bellman|, 58 games with non-zero Bellman score) gives median 15.0% / 23.4%
  and mean 33.7% / 42.9% for AL / PAL, which does not reproduce them.
- Table 1 reports the highest score achieved, and the Original DQN setting has 3 trials (p. 11,
  p. 12).
- Internal inconsistencies: the trajectory experiment is "Figure 4" in the appendix (p. 13) but
  Fig. 5 in the main text; the contraction remark cites operator (7) (p. 5), apparently meaning the
  consistent operator (8) (reader's reading).

## Related

- uses [[mnih2015human]]: the DQN architecture and baseline, changing only the learning rule.
- related [[vanhasselt2016double]]: cited for DQN's instability and lower values under Double
  Q-learning; C11 hypothesises the same bias reduction.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
