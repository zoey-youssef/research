---
id: policy-distillation-per-game-student
title: How much of a larger or multi-game teacher's score does a small distilled student keep, and what does the recipe need?
areas: [game-agents, rl-algorithms, distillation-compression]
queries: [distilled student matches teacher score smaller network, student network selects action seconds planner teacher real-time, policy distillation student teacher, generalist agent multi-game atari human-normalized, dagger student visited states expert labels, student outperforms teacher own reward]
updated: 2026-12-07
---

# How much of a larger or multi-game teacher's score does a small distilled student keep, and what does the recipe need?

## Question

When a network imitates a larger, slower or multi-game teacher, how much of the teacher's
score does it keep on one game, how small can it be, and which choices (loss, whose states, an
added reward) decide that? Our setting: one student per game, acting on every frame at 60 Hz,
taught by a multi-game generalist; the measure is its score on its game against the teacher's.

## Short answer

- **Size.** On Atari, per-game students 4 and 15 times smaller than their DQN teachers match
  or exceed them in geometric mean over 10 games ([[rusu2016policy#C3]],
  [[rusu2016policy#C4]]); at 27 times smaller it falls to 83.9% ([[rusu2016policy#C5]]).
  Space Invaders keeps only 78.6%, 49.4% and 20.9% (same claims). From a PPO teacher's action
  probabilities, students of 25% and about 6% kept 94% and 85% ([[green2019distillation#C4]]).
- **Loss.** Matching a sharpened teacher distribution by KL beat MSE and NLL
  ([[rusu2016policy#C1]]), and classifying a planner's action beat regressing its action values
  ([[guo2014deep#C7]]). Reverse KL beat forward KL in 15 of 21 game-size pairs
  ([[sun2019realtime#C3]], [[sun2019realtime#C4]]), in single runs without seeds, with a teacher
  still training and a student also learning from reward ([[sun2019realtime#A2]],
  [[sun2019realtime#A3]]).
- **States.** Labelling states the student visits beat teacher-only data on 4 of 7 Atari
  games, similar on 3 ([[guo2014deep#C3]]), and recovered the teacher about 3 times faster in
  tabular grid worlds ([[czarnecki2019distilling#C5]]); one Atari study did without it
  ([[rusu2016policy#C10]]).
- **Beyond the teacher.** On DMLab, from same-size single-task teachers, the authors find own
  reward needed to outperform them ([[schmitt2018kickstarting#C11]]); their larger student passed
  a small teacher (39.7) untaught, at 51.9 ([[schmitt2018kickstarting#C1]]). A constant
  distillation weight held it near the teacher ([[schmitt2018kickstarting#C5]]); one decayed
  towards zero reached 60.8 ([[schmitt2018kickstarting#C6]], [[schmitt2018kickstarting#C7]]). On
  Atari, 10 epochs of distillation then own-reward PPO reached 100% and 89%, against 94% and 85%
  for distillation alone with up to 400 epochs ([[green2019distillation#C6]],
  [[green2019distillation#A8]]). Reward can stop on-policy distillation converging
  ([[czarnecki2019distilling#C3]]); a student keeps its teacher's blind spots ([[guo2014deep#C11]]).
- **The teacher.** Multi-game generalists score below single-game specialists on Atari
  ([[lee2022multigame#C2]], [[reed2022generalist#C2]]), one by a wide margin
  ([[gallouedec2024jack#C6]]). The one multi-task teacher distilled here, on DMLab, was passed
  by a larger multi-task student ([[schmitt2018kickstarting#C3]]).
- **Speed.** A CNN student acts in about 1e-4 s, its planning teacher in seconds, on undescribed
  hardware ([[guo2014deep#C8]]); parameter counts predict latency weakly ([[vasu2023mobileone#C1]]).
- **For our setting this is a conjecture.** No claim found here has a generalist teacher and
  a smaller per-game student, nor a 60 Hz student, nor size and student-visited states tested
  together; the compatibility block lists the conflict and what is unverified.

## Evidence

### How small the student can be

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[rusu2016policy#C3]] | A student with 427,874 parameters (25% of DQN's 1,693,362; about 4×) reaches 108.3% geometric mean over 10 games; per game 78.6% (Space Invaders) to 142.7% (Seaquest), 8 of 10 at or above the teacher | [[rusu2016policy#A1]], [[rusu2016policy#A2]], [[rusu2016policy#A3]], [[rusu2016policy#A4]], [[rusu2016policy#A5]] | read | - |
| [[rusu2016policy#C4]] | A student with 113,346 parameters (7%; about 15×) reaches 101.7% geometric mean; per game 49.4% (Space Invaders) to 163.5% (Seaquest), 6 of 10 at or above the teacher | [[rusu2016policy#A1]], [[rusu2016policy#A2]], [[rusu2016policy#A3]], [[rusu2016policy#A4]], [[rusu2016policy#A5]] | read | - |
| [[rusu2016policy#C5]] | A student with 61,954 parameters (4%; about 27×) reaches 83.9% geometric mean; per game 20.9% (Space Invaders) to 137.4% (Seaquest), 4 of 10 at or above the teacher | [[rusu2016policy#A1]], [[rusu2016policy#A2]], [[rusu2016policy#A3]], [[rusu2016policy#A4]], [[rusu2016policy#A5]] | read | - |
| [[green2019distillation#C4]] | Distilled students reach 94% (medium, 25% body parameters) and 85% (low, about 6%) of the PPO teacher's geometric mean over 10 games; per game, medium / low vs teacher: Beamrider 6284 / 5489 vs 7500, Breakout 248 / 201 vs 277, Space Invaders 1432 / 1382 vs 1653, Q*bert 28554 / 23019 vs 28367 (6 more games in the note) | [[green2019distillation#A1]], [[green2019distillation#A2]], [[green2019distillation#A3]], [[green2019distillation#A4]], [[green2019distillation#A5]], [[green2019distillation#A7]], [[green2019distillation#A8]] | read | - |
| [[green2019distillation#C5]] | The paper states that distilled students significantly exceed or meet equal-capacity agents trained directly in the environment; geometric means are 94% vs 88% of teacher (medium) and 85% vs 84% (low); per-game means: medium ahead on 4 of 10 games, low on 5 of 10 (no significance test) | [[green2019distillation#A1]], [[green2019distillation#A2]], [[green2019distillation#A3]], [[green2019distillation#A4]], [[green2019distillation#A5]], [[green2019distillation#A7]], [[green2019distillation#A8]] | read | - |

All five rows use one teacher per game, its input and teacher data only ([[rusu2016policy#A2]],
[[rusu2016policy#A3]], [[green2019distillation#A4]], [[green2019distillation#A5]]); green's teacher
gives unsharpened action probabilities ([[green2019distillation#C9]], untested), its students
(medium, low) at or above it on 4 and 0 of 10 games. Small agents trained directly reach 88% and
84% of it; the distilled ones lead them on only 4 and 5 of 10 games ([[green2019distillation#C5]]).
With reverse KL and own reward, sun's 3.7% students reach 99% or more of a still-training teacher
on 5 of 7 games ([[sun2019realtime#C4]]). Outside RL, a 7.5× smaller language student keeps over
96.8% of its teacher's GLUE score ([[jiao2020tinybert#C1]]); pre-training it first helps a lot
([[turc2019well#C3]]).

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

Four comparisons favour states the student visits; only [[guo2014deep#C3]] is on Atari with
deep students, and its student-state runs also add data rounds; on Enduro, doubling the
labelled games helped student-state labelling more ([[guo2014deep#C10]]). Pure teacher data
worked in [[rusu2016policy#C10]], whose teacher acts 5% at random ([[rusu2016policy#A5]]).
[[zhang2026balanced#C13]] distils by online DAgger into a camera student from a point-cloud
teacher ([[zhang2026balanced#A16]]), which stayed close to the teacher's success.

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

Rows 1-3 are generalists against their own specialists; 4-5 distil several per-game teachers
into one network; 6-7 one multi-task teacher into a larger student ([[schmitt2018kickstarting#A7]]).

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
| [[rusu2016policy#A1]] / S1 | unverified | A1's teacher gives a value for every action; a generalist may give only an action distribution, from which green's students kept less ([[green2019distillation#C4]]) | paper: small per-game students distilled from a generalist's action distributions |
| [[rusu2016policy#A3]] / S1 | unverified | A3 gives the student the teacher's observations; a generalist may see more context than a small student can | paper: game-scale distillation where the student sees less context than its teacher |
| [[rusu2016policy#A3]] / S3 | conflicts | C4's size result was measured on teacher-only trajectories; the combined recipe labels the states the student visits | paper: a 10× or more smaller per-game student trained on student-visited states at Atari scale |
| [[rusu2016policy#A5]] / [[guo2014deep#A1]] | unverified | A5 relies on the teacher's random actions to cover the student's states; with guo's planner teacher that did not suffice on 4 of 7 games | paper: teacher-generated against student-visited states for deep students at Atari scale |
| [[guo2014deep#A1]] / S1 | unverified | guo's teacher reads the emulator's state; ours plays from pixels, so its errors and blind spots differ | paper: student-state labelling from a pixel teacher at Atari scale, with numbers |
| [[guo2014deep#A7]] / S1 | unverified | A7 needs a teacher clearly above the baseline on each game; generalists trail specialists, unevenly by game | paper: per-game scores of a generalist against specialists on the games we target |
| [[guo2014deep#A5]] / S2 | unverified | A5 uses frame skip 4, so the student decides once every 4 frames, and the claim's hardware is not described | experiment: no per-frame latency of a distilled student on our hardware is known |

## Conflicts

- [[rusu2016policy#C10]] finds teacher-generated data enough, while [[guo2014deep#C3]],
  [[parisotto2016actor#C5]], [[czarnecki2019distilling#C5]] and [[ross2011reduction#C11]]
  find states the student visits better. Setting may explain it, unsettled: rusu's teachers
  act 5% at random ([[rusu2016policy#A5]]), with no comparison run; guo's and ross's teachers
  are planners reading the emulator's state ([[guo2014deep#A1]]), ross's students linear;
  parisotto gives no numbers; czarnecki's policies are tabular ([[czarnecki2019distilling#A2]]).
- [[rusu2016policy#C3]] and [[rusu2016policy#C4]] have pure-distillation students above their
  teachers' mean with no reward, while [[schmitt2018kickstarting#C11]] holds own reward needed
  to outperform ([[schmitt2018kickstarting#C5]]: not with a constant weight), and
  [[guo2014deep#C6]] has the teacher above every student on every game. Setting may explain it:
  distilled DQN copies train more stably than DQNs ([[rusu2016policy#C9]]); schmitt's students
  are multi-task DMLab agents ([[schmitt2018kickstarting#A6]]); guo's is a full-state planner.
- [[rusu2016policy#C3]] and [[rusu2016policy#C4]] keep 108.3% and 101.7% at 25% and 7% of the
  teacher, [[green2019distillation#C4]] 94% and 85% at 25% and about 6%, though those students
  score 160% and 144% of rusu's teachers (same claim; the note warns protocols differ). A stronger
  teacher may explain it (PPO trained directly scores 169%, [[green2019distillation#C1]]), or
  sharpened value targets (τ = 0.01, [[rusu2016policy#C1]]) against an unsharpened policy
  ([[green2019distillation#C9]]); no study tests either.

## Gaps

- paper: a per-game student distilled from a multi-game generalist teacher, scored against that teacher on its game; none of this page's six queries returns one.
- paper: teacher-generated against student-visited states for deep students at Atari scale, with the number of data rounds held equal.
- paper: per-game scores of a pixel-based multi-game generalist next to its specialists, to know how strong the teacher is on each game we would distil.
- paper: whether a student pre-trained before distillation also gains in RL; the claim found is on language tasks.
- experiment: the latency of a distilled student acting on every frame at 60 Hz on our hardware; the size claims report parameter counts, not time.

## What it means for us

Our direction is a per-game 60 Hz student distilled from a generalist teacher. A student an
order of magnitude smaller kept a value-based teacher's mean score but 85% of a policy
teacher's, nearer to what a generalist may give; distillation then own reward reached 89%;
labels on its own states helped elsewhere, untested at that size, and reward can unsettle
training. On a generalist teacher the claims say little: it trails specialists and passes on its
blind spots, so its score on each game is the student's bar, and whether that suffices is open.

<!-- kb:written-against
czarnecki2019distilling status=read tldr=309907cf related=3ae00285 limitations=84d9073c experiments=d789759b C1=0f46a215 C2=5e54a10b C3=5570f1cb C4=c5418b87 C5=bcaa8433 C6=110ec42e C7=6d79306e C8=ffad415f C9=90526033 C10=08a633c3 C11=327fb600 C12=3ae156d6 C13=b12f4ec4 C14=5f1d64ec C15=8f64fa55 C16=92815fd2 A1=dc06930d A2=50e401fc A3=ac97c79c A4=fd92c62d A5=8744d908 A6=ec0e40e3 A7=42619c53
gallouedec2024jack status=read tldr=590e9283 related=086a45bc limitations=b1c30e65 experiments=46195024 C1=40511297 C2=09b64a8f C3=6c3ada03 C4=a48ad432 C5=fac64ef2 C6=fa5096f1 C7=13e0f560 C8=1aaea09d C9=d08fb4dd C10=55fbab43 C11=e702f0a5 C12=bc951cce C13=0decfb89 C14=73cfa82a A1=59fd4efe A2=568e2ac5 A3=5296485a A4=552a4943 A5=04ba3f3c A6=7bea821f A7=3dbddd01 A8=820f5061 A9=c5506517
green2019distillation status=read tldr=8073bb68 related=952eb554 limitations=4593e039 experiments=d789759b C1=dbcdf9ef C2=9b061c86 C3=328321ab C4=2d5a548b C5=653f84bd C6=6fe37bbe C7=4c31a25a C8=1cd1c0a9 C9=e48b53c2 C10=e9f3cca6 A1=b09de38d A2=183f96f5 A3=61b12d59 A4=a42c1d98 A5=016f0324 A6=aa9f62a7 A7=db0b5e78 A8=59385124
guo2014deep status=read tldr=92353d30 related=adaf1615 limitations=a9a63cbb experiments=d789759b C1=8648892d C2=5b4d893c C3=d4131ea7 C4=560d1fb9 C5=6e172c4a C6=afe31033 C7=ed5833a6 C8=5ea5e9a4 C9=0d436446 C10=2fe98422 C11=b474fcbb A1=af1538c6 A2=000ef60a A3=47dd5166 A4=37d5bef3 A5=7e6fccef A6=2ddfd82f A7=4ebacd85
jiao2020tinybert status=read tldr=41f12b23 related=09e4c8c8 limitations=5192f7e6 experiments=d789759b C1=f3f76048 C2=a3528c59 C3=3e10fa0c C4=68b64fff C5=e89e77a4 C6=d2aca6d8 C7=04ece98a C8=d5fb141d C9=0d1d6023 C10=05d64a7f C11=68c9f987 C12=58161d57 C13=14a8cbb1 C14=6ae9a677 C15=6caf20f4 C16=92f79230 C17=2981bfc6 C18=f8d28f14 A1=d31c17ca A2=dbdf739b A3=9953f77e A4=8f695f35 A5=c260f9a8
lee2022multigame status=read tldr=92d613cf related=7a4df4ee limitations=c277abe3 experiments=d789759b C1=54a7bd99 C2=0fc62ac9 C3=77578f28 C4=0cd0ad6c C5=788cafb1 C6=653b49f7 C7=7c07371b C8=98d8d602 C9=3698ca2e C10=5ca83973 C11=7a768872 C12=2ae72c16 C13=c222cf00 C14=c92973c8 C15=0c208fe2 C16=4fd9a608 C17=92d80798 C18=d11e7482 C19=067d7661 C20=05172b75 C21=1f182577 C22=e8f61fc0 C23=d444066e A1=3ec6033d A2=dcecab2d A3=aaaa1f51 A4=62243a99 A5=d068cf12 A6=dde96dc3 A7=3d69eae2 A8=f69a2baa A9=97559a2b A10=f2075d48 A11=c6e3fa9b A12=10339e86 A13=591accdf A14=91db8b8d A15=b5a27f16 A16=679399fb A17=8cd585ca
parisotto2016actor status=read tldr=8407b24a related=cf618c9b limitations=c0906a12 experiments=d789759b C1=96aa600b C2=194441fc C3=f3eb3753 C4=3cf3af61 C5=2fb5ac2e C6=160b57b5 C7=975aeac2 C8=284de76e C9=53415fb7 C10=c1eb889c C11=02fe0db8 C12=5fdf90f5 C13=311fc861 C14=f492d573 A1=8a0f542c A2=e91b7d6d A3=14cacf26 A4=0c1e2ea0 A5=f8411f55 A6=10e3337d A7=aff1945d A8=b646a0b3
reed2022generalist status=read tldr=c0d18e05 related=6d5789c2 limitations=424a23b4 experiments=d789759b C1=97049e3f C2=859f65a6 C3=b95f9699 C4=cece7143 C5=34cd7e5e C6=2927a2b8 C7=3e9f1a4e C8=c1205baf C9=87d86315 C10=5f1e99e5 C11=4390b9ce C12=c083c23b C13=79e8feec C14=27edbd0d C15=e33cf047 C16=9d57a6eb C17=8df2537d C18=121bfba9 C19=77cd2e16 C20=c596c60c C21=11ac8992 C22=2f2795e5 C23=3e5b81f5 C24=3ff32693 A1=ea2021d9 A2=dd938d4b A3=43c6c3da A4=92ec8940 A5=466ae520 A6=6f5d60c2 A7=907e1eaa A8=8198e4d4 A9=b7a58e7c A10=55ec1684 A11=85f16239 A12=cf0ff99a A13=6295c9e9 A14=956c65f1 A15=4f5d1e33 A16=e806c8b6 A17=ff22b534 A18=84a3113c A19=45c4343b A20=e7514b9a A21=bf3d6abc A22=17cdde39 A23=a25295cb A24=74f87b80 A25=f316a824 A26=21ab9e08 A27=f843591c A28=d3c8e545 A29=2d508eb4 A30=c2d701e6
ross2011reduction status=read tldr=3bb854c7 related=d789759b limitations=d0c0b0f4 experiments=d789759b C1=c2e65d4a C2=2a538493 C3=469613f4 C4=dd2301cf C5=b35a9752 C6=753cf328 C7=3c5c1cd3 C8=12f4dc4e C9=81fb7149 C10=6f29bee3 C11=6c2965b1 C12=fca40a00 C13=a8000e4b C14=c12f1f90 A1=67b8cc58 A2=ab13d5b7 A3=01b4e3eb A4=1936b52a A5=f6123dcb A6=b43ec050 A7=9bebb7eb A8=b8de426f A9=6b572a13 A10=840682da
rusu2016policy status=read tldr=efc677d3 related=c633c2db limitations=d201294a experiments=d789759b C1=dec9367f C2=e192e146 C3=7df7378e C4=34a2a319 C5=9fa157dc C6=00276092 C7=c8912062 C8=0f01bdfd C9=bc2b417e C10=415cea27 C11=edff7224 A1=ad348f81 A2=7171d9da A3=4ea7a13f A4=26bbdc11 A5=0718709e A6=c97b2287
schmitt2018kickstarting status=read tldr=1569ad2c related=728e8fa7 limitations=cec7849a experiments=d789759b C1=badc5633 C2=36d49710 C3=8e460f88 C4=3f712069 C5=18e148c3 C6=0529337e C7=806499a2 C8=b3eee604 C9=888e42ea C10=21dbcd2e C11=3172de5f C12=e07e2620 C13=a14922e4 C14=9012551c C15=01deaff2 A1=7fe06a6a A2=a5bb1b95 A3=e138ace7 A4=4aa9f3c6 A5=d8ecc835 A6=4079d486 A7=af8e5080
sun2019realtime status=read tldr=6ba450c0 related=d5572072 limitations=689967a1 experiments=d789759b C1=5a482660 C2=8f72c293 C3=321dbdd8 C4=d5e8e972 C5=6704b57e C6=4deaf45c C7=e1aa08a4 C8=6f858d52 C9=648c7bb6 A1=55614c37 A2=9d774b15 A3=15bb11cc A4=46782d1c A5=5e810644 A6=6521c655 A7=17ff07c0
turc2019well status=read tldr=ae3509c9 related=15d13002 limitations=9139675b experiments=d789759b C1=f1988825 C2=650de32e C3=6da5ddb1 C4=1bce389d C5=9670a2a8 C6=e3a50d8f C7=26ff6fdf C8=005ae35e C9=c28d1b34 C10=4bd9efa7 C11=1da45c9c C12=1761cfad C13=07b489c1 A1=9540b318 A2=80dd50d3 A3=5b388b2e A4=37766795 A5=b47b416f A6=ab45442d
vasu2023mobileone status=read tldr=5969cbdf related=01a3fa33 limitations=a43cf271 experiments=d789759b C1=8d13a814 C2=4bc5f6b2 C3=afb56d12 C4=04a2915f C5=c3b59120 C6=f6040eba C7=119ccb4b C8=0b5e26b3 C9=a80a80dd C10=5782910d C11=65b9d02a C12=cbf78e9a C13=b0a382be C14=1a9eabb7 C15=03a3e64b C16=9eb90c0b C17=408ef666 C18=be5cf26e C19=12c65368 C20=a2677574 C21=2c5b132a A1=b6aed923 A2=2f99325b A3=86104479 A4=12aea3a3 A5=d2b39542 A6=06eb16f6 A7=0cfd5f9d A8=0a79190b A9=c9111f93 A10=2d739152
zhang2026balanced status=read tldr=579bfb26 related=ba9a1716 limitations=241fe004 experiments=d789759b C1=5e99b8df C2=ac2dbd15 C3=ac51e79f C4=04521cc7 C5=0c3dd5f4 C6=0834ed54 C7=a009baeb C8=2db235d6 C9=0dc2b025 C10=d228c1a6 C11=a8a53b8a C12=190be7c7 C13=b7485f1c C14=3b48b1e5 C15=ff1998f3 C16=90d715ae C17=d07f7ce2 C18=a3fd0ac4 A1=43f30b19 A2=3e48dd71 A3=a30de6d9 A4=185e39e1 A5=d9dd7b6e A6=e05f690b A7=ff1b8a25 A8=421763c9 A9=24dc2b65 A10=e3e8933b A11=1ae34cb8 A12=93ad51f3 A13=40962918 A14=fa4dc11e A15=6d660a04 A16=de5206ff A17=f81f51b0 A18=134041cb A19=f75f260a A20=ac68323b A21=70e00c70
query "distilled student matches teacher score smaller network": czarnecki2019distilling green2019distillation jiao2020tinybert rusu2016policy schmitt2018kickstarting sun2019realtime sun2020mobilebert turc2019well wang2020minilm zagoruyko2017paying zhang2026balanced
query "student network selects action seconds planner teacher real-time": czarnecki2019distilling green2019distillation guo2014deep rusu2016policy schmitt2018kickstarting sun2019realtime turc2019well wang2020minilm zagoruyko2017paying zhao2026causal
query "policy distillation student teacher": czarnecki2019distilling green2019distillation hinton2014distilling jiao2020tinybert romero2015fitnets rusu2016policy schmitt2018kickstarting sun2019realtime turc2019well wang2020minilm zhao2026causal
query "generalist agent multi-game atari human-normalized": badia2020agent57 delfosse2024ocatari espeholt2018impala gallouedec2024jack hafner2022director hessel2019popart lee2022multigame mnih2015human nair2015massively pan2026mhwa reed2022generalist schrittwieser2020mastering ye2021mastering
query "dagger student visited states expert labels": guo2014deep jiang2023importance romero2015fitnets ross2011reduction schmitt2018kickstarting sun2019realtime yao2022webshop zhang2026balanced
query "student outperforms teacher own reward": czarnecki2019distilling green2019distillation guo2014deep jiao2020tinybert romero2015fitnets rusu2016policy schmitt2018kickstarting sun2019realtime turc2019well wang2020minilm zagoruyko2017paying zhang2026balanced
-->
