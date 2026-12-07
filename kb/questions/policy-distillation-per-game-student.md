---
id: policy-distillation-per-game-student
title: Can a small per-game student keep a stronger teacher's score at real-time speed?
areas: [game-agents, rl-algorithms, distillation-compression]
queries: [distilled student matches teacher score smaller network, student network selects action seconds planner teacher real-time, policy distillation student teacher, generalist agent multi-game atari human-normalized]
updated: 2026-12-06
---

# Can a small per-game student keep a stronger teacher's score at real-time speed?

<!-- A pilot page: small on purpose, to try the format on real claims. -->

## Question

When one network per game is trained to imitate a stronger or slower teacher, how much of the
teacher's score does it keep, how small can it be, and how fast does it act? The setting we ask
for: one student per game, acting on every frame at 60 Hz, with a multi-game generalist as the
teacher.

## Short answer

- **Size.** On Atari, students 4 and 15 times smaller than their DQN teachers match or exceed
  them in geometric mean over 10 games ([[rusu2016policy#C3]], [[rusu2016policy#C4]]); at 27
  times smaller the mean falls to 83.9% ([[rusu2016policy#C5]]). The mean hides games that
  fall far below the teacher.
- **Speed.** A CNN student picks an action in about 1e-4 s where its planning teacher takes
  seconds ([[guo2014deep#C8]]), and stays below that teacher's score on every game
  ([[guo2014deep#C6]]).
- **For our setting this is conditional.** No claim found here has a generalist teacher or a
  60 Hz student; the block under "Evidence" lists what is unverified.

## Evidence

### How small the student can be

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[rusu2016policy#C3]] | A student with 427,874 parameters (25% of DQN's 1,693,362; about 4×) reaches 108.3% geometric mean over 10 games; per game 78.6% (Space Invaders) to 142.7% (Seaquest), 8 of 10 at or above the teacher | [[rusu2016policy#A1]], [[rusu2016policy#A2]], [[rusu2016policy#A3]], [[rusu2016policy#A4]], [[rusu2016policy#A5]] | read | - |
| [[rusu2016policy#C4]] | A student with 113,346 parameters (7%; about 15×) reaches 101.7% geometric mean; per game 49.4% (Space Invaders) to 163.5% (Seaquest), 6 of 10 at or above the teacher | [[rusu2016policy#A1]], [[rusu2016policy#A2]], [[rusu2016policy#A3]], [[rusu2016policy#A4]], [[rusu2016policy#A5]] | read | - |
| [[rusu2016policy#C5]] | A student with 61,954 parameters (4%; about 27×) reaches 83.9% geometric mean; per game 20.9% (Space Invaders) to 137.4% (Seaquest), 4 of 10 at or above the teacher | [[rusu2016policy#A1]], [[rusu2016policy#A2]], [[rusu2016policy#A3]], [[rusu2016policy#A4]], [[rusu2016policy#A5]] | read | - |

All three rest on one teacher per game and on students that see the teacher's observations
([[rusu2016policy#A2]], [[rusu2016policy#A3]]).

### A slow teacher, a real-time student

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[guo2014deep#C6]] | The offline UCT teacher (5% random actions) scores 7233 / 406 / 788 / 21 / 18850 / 3257 / 2354, above every real-time agent's 5%-random mean on every game | [[guo2014deep#A1]], [[guo2014deep#A2]], [[guo2014deep#A5]], [[guo2014deep#A6]], [[guo2014deep#A7]] | read | - |
| [[guo2014deep#C8]] | The CNN takes about 1e-4 s to select an action, while UCT takes seconds on the same computer (hardware not described) | [[guo2014deep#A5]], [[guo2014deep#A7]] | read | - |
| [[guo2014deep#C11]] | The student inherits the teacher's blind spots: on Seaquest UCC often does not move to save divers, which the authors attribute to the payoff lying beyond UCT's planning depth, and they say UCC-I has the same defect | [[guo2014deep#A1]], [[guo2014deep#A4]], [[guo2014deep#A7]] | read | - |

The teacher here reads the emulator's state and plans with it ([[guo2014deep#A1]]): the
student copies a teacher it could never run in real time, and keeps its blind spots.

### Whose states the student learns from

- In tabular grid worlds, a student that collects its own states recovers the teacher's
  performance in about 3 times fewer steps than one trained on the teacher's states
  ([[czarnecki2019distilling#C5]]).

### How strong a generalist teacher is

- Among multi-game generalists on Atari the best reaches 126%, and single-game specialists
  remain stronger, at 144% for an online DQN ([[lee2022multigame#C2]]).

### Compatibility: a small per-game student at real-time speed

The combined statement: a per-game student an order of magnitude smaller than its teacher
keeps the teacher's mean score ([[rusu2016policy#C4]]) and acts fast enough for real time
([[guo2014deep#C8]]). It holds under the union below; with the open rows it is conditional
for our setting.

Assume:
- S1: the teacher is one multi-game generalist, not a network trained for the student's game
- S2: the student acts on every frame at 60 Hz

| Claim | Assumptions |
|---|---|
| [[rusu2016policy#C4]] | [[rusu2016policy#A1]], [[rusu2016policy#A2]], [[rusu2016policy#A3]], [[rusu2016policy#A4]], [[rusu2016policy#A5]] |
| [[guo2014deep#C8]] | [[guo2014deep#A5]], [[guo2014deep#A7]] |

Union: S1, S2, [[rusu2016policy#A1]], [[rusu2016policy#A2]], [[rusu2016policy#A3]], [[rusu2016policy#A4]], [[rusu2016policy#A5]], [[guo2014deep#A5]], [[guo2014deep#A7]]

| Pair | Status | Gap | What would close it |
|---|---|---|---|
| [[rusu2016policy#A2]] / S1 | unverified | A2 has a teacher trained for each game; ours is one teacher for all | experiment: distil one game from a multi-game teacher and compare with that teacher's score on it |
| [[rusu2016policy#A1]] / S1 | unverified | A1's teacher gives a value for every action; a generalist may give only an action distribution | paper: distillation results from action distributions for deep students |
| [[rusu2016policy#A3]] / S1 | unverified | A3 gives the student the teacher's observations; a generalist may see more context than a small student can | experiment: distil with the student's shorter input and measure the loss |
| [[guo2014deep#A5]] / S2 | unverified | A5 uses frame skip 4, so the student decides once every 4 frames, and the claim's hardware is not described | experiment: time the student per frame on our hardware |

## Conflicts

- [[rusu2016policy#C4]] has students at or above their teachers in the mean, while
  [[guo2014deep#C6]] has the teacher above every student on every game. A difference of
  setting explains it: the first teacher is a DQN the student can equal in kind, the second
  a planner that reads the emulator's state ([[guo2014deep#A1]]).

## Gaps

- paper: a per-game student distilled from a multi-game generalist teacher; none of the four
  queries of this page returns one.
- experiment: the latency of a distilled student acting on every frame at 60 Hz; the size
  claims above report parameter counts, not time.
- paper: student-collected states for deep students at Atari scale; the claim above is
  tabular.

## What it means for us

Our direction is a per-game student, fast enough to act on every frame at 60 Hz, distilled
from a generalist teacher. The claims above make the student's side plausible: a network an
order of magnitude smaller than its teacher can keep its mean score, and a CNN acts far faster
than a slow teacher. They say nothing yet about the teacher's side, since every teacher here
is a per-game specialist or a planner, so whether a generalist's play on one game is good
enough to distil is the first thing to test.

<!-- kb:written-against
czarnecki2019distilling status=read tldr=309907cf related=3ae00285 limitations=84d9073c experiments=d789759b C1=0f46a215 C2=5e54a10b C3=5570f1cb C4=c5418b87 C5=bcaa8433 C6=110ec42e C7=6d79306e C8=ffad415f C9=90526033 C10=08a633c3 C11=327fb600 C12=3ae156d6 C13=b12f4ec4 C14=5f1d64ec C15=8f64fa55 C16=92815fd2 A1=dc06930d A2=50e401fc A3=ac97c79c A4=fd92c62d A5=8744d908 A6=ec0e40e3 A7=42619c53
guo2014deep status=read tldr=92353d30 related=adaf1615 limitations=a9a63cbb experiments=d789759b C1=8648892d C2=5b4d893c C3=d4131ea7 C4=560d1fb9 C5=6e172c4a C6=afe31033 C7=ed5833a6 C8=5ea5e9a4 C9=0d436446 C10=2fe98422 C11=b474fcbb A1=af1538c6 A2=000ef60a A3=47dd5166 A4=37d5bef3 A5=7e6fccef A6=2ddfd82f A7=4ebacd85
lee2022multigame status=read tldr=92d613cf related=7a4df4ee limitations=c277abe3 experiments=d789759b C1=54a7bd99 C2=0fc62ac9 C3=77578f28 C4=0cd0ad6c C5=788cafb1 C6=653b49f7 C7=7c07371b C8=98d8d602 C9=3698ca2e C10=5ca83973 C11=7a768872 C12=2ae72c16 C13=c222cf00 C14=c92973c8 C15=0c208fe2 C16=4fd9a608 C17=92d80798 C18=d11e7482 C19=067d7661 C20=05172b75 C21=1f182577 C22=e8f61fc0 C23=d444066e A1=3ec6033d A2=dcecab2d A3=aaaa1f51 A4=62243a99 A5=d068cf12 A6=dde96dc3 A7=3d69eae2 A8=f69a2baa A9=97559a2b A10=f2075d48 A11=c6e3fa9b A12=10339e86 A13=591accdf A14=91db8b8d A15=b5a27f16 A16=679399fb A17=8cd585ca
rusu2016policy status=read tldr=efc677d3 related=c633c2db limitations=d201294a experiments=d789759b C1=dec9367f C2=e192e146 C3=7df7378e C4=34a2a319 C5=9fa157dc C6=00276092 C7=c8912062 C8=0f01bdfd C9=bc2b417e C10=415cea27 C11=edff7224 A1=ad348f81 A2=7171d9da A3=4ea7a13f A4=26bbdc11 A5=0718709e A6=c97b2287
query "distilled student matches teacher score smaller network": czarnecki2019distilling jiao2020tinybert rusu2016policy schmitt2018kickstarting sun2020mobilebert turc2019well wang2020minilm zagoruyko2017paying zhang2026balanced
query "student network selects action seconds planner teacher real-time": czarnecki2019distilling guo2014deep rusu2016policy schmitt2018kickstarting turc2019well zagoruyko2017paying zhao2026causal
query "policy distillation student teacher": czarnecki2019distilling hinton2014distilling jiao2020tinybert rusu2016policy schmitt2018kickstarting turc2019well wang2020minilm
query "generalist agent multi-game atari human-normalized": badia2020agent57 delfosse2024ocatari espeholt2018impala gallouedec2024jack hafner2022director hessel2019popart lee2022multigame reed2022generalist schrittwieser2020mastering ye2021mastering
-->
