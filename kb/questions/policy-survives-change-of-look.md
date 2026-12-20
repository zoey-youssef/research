---
id: policy-survives-change-of-look
title: What keeps a pixel policy working when colours, backgrounds or art change?
areas: [generalization, representation-learning]
queries: [data augmentation generalisation to unseen visual backgrounds colours reinforcement learning, frozen pretrained encoder visual distribution shift control policy, invariant representation ignores style across environments policy, transfer to a different game with new visuals pixels policy]
updated: 2026-12-19
---

# What keeps a pixel policy working when colours, backgrounds or art change?

## Question

Which keeps a policy that acts from pixels working when the look changes: augmentation, a frozen
pretrained encoder, or training the encoder to ignore style? Our setting: PPO on a 2D shoot-'em-up,
from stacked frames or with an LSTM, kick-started by imitating recorded human play, and asked to
keep playing when the same game looks different, or to move to another game.

## Short answer

- **Augmentation** has the broadest support inside one task: it helps on unseen colours and backgrounds
  ([[lee2020randomization#C1]], [[hansen2021stabilizing#C5]], [[hansen2023pretraining#C11]]). The winner
  on unseen CoinRun backgrounds fell below plain PPO on new Procgen levels
  ([[raileanu2021automatic#C4]]), no augmentation is best everywhere ([[raileanu2021automatic#C9]]), and
  putting it straight into PPO's policy loss can hurt ([[raileanu2021automatic#C2]]).
- **A frozen encoder** is disputed. Three frozen encoders lost to augmented training from scratch, under
  cloning and off-policy RL ([[hansen2023pretraining#C4]], [[hansen2023pretraining#C5]]); one frozen
  early-layer ResNet, with augmented inputs on some benchmarks, beat augmentation methods on hard video
  backgrounds ([[yuan2022pretrained#C1]], [[yuan2022pretrained#A5]]).
- **A consistency loss** across augmented views has within-task evidence: in PPO it beat naive
  augmentation on new Procgen levels ([[raileanu2021automatic#C5]]) and did better than PPO while
  learning with video backgrounds ([[raileanu2021automatic#C12]]). A feature-matching loss added little,
  within one standard deviation ([[lee2020randomization#C2]]).
- **Adversarial matching of features** between domains is mixed: it was essential in pixel imitation
  across camera and colour changes ([[stadie2017thirdperson#C4]]) but can raise target error
  ([[zhao2019invariant#C2]]).
- **Between games**, no claim here isolates the look: rules change too, and results are mixed
  ([[simateam2024instructable#C8]], [[stooke2021decoupling#C7]], [[reed2022generalist#C11]]).

## Evidence

"Unseen" below means unseen in training, inside the same task or game unless it says otherwise.

### How much a change of look costs

- Recolouring Breakout takes a PPO pixel agent from 391 to 4, while some agents fed objects read from
  the game's memory hold ([[delfosse2025intelligence#C9]], [[delfosse2025intelligence#A6]]).
- ImageNet features predict which of 10 games a screenshot is from at nearly 100%
  ([[kline2025gameinvariant#C1]]): frozen general features can carry the look.

### Augmentation

- PPO on CoinRun, unseen backgrounds: plain 34.6%, colour jitter 43.1%, a random convolution re-drawn
  during training 76.7% ([[lee2020randomization#C1]]); it assumes objects aren't told apart by colour or
  texture alone ([[lee2020randomization#A2]]). On 500 CoinRun levels, tested on new levels with unseen
  background, ground, player and obstacle themes, it reaches 58.7% against cutout's 39.8%
  ([[lee2020randomization#C5]]). On DeepMind Lab and block lifting, trained in one environment, it beat
  all baselines in unseen ones ([[lee2020randomization#C6]]), and PPO with domain randomisation over 16
  or 25 environments ([[lee2020randomization#C10]]).
- Procgen held-out levels (new layouts as well as new looks): a bandit that picks the augmentation for
  PPO with invariance losses scores 139.7 (PPO = 100); the random-convolution method above scores 78.0
  mean and 91.6 median ([[raileanu2021automatic#C3]], [[raileanu2021automatic#C4]]). No single
  augmentation is best ([[raileanu2021automatic#C9]]).
- Naive augmentation inside PPO's policy objective is unsound ([[raileanu2021automatic#C1]]), and with
  grayscale or random convolution did much worse than PPO on three games
  ([[raileanu2021automatic#C2]]).
- Off-policy control: SVEA, which keeps strong augmentation out of the bootstrap target, beat earlier
  methods on random colours on 5 of 5 DMControl tasks and on natural video on 4 of 5
  ([[hansen2021stabilizing#C5]], [[hansen2021stabilizing#C6]]). Augmenting the target too scored
  605±148 against 760±145 on walker walk, overlapping spreads ([[hansen2021stabilizing#C10]]), and the
  choice of augmentation changes test return strongly ([[hansen2021stabilizing#C11]]).

### A frozen pretrained encoder

Against it:

- BC, random colours and video backgrounds: augmented training from scratch 53 and 33, best of three
  frozen encoders 37 and 9 ([[hansen2023pretraining#C4]]). Either of two strong augmentations beat the
  best frozen one ([[hansen2023pretraining#C11]]).
- Off-policy RL, with colour jitter on the frozen encoders' inputs: best frozen 61 and 12, augmented
  training from scratch 80 and 44; jitter gained little ([[hansen2023pretraining#C5]]).
- A ResNet method (RRL) re-run under the same learner as the next group barely generalises
  ([[yuan2022pretrained#C13]]).

For it (PIE-G: frozen ImageNet ResNet, second layer, batch-norm statistics still updating, DrQ-v2):

- Ahead of the best augmentation method on video-hard backgrounds on all 6 tasks, 55% on average
  ([[yuan2022pretrained#C1]]); ahead or level on unseen textures and weather
  ([[yuan2022pretrained#C5]], [[yuan2022pretrained#C4]]) and on deformed object shapes
  ([[yuan2022pretrained#C6]]).
- Better or comparable in "9 of 10" jittered-colour settings, as the paper counts them, but behind on
  cartpole swingup, 749 vs 837 ([[yuan2022pretrained#C3]]); on easy video backgrounds also well behind on
  two tasks, 587 vs 782 and 287 vs 366 ([[yuan2022pretrained#C2]]).
- Layer 4 is much worse than layer 2 ([[yuan2022pretrained#C8]]); updating batch norm helps
  ([[yuan2022pretrained#C9]]).

Related:

- Even with a frozen encoder, RL on DMControl needed augmentation, though that test changed no look
  ([[stooke2021decoupling#C9]]).
- A frozen self-supervised encoder keeps its score on Cheetah-Run, one of three tasks tested, when the
  background colour channels are reversed ([[liu2025prototypes#C6]]), with pretraining on the same
  renderer ([[liu2025prototypes#A14]]).

### Training the encoder to ignore style

- DrAC, PPO with policy and value invariance losses instead of augmented training data: with each game's
  best augmentation, picked on the test levels ([[raileanu2021automatic#A7]]), 138.1 against naive
  augmentation's 131.3 on new Procgen levels ([[raileanu2021automatic#C5]]).
- On four DMControl tasks with natural-video backgrounds, PPO from stacked frames: its bandit version ends
  above PPO and naive augmentation at 1M steps ([[raileanu2021automatic#C12]]). The note says no held-out
  videos are described, so this is learning under distraction, not transfer.
- Its policies differ less between two background themes of one layout than with naive augmentation or
  plain PPO ([[raileanu2021automatic#C11]]).
- A loss matching clean and randomised features raises unseen CoinRun success from 76.7 to 78.1 and seen
  from 95.0 to 100 ([[lee2020randomization#C2]]); the note puts the unseen gain within one standard
  deviation over 3 runs.
- A different idea, a bisimulation metric (latent distances follow reward and dynamics, not agreement
  between views), learns under natural-video backgrounds better than reconstruction and contrastive
  baselines on the 3 tasks shown ([[zhang2021invariant#C7]]); trained on simple distractors and tested on
  video, one task, it matched itself trained on video ([[zhang2021invariant#C9]]). It assumes what changes
  affects neither reward nor dynamics ([[zhang2021invariant#A7]]).
- Imitation from pixels with RL across camera angle, colour and arm length: adversarial domain confusion
  was essential on all three MuJoCo tasks ([[stadie2017thirdperson#C4]]); too strong a weight destroys
  information ([[stadie2017thirdperson#C6]]), and one larger camera change failed
  ([[stadie2017thirdperson#C11]]).
- Contrastive plus domain-adversarial fine-tuning drops a game classifier from nearly 100% to 10-15% on
  screenshots of 10 games ([[kline2025gameinvariant#C2]]), with no held-out game or control task
  ([[kline2025gameinvariant#A4]]).
- Matching feature distributions can raise target error: a worked example
  ([[zhao2019invariant#C2]]), shifted label proportions ([[arjovsky2020invariant#C14]]), and on digits
  with classes removed from the target, DANN helping at small label shift but ending no better than
  source-only training ([[johansson2019support#C13]]).
- In image domain generalisation, a tuned plain learner roughly matches DANN, IRM and the rest
  ([[gulrajani2021search#C3]], [[gulrajani2021search#C4]]).

### Moves between games

- Zero-shot: a language-instructed agent cloned from human play in 3D games, tested on the held-out one,
  almost always beats its no-language ablation, with the aggregate a little under an agent trained on that
  game ([[simateam2024instructable#C8]], [[simateam2024instructable#A7]],
  [[simateam2024instructable#A3]]). Generic skills carry over, game-specific ones less
  ([[simateam2024instructable#C9]]). On Goat Simulator 3, whose data never tuned its visual encoders, it
  is comparable to the specialist, so the visual parts alone don't drive transfer
  ([[simateam2024instructable#C10]]).
- A frozen encoder pretrained on seven Atari games loses most of the performance on the eighth in most
  games, while still beating a random one ([[stooke2021decoupling#C7]]).
- With fine-tuning on the new game's data, multi-game pretraining beats learning from that data alone on
  5 held-out Atari games in aggregate ([[lee2022multigame#C6]], [[kumar2023diverse#C12]]) and on a
  held-out roguelike ([[magne2026nitrogen#C13]]).
- It did not beat a random start on Atari Boxing ([[reed2022generalist#C11]]). Reward-free pretraining on
  other, similar games mostly did worse than pretraining on the new game's own frames
  ([[schwarzer2021pretraining#C10]]).
- Readouts of latent actions drop on 39 games the probe never saw ([[colombo2026decodable#C7]]); that
  is a probe, not a policy.
- Changed versions of one Atari game (ALE modes) already break DQN zero-shot, but they change play as
  well as look ([[farebrother2020generalization#C1]], [[farebrother2020generalization#C2]]); regularised
  then fine-tuned networks recover on most ([[farebrother2020generalization#C9]]).

## Conflicts

- [[lee2020randomization#C1]] against [[raileanu2021automatic#C4]]: the random-convolution method is far
  above PPO on unseen backgrounds and below it on Procgen's test levels. The splits differ: the same level
  with new backgrounds against new levels of each game.
- [[hansen2023pretraining#C4]] against [[yuan2022pretrained#C1]], recorded as a contradiction, and
  [[hansen2023pretraining#C3]] against [[yuan2022pretrained#C7]] on training score. The setups differ:
  encoders (PVR, MVP, R3M against ImageNet ResNet layer 2), batch norm that keeps adapting, augmented
  actor and critic inputs ([[yuan2022pretrained#A5]]), and for C4 behaviour cloning rather than RL
  ([[hansen2023pretraining#C11]]). The last is not the whole story, since
  [[hansen2023pretraining#C5]] is off-policy RL. Layer and batch norm have ablations
  ([[yuan2022pretrained#C8]], [[yuan2022pretrained#C9]]); no note runs both recipes under one protocol.
- [[hansen2023pretraining#C1]] against [[parisi2022pvr#C1]] (frozen beats scratch), recorded as a
  contradiction: the latter's scratch baseline had no augmentation ([[parisi2022pvr#A8]]). Both are
  without a look change.
- Fine-tuning: it lowered generalisation in [[yuan2022pretrained#C10]] and accuracy under shift in image
  classification ([[kumar2022finetuning#C1]]), but helped on new game versions when the fine-tuning used
  data from them ([[farebrother2020generalization#C9]]). Zero-shot and adapting are different questions.
- [[arjovsky2020invariant#C14]], [[zhao2019invariant#C2]] and [[johansson2019support#C13]] each contradict
  the reasoning or results behind domain-adversarial matching. In its favour: MNIST to MNIST-M accuracy
  .5225 source-only against .7666 ([[ganin2016domain#C9]]), text sentiment across product types
  ([[ganin2016domain#C6]]) and pixel imitation ([[stadie2017thirdperson#C4]]). Label shift or a
  constructed example drives the counterexamples; whether two looks of one game shift the labels depends
  on how the data is collected.
- [[kumar2023diverse#C12]] and [[lee2022multigame#C6]] agree here; their notes conflict only on how offline
  Q-learning scales.

## Gaps

- experiment: a policy trained on one look and tested zero-shot on another of the same game with
  identical rules, on 2D sprite art. The nearest are recolourings ([[delfosse2025intelligence#C9]]) and
  CoinRun backgrounds ([[lee2020randomization#C1]]).
- experiment: augmentation, a frozen early-layer encoder and a consistency loss compared under one
  learner and one look change, with PPO.
- paper: a recurrent policy under a look change on a 2D game, or one started by imitation and continued
  with PPO. Block lifting used a CNN-LSTM with PPO on a robot task (the note's Method outline;
  [[lee2020randomization#C6]]).
- paper: replaced art with the levels held fixed. Large-scale CoinRun holds out sprite themes but changes
  levels too ([[lee2020randomization#C5]]).
- experiment: a move to another game where the look and the rules are varied separately.

## What it means for us

All of this is untested for a PPO pixel shooter. The nearest single method is DrAC, which keeps the clean
view and adds a consistency loss ([[raileanu2021automatic#C5]], [[raileanu2021automatic#C12]]), with an
augmentation that leaves policy and value unchanged ([[raileanu2021automatic#A1]]), so not one that hides
colours play depends on; a frozen early-layer encoder is a separate arm
([[yuan2022pretrained#C1]], against [[hansen2023pretraining#C5]]). None of it says a policy will carry
to another game's art.

<!-- kb:written-against
arjovsky2020invariant status=read tldr=f2c4b23d related=1e2a3cdb limitations=70e439ea experiments=d789759b C1=ba7e3981 C2=71daf5f2 C3=971bdbc0 C4=1036d7b6 C5=dbf983e5 C6=2216986a C7=58e7663e C8=5950fd0e C9=e5abe8b2 C10=c3473c77 C11=99025abb C12=ee4c0450 C13=294989f1 C14=077ea556 C15=b397bb58 C16=07745786 A1=16eb2be7 A2=53052af4 A3=297c0934 A4=70147403 A5=929748e2 A6=01db1328 A7=1a117fd6 A8=5feab242 A9=9672ca21
colombo2026decodable status=read tldr=df9afff4 related=742aeedb limitations=9467b34c experiments=d789759b C1=6c795bcc C2=71314b53 C3=e5b35b3e C4=7dec0b8e C5=45e1c3bf C6=19e7c90b C7=14717d71 C8=65e42eed C9=d9186e20 C10=58d0a10a C11=21a655fe C12=8f5226f0 C13=518f8856 C14=e60adc30 A1=193df341 A2=8dfd827b A3=c174718b A4=099bccc0 A5=62f751c9 A6=29c2cdcc A7=c8249c3a
delfosse2025intelligence status=read tldr=067c3753 related=bf545046 limitations=33dc9bd0 experiments=e3c97dca C1=d19c217d C2=95187114 C3=bf37282e C4=4331be9f C5=560225e4 C6=5de0e4ce C7=0b5932ba C8=5c579ff5 C9=e2ac6b8b C10=e4a2f56d C11=5a2966a7 C12=cec1cb22 A1=a14bac0c A2=57530d3c A3=f9b0ec65 A4=27785c48 A5=0eb56d24 A6=21faf87d
farebrother2020generalization status=read tldr=22c4f637 related=a025e911 limitations=2a4b874a experiments=d789759b C1=1f7406fb C2=c6a80161 C3=762942d5 C4=1b4c4625 C5=b6612c4a C6=523ac159 C7=6b447907 C8=a68be2db C9=6516d5d6 C10=d8e5523b C11=7d5b98cf C12=4e6d27e7 C13=cf2bd594 C14=6818947a A1=0852ea3e A2=8ab43729 A3=aebcdc8f A4=32333f45 A5=68e68a08
ganin2016domain status=read tldr=7345e675 related=f7fdc004 limitations=d01f74d1 experiments=d789759b C1=d9ddaea9 C2=96d1e163 C3=b07e7359 C4=41f7e8da C5=30fb3bbc C6=8374eec9 C7=1bce023b C8=b1352d94 C9=efed2cdc C10=267f21d6 C11=651b315f C12=c849130c C13=171e9989 C14=fc8f5a28 C15=26e0305c C16=75b930a9 C17=be9cdaae C18=d276f66d C19=b8024dcc C20=aec22b9f C21=25c3beac A1=ebaa0fed A2=086a9616 A3=4ca13956 A4=5d9a8a33 A5=8d4021a3 A6=aff2189e A7=1d7f5cd6 A8=0f9bdfd4 A9=7daa8027 A10=4ae6d49a A11=3eb0e136 A12=4770b868 A13=5e84d354 A14=9b64cfa0 A15=a3c6926a A16=0b47cff6 A17=f2004f29 A18=a9c1d0dc A19=2f317d35 A20=87f77183 A21=e5d25119 A22=8d5ccfa6
gulrajani2021search status=read tldr=789eccbe related=5c670538 limitations=357a2745 experiments=d789759b C1=537d98d2 C2=ae4d3f9b C3=20408202 C4=0d12e0c8 C5=37f4bf6f C6=814ee090 C7=2f247206 C8=f2ea8808 C9=c1673f22 C10=ee3b6114 C11=79b9ddaf A1=f0ff3946 A2=d41dc262 A3=57b172f3 A4=aa2ae65b A5=71b05bf3 A6=90ec5512 A7=faf732d6
hansen2021stabilizing status=read tldr=752105c2 related=c702dca7 limitations=ce0a6f53 experiments=d789759b C1=3ab5c282 C2=fc8833d4 C3=b105307b C4=629a7597 C5=4958872e C6=49b8e29b C7=1f15f6e3 C8=8c93588e C9=dc2e5d1b C10=7e26b270 C11=14c55ceb C12=cf3a2fb5 C13=b65a1887 C14=8843ec6c C15=2ea0c521 C16=ec142f8b C17=ea4e43f3 A1=249dcdcc A2=b089ccf4 A3=4ce84e9c A4=182e083a A5=ac71d9b6 A6=d0cf7be1
hansen2023pretraining status=read tldr=e7bfcdbf related=d3ee69d1 limitations=f4bb3800 experiments=d789759b C1=405e965b C2=4cd8fdf6 C3=307910c9 C4=1ad21161 C5=1cb6bf0f C6=4fa9cc1c C7=62a96e96 C8=9593a63f C9=45615600 C10=1c13fece C11=f8bf7eee C12=067cba5a A1=1b7c604b A2=0bdf7054 A3=9f972ef2 A4=81bb928f A5=0a444d0c A6=c9624243
johansson2019support status=read tldr=ed2f1264 related=79ccf534 limitations=8c624630 experiments=d789759b C1=28ea50f8 C2=b11b5fd5 C3=3d7d7396 C4=728e51bd C5=c3b3eef7 C6=3201c374 C7=33c11db5 C8=57652db7 C9=a6ff8670 C10=0f72c737 C11=36dd0d89 C12=14d7c774 C13=982d576c C14=a1a739c6 C15=4869fdfc C16=ccd558d5 A1=b9f86b24 A2=e31e99d8 A3=13c65e22 A4=5dbb1135 A5=6340db45
kline2025gameinvariant status=read tldr=0ad36915 related=684f1185 limitations=16dac391 experiments=d789759b C1=df30c443 C2=089b3d0b C3=2ecf38dc C4=d0bb00be A1=e953f297 A2=08fd2677 A3=b3138396 A4=2f06b276
kumar2022finetuning status=read tldr=585dff53 related=8cee641e limitations=b27a1828 experiments=d789759b C1=79004051 C2=313a5cc7 C3=7fd6c853 C4=2c757f75 C5=50dde393 C6=820f6111 C7=7a381e53 C8=08068f85 C9=a2109658 C10=77f80d92 C11=c3c2122b C12=80950979 C13=628a2718 A1=5012e17e A2=e51459d9 A3=ae31af8d A4=0b8511f9 A5=1b2cc7fb A6=633241f9
kumar2023diverse status=read tldr=9338614e related=60af74cf limitations=8a1485f2 experiments=d789759b C1=f648817a C2=d4f01d05 C3=029cfeb9 C4=51e3b14f C5=4d3caad6 C6=3b78e18e C7=1cd7232e C8=193644c2 C9=11a8183a C10=59a73a12 C11=3a3048fd C12=60814270 C13=fcdc3ca8 C14=94d51ee5 C15=0b3278a5 C16=ee2085a0 C17=3777f35c A1=52f738f5 A2=eda4f623 A3=c2705674 A4=b11b2540 A5=43b3bc71 A6=6576714e A7=b37bb743
lee2020randomization status=read tldr=5b2ac1e4 related=c3e40b35 limitations=0fd1f7f9 experiments=d789759b C1=c8cca141 C2=84b892e9 C3=dafa726a C4=6fd1e016 C5=4825a546 C6=823d14f1 C7=c54dc5e2 C8=c04ea577 C9=6236bb9d C10=4d726d8d C11=e76430e6 C12=bc1432ce C13=bd251c74 C14=4be42955 A1=75e55653 A2=ac75ca32 A3=620ae6fd A4=37c7e20f A5=44507a39 A6=a5e55c52 A7=b7b9d2a2
lee2022multigame status=read tldr=92d613cf related=7a4df4ee limitations=c277abe3 experiments=d789759b C1=54a7bd99 C2=0fc62ac9 C3=77578f28 C4=0cd0ad6c C5=788cafb1 C6=653b49f7 C7=7c07371b C8=98d8d602 C9=3698ca2e C10=5ca83973 C11=7a768872 C12=2ae72c16 C13=c222cf00 C14=c92973c8 C15=0c208fe2 C16=4fd9a608 C17=92d80798 C18=d11e7482 C19=067d7661 C20=05172b75 C21=1f182577 C22=e8f61fc0 C23=d444066e A1=3ec6033d A2=dcecab2d A3=aaaa1f51 A4=62243a99 A5=d068cf12 A6=dde96dc3 A7=3d69eae2 A8=f69a2baa A9=97559a2b A10=f2075d48 A11=c6e3fa9b A12=10339e86 A13=591accdf A14=91db8b8d A15=b5a27f16 A16=679399fb A17=8cd585ca
liu2025prototypes status=read tldr=b85c757b related=7b5cd609 limitations=0410bc34 experiments=d789759b C1=f6b61cde C2=9a9563ee C3=f2a21854 C4=f0507012 C5=7d5da885 C6=960137fe C7=269cba9b C8=921c11b7 C9=4a2ab2c2 C10=6f09726b C11=dc1debf1 C12=5662f0ee C13=e58718a7 C14=ef6c3909 C15=fa23f012 C16=88fee9a8 C17=3832ca5e C18=662f2505 A1=927360bd A2=1b083af8 A3=856a0972 A4=93bbd06f A5=7826bc18 A6=e6379aad A7=22068b01 A8=c0bf62a7 A9=f8dd0129 A10=71cfb1da A11=5440e78b A12=a2adcd59 A13=4f852f79 A14=ad4b67c6 A15=7f0d3a31 A16=dc6c211d A17=bfada7ca A18=260180c0 A19=076c3af7
magne2026nitrogen status=read tldr=69c50aa6 related=0b005bd1 limitations=822f99c0 experiments=cecb246a C1=1975dab3 C2=ac97e803 C3=150fb447 C4=4e85ff49 C5=a07c5a2d C6=d080a872 C7=5ed71a9f C8=9e841021 C9=b842fd49 C10=5dc40093 C11=6a5c759a C12=edaf747d C13=110f86b3 C14=3e9266cd C15=6112fc91 C16=ffe9313f C17=8b739ea7 C18=28ada93d A1=330b83e4 A2=d066f331 A3=8f73a006 A4=156ad5a0 A5=43c5fb52 A6=d26307b3 A7=f49dfc2c A8=34be3394 A9=6b7f6e89 A10=956add2d A11=ab3a1f71 A12=2dbe9144 A13=2f31db2a A14=cd92b436 A15=3c530d5c A16=eaab35e5 A17=50de5f4e A18=a1878b31 A19=665fc979 A20=fdf926af A21=c4c2e95f
parisi2022pvr status=read tldr=60d32812 related=3b738d3b limitations=6df330bb experiments=d789759b C1=ffed3653 C2=2fd7da26 C3=3f55236a C4=9f5498ce C5=9fc21df0 C6=2c27c791 C7=9fc56402 C8=603aaf89 A1=3e78fb54 A2=1862688d A3=0e179556 A4=493a4267 A5=7f96ddf8 A6=f692689a A7=0a527329 A8=80b3fbb8 A9=4853251d
raileanu2021automatic status=read tldr=dd167212 related=c2297c54 limitations=8622b1b2 experiments=d789759b C1=401f4455 C2=97435b47 C3=1372d667 C4=b92b90fe C5=d7a8132b C6=b53c7e0c C7=de7516f4 C8=1eac4625 C9=180a484e C10=8681bc0e C11=1071e294 C12=8c884953 A1=48c0b0f0 A2=75850c1e A3=dabfe4d7 A4=4b683773 A5=cc7f15ea A6=2f9ea44b A7=1aae3259
reed2022generalist status=read tldr=c0d18e05 related=6d5789c2 limitations=424a23b4 experiments=d789759b C1=97049e3f C2=859f65a6 C3=b95f9699 C4=cece7143 C5=34cd7e5e C6=2927a2b8 C7=3e9f1a4e C8=c1205baf C9=87d86315 C10=5f1e99e5 C11=4390b9ce C12=c083c23b C13=79e8feec C14=27edbd0d C15=e33cf047 C16=9d57a6eb C17=8df2537d C18=121bfba9 C19=77cd2e16 C20=c596c60c C21=11ac8992 C22=2f2795e5 C23=3e5b81f5 C24=3ff32693 A1=ea2021d9 A2=dd938d4b A3=43c6c3da A4=92ec8940 A5=466ae520 A6=6f5d60c2 A7=907e1eaa A8=8198e4d4 A9=b7a58e7c A10=55ec1684 A11=85f16239 A12=cf0ff99a A13=6295c9e9 A14=956c65f1 A15=4f5d1e33 A16=e806c8b6 A17=ff22b534 A18=84a3113c A19=45c4343b A20=e7514b9a A21=bf3d6abc A22=17cdde39 A23=a25295cb A24=74f87b80 A25=f316a824 A26=21ab9e08 A27=f843591c A28=d3c8e545 A29=2d508eb4 A30=c2d701e6
schwarzer2021pretraining status=read tldr=0350398b related=37fc2900 limitations=1ba88fbf experiments=d789759b C1=61cce867 C2=210d8232 C3=c582fe3f C4=0223c8da C5=9d9cb59c C6=feb5c950 C7=2f9c4d7e C8=40f626f6 C9=e68f3edf C10=e82d49cc C11=436ee5b7 A1=499d9712 A2=71b96e07 A3=7e58781e A4=85b0e019 A5=a027412f A6=dc7f3549 A7=72c68d91
simateam2024instructable status=read tldr=8f3bd18c related=425e0866 limitations=2fe9403a experiments=d789759b C1=d5dd74fe C2=9e3ae8c2 C3=9a4e5aff C4=f49ca569 C5=4ef303c7 C6=5986ee64 C7=38ead7a1 C8=e6275b81 C9=82606ef6 C10=16faf7bc C11=a2c38d6b C12=2f60984f C13=c306cd4d C14=f8c98653 C15=3b3aca36 C16=091dd568 A1=9e75c32d A2=c7182b0d A3=279e3475 A4=0deb7963 A5=6bdf5ab6 A6=c1f85bbd A7=d2cff41b A8=2ce66a1b A9=e8406153 A10=b97fbc3c A11=1ed001e7 A12=d03007ce A13=1f953645 A14=407b3abc A15=0e1b85c1 A16=6c04c406 A17=a15770e8 A18=a12d21f1 A19=1f560673 A20=548454ff A21=a2f31daf A22=9439e650 A23=c2ed0056 A24=95c4be01 A25=8b0e2313
stadie2017thirdperson status=read tldr=af72c722 related=1a0ae714 limitations=2a710daa experiments=d789759b C1=5b036383 C2=0bffc366 C3=734f1691 C4=37e3d225 C5=28ae30bd C6=ac974fa7 C7=2b594ce4 C8=0c0b8288 C9=b1c926c2 C10=2220d48d C11=d31b14f2 A1=64a587c2 A2=42729e9b A3=99dcc910 A4=0d6ba0fa A5=a19e1f65 A6=0c4b8865 A7=df1275bd
stooke2021decoupling status=read tldr=4ef40f0e related=276d2f2e limitations=a4df8615 experiments=d789759b C1=cff1c8a5 C2=2a4b2b41 C3=57fa05c8 C4=5666d998 C5=a146d5d0 C6=1968080e C7=a8727a67 C8=33c421f3 C9=4454ebf4 C10=72341cd4 C11=1b295101 C12=8fdebc90 C13=3b30da4b A1=23dc8ce1 A2=35b89834 A3=0f4d2109 A4=c4a0bb25 A5=1e684c88 A6=5f311144 A7=87c9b0ae
yuan2022pretrained status=read tldr=6e42e68b related=716cacbe limitations=c9b82ff7 experiments=d789759b C1=01fbd68c C2=0c169b08 C3=3ad1cd99 C4=52c9f392 C5=5ff38ca3 C6=bd34ae59 C7=01098bd7 C8=876c0454 C9=b52e1c24 C10=13c78f6e C11=26f222ad C12=cd403786 C13=54fe2dfc C14=391475a6 A1=b160fa6f A2=16103192 A3=635ca96c A4=dcf5e90f A5=963851b6 A6=bb5e78b9 A7=7e3e1dc9
zhang2021invariant status=read tldr=f0c62f13 related=2cf2dc99 limitations=eabe23ec experiments=d789759b C1=f0a23dc6 C2=45a99427 C3=8594dc4c C4=9eed630a C5=dec8a8fa C6=6c36475a C7=6d5f4bf5 C8=de00efab C9=1b961a8e C10=b8ede050 C11=81eb5f2c C12=83bd9724 C13=936c164f A1=43c815b3 A2=b4af6f16 A3=d933e5f6 A4=e89d0f69 A5=2602e108 A6=281bd0e9 A7=0307a494 A8=22818cca A9=1e555a05 A10=32a0b2c4 A11=49b85fbc
zhao2019invariant status=read tldr=e7c871fc related=a4e5b928 limitations=0ad1b6ed experiments=d789759b C1=ed7d71f3 C2=de8e7341 C3=8a86502a C4=a8dc6b58 C5=5e84711a C6=35a4cf36 C7=b4f5b257 C8=71de9653 C9=197b998f C10=4fb1cf7b C11=7ec60b37 C12=61e9b24e C13=7f334e02 C14=a9da8fbc A1=c99f08b0 A2=fffa85f0 A3=0e4fc711 A4=38570b3a A5=3b5ff5f9 A6=97f8e58c A7=238dd8cc A8=436e9c33
query "data augmentation generalisation to unseen visual backgrounds colours reinforcement learning": gao2025adaworld hansen2021stabilizing hansen2023pretraining jiang2020scalor kipf2022conditional kirk2023survey lee2020randomization liu2025prototypes parisi2022pvr raileanu2021automatic vengurlekar2026eikonal yuan2022pretrained
query "frozen pretrained encoder visual distribution shift control policy": hansen2023pretraining kostrikov2021augmentation kumar2022finetuning liu2025prototypes simateam2024instructable stooke2021decoupling tzeng2017adversarial wang2022vrl3 wortsman2022robust yuan2022pretrained
query "invariant representation ignores style across environments policy": arjovsky2020invariant franzmeyer2022matters gao2025adaworld geiping2025recurrent hamrick2021planning henderson2018matters huang2018multimodal johansson2019support kline2025gameinvariant kornblith2019similarity krueger2021extrapolation nair2022r3m peters2016causal stadie2017thirdperson zhao2019invariant
query "transfer to a different game with new visuals pixels policy": aytar2018youtube chen2018hardware chen2021embeddings colombo2026decodable devin2016modular gao2025adaworld gatys2016style kumar2023diverse lifshitz2023steve1 magne2026nitrogen parisotto2016actor raileanu2021automatic reed2022generalist serrano2024crossdomain simateam2024instructable stooke2021decoupling tan2025cradle zhang2026generalist
-->
