---
id: game-general-reward
title: How should a reward for a pixel shmup agent be built so that one procedure serves every game, and what can be learned without a hand-built reward?
areas: [game-agents, exploration, rl-algorithms]
queries: [reward normalisation across games scale, reward shaping optimal policy invariance, learned reward from ranked demonstrations or preferences, reward-free pretraining curiosity Atari score, game score reward misaligned with goal, proxy reward hacking true reward falls]
updated: 2026-12-21
---

# How should a reward for a pixel shmup agent be built so that one procedure serves every game, and what can be learned without a hand-built reward?

## Question

How should the reward be built so that one procedure serves every game, with no per-game tuning? A weighted list of events is acceptable only if every game shares the weights. The mechanics it must survive vary: several bomb types in one game, two independent shot systems, power-ups that are sidegrades rather than upgrades. It should extend to other genres later. And what can an agent learn with no hand-built reward at all? Setting: pixels in, buttons out; one credit (several lives, game over ends the episode); PPO on a 16 GB Mac or one RTX 3080, 10M to 20M agent steps a run so far. Agents are judged by how far one credit gets, never by score. The design examined here, a candidate and not a decision: **outcome terms** with the same weights in every game (progress, life lost, goal reached, game over, normalised score), plus a **typed resource state** (lives, bombs by type, power by weapon) whose value is learned, not assigned; candidates are first scored offline on recordings and agent games. In the tables, "Against our setting" says which of a claim's assumptions we meet or break; every note cited is `read`, and no claim cited has a verdict from our experiments.

## Short answer

- **No note tests this design.** Single parts have support; the whole is a hypothesis. The papers that run one procedure over many games mostly use each game's own score, not shared outcome terms.
- **One set of weights can only cover terms whose sign is the same in every game.** Progress, reaching the goal and game over qualify. Bomb use, power and item pickups don't, and a lost life mostly does (survey counts below).
- **Rescaling returns per game is the best-supported part.** Unclipped, one multi-task agent went from 0.3% to 107.0% median human-normalised score with PopArt ([[hessel2019popart#C2]]), at about 10 billion frames. It fixes the size of the reward, not its meaning.
- **A resource bonus is safe for the optimal policy only as a potential difference** ([[ng1999policy#C1]], [[ng1999policy#C2]]): gaining a resource pays, losing or spending it pays back. "Learned value" is safe in that form, or inside the critic, and not as a plain bonus.
- **Our wall is the first boss, where a progress term goes silent.** All 1,200 final games of `2026-12-12-gunbird-2x2` reach it and none beats it, and the distance clock hardly moves past it. Progress needs a meaning inside a boss fight before any other term matters.
- **Reward-free learning gets real behaviour but isn't a replacement here.** Curiosity alone beats random play in about 70% of Atari games ([[burda2019largescale#C3]]) and learns to avoid dying ([[burda2019largescale#C12]]). The strong results used hundreds of millions to billions of frames, and the scroll already carries even random play to our boss in 89% of games.
- **Any of these rewards can be hacked, also late in training** ([[pan2022effects#C2]], [[skalse2022defining#C1]]). One-credit progress has to be measured beside the training return all the way through, not only at the end.
- **A reward learned from ranked play is the best-supported way to avoid hand-building one:** on novice human games it beat the best demonstration in 3 of 5 Atari games, and failed outright on Montezuma's Revenge ([[brown2019extrapolating#C6]]).

## Evidence

### What the mechanics allow (our survey)

Counts are games out of 346 in `surveys/shmups-wiki/games-fields.csv`. A language model extracted them and only part was audited (8% of cells were wrong in a first audit, since partly fixed), and an unstated mechanic isn't an absent one, so read them as rough lower bounds. Types matter as much as counts: 239 games have two or more weapon systems, 45 several bomb types, and 130 a weapon choice during the run (type pickup, type select or sidegrade). GG Aleste pairs a main shot with a swappable sub-weapon; in MUSHA a hit costs the special weapon instead of the ship, so a weapon is also armour. UN Squadron has no row in the survey. So a resource state must hold a type and an amount, with no order assumed between types.

| Candidate term | Same sign in every game? | Reading |
|---|---|---|
| Progress along the stage | Yes, but its meaning varies: loops 105, branches 77, hidden last bosses 89, checkpoint restarts 33 | Keep. In a self-scrolling stage it pays for staying alive, and it stops at a boss |
| Life lost | Mostly: dying on purpose is a stated strategy in 33, and dying lowers rank (difficulty) in 55; 73 have either. Gunbird is one of the 33 (players give up starting lives for free power-ups) | Keep it small, or make it part of the resource state, which also credits extra lives |
| Goal reached, game over | Yes | Keep, but too rare to teach alone: our stage bonus fired 0 times in 8,052 training games (`2026-12-09-first-loop`) |
| Normalised score | No: score can be milked in 71, and unspent stock pays a bonus in 86 | At most a small aid; never the judge |
| Bomb used, item taken, power gained | No: stock is hoarded for a bonus in 86 and for a gate (a route, an extra life, a last boss) in 48; bombs cost another resource in 56 | No shared weight can be right |

### Our own runs

- **Changing the reward tripled the score, not the distance** (all runs here are exploratory, on Gunbird). The first reward (stage bonus, life penalty, tiny score term) gave 15,780 points and distance 2,030 in 30 games of one run; the current one (+1 for a step that scores, -1 for a lost ship, +1 for a stage clear) gives 46,959 and 2,005 with the same 4-frame network and no kickstart, over 3 runs (`2026-12-12-gunbird-2x2`). Score is a poor stand-in for progress. The first reward also taught delay: the life penalty was 94.5% of the reward's size, games got longer, and points per step halved (`2026-12-09-first-loop`). Our reading: every game ends with all ships lost, so without discounting the penalty can't tell two games apart.
- **Power is worth points, not yet progress, and the critic undervalues it.** With power set in memory at the boss, level 3 against 0 gives the second ship +4,782 ± 479 points, but +22 ± 15 steps of life, not a clear gain; the first ship at level 2 even lasts 41 ± 12 steps less (power-up report in `2026-12-12-gunbird-2x2`). A value learned from this agent's progress would come out near zero. The critic moves by about 0.02 in the first 3 s, against a true gain of about 2.1 in reward; a quarter to a half of the gain, by level, comes after 10 s. Longer credit alone hasn't been shown to fix it: no arm of `2026-12-15-gunbird-gamma` separates from the control at 3 seeds, and none of its 3,600 games clears stage 1.

### Without a hand-built reward

| Claim | Says | Against our setting |
|---|---|---|
| [[burda2019largescale#C2]], [[burda2019largescale#C12]], [[burda2019largescale#C5]], [[burda2019largescale#C13]], [[pathak2017curiosity#C5]] | With curiosity only, a Mario agent crosses over 30% of level 1 and kills or dodges enemies; score rises in most Atari curves, and agents avoid dying because death returns them to familiar ground. But some games end worse than random, and in Pong rallies lengthen while returns plateau | Can't tell on dying: a ship that respawns in place loses no ground until game over. Same risk as milking or stalling. Budget broken ([[burda2019largescale#A3]]). Mario is closest in genre, but how its deaths were handled isn't stated ([[pathak2017curiosity#A7]]) |
| [[badia2020never#C7]], [[burda2019exploration#C8]], [[burda2019largescale#C10]], [[savinov2019episodic#C3]] | One policy with a novelty bonus fails on Pong, and the 32-policy version stays far below R2D2 on the shooter Beam Rider (68.7k against 188.2k). On PPO, RND helps on Montezuma's Revenge (8,152 against 2,497), not on Solaris or Pitfall! A noisy TV the agent controls stalls learning, and an ICM agent fires for its own entertainment until out of ammunition | A warning for games with frequent reward; shots, bombs and explosions could be our noisy TV (our inference). Budgets broken ([[badia2020never#A2]], [[burda2019exploration#A3]]) |
| [[campos2021behavior#C4]], [[campos2021behavior#C8]], [[laskin2021urlb#C2]], [[laskin2021urlb#C6]] | Reward-free policies help most on hard-exploration Atari games; their weights speed early learning, most on dense-reward games. In URLB's control tasks such pretraining isn't always better than a random start, though from pixels a random start does worse; more of it often doesn't help | Atari: off-policy learner, 256 actors ([[campos2021behavior#A5]], [[campos2021behavior#A6]]). URLB: continuous control ([[laskin2021urlb#A1]]) |
| [[liu2021behavior#C4]], [[laskin2021urlb#C4]] | From pixels, skill discovery (DIAYN) scores a median 1.34 on 26 Atari games against APT's 47.50; URLB's authors report no skill method leading any of their tasks (their tables partly disagree) | Rules out skills as a first try. DIAYN's own results are from body state ([[eysenbach2019diversity#A2]]) |
| [[sekar2020planning#C1]], [[ecoffet2021return#C2]] | A world model explored without reward scores 563.58 against 694.77 for task-trained Dreamer. Go-Explore, with no game knowledge, beats average humans on 11 Atari games | The first needs a world model, and the reward afterwards ([[sekar2020planning#A2]]). Our emulator can restore states ([[ecoffet2021return#A1]]), but 2B + 10B frames can't be met ([[ecoffet2021return#A5]]) |
| [[gan2020noisy#C1]], [[gan2020noisy#C2]] | Predicting sound events beats other curiosity in 15 of 20 Atari games at 10M steps, but falls short where music dominates (Time Pilot) | The only learned event list at our budget; shmup music breaks its premise ([[gan2020noisy#A3]]) |

### Shaping, and rewards from videos, imitation or language models

| Claim | Says | Against our setting |
|---|---|---|
| [[ng1999policy#C1]], [[ng1999policy#C2]], [[czarnecki2019distilling#C15]] | A bonus γΦ(s') − Φ(s) never changes the optimal policy; for any other form there are games where it does. A teacher's value as Φ keeps the optimum too, but a weak teacher can slow training a lot | Proved for finite states and a fixed Φ ([[ng1999policy#A1]], [[ng1999policy#A8]]); the teacher result assumes accurate values ([[czarnecki2019distilling#A5]]) |
| [[schulman2016generalized#C5]] | GAE already is shaping, with the critic as Φ | We meet it: a second Φ adds only what our critic gets wrong (our inference) |
| [[aytar2018youtube#C11]], [[zakka2021xirl#C5]] | Following checkpoints of one video beats average humans on 3 hard games; a progress reward learned from videos is about as efficient as the true one | One video per game ([[aytar2018youtube#A7]]); one task, goal in view ([[zakka2021xirl#A4]]) |
| [[escontrela2023video#C2]], [[escontrela2023video#C3]] | VIPER rewards play that a video model of expert play finds likely. On 7 Atari games it approaches the sparse-reward oracle on average, but one game (Atlantis) dominates that mean. It is weak on the two games closest to shmups: Zaxxon about 0.0 against the oracle's 1.4, Assault about 0.7 against 4.4 (approximate, read from a plot) | Needs at least 50 expert episodes per game, in the game's own look ([[escontrela2023video#A4]], [[escontrela2023video#A1]]), and near-deterministic games ([[escontrela2023video#A2]]); our sticky actions break that |
| [[fan2022minedojo#C1]], [[fan2022minedojo#C2]] | MineCLIP scores how well Minecraft video matches a text goal. With a success reward added, it averages 37.2 against 44.6 for hand-written rewards: above on 2 of 8 tasks, below on 6, no significant difference found, which isn't proof of equality. Plain CLIP scores 0.0 on all 8 | Needs a success signal ([[fan2022minedojo#A4]]), which no agent of ours has earned at the boss, and narrated video of the game ([[fan2022minedojo#A1]]) |
| [[ho2016generative#C6]], [[ho2016generative#C8]], [[brown2019extrapolating#C2]] | GAIL rewards play a classifier can't tell from the expert's. It nearly always reaches 70% of the expert on five robot tasks, whatever the number of demonstrations tried, but plain behavioural cloning beats it on Reacher, and T-REX beats it on 7 of 8 Atari games | Needs near-optimal play ([[ho2016generative#A8]]) with actions ([[ho2016generative#A4]]); as many game steps as RL ([[ho2016generative#A5]]). Its reward moves with the policy, so no frozen-potential guarantee (our inference) |
| [[ma2024eureka#C1]], [[ma2024eureka#C6]], [[klissarov2024motif#C1]] | Rewards written by an LLM match or beat human ones on 83% of 29 tasks, while often correlating weakly with them. An LLM's preferences beat the score as reward in NetHack | Eureka needs many full trainings and a true fitness ([[ma2024eureka#A3]], [[ma2024eureka#A1]]); Motif needs text captions ([[klissarov2024motif#A1]]) and 1B+ steps ([[klissarov2024motif#A8]]) |

### Learning from preferences: a reward model, or the policy directly

A preference says which of two pieces of play is better. It can train a reward model that RL then maximises (T-REX, Christiano et al.), or train the policy itself with no reward model between (DPO, and CPL for control). No note covers the second route yet, so its column is our reading of the idea, to be checked. Preferences could come from four places here: **(a)** games ranked automatically by one-credit progress, free and in any number, but games that all end at the first boss tie; **(b)** two continuations from one savestate, ranked by which gets further or, at the boss, does more damage; **(c)** the user's recordings over agent games, which may teach their style rather than better play; **(d)** the user judging clips. Ranking by score would bring score back as the judge.

| | Reward model, then RL | Policy directly (DPO, CPL) |
|---|---|---|
| Evidence | A reward fitted to 12 ranked games beats the best of them on 7 of 8 Atari games, but on Pong prefers long, undecided games ([[brown2019extrapolating#C1]], [[brown2019extrapolating#C5]]). 5,500 human labels do about as well as synthetic ones, or slightly worse ([[christiano2017deep#C4]]) | None in the notes: a named gap |
| Preferences | (a) fits T-REX: whole ranked games, no actions needed ([[brown2019extrapolating#A2]]), a true ranking ([[brown2019extrapolating#A1]]), score and lives hidden ([[brown2019extrapolating#A5]]). (d) fits Christiano: 1 to 2 s clips ([[christiano2017deep#A2]]), judged while training runs ([[christiano2017deep#A3]]), so it costs the user's time | (b) looks best: both sides start from the same state, so the pair compares the actions and not the luck of the stage. The actions must be recorded; ours are |
| Reference policy | Not required, but useful as a brake. Limiting optimisation is advised ([[skalse2022defining#C10]]), though for a language model a KL penalty only acted like early stopping ([[gao2023scaling#C7]]). In Minecraft, RL without a pull to the pretrained policy forgot skills ([[baker2022video#C11]]) | Central: the policy starts from it and is held near it. Our imitation network is too weak: alone it reaches distance 1,422 to 1,640, against 1,532 for random play (`2026-12-12-gunbird-2x2`). The best PPO checkpoint is the better choice, and its own games can supply the pairs |
| Main risk | Over-optimising the model, late in training ([[gao2023scaling#C1]]) | Unknown here: whether it over-optimises too, and whether staying near a policy that never beat the boss can find a win |

### How a reward gets hacked

- **It can happen in a shooter, just by training longer.** In Riverraid a proxy with the right terms but wrong weights was hacked over training: the true score first rose with the proxy, then fell ([[pan2022effects#C1]], [[pan2022effects#C2]]). Shared weights that are wrong for one game are this kind of error. A second Riverraid proxy, staying alive with few shots, held up as models grew, but some agents exploited a simulator bug that halts the plane ([[pan2022effects#C6]]). In some other environments the true reward drops suddenly at a threshold, which earlier trends don't predict ([[pan2022effects#C3]]). The study has nine hand-built proxies ([[pan2022effects#A3]]).
- **Good correlation doesn't prevent it.** Proxies positively correlated with the true reward were still hacked ([[pan2022effects#C8]]), so an offline ranking test can't clear a reward. Games have cases of their own: a NetHack agent with a learned plus a task reward reached "success" by a hallucination trick ([[klissarov2024motif#C7]]); Pokémon agents clung on in lost positions ([[grigsby2025pokemon#C15]]), much like our first reward's stalling.
- **No choice of weights rules it out.** Over all stationary policies, any two rewards that can't be hacked against each other are equivalent or trivial ([[skalse2022defining#C1]]). That says a hacking policy exists, not that training finds it ([[skalse2022defining#A5]]), and is proved for finite environments ([[skalse2022defining#A1]]). The authors call learned rewards almost certainly hackable, and advise limiting the policies or the optimisation, then validating ([[skalse2022defining#C10]]).
- **A fixed learned reward is over-optimised.** Against a language reward model, the true score rises, then falls as the policy moves away from its start ([[gao2023scaling#C1]]); more data delays it ([[gao2023scaling#C3]]). That model is static ([[gao2023scaling#A2]]), like a reward fitted once to ranked play. It isn't like a resource value that keeps learning during training, which neither this result nor the potential's proof covers ([[ng1999policy#A8]]). A frozen potential is static too, but isn't a reward maximised by itself (our inference).

### Reward size across games

| Claim | Says | Against our setting |
|---|---|---|
| [[mnih2015human#C2]], [[vanhasselt2016magnitude#C7]], [[vanhasselt2016magnitude#C11]] | Clipping to the sign lets one learning rate suit all games, but can hurt where sizes matter. Unclipped and unnormalised, no one step size suits all; unclipping changes what is learned, for better or worse | We clip the score now; for our first ship that hides power's gain (97% more points, 4% fewer scoring steps). The second paper is Double DQN at 200M frames ([[vanhasselt2016magnitude#A5]]) |
| [[hessel2019popart#C2]], [[hessel2019popart#C7]], [[hafner2024mastering#C14]] | PopArt repairs unclipped multi-game training; learned scales differ by orders of magnitude between games. Dreamer instead divides by a return percentile range, floored at 1: stable across domains, where standard deviation wasn't | PopArt: 10B frames, tuned by a population ([[hessel2019popart#A8]], [[hessel2019popart#A5]]). Dreamer isn't PPO ([[hafner2024mastering#A8]]) |

### Compatibility: a frozen resource potential on top of outcome terms

Conditional on the open rows: adding γΦ(s') − Φ(s), with Φ learned once from the typed resource state and then frozen, leaves the best policy for the outcome terms unchanged, and can help only where our critic is wrong about resources.

Assume:
- S1: Φ is frozen before training, reads only the typed resource state and is 0 at game over
- S2: the policy sees pixels, not that state, and trains with PPO at γ = 0.995

| Claim | Assumptions |
|---|---|
| [[ng1999policy#C1]] | [[ng1999policy#A1]], [[ng1999policy#A2]], [[ng1999policy#A3]], [[ng1999policy#A4]] |
| [[ng1999policy#C3]] | [[ng1999policy#A1]], [[ng1999policy#A2]], [[ng1999policy#A3]], [[ng1999policy#A4]], [[ng1999policy#A8]] |
| [[schulman2016generalized#C5]] | [[schulman2016generalized#A2]] |

Union: S1, S2, [[ng1999policy#A1]], [[ng1999policy#A2]], [[ng1999policy#A3]], [[ng1999policy#A4]], [[ng1999policy#A8]], [[schulman2016generalized#A2]]

| Pair | Status | Gap | What would close it |
|---|---|---|---|
| [[ng1999policy#A1]] / S2 | unverified | The proof is for finite states that the policy can see; ours sees four frames | experiment: train with and without the potential, compare one-credit progress |
| [[ng1999policy#A2]] / S2 | unverified | It protects the discounted optimum at our γ (about 13 s of reach), not one-credit progress itself | experiment: rank whole games by discounted return and by progress |
| [[schulman2016generalized#A2]] / S1 | unverified | A critic that learns Φ away leaves no gain | experiment: the critic's error on power, with and without the potential |

### Compatibility: shared outcome weights with per-game rescaling

Conjecture (two rows conflict): the same outcome weights, with returns rescaled by a running statistic of each game, train every shmup with no per-game number.

Assume:
- S3: the reward is outcome terms with shared weights, not the game's score alone
- S4: one PPO learner on one consumer GPU, tens of millions of steps, no population

| Claim | Assumptions |
|---|---|
| [[hessel2019popart#C2]] | [[hessel2019popart#A1]], [[hessel2019popart#A2]], [[hessel2019popart#A3]], [[hessel2019popart#A4]], [[hessel2019popart#A5]], [[hessel2019popart#A6]], [[hessel2019popart#A8]] |
| [[vanhasselt2016magnitude#C7]] | [[vanhasselt2016magnitude#A5]] |
| [[hafner2024mastering#C14]] | [[hafner2024mastering#A1]], [[hafner2024mastering#A2]], [[hafner2024mastering#A3]], [[hafner2024mastering#A4]], [[hafner2024mastering#A8]], [[hafner2024mastering#A10]] |

Union: S3, S4, [[hessel2019popart#A1]], [[hessel2019popart#A2]], [[hessel2019popart#A3]], [[hessel2019popart#A4]], [[hessel2019popart#A5]], [[hessel2019popart#A6]], [[hessel2019popart#A8]], [[vanhasselt2016magnitude#A5]], [[hafner2024mastering#A1]], [[hafner2024mastering#A2]], [[hafner2024mastering#A3]], [[hafner2024mastering#A4]], [[hafner2024mastering#A8]], [[hafner2024mastering#A10]]

| Pair | Status | Gap | What would close it |
|---|---|---|---|
| [[hessel2019popart#A8]] / S4 | conflicts | About 10B frames against our tens of millions | experiment: two games, with and without rescaling |
| [[hessel2019popart#A5]] / S4 | conflicts | Its settings were tuned by a population while training | experiment: the same, at our fixed settings |
| [[hessel2019popart#A1]] / S4 | unverified | All games share one learner there; we may train one at a time | experiment: two games in one learner against one at a time |
| [[vanhasselt2016magnitude#A5]] / S3 | unverified | It rescales raw scores with Double DQN; outcome terms may already be of similar size | experiment: log each term's return per game offline |
| [[hafner2024mastering#A8]] / S4 | unverified | Dreamer with its own fixed settings, not PPO | experiment: percentile against PopArt rescaling in PPO |

### Compatibility: a reward learned from ranked recordings

Conjecture (one row conflicts): a reward fitted once, offline, to the user's and agents' games ranked by one-credit progress could replace the hand-built dense terms, also inside a boss fight.

Assume:
- S5: rankings come from one-credit progress, over games of one shmup, with no labels during training
- S6: the reward net sees frames with score, lives and stock display masked

| Claim | Assumptions |
|---|---|
| [[brown2019extrapolating#C6]] | [[brown2019extrapolating#A1]], [[brown2019extrapolating#A2]], [[brown2019extrapolating#A3]], [[brown2019extrapolating#A5]], [[brown2019extrapolating#A7]] |
| [[christiano2017deep#C6]] | [[christiano2017deep#A1]], [[christiano2017deep#A3]], [[christiano2017deep#A10]] |

Union: S5, S6, [[brown2019extrapolating#A1]], [[brown2019extrapolating#A2]], [[brown2019extrapolating#A3]], [[brown2019extrapolating#A5]], [[brown2019extrapolating#A7]], [[christiano2017deep#A1]], [[christiano2017deep#A3]], [[christiano2017deep#A10]]

| Pair | Status | Gap | What would close it |
|---|---|---|---|
| [[christiano2017deep#A3]] / S5 | conflicts | It learns from labels during training; without them its predictor captured only part of the reward | experiment: refit on the agent's own games, ranked automatically |
| [[brown2019extrapolating#A1]] / S5 | unverified | Games that all end at the first boss barely differ in progress, so there is little to rank | experiment: count distinct ranks in the recordings |
| [[brown2019extrapolating#A3]] / S6 | unverified | A few frames can't show a resource whose use comes 10 s later | experiment: held-out ranking accuracy at the boss |

## Conflicts

- **Does reward-free APT help from pixels?** On Atari it beats methods without pretraining in the median ([[liu2021behavior#C2]]); in URLB's control tasks it is below scratch on all 12 ([[laskin2021urlb#C11]]). Domain, code and pretraining length differ; the later note records the failure to reproduce APT's own control gains.
- **Should a lost life end the episode?** It speeds learning on the five Atari games shown ([[kapturowski2019recurrent#C14]]), but another paper advises against it as game-specific and possibly harmful ([[machado2018revisiting#C8]]). One reports speed, the other a protocol; for one-credit play it would also hide the later lives (our inference).
- **Can a learned reward beat the true one?** Yes in NetHack ([[klissarov2024motif#C1]]) and, slightly, on MuJoCo with 1,400 labels ([[christiano2017deep#C1]]); it also failed on Hero and Pong ([[brown2019extrapolating#C5]]) and was hacked ([[klissarov2024motif#C7]]). Game and coverage of the data differ.

## Gaps

- paper: training a policy directly from preferences: DPO (Rafailov et al. 2023), CPL (Hejna et al. 2024), and over-optimisation in direct alignment (Rafailov et al. 2024).
- paper: outcome terms with the same weights across many games, and how such a shared reward is hacked (the hacking evidence is on fixed proxies in single environments, [[pan2022effects#A3]], [[gao2023scaling#A2]]); a learned value of game resources used as a potential, or one that changes during training; a critic given game state the policy doesn't see. No claim found for any of these.
- experiment: everything under "Open questions" below.

## What it means for us

Build the reward from the few outcome terms whose sign never changes, rescale per game by a running statistic, and give no resource an assigned weight. First decide what progress means inside a boss fight, since that is where every agent stops and the outcome terms alone have given no signal to learn from. Treat the learned resource value and any learned reward as hypotheses: check them offline before a training run, and watch true progress during it.

### What the evidence supports

- Shared weights for progress, goal and game over; a small life term. "No per-game tuning" can hold for the numbers. Each game still needs a memory map to read the terms, which is work, not tuning. Score stays out of the judging, and is at most a small rescaled part of the reward.
- A typed resource state used where it can't be farmed: as a frozen potential, or as an extra critic input.
- Offline scoring first, since it costs no training, but only **to reject** candidates that rank games wrongly. It can't approve one: LLM-written rewards that scored better often correlated weakly with the human reward ([[ma2024eureka#C6]]), and proxies that correlate well can still be hacked ([[pan2022effects#C8]]), and a reward fitted offline can fail once the policy moves ([[christiano2017deep#C6]]). So every run also logs one-credit progress against the training return, and the agent kept is the one with the best progress, not the last.

### What it rules out

- Shared weights on bomb use, pickups or power, whose sign changes between games; and a plain bonus for resources even with a learned weight, since outside the potential form nothing protects the optimum ([[ng1999policy#C2]]).
- As a first step at our budget: curiosity as the only reward, skill discovery, Go-Explore as published, LLM reward search with full trainings, and rewards from video or adversarial imitation: they need expert play or narrated video of every game, and VIPER is weak on the two games closest to shmups ([[escontrela2023video#C3]]).

### Open questions, and the cheapest check for each

| Question | Cheapest check |
|---|---|
| Does the candidate return rank games as one-credit progress does? | Offline: compute each candidate on stored recordings and agent games; report rank agreement, and the worst-ranked pairs |
| What signals progress inside a boss fight? | Offline: on stored boss fights, compare boss health, phase, and scoring steps with who got closest to winning |
| Do resources predict progress, by type, and does that carry to a second game? | Offline: predict remaining progress from the typed state, then test on another game's recordings, one with sidegrades. Also set a resource in a savestate and replay, as done for power, since good players both hold more and get further |
| Does the potential help, or does the critic already do it? | A few-seed Gunbird run with and without it, reading the critic's error on power, and whether distance falls while return still rises |
| Can preferences teach the boss, by either route? | Offline: make savestate pairs at the boss with the best checkpoint; count how many aren't ties, and test a reward model's accuracy on held-out pairs. The same pairs serve both routes |
| Would curiosity farm bullets and explosions? | Offline: score stored games with an RND bonus; see if it peaks on bombs or on new stage parts |

### Decisions for the user

| Decision | Options | What the evidence leans to |
|---|---|---|
| Progress at a boss | (a) boss health or phase from memory; (b) scoring steps, as now; (c) learned from ranked play | (a) where it can be mapped, (b) as fallback; (c) is untested |
| Lost life | (a) fixed penalty; (b) lives inside the resource potential; (c) none, only lost future reward | (b) or a small (a); a large one taught stalling |
| Score | (a) none; (b) small, rescaled per game; (c) sign only, as now | (b) or (c) while nothing else is dense; (a) once boss progress exists |
| Resource value | (a) leave it to the critic; (b) typed state as extra critic input; (c) frozen learned potential | (a) as control, then (c). (c) gives power-ups a training signal, which reopens the standing choice of no reward for them; (b) needs a ruling on whether memory may feed the critic |
| Rescaling | (a) PopArt; (b) percentile range; (c) none while training one game | (c) now, (a) or (b) at the second game |
| Reward-free part | (a) none for now; (b) offline check of a bonus, then a small run; (c) a preference route: a reward model first, or the policy directly | (a) or (c) for the boss; (b) for genres that don't scroll by themselves |

<!-- kb:written-against
aytar2018youtube status=read tldr=e0efdfc2 related=748d1457 limitations=0452d4ab experiments=d789759b C1=90b1ca53 C2=133b91b7 C3=8d973f6f C4=4dee2477 C5=8b687562 C6=f8fb09b6 C7=dc0bec3f C8=b8655924 C9=91190769 C10=bade74b5 C11=229133a4 C12=3a6fca9b C13=eaa708b4 C14=99859c65 C15=88b2a933 C16=5bae689d C17=4f1d27b9 A1=e1567d4b A2=776c1df9 A3=a99dfaea A4=182a389e A5=8ead0b79 A6=341e5620 A7=3f7ff7c5 A8=892e3cf4 A9=80d03b9c A10=d231e0f8
badia2020never status=read tldr=6839490e related=d4fdab42 limitations=7bb68980 experiments=d789759b C1=9a2407a6 C2=9f8eff3e C3=a8b2f5cc C4=b52a4336 C5=fb5fb377 C6=0a231249 C7=f4ed3061 C8=24eaf0f3 C9=d29935ba C10=d0918214 C11=c7495ba0 C12=9563ab75 C13=9e2626e9 A1=402c04d1 A2=17a2aa39 A3=b9af41ce A4=21ac127b A5=b3421a74 A6=5a6f8a5c A7=81ade955 A8=c6b6f28d A9=524a22f9
baker2022video status=read tldr=2cbf9f76 related=46c42b98 limitations=87e5abff experiments=d789759b C1=1989db9c C2=c5d92d94 C3=bc64ab92 C4=f0a146a9 C5=05f75a04 C6=2188f63f C7=854c7981 C8=6e14a6ba C9=032c756a C10=c599a2e0 C11=0107d45e C12=3b567943 C13=af9f79b7 C14=79b166d5 C15=aa818590 C16=8d6cc0e2 C17=84e9c3b9 C18=ef0663c4 C19=940a20f2 C20=7b709d2d C21=2992ec34 A1=4c317773 A2=5e38cec8 A3=57abd26f A4=fa48e9b1 A5=331d834f A6=176a1d5c A7=31f53d13 A8=2d57de0f A9=c428774e A10=ff35d401 A11=bd37a382 A12=3f80c2e5 A13=de95212e A14=5330ace1 A15=96a5f1d2 A16=af71865e A17=64fc9915 A18=af4cbec0 A19=cf8588b8 A20=61025a48 A21=c8158222 A22=7a29fe0e A23=80cb2e30 A24=3c23781d A25=8a12cf31
brown2019extrapolating status=read tldr=aad985b9 related=282bbcd1 limitations=379ffd76 experiments=d789759b C1=6a52f0e3 C2=d291ce6f C3=967a73ac C4=cd877213 C5=fba87b1a C6=bf409f9d C7=44508062 C8=c0658653 C9=761c9b91 C10=c22c5f03 C11=f86c6b1d A1=98f6c253 A2=87e5bbe0 A3=2c95c7c7 A4=0420ee69 A5=e93d240c A6=5e173c32 A7=1200b051 A8=341a2ab9 A9=09ffc0b4 A10=98831fd0 A11=60d563c5
burda2019exploration status=read tldr=2990af1b related=962a1e23 limitations=9e4f4266 experiments=d789759b C1=c6baab68 C2=b0a09f48 C3=2573dfe8 C4=cb92c282 C5=ad45f108 C6=c78e7d6f C7=8e881674 C8=a51b8b2a C9=4a8d61b2 C10=792e2456 C11=f0402a87 C12=962685b0 C13=9e8feda0 C14=96761770 C15=7c0fc180 C16=752fa052 C17=e2c3c295 C18=535407c7 C19=fc7eb1f3 A1=b6dc237c A2=fd1f7a7d A3=4adb9ebc A4=52fbe4d7
burda2019largescale status=read tldr=92dccf7b related=5ad9f2dd limitations=0886936d experiments=d789759b C1=2a9ba336 C2=8d1989c6 C3=26e1e50b C4=7ebeed70 C5=cbe75953 C6=7276725c C7=e818b938 C8=2c0ba089 C9=ca08d529 C10=0523264a C11=d91472b1 C12=e65c0fd0 C13=128f376b C14=fb6b5af7 A1=624244df A2=9fe775bd A3=a23317ef A4=0657fec7 A5=d5d72c2d A6=04b92d78 A7=0171fd06
campos2021behavior status=read tldr=c1db6561 related=07c28b87 limitations=4f4a221a experiments=d789759b C1=c9dc54b6 C2=2e49c1d2 C3=83ba9568 C4=08a18fe3 C5=fc962fdb C6=348adbed C7=514f6364 C8=375afe0c C9=df19f8c4 C10=1f0cdcfd C11=542d0e1d A1=33a56cb8 A2=8c583429 A3=1a7f7696 A4=8016af0b A5=253ec6a5 A6=f1f02521
christiano2017deep status=read tldr=8b4c918d related=ceb96d77 limitations=94bb7333 experiments=d789759b C1=64596961 C2=64a25ee4 C3=58736c97 C4=f7186173 C5=f00a9a7b C6=0fd68df3 C7=c212f28f C8=df99dd63 C9=0fc4adff C10=63152ea6 A1=18e8f32e A2=2a5440cd A3=95933d81 A4=905797f1 A5=d7d4c7d7 A6=b82f1500 A7=ca2cafcb A8=efe4e71f A9=e24ec4da A10=ea2c4543
czarnecki2019distilling status=read tldr=309907cf related=3ae00285 limitations=84d9073c experiments=d789759b C1=0f46a215 C2=5e54a10b C3=5570f1cb C4=c5418b87 C5=bcaa8433 C6=110ec42e C7=6d79306e C8=ffad415f C9=90526033 C10=08a633c3 C11=327fb600 C12=3ae156d6 C13=b12f4ec4 C14=5f1d64ec C15=8f64fa55 C16=92815fd2 A1=dc06930d A2=50e401fc A3=ac97c79c A4=fd92c62d A5=8744d908 A6=ec0e40e3 A7=42619c53
ecoffet2021return status=read tldr=4ae89a34 related=fcab61b2 limitations=4809c4e2 experiments=d789759b C1=2845ccf7 C2=9a5d87a1 C3=a6852f1f C4=af15ee1c C5=0e4490cf C6=e8210950 C7=718bc84d C8=9b1cc3fa C9=b982b272 C10=8d21eb64 C11=be450264 C12=b666a468 C13=76aa227b C14=bfca0e01 C15=78fa02cc A1=fa864fcb A2=ddfdd52b A3=5f1c1287 A4=c5ae0665 A5=35c30026 A6=5e0828e4 A7=22be160b
escontrela2023video status=read tldr=81bf9baa related=64eede02 limitations=e2ef0128 experiments=d789759b C1=3d3ca4df C2=1c145754 C3=9f0f90d3 C4=a648118e C5=7eff8247 C6=30f28f3e C7=8ad5ba0c C8=4d9b0011 C9=81470c01 C10=503a29f4 C11=ca513d2e A1=f6f6e059 A2=0a2d6004 A3=1fb1575d A4=fac46ed7 A5=577eedbd A6=a2374f49
eysenbach2019diversity status=read tldr=38b99553 related=7571adbc limitations=993c9608 experiments=d789759b C1=d9250c49 C2=dbaa0929 C3=37079fae C4=58f5b1bb C5=9b206b79 C6=9691a6b1 C7=01c27cd8 C8=a5b22821 C9=f7a41b1e C10=ca30baed C11=7bef69d6 C12=247f6ff1 A1=f1ad9e7f A2=9af64053 A3=28f349d4 A4=375667e6 A5=54f29c51 A6=cd93f9d7 A7=471273ec A8=848aff9a A9=164c3000
fan2022minedojo status=read tldr=9fb4a6ab related=3cf595b7 limitations=6cfd78b6 experiments=d789759b C1=b93cec99 C2=4e4d3308 C3=49c7a6b4 C4=ce193cb7 C5=f957b651 C6=adf9f39a C7=b290626d C8=e1ce1abe C9=b611d81d C10=3ffb8a3a C11=adf35d98 A1=3f08f9a2 A2=a6f23feb A3=42035540 A4=daa3de22 A5=2367a5d8 A6=80b186f2 A7=2b4d55ce
gan2020noisy status=read tldr=d84022bb related=4f63f88a limitations=ecf24275 experiments=d789759b C1=20c8917a C2=e9873515 C3=341d483e C4=9b5a75ef C5=39ed318c C6=3b969274 C7=9347fd45 C8=0484e3be A1=96eb98df A2=2b51e204 A3=0e151a4d A4=55937af1 A5=0a05a2cc
gao2023scaling status=read tldr=c2129e96 related=bd382f87 limitations=14d86b16 experiments=d789759b C1=c9f15ac7 C2=5156ec5b C3=fc58c00b C4=33613155 C5=977bc49a C6=ceae11c6 C7=63f6619b C8=884f35a0 C9=60cf05af C10=1b18a438 C11=e29fc4f3 A1=44e14cc6 A2=b74aadc9 A3=95e9acb1 A4=f2760958 A5=69278a29 A6=8a4836a1
grigsby2025pokemon status=read tldr=1a42ae02 related=dfa3d58d limitations=e703f2c9 experiments=d789759b C1=bf626629 C2=63a3b629 C3=00cddb03 C4=3cd7e902 C5=201268c1 C6=c506b0d7 C7=3ca46c82 C8=4c1a23ea C9=6e26c80e C10=3bfd9454 C11=d8914544 C12=599d1acf C13=8f57bf34 C14=3ef37a18 C15=b4ed04ae C16=8ced0fc5 C17=69f91d75 C18=2174c400 C19=10380cfb C20=d2f5222f C21=841b8637 C22=b502cd3e C23=77929c08 A1=9aff4289 A2=1868dde4 A3=da088668 A4=195c286a A5=046272f0 A6=fd30bda7
hafner2024mastering status=read tldr=d9352b2e related=99e57a6d limitations=d568bdcb experiments=d789759b C1=4142bb25 C2=372f75a8 C3=a51851df C4=b18c8e9c C5=381725e6 C6=2fae9c96 C7=62504dc4 C8=77f7bbee C9=2efa4d3c C10=e472eab0 C11=7e36338a C12=cadba93b C13=36214c80 C14=ce556f32 C15=cedbf2b8 C16=db2f4106 C17=7a38cefd A1=5b0b55a0 A2=320bdfee A3=3e40c9f7 A4=d94c3078 A5=2f78da79 A6=2fb5ba47 A7=41aedcfa A8=7f7bd1aa A9=cd4fb4ba A10=65591f44 A11=1ccf6060 A12=049837b1 A13=26a55f88 A14=5a3167c9 A15=1f26d96a A16=cbaffc86 A17=6a91c647 A18=189cfcd8 A19=e377485d
hessel2019popart status=read tldr=ea2d9e72 related=d672e6cf limitations=b195b939 experiments=d789759b C1=c28a225a C2=d7107da8 C3=ca236425 C4=1ac897c3 C5=ed38a724 C6=616cbc2e C7=48ba0aef C8=66a034fd C9=a41b3a40 C10=3920c55e C11=e2b34e5a C12=a7693703 C13=6fa77bb1 A1=9f8fdedf A2=34982eb0 A3=3b64b0f1 A4=e48ec490 A5=9f605285 A6=63d2f72c A7=eae9bde4 A8=f9452d65
ho2016generative status=read tldr=f8a8f6ea related=e03ffcd9 limitations=9895bd61 experiments=d789759b C1=8026f7f9 C2=54bd4dd9 C3=ad2ba0b3 C4=64ca0888 C5=10e12589 C6=4c0e89df C7=f1e27571 C8=4a9bf7de C9=c5effde7 C10=e301e859 A1=d08f8c60 A2=a7b56ffd A3=a216e979 A4=4c7f1670 A5=6307db6c A6=ea970505 A7=2aa799af A8=c47a9ff1
kapturowski2019recurrent status=read tldr=b589e274 related=dbf1d7ac limitations=076f1a78 experiments=d789759b C1=9ddf011c C2=fed4deb4 C3=bca3074d C4=f573d6df C5=5fa9a9c4 C6=03dd7a63 C7=99338773 C8=d09a40ef C9=78568c81 C10=4572a466 C11=466ffa4c C12=edd0e860 C13=74994a38 C14=1844d52f C15=6721b2d5 A1=6e0f5410 A2=522ead4a A3=7af6a7b1 A4=6f5f7418 A5=406bb45f A6=b4587f6c A7=9a10e464 A8=6b9719da A9=ead75c41 A10=2cd72463
klissarov2024motif status=read tldr=73afd8a1 related=3425edd1 limitations=ede166e7 experiments=d789759b C1=eb2d3ada C2=24aec249 C3=8944885b C4=f0718909 C5=283d756c C6=1a812943 C7=1b5f1dad C8=1de4470b C9=8c11aca7 C10=1b89ceae C11=255a195d C12=4496b85d C13=3d8b3491 C14=645faaea A1=4eca0d49 A2=26b75ce8 A3=f19d43f4 A4=85d7b0c9 A5=f26a6231 A6=a8ad9e9c A7=1e9369a8 A8=5e1caf69
laskin2021urlb status=read tldr=8d306893 related=12f77ca5 limitations=454d5af3 experiments=d789759b C1=bc03058c C2=29ab8907 C3=6df9042b C4=9c66215b C5=397a3921 C6=57f58211 C7=b8376f18 C8=744dd7fa C9=8a4befcc C10=772c9db1 C11=c2622acb A1=293d8be2 A2=b5cffc83 A3=dbdbefd0 A4=19c89b57 A5=9f5f09df A6=bd048f51
liu2021behavior status=read tldr=15f42241 related=ba724261 limitations=98e7909f experiments=d789759b C1=eff3a3bb C2=679f37a7 C3=9ba9b121 C4=6d08164a C5=94135422 C6=132ccf25 C7=a0afccac C8=9f018b9c C9=2ea45b44 C10=6cda3b5d A1=0793d718 A2=910016e7 A3=1942ec05 A4=8a53cb4e A5=0ee8dc28 A6=7170855e A7=b3521b3e
ma2024eureka status=read tldr=6503d7a7 related=17067a83 limitations=c14f8ceb experiments=d789759b C1=872cea26 C2=7b204e48 C3=8269efaf C4=196ea2b7 C5=99f2d005 C6=8a22a527 C7=b0711abb C8=6f3bf222 C9=1ebe226d C10=2c27878a C11=a0da4ed6 C12=d6234790 A1=f7d42e34 A2=adccbe41 A3=572c4b8a A4=b1c3ca2f A5=669db192 A6=3190fbd5 A7=9b1a654e
machado2018revisiting status=read tldr=5479a898 related=01422f53 limitations=e463a10c experiments=d789759b C1=d3cae584 C2=fe5740a8 C3=75e7d265 C4=4dfdda3e C5=81394256 C6=1eb62e83 C7=2c0be1eb C8=ab632ced C9=b1eba58f C10=2af3e60e C11=77b256d2 C12=c1c06c4e C13=c77c7b93 A1=9473b9ef A2=ee48ca10 A3=1325f9bf A4=fe0c0ee5 A5=46bf341c
mnih2015human status=read tldr=3e07a3a8 related=49fc12b9 limitations=7e761d15 experiments=d789759b C1=cb9323e3 C2=e4e2eb39 C3=2f63559e C4=790e63bf C5=0971d113 C6=bc21d6a7 C7=5e4c1018 C8=50d5d501 C9=6da9b941 C10=6ca706e1 C11=b6863e68 C12=38c2c3f6 C13=ebc77f48 C14=86c02f34 C15=000f3e2c C16=3959e6f5 C17=8aea4ccf A1=27091eab A2=44ddd134 A3=a55c2266 A4=cb93f754 A5=c22ac887 A6=dd79ebaa A7=7401463a A8=c265766e
ng1999policy status=read tldr=ad54e965 related=1b8901ad limitations=562e403a experiments=d789759b C1=7a24b973 C2=b14a5658 C3=7601a167 C4=523f1ec5 C5=a0724ded C6=fbadbe16 C7=e0b146f5 A1=97334df4 A2=1a327e11 A3=8c72a900 A4=a7fb9b3d A5=74ad073e A6=6f628f36 A7=ef854363 A8=31a5355a
pan2022effects status=read tldr=050cf244 related=d8ddf718 limitations=8672bf5e experiments=d789759b C1=8a001f6e C2=1e96498c C3=33ff3b28 C4=5015edb8 C5=42b9bbbd C6=935e127a C7=317c4479 C8=83041d4f C9=16604f85 C10=6ff945fa C11=a47d9392 A1=5b4426c8 A2=338dd796 A3=7fb7fdd2 A4=aa812bbb A5=f921c3a9
pathak2017curiosity status=read tldr=d455c997 related=b6eeec7e limitations=6780fbbd experiments=d789759b C1=aaabf6c2 C2=6c38bfb4 C3=f8093259 C4=48ef6196 C5=83699b05 C6=63c82087 C7=cfad9308 C8=4088ccbb A1=ecd1136b A2=be8924d8 A3=cf28d7de A4=ab1f3473 A5=b2c59cf0 A6=8d914645 A7=eddb17c4
savinov2019episodic status=read tldr=27c2ad55 related=59e1d855 limitations=9f9d28b0 experiments=d789759b C1=896adcf9 C2=bdd69891 C3=3efaac47 C4=a327249e C5=594db0d6 C6=cfe4c5ab C7=076d07eb C8=4e3c23a8 C9=2fb0c9b7 C10=0d91ee24 C11=0ebffa00 A1=2d6320df A2=e96a63c5 A3=85ae2bd2 A4=3563714e A5=6937a75a A6=cfc32098 A7=b3caa853
schulman2016generalized status=read tldr=aaf11a99 related=739d0799 limitations=6603fa69 experiments=d789759b C1=913e97d9 C2=56f7d2e2 C3=691fc8c6 C4=74b2022a C5=af70fb07 C6=fb3851ef C7=ac7b56a8 C8=b230cdec C9=700a2011 C10=41ec84a9 C11=f27a2267 C12=b6877504 C13=748ce3ee C14=20ccb212 C15=a79e54bc C16=efef04ed C17=55f65ff7 A1=6053e595 A2=515ba0b3 A3=0c01a4ef A4=e044cc46 A5=17687316 A6=26a7dde5 A7=f837b88a A8=53f33f36 A9=57e000ce A10=6a275481
sekar2020planning status=read tldr=79d67553 related=40eb9f0a limitations=a9015996 experiments=d789759b C1=e2c0c0b5 C2=555129a9 C3=0a02fb3f C4=61a1c60d C5=0eeee4c3 C6=0b09a7c1 C7=f0f62969 A1=576fbed8 A2=70bcd884 A3=9e0c7cd1 A4=5cf25d0e A5=cb9bb5b5 A6=9143f003 A7=af53ae53
skalse2022defining status=read tldr=8e82cb7a related=b1d32f35 limitations=0d9efd3c experiments=d789759b C1=3b9d5c46 C2=ee948bd6 C3=840a064d C4=26194dcf C5=7258bd96 C6=ce62df1a C7=e4e6c223 C8=cea154de C9=cc92b9de C10=9364d487 C11=ad78645f A1=aa523fef A2=088674e3 A3=5785d20c A4=a95b2ca5 A5=dae33afc
vanhasselt2016magnitude status=read tldr=668e0116 related=a37b5b3b limitations=3db036e6 experiments=d789759b C1=a26b0d7e C2=c3be9c80 C3=184fd8f7 C4=db9b3efe C5=ce37d169 C6=04aaf1c8 C7=ce8ebf21 C8=04b5e649 C9=991743f7 C10=b46f6ecd C11=fdd4fb71 C12=600acae2 C13=10c5fb4b A1=0abecf20 A2=94edb985 A3=df59180d A4=03922ce3 A5=c7d033bd A6=4230b8d6 A7=31100a38 A8=9c94d3b2 A9=936b9865 A10=430c7cb7
zakka2021xirl status=read tldr=fc53ca1c related=f62173d7 limitations=0ee1ae86 experiments=d789759b C1=a8e81475 C2=311322e4 C3=9138dab7 C4=cd6eee51 C5=69991ccf C6=673866d1 C7=1812d27f C8=c473afa5 C9=b58a6a9d C10=8717f675 A1=fdd559dc A2=e59cc2e5 A3=1341d523 A4=59d6ddf9 A5=d650e92f A6=20d16ad6 A7=597a71eb A8=eb7c3365 A9=a659350d A10=c1fa94a0 A11=84fc4a44 A12=f7615e8d A13=54ca49f6 A14=07578719 A15=9478c32f A16=ad03ee32 A17=c1945899 A18=b9825eef A19=37f66025 A20=9ce78433 A21=e50acf85
2026-12-09-first-loop status=done plan=74d5de2f results=f424d1ce
2026-12-12-gunbird-2x2 status=done plan=09254e27 results=740af288
2026-12-15-gunbird-gamma status=done plan=5e7790a0 results=fafbfb68
query "reward normalisation across games scale": andrychowicz2021matters badia2020never burda2019largescale chen2020contrastive delfosse2023continuity grigsby2024amago hafner2024mastering henderson2018matters hessel2019popart kapturowski2019recurrent klissarov2024motif kumar2022prefer kumar2023diverse lee2022multigame niizumi2021byol simateam2024instructable simonyan2015very vanhasselt2016magnitude
query "reward shaping optimal policy invariance": christiano2017deep czarnecki2019distilling devin2016modular fickinger2022cross liu2021behavior ng1999policy ni2023decoupling serrano2024crossdomain skalse2022defining zhang2021invariant
query "learned reward from ranked demonstrations or preferences": brown2019extrapolating christiano2017deep hester2018demonstrations kirillov2023segment kirk2023survey klissarov2024motif serrano2024crossdomain skarlinski2024synthesis stadie2017thirdperson zakka2021xirl zhang2026gaze
query "reward-free pretraining curiosity Atari score": burda2019largescale campos2021behavior dean2020hear escontrela2023video liu2021behavior pathak2017curiosity savinov2019episodic sekar2020planning
query "game score reward misaligned with goal": badia2020never brown2019extrapolating burda2019largescale cheng2025jointly correia2023hierarchical derstroff2026relative hafner2022director klissarov2024motif mnih2015human pan2022effects pathak2017curiosity vezhnevets2017feudal wang2023describe zakka2021xirl
query "proxy reward hacking true reward falls": brown2019extrapolating christiano2017deep fickinger2022cross gao2023scaling gupta2017invariant pan2022effects skalse2022defining
-->
