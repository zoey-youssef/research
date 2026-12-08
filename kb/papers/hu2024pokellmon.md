---
id: hu2024pokellmon
title: "PokéLLMon: A Human-Parity Agent for Pokémon Battles with Large Language Models"
authors: [Sihao Hu, Tiansheng Huang, Ling Liu]
year: 2024
venue: arXiv preprint
url: https://arxiv.org/abs/2402.01118
arxiv: 2402.01118
doi:
pdf_sha256: 90fe2a093f6d113d3d9d9b100cedc38a0cfe9f3f120de993ac7d97c307e079ef
tags: [llm-game-agent, pokemon, prompting, retrieval, turn-based-games]
area: llm-agents
area2:
status: read
read: 2026-12-08
---

# PokéLLMon: A Human-Parity Agent for Pokémon Battles with Large Language Models

## TL;DR

An LLM picks moves in Pokémon Showdown singles from a text state, with battle feedback in context,
retrieved type and effect facts, and 3-sample voting; no training. It wins 49% of 105 ladder and
56% of 50 invited battles; attrition and baiting remain failures (panic switching: CoT's, cut by SC).

## Problem

LLMs asked to play Pokémon battles hallucinate type relationships and, with chain-of-thought,
switch repeatedly out of bad matchups; GPT-4 alone wins 26% against a scripted heuristic bot
(Sec. 5, p. 4). The paper builds a text environment on Pokémon Showdown and three prompting-time
additions, with no weight updates (Sec. 1, p. 2).

## Method

### Setup

- Environment built on poke-env (Sahovic) over the Pokémon Showdown server: each turn the server
  message is parsed into text with four parts: own team (on and off field), opponent team (some
  attributes unknown), battle field (weather, entry hazards, terrain) and a queue of earlier turn
  logs. The LLM outputs one action, a move or a switch (Sec. 4, p. 3, Fig. 4, p. 4).
- Format: one-to-one random battles, six random Pokémon per side; the action set is four moves
  and up to five switches (Sec. 1, p. 1, Sec. 3.2, p. 3). The online battles are eighth-generation
  (Sec. 7, p. 7). No doubles, no team preview or team building is described.
- Simultaneous moves: both players choose at the start of each turn and the engine executes both
  (Sec. 3.2, p. 3). The agent does not model the opponent's choice (Sec. 7.2, p. 8).
- Hidden information: unrevealed opponent attributes are shown as unknown in the text state
  (Fig. 4, p. 4); no belief over opponent sets is described.

### Architecture and sizes

- The LLM is the whole policy: the framework shows no search over game states, learned value, world
  model or opponent model (reader's reading of Fig. 5, p. 5; a ToT variant is tested, C5). Models
  tried: LLaMA-2, GPT-3.5, GPT-4 (Sec. 5, p. 3); the ablations build on
  GPT-4 (Table 3, p. 5).
- In-context reinforcement learning (ICRL): earlier turns carry four kinds of text feedback: HP
  change, move effectiveness (including immunity), execution order (a rough speed estimate) and
  the move's actual effects (Sec. 6.1, p. 5).
- Knowledge-augmented generation (KAG): the state is annotated with type strengths and weaknesses,
  and with ability and move effects retrieved from a "Pokédex" collected from Bulbapedia, for the
  Pokémon on the battlefield (Sec. 6.2, p. 6).
- Consistent action generation: self-consistency (SC, k=3) generates three actions
  independently and takes the most voted one (Sec. 6.3, p. 6).
- LLM calls per decision: the compared variants are one direct (input-output) generation, CoT (a
  thought, then an action), SC (three generations) and ToT (three options, the LLM picks the best
  itself) (Sec. 6.3, p. 6). Latency, token counts and temperature are not reported.

### Objective

- none

### Training and compute

- none

### Design choices

- Text feedback in context instead of a numeric reward (C3).
- Explicit type annotations rather than leaving the LLM to infer them from type names (C4).
- Voting over independent samples instead of conditioning the action on a reasoning chain
  (C5, C6).

## Assumptions

- A1: The game is Pokémon Showdown random-battle singles: six random Pokémon per side, one on the
  field each (Sec. 3.2, p. 3, Sec. 7, p. 7).
- A2: The opponent in the ablations is poke-env's scripted heuristic bot (Sec. 5.1, p. 4).
- A3: In the bot ablations the LLM behind the strategies is GPT-4 (Sec. 6.1, Table 3, p. 5).
- A4: State and actions are discrete and translated to text from the server's messages (Sec. 1,
  p. 1, Sec. 4, p. 3).
- A5: Turn-based play leaves the LLM's inference time out of the performance (Sec. 1, p. 1).
- A6: Type chart and move and ability descriptions are available as text to retrieve (Sec. 6.2,
  p. 6).
- A7: The online agent runs GPT-4 with SC k=3; the paper names neither for the online battles
  (reader's inference, Fig. 5, p. 5, Sec. 7, p. 7).

## Claims

- C1: Against the heuristic bot, plain LLMs lose: win rate (battles) GPT-4 26% (100), GPT-3.5 4%
  (100), LLaMA-2 8% (200), versus MaxPower 10.4% (200), Random 1.2% (200) and human ladder players
  59.84% (254) [A1, A2, A4] (Table 1, p. 4).
- C2: On 324 attack-type against defender-type questions, LLaMA-2 and GPT-3.5 hallucinate severely;
  GPT-4 is best, with a stated accuracy of 84.0%; its table has 37 of 51 super-effective, 185 of
  204 standard, 32 of 61 ineffective and 8 of 8 no-effect pairs right [] (Table 2, Sec. 5.2, p. 4).
- C3: Adding ICRL to GPT-4 raises the win rate against the bot from 26% to 36% and the battle score
  from 4.65 to 5.25, over 100 battles each [A1, A2, A3, A4] (Table 3, p. 5).
- C4: Added on top of ICRL (36% win rate, 100 battles per row), type annotations give 55%, move
  and ability effect text 40%, and both (KAG) 58% [A1, A2, A3, A4, A6] (Table 4, p. 6).
- C5: On top of ICRL and KAG (58%, 100 battles per row), CoT lowers the win rate to 54%, SC (k=3)
  raises it to 64% (above the human 59.84%) and ToT (k=3) gives 60% [A1, A2, A3, A4, A5, A6]
  (Table 5, p. 6).
- C6: CoT causes panic switching: facing a powerful opponent it switches in consecutive turns. Share
  of active switches whose previous action was also a switch (CS1) is 10.77% with CoT, 6.21% for the
  ICRL+KAG baseline, 5.88% ToT and 1.99% SC; switch rates are 26.15%, 17.05%, 19.70% and 16.00%
  [A1, A2, A3, A4, A6] (Sec. 6.3, p. 6, Table 6, Fig. 9, p. 7).
- C7: In Gen 8 ladder battles against random humans (25-26 January 2024) the agent won 48.57% of
  105 battles, mean battle score 5.76; the paper calls this human-parity, comparable to ladder
  players, and the first such result for an LLM agent in tactical battle games. No rating (Elo or
  GXE) is reported [A1, A4, A5, A6, A7] (Table 7, Sec. 7.1, p. 7, Sec. 1, p. 2).
- C8: Against one invited player with over 15 years of Pokémon experience, taken by the authors to
  represent the average ability of human players, the agent won 56% of 50 battles
  [A1, A4, A5, A6, A7] (Table 7, Sec. 7, p. 7).
- C9: The agent is weak to attrition play (boosted defence and repeated recovery): it wins 18.75% of
  16 ladder battles where the human used it against 53.93% of 89 where not (where, the authors say,
  it outperforms ladder players); they attribute the weakness to keeping no long-term plan across
  turns [A1, A7] (Table 8, Fig. 11, Sec. 7.2, p. 8).
- C10: Experienced humans can bait the agent with switches, because it decides from the current
  state without predicting the opponent's next action (one illustrated battle) [A1, A7]
  (Fig. 12, Sec. 7.2, p. 8).
- C11: With KAG the agent seldom errs in choosing the effective move or a suitable switch-in, and it
  plays attrition itself with moves such as Toxic and Recover (observations, no counts) [A1, A6, A7]
  (Sec. 7.2, pp. 7-8).
- C12: The authors assert the architecture is general and can be adapted to LLM agents in other
  games to address hallucination and action inconsistency [] (Sec. 8, p. 8).

## Implementation notes

- The agent that played humans is PokéLLMon, defined as equipped with all three strategies
  (source: Fig. 5, p. 5, Sec. 7, p. 7); that its LLM is GPT-4 and its k is 3 is assumed (A7).
- The GPT-4 version, temperature, prompt wording, the length of the history queue and the handling
  of an invalid or tied vote are not given in the paper (source: assumption).
- Battle score is the opponent's fainted Pokémon plus one's own unfainted ones, so the two scores
  sum to 12 (source: Sec. 5.1, p. 4).
- CS2 is the share of active switches where at least one of the previous two actions was a switch
  (source: Sec. 6.3, p. 7).
- Code and battle logs: https://github.com/git-disl/PokeLLMon, not read (source: Abstract).

## Limitations / open questions

- The GPT-4 accuracy printed as 84.0% does not match Table 2's counts, whose diagonal is 262 of 324,
  80.9% (Table 2, Sec. 5.2, p. 4).
- Humans sometimes forfeit when they expect to lose, which the paper gives as why ladder battles
  have fewer turns; that the 105 battles include such forfeits is the reader's inference
  (Sec. 7.1, p. 7).
- The claim of generality to other games is not tested on any (Sec. 8, p. 8).
- No long-term plan across turns, and no opponent action prediction; both are left to future work
  (Sec. 7.2, p. 8).
- Open question: 100 battles per ablation row and no confidence intervals; gaps such as 58% vs 64%
  (C5) may be within noise.
- Open question: the ladder result is a win rate against matchmade opponents of unstated rating, so
  it does not place the agent on the ladder's skill scale.
- Open question: cost and latency per decision with three GPT-4 calls are not reported.

## Related

- related [[wang2024voyager]]: another LLM agent playing a game (cited, Sec. 2), which writes and
  keeps code skills where this one picks an action each turn.
- related [[shinn2023reflexion]]: text feedback in context improves later actions without
  training; across trials there, within one battle here.
- related [[yao2023react]]: there too, voting over samples (CoT-SC) beats a single CoT chain
  ([[yao2023react#C1]]), on question answering rather than a game.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
