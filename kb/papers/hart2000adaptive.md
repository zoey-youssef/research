---
id: hart2000adaptive
title: A Simple Adaptive Procedure Leading to Correlated Equilibrium
authors: [Sergiu Hart, Andreu Mas-Colell]
year: 2000
venue: Econometrica 68(5)
url: https://math.huji.ac.il/~hart/abs/adapt.html
arxiv:
doi: 10.1111/1468-0262.00153
pdf_sha256: 927c5f51cb6a76f5af723085970fa1028211d5080fabb36e3095ccba06b91889
tags: [game-theory, correlated-equilibrium, regret-matching, no-regret-learning, repeated-games]
area: rl-algorithms
area2:
status: read
read: 2026-12-17
---

# A Simple Adaptive Procedure Leading to Correlated Equilibrium

## TL;DR

"Regret-matching": repeat your last action, or switch to another with probability proportional to
how much better it would have done in its place. If every player of a finite repeated game does
this, the joint frequencies of play converge almost surely to the set of correlated equilibria.

## Problem

The authors ask whether simple adaptive behaviour, without sophisticated updating, prediction or
full rationality, always leads to a correlated equilibrium (Sec. 1, p. 2). Earlier procedures
(Foster and Vohra; Fudenberg and Levine) use best replies to forecasts or beliefs about the
others (Sec. 4, pp. 12-15).

## Method

### Setup

- A finite game: players N, each with a finite strategy set S^i and a payoff u^i over joint
  strategies; it is played again and again at t = 1, 2, ... (Sec. 2, pp. 3-4).
- A correlated equilibrium is a distribution over joint strategies from which a referee draws one
  and privately tells each player their own part, and no player gains by replacing any told action
  j with another k: the expected gain, summed over the draws with s^i = j, is at most 0 for every
  player, j and k. With ε on the right-hand side instead it is a correlated ε-equilibrium
  (Sec. 1, p. 1, Sec. 2, p. 3).
- Background the paper states: every Nash equilibrium is one (the case where players are
  independent); the set is nonempty, closed, convex, a convex polytope, and can reach outside the
  convex hull of the Nash distributions (Sec. 2, p. 3, Sec. 4, p. 16).

### Architecture and sizes

- State per player: t and m(m-1) numbers D(j,k), the average payoff change had every past play of
  j been k, with m the player's number of strategies; R(j,k) = max(D(j,k), 0) (Eq. 2.1, p. 4,
  Sec. 2, p. 6).
- Update: with j the last strategy played, play k ≠ j with probability R(j,k)/μ, else j again.
  The first play is arbitrary (Eq. 2.2, p. 4).
- μ is one fixed constant, large enough that staying has positive probability; μ > 2M(m-1)
  suffices for payoffs bounded by M, and μ may differ by player (Sec. 2, footnote 5, p. 4).

### Objective

- Not a trained model. The quantity driven to zero is each player's conditional regret R(j,k),
  for every pair j ≠ k (Eq. 2.1, p. 4). Convergence is of the empirical distribution z_t of joint
  play to the set of correlated equilibria, not to one point (Sec. 2, p. 5).

### Training and compute

- none

### Design choices

- Regret relative to the last action ("inertia"), so no invariant vector has to be computed at
  each step, unlike the other procedures leading to correlated equilibria (C1, against C3, C4;
  Sec. 4, p. 15).
- "Friction", a positive probability of repeating: without it convergence can fail (C9).
- Better replies rather than best replies: every action that looks better gets probability in
  proportion to its regret, which also makes behaviour continuous (C1; Sec. 4, p. 15).
- No trembles (forced exploration) needed, and the result survives them (C7).

## Assumptions

- A1: The game is finite (finitely many players and strategies) (Sec. 2, p. 3).
- A2: One fixed game is repeated: each period's payoff is the same function of that period's joint
  action. The game is played repeatedly (Sec. 2, p. 4), and that no state carries over is
  inferred (reader's inference, Sec. 2, p. 4).
- A3: Each player knows its own payoff matrix and sees the history of play (the empirical joint
  distribution suffices), so it can work out what another of its own actions would have earned
  (Sec. 1, p. 2, Sec. 2, pp. 5-6).
- A4: Every player follows the same procedure (Sec. 2, p. 5).
- A5: μ is fixed over time and history and large enough (Sec. 2, footnote 5, p. 4).
- A6: Given the history, players randomize independently of one another within a period
  (Sec. 3, p. 7).

## Claims

- C1: If every player follows regret-matching (Eq. 2.2), the empirical distributions of play
  converge almost surely to the set of correlated equilibria (Main Theorem; convergence to the
  set, not necessarily to a point) [A1, A2, A3, A4, A5, A6] (Sec. 2, p. 5).
- C2: For any sequence of play and any ε ≥ 0, every player's conditional regrets have limsup at
  most ε if and only if the empirical distributions converge to the set of correlated
  ε-equilibria [A1] (Sec. 3, pp. 7-8).
- C3: A player who at every step plays an invariant probability vector of its regret-matching
  transition matrix (Eq. 3.1) has all its conditional regrets go to zero almost surely, however
  the other players choose (Theorem A, by Blackwell approachability) [A1, A2, A3, A6]
  (Sec. 3, p. 7).
- C4: If all players use the invariant-vector procedure of C3, play converges almost surely to
  the set of correlated equilibria [A1, A2, A3, A4, A6] (Sec. 3, p. 8).
- C5: For the invariant-vector procedure the expected regrets are of order 1/sqrt(t), the
  probability that z_t is a correlated ε-equilibrium for all t > T is at least 1 - c e^(-cT)
  (c > 0 depending on ε), and no better speed for expected regrets can be guaranteed
  [A1, A2, A3, A4, A6] (Sec. 3, p. 12).
- C6: Playing each action with probability proportional to its positive unconditional regret
  (Eq. 4.2; arbitrary when none is positive) is universally consistent: in the limit the average
  payoff is no worse than that of the best constant action, whatever the others do (Theorem B;
  proof omitted as similar to Theorem A) [A1, A2, A3, A6] (Sec. 4, p. 13).
- C7: With a uniform tremble of weight δ added every period, regret-matching converges to the set
  of correlated ε-equilibria, with ε going to 0 as δ does (asserted, not proved)
  [A1, A2, A3, A4, A5, A6] (Sec. 2, p. 6).
- C8: Regret-matching (Eq. 2.2) is not universally calibrated: opponents who know the procedure
  could keep a lone follower's regrets positive; the authors add that it is calibrated not only
  against its own users but against a wide class of behaviors (in a footnote: those where any one
  choice depends little on any one past choice) [A1, A2, A3] (Sec. 4, p. 14).
- C9: If the switching probabilities are rescaled so that a switch happens if and only if some
  action has positive regret, the Main Theorem may fail: in a 2×2 coordination game started
  uncoordinated, play alternates between the two uncoordinated pairs, on which no correlated
  equilibrium is concentrated [A1, A2, A3, A4] (Sec. 4, p. 15).
- C10: Under regret-matching z_t either converges to a pure-strategy Nash equilibrium or is
  infinitely often outside the set of correlated equilibria [A1, A2, A3, A4, A5, A6]
  (Sec. 2, p. 6).
- C11: The procedure can be modified to converge to correlated equilibria when players neither
  know the game nor see the others' actions, using only their own actions and payoffs, by
  estimating the payoff of k in place of j from the periods k was played, reweighted by
  p(j)/p(k) (stated only; proofs are in a separate mimeo) [A1, A2, A4]
  (Sec. 4, pp. 16-17).
- C12: In the two-person zero-sum case the procedure also yields the minimax value (remarked in
  passing, not proved) [A1, A2, A3, A4, A5, A6] (Sec. 1, p. 2).

## Implementation notes

- Keep the m×m table of cumulative payoff differences per player and divide by t; only the row of
  the last action is needed to draw the next one (source: Eq. 2.1, Eq. 2.2, p. 4).
- μ trades switching rate for safety: a higher μ switches less, and the convergence speed changes
  with it; the paper gives no tuned value (source: Sec. 2, p. 6).
- The payoff bound M needed for μ must be known or bounded in advance (source: footnote 5, p. 4).

## Limitations / open questions

- The authors say they know little about convergence properties beyond the theorem; interior
  correlated equilibria that are not pure Nash cannot be limits of z_t (Sec. 2, p. 6).
- Which procedures in general converge to correlated equilibria is left open (Sec. 2, p. 6).
- Reaching the smaller set of Nash equilibria is not to be expected: the shared history is a
  coordination device (Sec. 1, p. 3).
- No experiments and no rate for Main Theorem procedure (Eq. 2.2): the rate in C5 is for the
  invariant-vector procedure (Sec. 3, p. 12).
- Open question: how does the number of periods needed scale with the number of actions m? The
  paper's bounds do not say.

## Related

- related [[cowling2012information]]: picks moves at its simultaneous-move nodes with EXP3, a
  different adaptive rule over a finite action set.
- related (our setting, untested): weak for the shmups, which are one player against a game with
  state, so A2 fails and a correlated equilibrium, which needs other players, says nothing. A
  candidate for the VGC doubles search (two players, simultaneous moves, an exact simulator):
  regret-matching at a simultaneous-move node, with the simulator giving what each other action
  would have earned (A3), and C12 for the zero-sum case. It would need the node's payoffs to stay
  fixed (A2), which search estimates that change do not, and hidden sets fall outside the paper's
  game. Choosing which game or level to train on next is weaker still: payoffs change as the agent
  learns, and unplayed choices pay nothing observable (only C11, unproved here).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
