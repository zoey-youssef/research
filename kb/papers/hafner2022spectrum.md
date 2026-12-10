---
id: hafner2022spectrum
title: Benchmarking the Spectrum of Agent Capabilities
authors: [Danijar Hafner]
year: 2022
venue: ICLR 2022 conference
url: https://arxiv.org/abs/2109.06780
arxiv: 2109.06780
doi:
pdf_sha256: feb836d70c6dc2c181ff8408eadf9ad186d768041dc4cf087c7af901af2fabfc
tags: [benchmark, crafter, exploration, long-horizon, achievements, dreamerv2]
area: rl-algorithms
area2: exploration
status: read
read: 2026-12-10
---

# Benchmarking the Spectrum of Agent Capabilities

## TL;DR

Crafter: a fast 2D Minecraft-like survival game with image input, a new world per episode and 22
achievements scored by a geometric mean of success rates at 1M steps. DreamerV2 scores 10.0%, PPO
4.6%, Rainbow 4.3%, unsupervised RND and Plan2Explore about 2%, human experts 50.5%.

## Problem

Existing benchmarks test one narrow ability per environment, so a broad evaluation needs many
expensive training runs (Atari needs over 2000 GPU days under the usual protocol), and Minecraft is
too slow and complex for current methods (Abstract, p. 1; Sec. 2, p. 2).

## Method

### Setup

- A 64x64-cell world generated anew for each episode from a seed (OpenSimplex noise): grassland,
  forest, lakes, mountains, caves; food, water and rest levels decrease over time and must be restored, and health is lost to attacks and starvation; zombies
  (more at night), skeletons in caves, cows; resources and a tech tree (wood, stone, coal, iron,
  diamond; table, furnace, tools) (Sec. 3.1, p. 3).
- Observation: a 64x64x3 image of a local top-down view (4 cells west and east, 3 north and south)
  with the inventory drawn below; 17 categorical actions; episode ends at 0 health or 10,000 steps
  (Sec. 3.2, p. 4).
- 22 achievements (Fig. 4, p. 4); reward +1 the first time each is unlocked in an episode, plus -0.1
  per health point lost and +0.1 per point regained (Sec. 3.3, p. 5).
- Evaluation: a budget of 1M environment steps; per-achievement success rate over all training
  episodes; score S = exp(mean over 22 of ln(1 + s_i)) - 1 with s_i in [0, 100], the geometric
  mean (Sec. 3.3, p. 5, footnote 2). Two protocols: with reward, and without (unsupervised).

### Architecture and sizes

- Baselines: DreamerV2 (default Atari hyperparameters, larger model), PPO (CNN, Atari-tuned
  hyperparameters from Stable Baselines), Rainbow (tuned for Crafter: a compromise between the Atari defaults and the data-efficient version), RND (Atari defaults),
  Plan2Explore on DreamerV2, and a random agent (Sec. 4.1-4.2, p. 7).

### Objective

- Not a method paper: agents optimise the environment reward, or an intrinsic one (RND,
  Plan2Explore with a non-episodic value function) (Sec. 4.2, p. 8).

### Training and compute

- Every agent: 1M steps in under 24 hours on a single GPU, 10 seeds per method (Sec. 4.1, p. 7). A
  separate DreamerV2 run of 50M steps for qualitative behaviour (Sec. 4.3, p. 8).
- Human experts: 5 experts, 100 episodes in total, several hours of practice (Sec. 4.4, p. 9).

### Design choices

- Geometric mean of success rates so rare hard achievements count more than frequent easy ones: C1, C7.
- A single environment and a small budget (1M steps) rather than many games at 200M: C5. The paper's comparison with ProcGen says "5M steps" once (Sec. 2,
  p. 2) while the evaluation uses 1M.
- Sparse reward per first unlock, so long-horizon credit assignment is needed (Sec. 3.4, p. 6).

## Assumptions

- A1: Image observations of a 2D top-down world; a new procedurally generated world each episode, so
  action sequences cannot be memorised (Sec. 3.1, p. 3, Fig. 3, p. 3).
- A2: The sample budget is 1M environment steps per agent and the score aggregates 22 achievements by
  geometric mean (Sec. 3.3, p. 4, p. 5).
- A3: The reward is sparse (first unlock of each achievement in an episode) plus a small health term
  (Sec. 3.3, p. 5).
- A4: Baselines were run for 1M steps and 10 seeds with hyperparameters from Atari (DreamerV2,
  PPO, RND), except Rainbow, whose Atari defaults "did not work well" and was tuned (Sec. 4.1, p. 7).
- A5: The human baseline comes from 5 experts with 100 episodes in total (Sec. 4.4, p. 9).
- A6: Agents see a partial local view and must read the inventory off the image (Sec. 3.2, p. 4).
- A7: An episode ends at 0 health or after 10,000 steps, and success rates average over every training
  episode within the budget, not over a final policy (Sec. 3.2, p. 4, Sec. 3.3, p. 5).
- A8: Returns are averaged over the last 1e5 steps of training, scores over all of training
  (Sec. 4.1, p. 7).

## Claims

- C1: At 1M steps the Crafter score (success-rate geometric mean) and return are: human experts
  50.5±6.8% and 14.3±2.3; DreamerV2 10.0±1.2% and 9.0±1.7; PPO 4.6±0.3% and 4.2±1.2; Rainbow 4.3±0.2%
  and 5.0±1.3; Plan2Explore (no reward) 2.1±0.1% and 2.1±1.5; RND (no reward) 2.0±0.1% and
  0.7±1.3; random 1.6±0.0% and 2.1±1.3 [A1, A2, A4, A5, A7, A8] (Table 1, p. 6, Sec. 4.1, p. 7).
- C2: With reward, the success rate of Collect Iron, Collect Diamond, Make Iron Pickaxe and Make Iron
  Sword is 0.0% (rounded) for Rainbow, PPO and DreamerV2, and the authors say none of the agents
  learned to collect and use iron (the training curves show isolated iron collections by PPO and
  DreamerV2); DreamerV2 reaches Collect Coal 14.7%, Collect Stone 42.7%, Make Wood Pickaxe 59.6%,
  Place Furnace 1.8%, Make Stone Pickaxe 0.2%, Make Stone Sword 0.3%, Eat Plant 0.1%; PPO gets coal
  0.4% and Place Furnace 0.1%; Rainbow 0.0% on both [A1, A2, A3, A4, A7]
  (Table A.1, p. 12, Fig. 6, p. 7, Sec. 4.1, p. 8, Fig. H.1, p. 17, Fig. I.1, p. 18).
- C3: Without reward, Plan2Explore and RND beat the random agent on some achievements (Collect
  Drink 48.7% and 52.1% against 9.3%; Make Wood Pickaxe 3.3% and 2.5% against 0.3%; RND collects
  stone 0.6% and places a furnace 0.1%), while random is far ahead on Wake Up (93.6% against 7.8% for
  RND and 47.8% for Plan2Explore); random leads also on Collect Sapling (50.2% against 34.1% for RND and 25.5% for Plan2Explore) and
  Place Plant (44.6% against 21.4% for RND and 14.0% for Plan2Explore); no agent unlocks an iron or diamond achievement [A1, A2, A4, A7]
  (Table B.1, p. 13, Fig. 7, p. 8).
- C4: With 50M steps DreamerV2 qualitatively learns tunnels, bridges, shelters in caves at night,
  plantations of saplings, and, in individual cases, builds stone and iron tools; this was
  inspected by video, not scored [A1, A3] (Sec. 4.3, p. 8).
- C5: Cost framing: the usual Atari protocol (5 seeds, 200M steps per game) needs over 2000 GPU days,
  and the 16 ProcGen games use 200M steps each, against 1M steps in one Crafter environment [A2]
  (Sec. 2, p. 2, Sec. 4.1, p. 7).
- C6: Human experts: 5 of the 100 episodes unlock all 22 achievements; the hardest achievements
  for them are Collect Diamond (12%) and Eat Plant (8%) [A5] (Sec. 4.4, p. 9).
- C7: Return follows a trend similar to the score, but the methods are "harder to tell apart" by
  return, since differences on rarely achieved hard tasks affect it little; the geometric mean rewards
  breadth, and a capacity-limited agent may raise reward by mastering easy tasks and ignoring hard ones
  [A2, A3, A8] (Sec. 3.3, p. 5, Sec. 4.1, p. 7).

## Implementation notes

- Install with `pip install crafter`; a human interface needs `pygame` (source: Fig. 2, p. 2).
- Privileged info (inventory counts, coordinates, semantic map) is available but must not be given
  to agents (source: Sec. 3.2, p. 4).
- The score is computed per seed and then averaged, not from averaged success rates; the human score
  comes from randomly splitting the 100 games into 5 groups used as seeds (source: Table A.1, p. 12,
  Table C.1, p. 14).
- Environment, baseline code and the human dataset: https://danijar.com/crafter (source: Sec. 4, p. 7).

## Limitations / open questions

- Achievements are not categorised into exploration, generalisation, memory etc., which the author
  calls subjective (Sec. 5, p. 9).
- Crafter may need extending (more enemies, items, achievements) as methods improve (Sec. 5, p. 9).
- Open question: no result isolates the memory challenge the paper lists in Sec. 3.4 (p. 6); the
  paper claims it as a challenge but evaluates no memory-specific ablation (reader's observation).
- Open question: baselines mostly use Atari hyperparameters (Rainbow tuned for Crafter), so the ranking
  may change with tuning (reader's observation, Sec. 4.1, p. 7).

## Related

- related [[hafner2024mastering]]: DreamerV3, the successor of DreamerV2 which is the strongest baseline here.
- related [[burda2019exploration]]: RND is one of the two unsupervised baselines.
- related [[jiang2023importance]]: reports a Crafter score for its EDE method after 1M steps, on this paper's benchmark.
- related [[pleines2025memorygym]]: another benchmark in the same lineage of small, procedurally generated tasks that isolate one capability.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
