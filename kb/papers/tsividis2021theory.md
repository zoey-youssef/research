---
id: tsividis2021theory
title: Human-Level Reinforcement Learning through Theory-Based Modeling, Exploration, and Planning
authors: [Pedro A. Tsividis, João Loula, Jake Burga, Nathan Foss, Andres Campero, Thomas Pouncy, Samuel J. Gershman, Joshua B. Tenenbaum]
year: 2021
venue: arXiv preprint
url: https://arxiv.org/abs/2107.12544
arxiv: 2107.12544
doi:
pdf_sha256: 5fa251c23a4694b1c566393ea25ce2125c41edfae71a99a49689f90c9fb14f23
tags: [model-based-rl, vgdl, program-induction, exploration, planning, human-comparison, games]
area: model-based-rl
area2: generalization
status: read
read: 2026-12-21
---

# Human-Level Reinforcement Learning through Theory-Based Modeling, Exploration, and Planning

## TL;DR

EMPA learns each small 2D game as a program in a hand-given game description language, with object
states supplied, and explores and plans with it. On 90 such games it is within 10x of human learning
efficiency on 79. Nothing is learned from one game and carried to another.

## Problem

Deep RL needs orders of magnitude more experience than people to learn a new game and generalises
poorly to variations of it. The authors ask what built-in knowledge would give human-like speed
(p. 2, p. 3).

## Method

### Setup

- 90 games in the Video Game Description Language (VGDL): 27 base games (17 from GVGAI, 10 designed
  by the authors) plus 1 to 4 variants each, 4 to 6 levels per game, shown with objects as plain
  coloured blocks (p. 22, p. 23).
- The agent gets the symbolic state: every object, its class and position, and collision events;
  fully observed (p. 25, Fig. 1, p. 5).
- It is told which object is the avatar, the avatar's type and projectile, and which objects are
  walls (p. 29).

### Architecture and sizes

- No neural network. A posterior over VGDL descriptions (object motion types, pairwise interaction
  rules from a fixed list, win and loss conditions on object counts) (p. 24, p. 27).
- Exploration sets goals to touch object pairs whose interaction is unknown (p. 29, p. 30).
- A best-first search planner simulates the most probable model, with goal, subgoal and distance
  rewards, novelty pruning and three planning modes (Alg. 1, p. 31, p. 32, p. 33).

### Objective

- Bayesian inference of the game description with a uniform prior over theories (Eq. 1-2, p. 8,
  p. 27).

### Training and compute

- No pretraining. Each game is learned from scratch within the run. The planner runs as long as it
  needs between actions, within node budgets and 24 h per game (p. 33).
- Comparisons: DDQN and Rainbow from pixels, up to 1 million steps per game, 3 seeds; EMPA 10 runs;
  300 human participants, 20 per game (p. 22, p. 23, p. 36).

### Design choices

- Theory-guided exploration rather than ε-greedy (C3).
- Subgoals, goal gradients and novelty pruning in the planner (C3).

## Assumptions

- A1: the game is expressible in the agent's VGDL subset: deterministic pairwise collision rules by
  object class, and win or loss when some class count reaches zero (p. 24, p. 27)
- A2: the true object-level state is given, not inferred from pixels (p. 25)
- A3: the avatar, its projectile and the walls are identified for the agent (p. 29)
- A4: unbounded thinking time between actions, the environment waiting for each keypress (p. 23,
  p. 33)
- A5: small 2D grid games with a handful of object classes, discrete time and discrete actions
  (p. 4, p. 7)

## Claims

- C1: On the 90 games EMPA's learning efficiency (share of levels won times levels won per step) is
  within 0.1x to 10x of humans' on 79, and above humans' on roughly two thirds of games
  [A1, A2, A3, A4, A5] (p. 10, Fig. 3, p. 12)
- C2: DDQN is more than 100 times less efficient than humans on 67 of 90 games, more than 1,000
  times on 45 and more than 10,000 times on 22; Rainbow does no better on average
  [A4, A5] (p. 10, p. 11)
- C3: Replacing theory-based exploration by ε-greedy, or removing the planner's subgoals, goal
  gradients or novelty pruning, makes the agent fail many games
  [A1, A2, A3, A4, A5] (p. 13, Fig. 4, p. 14)
- C4: A learned model carries to new levels of the same game with different layouts: after learning
  the rules it can plan a win at once, though it may still explore new object types
  [A1, A2, A3, A5] (p. 7, p. 50)
- C5: EMPA's mix of interactions with positive, instrumental, neutral and harmful objects is closer
  to humans' than DDQN's, and like humans it touches deadly objects only a few times
  [A1, A2, A3, A4, A5] (p. 17, Fig. 6, p. 18, p. 57)

## Implementation notes

- The DDQN comparison anneals ε over 100,000 steps, the best of three schedules, and Rainbow over
  150,000 (source: p. 36)
- Code and data were promised at github.com/tsividis/Theory-based-RL on publication (source: p. 4)

## Limitations / open questions

- It is open whether the approach works where the world does not match the agent's hypothesis space
  (p. 20). Non-deterministic interactions are not handled (p. 19).
- EMPA moves faster than people and always knows its actions; it lacks priors such as one win
  condition per game (p. 15).
- The deep RL agents are not presented as serious alternative accounts; they lack the built-in
  knowledge, and most of the compared window is their random exploration (p. 10, p. 11).
- The paper reports no set of games held out from the design of the agent's language and heuristics
  (reader's observation).

## Related

- related [[onoda2026exposures]]: also treats a game as a set of rules to be learned, with a neural
  model that pretrains on other games.
- related [[delfosse2024ocatari]]: supplies object states for Atari, the input EMPA assumes.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
