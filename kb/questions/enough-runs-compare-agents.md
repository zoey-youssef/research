---
id: enough-runs-compare-agents
title: How many runs, and which statistics, does it take to say one RL agent beats another?
areas: [rl-algorithms, training-tuning]
queries: [confidence intervals interquartile mean aggregate performance, bootstrap statistical power few runs, random seeds variance between runs significance, best checkpoint selection bias reporting, sticky actions stochasticity evaluation protocol, performance profiles probability of improvement, results depend on seed winners flip between trials]
updated: 2026-12-19
---

# How many runs, and which statistics, does it take to say one RL agent beats another?

## Question

How many training runs (seeds), and which statistics (interquartile mean, confidence intervals, performance
profiles, significance tests), are needed before "agent A beats agent B" is a finding? Our setting is one pixel
game, PPO with 3 seeds per arm, training evaluations of a few games and larger final sets, and a comparison of
several arms on distance reached and on the boss fight. Every link from a claim to that setting is **untested**
by us.

## Short answer

- No paper here gives one number. One says none can be recommended and leaves it to power analysis
  ([[henderson2018matters#C7]]).
- Three runs are too few for a trustworthy interval: even for aggregates over many games it comes out too narrow
  ([[agarwal2021deep#C6]]), and intervals on a single game's mean need about 20 to 30 runs
  ([[agarwal2021deep#C7]]).
- Even 5 runs can mislead: in one test (TRPO on HalfCheetah), two groups of 5 seeds of one setting differed
  significantly ([[henderson2018matters#C6]]).
- The protocol can decide the winner as much as the seed count: maximum-based scores are not comparable with
  end-of-training ones ([[agarwal2021deep#C5]]), best and final evaluations and area under the curve can misrank
  ([[machado2018revisiting#C9]]), and the order of algorithms changes with the aggregate metric
  ([[agarwal2021deep#C12]]).
- Over many tasks, the interquartile mean with stratified bootstrap intervals behaves better than the median
  ([[agarwal2021deep#C8]], [[agarwal2021deep#C6]]), but no single metric suffices ([[agarwal2021deep#C9]]).

## Evidence

Numbers below are for each paper's own setting: Atari or MuJoCo unless said otherwise.

### How many runs

- Atari 100k (26 games): 95% intervals on the median need about 50 to 100 runs per game to be small
  ([[agarwal2021deep#C3]]).
- Same: detecting a 25% lift of the median needs 25 runs and a 10% lift 100 runs; the interquartile mean (IQM)
  needs fewer. At zero lift even 100 runs are insufficient, with deviations of 20% possible
  ([[agarwal2021deep#C4]]).
- Stratified bootstrap intervals on median and IQM give good coverage from 10 runs, and too narrow ones at 3
  ([[agarwal2021deep#C6]]). On per-game means, near-nominal coverage takes 20 to 30 runs per game, against 5 to
  10 for aggregates ([[agarwal2021deep#C7]]).
- TRPO on HalfCheetah-v1: ten runs of one setting, split into two groups of 5 seeds, gave statistically
  different learning curves (2-sample t-test averaged over the training distribution, p = 0.0016)
  ([[henderson2018matters#C6]]).
- MuJoCo: to find a 25% lift, unstable settings need more trials than 5 runs give, stable ones (TRPO on Hopper)
  do not ([[henderson2018matters#C10]]).
- MuJoCo, 5 seeds: ACKTR's bootstrapped lead of 44% (interval -81% to 112%) over DDPG on Walker2d was not significant
  by t-test, Kolmogorov-Smirnov or bootstrap ([[henderson2018matters#C11]]).
- A benchmark study with 5 runs of DQN says its tests may lack power ([[machado2018revisiting#C5]]); the other
  methods got 24 ([[machado2018revisiting#A3]]).

### How big the spread between seeds is

- MuJoCo: bootstrap 95% intervals differ widely between algorithms and tasks; TRPO and PPO were the most stable
  ([[henderson2018matters#C9]]).
- Small: 5 seeds of a 40M-parameter multi-game Atari transformer give median 0.79 ± 0.06 and IQM 0.95 ± 0.05
  ([[lee2022multigame#C15]]).
- Large on some games at 100k steps: Asterix 25,558 ± 12,566 ([[ye2021mastering#C12]]).
- Fixing seeds does not make runs repeat on a GPU: 100-run sets barely correlate ([[agarwal2021deep#C15]]).

### Which statistic

- The sample median is biased with few runs, by an amount that depends on the algorithm
  ([[agarwal2021deep#C2]]), and its distribution overlaps between algorithms at the run counts papers use
  ([[agarwal2021deep#C1]]).
- IQM (the mean of the middle half of all runs on all tasks) has smaller intervals than the median and less bias,
  and is less swayed by outliers than the mean ([[agarwal2021deep#C8]]).
- A run-score distribution (a performance profile) is unbiased, and one outlier run moves it little
  ([[agarwal2021deep#C10]]).
- Probability of improvement averages per-task Mann-Whitney probabilities; optimality gap is the mean shortfall
  below a target score ([[agarwal2021deep#C9]]).
- One paper's example of a one-seed lead: a single seed gives a baseline the higher mean on Kangaroo, while the
  per-seed IQM favours the paper's method, 3727 against 3435 ([[derstroff2026relative#C8]]).
- Reporting maximum returns is typically inadequate, and averages without the spread can mislead
  ([[henderson2018matters#C3]]).
- On Procgen with 10 runs, some claimed improvements are only 50 to 70% likely ([[agarwal2021deep#C17]]).

### Which score is compared

- Best evaluation during training, or best over runs or settings, inflates scores against end-of-training ones
  ([[agarwal2021deep#C5]]). The offline results on the DQN replay data use the best evaluation score
  ([[agarwal2020optimistic#C5]]). Agent57's final scores are the maximum over training of the seed-averaged
  curve, over 3 seeds, 6 for Agent57 itself ([[badia2020agent57#C7]]).
- Centipede: one method peaks high then plummets while another peaks lower but steadier, so best-policy,
  after-learning and area-under-curve scores can disagree ([[machado2018revisiting#C9]]).
- PPO against ACER on 49 Atari games, 3 trials: PPO wins 30 games on reward averaged over training, ACER 28 on
  the last 100 episodes ([[schulman2017proximal#C13]]).
- Image classification: a domain-generalisation method is incomplete without a way of choosing its
  hyperparameters ([[gulrajani2021search#C1]]); under any one such choice, none beat the plain baseline's average
  by more than a point ([[gulrajani2021search#C6]]).

### Evaluation games

- A deterministic game lets an agent that only memorises an action sequence score well: with sticky actions that
  agent collapses, while DQN and a linear learner lose little ([[machado2018revisiting#C2]]).
- In the `2026-12-12-gunbird-2x2` runs of ours (not a paper claim), each run's 95% interval over 100 final games was
  tens of frames wide, while seeds of one cell differed by up to 222 frames. Such an interval covers the luck of
  the games, not of training.

### What else has to be equal

- Unreported implementation differences can change results dramatically ([[henderson2018matters#C12]]), and code
  details moved PPO's reward more than switching from PPO to TRPO, so comparisons that don't control for them
  cannot attribute gains ([[engstrom2020implementation#C4]], [[engstrom2020implementation#C6]]).
- Effects of hyperparameters differ between algorithms and environments, so baselines should be searched until
  they at least match their reported performance ([[henderson2018matters#C15]]).
- Advice from supervised learning: keep seed, search and data variance apart, and consider rerunning the best
  setting several times before adopting it ([[godbole2024playbook#C13]]). With 6 search trials the best result
  varies a lot, with 20 much less, and even then likely more than seeds do ([[godbole2024playbook#C10]]). The
  same advice notes that search variance has been seen both larger and smaller than seed variance
  ([[godbole2024playbook#C13]]).

### Three seeds in our arms (our arithmetic, untested)

For runs that are independent and equally spread, with a normal spread for the effect columns:

| Runs per arm | No true gap | Gap of 1 seed SD | 2 seed SD | 3 seed SD |
|---|---|---|---|---|
| 3 | 5% | 26% | 62% | 89% |

The entries are how often all 3 runs of an arm named beforehand land above all 3 of the other; either way round
it is 10% with no true gap. So 3 against 3 can never give an exact one-sided permutation p below 0.05 (1 in 20
splits). With five arms against one control, all runs independent and no real effect, at least one arm lands
wholly above the control 16.66% of the time, on one measure; more measures add chances. A start shared by the
arms of a seed makes them alike, so that figure is then on the high side (about 8% at a correlation of 0.5 within a
seed, simulated); the correlation in our runs is unknown. The plan of our running γ and λ comparison uses its own
figure, a simulated 23 to 26% for a false separation on either of two measures with margins.
With 3 runs on one game, a 25% trimmed mean, with the trim rounded down, trims nothing and is the plain mean.

The seed spread itself is poorly known. In `2026-12-12-gunbird-2x2`, the four cells' distance standard deviations
over 3 seeds were 27 to 121 frames, the largest from one high seed; its results say each kickstarted cell's lead in
ships at the boss comes from one seed.

### Compatibility: what 3 seeds on one game can support

Conjecture (rows conflict): at 3 runs per arm on one game, neither an interval from those runs nor a single
clean-looking gap should be read as settling which arm is better.

Assume:
- S1: one pixel game
- S2: PPO, 3 seeds per arm, tens of millions of steps at most
- S3: the compared measure is a raw per-game number, not a normalised score over a suite
- S4: arms of one seed may share a starting network

| Claim | Assumptions |
|---|---|
| [[agarwal2021deep#C6]] | [[agarwal2021deep#A2]], [[agarwal2021deep#A3]], [[agarwal2021deep#A4]] |
| [[agarwal2021deep#C7]] | [[agarwal2021deep#A2]], [[agarwal2021deep#A4]] |
| [[henderson2018matters#C6]] | [[henderson2018matters#A1]], [[henderson2018matters#A2]], [[henderson2018matters#A3]], [[henderson2018matters#A4]] |

Union: S1, S2, S3, S4, [[agarwal2021deep#A2]], [[agarwal2021deep#A3]], [[agarwal2021deep#A4]], [[henderson2018matters#A1]], [[henderson2018matters#A2]], [[henderson2018matters#A3]], [[henderson2018matters#A4]]

| Pair | Status | Gap | What would close it |
|---|---|---|---|
| [[agarwal2021deep#A4]] / S1 | conflicts | 26 games, 100k steps, against one game | experiment: more seeds of one arm on the shmup |
| [[agarwal2021deep#A4]] / S2 | conflicts | 100k steps, not tens of millions | experiment: the same seeds, spread at each checkpoint |
| [[agarwal2021deep#A4]] / S3 | conflicts | normalised scores over a suite | paper: single-task interval coverage for raw scores |
| [[agarwal2021deep#A2]] / S4 | unverified | a shared start ties the arms of a seed together | paper: paired comparisons in RL |
| [[henderson2018matters#A2]] / S2 | unverified | the split-seed result is TRPO, ours is PPO | experiment: two groups of seeds of one arm |
| [[henderson2018matters#A1]] / S1 | conflicts | state vectors, MuJoCo, not pixels | experiment: two groups of seeds of one arm |
| [[henderson2018matters#A3]] / S1 | conflicts | small MLPs, not a CNN | experiment: the same runs |
| [[henderson2018matters#A4]] / S2 | unverified | about 2M samples against far more | experiment: spread against run length |
| [[agarwal2021deep#A4]] / [[henderson2018matters#A1]] | unverified | different benchmarks behind the two claims | paper: run-count results across benchmarks |

## Conflicts

- **Is there a number?** [[henderson2018matters#C7]] says none can be recommended, while
  [[agarwal2021deep#C4]] and [[agarwal2021deep#C6]] give run counts. The counts are for aggregates on one
  benchmark, and depend on the size of the effect; they don't contradict.
- **Is seed variance small?** [[lee2022multigame#C15]] (small) against [[ye2021mastering#C12]] (large on some
  games). The first is an aggregate over many games from offline training, the second single games learnt online
  at 100k steps; neither says which of these explains the difference.
- **Which score to report.** The maximum-based protocol of [[agarwal2020optimistic#C5]] is one
  [[agarwal2021deep#C5]] says inflates scores against end-of-training ones. The two are about different things
  (what was done, what it does to comparisons), so they don't contradict, but the scores don't compare.

## Gaps

- paper: run counts or power analysis for one task, with raw scores and PPO from pixels.
- paper: paired or blocked comparisons, where arms share a seed or a starting network.
- paper: correction for comparing several arms against one control.
- paper: sequential testing, or how to add seeds after an early look without inflating false positives.
- experiment: more seeds of one setting on the shmup, to measure the spread of distance and of the boss measures.

## What it means for us

With 3 seeds per arm, treat a lead as a reason to add seeds, not as a ranking: some leads in our earlier runs
came from a single seed, and no claim above supports an interval or a win from 3 runs on one game (untested). For a comparison
of several arms, decide beforehand which measure and checkpoint count, report every seed, and count the games'
interval as evaluation noise only (untested).

<!-- kb:written-against
agarwal2020optimistic status=read tldr=ec1b7f7f related=80d9ba3c limitations=2d5501b1 experiments=d789759b C1=13b70b5c C2=ceb9e02e C3=2278d634 C4=0dede977 C5=43511c00 C6=cd4bba08 C7=70621b28 C8=26dee2d6 C9=4f34db31 C10=376e3dc6 C11=f703bab2 C12=81a4f058 C13=3c5ea374 C14=17f2b81a C15=1235d304 C16=8eb748b7 C17=a68e96ae C18=4b36c5c2 A1=848a5781 A2=d04e2d40 A3=843d772f A4=6695bb86 A5=53a755ce A6=f583fef4
agarwal2021deep status=read tldr=98044819 related=3bceaee7 limitations=0a6d288e experiments=d789759b C1=30c1b120 C2=13fff3a2 C3=5c9c0489 C4=f2eb5cda C5=a0586e50 C6=fa68b621 C7=628e59ce C8=073f0826 C9=c02099be C10=289e8fc3 C11=1c2135f5 C12=d3e99a40 C13=c9457bd4 C14=4db84c35 C15=3a11f387 C16=ee162145 C17=4d669568 C18=2df7aad0 C19=4718f195 A1=948932dc A2=43237406 A3=6ede3d7c A4=32505a54 A5=639e9a7a A6=16925011
badia2020agent57 status=read tldr=efd5ae98 related=e8de111c limitations=2229f7a9 experiments=d789759b C1=ff3d2351 C2=f80a0c5c C3=4ce665dc C4=0b16f1f8 C5=02609dc0 C6=f543cd11 C7=d1698a09 C8=db8e4870 C9=984427a3 C10=d11a709c C11=30d0609b C12=7a9773a6 C13=490f2e52 C14=53c53be6 A1=a33baa0d A2=bb7acfe2 A3=7ea111ec A4=4512e29a A5=978ff191
derstroff2026relative status=read tldr=248cb07d related=9677006f limitations=ff6dd636 experiments=d789759b C1=ccc23a9e C2=12606224 C3=3416b028 C4=f565011f C5=34f7083e C6=21186217 C7=f7be020c C8=c0045b0c C9=0316632c C10=ec1e5faa C11=16d1dba5 C12=bd6ccd05 C13=0cb720dc C14=83bc2b98 C15=8527e18a C16=06895879 C17=e0861539 A1=356eb185 A2=e297351d A3=0783052e A4=ce1a92d6 A5=f7de1a12 A6=b96271e7 A7=fecef4ec A8=318bc3e4 A9=19205758 A10=1055b107 A11=c8dd1754 A12=54670e2d A13=93c7f01d A14=77e631d5 A15=a105cf23
engstrom2020implementation status=read tldr=6c3d5b1f related=58bb3503 limitations=14c5829b experiments=d789759b C1=bbf0b592 C2=458a8e32 C3=41679d58 C4=0d6899c9 C5=20035c38 C6=6c612bce A1=2d88de16 A2=c1992c7b A3=3433de1f A4=39e9ec9a A5=cebf2996
godbole2024playbook status=read tldr=b71a1a3d related=d65c6529 limitations=10934fb2 experiments=d789759b C1=1acf0596 C2=10ee947e C3=adf5024b C4=da433e5c C5=a11be786 C6=c5881332 C7=5a2f5f75 C8=42e95d9a C9=b29e9fc3 C10=28b2d890 C11=271f90b9 C12=601c04da C13=41fab334 C14=0e511a44 C15=ccd6822f C16=9af96e9e C17=547e089b A1=55d1b813 A2=eaf0f87f A3=0a8eeb8a A4=38c6072e
gulrajani2021search status=read tldr=789eccbe related=5c670538 limitations=357a2745 experiments=d789759b C1=537d98d2 C2=ae4d3f9b C3=20408202 C4=0d12e0c8 C5=37f4bf6f C6=814ee090 C7=2f247206 C8=f2ea8808 C9=c1673f22 C10=ee3b6114 C11=79b9ddaf A1=f0ff3946 A2=d41dc262 A3=57b172f3 A4=aa2ae65b A5=71b05bf3 A6=90ec5512 A7=faf732d6
henderson2018matters status=read tldr=c4afda4e related=968a6a8f limitations=d8d1db50 experiments=d789759b C1=7f55d39d C2=d3998de8 C3=b4ab1246 C4=96adfaf7 C5=cabb65e0 C6=51f762d4 C7=2cb364b7 C8=ae865513 C9=ea3e6529 C10=6a65da3f C11=39097f40 C12=21b1f85c C13=795cf3e6 C14=63d337bf C15=bf57ef2c C16=bd4fc955 A1=c75a83c1 A2=ce1b3493 A3=1b0d7a10 A4=e415a57a A5=afa3d4dc A6=d7dda9df
lee2022multigame status=read tldr=92d613cf related=7a4df4ee limitations=c277abe3 experiments=d789759b C1=54a7bd99 C2=0fc62ac9 C3=77578f28 C4=0cd0ad6c C5=788cafb1 C6=653b49f7 C7=7c07371b C8=98d8d602 C9=3698ca2e C10=5ca83973 C11=7a768872 C12=2ae72c16 C13=c222cf00 C14=c92973c8 C15=0c208fe2 C16=4fd9a608 C17=92d80798 C18=d11e7482 C19=067d7661 C20=05172b75 C21=1f182577 C22=e8f61fc0 C23=d444066e A1=3ec6033d A2=dcecab2d A3=aaaa1f51 A4=62243a99 A5=d068cf12 A6=dde96dc3 A7=3d69eae2 A8=f69a2baa A9=97559a2b A10=f2075d48 A11=c6e3fa9b A12=10339e86 A13=591accdf A14=91db8b8d A15=b5a27f16 A16=679399fb A17=8cd585ca
machado2018revisiting status=read tldr=5479a898 related=01422f53 limitations=e463a10c experiments=d789759b C1=d3cae584 C2=fe5740a8 C3=75e7d265 C4=4dfdda3e C5=81394256 C6=1eb62e83 C7=2c0be1eb C8=ab632ced C9=b1eba58f C10=2af3e60e C11=77b256d2 C12=c1c06c4e C13=c77c7b93 A1=9473b9ef A2=ee48ca10 A3=1325f9bf A4=fe0c0ee5 A5=46bf341c
schulman2017proximal status=read tldr=747437c0 related=6df9c519 limitations=e83972d4 experiments=d789759b C1=f3d98cc5 C2=916e91c1 C3=a73696b8 C4=bf634e56 C5=694c413f C6=62b8d8ee C7=c5b33f49 C8=7cd3f380 C9=57de6f42 C10=a8f798a2 C11=6878c473 C12=d31441e9 C13=d817e977 C14=b650bcfa C15=e7c660cf C16=9f9f4736 C17=9bd45fac A1=3db2a921 A2=ebbaac20 A3=088d14f5 A4=790bb490 A5=f787567c A6=80103b41 A7=3ed3fcda A8=6a7dcc80 A9=1fdf30a0 A10=36aff32e A11=888de4ea A12=3b01bd9e A13=85e80018 A14=01e25207 A15=780da7d5 A16=1a69b030
ye2021mastering status=read tldr=582f05b6 related=8758376d limitations=e2f6968a experiments=d789759b C1=b4d7b732 C2=ee1277ab C3=1f8dedb4 C4=891dc66d C5=65fbea6e C6=67239238 C7=c27527d7 C8=6ef5424c C9=0bd541be C10=972afc14 C11=9fbcd519 C12=65f25e25 A1=72acf03f A2=76bb7bf9 A3=b97e7bf9 A4=d9fcfaab A5=016288d8 A6=56979ef5
2026-12-12-gunbird-2x2 status=done plan=09254e27 results=740af288
query "confidence intervals interquartile mean aggregate performance": agarwal2021deep almeida2026jev badia2020agent57 cheng2025jointly engstrom2020implementation hao2023reasoning kirillov2023segment kumar2022prefer lee2022multigame locatello2020slot ni2023decoupling pan2026mhwa peters2016causal schaul2016prioritized simateam2024instructable
query "bootstrap statistical power few runs": agarwal2021deep czarnecki2019distilling giannou2023looped godbole2024playbook henderson2018matters murugan2026renormalization serrano2024crossdomain shannon1948communication tuyls2024scaling veach1995combining wu2019edge
query "random seeds variance between runs significance": agarwal2021deep banino2021pondernet chiu2022quantizer delfosse2023continuity frankle2020connectivity godbole2024playbook green2019distillation hansen2021stabilizing hegde2021listen henderson2018matters jaderberg2017population lee2020randomization lee2022multigame schulman2016generalized serrano2024crossdomain simateam2024instructable yao2022webshop ye2021mastering zadaianchuk2023videosaur zhang2018language
query "best checkpoint selection bias reporting": badia2020agent57 correia2023hierarchical esser2021taming geirhos2019imagenettrained godbole2024playbook grigsby2025pokemon gulrajani2021search henderson2018matters kingma2015adam kumar2022prefer li2026teams mnih2016asynchronous nadeem2021musical schulman2016generalized serrano2024crossdomain watanabe2010waic zambaldi2018relational
query "sticky actions stochasticity evaluation protocol": agarwal2020optimistic agarwal2021deep badia2020agent57 ecoffet2021return kumar2023diverse machado2018revisiting munos2003error munos2008finite schmidt2024actions
query "performance profiles probability of improvement": agarwal2021deep hausknecht2015deep hubert2021learning jaderberg2017population kakade2001natural kumar2020conservative li2022efficientformer magne2026nitrogen schulman2016generalized schulman2017proximal silva2019dark wang2025gametars zhang2018personalizing
query "results depend on seed winners flip between trials": agarwal2021deep banino2021pondernet chung2014empirical evci2020rigging fan2021feedback godbole2024playbook gupta2022metamorph henderson2018matters jiang2023importance lee2022multigame li2018hyperband morad2023popgym schulman2017proximal shinn2023reflexion yang2026phase zhu2017unpaired
-->
