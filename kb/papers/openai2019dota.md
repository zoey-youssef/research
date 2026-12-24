---
id: openai2019dota
title: Dota 2 with Large Scale Deep Reinforcement Learning
authors: [OpenAI, Christopher Berner, Greg Brockman, Brooke Chan, Vicki Cheung, Przemysław Dębiak, Christy Dennison, David Farhi, Quirin Fischer, Shariq Hashme, Chris Hesse, Rafal Józefowicz, Scott Gray, Catherine Olsson, Jakub Pachocki, Michael Petrov, Henrique Pondé de Oliveira Pinto, Jonathan Raiman, Tim Salimans, Jeremy Schlatter, Jonas Schneider, Szymon Sidor, Ilya Sutskever, Jie Tang, Filip Wolski, Susan Zhang]
year: 2019
venue: arXiv preprint
url: https://arxiv.org/abs/1912.06680
arxiv: 1912.06680
doi:
pdf_sha256: 9af6c436cf61b4e48fadfebe067d5e1779fff4d687ccbe59ca9e5abb1e1a6b70
tags: [ppo, self-play, dota2, learning-rate-schedule, entropy-bonus, discount-horizon, large-batch, lstm]
area: game-agents
area2: training-tuning
status: read
read: 2026-12-24
---

# Dota 2 with Large Scale Deep Reinforcement Learning

## TL;DR

OpenAI Five: PPO self-play with a large LSTM, trained for 10 months, beat the Dota 2 world champions.
A from-scratch Rerun passed its rating at a constant learning rate, after an entropy cut and a horizon
increase; the one learning-rate cut came later. No learning-rate ablation.

## Problem

Dota 2 has long episodes (about 20,000 agent steps), partial observability and large observation and
action spaces (Sec. 2, pp. 2-3). The paper asks whether existing RL methods, scaled up, reach
superhuman play, and how to keep training one model while the environment and code change.

## Method

### Setup

- About 16,000 semantic values per step (not pixels), a discrete factorised action, one action every
  4th frame (7.5 per second); self-play, 80% against the latest policy and 20% against past ones;
  17 heroes (Sec. 3.1, Sec. 3.2, pp. 3-5).

### Architecture and sizes

- One replica per hero of a network with shared weights, mainly a single 4096-unit LSTM; about 159M
  parameters (158,502,815 in the final version); policy and value share it (Sec. 3.1, App. H, p. 3,
  p. 45, p. 48). It started at 43M and grew by surgery (Table 1, p. 26).

### Objective

- PPO with GAE (λ = 0.95), PPO clip 0.2, value loss weight 1.0 in Rerun (0.25 to 1.0 in OpenAI Five),
  entropy bonus; shaped, zero-sum, team-blended reward (Sec. 3.2, App. G, Table 2, p. 5, p. 31,
  pp. 43-45).
- Discount set as a horizon H = T/(1−γ) with T = 0.133 s per step (Eq. 3, p. 14).

### Training and compute

- Adam (β1 0.9, β2 0.999), truncated BPTT over 16 steps, gradients clipped per parameter to
  ±5√v (v the running second moment), a new parameter version every 32 gradient steps
  (Sec. 3.2, Table 2, p. 5, p. 31).
- OpenAI Five: 30 June 2018 to 22 April 2019, 180 days of training, batch of 1 to 3 million timesteps,
  770±50 PFlops/s·days at the OG match (Sec. 4, App. A, p. 8, p. 25).
- Rerun: from May 2019, about 2 months, 150±5 PFlops/s·days; batch 983,040 timesteps on 512
  optimizer GPUs (Sec. 4.2, App. A, Table 2, p. 10, p. 25, p. 31).

Hyperparameters (Table 2, p. 31). "→" is a smooth monotonic change (usually linear over one to three
days), "↔" a less controlled variation:

| Setting | Rerun | OpenAI Five | Small-scale baseline |
|---|---|---|---|
| Learning rate | 5e-5 → 5e-6 | 5e-5 ↔ 1e-6 | 5e-5 |
| Entropy coefficient | 0.01 → 0.001 | 0.01 → 0.001 | 0.01 |
| GAE horizon | 180 → 360 s | 60 → 840 s | 180 s |
| GAE λ | 0.95 | 0.95 | 0.95 |
| Team spirit | 0.3 → 0.8 | 0.3 → 1.0 | 0.3 |
| Sample reuse | 1.0 ↔ 1.1 | 0.8 ↔ 2.7 | 1.0 ↔ 1.1 |
| Batch (timesteps) | 983,040 | 983,040 ↔ 3,145,728 | 122,880 |

Rerun's changes, each applied gradually over 1-2 days; the column is where the change starts (Fig. 7,
p. 30):

| Iteration (day) | TrueSkill | Change |
|---|---|---|
| 0 (0) | 0 | start: lr 5e-5, entropy 0.01, horizon 180 s, team spirit 0.3 |
| 15k (13) | 210 | team spirit 0.3 → 0.8 |
| 23k (20) | 232 | horizon 180 → 360 s |
| 43k (33) | 245 | entropy 0.01 → 0.001 |
| 54k (42) | 258 | learning rate 5e-5 → 5e-6 |

The planned later steps (horizon 840 s, team spirit 1.0, learning rate 1e-6) were not reached
(Fig. 7, p. 30).

Rerun's length is not given in days. It ran from 18 May 2019 to 12 June (Sec. 4.2, p. 10) or 12 July
(App. A, p. 25), "2 months". Fig. 7's curve ends near iteration 57,000 (read off the plot, p. 30).

Everything the paper reports on the discount horizon H = T/(1−γ), T = 0.133 s (Eq. 3, p. 14):

| Where | Horizon | What is reported |
|---|---|---|
| Rerun | 180 → 360 s from iteration 23k (day 20) | planned 840 s not reached (Fig. 7, p. 30) |
| OpenAI Five | 60 → 840 s | the step from 360 to 840 s was not needed (App. C, Table 2, pp. 30-31) |
| Resumed skilled agent | 45, 90, 180, 360, 720 s | win rate against the starting agent (Fig. 6, p. 15) |
| Small-scale baseline | 180 s, γ = 0.9993 | (Table 2, Fig. 6, p. 31, p. 15) |
| Sparse-reward run | 1 hour, γ = 0.99996 | TrueSkill 155 (Fig. 16, p. 46) |
| Auxiliary objective predictions | 2 minutes | separate discount for prediction heads only (App. D, p. 33) |

Fig. 6 read off the plot after about 2,000 parameter versions, all starting near 0.5: 45 s about 0.15,
90 s about 0.3, 180 s about 0.65, 360 s about 0.9, 720 s about 0.97 (p. 15).

### Design choices

- Hyperparameters were changed when improvement plateaued; some changes were reverted, they could not
  be scanned at this scale, and the authors do not claim they are optimal (App. C, p. 29). No reason is
  given for any single change.
- Entropy bonus: the paper says using it prevents premature convergence, and that long runs start at
  an initial value and lower it; no reason is given for lowering it (App. O.1, p. 59). Early-training
  ablation in C13.
- Longer discount horizon: C12.
- Large batch (C9), low staleness (C10) and low sample reuse (C11).
- Surgery to carry a model across environment and code changes (C3); learning rate 0 for the first
  several hours after each surgery so Adam's moments adjust (App. B, p. 29).
- Team spirit starts low to reduce gradient variance (App. G, p. 45).

## Assumptions

- A1: Self-play in a two-team zero-sum game, with skill measured by TrueSkill against a pool of
  reference agents (Sec. 3.2, Sec. 4.1, App. J, p. 5, p. 9, p. 49).
- A2: Very large batches, about 10^5 to 10^6 timesteps per gradient step, far above single-machine PPO
  (Sec. 3.2, Table 2, p. 5, p. 31).
- A3: A large recurrent (LSTM) policy on semantic observations, not pixels (Sec. 3.1, pp. 3-4).
- A4: Asynchronous distributed collection, with optimizers sampling from an experience buffer
  (Sec. 3.2, Sec. 4.4, p. 5, pp. 12-14).
- A5: Episodes of tens of thousands of steps, where reward can depend on actions minutes earlier
  (Sec. 4.5, p. 14).
- A6: A shaped reward, except where stated (App. G, pp. 43-45).

## Claims

- C1: OpenAI Five beat the world champions OG 2-0 and won 99.4% of 7,257 public games against 3,193
  teams (abandoned games count as wins: 3,140 of the 7,215 wins) [A1] (Sec. 4.1, footnote 9, pp. 8-9).
- C2: Rerun, trained from scratch in the final environment with about 20% of OpenAI Five's compute,
  passed 98% win rate against the final OpenAI Five [A1, A2, A3] (Sec. 4.2, p. 10).
- C3: Over twenty surgeries let one model keep training across environment and model changes without
  loss of performance [A1, A3] (Sec. 3.3, Fig. 4, p. 8, p. 11).
- C4: The surgically continued model plateaued at a weaker skill than the from-scratch model reached
  [A1, A3] (Sec. 4.2, pp. 10-12).
- C5: Rerun changed only four key hyperparameters (learning rate, entropy coefficient, team spirit,
  GAE horizon), with one learning-rate cut from 5e-5 to 5e-6 at day 42, and reached OpenAI Five's
  skill before the planned final values [A1, A2, A3] (App. C, Fig. 7, pp. 29-30).
- C6: The authors believe Rerun would have kept improving, from its upward trend and because learning
  rate and horizon were not fully annealed [A1, A2] (Sec. 4.2, p. 10).
- C7: TrueSkill rose to about 200 within a few percent of the compute and then slowly, to 254 at about
  770 PFlops/s·days; the authors speculate the early rise comes from the rating's exponential scale [A1]
  (Fig. 3, Fig. 4, App. J, p. 9, p. 11, p. 49).
- C8: Some changes made in OpenAI Five (for example a horizon of 360 to 840 s) were not needed, since
  Rerun worked without them [A1, A2] (App. C, p. 30).
- C9: In early training, larger batches speed up training sublinearly; Rerun's 983k batch was about
  2.5 times faster than 123k to TrueSkill 175 [A1, A2, A4] (Sec. 4.3, Fig. 5, pp. 12-13).
- C10: In early training, data about 8 parameter versions stale slows training significantly [A2, A4]
  (Sec. 4.4, Fig. 5, pp. 13-14).
- C11: In early training, reusing each sample 2 to 3 times can halve training speed, reuse of 8 may
  prevent learning a competent policy, and reuse below 1 helps slightly [A2, A4]
  (Sec. 4.4, App. M.3, p. 14, pp. 56-58).
- C12: Resuming a skilled agent (trained at 180 s) with a longer horizon raises its win rate, up to the
  longest tried, 360 to 720 s, with diminishing returns; 45 s and 90 s lose to the starting agent
  [A1, A5, A6] (Sec. 4.5, Fig. 6, pp. 14-15).
- C13: In early training from scratch, entropy 0.01 performs best and 0.001 and 0.0001 are close behind
  in TrueSkill; 0 is much slower but still learns, and 0.1 stalls [A1, A2, A6] (Fig. 28, App. O.1,
  p. 59, p. 61).
- C14: Win-loss reward only, with a 1 hour horizon (γ = 0.99996), reaches TrueSkill 155, above a
  scripted agent's 100 but far behind the shaped baseline [A1, A2] (Fig. 16, App. G, p. 45, p. 46).
- C15: Asynchronous training reaches TrueSkill 150 nearly 3 times faster in wall time than a
  synchronous on-policy run, while the two are similar per iteration [A2, A4] (Fig. 26, p. 58).
- C16: Four baseline runs with identical settings vary by about 2 TrueSkill [A1, A2]
  (Fig. 20, p. 53).

## Implementation notes

- Share of Rerun before each change starts (team spirit, horizon, entropy, learning rate): about 24,
  36, 60 and 76% of 55 days if it ended on 12 July; about 26, 40, 75 and 95% of 57,000 iterations
  (source: Fig. 7, p. 30, App. A, p. 25; the shares are the reader's arithmetic).
- Adam's epsilon is not stated; no mention found in the text (source: assumption).
- From H = T/(1−γ) with T = 0.133 s: 60 s is γ ≈ 0.9978, 180 s ≈ 0.9993 (printed), 360 s ≈ 0.9996,
  840 s ≈ 0.99984 (source: Eq. 3, p. 14, Fig. 6, p. 15; the other values are the reader's arithmetic).
- Rewards are divided by a running standard deviation before the value loss weight is applied
  (source: Table 2, p. 31).
- Observations are normalised by running mean and standard deviation and clipped to (-5, 5)
  (source: App. E, p. 39).
- Experience buffer of 4096 samples; rollouts send data every 256 steps (source: App. M.3,
  Sec. 3.2, p. 56, p. 7).

## Limitations / open questions

- No ablation of the learning rate or its schedule anywhere; constant against decayed is not compared.
  Small-scale ablations use a constant 5e-5 (Table 2, p. 31), and the batch-size study did not retune
  it per batch size (Sec. 4.3, p. 12).
- The batch-size and data-quality results cover early training only (about a week, 8 times smaller
  than Rerun) (Fig. 5, Fig. 21, p. 13, p. 54).
- Manual learning-rate changes in the days before The International 2018 jumped up and down; the
  authors present it as a mistake (App. Q.1, Fig. 32, p. 65).
- Rerun trained very little at the lower rate: by iterations the cut starts at 54k of about 57k (95%),
  and read by eye its band ends near 56.5k, next to the end of the curve (Fig. 7, p. 30). The 76% by
  calendar days rests on the doubtful 55-day length. Rerun was already rated 258 where the cut starts,
  above the final OpenAI Five's 254, so by TrueSkill it passed it at 5e-5; the win rate above 98% is
  reported for the end of the run (C2), and no control run exists (Fig. 4, Fig. 7, Sec. 4.2,
  pp. 10-11, p. 30).
- Inconsistency: Rerun ends 12 June 2019 in Sec. 4.2 (p. 10) and 12 July in App. A (p. 25). 12 June
  is 25 days after the start, less than the day-42 learning-rate change of Fig. 7 (p. 30).
- Inconsistency: Fig. 7's table puts iteration 54k at day 42, about 1,300 iterations a day, so its
  57,000-iteration curve would end near day 44, short of the 55 days to 12 July (p. 25, p. 30).
- Inconsistency: the peak batch is 2,949,120 timesteps in Sec. 3.2 (p. 5) and 3,145,728 in Table 2
  (p. 31).
- Open question: how much of Rerun's gain after day 42 (the jump in Fig. 7, p. 30) is the lower
  learning rate? No control run continued at 5e-5.

## Related

- uses [[schulman2017proximal]]: PPO is the optimisation algorithm (Sec. 3.2, p. 5).
- uses [[kingma2015adam]]: the optimiser (Sec. 3.2, p. 5).
- related [[hilton2023scaling]]: scaling laws that include PPO on a 1v1 Dota 2 following this paper's
  setup; its C6 ties the interactions needed to the discount horizon.
- related [[andrychowicz2021matters]]: its C27 is a controlled ablation of linear learning-rate decay in PPO, at
  1-2M steps on MuJoCo; this paper decays by hand at far larger scale with no control.
- related [[engstrom2020implementation]]: its C2 counts Adam learning-rate annealing among PPO code-level choices that
  change final reward.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
