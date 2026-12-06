---
id: kapturowski2019recurrent
title: Recurrent Experience Replay in Distributed Reinforcement Learning
authors: [Steven Kapturowski, Georg Ostrovski, John Quan, Rémi Munos, Will Dabney]
year: 2019
venue: ICLR 2019 conference paper
url: https://openreview.net/forum?id=r1lyTjAqYX
arxiv:
doi:
pdf_sha256: 0dc56326bb968d4ed5bfe6edf3da3c3ffcbc81525cd1ebe13e10db6db6c3f41c
tags: [r2d2, lstm, recurrent-state, experience-replay, burn-in, distributed-rl, atari, dmlab, partial-observability]
area: memory
area2: rl-algorithms
status: read
read: 2026-12-06
---

# Recurrent Experience Replay in Distributed Reinforcement Learning

<!-- Read from the OpenReview copy the user saved (19 PDF pages, appendix included, all read). -->

## TL;DR

R2D2 adds an LSTM to a distributed prioritised-replay Q-learner (Ape-X) and replays 80-step
sequences with a stored LSTM state plus 40-step burn-in, which cuts stale-state error. One
hyper-parameter set: 1920.6% median Atari-57 (4x Ape-X), 78.3 mean-capped DMLab-30.

## Problem

Replay-based agents (DQN, Ape-X) handled partial observability by stacking 4 frames; recurrent
agents (A3C, IMPALA) trained on-policy or on near-fresh data (Sec. 1, Sec. 2.2, pp. 1-2). Putting
an RNN into replay raises a question the feed-forward case never has: what hidden state do you
start a replayed sequence from? Earlier work used zeros (Hausknecht & Stone) or whole episodes
and saw little difference on Atari (Sec. 3, p. 3). The paper studies this, especially in the
distributed setting, where the network that wrote a stored state may be old.

## Method

For a reader who knows transformers but not RNNs: an LSTM carries a fixed-size state, the pair (h, c)
of two vectors, that it updates one frame at a time, so acting costs one fixed-size update per
frame and no growing context window. Training needs that state at the start of each replayed
sequence, and it depends on everything before it. Any model that carries state across the sample
boundary (an LSTM, an SSM, a transformer with a segment memory) faces the choice below between
zero, stored and burned-in states. A model limited to a window avoids it only by capping its
memory at the window, the trade-off Fig. 5 measures (reader's explanation).

### Setup

- Atari-57 (ALE) and DMLab-30; the environment is a POMDP and the agent must act from
  observations (Sec. 2.1, pp. 1-2, Sec. 4, p. 5).
- Atari: 4 stacked frames and the full 18-action set; DMLab: single RGB frames and the action
  discretisation of Hessel et al. 2018b (Sec. 2.3, p. 3).
- Replay stores fixed-length m = 80 sequences of (s, a, r), adjacent ones overlapping by 40
  steps, never crossing episode boundaries (Sec. 2.3, p. 2). Each stored sequence also carries
  the actor's LSTM state at its start (stored-state strategy, Sec. 3, p. 4).
- 256 actors feed one GPU learner; the learner does about 5 updates/s on batches of 64 sequences
  of length 80; each actor runs about 260 env steps/s on Atari (about 130 on DMLab) (Sec. 2.3, p. 3).

### Architecture and sizes

- DQN's 3-layer conv net, then an LSTM with 512 units, then dueling value and advantage heads
  with a hidden layer of 512 each. The LSTM also receives the previous reward and the previous
  action as a one-hot vector (App. Hyper-parameters, p. 14).
- On four DMLab language levels, the same extra 64-unit language LSTM as IMPALA (p. 14).
- R2D2+ (DMLab only): IMPALA's 15-layer ResNet, asymmetric reward clipping, target update every
  400 updates, batch 32 (Sec. 4.2, p. 7).
- Online and target networks are both unrolled over the same sequence (Sec. 2.3, p. 2).

### Objective

- n-step double Q-learning, n = 5, with the target
  ŷ_t = h(Σ_k γ^k r_{t+k} + γ^n h⁻¹(Q(s_{t+n}, a*; θ⁻))), a* = argmax_a Q(s_{t+n}, a; θ), and the
  invertible rescaling h(x) = sign(x)(√(|x|+1) − 1) + εx (ε = 10⁻³) in place of reward clipping.
  θ⁻ is copied from θ every 2500 learner steps (Sec. 2.3, p. 3, Table 2, p. 14).
- Priority of a sequence is η·max_i δ_i + (1−η)·mean δ over its n-step absolute TD errors, with
  η = 0.9 (Sec. 2.3, p. 3). The paper says it sets the priority exponent to 0.9 too.
- γ = 0.997; life loss is not treated as episode end (Sec. 2.3, p. 3).

### Training and compute

- Replay holds 4×10⁶ observations (10⁵ part-overlapping sequences), Adam lr 10⁻⁴, ε 10⁻³; the
  remaining values follow Ape-X (Table 2, p. 14).
- Episodes are capped at 30 min (108,000 frames); R2D2 reports final scores, not best
  (App., pp. 14-15). Wall time to the median score: Fig. 2, p. 6 (no hours stated in text).
- Replay ratio: R2D2 replays each observation about 0.8 times, Ape-X about 1.3 (App., p. 14).
- DMLab-30 runs use 10B environment frames (Table 1 caption, p. 7).

### Design choices

- Zero-state start (Hausknecht & Stone, Gruslys et al., Sec. 6, p. 9) forces the LSTM to cope with an atypical
  initial state ("initial recurrent state mismatch") (Sec. 3, p. 3). Whole-episode replay is
  rejected for variable length, and highly correlated updates (Sec. 3, p. 3).
- Stored state: save the actor's state with the sequence and start from it. It can be stale
  ("representational drift" leads to "recurrent state staleness"), since the network that
  produced it is older than the one training on it (Sec. 3, p. 4). See C1, C3.
- Burn-in: a prefix of l steps (20 or 40) is unrolled only to build a state, and the loss covers
  the following m = 80 steps, so l + m = 120 are unrolled (Table 2, p. 14). The authors
  hypothesize that this avoids "destructive updates" from the poor outputs just after a bad
  start (Sec. 3, pp. 4-5). See C2. The main agent uses both, l = 40 (Sec. 3, p. 5).
- Measure of staleness, Q-value discrepancy: ΔQ = ‖q(ĥ_{t+i}; θ̂) − q(h_{t+i}; θ̂)‖₂ / |max_{a,j} q(ĥ_{t+j}; θ̂)_a|,
  with the same network θ̂ applied from the strategy's start state ĥ and from the stored state h,
  at the first (i = l) and last (i = l + m − 1) non-burn-in step (Sec. 3, p. 4). It does not
  compare acting-time and training-time Q-values (Sec. 3, p. 5). The reference is the stored
  state, so with stored state and l = 0, ΔQ at the first step is 0 by construction (A10); the
  evidence not built into the metric is the last-state ΔQ, Fig. 1c and Fig. 5.
- Mixed max/mean priority: averaging over long sequences "washes out" large errors (Sec. 2.3, p. 3).
  Stated as an observation, with no ablation shown.
- Value rescaling instead of clipping and no life-loss heuristic, for one hyper-parameter set on
  all games (Sec. 4, p. 5). See C8, C14.

## Assumptions

- A1: The tasks are simulated games with a cheap simulator; results use 256 actors and billions of
  frames, and the authors name the sample cost as an open problem (Sec. 4, p. 5, Sec. 6, p. 9).
- A2: Distributed training with one learner: parameter lag (mean age in updates of the parameters
  that produced a replayed sample) is about 1500 with 256 actors (p. 12).
- A3: Replay sequences are m = 80 steps with overlap 40, preceded by a burn-in prefix of l = 40 (or 20) steps that is unrolled but not trained on; the stored
  recurrent state is the actor's at the sequence start (Sec. 2.3, p. 2, Sec. 3, p. 4).
- A4: ΔQ, measured on four DMLab levels with 3 seeds, is a valid indirect measure of staleness
  and of its effect on learning (Sec. 3, pp. 4-5).
- A5: Atari uses 4 stacked frames and the LSTM; DMLab single RGB frames (Sec. 2.3, p. 3).
- A6: One network and hyper-parameter set for all Atari and DMLab games, without reward clipping
  or life-loss termination (Sec. 4, p. 5).
- A7: Compared baselines were run on different hardware and frame budgets (Ape-X: best score, 1
  seed, 360 actors; IMPALA original: about 333M frames, re-run at 10B), so cross-agent numbers are
  not like for like (Sec. 5, p. 8, Table 1, p. 7).
- A8: Atari scores are final scores of 3 seeds with 30 no-op starts; the full-suite feed-forward
  run has 1 seed, the five-game ablations of Fig. 4 and Fig. 7 have 3 (Table 1, p. 7,
  Table 4, p. 17, Fig. 7, p. 13).
- A9: The memory-restriction experiment evaluates trained agents with the LSTM hidden state k
  steps back replaced by zero; it is done at evaluation only (Sec. 5, p. 8).
- A10: ΔQ takes the stored states as its reference, so stored state without burn-in has ΔQ = 0 at
  the first state by construction (reader's inference, Sec. 3, p. 4, Fig. 1b, p. 4).

## Claims

- C1: Zero-state start gives a clearly larger Q-value discrepancy ΔQ than stored state at the first
  and the last state of replayed sequences on four DMLab levels; the effect is milder at the last
  state, where the RNN has had time to recover; at the first state this is partly built into the
  metric [A2, A3, A4, A10] (Fig. 1b, p. 4, Sec. 3, p. 5).
- C2: Burn-in alone partly reduces ΔQ at the start of sequences, with no significant effect on
  later states, and brings noticeable learning gains on the four levels in Fig. 1c [A3, A4]
  (Fig. 1b, Fig. 1c, p. 4, Sec. 3, p. 5).
- C3: Stored state mitigates staleness better than burn-in alone and gives clearer, more
  consistent gains; both together give the smallest ΔQ at the last states and the most robust
  gains; the last-state ΔQ and Fig. 1c are the metric-independent evidence [A3, A4, A10]
  (Sec. 3, p. 5, Fig. 1, p. 4).
- C4: The burn-in gain is not just the longer unroll: in informal runs (not shown) zero start
  without burn-in on length l + m sequences did worse overall [A3] (Sec. 3, p. 5).
- C5: On Atari-57 R2D2 reaches median human-normalised 1920.6% and mean 4024.9% (3 seeds, final
  scores), against Ape-X 434.1% and 1695.6% (best score, 1 seed) with 256 against 360 actors; the
  paper says this quadruples the previous median and improves sample and time efficiency
  [A1, A6, A7, A8] (Table 1, p. 7, Sec. 4.1, p. 6, Fig. 2, p. 6).
- C6: R2D2 is super-human on 52 of 57 games, against 49 for Rainbow; the remaining five include
  Skiing, Solaris and Private Eye (reachable, per the authors' anecdote, with higher discount and
  faster target updates) and Montezuma's Revenge and Pitfall (exploration) [A1, A6, A8]
  (Sec. 4.1, p. 6, Table 4, p. 17).
- C7: Feed-forward R2D2 (same settings, 1 seed) gets 589.2% median and 1974.4% mean on Atari-57,
  about a third of the LSTM agent's median, and the paper says the LSTM and its training strategy
  explain much of the gap to Ape-X; Breakout, Gravitar, MsPacman and SeaQuest learn faster or
  higher with the LSTM [A5, A6, A8] (Table 1, p. 7, Sec. 5, p. 8, Fig. 4, p. 8, Fig. 7, p. 13).
- C8: Clipped rewards or γ = 0.99 give mixed effects against R2D2 across five games, better on some and
  worse on others; only the feed-forward ablation is always worse [A6] (Fig. 4, p. 8, Fig. 7, p. 13).
- C9: On DMLab-30 R2D2 (the Atari settings, with no asymmetric reward clipping) scores median 96.9 and
  mean-capped 78.3, above the paper's shallow-IMPALA re-run (89.7, 73.6) but below its
  deep re-run (107.5, 85.1); the original deep IMPALA is 49.0 and 45.8 on 333M frames [A1, A6, A7]
  (Table 1, p. 7, Fig. 3, p. 7, Sec. 4.2, pp. 6-7).
- C10: R2D2+ (ResNet, asymmetric clipping, target period 400, batch 32) reaches median 99.5 and
  mean-capped 85.7, matching deep IMPALA's sample efficiency and asymptote; the paper says it sets
  new state of the art on DMLab-30 together with the IMPALA re-run [A1, A7] (Table 1, p. 7,
  Sec. 4.2, p. 7).
- C11: Restricting R2D2's policy to k steps of history degrades play gradually on MsPacman and
  emstm_watermaze, as well as the max-Q value and the share of greedy actions matching the
  unrestricted agent; the stored-state agent scores higher with full history but decays faster than the
  zero-state agent, and the gap matters on watermaze (a memory task) but is not visible as a score
  difference on MsPacman; the authors read this as evidence that zero start limits the agent's
  ability to use its memory, and say it may explain the gap to Reactor, which trains its LSTM
  policy from replay with zero state [A3, A9] (Fig. 5, p. 8, Sec. 5, p. 9, Sec. 3, p. 5).
- C12: Reducing actors from 256 to 64 raises mean parameter lag from about 1500 to about 5500
  updates and raises ΔQ at the first and last states on four DMLab levels, which the authors
  take as showing that the better strategies matter more when lag grows [A2, A3, A4]
  (p. 12, Fig. 6, p. 12).
- C13: R2D2 replays each experienced observation about 0.8 times, Ape-X about 1.3 (Ape-X: about 20
  batches of 512 per second, R2D2 about 5 per second of 64×80), which the paper says explains
  Ape-X's early sample-efficiency lead; the paper calls R2D2's Atari
  sample-efficiency curve qualitatively different from the other agents' (R2D2 starts slower) [A2, A7] (p. 14, Fig. 9, p. 14).
- C14: Life-loss as episode end speeds up learning in Atari in general (shown on five games);
  the paper leaves it out for generality [A6] (Fig. 8, p. 13).
- C15: The authors report that RNN training improves performance even on fully observable games
  (Breakout in the feed-forward ablation), beyond giving the agent memory, and suggest better
  representation learning as a possible cause [A5, A6] (Sec. 6, p. 9, Fig. 4, p. 8).

## Implementation notes

- LSTM cell variant (with or without forget gate, peepholes), weight init and the gradient clip
  are not stated; Ape-X values apply "for all missing parameters" (source: Table 2 caption, p. 14).
  Taking the standard LSTM with forget gate is a guess (source: assumption).
- The priority exponent is 0.9 (Sec. 2.3, p. 3 and Table 2, p. 14); the importance-sampling
  exponent is 0.6 (source: Sec. 2.3, p. 3, Table 2, p. 14).
- Stored states are the actor's states at the start of each sequence; whether they are ever refreshed
  after storage is not described (source: assumption; Sec. 3, p. 4 only says they are stored).
- At acting time the actor carries (h, c) across steps and resets at episode start; the paper does
  not spell this out (source: assumption).
- Actor parameters refresh every 400 env steps; no code is cited (source: Table 2, p. 14).
- Per-frame streaming cost of acting is not reported in the paper. It is one LSTM step with
  512 units per frame plus the conv net (source: assumption, from Sec. 2.3, p. 3 and App., p. 14).

## Limitations / open questions

- The authors name sample cost as the open problem: the results consume billions of simulated
  steps, so domains without fast simulation are out of reach (Sec. 6, p. 9). Exploration games
  stay unsolved (Sec. 6, p. 9).
- ΔQ is an indirect measure, and the effect of stored state on score is shown on only four DMLab
  levels with 3 seeds; the burn-in and zero-start comparison with no unroll-length control is
  informal (Sec. 3, p. 5).
- The full-suite feed-forward run is 1 seed (the five-game ablations use 3); Ape-X numbers use the best score and are not rerun
  (Table 1 caption, p. 7). Sec. 5 notes a direct comparison to Ape-X is impractical (p. 8).
- The paper's text says the full-Atari feed-forward ablation is in the appendix; Table 1 and Fig. 10
  carry it (p. 7, p. 18).
- Open question: how much of the gain over the feed-forward agent is memory and how much
  representation learning (C15)? No experiment separates them.
- Open question: the Fig. 5 history sweep covers only MsPacman and emstm_watermaze, and the
  Sec. 3 ΔQ only four DMLab levels.
- Open question for game agents: nothing is said about acting latency or about learning
  dependencies longer than the 120-step backpropagation window (the actor carries its state
  over whole episodes).
- Open question: an SSM such as [[gu2024mamba]] or a transformer with segment memory
  ([[parisotto2020stabilizing]]) carries state across the sample boundary too; do stored state
  and burn-in transfer to them? A windowed model avoids the choice only by capping its memory.

## Related

- extends [[hausknecht2015deep]]: DRQN replays with a zero state; R2D2 adds stored state and burn-in.
- extends [[mnih2015human]]: DQN's conv net and frame stack, with an LSTM after the conv stack.
- uses [[hochreiter1997long]]: the LSTM it adds after the conv stack (Sec. 2.3, p. 2).
- uses [[schaul2016prioritized]]: prioritised replay, with a max/mean priority over a sequence.
- uses [[wang2016dueling]]: the dueling heads on top of the LSTM.
- related [[espeholt2018impala]]: the on-policy recurrent baseline on DMLab-30; the same action
  set and ResNet are reused for R2D2+.
- related [[hessel2019popart]]: source of the DMLab action discretisation (Hessel et al. 2018b).
- related [[badia2020agent57]]: reports R2D2-based agents with a larger score table on Atari-57.
- related [[parisotto2020stabilizing]]: transformer memory compared to the LSTM on DMLab memory tasks.
- related [[ni2023decoupling]]: memory length against credit-assignment length in RL.
- related [[gu2024mamba]]: a state-space sequence model with a fixed-size recurrent state.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
