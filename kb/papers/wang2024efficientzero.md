---
id: wang2024efficientzero
title: "EfficientZero V2: Mastering Discrete and Continuous Control with Limited Data"
authors: [Shengjie Wang, Shaohuai Liu, Weirui Ye, Jiacheng You, Yang Gao]
year: 2024
venue: ICML 2024 conference
url: https://arxiv.org/abs/2403.00564
arxiv: 2403.00564
doi:
pdf_sha256: 05479ceac7af182f711e544d77971160ae3dd1e352433440b325e4f70c322981
tags: [model-based-rl, efficientzero, muzero, gumbel-search, mcts, sample-efficiency, atari-100k, dmcontrol, continuous-control]
area: model-based-rl
area2:
status: read
read: 2026-12-21
---

# EfficientZero V2: Mastering Discrete and Continuous Control with Limited Data

<!-- Version read: arXiv v2 (12 Sep 2024), 22 pages, "Proceedings of the 41st International Conference on Machine Learning, Vienna, 2024"
(p. 1). -->

## TL;DR

EZ-V2 extends EfficientZero to continuous actions with sampling-based Gumbel search, search-based
value estimation and a mixed value target. Near-shared hyperparameters give Atari 100k mean 2.428 /
median 1.286 and a lead over DreamerV3; on proprio control TD-MPC2 is level or slightly ahead.

## Problem

Sample-efficient RL algorithms did not hold across domains: EfficientZero's MCTS handles discrete
actions only, TD-MPC's MPPI planning is costly and weak on vision, and DreamerV3 is general but
well below the best method in each domain (Sec. 1, p. 1; Fig. 1, p. 1). The paper wants one
algorithm for discrete and continuous control, visual and low-dimensional inputs, dense and
sparse rewards at 50k-200k interactions.

## Method

### Setup

- Online RL from scratch with a model, per task (reader's inference, Sec. 5.1, p. 6). Budgets:
  Atari 100k = 400k frames with action repeat 4 (26 games); DMC (DeepMind Control, action repeat 2)
  Proprio 50k (10 easy tasks), Proprio 100k (10 hard), Vision 100k (easy), Vision 200k (hard)
  (Sec. 5.1, p. 6; Fig. 6-7 captions, p. 20-21).
- Baselines: SAC, DrQ-v2, TD-MPC2, EfficientZero, BBF, DreamerV3, CURL, SimPLe, SPR, MuZero (Table 1,
  p. 7; Table 2, p. 8; App. I.2, p. 16-17).

### Architecture and sizes

- EfficientZero components: representation `H`, dynamics `G` (next latent and reward), policy `P`,
  value `V`; the new part is an action-embedding block in `G` (Sec. 3.3.1, p. 3).
- Images: EfficientZero's architecture (convolutional). Low-dimensional inputs: a running-mean
  normalisation block, linear + LayerNorm + tanh, then a 3-block Pre-LN residual tower, latent
  dim 128, hidden 256; action embedding size 64; heads are MLPs (hidden 256) with categorical
  reward/value (51 bins, values in [-299, 299], rewards in [-2, 2]); the policy outputs a
  squashed Gaussian (mean via 5x tanh, std via softplus) (App. G, p. 15).
- Reported size on Walker Run: 1.3M parameters, 4.7e7 FLOPs per decision step, 2.7 h per 100k
  training steps vs TD-MPC2 4.9M, 3.6e10, 3.3 h (Table 7, p. 19).

### Objective

- Loss `L_t = l1*L_R + l2*L_P + l3*L_V + l4*L_G` with l1=1, l2=1, l3=0.25, l4=2 (consistency, negative
  cosine with stop-gradient, SimSiam style) plus a policy-entropy term 5e-3; unrolled 5 steps
  (Eq. 3-5, Sec. 3.3.2, p. 4; Table 3, p. 17).
- Policy loss is cross-entropy to the search policy (Eq. 8) plus, for high-dimensional actions, a
  direct `-log p(a*_S)` on the search's recommended action (Eq. 9, p. 5).

### Search (part of the architecture)

- Sampling-based Gumbel search: sample K actions per state (a part from the current Gaussian policy,
  a part from a flattened version of it), pick the root action by Sequential Halving on Q; at
  non-root nodes only the current policy is sampled and fewer actions (Sec. 4.2.1, p. 5; Eq. 7).
  K = 16 and 32 simulations (8 and 16 for Atari) (Table 3, p. 17).
- Target policy over root actions from completed-Q with `sigma(q) = (50 + max N) * 0.1 * q`
  (App. B, Eq. 18-19, p. 12).

### Training and compute

- Search-based value estimation (SVE): the value target for a root state is the mean of
  bootstrapped imagined H(n)-step returns from the search tree, reusing MuZero-style reanalysis
  with no extra cost (Def. 4.2, Eq. 10-11, p. 5-6).
- Mixed value target: multi-step TD target while the training step is below `T1`=4e4 or the sample
  is among the newest `T2`=2e4 buffer entries (fresh data); SVE otherwise, i.e. for stale data
  (Eq. 16, p. 6; Table 3, p. 17; App. F, p. 15).
- Replay 1e6 (FIFO), batch 256, discount 0.997, update-to-data 1, TD steps 5, target-network
  interval 400, priority exponent 1; Adam (lr 3e-4, wd 2e-5) for proprio control, SGD (lr 0.2, wd 1e-4,
  momentum 0.9) for vision and Atari (Table 3, p. 17). Parallel data workers, batch workers and a
  learner (App. H, p. 16). Priorities of new trajectories are precomputed from the Bellman error
  instead of set to the maximum (App. A, p. 12).
- Hardware for the compute comparison: 8 RTX 3090 (App. J.3, p. 18).

### Design choices

- Sampling-based Gumbel search over Sample MCTS: ablated on 7 DMC tasks (C6).
- SVE and mixed target over multi-step TD, GAE: ablated on 7 DMC tasks and 3 Atari games (C7).
- Hyperparameters are shared across domains except the optimiser and the search size on Atari
  (App. I.1, p. 16-17) (C1-C3).

## Assumptions

- A1: Each task is trained online from scratch within a fixed interaction budget (Atari 100k:
  400k frames; DMC proprio 50k/100k, vision 100k/200k) (Sec. 5.1, p. 6).
- A2: One model per task, not a multi-task or multi-game model (reader's inference, Sec. 5.1, p. 6).
- A3: Atari has discrete actions, DMC has continuous actions with a Gaussian policy (Sec. 4.2.1,
  p. 5, Sec. 5.1, p. 6).
- A4: Hyperparameters are shared across domains, except the optimiser, simulations and sampled
  actions (App. I.1, pp. 16-17).
- A5: DMC scores are over 3 seeds (Table 2, p. 8); the number of Atari seeds is not stated
  (reader's inference, Table 1, p. 7).
- A6: Baseline numbers come from different sources: Atari from Ye et al. 2021 and the official BBF
  results, DreamerV3 at size S on Atari, proprio and vision, DMC baselines re-run with their official code or taken from
  the DreamerV3 paper (Table 1, p. 7, Table 2, p. 8, App. I.2, pp. 16-17).
- A7: SVE's error bound needs Lipschitz reward and value functions, bounded model errors and
  additive per-step model errors (Sec. 4.3, Eq. 15, p. 6, App. E, p. 14).
- A8: Policy improvement of the sampling-based search holds as the number of policy samples
  `|A_S1|` goes to infinity, via a law-of-large-numbers step, and `a*_S` is taken as the argmax of the
  true q over the sampled actions, whereas with a learned model and few simulations it is an estimate
  (Eq. 7, p. 5).
- A9: The compute comparison is on one task (Walker Run), almost certainly the low-dimensional
  (MLP) model since TD-MPC2 is run on proprio control only; no compute is reported for Atari or any
  image task (reader's inference, App. J.3, p. 18, Table 2, p. 8).

## Claims

- C1: On Atari 100k (26 games) the human-normalised mean/median is EZ-V2 2.428/1.286, BBF 2.247/0.917,
  EfficientZero 1.945/1.090, DreamerV3 1.120/0.490, SPR 0.704/0.415, MuZero 0.562/0.227; EZ-V2 is
  below DreamerV3 on Hero, Kangaroo and Private Eye, scores 0.0 on Freeway, and DreamerV3 has no
  UpNDown entry [A1, A3, A4, A5, A6] (Table 1, Sec. 5.2, p. 7).
- C2: On Proprio Control (20 tasks, 3 seeds) EZ-V2 averages 723.2 (median 800.4), against TD-MPC2
  740.9 (806.4), SAC 552.0 (633.3) and DreamerV3 517.1 (543.4); the paper calls TD-MPC2 "comparable" and
  points to inference cost, though TD-MPC2's mean and median are higher [A1, A3, A4, A5, A6] (Table 2,
  p. 8, Sec. 5.2, p. 7).
- C3: On Vision Control (20 tasks, 3 seeds) EZ-V2 averages 726.1 (median 788.1), against DreamerV3
  498.5 (484.5), CURL 437.3 and DrQ-v2 410.3; the paper reports 45% over DreamerV3 and records on 16
  of 20 tasks, and on Cartpole-Swingup-Sparse 763.6 against DreamerV3's 392.4 [A1, A3, A4, A5, A6]
  (Table 2, p. 8, Sec. 5.2, p. 7).
- C4: The abstract reports that EZ-V2 achieves superior outcomes to DreamerV3 on 50 of 66 evaluated
  tasks (Atari 100k, Proprio Control, Vision Control) [A1, A4, A6] (Abstract, p. 1).
- C5: On Walker Run, EZ-V2 plans over 32 imagined latent states with 1.3M parameters and 4.7e7 FLOPs
  per decision step, against TD-MPC2's 9216 latent states, 4.9M parameters and 3.6e10 FLOPs; training
  takes 2.7 h vs 3.3 h per 100k steps (8 RTX 3090), which the paper calls "similar" and credits to EZ-V2's
  distributed implementation without rollout and evaluation overheads [A9] (Table 7, App. J.3, pp.
  18-19, Sec. 5.2, p. 7).
- C6: Sampling-based Gumbel search beats Sample MCTS with fewer simulations: Fig. 3 (Quadruped Walk
  proprio, Acrobot Swingup vision) shows n=32 and n=16 above Sample MCTS n=50, and n=8 above it on
  both tasks; by the reader's count from Tables 4-5 (the paper says only that the search
  method is better in most tasks) EZ-V2 is higher in 13 of 14 cells (7 DMC tasks, proprio and vision), e.g.
  Quadruped Walk proprio 925.8 vs 254.7 and Acrobot vision 231.8 vs 73.9, and lower only on Cartpole
  Swingup Sparse vision (763.6 vs 786.1) [A1, A3, A4, A8] (Fig. 3, Sec. 5.3, p. 8, Table 4-5, App. J.2,
  p. 18).
- C7: The mixed value target beats multi-step TD in 15 and GAE in 14 of 17 ablation cells (reader's
  count from Tables 4-6; the paper says "most tasks"; 7 DMC proprio, 7 DMC vision, 3 Atari): e.g. Quadruped Walk proprio 925.8 vs 649.7 (TD) and 719.7 (GAE),
  Asterix 61810.0 vs 26023.1 and 22816.7, Qbert 16058.3 vs 9463.3 and 7807.3; TD is ahead on Pendulum
  Swingup proprio (836 vs 825.4) and Walker Run vision (496.7 vs 475.3), GAE on Cartpole Swingup
  Sparse vision (796.1 vs 763.6), Walker Run vision (491.5) and UpNDown (16255.3 vs 15224.3); Fig. 4
  adds a double-Q target on two tasks only [A1, A3, A4] (Fig. 4, Sec. 5.3, p. 9, Table 4-6, App. J.2,
  p. 18).
- C8: SVE's estimation MSE is bounded by `(4/N^2) sum_n (sum_t g^(2t) (Lr^2 es^2 + er^2) + g^(2H(n))
  (LV^2 es^2 + ev^2))` and goes to 0 as model errors go to 0 (a bound, not tested in the paper)
  [A7] (Sec. 4.3, Eq. 15, p. 6, App. E, pp. 13-15).
- C9: The sampled-action search guarantees policy improvement `q(s, a*_S) >= E_{a~p}[q(s,a)]` in the
  limit of many policy samples [A8] (Sec. 4.2, Eq. 6-7, pp. 4-5).
- C10: The conclusion asserts that EZ-V2 outperforms or is comparable to baselines that use more
  interaction data, with the gap narrowing as the interaction budget grows [A1, A4] (Sec. 6, p. 9).

## Implementation notes

- Code at https://github.com/Shengjiewang-Jason/EfficientZeroV2 (source: footnote 1, p. 6).
- The policy is a squashed Gaussian with mean `5*tanh` and softplus std; reward and value are
  categorical with 51 bins (source: App. G, p. 15).
- The action-sample mixture is `A_S = [A_S1, A_S2]` with the second part from a flattened version of
  the policy; the paper does not give the mixture ratio or the flattening (source: assumption,
  Sec. 4.2.1, p. 5 states neither).
- Atari uses 16 simulations and 8 sampled actions, DMC 32 and 16 (source: Table 3, p. 17).
- SVE is used after `T1`=4e4 training steps and for samples older than the newest `T2`=2e4 buffer
  entries; the paper's wording of the `T2` threshold is loose (source: Table 3, p. 17, Eq. 16, p. 6,
  App. F, p. 15).
- Parallel data, batch and learner workers; reanalysis uses a target model updated every 400 steps
  (source: App. H, p. 16, Table 3, p. 17).
- DMC action repeat 2, max episode length 1000; Atari action repeat 4 (source: Sec. 5.1, p. 6).
- Priorities of new data are warmed up from Bellman error with the current model (source: App. A,
  p. 12).

## Limitations / open questions

- The paper says the work is on simulated benchmarks and future work is real robots; it also says
  the gap to other algorithms narrows as the interaction budget grows (Sec. 6, p. 9).
- The abstract's "50 of 66" does not match a reader's recount of the DreamerV3 columns of Tables 1-2:
  56 wins (21 Atari, 17 proprio, 18 vision), 8 losses (3 Atari, 5 DMC), one tie (Freeway) and one
  missing entry (UpNDown), so "50" appears to count something else; the tally is not defined, and
  the notation for bold and underline in Tables 1-2 is not either. (Reader's reading.)
- The printed averages do not follow from the printed rows. Recomputed from Table 1's rows (reader's
  recount, script over the table text, checked against the page): EZ-V2 mean/median 2.680/1.235
  (printed 2.428/1.286); BBF 2.247/0.917 and EfficientZero 1.943/1.090 match; DreamerV3 over its 25
  listed games 1.059/0.340 (printed 1.120/0.490). From Table 2's rows: proprio TD-MPC2 731.2/800.6 vs
  EZ-V2 727.4/800.4 (printed 740.9/806.4 vs 723.2/800.4), so the proprio gap to TD-MPC2 nearly
  vanishes; vision EZ-V2 724.4/796.9 vs DreamerV3 496.3/514.3 (printed 726.1/788.1 vs 498.5/484.5).
  The ranking of the methods is unchanged. (Reader's reading, Table 1, p. 7, Table 2, p. 8.)
- App. J.3 (p. 18) says "1000 times fewer FLOPs"; Table 7 gives 3.6e10 / 4.7e7, about 770 times.
  (Sec. 5.2 gives only the 9216 vs 32 latent states.) (Reader's reading.)
- The compute figures cover Walker Run only, and probably only the low-dimensional model; nothing
  is reported for the convolutional pixel agent or Atari (A9). The training-time difference is
  attributed to implementation, not the algorithm (App. J.3, p. 19). (Reader's reading.)
- Table 1's "Hero" and "Private Eye" are far below DreamerV3 and EZ-V2 scores 0.0 on Freeway,
  where EfficientZero got 21.8; the paper does not discuss these games (Table 1, p. 7). (Reader's
  reading.)
- The ablations cover 7 DMC tasks and 3 Atari games chosen as "relatively most challenging", with
  no seed counts stated for them (App. J.2, p. 18).
- The SVE proof's convergence step ("obviously convergent") and the law-of-large-numbers step in
  Eq. 7 are informal (App. E, p. 15; Eq. 7, p. 5). (Reader's reading.)
- Open question: how much of the gain over EfficientZero on Atari comes from Gumbel search, SVE or
  hyperparameters? The paper gives per-component ablations only on 3 Atari games and only against
  GAE and multi-step TD (Table 6, p. 18).

## Related

- extends [[ye2021mastering]]: EfficientZero; EZ-V2 keeps its self-supervised consistency and
  training pipeline and replaces MCTS with Gumbel search, adds SVE and continuous-action support
  (App. A, p. 12).
- uses [[danihelka2022gumbel]]: Gumbel MuZero's policy improvement and Sequential Halving, adapted
  to continuous actions (Sec. 4.2.1, p. 4-5).
- related [[hubert2021learning]]: Sample MuZero, the sampled-action search that the ablation
  compares against (Fig. 3, p. 8).
- related [[hafner2024mastering]]: DreamerV3, the main general baseline (Fig. 1, p. 1; Table 1-2).
- related [[hansen2024tdmpc2]]: TD-MPC2, the continuous-control baseline and the compute comparison
  (Table 2, p. 8; Table 7, p. 19).
- related [[samsami2024mastering]]: R2I, another general agent reported against DreamerV3 on Atari
  100k and DMC proprio and vision (not the same agent or table).
- related [[agarwal2021deep]]: Atari 100k reporting practice; EZ-V2's Table 1 gives only point
  mean/median without intervals or stated seeds (Table 1, p. 7).
- related [[schrittwieser2020mastering]]: MuZero, the model-based search family it builds on.
- related (our setting, untested): a single-task, online, from-scratch sample-efficient agent for
  pixel games with a learned model and search; whether its Atari 100k and DMC results carry over to
  our game suites, observation formats or a multi-game setting has not been tested, and the paper
  trains one model per task.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
