---
id: cote2018textworld
title: "TextWorld: A Learning Environment for Text-based Games"
authors: [Marc-Alexandre Côté, Ákos Kádár, Xingdi Yuan, Ben Kybartas, Tavian Barnes, Emery Fine, James Moore, Matthew Hausknecht, Ruo Yu Tao, Layla El Asri, Mahmoud Adada, Wendy Tay, Adam Trischler]
year: 2018
venue: Computer Games Workshop at IJCAI 2018 (arXiv v2 read)
url: https://arxiv.org/abs/1806.11532
arxiv: 1806.11532
doi: 10.1007/978-3-030-24337-1_3
pdf_sha256: 2dd45425bcbe08b7695d79fd32d3c7ed8dc3020a956316b4f1c278288a8c1e1d
tags: [textworld, text-games, benchmark, procedural-generation, reinforcement-learning, language-grounding, pomdp]
area: llm-agents
area2: rl-algorithms
status: read
read: 2026-12-05
---

# TextWorld: A Learning Environment for Text-based Games

## TL;DR

TextWorld is a Python sandbox that generates parser-based text games from logic rules and grammars,
tracks their exact state, and casts them as RL. On generated Treasure Hunter games, a random agent
over admissible commands outscores two competition agents on medium and hard levels.

## Problem

Text games need language understanding, memory, planning and exploration, with combinatorial
observation and action spaces; hand-authored ones such as Zork were beyond current learners, and
earlier text environments offered fixed game collections without control over difficulty or
generation (Sec. 1, pp. 1-2).

## Method

- A text game is a discrete-time POMDP `(S, T, A, Ω, O, R, γ)`; actions are word tokens forming a
  command `verb [noun phrase [adverb phrase]]` of at most L words from a vocabulary V (Sec. 2.2,
  pp. 4-5).
- Internally a generated game is an MDP whose state is a multiset of logical facts; transitions are
  linear-logic rules in a knowledge base; admissible actions come from one step of forward
  chaining; winning states satisfy all winning conditions (Sec. 3.1, pp. 8-10).
- Reward: in the general case only on reaching a winning state. Optional intermediate reward: the
  engine keeps a winning (not necessarily optimal) policy; positive if it gets shorter after a
  command, negative if longer, else 0 (Sec. 3.1-3.1.1, p. 10).
- Generation: random-walk maps (number of rooms, grid size, doors); objects spread uniformly;
  quests are action chains where each action needs what the previous one produced, without cycles,
  built by forward or backward chaining, creating missing facts as needed (Sec. 3.2.1-3.2.2,
  pp. 10-12).
- Text: context-free grammars for object names, room descriptions and instructions; instructions
  can list every quest action, only the last one, or none; "house" and "basic" themes (Sec. 3.2.3,
  pp. 12-13). Games compile through Inform 7 to Glulx (Fig. 3, p. 8).
- Interaction: a Gym-like `reset`/`step` API for generated and existing Z-machine or Glulx games.
  State gives feedback, description, inventory, location and score; generated games can also give
  the objective, admissible commands, intermediate reward and winning policy (Sec. 3.3, pp. 14-15).
- Difficulty can be reduced by revealing more state, restricting the vocabulary or verbs, symbolic
  names, or playing choice-based over admissible commands (Sec. 2.4, p. 7).

## Assumptions

- A1: Games are parser-based, single-agent text games (Sec. 2.1.1, p. 3, Sec. 6, p. 20)
- A2: Generated games have deterministic transitions, no state changes without a player action and
  no non-player characters (Sec. 2.4, p. 7, Sec. 6, pp. 19-20)
- A3: Quests are linear chains where each action depends on its predecessor (Sec. 3.2.2, p. 11,
  Sec. 6, p. 19)
- A4: World rules and text come from the authored knowledge base and context-free grammars
  (Sec. 3.1, p. 9, Sec. 3.2.3, p. 12)
- A5: Agents get a budget of 1000 steps per game; on the curated list they are assumed pre-trained
  or to carry prior knowledge (Sec. 5.1, p. 18, Sec. 5.2.1, p. 19)
- A6: The Treasure Hunter random baseline picks among admissible commands supplied by the engine,
  while BYU and Golovin are parser-based (Sec. 5.2.1, footnote 8, p. 19)

## Claims

- C1: TextWorld handles interactive play, state tracking and reward assignment, and lets users
  handcraft or generate games with control over difficulty, scope and language [A1, A2, A3, A4]
  (Abstract, Sec. 3, p. 7)
- C2: Generation can relax partial observability and reward sparsity, and sets of related games
  support curriculum, generalisation and transfer studies (stated as capabilities, not evaluated)
  [A1, A4] (Sec. 1, p. 2, Sec. 2.4, p. 7)
- C3: Most text games have sparse rewards, on the order of one positive reward every 10-20 steps on
  an optimal trajectory [A1] (Sec. 2.3, p. 6)
- C4: Curated list: 50 hand-authored games annotated with room count, max score and obstacle types;
  20 of Fulda et al.'s original 50 were replaced (parodies or no score) [A1]
  (Sec. 5.1, p. 17, App. B, pp. 26-27, Table 2)
- C5: On the curated list (1000 steps, resets on loss), the BYU, Golovin and Simple (uniform over a
  fixed command set) agents score low on a few games and zero on many, in normalised score; no
  agent wins [A1, A5] (Sec. 5.1, pp. 17-18, Fig. 9)
- C6: Some of those scores are artefacts: Advent starts at 36 points (all three tie), and Detective
  is mostly navigation, which suits the Simple agent [A1, A5] (Sec. 5.1, p. 18)
- C7: Treasure Hunter (100 one-life games per level, +1 right object, -1 wrong, 0 on timeout),
  average score at levels 1 / 5 / 10: random choice-based 0.35 / -0.16 / -0.14; BYU 0.75 / -0.33 /
  -0.04; Golovin 0.78 / -0.35 / -0.05 [A1, A2, A3, A4, A5, A6] (Table 1, Sec. 5.2.1, p. 19)
- C8: At levels 11 / 15 / 20 / 21 / 25 / 30: random 0.30 / 0.27 / 0.21 / 0.39 / 0.26 / 0.26; BYU
  0.02 / 0.01 / 0.02 / 0.04 / 0.00 / 0.04; Golovin 0.04 / 0.03 / 0.04 / 0.09 / 0.04 / 0.04
  [A1, A2, A3, A4, A5, A6] (Table 1, p. 19)
- C9: Average steps to end at levels 1 / 10 / 20 / 30: random 9.85 / 20.74 / 74.80 / 108.38; BYU
  85.18 / 1000 / 962.27 / 927.37; Golovin 18.16 / 609.16 / 907.67 / 918.88 [A1, A2, A3, A4, A5, A6]
  (Table 1, p. 19)
- C10: The random agent picks from admissible commands, so it is not directly comparable with the
  two parser-based agents; it only indicates level difficulty [A1, A5, A6] (footnote 8, p. 19)

## Implementation notes

- Treasure Hunter: random map, agent and two objects placed at random, the welcome message names
  the target. Levels 1-10: easy, 5 rooms, quest length 1 to 5; 11-20: medium, 10 rooms, 2 to 10;
  21-30: hard, 20 rooms, 3 to 20. Easy has empty rooms and no doors; medium adds closed doors and
  containers; hard adds locks (source: Sec. 5.2, p. 18).
- Simple agent commands: north, south, east, west, up, down, look, inventory, take all, drop, YES
  (source: footnote 7, p. 18).
- Code and documentation: http://aka.ms/textworld (source: footnote 2, p. 7).
- Seeds, library version and the generated evaluation games are not given (source: Sec. 5,
  pp. 17-19).
- The Springer proceedings version (DOI above, Computer Games, CCIS, 2019) was found through
  Crossref and not read; it may differ from arXiv v2 (source: assumption).

## Limitations / open questions

- Quests are simple linear chains; no time-based events, non-player characters or multi-user play;
  grammar-generated text struggles with continuity between sentences (Sec. 6, pp. 19-20).
- The benchmark set is preliminary (Sec. 5, p. 17).
- No learning agent is trained on generated games in this paper; the baselines are pre-built
  (Sec. 5, pp. 17-19).
- Reader: Table 1 has no variance, and the average score mixes wins, losses and timeouts, so it does
  not separate success rate from wrong-object picks.

## Related

- related [[shridhar2021alfworld]]: builds its text
  games on TextWorld
- related [[shridhar2020alfred]]: the embodied tasks ALFWorld
  pairs with TextWorld

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
