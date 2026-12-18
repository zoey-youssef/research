---
id: almamun2026placement
title: "When Better Models Play Worse: Investigating Model Accuracy, Placement, and Search Effort in Competitive Pokémon Search Agents"
authors: [S M Abdulla Al Mamun, Mohd. Ruhul Ameen, Akif Islam]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2612.08749
arxiv: 2612.08749
doi:
pdf_sha256: 904e3753e14dab4338f759075f18f6e9cf89469d6a5a755d6bb879e2ea0a6786
tags: [pokemon, mcts, learned-prior, imperfect-information, evaluation, offline-metrics]
area: model-based-rl
area2: rl-algorithms
status: read
read: 2026-12-17
---

# When Better Models Play Worse: Investigating Model Accuracy, Placement, and Search Effort in Competitive Pokémon Search Agents

## TL;DR

Controlled interventions on one timed Pokémon search agent: where a learned model is used changed
strength more than its offline accuracy did; no same-role replacement gave a detectable gain, most
of one offline advantage was hindsight information, and more iterations had a small, unclear effect.

## Problem

Search agents are often improved by picking components that look better alone: higher held-out
accuracy, more iterations per second, a tighter equilibrium solve. The paper tests whether these
proxies predict win rate in a time-budgeted, imperfect-information, simultaneous-move agent
(Sec. I, p. 1, Sec. II, p. 2).

## Method

### Setup

- Input per decision: public battle history, own team and legal actions; output: an action
  (Sec. III, p. 2).
- Controlled arenas: Generation 4 OU on a local Showdown server, 3 s per move unless stated; one
  fixed learner team against 193 reconstructed opponent teams; the opponent is a frozen
  configuration of the same agent family (Sec. IV, p. 4).
- Evidence levels: pre-specified experiments (E1, E2, R1/R2, X1, preview factorial), a scoring
  audit (E5), a retrospective ledger and development case studies (Sec. IV, p. 4).
- Ledger: 34 model interventions from 50 archived local-arena comparisons in ten formats (12 role
  changes, 16 same-role replacements, 6 acting-policy training comparisons) (Sec. IV, p. 4).

### Architecture and sizes

- A belief over the opponent's hidden sets from usage statistics; K = 6 complete states are
  sampled per decision (Sec. III, pp. 2-3).
- One tree over public observation histories shared by the samples, horizon six turns, in a fork
  of poke-engine, single-threaded until the time budget is spent. PUCT with the prior π at the
  root; below it ρ samples both players' moves; leaves scored by V or a hand-written evaluation
  (Sec. III, p. 3).
- Override gate: play a over the prior's top action a0 only if Q(a) - Q(a0) ≥ max(δ, z·(σa² +
  σa0²)^½), δ = 0.02, z = 1.28 (Eq. 1, Sec. III, p. 3).
- Models: ρ is a two-layer MLP over 34 state and 33 action features (widths 64-512 in E1); V a
  small MLP; π a PPO self-play policy in Ubers and ρ or a heuristic elsewhere (Sec. III, p. 3).
- Four roles: acting policy (no search), root prior (1 call per decision), in-tree player model
  and leaf value (calls on every iteration) (Fig. 3, p. 3).
- Doubles preview: a zero-sum matrix over the top 24 own and 12 opponent of the 90 orders, cells
  from the turn-one leaf value, solved by regret matching or a KL-regularised variant (τ = 0.1)
  (Sec. III, p. 4).

### Objective

- ρ is trained on human decisions from public replays, V to predict the winner from replay
  positions, π by PPO self-play (Sec. III, p. 3). No loss weights are stated.
- E1's primary model: logit E[Y_g] = α + β log2 I_g + width effect, team-clustered errors, I_g the
  game's median iterations (Eq. 4, Sec. IV, p. 4).

### Training and compute

- Gen 4 ρ models: 5,131,441 human decisions, evaluated on 293,604 held-out ones (Sec. III, p. 3).
- One CPU core per player; E1 and E2 used 1,225 core-hours on AMD EPYC 9634; training E1's four
  behaviour models used one L40S GPU for one hour (Sec. IV, p. 4).
- 8,492 games requested, 8,458 completed (Sec. IV, p. 4).

### Design choices

- Put a learned model at the root rather than in the tree (C7).
- Judge components in their deployed role, at the deployed budget, with decision-time information
  (Sec. VI, p. 8); tied to C3, C10, C11.
- Iteration counts describe a procedure, not strength (Sec. VI, p. 8; C12, C15).
- Run input-control tests (e.g. change only the reserves) before trusting an equilibrium solve
  (Sec. VI, p. 8; C16).

## Assumptions

- A1: The game is Pokémon (stochastic, simultaneous moves, hidden team sets), mostly singles
  (Sec. III, p. 2).
- A2: A fast battle simulator is available for search (Sec. III, p. 3).
- A3: The agent searches under a fixed wall-clock budget per move with learned models as prior,
  in-tree player model and leaf, and overrides the prior only through the gate of Eq. 1
  (Sec. III, p. 3).
- A4: Controlled results come from Gen 4 OU, one learner team and an opponent of the same agent
  family (Sec. IV, p. 4, Sec. VI, p. 8).
- A5: Models are learned from a public human replay set (Sec. III, p. 3).
- A6: The ledger is retrospective, spans formats and dates, treats games as independent and is not
  adjusted for multiplicity (Sec. IV, p. 4, Sec. VI, p. 8).
- A7: The preview planner's leaf evaluator sees the turn-one position only, not the reserves
  (Sec. V-F, p. 6).
- A8: A bank of candidate opponent sets built from public usage statistics stands in for the hidden
  information, with states sampled from it (Sec. III, pp. 2-3).

## Claims

- C1: Per-tier versions of the agent played 3,326 rated Gen 9 singles ladder games and won 65.7%;
  the highest logged rating beat the top-500 threshold in all seven tiers, but the sustained
  performance rating did so only in LC, NU and PU, and a constant-strength simulation at each tier's
  fitted level places every logged peak within its central 90% range (they are selected maxima) [A1,
  A2, A3, A5, A8] (Table III, p. 5, Sec. V-A, p. 4).
- C2: On a local server the Gen 9 OU version won 244 of 500 games (48.8% [44.4, 53.2]) against
  Metamon's Kakuna and lost to single-core Foul Play: 44.7% [40.8, 48.7] at its default setting and
  43.1% [39.0, 47.4] at matched decision time [A1, A2, A3, A5, A8] (Sec. V-A, p. 4).
- C3: In the ledger, none of 16 same-role replacements selected by offline metrics gave a
  detectable gain: 14 intervals include zero and the two detectable effects are losses
  [A1, A3, A5, A6] (Table IV, p. 5, Sec. V-B, p. 4).
- C4: Ten of 12 role changes had intervals excluding zero (4 gains, 6 losses), against 2 of 16
  same-role replacements [A1, A3, A5, A6] (Table IV, p. 5, Sec. V-C, p. 5).
- C5: Offline gains did not transfer: +2.2 points of Gen 5 move accuracy with leaf AUC 0.725→0.763
  moved win rate +0.7 pp [-5.9, +7.2]; five times more RU data (+0.9 accuracy) +0.6 [-1.5, +2.7]
  over 2,160 games; a Gen 5 opponent model going from 22.4 to 41.8% top-1 lost 9.0 pp
  [-15.5, -2.4] at similar search size [A1, A3, A5, A6] (Sec. V-B, p. 4).
- C6: Widening the in-tree model from 64 to 128, 256 and 512 raised held-out top-1 from 57.0 to
  58.0% (log-loss 1.119→1.092) and cut iterations to 0.86-0.88, 0.41-0.42 and 0.17-0.18 times
  those of width 64; no width effect on win rate was detected (pooled 32.6-33.8%, joint Wald
  p = 0.61; the experiment resolves about 3-4 points) [A1, A3, A4, A5, A8] (Sec. V-B, p. 5).
- C7: The same 128-wide behaviour model added 9.8 pp [+5.4, +14.1] as a root prior at unchanged
  search size (85.2k vs 85.6k median iterations) and 3.8 pp [-0.6, +8.1] inside the tree, where
  it cut iterations to 28.1k; the interaction was small [A1, A3, A4, A5, A8] (Sec. V-C, p. 5, Fig. 4,
  p. 5).
- C8: Other role effects in the ledger: a human-trained behaviour model as an LC root prior added
  6.2 pp [+2.3, +10.3] at unchanged decision time; a prior fine-tuned toward human play cost
  10.4 pp acting alone but 0.7 pp [-7.5, +6.1] as the search's prior; learned outcome predictors of
  2M, 4M and 8M parameters as leaves lost 10.0, 8.0 and 7.7 pp to a hand-written evaluation
  [A1, A3, A5, A6] (Sec. V-C, p. 5).
- C9: Acting-policy training did improve play in the record: four of six comparisons were gains
  (+12.5, +8.1, +7.5, +8.0 pp) [A1, A6] (Sec. V-B, p. 5).
- C10: A Gen 4 model bundle better on every selection metric (move top-1 57.8 vs 56.3%, leaf AUC
  0.722 vs 0.561, opponent top-1 44.9 vs 34.2%) lost 28.0 pp [-34.5, -21.1] on replication; the
  replication weakens a latency explanation: a narrower-model arm at about the control's iterations
  (26.1k vs 27.3k) still lost 23.5 pp [-30.2, -16.6] [A1, A3, A4, A5, A8] (Sec. V-D, p. 6).
- C11: Scored on 300 held-out replays (16,438 positions), the newer leaf's AUC advantage falls from
  0.1215 with species and moves revealed anywhere in the game to 0.0187 with decision-time
  information, and its decision-time log-loss (0.7544) is worse than a constant predictor's
  (0.6931); the audit does not isolate the cause of the arena loss [A1, A4, A5] (Sec. V-D, p. 6).
- C12: Over 751 to 60,767 median iterations (6,148 games), win rate rose by an estimated 0.59 pp per
  doubling [-0.16, +1.34]; whether more iterations help is unresolved, but the benefit is bounded at
  about 1.3 pp per doubling in this range; unfinished games concentrated at the 6 s budget (27 of
  1,544) [A1, A3, A4, A8] (Sec. V-E, p. 6, Fig. 7, p. 7).
- C13: Exploratory: on the 31 opponent teams whose replays did not overlap the models' training
  split the slope was larger, +2.2 pp per doubling (logit 0.107 [0.012, 0.202])
  [A1, A3, A4, A5, A8] (Sec. V-E, p. 6).
- C14: On 400 real UU decisions, agreement with the modal 6 s action rose from 66.8% at 0.25 s to
  88.3% at 3 s, and 6 s search agreed with itself across seeds 88.7% of the time; this measures
  consistency, not quality [A1, A3, A8] (Sec. V-E, p. 6).
- C15: In a development trial in Ubers, switching to the engine's native search raised recorded
  iterations from 473 to 645,483 or 914,507 while win rate fell from 91.1% to 84.1% (-7.0 pp [-11.7,
  -2.4]) and 85.4%; the procedures differ in several ways, so iteration counts order their results
  wrongly and the cause is not identified [A1, A2, A3, A8] (Sec. V-E, p. 6).
- C16: Over 193 recorded doubles previews, changing only the reserves changed the turn-one leaf
  payoff by exactly zero in every case, so no solver can rank complete selections; changing only
  the leads changed cells by a median 0.0695 [A7] (Sec. V-F, p. 6, Fig. 6, p. 7).
- C17: A 2×2 of search payoffs and regularised solving, against a fixed leaf/RM reference (80
  best-of-three sets per cell), found no clear effect: payoff +4.4 pp [-6.3, +15.6], regularisation
  -3.1 [-11.3, +6.3], interaction +1.3 [-15.0, +18.8], and no evidence of equivalence [A1, A7] (Sec.
  V-F, p. 6).
- C18: Preview matrices were close to additive (mean fit 0.88-0.90), 12 of 97 sanity previews put
  over 0.95 on one order, and in a perturbation analysis small noise increased concentration by
  breaking ties; regularisation reduced added regret but raised regret on the unperturbed matrix
  [A7] (Sec. V-F, p. 6).

## Implementation notes

- Decompose a swap of model m for m' in role r as quality at fixed search plus latency
  (Eq. 3); iterations N(T) ≈ (T - c_root) / (t_sim + κ·c_ρ + c_V) (source: Eq. 2, Eq. 3, pp. 3-4).
- Every arm plays two games per opponent team with the challenger alternated; arms are interleaved
  within team slices; games over 900 s are excluded (source: Sec. IV, p. 4).
- Arm intervals are Wilson, differences Newcombe, preview contrasts a bootstrap over ten
  opponent-team-by-assignment clusters (source: Sec. IV, p. 4).
- The PUCT constant, V's and π's sizes, and ρ's optimiser are not given (source: Sec. III, p. 3).

## Limitations / open questions

- One format, one learner team and one opponent family for the controlled experiments; magnitudes
  should not be carried to the ladder (Sec. VI, p. 8).
- E1 and the replication arms hold the newer bundle's leaf and opponent models fixed, so budget
  and width effects are measured in a configuration that loses to the older bundle
  (Sec. VI, p. 8).
- Width changes accuracy and latency together and has one training seed, so it does not isolate
  accuracy (Sec. VI, p. 8).
- That hindsight inflation caused the arena loss, and that distribution shift explains weak learned
  leaves, are hypotheses (Sec. VI, p. 8).
- The development trials stopped after seeing results or ran incomplete; ladder opponents were
  uncontrolled (Sec. VI, p. 8).
- Open question: 11 of the 34 ledger rows have only source intervals (no per-arm counts), so they
  can't be recounted from the paper.

## Related

- uses [[cowling2012information]]: one tree over public histories shared by sampled hidden states,
  as in information-set MCTS (Sec. III, p. 3).
- uses [[schulman2017proximal]]: the Ubers root policy is PPO self-play (Sec. III, p. 3).
- related [[grigsby2025pokemon]]: Metamon's Kakuna is a comparison opponent (Sec. V-A, p. 4).
- related [[karten2025pokechamp]]: LLM minimax for singles, one of the agents that reports whole
  agent strength only (Sec. II, p. 2).
- related [[hu2024pokellmon]]: language-model Pokémon agent, also reported as a whole agent
  (Sec. II, p. 2).
- related [[li2026teams]]: the same game family; there too decision-time search hurt, blamed on an
  inaccurate simulator (that paper's Sec. 6.2).
- related (our setting): untested, reader's view. The hindsight audit would apply to any offline
  score of ours computed with information the agent won't have at decision time (e.g. a model that
  sees future frames), and the role and budget lesson to any learned model we place in a planner.
  Connection to pixels, shmups, long-horizon memory, our GPU kernels or the PPU/splat graphics work:
  none.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
