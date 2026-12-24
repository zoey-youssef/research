---
id: juliani2024plasticity
title: A Study of Plasticity Loss in On-Policy Deep Reinforcement Learning
authors: [Arthur Juliani, Jordan T. Ash]
year: 2024
venue: NeurIPS 2024
url: https://arxiv.org/abs/2405.19153
arxiv: 2405.19153
doi: 10.52202/079017-3616
pdf_sha256: a0fced63a5b2cc48fa3d06ce30318e38b35bdefb4e4bb7cda67b2ecb0f6fda5b
tags: [plasticity, ppo, layer-norm, regularisation, continual-learning, procgen, montezuma]
area: rl-algorithms
area2: training-tuning
status: read
read: 2026-12-24
---

# A Study of Plasticity Loss in On-Policy Deep Reinforcement Learning

## TL;DR

PPO warm-started across imposed distribution shifts loses plasticity. Methods that keep weights near
their initial distribution (L2, regenerative, soft shrink+perturb) and LayerNorm mitigate it; CReLU
and plasticity injection do not reliably, and soft shrink+perturb plus LayerNorm does best.

## Problem

Plasticity loss was mostly studied in supervised and off-policy settings; it is unclear whether it
affects on-policy PPO and whether the remedies carry over (Sec. 1, pp. 1-2).

## Method

### Setup

- Runs of 10 rounds with k = 100 environment instances, shifted between rounds: pixels permuted
  (Permute), new environments replacing old (Window) or added to them (Expand); compared with
  resetting all weights each round (Sec. 2.1, Sec. 4, pp. 2-4).
- Gridworld, CoinRun (plus Jumper and FruitBot), and Montezuma's Revenge with RND (Sec. 4, App. D,
  p. 4, p. 7, pp. 16-17).

### Architecture and sizes

- Gridworld: MLP with two hidden layers; CoinRun: four convolutional layers (kernel 4, stride 2);
  ReLU, dual head; 256 hidden units (App. B, Table 2, p. 13, p. 14).

### Objective

- PPO, clip 0.2, entropy 0.02, γ 0.99, λ 0.95; regenerative and L2 add a penalty on distance from the
  initial or zero weights (App. A, Table 2, p. 12, p. 14).

### Training and compute

- Gridworld and CoinRun: learning rate 5e-4, minibatch 64, buffer 1024, 3 epochs; gridworld 20,000
  iterations per round (200,000 in all), CoinRun 5,000 (50,000); 5 seeds; one P100 or V100 (App. B,
  Table 2, p. 13, p. 14).
- Montezuma: RND settings, Adam at 1e-4, entropy 0.001, γ_E 0.999, γ_I 0.99, 4 epochs, 128 agents;
  about 4e8 timesteps, 20 replicates (App. B, Fig. 6, p. 8, p. 13).

Intervention values, swept on the permute condition (Table 1, p. 14):

| Method | Gridworld | CoinRun |
|---|---|---|
| L2 (α) | 1e-3 | 1e-3 |
| Regenerative (α) | 1e-4 | 1e-2 |
| Soft shrink+perturb (β) | 1e-6 | 1e-6 |
| Shrink+perturb (β) | 0.5 | 0.5 |
| ReDo period; τ | 10 epochs; 0.025 | 10 epochs; 0.025 |

### Design choices

- Loss of plasticity is measured as final-round reward minus first-round reward, to separate it from a
  method's general regularising gain (Sec. 4.2, p. 5).
- Continuous interventions are preferred to intermittent ones, which need to know when the
  distribution shifted (Sec. 3.2, Sec. 7, p. 3, p. 9).

## Assumptions

- A1: The learner is PPO (on-policy) (Sec. 4, p. 4).
- A2: The distribution shifts are the ones imposed in rounds (permute, window, expand) on gridworld
  and ProcGen tasks, or the growing state space of Montezuma's Revenge (Sec. 2.1, Sec. 4.7, pp. 2-3,
  p. 8).
- A3: Small networks with ReLU activations and a fixed Adam learning rate (reader's inference,
  App. B, p. 13).

## Claims

- C1: Warm-started PPO degrades relative to resetting all weights each round in the permute and window
  shifts, on training and test; in expand it transfers on training but generalises worse
  [A1, A2, A3] (Sec. 4.1, Fig. 2, p. 4).
- C2: Across interventions on gridworld (LayerNorm and CReLU left out), more dead units correlate
  significantly with lower normalised reward on training (p = 0.016) and test (p = 0.005), larger
  weight magnitude on training only (p = 0.008, test p = 0.312); gradient norm and update size have no
  significant linear relation [A1, A2, A3] (Sec. 4.2, Fig. 3, p. 5).
- C3: CReLU and plasticity injection fail in the permute shift; CReLU helps only in window and expand,
  and injection is worse than warm-starting in all three [A1, A2, A3] (Sec. 4.3, Fig. 4, p. 6).
- C4: Resetting only the final layer fails in all three shifts; shrink+perturb, soft shrink+perturb,
  L2, ReDo and regenerative regularisation mitigate loss to some extent, ReDo worst (below
  warm-start in expand) [A1, A2, A3] (Sec. 4.4, pp. 6-7).
- C5: LayerNorm removes the training plasticity loss but not reliably the generalisation loss; on
  gridworld permute test data it is significantly worse than warm-start [A1, A2, A3]
  (Sec. 4.5, p. 7).
- C6: Soft shrink+perturb or regenerative regularisation combined with LayerNorm overcomes both
  training and generalisation loss [A1, A2, A3] (Sec. 4.5, Sec. 7, p. 7, p. 9).
- C7: CoinRun agrees with gridworld: LayerNorm, regenerative regularisation and soft shrink+perturb
  work best, and reset-final, CReLU and injection do not fully resolve the loss [A1, A2, A3]
  (Sec. 4.6, Fig. 5, p. 7).
- C8: On Montezuma's Revenge with RND, soft shrink+perturb or regenerative regularisation reaches
  higher reward than the baseline over about 4e8 timesteps [A1, A2, A3] (Sec. 4.7, Fig. 6, p. 8).
- C9: Longer single-round training showed no policy collapse, so the later-round degradation is
  attributed to plasticity loss [A1, A3] (App. B, p. 13).

## Implementation notes

- No learning-rate schedule is mentioned; the rate is taken as constant (source: assumption).
- Adam's epsilon and betas are not stated (source: assumption).
- Read off Fig. 6 at 4e8 timesteps: baseline about 4,500, soft shrink+perturb about 5,700,
  regenerative about 5,800; the baseline has flattened from about 2e8 (source: Fig. 6, p. 8, read by
  eye).
- Montezuma uses shrink 1 − 1e-8 and perturbation 1e-8 (source: App. B, p. 13).
- Code: https://github.com/awjuliani/deep-rl-plasticity (source: App. B, p. 13).

## Limitations / open questions

- The paper's own tests against reset-all on gridworld training reward are significant for
  warm-start in permute (p = 0.04) but not in window (p = 0.469) or expand (p = 0.382), which weakens
  the window and expand reading of C1 (Table 5, Table 6, Table 7, pp. 18-19). On test reward
  warm-start is likewise not significantly different in window (p = 0.404) or expand (p = 0.255), and
  "generalises worse" in expand rests on the latter (Table 9, Table 10, p. 20).
- Inconsistency: the text says only dead units stay predictive of test reward in the joint model, but
  Table 4 also has weight difference at p = 0.044 (Sec. 4.2, Table 4, p. 6, p. 18).
- The analyses do not establish causality (Sec. 4.2, p. 6).
- Only two of the methods were run on Montezuma's Revenge (Sec. 4.7, p. 8).
- No learning-rate comparison, constant or decayed; nothing here says how the step size affects the
  loss.

## Related

- related [[dohare2024plasticity]]: PPO degradation over long runs on Ant; both find keeping weights near
  their start helps.
- related [[sokar2023dormant]]: ReDo, evaluated here in on-policy PPO, where it does worst of the
  regularisers.
- uses [[burda2019exploration]]: RND and its settings for Montezuma's Revenge (Sec. 4.7, p. 8).
- uses [[cobbe2020procedural]]: the ProcGen environments (Sec. 4.6, p. 7).
- uses [[schulman2017proximal]]: PPO.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
