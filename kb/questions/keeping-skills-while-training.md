---
id: keeping-skills-while-training
title: How do we keep an agent from losing what it could already do while it learns more, and does a larger network help?
areas: [rl-algorithms, distillation-compression, exploration]
queries: [keep skills while learning more reinforcement learning forgetting, does a larger network help forgetting and sample efficiency, lose ability to learn plasticity or forgetting diagnose, pull toward older policy distillation PPO fine-tuning, moving the start point back through a demonstration curriculum]
updated: 2026-12-23
---

# How do we keep an agent from losing what it could already do while it learns more, and does a larger network help?

## Question

An agent already does some things. We train it further, and it gets worse at them. How do we stop that, and would a bigger network help?

Our setting: PPO from pixels, one network of about 2.4M weights, one stage of the shmup Gunbird. Practice games start late in a recorded win, and the start moves
back in time as the agent succeeds.

## Short answer

**How sure: low to medium.** No claim here tests our case.

- **First find out what kind of loss it is.** An agent can forget, can lose the ability to learn ([[dohare2024plasticity#C13]]), or can learn something that fights
  the skill. The fixes differ. PPO has also broken down on one unchanging task (state-based control, [[dohare2024plasticity#C9]]).
- **Against forgetting, try holding the agent to its older self:** a cloning pull towards the old policy ([[wolczyk2024forgetting#C1]]). Its weight matters: on
  Montezuma's Revenge one of two weights helped, the other ended level with plain fine-tuning ([[wolczyk2024forgetting#C4]]).
- **The replay result is weaker support for a pull than it looks.** In CLEAR, replaying old play without any cloning gave most of the gain
  ([[rolnick2019experience#C1]], [[rolnick2019experience#C3]], [[rolnick2019experience#C2]]), and PPO can't use replay as it is (our reading).
- **It matters on which states you pull.** Pulling on the states the agent visits now was best in NetHack, but struggled with a skill those states didn't contain
  early, and failed on two other tasks. Cloning on stored old states worked there ([[wolczyk2024forgetting#C6]]).
- **The price:** the pull can stop a weak older policy from improving ([[wolczyk2024forgetting#C10]]).
- **Going back to old situations** can help reach a skill, when the start moves back step by step ([[salimans2018learning#C5]]). No curriculum or sampler claim found
  measures that it keeps one.
- **A bigger network: don't count on it to keep skills.** In the one RL test found (small networks, state inputs, one robot task) size made no clear difference
  ([[wolczyk2024forgetting#C11]]). Large pretrained image models do forget less ([[ramasesh2022scale#C1]], [[ramasesh2022scale#C3]]). Untested for us. From scratch,
  more size can mean fewer steps and higher scores ([[hilton2023scaling#C11]], [[green2019distillation#C3]]), which is a different thing.

## Evidence

### Family 1: hold to an older self or a teacher

- **Best evidence.** NetHack, from a policy scoring about 5,000: plain fine-tuning ended at 647, cloning the old policy at 7,610, kickstarting at 10,588
  ([[wolczyk2024forgetting#C2]]). Montezuma's Revenge: a known room's success fell under plain fine-tuning and only partly recovered; with cloning, and with EWC, it
  ended near its old level ([[wolczyk2024forgetting#C3]]). The return there depended on the cloning weight ([[wolczyk2024forgetting#C4]]).
- **With PPO.** Keeping slower copies of the policy and tying them with a KL penalty beat PPO baselines on alternating tasks ([[kaplanis2019policy#C1]]) and forgot
  less in self-play ([[kaplanis2019policy#C3]]), in state-based control.
- **Minecraft.** Without the KL loss to the pretrained policy, RL stalled on early items ([[baker2022video#C11]]).
- **Cost.** The old network's outputs on each batch, or a set of stored states; 100 samples already held up on one task, with a larger early drop
  ([[wolczyk2024forgetting#C7]]).
- **Needs.** An older policy worth keeping ([[wolczyk2024forgetting#A4]]). It can cap the result ([[wolczyk2024forgetting#C10]]); a constant weight plateaued near
  the teacher, a decayed one went past it ([[schmitt2018kickstarting#C5]], [[schmitt2018kickstarting#C6]]).
- **Fit to us.** Direct: an extra loss term in PPO. It breaks if the older agent never had the skill.

### Family 2: protect the weights (EWC and relatives)

- **Best evidence.** One network learnt several Atari games in turn with EWC, but not as well as separate networks ([[kirkpatrick2017overcoming#C4]],
  [[kirkpatrick2017overcoming#C7]]). In NetHack it beat plain fine-tuning but ended below the starting policy ([[wolczyk2024forgetting#C2]]).
- **Against.** On Montezuma it kept the known room as well as cloning did ([[wolczyk2024forgetting#C3]]), but its return ended level with plain fine-tuning
  ([[wolczyk2024forgetting#C4]]). Both EWC variants transferred negatively to new Atari games ([[schwarz2018progress#C5]]).
- **Cost and needs.** An anchor and a weight-importance estimate per finished task, with task boundaries ([[kirkpatrick2017overcoming#A1]]).
- **Fit to us.** Poor: no task boundaries. It breaks if the new skill needs the protected weights to move.

### Family 3: mix in old experience

- **Best evidence.** CLEAR, replay plus cloning of its own past policy, nearly removed forgetting on three cycled DMLab tasks ([[rolnick2019experience#C2]]). Replay
  did most of it: cumulative score per task, plain sequential / replay without cloning / CLEAR, was 17.99 / 28.66 / 31.40, 5.01 / 7.79 / 8.00 and 10.87 / 16.63 /
  18.13 ([[rolnick2019experience#C1]], [[rolnick2019experience#C3]], [[rolnick2019experience#C2]]). On six Atari games the result was mixed: plain training beat
  CLEAR on beam rider and star gunner ([[rolnick2019experience#C8]]). A small buffer did about as well as a huge one ([[rolnick2019experience#C7]]).
- **Cost and needs.** A buffer, and a learner that corrects for old behaviour ([[rolnick2019experience#A1]]).
- **Fit to PPO.** PPO is on-policy, so old games can't simply go into its batch (our reading). A supervised cloning term on stored states is the part that carries
  over (our inference from [[wolczyk2024forgetting#C6]]). It breaks if the stored states no longer match how the agent plays.

### Change less: a lower learning rate

- Fine-tuning a pretrained Atari encoder with a reduced learning rate did far better than naive fine-tuning (median 0.679 against 0.429,
  [[schwarzer2021pretraining#C8]]). It concerns pretrained features, not a kept skill, but it is the cheapest lever and fits PPO.

### Family 4: return to old situations (curricula and samplers)

- **Demonstration curricula.** The authors call moving the start back essential ([[salimans2018learning#C5]]). Moving too fast hurts, and success sometimes fell to
  zero at the true start ([[resnick2019backplay#C6]]). In simulated manipulation, one curriculum per demonstration was soonest; uniform starts never succeeded within
  the 1M-step budget ([[tao2024reverse#C3]]).
- **Level samplers, with PPO.** PLR, which favours levels with large value error and long unvisited ones, scored 128% of uniform on unseen Procgen levels
  ([[jiang2021prioritized#C2]]); either part alone was worse than uniform ([[jiang2021prioritized#C8]]). Sampling by moderate success rate beat PLR in robot tasks
  with very many parallel simulators ([[zhang2026balanced#C1]], [[zhang2026balanced#C2]]).
- **Order.** Revisiting a task recovers the score ([[schwarz2018progress#C7]]). No forgetting when the known stages come first ([[wolczyk2024forgetting#C8]]); more
  new stages before them, less transfer ([[wolczyk2024forgetting#C9]]).
- **Fit to us.** Good: it needs resettable states ([[jiang2021prioritized#A1]]), which we have. But a window that only moves back stops practising the places it left
  (our reading of its design).
- **What would break it.** A score that calls hopeless or noisy places interesting; old places also take games from new ones. None of the curriculum or sampler
  claims measures whether an earlier skill is kept.

### Family 5: separate parts for old and new

- **Best evidence.** A second network learns and is then distilled into a fixed-size one ([[schwarz2018progress#A2]]); over repeated Atari games the fixed-size one
  beat EWC on several, not all ([[schwarz2018progress#C6]]). Separate policies per start region, repeatedly merged by distillation, did better than without the
  merging on three of five tasks and as well on two ([[ghosh2018divide#C8]]).
- **Fit to us.** Weak: it needs task changes ([[schwarz2018progress#A1]]) or a split of start states ([[ghosh2018divide#A2]]). A second "old" network is family 1 in
  practice. It would break on look-alike screens that need conflicting play.

### Forgetting, lost ability to learn, or learned against the skill

No fixed threshold separates them: dead units and rank can move with no loss ([[dohare2024plasticity#C16]], [[dohare2024plasticity#C17]]), and about half the units
dormant was not by itself failure in one probe ([[sokar2023dormant#C5]]). Read trends, against a fresh or older network.

- **Forgetting.** The old agent does the skill at a fixed start; today's doesn't. Plain sequential training often regains a level fast on return
  ([[rolnick2019experience#C10]]), so restart practice there and time it.
- **Lost ability to learn.** It can't relearn. Log dead or dormant units, weight size and feature rank ([[dohare2024plasticity#C5]]). Probe: can today's network copy
  a fixed target as well as a fresh one ([[sokar2023dormant#C5]])? It builds up over long task sequences ([[dohare2024plasticity#C15]]), but also within millions of
  steps on one task: standard PPO collapsed after about 3M on state-based control ([[dohare2024plasticity#C9]]). L2 with continual backpropagation largely kept it
  away ([[dohare2024plasticity#C7]]); L2 alone did so only at a decay that left the agent stuck at a worse policy ([[dohare2024plasticity#C11]]). Continual
  backpropagation does nothing against forgetting ([[dohare2024plasticity#C14]]).
- **Learned against.** A competing behaviour grows as the skill falls, and the reward pays it. Log how each game ends and what each ending paid.
- **Our own case, cause open: timing, forgetting or reward.** In `2026-12-21-boss-survival` (exploratory, two pairs) kills of a boss went first, then agents learned
  to outlast it. Practice had first moved to places where even the unchanged agent rarely won, before the policy could change; forgetting came on top, and it isn't
  proven.
- **Also seen there.** The way to the boss got worse as a pull toward the starting agent faded, though half the games still started normally. The reward had changed
  too, so the cause isn't known. A later test of a pull in our setting is not merged yet.
- **A fourth cause.** A critic that starts random can wreck a good policy, and in one setup the policy still fell to zero with a warmed-up critic
  ([[uchendu2023jump#C1]]).

### Does a larger network help?

- **Less forgetting?** RL (SAC, small networks on states, one robot task): no clear link with size; cloning held at every size. Plain fine-tuning's final success
  still varied a lot with size (3 layers: 0.17 / 0.72 / 0.8), with no clear trend ([[wolczyk2024forgetting#C11]]). Supervised: larger pretrained models forget less
  ([[ramasesh2022scale#C1]], [[ramasesh2022scale#C3]]); from scratch, size didn't improve it ([[ramasesh2022scale#C4]]).
- **Fewer steps?** RL from scratch: on one Procgen game, about 170M steps at 10^5.2 weights, 80M at 10^5.5, 22M at 10^7 to the same score
  ([[hilton2023scaling#C11]]). Wider was more sample-efficient across Procgen ([[cobbe2020procedural#C6]]); on Atari, larger PPO scored higher and sooner
  ([[green2019distillation#C3]]). The size that is cheapest in compute grows with the budget ([[hilton2023scaling#C2]]), and is smaller than for language models
  ([[hilton2023scaling#C3]]).
- **Higher final level?** Often, at a fixed step count ([[hilton2023scaling#C4]], [[green2019distillation#C2]]). Not always: width helped DQN little at a high replay
  ratio ([[sokar2023dormant#C9]]); past a sweet spot larger did worse per unit of total compute, though not per unit of learner compute
  ([[adaptiveagentteam2023humantimescale#C5]]). A larger model can also exploit a flawed reward harder ([[pan2022effects#C2]]).
- **Losing the ability to learn?** Supervised: wider networks lose it more slowly, but still lose it ([[dohare2024plasticity#C3]]).

### What we would test first

Before any of them: play saved checkpoints at the same fixed starts (no training), and run the copy probe above (a small supervised run). Together they narrow down
the cause; they don't show "learned against".

**Test 1, rehearse stored states.** A cloning pull on stored old states, against a pull on current states only.

- Early check: after practice has moved on, kills from fixed late starts. No gap, stop.
- Against: one weight may be too weak ([[wolczyk2024forgetting#C4]]); the older agent can't teach what it never did; a pull can hide a reward that pays the wrong
  thing.

**Test 2, keep a share of old places.** The backward window as now, plus a share of games at places it has left (split by success rate or PLR), against the window
alone.

- Early check: kills at the places left, and at the window's own place.
- Against: in two studies, starts spread over a whole demonstration without the backward curriculum gave no benefit or did not get there in the budget
  ([[salimans2018learning#C5]], [[tao2024reverse#C3]]); here the window stays and only places already reached are added. No claim says this keeps skills; lost and
  outlasted games may have large value errors too.

**Test 3, size probe, supervised.** Imitate the older agent on the way and recorded boss wins at once, at today's size and about three times it.

- Early check: the error on each set; if today's size fits both as well, size isn't the limit.
- Against: fitting a fixed target isn't keeping it under RL, and the RL test found no clear link with size.

Tests 1 and 2 could be run together. That is a conjecture:

### Compatibility: rehearsal with a place sampler

Conjecture (one row conflicts, two are unverified): drawing the share of old places by a sampler while cloning an older agent on stored states
([[jiang2021prioritized#C2]], [[wolczyk2024forgetting#C6]]) keeps old skills as new ones are learnt.

Assume:
- S1: the game can be reset to stored places of a recorded game
- S2: the older agent's actions at those places are worth keeping
- S3: there are tens of places and a handful of games at once
- S4: what counts is success at the places practised and from the normal start

| Claim | Assumptions |
|---|---|
| [[jiang2021prioritized#C2]] | [[jiang2021prioritized#A1]], [[jiang2021prioritized#A2]], [[jiang2021prioritized#A3]], [[jiang2021prioritized#A4]] |
| [[wolczyk2024forgetting#C6]] | [[wolczyk2024forgetting#A1]], [[wolczyk2024forgetting#A3]] |

Union: S1, S2, S3, S4, [[jiang2021prioritized#A1]], [[jiang2021prioritized#A2]], [[jiang2021prioritized#A3]], [[jiang2021prioritized#A4]], [[wolczyk2024forgetting#A1]], [[wolczyk2024forgetting#A3]]

| Pair | Status | Gap | What would close it |
|---|---|---|---|
| [[jiang2021prioritized#A2]] / S4 | conflicts | PLR is scored on unseen levels | experiment: test 2, scored at our places |
| [[jiang2021prioritized#A4]] / S3 | unverified | its settings were tuned on Procgen | experiment: test 2 |
| [[wolczyk2024forgetting#A1]] / S2 | unverified | our older agent is good only in part | experiment: score it at each place |

## Conflicts

- Size and forgetting: [[ramasesh2022scale#C1]] (larger forgets less) against [[wolczyk2024forgetting#C11]]
  (no clear link). Setting may explain it: supervised pretrained image models against small RL networks on states; [[ramasesh2022scale#C4]] finds no benefit from
  scratch.

## Gaps

- experiment: whether a place sampler or a start window keeps skills learnt at earlier places; no claim found (queries: "curriculum sampler prevents forgetting of
  earlier levels", "practice start states sampler revisit earlier levels").
- experiment: size against forgetting for PPO from pixels at about 10^6 weights; no claim found (query: "network size forgetting PPO from pixels fine-tuning").
- paper: an auxiliary phase that clones stored states between PPO updates (Phasic Policy Gradient has no note); no claim found (query: "cloning loss on stored states
  in PPO phasic auxiliary replay").
- experiment: telling forgetting, lost plasticity and reward-driven unlearning apart within one run; the claim found names two causes, not the third
  ([[dohare2024plasticity#C13]]; query: "tell forgetting apart from loss of plasticity in one run").
- paper: the cost in final level of a pull that never ends, for PPO from pixels; no claim found (query: "cost of keeping a pull toward the old policy caps final
  performance").

## What it means for us

A cloning pull towards an older agent, also on stored states it no longer visits, is still the first thing to try, on thinner evidence than it sounds; keeping a
share of practice at old places is a sensible second, untested for keeping skills. A bigger network is not the first lever: check which kind of loss we have before
changing anything.

<!-- kb:written-against
adaptiveagentteam2023humantimescale status=read tldr=5f604f20 related=b97662f2 limitations=dc58c1e2 experiments=d789759b C1=5ae36958 C2=7a8d6b04 C3=826fe110 C4=aa91a8f7 C5=ead3bc47 C6=a36cbfef C7=0b481120 C8=b82c22a3 C9=a00fe80a C10=af077d59 C11=0ea8d3c4 C12=504e3923 C13=52958e11 A1=f73a4708 A2=b5fc7ef5 A3=e465f606 A4=26ed8f48 A5=9e9d0105 A6=6b9cf1d3 A7=64ca3257 A8=f2eb7f26 A9=fd39014a
baker2022video status=read tldr=2cbf9f76 related=46c42b98 limitations=87e5abff experiments=d789759b C1=1989db9c C2=c5d92d94 C3=bc64ab92 C4=f0a146a9 C5=05f75a04 C6=2188f63f C7=854c7981 C8=6e14a6ba C9=032c756a C10=c599a2e0 C11=0107d45e C12=3b567943 C13=af9f79b7 C14=79b166d5 C15=aa818590 C16=8d6cc0e2 C17=84e9c3b9 C18=ef0663c4 C19=940a20f2 C20=7b709d2d C21=2992ec34 A1=4c317773 A2=5e38cec8 A3=57abd26f A4=fa48e9b1 A5=331d834f A6=176a1d5c A7=31f53d13 A8=2d57de0f A9=c428774e A10=ff35d401 A11=bd37a382 A12=3f80c2e5 A13=de95212e A14=5330ace1 A15=96a5f1d2 A16=af71865e A17=64fc9915 A18=af4cbec0 A19=cf8588b8 A20=61025a48 A21=c8158222 A22=7a29fe0e A23=80cb2e30 A24=3c23781d A25=8a12cf31
cobbe2020procedural status=read tldr=e40935ca related=c50272ec limitations=c6215dea experiments=d789759b C1=d53b4c2d C2=210b5a5e C3=ecc772f6 C4=59c0a253 C5=39a8e8ef C6=d3123936 C7=a0c2c4f1 C8=5bc0580f C9=fe545479 C10=1ad09449 C11=181aef52 A1=336902a9 A2=f4e57739 A3=696d3e0a A4=a72b0cc1 A5=e8bdb1d4 A6=84b55e2e A7=2ee21ef2
dohare2024plasticity status=read tldr=810025d2 related=640d25f3 limitations=38242570 experiments=d789759b C1=d6a5c35d C2=33f9d812 C3=69f5e740 C4=edff0ed1 C5=dcea1321 C6=ec11df4f C7=b13f0078 C8=9fa8c9e5 C9=de059dae C10=2a566213 C11=07ea9c23 C12=8c485d5b C13=f0a05fb5 C14=2d786ff3 C15=d9e1ed40 C16=58b9b020 C17=5bf2ce62 C18=dd066b7d C19=7f317e22 C20=50f5197c A1=9519dd6f A2=616f6a31 A3=ada44d14 A4=bac79127 A5=c99dcaa4
ghosh2018divide status=read tldr=c8f2150e related=216d97b2 limitations=94322a8a experiments=d789759b C1=0133a7f2 C2=ce4819cc C3=8c2a3593 C4=617b12f4 C5=580a8d37 C6=f47a99ea C7=7011c65b C8=a5119df1 C9=55ab247c C10=3306afe3 C11=3508b3b2 C12=5cec47c0 C13=d5a5687a A1=37a4207d A2=d8ff1d6f A3=b2c72bd9 A4=f648235d A5=c5d7af4b A6=f00a1da4 A7=eb81ae9d A8=a8bf47bf
green2019distillation status=read tldr=8073bb68 related=952eb554 limitations=4593e039 experiments=d789759b C1=dbcdf9ef C2=9b061c86 C3=328321ab C4=2d5a548b C5=653f84bd C6=6fe37bbe C7=4c31a25a C8=1cd1c0a9 C9=e48b53c2 C10=e9f3cca6 A1=b09de38d A2=183f96f5 A3=61b12d59 A4=a42c1d98 A5=016f0324 A6=aa9f62a7 A7=db0b5e78 A8=59385124
hilton2023scaling status=read tldr=61ecb491 related=e76a56c1 limitations=d59e1f40 experiments=d789759b C1=43bcf8b2 C2=6feb401a C3=c19d08b0 C4=bdf2b879 C5=86f2609e C6=77e21df9 C7=7bd8319d C8=2dc817ab C9=fe2eb204 C10=63a718e7 C11=18ddd685 C12=bb59ced2 C13=15188157 A1=024d1920 A2=d43424df A3=41c051c9 A4=acb7d708 A5=0c9b2a42
jiang2021prioritized status=read tldr=3ff2df7a related=5ca9fe89 limitations=cb6394d3 experiments=d789759b C1=de2a0015 C2=b1c53f16 C3=a8658ce8 C4=20a8d868 C5=26ae1609 C6=edd86e48 C7=9c5c3b43 C8=725eef22 C9=4a42791b C10=fd5e19b9 C11=c0e41b4e C12=e72a6c24 C13=332bb38a C14=4c185db5 C15=3f9a10c1 C16=15e63a13 C17=48839406 A1=6e74f57a A2=952758f7 A3=aa087a06 A4=559bfb3f A5=5fc6d9c9 A6=8f8e5b6e
kaplanis2019policy status=read tldr=9967963f related=318939d1 limitations=08e63933 experiments=d789759b C1=a64dabe0 C2=89de2e9d C3=d6bd6d47 C4=7c1f9e49 C5=4782fcff C6=af073e5d C7=47d8c187 C8=9892efc3 A1=ca69bbc3 A2=01e35740 A3=3649e736 A4=ad3211eb A5=a28fd11a
kirkpatrick2017overcoming status=read tldr=21d84210 related=5eb7b31b limitations=d232d343 experiments=d789759b C1=2b04f668 C2=b6c975ac C3=4a7388c4 C4=a7f60f5e C5=61ce7d0c C6=b22ad499 C7=0d0a585f C8=c00db05c C9=ee037c59 A1=2af6e250 A2=14efbe03 A3=5b56efc7 A4=41a576d1 A5=e1b77f9c
pan2022effects status=read tldr=050cf244 related=d8ddf718 limitations=8672bf5e experiments=d789759b C1=8a001f6e C2=1e96498c C3=33ff3b28 C4=5015edb8 C5=42b9bbbd C6=935e127a C7=317c4479 C8=83041d4f C9=16604f85 C10=6ff945fa C11=a47d9392 A1=5b4426c8 A2=338dd796 A3=7fb7fdd2 A4=aa812bbb A5=f921c3a9
ramasesh2022scale status=read tldr=d4077326 related=eccc3f5b limitations=801959b7 experiments=d789759b C1=c4f66c5b C2=3e18a2cb C3=4335b5c2 C4=a4e7d1b5 C5=9a31519d C6=dbf8d740 C7=8f2a8cf1 C8=65a9d08d C9=0dd360a5 C10=fbd39888 A1=7a7e0b6d A2=d8bbbad4 A3=1c7cbbd7 A4=b6fa7093 A5=8f24ee90
resnick2019backplay status=read tldr=d504f1d8 related=73ebf2e8 limitations=80b0c03a experiments=d789759b C1=ebcde9a2 C2=e2b830fc C3=4a425a82 C4=582255a1 C5=db296c20 C6=89079443 C7=e1bd4b22 C8=fcfd1f22 C9=f6cf3be5 A1=2afe3324 A2=1e790dad A3=480a5f20 A4=ea9d9686 A5=102f135f A6=321fca3c
rolnick2019experience status=read tldr=6caaffda related=0419172e limitations=4e8909b0 experiments=d789759b C1=49480609 C2=ea4b774d C3=4b74d4a0 C4=73f1119a C5=f87bddbf C6=7d18a337 C7=4e2538e4 C8=1f4c54c6 C9=d9694ed6 C10=ab34c9e5 A1=9dd0b3b4 A2=706dc377 A3=1362f83f A4=f1a629d0 A5=7fa34ba5
salimans2018learning status=read tldr=f924130d related=a981fc58 limitations=fec4f5fc experiments=d789759b C1=e559d061 C2=623553c4 C3=a17d8a0f C4=913f61bc C5=477bf1d2 C6=8753e21f C7=d09821f3 C8=aa4becd2 A1=77a3b108 A2=45b5758f A3=c05e4230 A4=ca10a84b A5=0e95f947
schmitt2018kickstarting status=read tldr=1569ad2c related=728e8fa7 limitations=cec7849a experiments=d789759b C1=badc5633 C2=36d49710 C3=8e460f88 C4=3f712069 C5=18e148c3 C6=0529337e C7=806499a2 C8=b3eee604 C9=888e42ea C10=21dbcd2e C11=3172de5f C12=e07e2620 C13=a14922e4 C14=9012551c C15=01deaff2 A1=7fe06a6a A2=a5bb1b95 A3=e138ace7 A4=4aa9f3c6 A5=d8ecc835 A6=4079d486 A7=af8e5080
schwarz2018progress status=read tldr=b1f12dee related=846aea4f limitations=2038017b experiments=d789759b C1=330cdd9c C2=cc94b9ff C3=20a93f13 C4=6954ce21 C5=791562e3 C6=97715032 C7=feb20e77 C8=055340fa C9=458645d8 A1=04fcf89e A2=7285aac9 A3=825728e0 A4=1a4eb90b
schwarzer2021pretraining status=read tldr=0350398b related=37fc2900 limitations=1ba88fbf experiments=d789759b C1=61cce867 C2=210d8232 C3=c582fe3f C4=0223c8da C5=9d9cb59c C6=feb5c950 C7=2f9c4d7e C8=40f626f6 C9=e68f3edf C10=e82d49cc C11=436ee5b7 A1=499d9712 A2=71b96e07 A3=7e58781e A4=85b0e019 A5=a027412f A6=dc7f3549 A7=72c68d91
sokar2023dormant status=read tldr=8e0ad704 related=ce825255 limitations=629dca57 experiments=d789759b C1=35a975e7 C2=f27bcdf1 C3=ca8f7a7c C4=076be469 C5=5232680a C6=3b3e944a C7=6cb88e36 C8=72cb862c C9=8ccc56fb C10=cdea388f C11=ce58f2b9 C12=ab213859 C13=62dd6ae6 C14=eb371e37 C15=58228dcd C16=63a4b794 C17=b64d6572 C18=9ae0a5ef A1=296e6360 A2=2041e87a A3=9148835d A4=10322a9b
tao2024reverse status=read tldr=1dff03a6 related=636d9cd6 limitations=4add1534 experiments=d789759b C1=cf98e776 C2=61be8daa C3=5f732287 C4=3963fc5a C5=ea14e2ac C6=843bb77f C7=0c208bd6 A1=c802b14d A2=80a1f38f A3=de9aa28a A4=289a9ac4 A5=21f2359f
uchendu2023jump status=read tldr=ef1df210 related=945956c9 limitations=ce61101d experiments=d789759b C1=d3d9998f C2=0c8818d2 C3=a169fd0c C4=c4dbc55e C5=a71811bb C6=38f2508c C7=9964d2bb C8=8917c9b6 C9=c0ef60a6 C10=c66652cd A1=d511a471 A2=99e22d8c A3=641da726 A4=f2d6c334 A5=de72cb33 A6=5684e5fb A7=362faf29
wolczyk2024forgetting status=read tldr=baf58249 related=2d91a34c limitations=34887047 experiments=d789759b C1=6836fbd5 C2=043d984a C3=e5a2cd60 C4=991e4737 C5=81def827 C6=253f2503 C7=c71fb4a5 C8=7fd0e73c C9=b31f9c92 C10=0ccf92fe C11=67115fb8 A1=3bdcde65 A2=56bfba7c A3=728411e0 A4=cbe373a8
zhang2026balanced status=read tldr=579bfb26 related=ba9a1716 limitations=241fe004 experiments=d789759b C1=5e99b8df C2=ac2dbd15 C3=ac51e79f C4=04521cc7 C5=0c3dd5f4 C6=0834ed54 C7=a009baeb C8=2db235d6 C9=0dc2b025 C10=d228c1a6 C11=a8a53b8a C12=190be7c7 C13=b7485f1c C14=3b48b1e5 C15=ff1998f3 C16=90d715ae C17=d07f7ce2 C18=a3fd0ac4 A1=43f30b19 A2=3e48dd71 A3=a30de6d9 A4=185e39e1 A5=d9dd7b6e A6=e05f690b A7=ff1b8a25 A8=421763c9 A9=24dc2b65 A10=e3e8933b A11=1ae34cb8 A12=93ad51f3 A13=40962918 A14=fa4dc11e A15=6d660a04 A16=de5206ff A17=f81f51b0 A18=134041cb A19=f75f260a A20=ac68323b A21=70e00c70
2026-12-21-boss-survival status=done plan=9068b009 results=b8393ea5
query "keep skills while learning more reinforcement learning forgetting": baker2022video barreto2017successor dohare2024plasticity eysenbach2019diversity ganin2016domain gupta2017invariant hilton2023scaling kaplanis2019policy laskin2023incontext magne2026nitrogen ramasesh2022scale rolnick2019experience schulman2017proximal schwarz2018progress schwarzer2021pretraining wolczyk2024forgetting zhang2018shufflenet
query "does a larger network help forgetting and sample efficiency": andrychowicz2021matters burda2019largescale cobbe2020procedural dohare2024plasticity hansen2021stabilizing hu2026memory jiang2021prioritized jiang2023importance parisi2022pvr ramasesh2022scale rolnick2019experience wang2022vrl3 wolczyk2024forgetting
query "lose ability to learn plasticity or forgetting diagnose": baker2022video dohare2024plasticity hu2026memory kaplanis2019policy kirkpatrick2017overcoming machado2018revisiting ramasesh2022scale rolnick2019experience schwarz2018progress wolczyk2024forgetting
query "pull toward older policy distillation PPO fine-tuning": campese2026multimodal daroczy2026shape engstrom2020implementation green2019distillation gupta2022metamorph huang2017arbitrary kirillov2023segment kirkpatrick2017overcoming kumar2022finetuning sanh2019distilbert schulman2017proximal schwarzer2021pretraining turc2019well wolczyk2024forgetting wortsman2022robust
query "moving the start point back through a demonstration curriculum": burda2019largescale hester2018demonstrations onoda2026exposures resnick2019backplay salimans2018learning stadie2017thirdperson tao2024reverse uchendu2023jump zhang2021invariant zhang2026balanced zhu2026superposition
-->
