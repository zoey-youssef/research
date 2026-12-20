---
id: pretraining-new-game
title: Does training on other games make a new game cheaper to learn, and when does it hurt?
areas: [game-agents, offline-in-context-rl, generalization]
queries: [pretraining on other games new game fine-tune, held-out game negative transfer from pretraining, online fine-tuning pretrained agent new game from scratch]
updated: 2026-12-20
---

# Does training on other games make a new game cheaper to learn, and when does it hurt?

## Question

A network is first trained on some games and then on one it hasn't seen. Does it reach a given score with
less of the new game's data or steps than the same learner started from scratch, and when does it end up
worse? Our setting: a PPO agent from pixels (stacked frames or a recurrent core) on a vertical shooter,
optionally kick-started by imitating human play. Every link from these papers to that setting is untested.
Evidence from control tasks that aren't games is labelled "outside games".

## Short answer

- **Offline on Atari, gains in three studies.** With little recorded data on a held-out game, pretrained
  models beat training from scratch ([[lee2022multigame#C6]], [[kumar2023diverse#C12]],
  [[cheng2025jointly#C4]]). The combined statement is still a conjecture: one study's from-scratch learner
  is a different method (CQL) on one seed.
- **Imitation across gamepad games, uneven gains.** About 10% relative on a held-out roguelike
  ([[magne2026nitrogen#C13]]); on an action-RPG 52% relative on combat and 5% on game-specific tasks
  ([[magne2026nitrogen#C14]]), 25% on average, which the authors put down (untested) to how well each game
  is represented in pretraining ([[magne2026nitrogen#C15]]).
- **Online RL on the new game, mixed.** Weights from 13 games sped up DQN on some games and did worse on one
  ([[parisotto2016actor#C7]], [[parisotto2016actor#C9]]); on the one entirely new game tried,
  SpaceInvaders, no pretrained representation worked well ([[kumar2023diverse#C16]]).
- **It can hurt.** A random start beat every pretrained Gato on Boxing ([[reed2022generalist#C11]]), and on a
  simulated assembly task (outside games) pretraining on images and text alone transferred negatively
  ([[reed2022generalist#C9]]).
- **Other games' frames don't replace the game's own.** Adding them to a game's own pretraining frames mostly
  lowered fine-tuned Atari scores; this was not compared with no pretraining
  ([[schwarzer2021pretraining#C10]]).
- **Not found.** No claim pretrains with PPO on other games and continues with PPO on a new one (queries
  above; the nearest are new levels of the same games, [[nichol2018gotta#C3]], and, outside games, new robot
  bodies and tasks, [[gupta2022metamorph#C10]]).

## Evidence

### Fine-tuning from recorded data on a held-out game

| Study | New-game training | Compared with | Result |
|---|---|---|---|
| DT, 41 Atari games, 5 held out | Offline, 1% of the game's replay | CQL from scratch | Every pretraining method beat it, DT most ([[lee2022multigame#C6]]) |
| Scaled QL, 40 games, 5 held out | Offline, 1% of the game's replay | Same method from scratch | 45% better on average ([[kumar2023diverse#C12]]) |
| JOWA, 15 games, 5 held out | Offline, 5k expert transitions | Same model from scratch | 0.647 against 0.196 mean DQN-normalised score ([[cheng2025jointly#C4]]) |
| NitroGen, one gamepad game held out | Behaviour cloning, 60-240 h video | Same model from scratch | 53.0/65.6/81.0% against 48.1/57.8/76.0% on a roguelike ([[magne2026nitrogen#C13]]) |

- What transferred mattered: CPC and BERT pretraining fine-tuned worse than DT ([[lee2022multigame#C7]]),
  and CPC and masked-autoencoder pretraining did poorly on average ([[kumar2023diverse#C13]]).
- After fine-tuning, bigger models scored higher on held-out games for DT ([[lee2022multigame#C4]]) and, by
  IQM though not by median, for JOWA ([[cheng2025jointly#C5]]), but not consistently for CQL
  ([[lee2022multigame#C4]]).

### Compatibility: offline gain on a held-out game

Statement (**conjecture**, also within Atari and offline fine-tuning, while the S3 rows are open):
pretraining on other games makes a new game cheaper to learn than from scratch.

Assume:
- S1: the new game is not an Atari 2600 game and its action set is its own
- S2: the new game is learned online with PPO from its reward
- S3: the from-scratch arm is the same learner with the same new-game budget, over several seeds

| Claim | Assumptions |
|---|---|
| [[lee2022multigame#C6]] | [[lee2022multigame#A1]], [[lee2022multigame#A2]], [[lee2022multigame#A3]], [[lee2022multigame#A4]], [[lee2022multigame#A5]], [[lee2022multigame#A6]], [[lee2022multigame#A7]], [[lee2022multigame#A8]], [[lee2022multigame#A9]], [[lee2022multigame#A10]], [[lee2022multigame#A11]], [[lee2022multigame#A12]], [[lee2022multigame#A13]], [[lee2022multigame#A14]], [[lee2022multigame#A16]], [[lee2022multigame#A17]] |
| [[kumar2023diverse#C12]] | [[kumar2023diverse#A1]], [[kumar2023diverse#A4]], [[kumar2023diverse#A5]], [[kumar2023diverse#A6]] |
| [[cheng2025jointly#C4]] | [[cheng2025jointly#A1]], [[cheng2025jointly#A3]], [[cheng2025jointly#A9]], [[cheng2025jointly#A10]] |

Union: S1, S2, S3, [[lee2022multigame#A1]], [[lee2022multigame#A2]], [[lee2022multigame#A3]], [[lee2022multigame#A4]], [[lee2022multigame#A5]], [[lee2022multigame#A6]], [[lee2022multigame#A7]], [[lee2022multigame#A8]], [[lee2022multigame#A9]], [[lee2022multigame#A10]], [[lee2022multigame#A11]], [[lee2022multigame#A12]], [[lee2022multigame#A13]], [[lee2022multigame#A14]], [[lee2022multigame#A16]], [[lee2022multigame#A17]], [[kumar2023diverse#A1]], [[kumar2023diverse#A4]], [[kumar2023diverse#A5]], [[kumar2023diverse#A6]], [[cheng2025jointly#A1]], [[cheng2025jointly#A3]], [[cheng2025jointly#A9]], [[cheng2025jointly#A10]]

| Pair | Status | Gap | What would close it |
|---|---|---|---|
| [[lee2022multigame#A1]] / S1 | conflicts | All games share Atari's 18 actions | experiment: transfer to a game outside the source console |
| [[kumar2023diverse#A1]] / S1 | conflicts | Atari replay only | experiment: the same as above |
| [[cheng2025jointly#A1]] / S1 | conflicts | Atari with 18 actions only | experiment: the same as above |
| [[lee2022multigame#A12]] / S2 | conflicts | Offline fine-tuning | experiment: PPO from pretrained weights against PPO from scratch |
| [[kumar2023diverse#A6]] / S2 | conflicts | Offline fine-tuning | experiment: the same as above |
| [[cheng2025jointly#A3]] / S2 | conflicts | Offline fine-tuning on expert data | experiment: the same as above |
| [[lee2022multigame#A14]] / S3 | conflicts | The from-scratch arm is CQL, not DT | experiment: DT from scratch on the same 1% |
| [[lee2022multigame#A10]] / S3 | conflicts | One training seed | experiment: repeat with several seeds |
| [[kumar2023diverse#A6]] / S3 | unverified | The claim records no seed count | experiment: repeat with several seeds |
| [[cheng2025jointly#A9]] / S3 | unverified | Seed counts not stated | experiment: repeat with several seeds |

### Online learning on the new game

- DQN initialised from a network that imitated experts on 13 games was clearly faster on Breakout, Star
  Gunner and Video Pinball ([[parisotto2016actor#C7]]); on Krull and Road Runner it gained early but not much
  overall, Gopher showed no significant benefit and Robotank was worse ([[parisotto2016actor#C9]]).
- At 10M frames, random against policy-imitation initialisation: Breakout 258.7 against 311.3, Video Pinball
  11893 against 123337, Gopher 1539 against 1142, Robotank 34.04 against 23.02
  ([[parisotto2016actor#C8]]).
- Adding feature imitation helped Star Gunner much more but could hurt elsewhere
  ([[parisotto2016actor#C10]]). Training longer on the source games hurt transfer
  ([[parisotto2016actor#C11]]).
- On new modes of games already in training, pretrained scaled QL beat scaled QL from scratch within 3M
  frames, over 2 runs ([[kumar2023diverse#C15]]); on the new game SpaceInvaders no pretrained representation worked well
  ([[kumar2023diverse#C16]]).
- On Sonic, joint PPO pretraining on training levels scored about twice PPO from scratch on test levels
  ([[nichol2018gotta#C3]]), but not much more than the best from-scratch method
  ([[nichol2018gotta#C4]]).
- A frozen encoder trained on seven Atari games lost most of its performance on the eighth in most games,
  while still beating a frozen random encoder ([[stooke2021decoupling#C7]]).
- Outside games, positive: a PPO-pretrained body-general policy fine-tuned on new bodies and tasks was 2-3x
  more sample-efficient than from scratch ([[gupta2022metamorph#C10]], [[gupta2022metamorph#A8]]), and a
  19M TD-MPC2 agent from 70 tasks scored 47.0 against 24.0 from scratch on 10 held-out tasks at 20k steps,
  with little or no gain on some ([[hansen2024tdmpc2#C4]]).

### Other games' frames for a game's own encoder

- With the target game's own frames in both arms, adding frames from similar games before fine-tuning lowered
  most scores. In the space-shooter group, Assault went from 738.5 to 554.1 and Demon Attack from 1171.8 to
  695.0 ([[schwarzer2021pretraining#C10]], [[schwarzer2021pretraining#A6]]). No arm without pretraining is
  compared here.

### When the new game is a variant of one already learned

- A DQN from the default mode scored far below from-scratch training on most other modes in zero-shot play
  ([[farebrother2020generalization#C1]]). Fine-tuning a regularised network mostly beat scratch
  ([[farebrother2020generalization#C9]]); fine-tuning an unregularised one was mixed
  ([[farebrother2020generalization#C10]]).

### How the pretrained network is continued (same game, not transfer)

- Naive fine-tuning lost much of a pretrained encoder's value; reduced learning rates did far better, and a
  frozen encoder also beat naive fine-tuning ([[schwarzer2021pretraining#C8]]).
- In Minecraft, RL from scratch failed where RL from a video-pretrained model worked
  ([[baker2022video#C8]]), and without a KL term to that model later skills were lost
  ([[baker2022video#C11]]).
- Also in Minecraft, from recorded play rather than RL: goal-conditioned cloning fine-tuned from VPT beat a
  random start after 100M frames; the latter collected dirt fairly well but could not find and chop trees
  ([[lifshitz2023steve1#C7]]). VPT had been pretrained on a large corpus of the same game
  ([[lifshitz2023steve1#A1]]).

### Our results

Our own second-game runs have not been run; this part is reserved for them. One earlier zero-shot test
(`2026-11-29-jowa-mspacman-borrow`): on MsPacman, held out from JOWA-150M, Berzerk's task embedding
scored 250 points above MsPacman's untrained one under the same action mask, and 138 above random play with
all actions allowed (32 episodes per arm; at most about 0.02 DQN-normalised). It measures no learning cost.

## Conflicts

- **Other games' frames.** [[schwarzer2021pretraining#C10]] finds that adding them mostly lowers scores, while
  [[lee2022multigame#C6]] and [[kumar2023diverse#C12]] find pretraining helps. The comparisons differ first:
  the former's baseline is pretraining on the target game itself, the latter two's is learning from scratch,
  so these don't contradict each other. The settings differ too (an encoder from a few similar games and
  online fine-tuning, [[schwarzer2021pretraining#A6]], against large models from about 40 games and offline
  fine-tuning).
- **Boxing.** [[reed2022generalist#C11]] has no pretraining help, against the Atari gains above. Gato is
  imitation only on control, vision and language data ([[reed2022generalist#A5]],
  [[reed2022generalist#A12]]); the authors' visual-distance explanation is a hypothesis. The same experiment
  has pretraining help on held-out cartpole, assembly and DM Lab tasks ([[reed2022generalist#C9]],
  [[reed2022generalist#C10]]).
- **Robotank.** Negative transfer with online DQN ([[parisotto2016actor#C9]]), but JOWA scores 25.0
  pretrained against 11.0 from scratch offline ([[cheng2025jointly#C18]]). Method, source games and data all
  differ.
- **Offline against online.** One paper reports positive transfer from offline Q-learning pretraining, in
  contrast to negative transfer in mostly online multi-game Atari work ([[kumar2023diverse#C14]]); its own
  online test on SpaceInvaders failed ([[kumar2023diverse#C16]]). Outside games, online fine-tuning gained
  ([[gupta2022metamorph#C10]], [[hansen2024tdmpc2#C4]]).
- **Frozen encoders.** One transfers to held-out DMControl tasks ([[stooke2021decoupling#C6]]) and mostly
  fails on a held-out Atari game ([[stooke2021decoupling#C7]]).
- **Which learner scales** (noted as contradicting in the notes): [[lee2022multigame#C5]] blames TD methods
  for poor scaling, [[kumar2023diverse#C6]] blames the IMPALA architecture and gets scaling with ResNets.

## Gaps

- experiment: PPO from weights pretrained on other games against PPO from scratch on one new game, equal
  steps, several seeds.
- experiment: transfer between shooters of the same genre against learning from scratch, with PPO; the
  space-shooter result above compares only with same-game pretraining.
- experiment: which part to carry over (encoder, memory or heads) and whether a lower learning rate or a KL
  term protects it when the source is other games.
- paper: how the held-out gain grows with the number and similarity of source games, with the learner fixed.
- paper: on-policy RL pretrained on several whole games and continued on an unseen one.

## What it means for us

Pretraining on other games is not yet a reason to expect a cheaper new game for a PPO agent: in games the
clear gains are offline or imitation fine-tuning, online results are mixed and sometimes negative, and none of this is
tested in our setting. A second-game test therefore needs a from-scratch arm with the same budget, and if it
starts PPO from pretrained weights, the same-game evidence suggests protecting them, also untested for us.

<!-- kb:written-against
baker2022video status=read tldr=2cbf9f76 related=46c42b98 limitations=87e5abff experiments=d789759b C1=1989db9c C2=c5d92d94 C3=bc64ab92 C4=f0a146a9 C5=05f75a04 C6=2188f63f C7=854c7981 C8=6e14a6ba C9=032c756a C10=c599a2e0 C11=0107d45e C12=3b567943 C13=af9f79b7 C14=79b166d5 C15=aa818590 C16=8d6cc0e2 C17=84e9c3b9 C18=ef0663c4 C19=940a20f2 C20=7b709d2d C21=2992ec34 A1=4c317773 A2=5e38cec8 A3=57abd26f A4=fa48e9b1 A5=331d834f A6=176a1d5c A7=31f53d13 A8=2d57de0f A9=c428774e A10=ff35d401 A11=bd37a382 A12=3f80c2e5 A13=de95212e A14=5330ace1 A15=96a5f1d2 A16=af71865e A17=64fc9915 A18=af4cbec0 A19=cf8588b8 A20=61025a48 A21=c8158222 A22=7a29fe0e A23=80cb2e30 A24=3c23781d A25=8a12cf31
cheng2025jointly status=read tldr=62e4eaf7 related=bdb765a0 limitations=6d0fc605 experiments=4157f839 C1=53a73861 C2=0d5bc397 C3=b8b2e7fe C4=e7928543 C5=f50e6471 C6=d532b048 C7=81a9bac8 C8=33877c1c C9=8597fe28 C10=4d814b65 C11=1d230607 C12=ea30f853 C13=cbbc7ba8 C14=346af677 C15=452d6c05 C16=4467e107 C17=63735c3a C18=8f8d83cd C19=7affe617 C20=b6f42eb8 C21=5a05e2d1 A1=12a7d90c A2=d0196a85 A3=f4518278 A4=d771a13d A5=db5a348c A6=4e07f1e5 A7=3b0524d8 A8=25214b3c A9=556c5b6b A10=52d2334e A11=a157b2cb
farebrother2020generalization status=read tldr=22c4f637 related=a025e911 limitations=2a4b874a experiments=d789759b C1=1f7406fb C2=c6a80161 C3=762942d5 C4=1b4c4625 C5=b6612c4a C6=523ac159 C7=6b447907 C8=a68be2db C9=6516d5d6 C10=d8e5523b C11=7d5b98cf C12=4e6d27e7 C13=cf2bd594 C14=6818947a A1=0852ea3e A2=8ab43729 A3=aebcdc8f A4=32333f45 A5=68e68a08
gupta2022metamorph status=read tldr=e490d044 related=54f4ea02 limitations=2f649b3b experiments=d789759b C1=96811324 C2=eb23c383 C3=05e76853 C4=d7785b96 C5=e58b21aa C6=1f90ab03 C7=c048e174 C8=5ce53efb C9=870804b3 C10=c8a1a062 C11=1c7e0153 C12=e5c42a41 C13=cb3dfcbf C14=5ffeb861 C15=3723b81d C16=3d3b6e65 C17=58ec66eb A1=8af27315 A2=a7180f8d A3=7822e9cf A4=4c33a062 A5=53a00fd2 A6=5e1c2af1 A7=862d15de A8=a690883d A9=d184974e A10=efaf2786 A11=0e84ee23 A12=724ae064 A13=28a9e4df A14=1195f9b3 A15=8020c7d4
hansen2024tdmpc2 status=read tldr=e89c42ba related=b43277a6 limitations=4336dab5 experiments=d789759b C1=d3cbf453 C2=80f3ff92 C3=68566495 C4=e9abd5d6 C5=a5996850 C6=e6463c38 C7=980a8134 C8=8bb77133 C9=1997b32d C10=71843a77 C11=0b0cd9b6 C12=29cc4ed4 A1=42031f2d A2=8f821082 A3=6f4cc8df A4=ff784bc7 A5=b5d014ce A6=f7750ed0 A7=07707ca2
kumar2023diverse status=read tldr=9338614e related=60af74cf limitations=8a1485f2 experiments=d789759b C1=f648817a C2=d4f01d05 C3=029cfeb9 C4=51e3b14f C5=4d3caad6 C6=3b78e18e C7=1cd7232e C8=193644c2 C9=11a8183a C10=59a73a12 C11=3a3048fd C12=60814270 C13=fcdc3ca8 C14=94d51ee5 C15=0b3278a5 C16=ee2085a0 C17=3777f35c A1=52f738f5 A2=eda4f623 A3=c2705674 A4=b11b2540 A5=43b3bc71 A6=6576714e A7=b37bb743
lee2022multigame status=read tldr=92d613cf related=7a4df4ee limitations=c277abe3 experiments=d789759b C1=54a7bd99 C2=0fc62ac9 C3=77578f28 C4=0cd0ad6c C5=788cafb1 C6=653b49f7 C7=7c07371b C8=98d8d602 C9=3698ca2e C10=5ca83973 C11=7a768872 C12=2ae72c16 C13=c222cf00 C14=c92973c8 C15=0c208fe2 C16=4fd9a608 C17=92d80798 C18=d11e7482 C19=067d7661 C20=05172b75 C21=1f182577 C22=e8f61fc0 C23=d444066e A1=3ec6033d A2=dcecab2d A3=aaaa1f51 A4=62243a99 A5=d068cf12 A6=dde96dc3 A7=3d69eae2 A8=f69a2baa A9=97559a2b A10=f2075d48 A11=c6e3fa9b A12=10339e86 A13=591accdf A14=91db8b8d A15=b5a27f16 A16=679399fb A17=8cd585ca
lifshitz2023steve1 status=read tldr=8e8469b2 related=cb97e38d limitations=8d3a1d3c experiments=d789759b C1=70772cbc C2=d19e13a2 C3=df734dd2 C4=01cad1ca C5=b93ddeee C6=59c3d711 C7=754932c5 C8=22ab886c C9=c7baec21 C10=053160d3 C11=51c0e558 C12=97e8aa4b C13=3e3af484 C14=a89ea69e C15=45c9e7f1 C16=08af80ef A1=39bab397 A2=7913b961 A3=a83a874f A4=7de8a9cc A5=bd68f05b
magne2026nitrogen status=read tldr=69c50aa6 related=0b005bd1 limitations=822f99c0 experiments=cecb246a C1=1975dab3 C2=ac97e803 C3=150fb447 C4=4e85ff49 C5=a07c5a2d C6=d080a872 C7=5ed71a9f C8=9e841021 C9=b842fd49 C10=5dc40093 C11=6a5c759a C12=edaf747d C13=110f86b3 C14=3e9266cd C15=6112fc91 C16=ffe9313f C17=8b739ea7 C18=28ada93d A1=330b83e4 A2=d066f331 A3=8f73a006 A4=156ad5a0 A5=43c5fb52 A6=d26307b3 A7=f49dfc2c A8=34be3394 A9=6b7f6e89 A10=956add2d A11=ab3a1f71 A12=2dbe9144 A13=2f31db2a A14=cd92b436 A15=3c530d5c A16=eaab35e5 A17=50de5f4e A18=a1878b31 A19=665fc979 A20=fdf926af A21=c4c2e95f
nichol2018gotta status=read tldr=57cb17e5 related=cdd90811 limitations=41e9e260 experiments=d789759b C1=61a9669d C2=365a321c C3=e7f6f5e0 C4=f56f5482 C5=9f93bcdf C6=5bff712c C7=0fbda80a C8=71ed4448 A1=782711bf A2=0691887a A3=bf0dbaff A4=ebec6054
parisotto2016actor status=read tldr=8407b24a related=cf618c9b limitations=c0906a12 experiments=d789759b C1=96aa600b C2=194441fc C3=f3eb3753 C4=3cf3af61 C5=2fb5ac2e C6=160b57b5 C7=975aeac2 C8=284de76e C9=53415fb7 C10=c1eb889c C11=02fe0db8 C12=5fdf90f5 C13=311fc861 C14=f492d573 A1=8a0f542c A2=e91b7d6d A3=14cacf26 A4=0c1e2ea0 A5=f8411f55 A6=10e3337d A7=aff1945d A8=b646a0b3
reed2022generalist status=read tldr=c0d18e05 related=6d5789c2 limitations=424a23b4 experiments=d789759b C1=97049e3f C2=859f65a6 C3=b95f9699 C4=cece7143 C5=34cd7e5e C6=2927a2b8 C7=3e9f1a4e C8=c1205baf C9=87d86315 C10=5f1e99e5 C11=4390b9ce C12=c083c23b C13=79e8feec C14=27edbd0d C15=e33cf047 C16=9d57a6eb C17=8df2537d C18=121bfba9 C19=77cd2e16 C20=c596c60c C21=11ac8992 C22=2f2795e5 C23=3e5b81f5 C24=3ff32693 A1=ea2021d9 A2=dd938d4b A3=43c6c3da A4=92ec8940 A5=466ae520 A6=6f5d60c2 A7=907e1eaa A8=8198e4d4 A9=b7a58e7c A10=55ec1684 A11=85f16239 A12=cf0ff99a A13=6295c9e9 A14=956c65f1 A15=4f5d1e33 A16=e806c8b6 A17=ff22b534 A18=84a3113c A19=45c4343b A20=e7514b9a A21=bf3d6abc A22=17cdde39 A23=a25295cb A24=74f87b80 A25=f316a824 A26=21ab9e08 A27=f843591c A28=d3c8e545 A29=2d508eb4 A30=c2d701e6
schwarzer2021pretraining status=read tldr=0350398b related=37fc2900 limitations=1ba88fbf experiments=d789759b C1=61cce867 C2=210d8232 C3=c582fe3f C4=0223c8da C5=9d9cb59c C6=feb5c950 C7=2f9c4d7e C8=40f626f6 C9=e68f3edf C10=e82d49cc C11=436ee5b7 A1=499d9712 A2=71b96e07 A3=7e58781e A4=85b0e019 A5=a027412f A6=dc7f3549 A7=72c68d91
stooke2021decoupling status=read tldr=4ef40f0e related=276d2f2e limitations=a4df8615 experiments=d789759b C1=cff1c8a5 C2=2a4b2b41 C3=57fa05c8 C4=5666d998 C5=a146d5d0 C6=1968080e C7=a8727a67 C8=33c421f3 C9=4454ebf4 C10=72341cd4 C11=1b295101 C12=8fdebc90 C13=3b30da4b A1=23dc8ce1 A2=35b89834 A3=0f4d2109 A4=c4a0bb25 A5=1e684c88 A6=5f311144 A7=87c9b0ae
2026-11-29-jowa-mspacman-borrow status=done plan=2c28e61c results=fc31f4ad
query "pretraining on other games new game fine-tune": baker2022video caron2021emerging cheng2025jointly gong2023contrastive guu2020realm hansen2023pretraining he2021masked kumar2023diverse lee2022multigame lifshitz2023steve1 liu2022convnet magne2026nitrogen nichol2018gotta reed2022generalist schwarzer2021pretraining
query "held-out game negative transfer from pretraining": cheng2025jointly colombo2026decodable devin2016modular kumar2023diverse lee2022multigame machado2018revisiting magne2026nitrogen parisotto2016actor reed2022generalist stooke2021decoupling
query "online fine-tuning pretrained agent new game from scratch": baker2022video campos2021behavior farebrother2020generalization gupta2022metamorph hansen2024tdmpc2 hejna2020morphological kumar2022finetuning kumar2023diverse lee2022multigame lifshitz2023steve1 liu2019rethinking magne2026nitrogen reed2022generalist schwarzer2021pretraining tuyls2024scaling wortsman2022robust
-->
