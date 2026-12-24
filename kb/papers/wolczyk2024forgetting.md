---
id: wolczyk2024forgetting
title: "Fine-tuning Reinforcement Learning Models is Secretly a Forgetting Mitigation Problem"
authors: [Maciej Wołczyk, Bartłomiej Cupiał, Mateusz Ostaszewski, Michał Bortkiewicz, Michał Zając, Razvan Pascanu, Łukasz Kuciński, Piotr Miłoś]
year: 2024
venue: ICML 2024
url: https://arxiv.org/abs/2402.02868
arxiv: 2402.02868
doi:
pdf_sha256: db3fd2b63ef0ad59cfc46a87fbf19e85181a860e3ae5df737b76974036f5a9e3
tags: [fine-tuning, forgetting, knowledge-retention, behavioural-cloning, kickstarting, montezuma, nethack]
area: rl-algorithms
area2: cross-domain-transfer
status: read
read: 2026-12-21
---

# Fine-tuning Reinforcement Learning Models is Secretly a Forgetting Mitigation Problem

## TL;DR

Fine-tuned RL policies lose skill on states they don't visit early in fine-tuning; distilling from
the old policy, on its own states or the new ones depending on the case, or penalising weight change
helps. On Montezuma's Revenge the gain is smaller, and plain fine-tuning still beats from scratch.

## Problem

Fine-tuning a pre-trained RL model often fails to use what it knew. Unlike supervised fine-tuning,
the data the model sees depends on its own actions, so skills for states reached only late can
deteriorate before they are visited again (Sec. 1, pp. 1-2).

## Method

### Setup

- States split into CLOSE (seen early in fine-tuning) and FAR (reached only through CLOSE). Two
  cases: a state coverage gap (the pre-trained policy is good on FAR, not on CLOSE) and an imperfect
  cloning gap (a slightly perturbed copy of a good policy) (Sec. 2, pp. 2-3, Fig. 1).
- NetHack (Human Monk): pre-trained by behavioural cloning on 115B transitions from a scripted bot
  (Sec. 3, p. 4). Montezuma's Revenge: pre-trained from Room 7 onwards, fine-tuned from the start
  (Sec. 3, p. 4). RoboticSequence: four Meta-World stages, pre-trained on the last two (Sec. 3, p. 4).

### Architecture and sizes

- NetHack: a 33M-parameter LSTM model with policy and baseline heads, APPO (App. B.1, p. 18).
- Montezuma: PPO with Random Network Distillation; 128 environments, 128 steps (App. B.2, Table 2,
  p. 20).
- RoboticSequence: SAC, MLPs of 4 layers of 256, one head per stage (App. B.3, p. 21, p. 22).

### Objective

- The RL loss plus one retention loss on the actor only: behavioural cloning (KL to the old policy
  on states from pre-training; in NetHack on the scripted bot's trajectories, not the starting
  policy's), kickstarting (the same KL on states the current policy visits),
  elastic weight consolidation, or, for SAC, old transitions kept in the replay buffer (Sec. 2,
  p. 3, App. C, pp. 23-24).

### Training and compute

- NetHack: the cloned starting policy had no critic, so the baseline head is first pre-trained for
  500M steps with the rest frozen (no ablation; not mentioned for Montezuma); encoders stay
  frozen and entropy is off under retention; kickstarting weight 0.5 decayed by 0.99998 per train
  step, cloning weight 2.0 without decay; over 500M steps in under 24 h on an A100 (App. B.1,
  p. 19).
- Montezuma: γ 0.999, λ 0.95, sticky actions 0.25, a lost life doesn't end the episode; cloning data
  is over 500 trajectories of a PPO agent scoring about 7,000 (App. B.2, p. 20).
- Meta-World experiments use at least 20 seeds and 90% intervals (App. B.3, p. 22).

### Design choices

- Retention on the actor only, not the critic (App. C.5, p. 24).
- Behavioural cloning on the old policy's states for a coverage gap, kickstarting on online states
  for a cloning gap (C6) (Sec. 4, p. 5).
- In RoboticSequence, on success the agent is paid the reward it would have collected until the time
  limit, 1.5 × the last step's reward × the steps left, so that the policy doesn't avoid succeeding
  to keep collecting; the normalised time step is added to the state (App. B.3, p. 22).

## Assumptions

- A1: The pre-trained policy is good on part of the downstream task's states that fine-tuning doesn't
  visit early on (Sec. 2, pp. 2-3).
- A2: The downstream task is a single stationary task, and only performance on it matters (Sec. 2,
  p. 3, App. C, p. 23).
- A3: States or trajectories from the pre-training distribution, with the actions of the old policy
  or of the expert it was cloned from, are available (needed for cloning and replay) (Sec. 5, p. 8,
  App. B.1, p. 19).
- A4: The pre-trained policy and reward are close enough to the task that keeping the old behaviour
  is wanted (Sec. 7, p. 9).

## Claims

- C1: Vanilla fine-tuning often fails to use the pre-trained policy because it deteriorates on states
  not visited early in fine-tuning; in NetHack and RoboticSequence knowledge retention methods
  prevent much of this [A1, A2, A3] (Sec. 4, p. 4, Sec. 5, pp. 6-7).
- C2: NetHack, 1,000 evaluation episodes on last checkpoints: score 776 from scratch, 647 vanilla
  fine-tuning, 3,976 with EWC, 7,610 with cloning, 10,588 with kickstarting. The pre-trained starting
  policy is itself the earlier neural best, about 5,000: plain fine-tuning fell from there to 647,
  EWC also ended below it, and kickstarting doubled it [A1, A2, A3] (Sec. 4, p. 4, Table 4, p. 25).
- C3: Montezuma's Revenge: under vanilla fine-tuning the success rate in Room 7 falls from about 0.8
  and only partly recovers once the agent gets back there (about 0.6 at 70M steps), while cloning
  and EWC end about 0.74 to 0.78 against the pre-trained 0.81 (read from the plot) [A1, A2, A3]
  (Sec. 5, p. 7, Fig. 6).
- C4: Montezuma return at about 70M steps: cloning with KL weight 0.025 reaches about 6,000, vanilla
  fine-tuning about 4,400 and PPO from scratch about 3,400; with weight 0.005 cloning ends about
  level with vanilla fine-tuning; EWC also ends about level with it (read from the plots) [A1, A2,
  A3] (Fig. 3, p. 5, App. B.2, Fig. 13, p. 21).
- C5: RoboticSequence: cloning completes all four stages 80% of the time, while vanilla fine-tuning is
  virtually indistinguishable from training from scratch [A1, A2, A3] (Sec. 4, p. 5, Fig. 3, p. 5).
- C6: Kickstarting is best for NetHack's cloning gap, but fails in Montezuma and RoboticSequence,
  where it matches the old policy on CLOSE states that weren't in pre-training (stated, no metrics
  reported); cloning works there. Even in NetHack, kickstarting struggles to keep the Sokoban skill,
  since online data has no Sokoban early on, while cloning rehearses it [A1, A3] (Sec. 4, p. 5,
  Sec. 5, p. 6).
- C7: Cloning keeps good performance on RoboticSequence with as few as 100 stored samples, with a
  larger early drop [A1, A3] (App. F, Fig. 26, p. 36, p. 37).
- C8: When the pre-trained tasks come first in the sequence there is no forgetting, and vanilla
  fine-tuning does as well as retention or slightly better [A2] (App. F, Fig. 24, p. 35, p. 36).
- C9: The longer the sequence of new stages before the known ones, the less vanilla fine-tuning gains
  from pre-training: forward transfer on push-wall falls from 0.18 with one to -0.00 with four, while
  cloning stays at 0.93 to 0.98 [A1, A2, A3] (App. F, Table 6, p. 36).
- C10: Retention can stop a suboptimal pre-trained policy from improving [] (Sec. 7, p. 9).
- C11: A larger network does not cure the forgetting. On RoboticSequence (SAC, MLPs of 2, 3 or 4
  layers with 256, 512 or 1024 hidden units) there is no clear correlation between size and
  forgetting. Vanilla fine-tuning's success on the pre-trained stages drops to about zero at the
  start at every size; its overall success ends at, for widths 256 / 512 / 1024: 2 layers 0 / 0 /
  0.1, 3 layers 0.17 / 0.72 / 0.8, 4 layers 0.27 / 0.43 / 0.15. Cloning ends about 0.8 at all nine
  sizes, and EWC tends to fail with 2 layers (about 0.1 / 0.4 / 0) (read from the plots) [A1, A2,
  A3] (Sec. 5, p. 7, App. F, Fig. 27, p. 32, p. 33, p. 38, p. 39, p. 40).

## Implementation notes

- How long retention stays on, per environment: in NetHack cloning's weight is constant (2.0, no
  decay) and kickstarting's (0.5) is decayed by 0.99998 every train step; in RoboticSequence the
  replay of old transitions is kept throughout training, as a protected 10% of the buffer (SAC
  replay, not a KL pull); no schedule is stated for Montezuma or for RoboticSequence's other methods
  (source: App. B.1, p. 19, App. B.2, p. 20, App. B.3, p. 22, App. C.3, p. 24).
- Code: github.com/BartekCupial/finetuning-RL-as-CL, not opened (source: Sec. 3, p. 4).

## Limitations / open questions

- Stated: simple retention methods, two transfer cases, no very large models (Sec. 7, p. 9).
- The Montezuma evidence is the weakest: gain depends on the KL weight (C4), and Appendix E says
  cloning didn't prevent the drop when pre-training started from Room 14 (App. E, p. 30).
- The paper names slight changes of reward between pre-training and fine-tuning as a frequent cause
  of the cloning gap (Sec. 2, p. 3), but none of its experiments changes a reward (reader's
  observation; NetHack's starting policy was cloned, with no reward). Does retention help or hurt
  under a changed reward?

## Related

- uses [[schmitt2018kickstarting]]: kickstarting's distillation loss.
- uses [[burda2019exploration]]: PPO with RND is the Montezuma learner.
- uses [[tuyls2024scaling]]: its scaled cloned model is the NetHack starting policy. That note's C11
  gives 7,784 on Human Monk against 5,218 in this paper's Table 5 (p. 26); cause not checked.
- related [[uchendu2023jump]]: fine-tuning with a random critic also loses the pre-trained policy.
- related [[baker2022video]]: a KL pull to the pretrained policy to keep skills in Minecraft.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
