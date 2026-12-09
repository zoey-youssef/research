---
id: policy-distillation-per-game-student
title: How much of a larger or multi-game teacher's score does a small distilled student keep, and what does the recipe need?
areas: [game-agents, rl-algorithms, distillation-compression]
queries: [distilled student matches teacher score smaller network, student network selects action seconds planner teacher real-time, policy distillation student teacher, generalist agent multi-game atari human-normalized, dagger student visited states expert labels, student outperforms teacher own reward, guide policy roll-in learner exceeds guide]
updated: 2026-12-09
---

# How much of a larger or multi-game teacher's score does a small distilled student keep, and what does the recipe need?

## Question

When a network imitates a larger, slower or multi-game teacher, how much of the teacher's
score does it keep on one game, how small can it be, and which choices (loss, whose states, an
added reward) decide that? Our setting: one student per game, acting on every frame at 60 Hz,
taught by a multi-game generalist; the measure is its score on its game against the teacher's.

## Short answer

- **Size.** On Atari, per-game students 4 and 15 times smaller than their DQN teachers match or exceed
  them in geometric mean over 10 games, and keep 83.9% at 27 times, per game 21-137%
  ([[rusu2016policy#C3]], [[rusu2016policy#C4]], [[rusu2016policy#C5]]). From a PPO teacher's
  probabilities, students of 25% and about 6% kept 94% and 85% ([[green2019distillation#C4]]). Cloning's
  return-optimal size grows with compute ([[tuyls2024scaling#C4]]).
- **Loss.** Sharpened KL beat MSE and NLL ([[rusu2016policy#C1]]); classifying beat regressing a planner's
  values ([[guo2014deep#C7]]); reverse KL beat forward KL in 15 of 21 pairs, unseeded, with the teacher
  training alongside and the student also learning from reward ([[sun2019realtime#C3]],
  [[sun2019realtime#C4]], [[sun2019realtime#A2]], [[sun2019realtime#A3]]).
- **States.** Labelling student-visited states beat teacher-only data on 4 of 7 Atari games, tied on 3
  ([[guo2014deep#C3]]), and learned about 3× faster on tabular grids ([[czarnecki2019distilling#C5]]).
  Teacher data sufficed in one Atari study ([[rusu2016policy#C10]]); cloning a PPO expert's actions on
  ample data reached its return on 7 of 8 ([[tuyls2024scaling#C7]]).
- **Beyond the teacher.** On DMLab own reward was needed to beat same-size teachers
  ([[schmitt2018kickstarting#C11]]); a larger student stayed near a small teacher (39.7) under a constant
  distillation weight and reached 50.3-60.8 with one decayed to zero, against 51.9 from scratch
  ([[schmitt2018kickstarting#C5]], [[schmitt2018kickstarting#C6]]). From 3-12 human episodes, imitation stayed
  below the best in all 42 games; with own reward added, 13 or 14 passed it ([[hester2018demonstrations#C10]],
  [[hester2018demonstrations#C5]]). With no loss towards a guide, only its rolled-in states, a learner ended far
  above it: guide 8.4% success, learner about 0.5; 0.54 at 20 demonstrations against 0.05 for BC
  ([[uchendu2023jump#C9]], [[uchendu2023jump#C6]]).
- **The teacher.** Multi-game generalists score below specialists on Atari, one by far ([[lee2022multigame#C2]],
  [[reed2022generalist#C2]], [[gallouedec2024jack#C6]]), though an offline Q-learner on 40 games reached 114%
  IQM of human, not of specialists ([[kumar2023diverse#C4]]); a larger student passed the one multi-task teacher
  distilled here ([[schmitt2018kickstarting#C3]]), as it did untaught ([[schmitt2018kickstarting#C6]]). Blind
  spots pass on ([[guo2014deep#C11]]); expert quality caps cloning ([[tuyls2024scaling#C16]]); cloning
  suboptimal multi-game data falls far below the data's score ([[kumar2023diverse#C2]]); a costly expert can
  make data the bottleneck ([[tuyls2024scaling#C17]]).
- **Speed, and our setting.** A CNN student acts in about 1e-4 s, its planning teacher in seconds, on
  undescribed hardware ([[guo2014deep#C8]]). It is a conjecture for us: no claim has a generalist teacher
  and a smaller per-game student, a 60 Hz student, or size and student-visited states tested together.

## Evidence

### How small the student can be

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[rusu2016policy#C3]] | A student with 427,874 parameters (25% of DQN's 1,693,362; about 4×) reaches 108.3% geometric mean over 10 games; per game 78.6% (Space Invaders) to 142.7% (Seaquest), 8 of 10 at or above the teacher | [[rusu2016policy#A1]], [[rusu2016policy#A2]], [[rusu2016policy#A3]], [[rusu2016policy#A4]], [[rusu2016policy#A5]] | read | - |
| [[rusu2016policy#C4]] | A student with 113,346 parameters (7%; about 15×) reaches 101.7% geometric mean; per game 49.4% (Space Invaders) to 163.5% (Seaquest), 6 of 10 at or above the teacher | [[rusu2016policy#A1]], [[rusu2016policy#A2]], [[rusu2016policy#A3]], [[rusu2016policy#A4]], [[rusu2016policy#A5]] | read | - |
| [[rusu2016policy#C5]] | A student with 61,954 parameters (4%; about 27×) reaches 83.9% geometric mean; per game 20.9% (Space Invaders) to 137.4% (Seaquest), 4 of 10 at or above the teacher | [[rusu2016policy#A1]], [[rusu2016policy#A2]], [[rusu2016policy#A3]], [[rusu2016policy#A4]], [[rusu2016policy#A5]] | read | - |
| [[green2019distillation#C4]] | Distilled students reach 94% (medium, 25% body parameters) and 85% (low, about 6%) of the PPO teacher's geometric mean over 10 games; per game, medium / low vs teacher: Beamrider 6284 / 5489 vs 7500, Breakout 248 / 201 vs 277, Space Invaders 1432 / 1382 vs 1653, Q*bert 28554 / 23019 vs 28367 (6 more games in the note) | [[green2019distillation#A1]], [[green2019distillation#A2]], [[green2019distillation#A3]], [[green2019distillation#A4]], [[green2019distillation#A5]], [[green2019distillation#A7]], [[green2019distillation#A8]] | read | - |
| [[green2019distillation#C5]] | The paper states that distilled students significantly exceed or meet equal-capacity agents trained directly in the environment; geometric means are 94% vs 88% of teacher (medium) and 85% vs 84% (low); per-game means: medium ahead on 4 of 10 games, low on 5 of 10 (no significance test) | [[green2019distillation#A1]], [[green2019distillation#A2]], [[green2019distillation#A3]], [[green2019distillation#A4]], [[green2019distillation#A5]], [[green2019distillation#A7]], [[green2019distillation#A8]] | read | - |
| [[tuyls2024scaling#C4]] | Behaviour cloning of one PPO expert per Atari game (and a NetHack bot): at each compute budget mean return against model size is concave-down with a clear maximum, and the best return, model size and data size improve with FLOPs as power laws | [[tuyls2024scaling#A1]], [[tuyls2024scaling#A2]], [[tuyls2024scaling#A3]], [[tuyls2024scaling#A4]], [[tuyls2024scaling#A5]], [[tuyls2024scaling#A6]], [[tuyls2024scaling#A8]] | read | - |

Rows 1-5: one teacher per game, teacher data only ([[rusu2016policy#A2]], [[green2019distillation#A4]]);
row 6 sizes by compute, not against the expert. A 7.5× smaller language student keeps over 96.8% of
its teacher's GLUE score ([[jiao2020tinybert#C1]]), helped by pre-training ([[turc2019well#C3]]).

### What to match

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[rusu2016policy#C1]] | With the teacher's architecture, on 4 games, KL (τ = 0.01) scored highest: percent of DQN for MSE / NLL / KL was Breakout 33.9 / 77.6 / 94.7, Freeway 99.4 / 101.4 / 103.5, Pong 94.4 / 94.9 / 100.9, Q*bert 122.2 / 147.6 / 155.0 | [[rusu2016policy#A1]], [[rusu2016policy#A2]], [[rusu2016policy#A3]], [[rusu2016policy#A4]], [[rusu2016policy#A5]] | read | - |
| [[guo2014deep#C7]] | The regression student (UCR) scores 2405 (12) / 143 (6.7) / 566 (10.2) / 19 (0.3) / 12755 (40.7) / 1024 (13.8) / 441 (8.1); the authors conclude classification of UCT's action was better than regression of its action values, at least in these experiments | [[guo2014deep#A1]], [[guo2014deep#A2]], [[guo2014deep#A3]], [[guo2014deep#A4]], [[guo2014deep#A5]], [[guo2014deep#A6]], [[guo2014deep#A7]] | read | - |
| [[sun2019realtime#C3]] | Forward-KL mean percent of teacher for Net1 / Net2 / Net3 (25.2 / 6.7 / 3.7%): Ms.Pacman 112.0 / 92.3 / 58.2, Q*bert 234.0 / 320.7 / 101.9, Beamrider 35.8 / 37.0 / 15.91, Pong 97.5 / 100.7 / 99.1, Space Invaders 95.1 / 100.5 / 95.4, Breakout 100.1 / 97.3 / 91.1, Enduro 116.4 / 105.1 / 120.3 | [[sun2019realtime#A1]], [[sun2019realtime#A2]], [[sun2019realtime#A3]], [[sun2019realtime#A4]], [[sun2019realtime#A5]], [[sun2019realtime#A6]], [[sun2019realtime#A7]] | read | - |
| [[sun2019realtime#C4]] | Reverse-KL mean percent of teacher for Net1 / Net2 / Net3: Ms.Pacman 112.9 / 111.5 / 99.2, Q*bert 306.7 / 229.3 / 233.7, Beamrider 108.6 / 83.6 / 59.1, Pong 113.3 / 114.4 / 100.5, Space Invaders 93.7 / 97.4 / 98.4, Breakout 106.9 / 101.3 / 107.7, Enduro 104.0 / 104.3 / 103.6 | [[sun2019realtime#A1]], [[sun2019realtime#A2]], [[sun2019realtime#A3]], [[sun2019realtime#A4]], [[sun2019realtime#A5]], [[sun2019realtime#A6]], [[sun2019realtime#A7]] | read | - |
| [[czarnecki2019distilling#C10]] | Minimising `H×(π\|\|πθ)` replicates the teacher, whereas minimising `H×(πθ\|\|π)` drives the student to a deterministic policy on the teacher's most probable action | [[czarnecki2019distilling#A1]], [[czarnecki2019distilling#A4]] | read | - |

### Whose states the student learns from

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[guo2014deep#C3]] | With 800 games of data each, labelling student-visited states (UCC-I) significantly outperforms teacher-only data (UCC) on Breakout, Enduro, Q*bert and Seaquest; the two are similar on B.Rider, Pong and S.Invaders | [[guo2014deep#A1]], [[guo2014deep#A2]], [[guo2014deep#A3]], [[guo2014deep#A4]], [[guo2014deep#A5]], [[guo2014deep#A6]], [[guo2014deep#A7]] | read | - |
| [[guo2014deep#C10]] | Preliminary, Enduro only: doubling to 1600 teacher-labelled games (batches of 200) raises UCC from 558 to 581 and UCC-I from 601 to 670 | [[guo2014deep#A1]], [[guo2014deep#A2]], [[guo2014deep#A3]], [[guo2014deep#A4]], [[guo2014deep#A5]], [[guo2014deep#A6]], [[guo2014deep#A7]] | read | - |
| [[czarnecki2019distilling#C5]] | Student-driven distillation learns returns fastest: on average about 3× fewer steps than teacher-driven, and about 10× fewer than uniform sampling, to recover full teacher performance | [[czarnecki2019distilling#A2]], [[czarnecki2019distilling#A4]], [[czarnecki2019distilling#A6]], [[czarnecki2019distilling#A7]] | read | - |
| [[parisotto2016actor#C5]] | Sampling trajectories from the AMN while it learns gave better results than sampling from the expert (stated without numbers) | [[parisotto2016actor#A1]], [[parisotto2016actor#A3]] | read | - |
| [[ross2011reduction#C11]] | Super Mario Bros. (planner expert with full game state; linear SVMs on image-grid features), difficulty 1: DAgger reached an average distance of 3030 (β_i = 0.5^(i-1)) and 2980 (β_i = I(i=1)) of roughly 4200-4300 per stage, above SMILe and every SEARN α tried; supervised training stagnated; β_i = 0.9^(i-1) converged significantly slower and was still improving after 20 iterations of 5000 points | [[ross2011reduction#A1]], [[ross2011reduction#A2]] | read | - |
| [[zhang2026balanced#C13]] | RGB students distilled from SGS teachers keep simulated success close to the teacher (Reaching resets): nut-and-bolt 90.04 to 89.05%, rod-in-hole 95.70 to 93.36%, gear mesh 96.09 to 96.42% | [[zhang2026balanced#A1]], [[zhang2026balanced#A4]], [[zhang2026balanced#A5]], [[zhang2026balanced#A6]], [[zhang2026balanced#A7]], [[zhang2026balanced#A11]], [[zhang2026balanced#A15]], [[zhang2026balanced#A16]], [[zhang2026balanced#A17]], [[zhang2026balanced#A21]] | read | - |
| [[rusu2016policy#C10]] | Distillation works for these RL policies without an iterative scheme and without the student controlling the distribution of its training data | [[rusu2016policy#A1]], [[rusu2016policy#A2]], [[rusu2016policy#A3]], [[rusu2016policy#A4]], [[rusu2016policy#A5]] | read | - |
| [[tuyls2024scaling#C7]] | Cloning the actions of one PPO expert per game (8 Atari games), the return laws hold up to expert performance: agents reached the expert return in all games except Space Invaders, where budgets were too small | [[tuyls2024scaling#A1]], [[tuyls2024scaling#A2]], [[tuyls2024scaling#A3]], [[tuyls2024scaling#A4]], [[tuyls2024scaling#A6]], [[tuyls2024scaling#A7]], [[tuyls2024scaling#A8]] | read | - |
| [[tuyls2024scaling#C17]] | For simple games like Atari the laws usually indicate that under 1B samples are needed, while a slow simulator or an expensive (e.g. human) expert can make data the bottleneck | [[tuyls2024scaling#A1]], [[tuyls2024scaling#A2]], [[tuyls2024scaling#A3]], [[tuyls2024scaling#A6]] | read | - |

Only [[guo2014deep#C3]] compares the two on Atari with deep students, adding data rounds too; more labelled
games helped them more ([[guo2014deep#C10]]). Teacher data alone worked with a 5%-random teacher
([[rusu2016policy#A5]]) and about 1B samples a game ([[tuyls2024scaling#A3]]), neither compared.

### How strong a multi-game teacher is, and multi-game students

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[lee2022multigame#C2]] | Among multi-game generalists DT is best (126%), ahead of multi-game BC 68%, online multi-game C51 DQN (Impala) 66% and offline CQL (Impala) 38%; single-game specialists remain stronger (online DQN 144%, offline BCQ 135%) | [[lee2022multigame#A1]], [[lee2022multigame#A2]], [[lee2022multigame#A3]], [[lee2022multigame#A4]], [[lee2022multigame#A5]], [[lee2022multigame#A6]], [[lee2022multigame#A7]], [[lee2022multigame#A8]], [[lee2022multigame#A9]], [[lee2022multigame#A10]], [[lee2022multigame#A11]], [[lee2022multigame#A13]], [[lee2022multigame#A14]] | read | - |
| [[reed2022generalist#C2]] | On ALE Atari Gato reaches at least average human score on 23 games and over twice human on 11; the single-task online RL agents that generated the data still outperform it, which the authors suggest capacity or offline RL rather than purely supervised training may overcome | [[reed2022generalist#A1]], [[reed2022generalist#A3]], [[reed2022generalist#A4]], [[reed2022generalist#A5]], [[reed2022generalist#A6]], [[reed2022generalist#A7]], [[reed2022generalist#A8]], [[reed2022generalist#A9]], [[reed2022generalist#A10]], [[reed2022generalist#A12]], [[reed2022generalist#A13]], [[reed2022generalist#A14]], [[reed2022generalist#A15]], [[reed2022generalist#A27]] | read | - |
| [[gallouedec2024jack#C6]] | On Atari 57, JAT's final agent reaches 14.1% of expert score, 37.6% of human performance and above human in 21 games; the paper's reported average normalized score is 31.1% vs Gato's 30.9% | [[gallouedec2024jack#A1]], [[gallouedec2024jack#A2]], [[gallouedec2024jack#A5]], [[gallouedec2024jack#A7]] | read | - |
| [[rusu2016policy#C7]] | One network distilled (KL) from 10 teachers, 4× a DQN (6,756,721 parameters), reaches 89.3% geometric mean; per game Beamrider 55.2, Breakout 71.1, Enduro 128.9, Freeway 102.9, Ms.Pacman 89.3, Pong 99.6, Q*bert 132.9, Seaquest 154.7, Space Invaders 31.8, Riverraid 106.4% | [[rusu2016policy#A1]], [[rusu2016policy#A2]], [[rusu2016policy#A3]], [[rusu2016policy#A4]], [[rusu2016policy#A5]], [[rusu2016policy#A6]] | read | - |
| [[parisotto2016actor#C2]] | AMN as percent of expert, mean reward / max reward (AMN averaged over 2 networks): Atlantis 288.2/108.0, Boxing 93.61/93.00, Breakout 127.0/97.98, Crazy Climber 59.33/63.22, Enduro 109.1/85.00, Pong 78.01/93.25, Seaquest 27.51/23.64, Space Invaders 68.44/63.94 | [[parisotto2016actor#A1]], [[parisotto2016actor#A2]], [[parisotto2016actor#A3]] | read | - |
| [[schmitt2018kickstarting#C3]] | The multi-task large (15-conv) student reaches its multi-task small (2-conv) teacher's final 30-task score (39.7, after 10B frames) in about 1B frames and ends at 56.9, 43.4% above the teacher | [[schmitt2018kickstarting#A1]], [[schmitt2018kickstarting#A2]], [[schmitt2018kickstarting#A3]], [[schmitt2018kickstarting#A4]], [[schmitt2018kickstarting#A6]], [[schmitt2018kickstarting#A7]] | read | - |
| [[schmitt2018kickstarting#C8]] | A large multi-task teacher gives the large student higher performance than a small one does | [[schmitt2018kickstarting#A1]], [[schmitt2018kickstarting#A2]], [[schmitt2018kickstarting#A3]], [[schmitt2018kickstarting#A4]], [[schmitt2018kickstarting#A6]], [[schmitt2018kickstarting#A7]] | read | - |
| [[tuyls2024scaling#C16]] | Expert quality changes the ceiling that the cloning scaling laws converge to, not whether they exist; the paper's p. 12 says they converge to the expert's mean return in all Atari games, though Space Invaders never reached it | [[tuyls2024scaling#A1]], [[tuyls2024scaling#A2]], [[tuyls2024scaling#A4]], [[tuyls2024scaling#A6]] | read | - |
| [[kumar2023diverse#C4]] | On near-optimal 40-game data (whole online DQN runs), one offline Q-learning network (80M) reaches 114.1% IQM and 98.9% median human-normalised, against 111.8% and 78.2% for DT (200M); one seed | [[kumar2023diverse#A1]], [[kumar2023diverse#A2]], [[kumar2023diverse#A3]], [[kumar2023diverse#A4]], [[kumar2023diverse#A5]] | read | - |
| [[kumar2023diverse#C2]] | On suboptimal 40-game data (the first 20% of each DQN run), behaviour cloning with the same 80M network, and DT, score far below the dataset's own trajectories, while offline Q-learning exceeds them | [[kumar2023diverse#A1]], [[kumar2023diverse#A2]], [[kumar2023diverse#A3]], [[kumar2023diverse#A4]], [[kumar2023diverse#A5]] | read | - |

Rows 1-3: generalists vs specialists; 4-5: per-game teachers into one network; 6-7: multi-task teacher into
a larger student ([[schmitt2018kickstarting#A7]]); 8: experts; 9-10: offline, no teacher.

### A slow teacher, and going past the teacher

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[guo2014deep#C6]] | The offline UCT teacher (5% random actions) scores 7233 / 406 / 788 / 21 / 18850 / 3257 / 2354, above every real-time agent's 5%-random mean on every game | [[guo2014deep#A1]], [[guo2014deep#A2]], [[guo2014deep#A5]], [[guo2014deep#A6]], [[guo2014deep#A7]] | read | - |
| [[guo2014deep#C11]] | The student inherits the teacher's blind spots: on Seaquest UCC often does not move to save divers, which the authors attribute to the payoff lying beyond UCT's planning depth, and they say UCC-I has the same defect | [[guo2014deep#A1]], [[guo2014deep#A4]], [[guo2014deep#A7]] | read | - |
| [[schmitt2018kickstarting#C11]] | Kickstarting from multiple large single-task teachers beats distillation loss alone (same architecture, no RL losses) by a margin that widens with training; the authors say own-reward learning is necessary to outperform the teacher | [[schmitt2018kickstarting#A1]], [[schmitt2018kickstarting#A2]], [[schmitt2018kickstarting#A3]], [[schmitt2018kickstarting#A4]], [[schmitt2018kickstarting#A5]], [[schmitt2018kickstarting#A6]] | read | - |
| [[schmitt2018kickstarting#C5]] | A constant λ of 1 or 2 does well early (40.0, 39.6 at 1B) but plateaus near the teacher (41.2, 40.8 at 10B; teacher 39.7) | [[schmitt2018kickstarting#A1]], [[schmitt2018kickstarting#A2]], [[schmitt2018kickstarting#A3]], [[schmitt2018kickstarting#A4]], [[schmitt2018kickstarting#A6]], [[schmitt2018kickstarting#A7]] | read | - |
| [[schmitt2018kickstarting#C6]] | Linear schedules to zero, score at 10B by (start weight, end frame): (1, 1B) 59.4, (1, 2B) 60.8, (1, 4B) 53.1, (2, 1B) 60.5, (2, 2B) 51.5, (2, 4B) 50.3; PBT 56.9, from scratch 51.9 | [[schmitt2018kickstarting#A1]], [[schmitt2018kickstarting#A2]], [[schmitt2018kickstarting#A3]], [[schmitt2018kickstarting#A4]], [[schmitt2018kickstarting#A6]], [[schmitt2018kickstarting#A7]] | read | - |
| [[schmitt2018kickstarting#C7]] | Decaying λ quickly matters; PBT works nearly as well as the best hand schedules without a sweep | [[schmitt2018kickstarting#A1]], [[schmitt2018kickstarting#A2]], [[schmitt2018kickstarting#A3]], [[schmitt2018kickstarting#A4]], [[schmitt2018kickstarting#A6]], [[schmitt2018kickstarting#A7]] | read | - |
| [[green2019distillation#C6]] | Distilling for 10 epochs and then training with PPO for 20×10⁶ steps (27% of the direct training budget) reaches 100% of the teacher's geometric mean for the medium student and 89% for the low one, above the distilled-only students' 94% and 85% | [[green2019distillation#A1]], [[green2019distillation#A2]], [[green2019distillation#A3]], [[green2019distillation#A4]], [[green2019distillation#A5]], [[green2019distillation#A6]], [[green2019distillation#A7]] | read | - |
| [[hester2018demonstrations#C10]] | From 3 to 12 human episodes per game, pure imitation is worse than the demonstrator in every game: its mean is below the best demonstration episode in all 42, at or above the worst in 7 | [[hester2018demonstrations#A1]], [[hester2018demonstrations#A2]], [[hester2018demonstrations#A3]], [[hester2018demonstrations#A5]], [[hester2018demonstrations#A7]] | read | - |
| [[hester2018demonstrations#C5]] | DQfD (demonstrations kept in replay while it learns from own reward) outperforms the worst demonstration episode in 29 of 42 games, and by the text the best in 14; Table 2's means support 13 | [[hester2018demonstrations#A1]], [[hester2018demonstrations#A2]], [[hester2018demonstrations#A3]], [[hester2018demonstrations#A4]], [[hester2018demonstrations#A5]], [[hester2018demonstrations#A6]], [[hester2018demonstrations#A7]], [[hester2018demonstrations#A8]] | read | - |
| [[czarnecki2019distilling#C3]] | Once environment rewards are added, on-policy distillation can oscillate and never converge, shown on a 7-state MDP where the student shares a parameter across states the teacher tells apart | [[czarnecki2019distilling#A1]], [[czarnecki2019distilling#A3]] | read | - |
| [[czarnecki2019distilling#C12]] | When the teacher's top action is flipped in 25% of states, methods that copy it fully saturate around 2-4 points, adding true rewards saturates around 6.5, and V-gating recovers the full teacher performance of about 7 | [[czarnecki2019distilling#A2]], [[czarnecki2019distilling#A4]], [[czarnecki2019distilling#A5]], [[czarnecki2019distilling#A6]], [[czarnecki2019distilling#A7]] | read | - |

### Speed

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[guo2014deep#C8]] | The CNN takes about 1e-4 s to select an action, while UCT takes seconds on the same computer (hardware not described) | [[guo2014deep#A5]], [[guo2014deep#A7]] | read | - |
| [[vasu2023mobileone#C1]] | Spearman correlation with latency (p-value). iPhone 12: FLOPs 0.47 (0.03), parameters 0.30 (0.18). Desktop CPU: FLOPs 0.06 (0.80), parameters 0.07 (0.77). Moderate for FLOPs and weak for parameters on the phone, lower still on CPU | [[vasu2023mobileone#A1]], [[vasu2023mobileone#A2]], [[vasu2023mobileone#A4]], [[vasu2023mobileone#A8]] | read | - |

### Compatibility: a small per-game student at real-time speed

Conjecture: a per-game student an order of magnitude smaller than its teacher, trained on states
it visits, keeps most of the teacher's score ([[rusu2016policy#C4]], [[guo2014deep#C3]]) and acts
in real time ([[guo2014deep#C8]]); one row conflicts: no claim tested that size with those states.

Assume:
- S1: the teacher is one multi-game generalist that plays from pixels, not a network or planner made for the student's game
- S2: the student acts on every frame at 60 Hz
- S3: the emulator can pause, so the slow teacher labels the states the student visits

| Claim | Assumptions |
|---|---|
| [[rusu2016policy#C4]] | [[rusu2016policy#A1]], [[rusu2016policy#A2]], [[rusu2016policy#A3]], [[rusu2016policy#A4]], [[rusu2016policy#A5]] |
| [[guo2014deep#C3]] | [[guo2014deep#A1]], [[guo2014deep#A2]], [[guo2014deep#A3]], [[guo2014deep#A4]], [[guo2014deep#A5]], [[guo2014deep#A6]], [[guo2014deep#A7]] |
| [[guo2014deep#C8]] | [[guo2014deep#A5]], [[guo2014deep#A7]] |

Union: S1, S2, S3, [[rusu2016policy#A1]], [[rusu2016policy#A2]], [[rusu2016policy#A3]], [[rusu2016policy#A4]], [[rusu2016policy#A5]], [[guo2014deep#A1]], [[guo2014deep#A2]], [[guo2014deep#A3]], [[guo2014deep#A4]], [[guo2014deep#A5]], [[guo2014deep#A6]], [[guo2014deep#A7]]

| Pair | Status | Gap | What would close it |
|---|---|---|---|
| [[rusu2016policy#A2]] / S1 | unverified | A2 has a teacher trained for each game; ours is one teacher for all | paper: a per-game student distilled from a multi-game teacher, scored against that teacher on its game |
| [[rusu2016policy#A1]] / S1 | unverified | A1's teacher gives a value for every action; a generalist may give only an action distribution, from which green's students kept less ([[green2019distillation#C4]]), though cloning a PPO expert's actions alone reached its return with ample data ([[tuyls2024scaling#C7]]) | paper: small per-game students distilled from a generalist's action distributions |
| [[rusu2016policy#A3]] / S1 | unverified | A3 gives the student the teacher's observations; a generalist may see more context than a small student can; in NetHack cloning, information parity with the expert appears necessary ([[tuyls2024scaling#C15]]) | paper: game-scale distillation where the student sees less context than its teacher |
| [[rusu2016policy#A3]] / S3 | conflicts | C4's size result was measured on teacher-only trajectories; the combined recipe labels the states the student visits | paper: a 10× or more smaller per-game student trained on student-visited states at Atari scale |
| [[rusu2016policy#A5]] / [[guo2014deep#A1]] | unverified | A5 relies on the teacher's random actions to cover the student's states; with guo's planner teacher that did not suffice on 4 of 7 games | paper: teacher-generated against student-visited states for deep students at Atari scale |
| [[guo2014deep#A1]] / S1 | unverified | guo's teacher reads the emulator's state; ours plays from pixels, so its errors and blind spots differ | paper: student-state labelling from a pixel teacher at Atari scale, with numbers |
| [[guo2014deep#A7]] / S1 | unverified | A7 needs a teacher clearly above the baseline on each game; generalists trail specialists, unevenly by game | paper: per-game scores of a generalist against specialists on the games we target |
| [[guo2014deep#A5]] / S2 | unverified | A5 uses frame skip 4, so the student decides once every 4 frames, and the claim's hardware is not described | experiment: no per-frame latency of a distilled student on our hardware is known |

## Conflicts

- [[rusu2016policy#C10]] finds teacher data enough, while [[guo2014deep#C3]], [[parisotto2016actor#C5]],
  [[czarnecki2019distilling#C5]] and [[ross2011reduction#C11]] find student-visited states better. Setting
  may explain it, untested: rusu's teachers act 5% at random ([[rusu2016policy#A5]]); guo's and ross's
  teachers are emulator-reading planners ([[guo2014deep#A1]]), ross's students linear; parisotto gives no
  numbers; czarnecki's are tabular ([[czarnecki2019distilling#A2]]).
- [[rusu2016policy#C3]] and [[rusu2016policy#C4]] have pure-distillation students above their teachers'
  mean, while [[schmitt2018kickstarting#C11]] holds own reward needed to outperform
  ([[schmitt2018kickstarting#C5]]) and [[guo2014deep#C6]] has the teacher above every student. Setting may
  explain it: distilled DQN copies are more stable ([[rusu2016policy#C9]]); schmitt's are multi-task DMLab
  agents ([[schmitt2018kickstarting#A6]]); guo's teacher a full-state planner.
- [[rusu2016policy#C3]] and [[rusu2016policy#C4]] keep 108.3% and 101.7% at 25% and 7%,
  [[green2019distillation#C4]] 94% and 85% at 25% and about 6%, though those students score 160% and 144%
  of rusu's teachers (protocols differ); a stronger teacher (169%, [[green2019distillation#C1]]) or
  sharpened value targets ([[rusu2016policy#C1]]) against unsharpened probabilities
  ([[green2019distillation#C9]]) may explain it, untested.
- [[hester2018demonstrations#C10]] has imitation below its demonstrator in every game,
  [[tuyls2024scaling#C7]] cloning reach its expert in 7 of 8. Setting may explain it: 3-12 human episodes
  ([[hester2018demonstrations#A3]]) against about 1B PPO samples ([[tuyls2024scaling#A3]]), best episode
  against mean return; humans may see what the agent can't ([[hester2018demonstrations#C15]]); more human
  data beat it on 12 of 13, cause not isolated ([[zhang2020atarihead#C7]]).

## Gaps

- paper: a per-game student distilled from a multi-game generalist teacher, scored against that teacher on its game; none of this page's seven queries returns one.
- paper: teacher-generated against student-visited states for deep students at Atari scale, with the number of data rounds held equal.
- paper: rolling a guide policy in against a KL or kickstarting pull towards the same teacher, with the same learner and reward; [[uchendu2023jump]] puts distillation out of scope (App. A.1, p. 12) and no other note compares them.
- paper: per-game scores of a pixel-based multi-game generalist next to its specialists, to know how strong the teacher is on each game we would distil.
- paper: the size of a cloned or distilled student that reaches its expert, relative to the expert's size; the scaling claims size students by compute budget only.
- paper: whether a student pre-trained before distillation also gains in RL; the claim found is on language tasks.
- experiment: the latency of a distilled student acting on every frame at 60 Hz on our hardware; the size claims report parameter counts, not time.

## What it means for us

For our per-game 60 Hz student distilled from a generalist teacher: a student an order of magnitude
smaller kept a value teacher's mean score but 85% of a policy teacher's (89% with own reward), and
cloning a policy expert on ample data reached it on 7 of 8 games at unstated relative size. A generalist
teacher trails specialists, passes on its blind spots and caps what cloning reaches, so its per-game
score is the student's bar; an expensive teacher can make labelled data a limit as well as student size.

<!-- kb:written-against
czarnecki2019distilling status=read tldr=309907cf related=3ae00285 limitations=84d9073c experiments=d789759b C1=0f46a215 C2=5e54a10b C3=5570f1cb C4=c5418b87 C5=bcaa8433 C6=110ec42e C7=6d79306e C8=ffad415f C9=90526033 C10=08a633c3 C11=327fb600 C12=3ae156d6 C13=b12f4ec4 C14=5f1d64ec C15=8f64fa55 C16=92815fd2 A1=dc06930d A2=50e401fc A3=ac97c79c A4=fd92c62d A5=8744d908 A6=ec0e40e3 A7=42619c53
gallouedec2024jack status=read tldr=590e9283 related=086a45bc limitations=b1c30e65 experiments=46195024 C1=40511297 C2=09b64a8f C3=6c3ada03 C4=a48ad432 C5=fac64ef2 C6=fa5096f1 C7=13e0f560 C8=1aaea09d C9=d08fb4dd C10=55fbab43 C11=e702f0a5 C12=bc951cce C13=0decfb89 C14=73cfa82a A1=59fd4efe A2=568e2ac5 A3=5296485a A4=552a4943 A5=04ba3f3c A6=7bea821f A7=3dbddd01 A8=820f5061 A9=c5506517
green2019distillation status=read tldr=8073bb68 related=952eb554 limitations=4593e039 experiments=d789759b C1=dbcdf9ef C2=9b061c86 C3=328321ab C4=2d5a548b C5=653f84bd C6=6fe37bbe C7=4c31a25a C8=1cd1c0a9 C9=e48b53c2 C10=e9f3cca6 A1=b09de38d A2=183f96f5 A3=61b12d59 A4=a42c1d98 A5=016f0324 A6=aa9f62a7 A7=db0b5e78 A8=59385124
guo2014deep status=read tldr=92353d30 related=adaf1615 limitations=a9a63cbb experiments=d789759b C1=8648892d C2=5b4d893c C3=d4131ea7 C4=560d1fb9 C5=6e172c4a C6=afe31033 C7=ed5833a6 C8=5ea5e9a4 C9=0d436446 C10=2fe98422 C11=b474fcbb A1=af1538c6 A2=000ef60a A3=47dd5166 A4=37d5bef3 A5=7e6fccef A6=2ddfd82f A7=4ebacd85
hester2018demonstrations status=read tldr=30803de7 related=7a83d4c4 limitations=0e097bd8 experiments=d789759b C1=61e03a0a C2=996fbe70 C3=2fe3078b C4=a6ad03a8 C5=8c8b1f3a C6=7fe75b7e C7=d5f3a4e1 C8=8baaf4a4 C9=18c3ebdd C10=beff6655 C11=c71fecc9 C12=0898d467 C13=0c1320e9 C14=0f737d60 C15=307df99d A1=6e92dc79 A2=497f7235 A3=2edd5dbb A4=1696af6a A5=c65c6320 A6=6c2d95ed A7=4af506b0 A8=e6d39572
jiao2020tinybert status=read tldr=41f12b23 related=09e4c8c8 limitations=5192f7e6 experiments=d789759b C1=f3f76048 C2=a3528c59 C3=3e10fa0c C4=68b64fff C5=e89e77a4 C6=d2aca6d8 C7=04ece98a C8=d5fb141d C9=0d1d6023 C10=05d64a7f C11=68c9f987 C12=58161d57 C13=14a8cbb1 C14=6ae9a677 C15=6caf20f4 C16=92f79230 C17=2981bfc6 C18=f8d28f14 A1=d31c17ca A2=dbdf739b A3=9953f77e A4=8f695f35 A5=c260f9a8
kumar2023diverse status=read tldr=9338614e related=60af74cf limitations=8a1485f2 experiments=d789759b C1=f648817a C2=d4f01d05 C3=029cfeb9 C4=51e3b14f C5=4d3caad6 C6=3b78e18e C7=1cd7232e C8=193644c2 C9=11a8183a C10=59a73a12 C11=3a3048fd C12=60814270 C13=fcdc3ca8 C14=94d51ee5 C15=0b3278a5 C16=ee2085a0 C17=3777f35c A1=52f738f5 A2=eda4f623 A3=c2705674 A4=b11b2540 A5=43b3bc71 A6=6576714e A7=b37bb743
lee2022multigame status=read tldr=92d613cf related=7a4df4ee limitations=c277abe3 experiments=d789759b C1=54a7bd99 C2=0fc62ac9 C3=77578f28 C4=0cd0ad6c C5=788cafb1 C6=653b49f7 C7=7c07371b C8=98d8d602 C9=3698ca2e C10=5ca83973 C11=7a768872 C12=2ae72c16 C13=c222cf00 C14=c92973c8 C15=0c208fe2 C16=4fd9a608 C17=92d80798 C18=d11e7482 C19=067d7661 C20=05172b75 C21=1f182577 C22=e8f61fc0 C23=d444066e A1=3ec6033d A2=dcecab2d A3=aaaa1f51 A4=62243a99 A5=d068cf12 A6=dde96dc3 A7=3d69eae2 A8=f69a2baa A9=97559a2b A10=f2075d48 A11=c6e3fa9b A12=10339e86 A13=591accdf A14=91db8b8d A15=b5a27f16 A16=679399fb A17=8cd585ca
parisotto2016actor status=read tldr=8407b24a related=cf618c9b limitations=c0906a12 experiments=d789759b C1=96aa600b C2=194441fc C3=f3eb3753 C4=3cf3af61 C5=2fb5ac2e C6=160b57b5 C7=975aeac2 C8=284de76e C9=53415fb7 C10=c1eb889c C11=02fe0db8 C12=5fdf90f5 C13=311fc861 C14=f492d573 A1=8a0f542c A2=e91b7d6d A3=14cacf26 A4=0c1e2ea0 A5=f8411f55 A6=10e3337d A7=aff1945d A8=b646a0b3
reed2022generalist status=read tldr=c0d18e05 related=6d5789c2 limitations=424a23b4 experiments=d789759b C1=97049e3f C2=859f65a6 C3=b95f9699 C4=cece7143 C5=34cd7e5e C6=2927a2b8 C7=3e9f1a4e C8=c1205baf C9=87d86315 C10=5f1e99e5 C11=4390b9ce C12=c083c23b C13=79e8feec C14=27edbd0d C15=e33cf047 C16=9d57a6eb C17=8df2537d C18=121bfba9 C19=77cd2e16 C20=c596c60c C21=11ac8992 C22=2f2795e5 C23=3e5b81f5 C24=3ff32693 A1=ea2021d9 A2=dd938d4b A3=43c6c3da A4=92ec8940 A5=466ae520 A6=6f5d60c2 A7=907e1eaa A8=8198e4d4 A9=b7a58e7c A10=55ec1684 A11=85f16239 A12=cf0ff99a A13=6295c9e9 A14=956c65f1 A15=4f5d1e33 A16=e806c8b6 A17=ff22b534 A18=84a3113c A19=45c4343b A20=e7514b9a A21=bf3d6abc A22=17cdde39 A23=a25295cb A24=74f87b80 A25=f316a824 A26=21ab9e08 A27=f843591c A28=d3c8e545 A29=2d508eb4 A30=c2d701e6
ross2011reduction status=read tldr=3bb854c7 related=d789759b limitations=d0c0b0f4 experiments=d789759b C1=c2e65d4a C2=2a538493 C3=469613f4 C4=dd2301cf C5=b35a9752 C6=753cf328 C7=3c5c1cd3 C8=12f4dc4e C9=81fb7149 C10=6f29bee3 C11=6c2965b1 C12=fca40a00 C13=a8000e4b C14=c12f1f90 A1=67b8cc58 A2=ab13d5b7 A3=01b4e3eb A4=1936b52a A5=f6123dcb A6=b43ec050 A7=9bebb7eb A8=b8de426f A9=6b572a13 A10=840682da
rusu2016policy status=read tldr=efc677d3 related=c633c2db limitations=d201294a experiments=d789759b C1=dec9367f C2=e192e146 C3=7df7378e C4=34a2a319 C5=9fa157dc C6=00276092 C7=c8912062 C8=0f01bdfd C9=bc2b417e C10=415cea27 C11=edff7224 A1=ad348f81 A2=7171d9da A3=4ea7a13f A4=26bbdc11 A5=0718709e A6=c97b2287
schmitt2018kickstarting status=read tldr=1569ad2c related=728e8fa7 limitations=cec7849a experiments=d789759b C1=badc5633 C2=36d49710 C3=8e460f88 C4=3f712069 C5=18e148c3 C6=0529337e C7=806499a2 C8=b3eee604 C9=888e42ea C10=21dbcd2e C11=3172de5f C12=e07e2620 C13=a14922e4 C14=9012551c C15=01deaff2 A1=7fe06a6a A2=a5bb1b95 A3=e138ace7 A4=4aa9f3c6 A5=d8ecc835 A6=4079d486 A7=af8e5080
sun2019realtime status=read tldr=6ba450c0 related=d5572072 limitations=689967a1 experiments=d789759b C1=5a482660 C2=8f72c293 C3=321dbdd8 C4=d5e8e972 C5=6704b57e C6=4deaf45c C7=e1aa08a4 C8=6f858d52 C9=648c7bb6 A1=55614c37 A2=9d774b15 A3=15bb11cc A4=46782d1c A5=5e810644 A6=6521c655 A7=17ff07c0
turc2019well status=read tldr=ae3509c9 related=15d13002 limitations=9139675b experiments=d789759b C1=f1988825 C2=650de32e C3=6da5ddb1 C4=1bce389d C5=9670a2a8 C6=e3a50d8f C7=26ff6fdf C8=005ae35e C9=c28d1b34 C10=4bd9efa7 C11=1da45c9c C12=1761cfad C13=07b489c1 A1=9540b318 A2=80dd50d3 A3=5b388b2e A4=37766795 A5=b47b416f A6=ab45442d
tuyls2024scaling status=read tldr=87f82421 related=03659842 limitations=2df3d192 experiments=d789759b C1=2f39da09 C2=76e71456 C3=a39ca27f C4=b3b8e917 C5=85928f6e C6=620963c2 C7=463e683e C8=1102d66f C9=c37d6328 C10=576bb21c C11=3bd4ebfd C12=fe0af4f5 C13=f2fff795 C14=a8349ad6 C15=f2805b64 C16=3b3d6d37 C17=81fe33f5 A1=629cb4f0 A2=b5d36412 A3=eb52f07d A4=0d12683d A5=6bbedf32 A6=e2746a6c A7=2ea216bc A8=2b1b30aa
uchendu2023jump status=read tldr=ef1df210 related=945956c9 limitations=ce61101d experiments=d789759b C1=d3d9998f C2=0c8818d2 C3=a169fd0c C4=c4dbc55e C5=a71811bb C6=38f2508c C7=9964d2bb C8=8917c9b6 C9=8807725e C10=c66652cd A1=d511a471 A2=99e22d8c A3=641da726 A4=f2d6c334 A5=de72cb33 A6=5684e5fb A7=362faf29
vasu2023mobileone status=read tldr=5969cbdf related=01a3fa33 limitations=a43cf271 experiments=d789759b C1=8d13a814 C2=4bc5f6b2 C3=afb56d12 C4=04a2915f C5=c3b59120 C6=f6040eba C7=119ccb4b C8=0b5e26b3 C9=a80a80dd C10=5782910d C11=65b9d02a C12=cbf78e9a C13=b0a382be C14=1a9eabb7 C15=03a3e64b C16=9eb90c0b C17=408ef666 C18=be5cf26e C19=12c65368 C20=a2677574 C21=2c5b132a C22=20730acc C23=6927e722 C24=3a1b8a90 C25=2453aefb C26=06ff12c6 C27=f67d0c4d C28=8bc9db89 C29=aa557d4a A1=b6aed923 A2=2f99325b A3=86104479 A4=12aea3a3 A5=d2b39542 A6=06eb16f6 A7=0cfd5f9d A8=0a79190b A9=c9111f93 A10=2d739152
zhang2020atarihead status=read tldr=43c2e7f2 related=0508608b limitations=c8490632 experiments=d789759b C1=a1c827d5 C2=3bca05ec C3=8a17a538 C4=0d7a3df5 C5=e7f06fae C6=2a3a0fd0 C7=f0f55224 C8=a7461754 C9=863c3063 C10=36f03e2f C11=03946b4e C12=5e4824b4 C13=64b8715f C14=1d3bc417 A1=d57a628e A2=813be5d5 A3=c2dabc79 A4=97fac86b A5=003401ea A6=d64c3dd6 A7=cdb9ccbc
zhang2026balanced status=read tldr=579bfb26 related=ba9a1716 limitations=241fe004 experiments=d789759b C1=5e99b8df C2=ac2dbd15 C3=ac51e79f C4=04521cc7 C5=0c3dd5f4 C6=0834ed54 C7=a009baeb C8=2db235d6 C9=0dc2b025 C10=d228c1a6 C11=a8a53b8a C12=190be7c7 C13=b7485f1c C14=3b48b1e5 C15=ff1998f3 C16=90d715ae C17=d07f7ce2 C18=a3fd0ac4 A1=43f30b19 A2=3e48dd71 A3=a30de6d9 A4=185e39e1 A5=d9dd7b6e A6=e05f690b A7=ff1b8a25 A8=421763c9 A9=24dc2b65 A10=e3e8933b A11=1ae34cb8 A12=93ad51f3 A13=40962918 A14=fa4dc11e A15=6d660a04 A16=de5206ff A17=f81f51b0 A18=134041cb A19=f75f260a A20=ac68323b A21=70e00c70
query "distilled student matches teacher score smaller network": czarnecki2019distilling green2019distillation jiao2020tinybert rusu2016policy schmitt2018kickstarting sun2019realtime sun2020mobilebert turc2019well wang2020minilm zagoruyko2017paying zhang2026balanced
query "student network selects action seconds planner teacher real-time": czarnecki2019distilling green2019distillation guo2014deep rusu2016policy schmitt2018kickstarting sun2019realtime turc2019well wang2020minilm zagoruyko2017paying zhao2026causal
query "policy distillation student teacher": czarnecki2019distilling green2019distillation hinton2014distilling jiao2020tinybert romero2015fitnets rusu2016policy schmitt2018kickstarting sun2019realtime turc2019well wang2020minilm zhao2026causal
query "generalist agent multi-game atari human-normalized": badia2020agent57 delfosse2024ocatari espeholt2018impala gallouedec2024jack hafner2022director hessel2019popart hester2018demonstrations kumar2023diverse lee2022multigame reed2022generalist schrittwieser2020mastering tuyls2024scaling ye2021mastering zhang2020atarihead
query "dagger student visited states expert labels": guo2014deep romero2015fitnets ross2011reduction schmitt2018kickstarting shridhar2021alfworld sun2019realtime yao2022webshop zhang2026balanced
query "student outperforms teacher own reward": caron2021emerging czarnecki2019distilling green2019distillation guo2014deep jiao2020tinybert romero2015fitnets rusu2016policy schmitt2018kickstarting sun2019realtime turc2019well wang2020minilm zagoruyko2017paying zhang2026balanced
query "guide policy roll-in learner exceeds guide": agarwal2020optimistic burda2019exploration grigsby2024amago hessel2019popart kumar2020conservative mnih2016asynchronous ross2011reduction samsami2024mastering uchendu2023jump vanhasselt2016double
-->
