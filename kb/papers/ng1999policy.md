---
id: ng1999policy
title: "Policy invariance under reward transformations: Theory and application to reward shaping"
authors: [Andrew Y. Ng, Daishi Harada, Stuart Russell]
year: 1999
venue: ICML 1999 conference
url: https://people.eecs.berkeley.edu/~pabbeel/cs287-fa09/readings/NgHaradaRussell-shaping-ICML1999.pdf
arxiv:
doi:
pdf_sha256: e83f9d13b8c5415d78a187a0b9000c5ab6aa90f3029d5c957f5c46caaabed207
tags: [reward-shaping, potential-based, policy-invariance, theory]
area: rl-algorithms
area2: exploration
status: read
read: 2026-12-21
---

# Policy invariance under reward transformations: Theory and application to reward shaping

<!-- Read from the Berkeley-hosted copy of the ICML 1999 paper (10 pages). Its text layer is
unusable (garbled font encoding), so it was read from page images. -->

## TL;DR

Proves that adding a shaping reward γΦ(s') − Φ(s) to an MDP leaves its optimal policies
unchanged, and that without prior knowledge of the MDP this form is also necessary. Two toy
grid-world demos show distance-based and subgoal-based potentials cutting learning time.

## Problem

Reward shaping adds extra training rewards to guide an RL agent, but it can mislead it: in two
reported cases a bicycle agent rode in tiny circles near the start to collect "progress" reward,
and a soccer robot "vibrated" next to the ball to collect touch reward (Sec. 1, p. 2). The paper asks
which shaping functions are guaranteed not to change the optimal policy of the original MDP.

## Method

### Setup

- A finite-state MDP M = (S, A, T, γ, R); learning is done in M' = (S, A, T, γ, R + F) with a
  bounded shaping function F : S × A × S → ℝ. Both MDPs share states, actions and transitions, so
  any algorithm can be run on M' by adding F to the observed rewards (Sec. 2.1-2.2, pp. 2-3).
- Undiscounted MDPs (γ = 1) need an absorbing state s0 and proper policies (Sec. 2.1, p. 3).
- Question: for which F is an optimal policy of M' also optimal in M? (Sec. 2.2, p. 4).

### Architecture and sizes

- Potential-based shaping: F(s,a,s') = γΦ(s') − Φ(s) for some Φ : S → ℝ (Eq. 2, Thm. 1, p. 4).
- Corollary 2: with Φ(s0) = 0 when γ = 1, Q*_M'(s,a) = Q*_M(s,a) − Φ(s) and
  V*_M'(s) = V*_M(s) − Φ(s) (Eq. 3-4, p. 5). Choosing Φ = V*_M makes V*_M' ≡ 0 (p. 6).
- Experimental learner: Sarsa, 0.10-greedy, learning rate 0.02 (footnote 4, p. 7).

### Objective

- No new training objective: F is added to the reward. The paper's results concern which F
  preserves optimal policies (Thm. 1, p. 4).

### Training and compute

- Grid-world runs are averages over 40 independent runs; trial axes extend to 500 trials for the
  10×10 and 50×50 worlds and 800 for the subgoal world (Fig. 1, Fig. 2b, pp. 6-7). No compute is
  reported.

### Design choices

- Potential-based form, because it removes reward cycles: for the undiscounted difference
  Φ(s') − Φ(s), the shaping terms around any cycle s1→…→sn→s1 sum to zero, so circling gains
  nothing (Sec. 3, p. 4; C1, C2).
- Distance heuristic: Φ0(s) = −Manhattan(s, goal)/0.8, an estimate of V*_M in a 10×10
  shortest-path world with 80% successful moves and −1 per step; also Φ = 0.5Φ0, deliberately
  far from V*_M (Sec. 4, p. 7; C4).
- Subgoal heuristic for 5 flags to visit in order: Φ0(s) = −((5 − n_s − 0.5)/5)·t, where n_s is the
  number of subgoals reached and t the estimated steps to goal, so F pays t/5 per subgoal; the
  fine-tuned Φ1 = V̂_M (Sec. 4, pp. 7-8; C5).

## Assumptions

- A1: The state space is finite (infinite spaces need bounded Φ and R, and the proofs are given
  only for finite S) (Sec. 2.1, p. 3, Sec. 3, p. 5).
- A2: The shaped MDP M' has the same states, actions, transitions and discount as M; only the
  reward changes (Sec. 2.2, p. 4).
- A3: Rewards are deterministic and F is additive and memoryless, a function of (s, a, s') only
  (Sec. 2.1, Sec. 2.2, pp. 2-3).
- A4: For γ = 1, there is an absorbing state and every policy is proper (Sec. 2.1, p. 3).
- A5: For necessity, no prior knowledge of T and R is assumed: the claim is that some T and R
  exist for which a non-potential F fails (Thm. 1, p. 4).
- A6: The grid-world speed-ups use hand-built potentials from known goal and subgoal
  locations and the move noise (Sec. 4, pp. 7-8).
- A7: Learning is Sarsa on small grids (10×10, 50×50, 5×5 with flags), undiscounted (the first
  world has no discounting and the flag world reuses its setup) (Sec. 4, footnote 4, pp. 6-7).
- A8: Φ is fixed before and during learning, a function of the MDP state; the theorem is stated for
  such a Φ (Thm. 1, Eq. 2, p. 4).

## Claims

- C1: If F = γΦ(s') − Φ(s) for some Φ, every optimal policy of M' = (S,A,T,γ,R+F) is optimal in
  M, and conversely [A1, A2, A3, A4] (Thm. 1, p. 4, p. 5).
- C2: If F is not of this form, there exist transition functions T and a reward function R such
  that no optimal policy in M' is optimal in M, so potential-based F is the only class that
  guarantees invariance without knowledge of T and R; the appendix proof is a sketch for two actions
  (the generalisation is called "obvious" but not given) and needs A4 for γ = 1 [A1, A2, A3, A4, A5]
  (Thm. 1, p. 4, App. A, pp. 9-10).
- C3: Under potential-based shaping, Q*_M'(s,a) = Q*_M(s,a) − Φ(s) and V*_M'(s) = V*_M(s) − Φ(s);
  the paper says the identity also holds for arbitrary policies, "not proved here", so a
  near-optimal policy learned in M' is near-optimal in M [A1, A2, A3, A4, A8] (Eq. 3-4, p. 5).
- C4: In a 10×10 grid-world (80% intended move, −1 per step), shaping with Φ0 = −Manhattan/0.8
  and with 0.5Φ0 speeds learning over no shaping, and the speed-up is larger on a 50×50 world,
  where the unshaped agent is "losing hopelessly"; undiscounted, plots only, no tables
  [A2, A6, A7] (Fig. 1, Sec. 4, pp. 6-7).
- C5: In a 5×5 world with 5 ordered flags, shaping with the crude subgoal potential Φ0 speeds
  learning over no shaping, and the fine-tuned Φ1 = V̂_M does better again; the paper says the
  effect grows with larger domains or more subgoals, with results not shown [A2, A6, A7]
  (Fig. 2b, Sec. 4, pp. 7-8).
- C6: Shaping can use a Φ far from V*_M (0.5Φ0) and still help, while invariance holds for any Φ
  [A1, A2, A6] (Sec. 3, Sec. 4, pp. 6-7).
- C7: The paper states, without proof ("easy to show" by an argument like Remark 1), that
  potential-based F also works when learning within a restricted class of policies (its example
  is the weights of a neural network mapping states to actions), and that for semi-Markov
  problems the form becomes e^(−βτ)Φ(s') − Φ(s) with τ the action's duration [A1, A2, A3, A8]
  (Sec. 5, p. 8).

## Implementation notes

- To shape any off-the-shelf learner, add γΦ(s') − Φ(s) to each observed reward; the learner needs
  no model access (source: Sec. 2.2, pp. 3-4).
- For γ = 1 set Φ(s0) = 0 at the absorbing state, as Corollary 2 requires (source: Cor. 2, p. 5).
- For γ < 1 the paper gives no rule for Φ at the end of an episode; with episodes that end at game
  over, whether Φ of the terminal state is 0 changes the shaped return, so it is the implementer's
  choice (source: assumption).
- Sarsa, 0.10-greedy, learning rate 0.02 for the grid-world runs (source: footnote 4, p. 7).
- The paper suggests, as an engineering choice, the undiscounted form Φ(s') − Φ(s) even when γ ≠ 1,
  and says the theorem then no longer guarantees optimality (source: Sec. 5, p. 8).

## Limitations / open questions

- The paper's experiments are plots on toy grid-worlds with no numbers, so they bear on no
  large-scale claim (Fig. 1, Fig. 2, pp. 6-7).
- The necessity result is worst case over T and R: with intimate knowledge of T and R other
  shaping functions might be fine (Sec. 3, p. 5).
- The proofs are given for finite S and infinite-S results are deferred (Sec. 2.1, p. 3).
- The paper treats learning a shaping function as future work (Sec. 5, p. 8): a Φ that changes while the
  policy trains is outside Thm. 1.
- Open question (reader's): the theorem says nothing about partially observable or pixel-based
  settings where Φ must itself be learned from observations; does an error in a learned Φ leave
  the near-optimal-policy bound of Remark 1 usable?
- Open question (reader's): potential-based shaping preserves the optimal policy but not the
  learning dynamics; no experiment here shows it prevents exploitation of a shaped term by a
  non-optimal learner.

## Related

- related [[burda2019exploration]]: an intrinsic bonus added to the reward is the non-potential
  kind of extra term this paper warns can change the optimal policy.
- related [[schulman2016generalized]]: GAE is the sum of rewards shaped with Φ = V, in the form of this paper's Cor. 2 (its C5).
- related [[czarnecki2019distilling]]: a teacher-value shaping reward that leaves the optimal policy unchanged (its C15).
- related [[li2026teams]]: uses potential-based shaping in a game but omits γ and updates the potential during
  training, so the guarantee does not hold (its Implementation notes).
- related (our setting): untested, reader's view. The question is whether one reward procedure can
  serve every shmup. A fixed-weight outcome reward plus a value over the agent's resources would
  keep the outcome reward's optimal policies only if the value is entered as γΦ(s') − Φ(s) with Φ
  fixed (C1, A8) and a function of the MDP state (pixels or a resource readout may not be). A Φ
  learned or updated during training is outside this theorem (Limitations), and a freshly added
  per-kill or per-pickup bonus has no guarantee (C2). Terminal-state Φ at game over needs a choice.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
