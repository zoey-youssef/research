---
id: student-past-teacher-own-reward
title: What lets a learner that starts from a teacher, guide or demonstrations end above it?
areas: [rl-algorithms, distillation-compression, exploration]
queries: [student outperforms teacher own reward, guide policy roll-in learner exceeds guide]
updated: 2026-12-09
---

# What lets a learner that starts from a teacher, guide or demonstrations end above it?

## Question

When a learner is taught by a teacher, a prior policy or demonstrations, which of own reward, a
distillation weight decayed to zero, or rolling the teacher's states in lets it end above that
teacher, and what can go wrong? Our setting: one small student per game, taught by a multi-game
generalist; the measure is its score on its game against the teacher's.

## Short answer

- **Own reward.** On DMLab the authors find own reward needed to beat same-size teachers
  ([[schmitt2018kickstarting#C11]]). A constant distillation weight plateaued near the teacher (41.2 and
  40.8 against 39.7); decayed to zero it reached 50.3-60.8, against 51.9 from scratch
  ([[schmitt2018kickstarting#C5]], [[schmitt2018kickstarting#C6]], [[schmitt2018kickstarting#C7]]).
- **At the teacher, not past it.** Ten epochs of distillation then own-reward PPO reached 100% and 89% of
  the teacher on Atari ([[green2019distillation#C6]], [[green2019distillation#A8]]).
- **Demonstrations.** From 3-12 human episodes imitation stayed below the best episode in all 42 games;
  with RL on own reward it passed the best on 13 or 14 games ([[hester2018demonstrations#C10]],
  [[hester2018demonstrations#C5]]).
- **Rolling a guide in.** With no loss towards the guide, only its rolled-in states, learners reached about
  0.53 grasping success from a guide of 8.4% success, and 0.54 at 20 demonstrations against 0.05 for BC
  ([[uchendu2023jump#C9]], [[uchendu2023jump#C6]]), on robot grasping and mazes only.
- **Caution.** Reward can stop on-policy distillation converging ([[czarnecki2019distilling#C3]]); with a
  flawed teacher, copying saturates below what adding true reward reaches ([[czarnecki2019distilling#C12]]).
- **Not compared.** No note compares rolling a guide in with a KL or kickstarting pull.

## Evidence

### Own reward, a decayed weight, demonstrations and roll-in

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[schmitt2018kickstarting#C11]] | Kickstarting from multiple large single-task teachers beats distillation loss alone (same architecture, no RL losses) by a margin that widens with training; the authors say own-reward learning is necessary to outperform the teacher | [[schmitt2018kickstarting#A1]], [[schmitt2018kickstarting#A2]], [[schmitt2018kickstarting#A3]], [[schmitt2018kickstarting#A4]], [[schmitt2018kickstarting#A5]], [[schmitt2018kickstarting#A6]] | read | - |
| [[schmitt2018kickstarting#C5]] | A constant λ of 1 or 2 does well early (40.0, 39.6 at 1B) but plateaus near the teacher (41.2, 40.8 at 10B; teacher 39.7) | [[schmitt2018kickstarting#A1]], [[schmitt2018kickstarting#A2]], [[schmitt2018kickstarting#A3]], [[schmitt2018kickstarting#A4]], [[schmitt2018kickstarting#A6]], [[schmitt2018kickstarting#A7]] | read | - |
| [[schmitt2018kickstarting#C6]] | Linear schedules to zero, score at 10B by (start weight, end frame): (1, 1B) 59.4, (1, 2B) 60.8, (1, 4B) 53.1, (2, 1B) 60.5, (2, 2B) 51.5, (2, 4B) 50.3; PBT 56.9, from scratch 51.9 | [[schmitt2018kickstarting#A1]], [[schmitt2018kickstarting#A2]], [[schmitt2018kickstarting#A3]], [[schmitt2018kickstarting#A4]], [[schmitt2018kickstarting#A6]], [[schmitt2018kickstarting#A7]] | read | - |
| [[schmitt2018kickstarting#C7]] | Decaying λ quickly matters; PBT works nearly as well as the best hand schedules without a sweep | [[schmitt2018kickstarting#A1]], [[schmitt2018kickstarting#A2]], [[schmitt2018kickstarting#A3]], [[schmitt2018kickstarting#A4]], [[schmitt2018kickstarting#A6]], [[schmitt2018kickstarting#A7]] | read | - |
| [[green2019distillation#C6]] | Distilling for 10 epochs and then training with PPO for 20×10⁶ steps (27% of the direct training budget) reaches 100% of the teacher's geometric mean for the medium student and 89% for the low one, above the distilled-only students' 94% and 85% | [[green2019distillation#A1]], [[green2019distillation#A2]], [[green2019distillation#A3]], [[green2019distillation#A4]], [[green2019distillation#A5]], [[green2019distillation#A6]], [[green2019distillation#A7]] | read | - |
| [[hester2018demonstrations#C10]] | From 3 to 12 human episodes per game, pure imitation is worse than the demonstrator in every game: its mean is below the best demonstration episode in all 42, at or above the worst in 7 | [[hester2018demonstrations#A1]], [[hester2018demonstrations#A2]], [[hester2018demonstrations#A3]], [[hester2018demonstrations#A5]], [[hester2018demonstrations#A7]] | read | - |
| [[hester2018demonstrations#C5]] | DQfD (demonstrations kept in replay while it learns from own reward) outperforms the worst demonstration episode in 29 of 42 games, and by the text the best in 14; Table 2's means support 13 | [[hester2018demonstrations#A1]], [[hester2018demonstrations#A2]], [[hester2018demonstrations#A3]], [[hester2018demonstrations#A4]], [[hester2018demonstrations#A5]], [[hester2018demonstrations#A6]], [[hester2018demonstrations#A7]], [[hester2018demonstrations#A8]] | read | - |
| [[czarnecki2019distilling#C3]] | Once environment rewards are added, on-policy distillation can oscillate and never converge, shown on a 7-state MDP where the student shares a parameter across states the teacher tells apart | [[czarnecki2019distilling#A1]], [[czarnecki2019distilling#A3]] | read | - |
| [[czarnecki2019distilling#C12]] | When the teacher's top action is flipped in 25% of states, methods that copy it fully saturate around 2-4 points, adding true rewards saturates around 6.5, and V-gating recovers the full teacher performance of about 7 | [[czarnecki2019distilling#A2]], [[czarnecki2019distilling#A4]], [[czarnecki2019distilling#A5]], [[czarnecki2019distilling#A6]], [[czarnecki2019distilling#A7]] | read | - |
| [[uchendu2023jump#C9]] | A guide trained on an easier or different task still helps: an indiscriminate-grasping guide (90% indiscriminate, 5% instance success) used on instance grasping is a bit worse than a BC instance guide (8.4% success) but far above vanilla QT-Opt; read from the plot, QT-Opt+JSRL reaches about 0.53 instance-grasping success with the 8.4% guide (by about 23k steps) and with the indiscriminate guide (by about 40k steps), against about 0.01 for vanilla QT-Opt. Guides from antmaze-*-play improve IQL fine-tuning on the corresponding diverse mazes for medium and large | [[uchendu2023jump#A1]], [[uchendu2023jump#A2]], [[uchendu2023jump#A6]], [[uchendu2023jump#A7]] | read | - |
| [[uchendu2023jump#C6]] | On simulated vision-based grasping with 20 demonstrations, QT-Opt+JSRL gets 0.91 (indiscriminate) and 0.54 (instance) against QT-Opt's 0.00 and 0.29, AW-Opt's 0.33 and 0.44, and BC's 0.19 and 0.05 (JSRL-Random: 0.89 and 0.53). With 20k demonstrations AW-Opt and BC catch up (indiscriminate 0.93 and 0.92 against JSRL's 0.95), so the benefit is largest when data does not cover the state-action space; 3 seeds | [[uchendu2023jump#A1]], [[uchendu2023jump#A2]], [[uchendu2023jump#A6]], [[uchendu2023jump#A7]] | read | - |

Rows 1-4: kickstarting on DMLab; 5: distillation then PPO on Atari; 6-7: human demonstrations on Atari;
8-9: reward added to on-policy distillation in a tabular MDP and a tabular task; 10-11: guide roll-in on robot
grasping and mazes ([[uchendu2023jump#A6]], [[uchendu2023jump#A7]]).

## Conflicts

- [[rusu2016policy#C3]] and [[rusu2016policy#C4]] have pure-distillation students above their teachers'
  mean, while [[schmitt2018kickstarting#C11]] holds own reward needed to outperform
  ([[schmitt2018kickstarting#C5]]) and [[guo2014deep#C6]] has the teacher above every student. Setting may
  explain it: distilled DQN copies are more stable ([[rusu2016policy#C9]]); schmitt's are multi-task DMLab
  agents ([[schmitt2018kickstarting#A6]]); guo's teacher a full-state planner.

## Gaps

- paper: rolling a guide policy in against a KL or kickstarting pull towards the same teacher, with the same learner and reward; [[uchendu2023jump]] puts distillation out of scope (App. A.1, p. 12) and no other note compares them.
- paper: own reward or roll-in on Atari with a student smaller than its teacher, scored against that teacher; the Atari claims here reach the teacher, not past it.

## What it means for us

For a per-game student taught by a generalist, own reward after or alongside a decaying distillation
weight is the route with evidence of passing a teacher (DMLab, human demonstrations); on Atari it reached
the teacher. Rolling a guide in has only grasping and maze evidence and no comparison with distillation, so it
stays a candidate. Mixing reward into on-policy distillation needs a convergence check.

<!-- kb:written-against
czarnecki2019distilling status=read tldr=309907cf related=3ae00285 limitations=84d9073c experiments=d789759b C1=0f46a215 C2=5e54a10b C3=5570f1cb C4=c5418b87 C5=bcaa8433 C6=110ec42e C7=6d79306e C8=ffad415f C9=90526033 C10=08a633c3 C11=327fb600 C12=3ae156d6 C13=b12f4ec4 C14=5f1d64ec C15=8f64fa55 C16=92815fd2 A1=dc06930d A2=50e401fc A3=ac97c79c A4=fd92c62d A5=8744d908 A6=ec0e40e3 A7=42619c53
green2019distillation status=read tldr=8073bb68 related=952eb554 limitations=4593e039 experiments=d789759b C1=dbcdf9ef C2=9b061c86 C3=328321ab C4=2d5a548b C5=653f84bd C6=6fe37bbe C7=4c31a25a C8=1cd1c0a9 C9=e48b53c2 C10=e9f3cca6 A1=b09de38d A2=183f96f5 A3=61b12d59 A4=a42c1d98 A5=016f0324 A6=aa9f62a7 A7=db0b5e78 A8=59385124
guo2014deep status=read tldr=92353d30 related=adaf1615 limitations=a9a63cbb experiments=d789759b C1=8648892d C2=5b4d893c C3=d4131ea7 C4=560d1fb9 C5=6e172c4a C6=afe31033 C7=ed5833a6 C8=5ea5e9a4 C9=0d436446 C10=2fe98422 C11=b474fcbb A1=af1538c6 A2=000ef60a A3=47dd5166 A4=37d5bef3 A5=7e6fccef A6=2ddfd82f A7=4ebacd85
hester2018demonstrations status=read tldr=30803de7 related=7a83d4c4 limitations=0e097bd8 experiments=d789759b C1=61e03a0a C2=996fbe70 C3=2fe3078b C4=a6ad03a8 C5=8c8b1f3a C6=7fe75b7e C7=d5f3a4e1 C8=8baaf4a4 C9=18c3ebdd C10=beff6655 C11=c71fecc9 C12=0898d467 C13=0c1320e9 C14=0f737d60 C15=307df99d A1=6e92dc79 A2=497f7235 A3=2edd5dbb A4=1696af6a A5=c65c6320 A6=6c2d95ed A7=4af506b0 A8=e6d39572
rusu2016policy status=read tldr=efc677d3 related=c633c2db limitations=d201294a experiments=d789759b C1=dec9367f C2=e192e146 C3=7df7378e C4=34a2a319 C5=9fa157dc C6=00276092 C7=c8912062 C8=0f01bdfd C9=bc2b417e C10=415cea27 C11=edff7224 A1=ad348f81 A2=7171d9da A3=4ea7a13f A4=26bbdc11 A5=0718709e A6=c97b2287
schmitt2018kickstarting status=read tldr=1569ad2c related=728e8fa7 limitations=cec7849a experiments=d789759b C1=badc5633 C2=36d49710 C3=8e460f88 C4=3f712069 C5=18e148c3 C6=0529337e C7=806499a2 C8=b3eee604 C9=888e42ea C10=21dbcd2e C11=3172de5f C12=e07e2620 C13=a14922e4 C14=9012551c C15=01deaff2 A1=7fe06a6a A2=a5bb1b95 A3=e138ace7 A4=4aa9f3c6 A5=d8ecc835 A6=4079d486 A7=af8e5080
uchendu2023jump status=read tldr=ef1df210 related=945956c9 limitations=ce61101d experiments=d789759b C1=d3d9998f C2=0c8818d2 C3=a169fd0c C4=c4dbc55e C5=a71811bb C6=38f2508c C7=9964d2bb C8=8917c9b6 C9=c0ef60a6 C10=c66652cd A1=d511a471 A2=99e22d8c A3=641da726 A4=f2d6c334 A5=de72cb33 A6=5684e5fb A7=362faf29
query "student outperforms teacher own reward": caron2021emerging czarnecki2019distilling green2019distillation guo2014deep jiao2020tinybert romero2015fitnets rusu2016policy schmitt2018kickstarting sun2019realtime turc2019well wang2020minilm zagoruyko2017paying zhang2026balanced
query "guide policy roll-in learner exceeds guide": agarwal2020optimistic burda2019exploration grigsby2024amago hessel2019popart kumar2020conservative mnih2016asynchronous samsami2024mastering schmidt2024actions simateam2025sima uchendu2023jump vanhasselt2016double
-->
