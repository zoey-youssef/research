---
id: atrey2020exploratory
title: "Exploratory Not Explanatory: Counterfactual Analysis of Saliency Maps for Deep Reinforcement Learning"
authors: [Akanksha Atrey, Kaleigh Clary, David Jensen]
year: 2020
venue: ICLR 2020
url: https://arxiv.org/abs/1912.05743
arxiv: 1912.05743
doi:
pdf_sha256: 6bcbc1af5c6cc84e3494d83bc2660cd8541a77ea400d6398cce66f5860bfa641
tags: [saliency, interpretability, intervention, counterfactual, atari, a2c, toybox]
area: rl-algorithms
area2: representation-learning
status: read
read: 2026-12-23
---

# Exploratory Not Explanatory: Counterfactual Analysis of Saliency Maps for Deep Reinforcement Learning

## TL;DR

Tests three saliency-map readings of A2C agents by changing Breakout and Amidar states: tunnel
saliency depends on location, score saliency under-determines reward, enemy saliency barely depends
on distance. The authors conclude maps are for exploring, not explaining.

## Problem

Deep RL papers use saliency maps as evidence about what an agent represents and why it acts, but
those readings are rarely tested and often cannot be (Sec. 1, Sec. 3, p. 1, p. 5).

## Method

### Setup

- A survey of how deep RL papers use saliency maps, then three case studies on trained agents
  (Sec. 3, Sec. 5, p. 4, p. 6).
- Hypotheses take the form "concept set X is salient ⇒ the agent has learned representation R
  resulting in behaviour B" (Sec. 4, p. 6).
- Interventions change the game state in ToyBox, a parameterised reimplementation of Atari games,
  so the image stays one the game could draw (Sec. 4, p. 6).
- Saliency on an object is the average over a bounding box around it (Sec. 4, p. 6).
- Three map methods: Jacobian (Wang et al. 2016), blur perturbation (Greydanus et al.) and
  object masking by template matching (Iyer et al. 2018) (Sec. 3, Sec. 5, p. 4, p. 6).
- Three intervention classes: distortion (pixels only), semantics-preserving (pixels and state),
  fat-hand (also the concepts of interest) (Sec. 2.2, Table 1, p. 3, p. 4).

### Architecture and sizes

- A2C with the CNN of Mnih et al. 2015, OpenAI Baselines, one model per game on Breakout and
  Amidar; the authors call the choice of model arbitrary (Sec. 5, App. B, p. 6, p. 14).

### Objective

- A2C: value coefficient 0.5, policy coefficient 0.01 as Table 4 prints them, discount 0.99
  (Table 4, p. 14).

### Training and compute

- 40 million iterations, RMSProp, learning rate 7e-4 with a linear schedule, gradient clip 0.5
  (App. B, Table 4, p. 14).
- Hardware, time and seed counts are not stated.

### Design choices

- Intervene on game state, not pixels: pixel edits make images the game cannot produce, for which
  the network's function may be undefined (C2) (Sec. 2.1, Sec. 4, p. 2, p. 6).
- Check the observed statistical dependence first: it can reject a hypothesis without an
  intervention (C9) (Sec. 6, p. 10).

## Assumptions

- A1: The environment's state can be changed and re-rendered, as ToyBox allows (Sec. 4, p. 6).
- A2: The agent is feed-forward; repeated interventions would not work well on recurrent agents,
  which can memorise (Sec. 6, p. 10).
- A3: A policy that has learned the concept behaves, and is salient, the same way under state
  changes that preserve the concept (Sec. 4, p. 6).
- A4: An object's saliency is measured as the mean over its bounding box (Sec. 4, p. 6).
- A5: The agents are A2C CNN policies on Breakout and Amidar, two deterministic Atari games
  (Sec. 5, p. 6).

## Claims

- C1: Of 90 papers examined, 11 used maps as evidence, giving 46 claims: 40 (87%) propose what the
  policy has learned, and only 3 (7%) come with any further evidence [] (Sec. 3, Table 2, p. 4,
  p. 5).
- C2: The pixel changes used to compute saliency (recolouring, grey masks, blur, masking objects)
  are not naturalistic: they make images inconsistent with the game, on which the learned function
  may not be well defined [] (Sec. 2.1, p. 2, p. 3).
- C3: In Breakout, saliency on a tunnel is weaker when the bricks are shifted left and stronger when
  shifted right, and is not symmetric when ball and paddle are moved too, so a tunnel's saliency
  is confounded with its location and does not show the agent learned to aim at tunnels
  [A1, A2, A3, A5] (Sec. 2, Sec. 5, Fig. 1, Fig. 3, p. 2, p. 7).
- C4: In Amidar, resetting or randomising the displayed score every 5-20 steps lowers reward much
  more than fixing or decrementing it, while the authors find the score's saliency patterns follow
  the original closely (specifically, similar for the control, fixed and decremented scores, while
  the two non-ordered ones degrade performance), so saliency under-determines behaviour
  [A1, A2, A3, A4, A5]
  (Sec. 5, Fig. 4, p. 7, p. 8).
- C5: Correlation between the change in reward and the change in score saliency under those four
  interventions is weak: Pearson r 0.041 to 0.274 for object maps, -0.10 to -0.02 for perturbation
  maps and 0.149 to 0.286 for Jacobian maps [A1, A2, A4, A5] (Table 6, p. 21).
- C6: In Amidar, object saliency of each of five enemies barely depends on its distance to the
  player: observed slopes are within -0.008 to 0.004 (r from -0.298 to 0.119), and moving
  the enemy gives r within -0.063
  to 0.039 with p at least 0.47 [A1, A2, A3, A4, A5] (Sec. 5, Fig. 5, Table 3, p. 8, p. 9).
- C7: Perturbation and Jacobian maps also show no substantial causal dependence on enemy distance:
  observed r is -0.320 to -0.191 for perturbation maps (all p below 1e-8) and -0.145 to -0.055 for
  Jacobian maps (p below 0.05 for four of five), but moving enemies, only one perturbation case has
  p below 0.05 (r = -0.126), and Jacobian saliency does not change at all [A1, A2, A3, A4, A5] (Fig. 10, Fig. 11, Table 7-8, p. 22, p. 23).
- C8: Saliency maps cannot be trusted to reflect causal relationships between semantic concepts and
  agent behaviour; use them to explore and form hypotheses, not to explain [A3, A5]
  (Sec. 6, Sec. 7, p. 9, p. 10).
- C9: Observed statistical dependence alone can give strong evidence against a causal reading, as
  for enemy distance [] (Sec. 6, p. 10).
- C10: Maps are commonly read subjectively and as unfalsifiable stories, with researchers'
  expectations shaping which concepts and behaviours they see [] (Sec. 3.2, p. 5).

## Implementation notes

- Score interventions: reset to 0, or a random value in [1, 200], every 5-20 steps; a fixed value
  in [0, 200]; or 3000 counting down by 1-20 per step (source: Sec. 5, p. 7).
- Score saliency is averaged over a 25×15 box, over 50 samples of the first 1000 steps; after an
  agent dies the last reward is carried on and saliency is set to zero (source: Sec. 5, p. 7).
- Enemy study: 1000 frames, 7×7 boxes, Manhattan distance, each salient enemy moved closer or
  farther (source: Sec. 5, p. 8).
- The moves are by -4, -2, 2 and 4; their unit is not stated (source: Fig. 5, p. 9).
- A brick shift like case study 1 could be done by editing pixels where the simulator cannot be
  changed (source: Sec. 6, p. 10).
- Authors' code, not read here: github.com/KDL-umass/saliency_maps (source: footnote 2, p. 6).

## Limitations / open questions

- Only feed-forward agents were analysed (Sec. 6, p. 10).
- The agent's learned concepts may differ from the environment's latent variables (Sec. 6, p. 9).
- Three hypotheses, two games, one model each, no seed variation; hypotheses were picked by
  watching episodes, so no rate of how often a map's story fails follows (Sec. 5, p. 6).
- Internal inconsistency: the text says the score correlations have insignificant p-values "for all
  but one intervention", but Table 6 gives p below 0.001 for three of the four object-map
  correlations and only `fixed` (p = 0.20) is insignificant (p. 8, p. 21).
- Reader's observation: Fig. 4b shows score saliency under reset and random scores falling to near
  zero, unlike the original, against the text's "follow the original trajectory very closely";
  the zeroing after death may explain part of it. The next sentences narrow it: "the salience
  intensity patterns are similar for the control, fixed, and decremented scores, while the
  non-ordered score interventions result in degraded performance". The two that hurt reward are
  the two whose saliency falls away, also for Jacobian maps (Fig. 9b), so the evidence for
  under-determination is weaker than the broad sentence suggests (p. 7, p. 8, p. 22).
- Reader's observation: C9's use of enemy distance fits the object maps better than the others.
  For perturbation maps (and four of five Jacobian ones) a dependence is observed, and only the
  intervention removes it (Table 7-8, p. 23).
- Reader's observation: the score interventions that hurt reward (C4) show the agent's play does
  depend on the score display; it was the intervention, not the map, that showed it.
- Reader's observation: "no correlation" between enemy distance and object saliency is stronger
  than Table 3 shows: enemies 3 and 4 have observed p below 0.001, with r = 0.12 and -0.28. Enemy 2's
  r = -0.298 sits oddly with p = 0.35 (p. 9).
- Reader's observation: Table 8's interventional rows are all exactly 0, p included, so the
  Jacobian measure did not move at all; the paper does not say why (p. 23).
- No map is compared with an untrained or randomised network.

## Related

- related [[greydanus2018visualizing]]: tests its blur-perturbation method, and lists its Atari
  strategy readings among claims made without further evidence (C1).
- related [[adebayo2018sanity]]: cited as prior evaluation of saliency maps for image classifiers;
  this work tests the readings by intervention instead of randomization.
- related [[wang2016dueling]]: its Jacobian maps are one of the three methods tested.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
