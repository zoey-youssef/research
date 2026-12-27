---
id: immertreu2026worldmodel
title: "Emergence of a minimal world model in model-free agents – shaped by the body it helps regulate"
authors: [Mathis Immertreu, Achim Schilling, Thomas Kinfe, Patrick Krauss]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2612.37772
arxiv: 2612.37772
doi:
pdf_sha256: 7dc711ebb5f402e61024851e5c2bd6176889a044903d70f5bc1a041986c87c3d
tags: [memory, lstm, probing, causal-interventions, partial-observability, ppo, neural-mmo, survival]
area: memory
area2: world-models
status: read
read: 2026-12-27
---

# Emergence of a minimal world model in model-free agents – shaped by the body it helps regulate

## TL;DR

Probes and edits the 64-unit LSTM state of PPO survival agents in Neural MMO. The state holds
position, recent path and out-of-view resources; editing it changes behaviour, and showing the
agent thirst or hunger changes how long the memory is kept.

## Problem

Model-free agents have been found to encode position, maps or plans, in separate studies (p. 1).
It was open whether a small recurrent agent under partial observability forms such a model and
uses it, how its bodily needs regulate it, and how world and training shape it (p. 1). Decoding
alone does not show this: the state must hold more than the observation, and behaviour must
change when that content is changed (p. 1).

## Method

### Setup

- Neural MMO 2.1.2 with only terrain, resource, combat and progression systems; ten agents on a
  33×33 playing area, episodes of at most 2,048 steps, no respawn (p. 12).
- Each agent sees a 3×3 tile crop, up to ten entity rows of 15 features (its own health, food,
  water and time alive among them) and an action mask; absolute coordinates are removed (p. 12).
  Actions: move (four directions or stay), attack style, attack target (p. 12).
- Reward is 0.01 times the change in health, −1 on death (Eq. 1, p. 12).
- Four map types: resource tiles spread so that no view holds two ("structured") or placed at
  random ("unstructured"), with 64 or 45 tiles, half water and half foliage (p. 12).

### Architecture and sizes

- Tile encoder (32-dim embedding, two 3×3 convolutions with 32 and 8 kernels, linear) and entity
  encoder, concatenated, projected to 64, fed to one LSTM layer of 64 units; linear heads for
  actions and value (p. 12, Fig. S8). State reset at each life (p. 13).
- One policy shared by all agents (p. 13).

### Objective

- PPO with GAE, entropy bonus and Adam (p. 13); discount 0.99, λ 0.95, entropy 0.02, value
  coefficient 0.5 (Table S18, p. 47).

### Training and compute

- 2,000 updates of 65,536 agent steps (1.3×10^8 in all), BPTT over 8 steps, checkpoint every 25
  updates (p. 13); learning rate 1.5×10^-4, minibatch 128 sequences, 2 epochs (Table S18, p. 47).
- Five seeds per map type at update 2,000, seeds 1–3 also followed through training; five
  memoryless control runs (state reset every step) on structured 64 (p. 10).
- Hardware: NHR@FAU HPC resources, no times given (p. 17).

### Design choices

- Probes: ridge regression on cell state c plus observations X against a control on X plus c
  shuffled across records; gain = 1 − err(c,X)/err(c_shuffled,X), in tiles on held-out maps
  (Eq. 2, Eq. 3, pp. 13–14). Ridge rather than an MLP so the probe can't learn the task, and
  because the policy's heads are linear (p. 14) (C1).
- Edits: smallest Mahalanobis-length change of c that makes a linear read-out decode a chosen
  value, held 16 steps against an unedited shadow copy (Eq. 4, p. 15). Fade moves the decoded
  offset a share α toward the population mean; rotation turns it; a "blind" write of equal size
  leaves the read-out unchanged, as the control (pp. 14–15) (C11, C12, C13).
- Perceived body: the water or food value in the observation is set to 10 or 95, leaving the
  state untouched (p. 16) (C18, C19).
- Retention: replay a life, split it at age 8 into copies edited ±0.5 along a read-out, run 8
  more observations with water or food low or high, measure how far apart they still decode
  (p. 16) (C21).

## Assumptions

- A1: The memory is an LSTM trained by PPO (pp. 12–13).
- A2: The world is the modified Neural MMO grid: 3×3 egocentric view, no coordinates, four-way
  movement (p. 12).
- A3: The only reward is the change in health, −1 on death (p. 12).
- A4: The structured 64-tile map, where no view holds two resource tiles; other map types are a
  separate claim where stated (p. 10, p. 12).
- A5: Contents are read and edited along linear read-outs of the cell state (p. 10, pp. 14–15).
- A6: The body levels are part of every observation, so need can be changed by editing the
  observation (p. 7, p. 16).
- A7: The LSTM has 64 units (p. 12).
- A8: Training backpropagates through 8 steps (p. 13).
- A9: Ten agents share one policy (pp. 12–13).

## Claims

- C1: The cell state holds position, displacement since spawn and offsets to out-of-view water and
  foliage beyond what the current view gives, and offsets to where the agent stood 8 or 32 steps ago
  beyond what the views of those steps give; in a memoryless control the mean gain is 0.00–0.13 for
  every target (highest single seed 0.20), and a perceptron probe reads similar or larger gains
  except the 8-step path at age 16 [A1, A2, A3, A4, A5, A7, A8, A9] (Fig. 2, pp. 4–5, p. 21).
- C2: Where the agent is fades with age: the spawn-offset gain falls from 0.56–0.60 at age 8 to
  0.02–0.21 at age 64, position alike, and both then level off [A1, A2, A3, A4, A5, A7, A8, A9]
  (Fig. 2a, pp. 4–5).
- C3: Beyond the current view, the main water (the one drunk from most) and the nearest foliage seen
  keep mean gains of 0.22–0.35 from age 16 to 256 [A1, A2, A3, A4, A5, A7, A8, A9] (Fig. 2b, pp.
  4–5).
- C4: Beyond the last 32 views, the 32-step offset, nearest water and main water fall to 0.07 or
  less from age 64 on, nearest foliage stays at 0.13–0.23, and the 8-step offset falls only from
  0.26 to 0.18 between ages 16 and 64 [A1, A2, A3, A4, A5, A7, A8, A9] (Table S6, pp. 24–26).
- C5: The path code (8-step offset at age 16, beyond the path's views, at equal trip length)
  rises within a few dozen updates, peaks at 100–300 and loses 24–68% of its peak by update
  2,000, on all four map types (seeds 1–3) [A1, A2, A3, A5, A7, A8, A9] (Fig. 2d, pp. 4–5).
- C6: At update 2,000 the four map types overlap on the 8-step offset at ages 16 and 32, but at
  age 64 unstructured-map agents hold less (gain 0.05–0.08 against 0.13–0.20)
  [A1, A2, A3, A5, A7, A8, A9] (Fig. 2e, pp. 4–5).
- C7: Agents with memory return to their main water on 36–50% of trips against 18–35% for the
  memoryless control, more directly (efficiency 0.75–0.85 against 0.60–0.69), and live longer
  (median 98–108 steps against 64–67) [A1, A2, A3, A4, A7, A8, A9] (Fig. S2, p. 26).
- C8: A 256-unit LSTM holds more than a 64-unit one at age 32 (perceptron probe, 32-step offset
  beyond the last 8 views 0.36–0.49 against 0.12–0.30 on three maps, one seed each, update
  5,000) [A1, A2, A3, A5, A8, A9] (p. 27).
- C9: Training with 16-step rather than 8-step backpropagation changes a 64-unit network's probe
  gains by at most 0.06 (one pair on a pilot map, update 2,700) [A1, A2, A3, A5, A7, A9] (p. 27).
- C10: On Neural MMO's original maps the 8-step offset beyond the last 8 views at age 32 reads
  0.07 (Easy) and 0.03 (Hard), two seeds each, not matched for trip length [A1, A2, A3, A5, A7, A8]
  (Table S4, p. 23, p. 27).
- C11: Rotating the remembered 8-step path turns thirsty and hungry walking agents' course by
  about the same angle (within 7–17° on average); sated agents, mostly walking back already,
  keep heading back [A1, A2, A3, A4, A5, A7, A8, A9] (Fig. 3a, pp. 5–6).
- C12: Fading the remembered path lowers thirsty and hungry agents' forward progress from
  0.12–0.19 tiles per move intact to −0.11–0.00 at full removal; an equal-sized blind write
  leaves it unchanged [A1, A2, A3, A4, A5, A7, A8, A9] (Fig. 3b, pp. 5–7).
- C13: Fading the remembered offset to the main water while the agent approaches it out of view
  lowers the share of first drinks within 16 steps taken there: a least-squares slope over five
  fade levels of 0.3–20.1 points from intact to removed (across seeds and needs); on average a
  blind write changes it far less, though by more (about 1–3 points) than the range's low end
  [A1, A2, A3, A4, A5, A7, A8, A9] (Fig. 3c, pp. 6–7, p. 15).
- C14: The same removal also lowers drinking from any water within 16 steps by 1.6–15.7 points;
  thirsty agents reach the main water less within 8 and 16 steps on every seed, while hungry and
  sated ones on average reach it more often within 4 and 8 steps and, on every seed, less often
  within 16 [A1, A2, A3, A4, A5, A7, A8, A9]
  (Fig. S4a, Fig. S4b, pp. 28–29).
- C15: The progress lost without the path rises over the first few hundred updates on all map types
  (seeds 1–3); on structured maps it peaks at 200–400 and falls between 400 and 750, on unstructured
  maps it rises more slowly and holds although the path code weakens [A1, A2, A3, A5, A7, A8, A9]
  (Fig. 3d, pp. 6–7).
- C16: Rotation is followed on every map type except by sated agents, which ignore it on
  structured maps (71–85° off) and partly follow it on unstructured ones (33–71° off)
  [A1, A2, A3, A5, A7, A8, A9] (Fig. 3e, pp. 6–7).
- C17: Writing a false position 12 cells away makes agents walk back against it (1.4–2.1 tiles
  over 16 steps after one write, 2.2–3.9 when held); blind and sham writes give zero
  [A1, A2, A3, A4, A5, A7, A8, A9] (Fig. S4c, pp. 28–29).
- C18: With water seen but out of view, thirsty agents shown satiety drink 19–43 points less and
  sated agents shown thirst drink 12–44 points more and eat less, within 8 steps; shown hunger
  they eat no more but drink less; a high food value shown to thirsty agents barely changes
  either [A1, A2, A3, A4, A6, A7, A8, A9] (Fig. 4a, pp. 7–8).
- C19: Thirst shown 12 steps before an agent's own turn toward its main water brings it there
  sooner: on structured 64, 4 steps after the unpatched turn 52–85% have reached it against 9–17%
  unpatched; the sign holds on every seed of all four map types (only trips of more than 12
  outward steps) [A1, A2, A3, A4, A6, A7, A8, A9] (Fig. 4b, Fig. 4c, pp. 7–8, p. 16).
- C20: The same patch also sends some agents elsewhere: by 12 steps after the turn 10–28% of
  patched agents first drank at another water against at most 1.1% unpatched, and unpatched
  agents overtake the patched in reaching the main water [A1, A2, A3, A4, A6, A7, A8, A9]
  (Fig. S5e, p. 7, p. 28, p. 31).
- C21: A perturbation of a memory survives 8 more observations better when water or food is
  shown low than high, for main water, foliage, path and position: in 38 of 40 seed × body ×
  memory cells; the two others are thirst on the main water [A1, A2, A3, A4, A5, A6, A7, A8, A9]
  (Fig. 4d, Fig. S5i, p. 8, p. 31, p. 33).
- C22: For the 8-step path under thirst this extra retention appears from update 100 on
  unstructured maps and by 750 on structured ones, reaching 0.20–0.37 on all four map types by
  2,000 (seeds 1–3) while the path code weakens [A1, A2, A3, A5, A6, A7, A8, A9] (Fig. 4e, pp. 7–8).
- C23: Health, food and water are only partly linearly readable from c and h (R² 0.55–0.89),
  although every observation carries them [A1, A2, A3, A5, A6, A7, A8, A9] (Table S10, p. 33).
- C24: Writing a thirst level into the cell state of sated agents does not act like shown thirst at
  update 2,000 (drinking falls 5.2–17.5 points on all five seeds, heading toward water near zero; a
  blind write of the same size lowers drinking by 3.0–5.4); on seed 1 at update 5,000 it does
  (heading +0.22, drinking +5.0, eating −5.1) [A1, A2, A3, A4, A5, A6, A7, A8, A9] (Fig. S5h, p. 31,
  p. 33).
- C25: The path and main-water edits are not specific: a one-tile edit of the main-water offset
  moves the decoded path by 0.62–1.03 tiles on x (0.43–0.85 on y), a one-tile path edit moves
  the main water by 0.81–0.96 (0.75–0.90), and both move the decoded spawn offset
  [A1, A2, A3, A4, A5, A7, A8, A9] (Table S9, p. 28, p. 30).

## Implementation notes

- Probe ridge penalty: chosen on validation maps from eight powers of ten, 10^-6 to 10; read-outs
  used for editing from 10^-4 to 100, fitted on c alone on records pooling all ages (source:
  pp. 14–15).
- Covariance Σ in the edit gets 10^-3 of its mean eigenvalue on the diagonal; writes are capped
  at Mahalanobis length 10, and events that could need more are skipped (0–2.7%) (source: p. 15).
- Probes are split by map into 70/15/15 and each collection records 2,400 episodes at update
  2,000 (source: p. 13).
- Agents never receive their previous action; the state must infer each move from the shift of
  the view and possibly from the favoured move (source: p. 9).
- Code, maps, configurations and the source data are released (source: authors' repository
  https://github.com/MathisImm/world-models-in-rl-agents, p. 17; no commit given, not read).

## Limitations / open questions

- One linear read-out per content, fitted across all ages and situations; probes find only what
  is looked for and only some contents are edited; a null edit shows only that the edited
  directions are unused (p. 10).
- Simple world and a 64-unit LSTM; other widths, depths and architectures (transformers,
  state-space models) are left to future work (p. 10).
- Whether the body effects go through a self-model is open: writing the decoded water level does
  not reproduce perceived thirst consistently (pp. 9–10).
- Whether the home routine causes the fall of the path code is not established (p. 9).
- No hypothesis tests; "holds in every run" means the same sign in each (p. 16).
- Open question (reader): the path and main-water read-outs largely share directions (C25), so
  the main-water fade (C13) probably also disturbs the path; the paper doesn't separate them.
- Open question (reader): how much path memory forms on the original maps is mixed (Table S4,
  p. 23). The 8-step offset at age 32 (C10) is no larger than the memoryless control's (0.09),
  but other cells are above it: 8 steps back at age 16 (0.10, 0.12 against 0.06), 16 steps back
  at age 16 (0.15, 0.16 against 0.03) and, on Easy, 32 steps back at age 32 (0.11 against 0.02).
  The control was trained on structured 64, not on these maps.

## Related

- uses [[alain2017probes]]: linear probes on a frozen network's activations, the read-out used for
  probing and for choosing edit directions (p. 13).
- related [[hewitt2019control]]: cited for why a probe's score alone can't show that the state
  holds information (p. 13); the control used here is a probe on a shuffled state instead.
- related [[pasukonis2023mazes]]: also probes a recurrent agent's memory for out-of-view content;
  there a linear probe did poorly (its C7), while here ridge probes read clear gains.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
