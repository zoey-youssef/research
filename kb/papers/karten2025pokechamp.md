---
id: karten2025pokechamp
title: "PokéChamp: an Expert-level Minimax Language Agent"
authors: [Seth Karten, Andy Luu Nguyen, Chi Jin]
year: 2025
venue: ICML 2025
url: https://arxiv.org/abs/2503.04094
arxiv: 2503.04094
doi:
pdf_sha256: 2c02e015432d300d7b007e7b755684760445c4ec60f783ecf658cf4a67d0ea19
tags: [llm-game-agent, pokemon, minimax-search, opponent-modeling, turn-based-games]
area: llm-agents
area2:
status: read
read: 2026-12-08
---

# PokéChamp: an Expert-level Minimax Language Agent

<!-- Read: arXiv v1 (6 March 2025), all 25 pages. The ICML 2025 camera-ready (PMLR 267) was not
     fetched and may differ. -->

## TL;DR

Depth-limited minimax over Pokémon singles where an LLM proposes own actions, predicts opponent
actions and scores leaves, and a damage calculator with usage statistics approximates transitions.
No training; 84% vs the Abyssal rule bot in Gen 9 OU arenas, and a projected 1300-1500 ladder Elo.

## Problem

LLM game agents plan poorly and lose to hand-coded bots, while exhaustive search over Pokémon's
branching, partially observed game is intractable (Sec. 1, pp. 1-2). The paper uses an LLM as a
prior to keep minimax search near human strategies (Sec. 1, p. 2).

## Method

### Setup

- Pokémon battle as a two-player partially observable Markov game with tree structure and perfect
  recall; binary win-or-loss reward (Sec. 2, p. 5, Sec. 3, p. 6).
- Singles only: one active Pokémon per player; main format Gen 9 OverUsed (custom teams,
  Terastallization), also Gen 8 Random Battles (Sec. 2, p. 4, Sec. 5.3, p. 12, App. B.2, p. 19,
  App. D, p. 23). Doubles is listed as a Showdown format and not evaluated (App. B.2, p. 19).
- Dataset the authors compiled: over 3 million Showdown battles across formats, more than 500k
  with Elo above 1600; the paper calls it a source for estimating transition probabilities and
  opponent policies, and tests action prediction on it (Sec. 5, p. 10).

### Architecture and sizes

- Minimax tree search over pure strategies, limited to depth k, choosing the action safe against
  adversarial play: max over own actions of min over opponent actions of the expected leaf value
  (Sec. 4, pp. 8-9, Fig. 4, p. 7).
- LLM as action prior: it samples a few candidate actions from a prompt with an LLM-generated team
  strategy, the observable state, the last N turns, a one-step-lookahead heuristic (turns to
  knock out) and the legal actions. A few tool actions are added, including the lookahead's best
  move and the Abyssal bot's best switch (Sec. 4.1, p. 9).
- LLM as opponent model: a similar prompt from the opponent's side samples likely opponent actions
  (Sec. 4.1, p. 9).
- LLM as value function at leaves: a score from stated positive factors (move effectiveness,
  remaining Pokémon, win probability) and negative ones (excessive switching, opponent
  effectiveness, speed disadvantage, opponent's remaining Pokémon and strength) (Sec. 4.1, p. 9).
- Transition model: hidden opponent stats are estimated from Showdown usage statistics (move
  pools, EV spreads, items) and LLM predictions of attack and defence from the history; the next
  state comes from a local Showdown simulator, with expected values in place of sampling misses
  and damage rolls (Eq. 2, pp. 8-9, Eq. 3, App. B.6, p. 21).
- The paper focuses on pure strategies and computes the action safe against adversarial play
  (Sec. 4, p. 8); that this max-min is how simultaneous choice is handled, with no mixed strategy,
  is the reader's reading, since the paper does not discuss simultaneity there.
- Models: GPT-4o-2024-05-13 or Llama 3.1 8B, used as a black box (Sec. 5.3, p. 13, Sec. 1, p. 2).
- Search depth k, number of sampled actions, history length N, LLM calls and tokens per decision
  and wall-clock per decision are not reported. The binding limit is the ladder clock: 150 s per
  player per game plus up to 15 s per turn (Sec. 4.1, p. 9, Sec. 5.3, p. 14).

### Objective

- No training: search returns the max-min action (Sec. 4.1, p. 9).

### Training and compute

- No LLM training or fine-tuning (Sec. 1, p. 2). Hardware for the Llama runs and API cost are not
  reported; computing resources came from Princeton Language and Intelligence (p. 15).

### Design choices

- LLM sampling of actions to prune the tree, plus tool actions (Sec. 4.1, p. 9). No ablation
  separates the three LLM modules or the tool actions.
- LLM leaf values at depth k instead of playing to the end, because of the clock (Sec. 4.1, p. 9).
- A faster variant where the LLM chooses between the one-step action and truncated search played
  worse on the ladder (C11).

## Assumptions

- A1: The format is Pokémon singles (one active Pokémon per side) on Showdown mechanics (App. B.2,
  p. 19).
- A2: A local simulator of the battle mechanics is available to step the search tree (Sec. 4.1,
  p. 9).
- A3: Usage statistics for the current metagame are available to estimate the opponent's hidden
  moves, stats and items (Sec. 4.1, p. 8).
- A4: The LLM already holds Pokémon knowledge from pre-training (Sec. 1, p. 2).
- A5: The game is treated as two-player zero-sum, and a pure-strategy max-min action is good enough
  (Sec. 4, pp. 7-8).
- A6: Arena opponents are the other agents compared: PokéLLMon (GPT-4o, self-consistency), the
  Abyssal rule bot, a one-step-lookahead bot, a max-power bot and a random bot (Sec. 5.3, p. 13).

## Claims

- C1: In Gen 9 OU with Terastallization and custom teams, win rate against Abyssal / arena Elo /
  mean turns: PokéChamp GPT-4o 84% / 1268 / 15.7; PokéChamp Llama 3.1 8B 56 / 1204 / 16.9;
  PokéLLMon GPT-4o 40 / 1020 / 22.6; Abyssal - / 1117 / 17.9; one-step lookahead 44 / 1107 / 17.9;
  max power 16 / 885 / 19.5; random 0 / 399 / 21.2; at least 25 matches per pair and 100 games per
  method [A1, A2, A3, A4, A5, A6] (Table 2, Sec. 5.3, p. 13).
- C2: In the same Gen 9 OU arena, PokéChamp GPT-4o beats PokéLLMon 76%, the Llama variant 56%, the
  one-step bot 76%, max power 80% and random 100%, with at least 25 matches per pair
  [A1, A2, A3, A4, A5, A6] (Fig. 7, p. 12, Sec. 5.3, p. 13).
- C3: PokéChamp with Llama 3.1 8B beats PokéLLMon with GPT-4o; the abstract and introduction give
  64% in their account of Gen 9 OU, while the Gen 9 OU matrix shows 83% and the Gen 8 random-battle
  matrix 64% [A1, A2, A3, A4, A5, A6] (Abstract, Sec. 1, p. 3, Fig. 7, p. 12, Fig. 9, p. 25).
- C4: In Gen 9 OU mirror matchups without Terastallization, win rate against Abyssal is 90%
  (PokéChamp GPT-4o), 83% (Llama), 60% (PokéLLMon GPT-4o) and 56% (one-step lookahead); the
  authors read this as team composition significantly affecting performance
  [A1, A2, A3, A4, A5, A6] (Table 3, Sec. 5.3, p. 13).
- C5: In the team matrix, pairwise win rates between five teams range from 0.42 to 0.58 [A1] (Fig.
  7, p. 12).
- C6: Gen 8 random battles without Dynamax, win rate against Abyssal: PokéChamp GPT-4o 70%, Llama
  64%, PokéLLMon GPT-4o 56%, one-step lookahead 44% [A1, A2, A3, A4, A5, A6] (Table 4, p. 24).
- C7: Gen 8 random battles with Dynamax, win rate against Abyssal / Elo / turns: PokéChamp GPT-4o
  56% / 1273 / 17.1; Llama 52 / 1184 / 19.1; PokéLLMon 36 / 1048 / 22.5; Abyssal - / 1213 / 19.0;
  one-step 16 / 998 / 18.9; max power 4 / 787 / 23.2; random 0 / 493 / 24.3
  [A1, A2, A3, A4, A5, A6] (Table 5, p. 24).
- C8: On the Gen 9 OU ladder against humans (1-7 September 2024; 150 s per player per game plus up
  to 15 s per turn; LLM not stated) about one third of games were lost on the clock; in the other
  two thirds PokéChamp won 76%, and after 50 games its Elo was above 1300 [A1, A2, A3, A4, A5] (Sec.
  5.3, p. 14).
- C9: For that Gen 9 OU ladder run (September 2024, about 50 games, 150 s plus up to 15 s per turn,
  LLM not stated), with timeout losses removed the authors estimate an Elo of 1300-1500, in the top
  30% to 10% of players, which they call expert level [A1, A2, A3, A4, A5]
  (Fig. 1, p. 2, Sec. 5.3, p. 14, Abstract).
- C10: Gen 9 OU ladder Elo ranges for other agents, estimated from their win rates against PokéChamp
  and anchored on its September 2024 run (about 50 games, 150 s plus up to 15 s per turn, LLM not
  stated for PokéChamp): PokéLLMon 1100-1300, Abyssal 1000-1180, random 1000-1005, against 1200 for
  the average player and 1687 for the top 500 [A1, A6] (Fig. 1, p. 2, Sec. 5.3, p. 14).
- C11: PokéChamp-Fast, where the LLM picks between the one-step action and a truncated search,
  scored 1150-1310 ladder Elo without converging (3 March 2025); the authors attribute the drop to
  metagame shift after the LLM's data cutoff [A1, A2, A3, A4] (Sec. 5.3, p. 14).
- C12: PokéChamp struggles against stall teams, switching often, which the authors attribute to
  limited lookahead and a value function that undervalues status and passive damage [A1, A2, A5]
  (App. C.1, p. 22, Fig. 8, p. 23, Sec. 5.3, p. 14).
- C13: It also struggles against frequent switching, repeating a move as the opponent switches in
  resisters, which the authors attribute to weak opponent modelling, shallow search and
  overcommitment; humans who knew they played it exploited this [A1, A2, A5] (App. C.2, p. 23,
  Sec. 5.3, p. 14).
- C14: Predicting the human action in replays, top-1 accuracy at Elo 1200 / 1400 / 1600 / 1800 is
  30/26/27/30% for the player and 16/16/13/15% for the opponent, top-5 58/43/53/66% and
  53/39/40/53%, against random baselines of 7% and under 1%; the replays are spectator views,
  reverse-engineered and padded with options by historical likelihood, and the paper gives neither
  the LLM nor the format [A3, A4] (Sec. 5.1, p. 10, Table 1, p. 11).
- C15: On 1000 Gen 8 one-on-one scenarios filtered to ones the Abyssal bot can win, PokéChamp wins
  86% and PokéLLMon 76% (the paper gives no LLM for this benchmark) [A1, A2, A3, A4, A5]
  (Sec. 5.2, p. 11).
- C16: The agent uses Terastallization and Dynamax strategically (illustrated examples, no counts)
  [A1, A2, A4] (Fig. 6, Sec. 5.2, pp. 11-12).
- C17: In the replay set, average game length rises with Elo, from 21.48 turns (1000-1199) to 30.86
  (1800+) in Gen 9 OU and from 19.56 to 25.46 in Gen 8 random battles [] (Fig. 5, p. 10).
- C18: The authors updated the local game engine, which they say significantly improves its accuracy
  and performance (no measurements) [] (Sec. 1, p. 3).
- C19: The framework (LLM action sampling, opponent modelling and value inside minimax) applies to
  general two-player zero-sum games and needs no extra LLM training [A2, A5] (Sec. 4, p. 7, Sec. 6,
  p. 15, Abstract).
- C20: Better performance is limited by opponent-model accuracy and the online compute budget, the
  authors expect wider and deeper search to help, and the static opponent model can be exploited
  [A5] (Sec. 6, pp. 14-15).
- C21: The authors compiled a Showdown dataset of over 3 million battles, more than 500k of them
  above Elo 1600, which they call the largest of its kind [] (Sec. 5, p. 10, Abstract).

## Implementation notes

- The depth, breadth and history length are not given; take them from the code at
  https://github.com/sethkarten/pokechamp, not read (source: assumption).
- Ladder time control is 150 s per player per game with up to 15 s added per turn (source: Sec. 2.1,
  p. 6, Sec. 5.3, p. 14).
- Replays are spectator views, so moves, teams and stats were reconstructed and padded with options
  by historical likelihood before action prediction (source: Sec. 5.1, p. 10).
- An example lookahead prompt lists turns-to-KO for each move, with and without Terastallization on
  either side (source: App. B.6, pp. 21-22).
- Counting all ladder games, the win rate would be roughly two thirds of 76%, about half; the paper
  does not report it (source: assumption).

## Limitations / open questions

- The abstract's 64% over PokéLLMon sits in its Gen 9 OU account, but Fig. 7 shows 83% there. The
  64% equals a cell of Fig. 9, which appears to be Gen 8 with Dynamax (its Abyssal column equals
  Table 5); it also equals Llama's rate against Abyssal in Table 4. The reader's reading is that the
  abstract took the Gen 8 cell (Fig. 7, p. 12, Table 4, Table 5, p. 24, Fig. 9, p. 25).
- The paper does not say which agent played the team-composition matrix, or which LLM played the
  ladder (Fig. 7, p. 12, Sec. 5.3, p. 14).
- The framework is called general, and only Pokémon is tested (Sec. 4, p. 7).
- The ladder Elo of 1300-1500 is an estimate with timeout losses removed; the stated observed
  figure is above 1300 after 50 games (Sec. 5.3, p. 14).
- Table 1's player row at Elo 1400 has top-2 (23%) below top-1 (26%), which a top-k accuracy cannot
  have (Table 1, p. 11).
- Both pairwise matrices give the max-power and random bots 0.00 against each other (Fig. 7, p. 12,
  Fig. 9, p. 25).
- The exact relation between the max-min action and a best response is left open (Sec. 6, p. 14).
- The authors ask others to limit ladder evaluation and compare agents against agents instead
  (Sec. 7, p. 15).
- Open question: the mirror-match experiment also removes Terastallization, so it does not isolate
  the effect of team composition (C4, C5).
- Open question: with at least 25 games per pair, matrix cells have wide intervals; none are given.
- Open question: how much each LLM module contributes is untested; the tool actions and lookahead
  text may carry much of the gain over PokéLLMon.

## Related

- extends [[hu2024pokellmon]]: adds minimax search with LLM modules to LLM Pokémon play, and uses
  PokéLLMon as the main LLM baseline.
- related [[schrittwieser2020mastering]]: also a search with a prior, a value estimate and a
  transition model, but there all three are learned and the search is MCTS.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
