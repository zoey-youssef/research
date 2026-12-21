---
id: fan2022minedojo
title: "MineDojo: Building Open-Ended Embodied Agents with Internet-Scale Knowledge"
authors: [Linxi Fan, Guanzhi Wang, Yunfan Jiang, Ajay Mandlekar, Yuncong Yang, Haoyi Zhu, Andrew Tang, De-An Huang, Yuke Zhu, Anima Anandkumar]
year: 2022
venue: NeurIPS 2022 Datasets and Benchmarks track
url: https://arxiv.org/abs/2206.08853
arxiv: 2206.08853
doi:
pdf_sha256: 68743684c375a3832f89031433cf310912d15c0464378f6095903000870b3f59
tags: [minecraft, video-language-reward, mineclip, benchmark, reward-learning, learned-evaluation]
area: imitation-from-video
area2: representation-learning
status: read
read: 2026-12-21
---

# MineDojo: Building Open-Ended Embodied Agents with Internet-Scale Knowledge

<!-- Read: arXiv v2 (22 Nov 2022). The PDF's footer says "36th Conference on Neural Information
Processing Systems (NeurIPS 2022) Track on Datasets and Benchmarks"; Crossref and OpenReview's
API agree. Pages 13-23 (references), 24-31 (appendix A-D: platform table, task-mining pipeline,
data collection) and 39-40 (datasheet) were not read in detail. -->

## TL;DR

A Minecraft task suite and web knowledge base, plus MineCLIP, a video-text model trained on YouTube
whose goal-vs-last-16-frames score is a dense PPO reward. On 8 programmatic tasks (MineCLIP plus a
success reward, 3 seeds) it is higher than manual dense rewards on 2 and lower on 6, not significant.

## Problem

RL agents are usually trained tabula rasa in narrow worlds with hand-made rewards, which doesn't
scale to open-ended tasks, and expert demonstrations at scale are costly (Sec. 1, p. 1-2;
Sec. 3, p. 5). Open-ended creative tasks also have no programmatic success check (Sec. 2,
p. 3). The paper wants a task suite, internet-scale knowledge, and a reward that works from
language and video without per-task engineering.

## Method

### Setup

- Simulator on MineRL with unified observation and action spaces; Overworld, Nether and End
  (Sec. 2, p. 3). A programmatic task is (G, 𝒢, ℐ, f_S, f_R): goal text, guidance, initial
  conditions, a binary success function, and an optional dense reward (Sec. 2.1, p. 4).
- 1,581 programmatic tasks in four categories (survival, harvest, tech tree, combat) and 1,560
  creative tasks that have no success function (Sec. 2.1-2.2, pp. 4-5). 64 starter tasks, 100
  evaluation episodes each recommended (Sec. 2.3, p. 5).
- Knowledge base: 730K+ narrated YouTube videos (33 years, 2.2B transcript words), 6,735 wiki
  pages, 340K+ Reddit posts with 6.6M comments (Sec. 3, pp. 5-6).
- The agent experiments use 12 tasks in three groups: Animal-Zoo (4 programmatic), Mob-Combat
  (4 programmatic), Creative (4) (Sec. 5, pp. 8-9, App. G.1, pp. 35-36).
- Observation for the agent: RGB frame, compass, GPS, 3×3×3 voxels, past action; 89 discrete
  actions (App. F.2, p. 34, App. G.2, p. 37).

### Architecture and sizes

- MineCLIP: frame-wise image encoder (ViT-B/16, 512-d) plus a temporal aggregator over 16 frames
  (160×256), plus a text encoder (12-layer GPT, 512 wide, 77 tokens); weights start from OpenAI
  CLIP, only the last two layers are finetuned, plus two CLIP-Adapter layers after the
  aggregator (Sec. 4.1, p. 7, App. E.2, p. 32). 150M parameters (Sec. 4.2, p. 8).
- Two aggregators: MineCLIP[avg] (average pooling, order-invariant) and MineCLIP[attn]
  (2-layer transformer, 8 heads) (Sec. 4.1, p. 8, App. E.2, p. 32).
- Policy: frozen MineCLIP image encoder for RGB, MLPs for other modalities, MLP heads; PPO with
  self-imitation (App. F.2-F.3, p. 34).

### Objective

- MineCLIP is trained with InfoNCE on positive video-text pairs (Sec. 4.1, p. 7).
- Reward DIRECT: r = max(P_G − 1/N_T, 0), where P_G is MineCLIP's softmax probability of the
  goal text against N_T − 1 negative prompts (the other tasks' goals) and 1/N_T is the chance
  baseline. DIRECT-Naive is r = P_G. DELTA is r_t = P_{G,t} − P_{G,t−1} (App. F.1, p. 33).
- Programmatic tasks with the Attn variant also add the binary success condition as a reward;
  creative tasks use MineCLIP only (Sec. 5, p. 9).
- Action smoothing: a KL penalty between consecutive action distributions over a 3-step window,
  weight 1e-7, added to PPO's loss (App. G.3, Eq. 3, p. 37, Table A.4, p. 36).
- Self-imitation: successful or high-return episodes (above mean + Δσ) go into a buffer used
  for supervised updates (App. F.3, Alg. 1, pp. 33-35).

### Training and compute

- MineCLIP: 640K pairs of 8-16 s clips with matched transcripts, 2 epochs, 8 V100s, FP16,
  peak lr 1.5e-4, batch 64 per GPU (Sec. 4.1, p. 8, App. E.1 and E.3, pp. 32-33, Table A.2,
  p. 32).
- RL: PPO, 3 seeds, success rate averaged over 200 evaluation episodes (Table 1, p. 7). The
  video encoder is slow to query, so text features are precomputed, the image encoder is
  reused and frame features are cached over the sliding window (Sec. 4.2, p. 8).
- Compute used by the RL runs is not given beyond the above (not stated).

### Design choices

- Fine-tuning on Minecraft YouTube data: the untuned OpenAI CLIP gives almost no success
  (C1, C2).
- Attn aggregator over Avg: better on some tasks, not all (C1, C11).
- DIRECT for moving targets, DELTA for static ones (C4).
- Self-imitation to offset the reward's cost and sparsity (Sec. 4.2, p. 8, Fig. A.8, p. 35; C8).
- Action smoothing so the policy's jittery video resembles smooth human footage (C5).

## Assumptions

- A1: The task can be described in a short language goal and a clip of the behaviour with
  matching speech exists in YouTube transcripts (keyword-matched) (Sec. 4.1, p. 8, App. E.1,
  p. 32).
- A2: The reward is computed on the agent's last 16 RGB frames and needs no domain adaptation
  other than video augmentation; rendered Minecraft frames are close enough to YouTube frames
  once the model is finetuned (Sec. 4.2, p. 8).
- A3: A set of negative prompts (other tasks' goals) is available when using DIRECT (App. F.1,
  p. 33).
- A4: For programmatic tasks the Attn results use MineCLIP together with the binary success
  reward (Sec. 5, p. 9).
- A5: The policy's action sequence is smooth enough that its video resembles human footage
  (reader's inference, App. G.3, p. 37).
- A6: Success on creative tasks is judged by a threshold on MineCLIP[attn]'s own reward, set with
  K-means on 100 successful and 100 failed human-labelled trajectories per task (Sec. 5, p. 9,
  App. G.4, p. 37).
- A7: Results are 3 seeds × 200 episodes on 12 tasks in one game (Table 1, p. 7).

## Claims

- C1: On the 8 programmatic tasks, an agent trained with MineCLIP[attn] plus the binary success
  reward has a mean of 37.2 against 44.6 for the manual dense reward (manual rewards exist for
  these 8 tasks only); the Paired-Student t-test over the 8 rows has p = 0.3991, so no difference
  was found, which isn't a demonstration of equivalence. Attn is higher on 2 of 8 rows (Milk Cow,
  Hunt Cow) and lower on 6; counting the better of Attn and Avg, MineCLIP is higher on 3 (adds
  Combat Zombie) [A1, A2, A3, A4, A7] (Table 1, p. 7, Sec. 5, p. 9).
- C2: The original OpenAI CLIP, not finetuned, gives 0.0 success on all 8 programmatic tasks and
  on 2 of 4 creative tasks (Dig Hole, Lay Carpet), and 26.3 and 9.9 on Find Nether Portal and
  Find Ocean; the authors conjecture, without a test, that it gives "misleading signals" worse
  than none because Minecraft creatures look unlike real ones [A1, A2, A7] (Table 1, p. 7,
  Sec. 5, p. 9).
- C3: A sparse-only baseline gets 47.8 on Combat Spider and 8.8 on Combat Zombie and at most 0.3
  on the other six programmatic tasks, so the tasks need nontrivial exploration [A7] (Table 1,
  p. 7, Sec. 5, p. 9).
- C4: Reward shaping matters: on the 4 Animal-Zoo tasks (the only group of Table A.3) DIRECT beats
  DIRECT-Naive and DELTA by a wide margin (Milk Cow 64.5 vs. 8.6 and 7.6). The paper asserts, with
  no table, that raw probability makes the agent stare at static targets and not approach, so
  DELTA is used for the creative tasks [A1, A3, A7] (Table A.3, p. 34, App. F.1, pp. 33-34,
  Table A.4, p. 36).
- C5: Action jitter from PPO makes the video unlike smooth human gameplay, degrading the reward
  signal; the paper adds a smoothing loss (no ablation reported) [A5] (App. G.3, p. 37).
- C6: As an automatic evaluator on 4 creative tasks, MineCLIP agrees with human labels with F1
  between 97.4 and 100 for both variants, against 48.7 to 98.4 for the original CLIP. On five
  harder tasks, scored on 50 YouTube segments each (not agent trajectories), Attn's F1 ranges from
  63.7 (Build a House) to 95.9 (Ride a Minecart), and Avg's 37.4 on Build a House is below the
  original CLIP's 52.9 [A1, A6] (Table 2, p. 8, Table A.5, p. 38, App. G.4, p. 37).
- C7: On unseen terrain, weather and lighting, MineCLIP agents gain 0.8% on Milk Cow and lose 32.9%, 22.9%
  and 15.4% (relative changes) on Hunt Cow, Combat Spider and Combat Zombie, against losses
  of 67.6%, 77.0%, 31.8% and 38.6% for the CLIP-encoder baseline (which is trained by
  imitation, not by MineCLIP reward) [A1, A7] (Table 3, p. 9, Sec. 5, p. 10).
- C8: Self-imitation greatly improves RL on Milk Cow and Shear Sheep, which stay near zero
  without it (curves, read from the figure) [A7] (Fig. A.8, p. 35).
- C9: A single agent for all 12 tasks, trained by self-imitation on successful trajectories (not by
  RL on the MineCLIP reward), improves on 6 tasks, loses on 4 and is about equal on 2 relative to
  the three multi-task agents (one per task group), with a paired t-test p = 0.3720 [A7]
  (Table 4, p. 10, Sec. 5, p. 10).
- C10: On two novel tasks, the multi-task agent gets 1.3 (Hunt Pig) and 1.6 (Harvest Spider
  String) zero-shot; after RL finetuning with MineCLIP it gets 46.0 and 36.5, against 0.0 and 12.5
  for a from-scratch baseline given the same budget of about 5% of the total samples [A1, A2, A7]
  (Table 5, Sec. 5, pp. 10-11).
- C11: Creative-task success is decided by MineCLIP[attn] itself, so for the Attn agent the reward
  and the judge are one model. With MineCLIP as the only reward, Attn gets 37.4 (Find Nether
  Portal), 33.4 (Find Ocean), 91.6 (Dig Hole), 97.6 (Lay Carpet), with standard deviations up to
  45.6 over 3 seeds; Avg is higher on 3 of 4 (89.8, 54.3, 98.8) and lower on Dig Hole (88.1)
  [A6, A7] (Table 1, p. 7, Sec. 5, p. 9).

## Implementation notes

- MineCLIP queries use the last 16 frames sliding window, two overlapping 8-frame halves share
  cached frame features (source: Sec. 4.2, p. 8).
- DIRECT uses the other tasks' goal strings as negatives (source: App. F.1, p. 33).
- Delta reward for the Creative group; DIRECT for Animal-Zoo and Mob-Combat (source: Table A.4,
  p. 36).
- Manual dense rewards used as baselines, with weights per task, e.g. Milk Cow nav 10 and
  success 200, Hunt Cow attack 5, nav 1, success 200, Mob Combat attack 5, success 200 (source:
  App. G.1, p. 35-36). These are per-task weights, the paper doesn't say how they were chosen.
- Action space trimmed to 89 choices (81 camera, 6 movement, use, attack) (source: App. G.2,
  p. 37).
- SI buffer threshold 2σ (Animal-Zoo, Mob-Combat) or 0.5σ (Creative), SI every 100K env steps
  (source: Table A.4, p. 36).

## Limitations / open questions

- YouTube video has no actions, so the method learns a reward, not a policy (App. H, p. 38).
- The authors call MineCLIP a proof of concept; more data or parameters may improve its
  evaluation, and human judgement remains useful (App. G.4, p. 38).
- Creative-task results have very wide standard deviations (Table 1, p. 7).
- Table 1's text says MineCLIP outperforms hand-made rewards "in three of the tasks", true only
  counting the better of two variants per task; the Attn column alone is higher on 2 (reader's
  count, Table 1, p. 7).
- Open question: the evaluator is the same model as the reward; an agent optimising MineCLIP
  hard would be scored by MineCLIP, so agreement with humans (Table 2) was measured on
  human-curated success and failure trajectories, not on the policy's own optimised output. The
  paper doesn't test for reward hacking (reader's question).
- Open question: DIRECT's reward depends on the negative prompt set; how it changes with that
  set isn't ablated (reader's question).

## Related

- related [[aytar2018youtube]]: also turns web video into a reward for hard-exploration games,
  by embedding alignment rather than a language-conditioned contrastive model.
- related [[zakka2021xirl]]: named by the paper among the video-reward works (Sec. 6, p. 11);
  XIRL's reward comes from temporal cycle-consistency, MineCLIP's from text-video similarity.
- related [[baker2022video]]: VPT, the concurrent route from the same kind of video, via an
  inverse-dynamics model and behaviour cloning (Sec. 6, p. 11).
- related [[escontrela2023video]]: a video model's likelihood as reward; MineCLIP uses a
  language-conditioned similarity instead, and both need an exploration or shaping term.
- related [[klissarov2024motif]]: another learned reward (from LLM preferences) that can be
  exploited; MineCLIP's paper reports no such test.
- related [[ng1999policy]]: potential-based shaping with a fixed state potential (its C1, A8);
  see the reader's inference about DELTA in the our-setting line below.
- related [[lifshitz2023steve1]]: builds on MineCLIP, using its video embedding as the goal
  space instead of as a reward.
- related [[wang2023describe]]: its planner's goal selector is a learned horizon predictor, which beats
  MineCLIP- and CLIP-based selectors (its C6).
- related (our setting, untested): MineCLIP needs a text goal, YouTube footage of the game with
  matching transcripts, and a game close to its pretraining domain; shmups lack that footage
  and speech. The transferable parts are the cheaper ones: shaping with a baseline (DIRECT's
  chance-level subtraction), checking a learned reward against human labels (Table 2) before
  trusting it, and noting that the unfinetuned CLIP gave almost nothing (C2). DELTA, P_t − P_{t−1}, has the
  potential form for γ = 1, but the runs use γ = 0.99 (Table A.4) and P depends on a 16-frame
  window, and DIRECT isn't of that form (reader's inference; see ng1999policy).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
