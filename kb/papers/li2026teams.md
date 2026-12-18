---
id: li2026teams
title: "One Agent, Many Teams: Learning Pokémon VGC Doubles from Human Replays"
authors: [Xin Li]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2612.12357
arxiv: 2612.12357
doi:
pdf_sha256: ab629a2c1645f21d913b5b82dd760d94483c65aee82580ece7cf389177a774cd
tags: [pokemon, doubles, behaviour-cloning, ppo, self-play, generalization, imperfect-information]
area: game-agents
area2: generalization
status: read
read: 2026-12-17
---

# One Agent, Many Teams: Learning Pokémon VGC Doubles from Human Replays

## TL;DR

One shared Pokémon VGC doubles policy: behaviour cloning on a large human replay corpus, then PPO
on 100 teams, with a learned team-preview model. Holding a team out of cloning barely changes how
well it is played; the agent plays best on the teams PPO trained on. Depth-1 search hurt.

## Problem

In VGC doubles each side brings four of six Pokémon, leads two, and picks a joint action for both
every turn, simultaneously and with hidden stats (Sec. 1, pp. 1-2). Prior work (VGC-Bench) found
a specialist-generalist trade-off as the training team set grows from 1 to 64 teams (Sec. 2.2,
p. 2). The paper asks which training stage accounts for how well one policy plays a given team
(Abstract, p. 1).

## Method

### Setup

- Data: the VGC-Bench release `vgc-battle-logs-sv`, 813K Generation 9 open-team-sheet battle logs;
  the parser builds observation, legal actions and chosen action without later-turn information
  (Sec. 3.2, p. 3).
- Regulation G: 191,016 games with 60,925 distinct six-species identities; 1,500 identities are
  held out and 59,425 stay for supervised training. A replay is dropped if either player's identity
  is held out (Sec. 3.2, p. 3).
- Preview and cloning use Regulation G pooled with five adjacent regulations; PPO and evaluation
  use Regulation G only (Sec. 3.2, p. 3).
- Evaluation: poke-env's RandomPlayer, MaxBasePowerPlayer and Tera-capable SimpleHeuristicsPlayer
  (SH, the main opponent) on a local Showdown server (Sec. 4, p. 5).
- Per-team score: p_pilot(A) = (w_agent(A) + 1 - w_SH(A)) / 2, the agent's and SH's win rates when
  each pilots team A equally often; 0.5 is parity (Eq. 4, Sec. 4, p. 5).

### Architecture and sizes

- Team preview: a shared transformer (width 256, 4 layers, 8 heads) over each roster's nine
  categorical fields per Pokémon, cross-attending to the opponent's roster; heads score bring,
  lead, and all 15 lead pairs (Sec. 3.3, pp. 3-4).
- Battle state: 12 Pokémon tokens of 49 features and one field token of 22 features (610 inputs)
  into a relational transformer with a 384-wide output, concatenated with two 256-wide team
  embeddings to 896, shared by the policy and value heads (Sec. 3.4, p. 4).
- Joint action: autoregressive, π(a_A|s) π(a_B|s,a_A), left slot first (Eq. 1, Sec. 3.4, p. 4).
- Each legal candidate has a 29-feature vector and is scored in a softmax over the current legal
  set; up to 36 candidates per slot and 36×36 joint pairs (Eq. 2, Sec. 3.4, p. 4, Sec. 2.1, p. 2).

### Objective

- Preview: supervised on human bring-4/lead-2 choices, losers included; 998,500 samples
  (Sec. 3.3, p. 3).
- Battle policy: behaviour cloning by maximum likelihood, then a calibrated win-probability head
  on the shared encoder (Sec. 3.5, p. 4).
- PPO in two phases: against scripted players (random, max-base-power, a rule-based heuristic, SH),
  then adding a growing pool of frozen snapshots (Sec. 3.5, p. 4).
- Reward r_t = φ(s_{t+1}) - φ(s_t) with knockout, HP, boost and win-probability terms; φ is ±1 at
  the end of the game (Eq. 3, Sec. 3.5, pp. 4-5).

### Training and compute

- Preview model and cloned policy: about 20 GPU-hours each on one RTX 4090 host with 96 GB RAM;
  PPO on an Apple M4 Pro, stopped when SH win rate on held-out pools showed no trend over
  self-play (Sec. 3.6, p. 5).
- PPO steps, batch size and hyperparameters: not stated.

### Design choices

- Autoregressive joint action, because independent slot policies can't represent correlated
  randomisation (Sec. 3.4, p. 4); no ablation reported.
- Scoring candidates from features, over the legal set only (Sec. 3.4, p. 4); feature collisions
  matter (C9).
- A separate learned preview model (C3), cloning before PPO (C4), PPO (C2).
- No decision-time search: it lost to the raw policy (C10-C12).

## Assumptions

- A1: The game is Generation 9 VGC doubles with open team sheets: species, item, ability, moves and
  Terastal type are visible, stat allocation and nature are hidden (Sec. 3.2, p. 3).
- A2: A large corpus of human replays of the format and adjacent regulations exists (Sec. 3.2, p. 3).
- A3: Strength is measured against poke-env's scripted players, not humans or learned agents
  (Sec. 4, p. 5).
- A4: Teams are given; the agent does no team building (Sec. 1, p. 1).
- A5: Simulator teams use placeholder stats for both players: level 50, neutral nature, 252 HP /
  4 Sp. Def / 252 Speed EVs (Sec. 4, p. 5).
- A6: A held-out team is a new unordered set of six species; every one of its species still occurs
  in training data (Sec. 3.2, p. 3).
- A7: The 100 PPO teams are drawn by replay frequency, so they favour popular identities
  (Sec. 4, p. 5).
- A8: The held-out pools also set PPO's stopping point: training stopped when the SH win rate on
  them showed no trend over self-play (Sec. 3.6, p. 5).

## Claims

- C1: The full system (preview model, cloning, PPO) wins 55.2 ± 3.1% on in-corpus pools and
  55.9 ± 0.3% on held-out pools against SH (mean ± std over three 500-team pools, 1,000 battles
  each); against RandomPlayer 95.2 and 95.6%, against MaxBasePower 66.4 and 66.3%
  [A1, A2, A3, A4, A5, A6, A7, A8] (Table 2, p. 6).
- C2: Removing PPO (cloning only) drops the SH win rate from 55.2 to 22.2% in-corpus (55.9 to 21.8%
  held-out); PPO is the largest marginal effect [A1, A2, A3, A4, A5, A6, A7, A8] (Table 2, p. 6,
  Sec. 5.1, p. 5).
- C3: Replacing the learned preview with random selection lowers the SH win rate from 55.2 to 49.4%
  in-corpus (55.9 to 51.1% held-out) [A1, A2, A3, A4, A5, A6, A7, A8] (Table 2, p. 6).
- C4: PPO from scratch, without the cloned initialisation, wins 49.5% in-corpus (51.4% held-out)
  against SH, about 5 points below the full system [A1, A2, A3, A4, A5, A6, A7, A8] (Table 2, p. 6).
- C5: The pooled protocol can't resolve the in-corpus / held-out difference: a second pairing seed
  reverses its sign (55.7% in-corpus, 54.9% held-out) [A1, A3, A5, A6, A8] (Sec. 5.1, p. 5).
- C6: Holding a team out of preview and cloning barely changes the per-team score against SH:
  0.562 ± 0.002 in-corpus vs 0.554 ± 0.002 held-out (mean ± SE, 1,500 teams each; share of teams
  above 0.5: 80.3 vs 77.6%) [A1, A2, A3, A4, A5, A6, A8] (Table 3, p. 6, Sec. 5.2, p. 6).
- C7: The agent scores highest on the 100 teams PPO trained on: 0.634 ± 0.008, against 0.592 ±
  0.008 for 100 popularity-matched teams PPO never used and 0.559 ± 0.007 for 100 uniformly drawn
  ones; of the 0.075 gap, 0.042 is attributed to PPO and 0.033 to popularity
  [A1, A3, A4, A5, A7] (Table 3, p. 6, Sec. 5.3, p. 6).
- C8: Most of the spread of per-team scores within the in-corpus and held-out sets remains after
  subtracting a binomial sampling approximation at 250 games per role [A1, A3, A5, A6, A8] (Sec.
  5.4, p. 6).
- C9: On an earlier checkpoint, changing only the action featurisation (no retraining) raised win
  rate against Random, MaxBasePower and SH from 83, 42 and 30% to 93, 56 and 44% (1,000 games
  each, disjoint CIs); switches the features did not separate had been sampled uniformly
  [A1, A3, A5] (Sec. 6.1, p. 6).
- C10: Adding depth-1 equilibrium search to a trained policy lowers win rate against the
  rule-based heuristic from 60.2% [55.8, 64.4] to 29.8-35.6% in all eight variants (passive or
  greedy reply, argmax or sampling, PPO value or win-probability leaf; 500 games per cell)
  [A1, A3, A5] (Table 4, p. 7).
- C11: The search failure is due neither to the leaf evaluator (mean win rate 31.9 with the
  win-probability critic vs 33.1 with the PPO value, p = 0.42) nor to the opponent model (greedy
  vs ignoring the reply differ by less than a point, p = 0.85) [A1, A3, A5] (Sec. 6.2, p. 7).
- C12: The hand-written damage estimator the search relies on over-predicts damage: on human
  replays it lands in the 0.85-1.00 roll window 13.4% of the time and 35% of the knockouts it
  predicts don't happen; adding the omitted terms still leaves it far outside, because EVs and
  natures can't be recovered from a replay. The knockout differential goes from +0.5 without
  search to -1.0 with it [A1, A5] (Sec. 6.2, p. 7).
- C13: In the lowest per-team-score tenth of 3,000 teams, teams that declare no weather (+12 pp), no
  speed control (+16) or no terrain (+7), and teams that declare setup (+9), are over-represented
  [A1, A3, A5, A6, A8] (Fig. 4, p. 7, Sec. 6.3, p. 7).
- C14: In a small playtest against six players rated 1100-1500, the agent won 2 of 14 games; the
  paper calls the record descriptive, not an estimate of ladder strength [A1] (Sec. 6.4, p. 7).
- C15: On the PPO teams the agent wins 63.4% against SH and its cloned initialisation 27.6%; the
  36-point gain is in line with VGC-Bench's +31 to +35, though regulations and stat spreads differ
  [A1, A3, A5, A7] (Sec. 5.3, p. 6).

## Implementation notes

- Potential-based shaping omits the discount γ and updates the win-probability term during
  training, so the policy-invariance guarantee doesn't hold (source: Sec. 3.5, p. 5).
- The HP coefficient is annealed to zero (source: Sec. 3.5, p. 5).
- Spread moves take the 0.75 doubles modifier and account for ally damage (source: Sec. 3.4, p. 4).
- Pool-rate evaluation: 500 team pairs per pool, each played twice with the policies swapping teams;
  seed 42, seed 123 as the check (source: Sec. 4, p. 5).
- The battle policy samples from π; the preview model takes its highest-scoring selection
  (source: Sec. 4, p. 5).
- Reward coefficients, PPO settings and the relational transformer's depth are not given; poke-env
  0.15.0, format `gen9vgc2025regg` (source: Sec. 3, pp. 3-5, Sec. 4, p. 5).

## Limitations / open questions

- Games are against scripted opponents with a small human playtest; ranked best-of-three play is
  left for future work (Sec. 7, p. 8).
- Search needs a more accurate damage model; teams with no declared mode need a representation for
  longer plans (Sec. 7, p. 8).
- The search experiment can't separate search depth from simulator fidelity (Sec. 6.2, p. 7).
- The 0.033 popularity share may come from cloning seeing popular teams more often or from SH
  piloting them worse; the 0.042 PPO share mixes piloting those teams with facing them
  (Sec. 5.3, p. 6).
- Internal looseness: Table 4's caption says every search cell is 25-30 pp below the baseline, but
  its cells give 24.6 to 30.4 pp (Table 4, p. 7).
- Open question: the search study's opponent is "the rule-based heuristic" with a 60.2% baseline,
  apparently not SH (55% in Table 2); which teams were used is not said (Table 4 says
  only that all nine cells ran in one batch on the reported checkpoint).
- Open question: PPO's stopping point was chosen on the held-out pools (A8), so their held-out win
  rates may not be fully out of sample; the size of any effect is not measured.
- Open question: the in-corpus vs held-out split tests new combinations of known species only; no
  result covers a new species (A6).

## Related

- uses [[schulman2017proximal]]: PPO refines the cloned policy (Sec. 3.5, p. 4).
- related [[grigsby2025pokemon]]: offline-to-online Pokémon agent for Gen 1-4 singles from
  replays, without search; cited as Metamon (Sec. 2.2, p. 2).
- related [[karten2025pokechamp]]: LLM minimax agent for singles that searches with a simulator
  (Sec. 2.2, p. 2); here depth-1 search hurt for lack of an accurate doubles engine.
- related [[hu2024pokellmon]]: LLM agent for Pokémon singles, one of the agents that face no
  doubles joint actions (Sec. 2.2, p. 2).
- related [[cobbe2020procedural]]: the train-level vs new-level gap, with team compositions in the
  role of levels (Sec. 2.2, p. 2).
- related [[kirk2023survey]]: the generalisation survey the paper frames this with (Sec. 2.2, p. 2).
- related (our setting): untested, reader's view. Cloning then PPO on a small budget (the paper ran
  PPO on an Apple M4 Pro) is the path `lib/gthrl` offers for demonstrations; its held-out split, which
  separates what cloning and PPO each transfer, could be copied per level or per game. Connection to
  pixels, shmups, long-horizon memory, our GPU kernels or the PPU/splat graphics work: none.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
