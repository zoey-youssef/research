---
id: ppo-settings-pixel-games
title: Which settings matter most for PPO on a pixel game, and what ranges are sensible?
areas: [rl-algorithms]
queries: [discount factor gamma effect on performance, GAE lambda bias variance advantage estimation, rollout length experience fragments bootstrapping, value function clipping PPO, reward scaling clipping normalisation, learning rate annealing schedule, PPO code-level optimizations that matter, more parallel environments return, learning rate sensitivity actor-critic Atari]
updated: 2026-12-19
---

# Which settings matter most for PPO on a pixel game, and what ranges are sensible?

## Question

Which of these matter most for PPO on a pixel game, and over what ranges: the discount γ, the GAE λ, the rollout
length, value clipping, the reward's scale and the learning-rate schedule? Our setting is a pixel shoot-'em-up
(Gunbird): PPO on stacked frames or an LSTM, discrete actions, a start from recorded human play, and tens of millions
of steps at most. Every link from a claim to that setting below is **untested** by us.

## Short answer

- No claim here sweeps these settings together on a pixel game. The widest sweep is on state-based simulated robots
  (MuJoCo), where the learning rate acts very strongly ([[andrychowicz2021matters#C25]]) and the discount is one of the
  most important settings ([[andrychowicz2021matters#C21]]). On five Atari games, A3C and value-based methods were
  fairly robust to the learning rate ([[mnih2016asynchronous#C14]]).
- γ: on simulated robots, start at 0.99 and tune ([[andrychowicz2021matters#C21]]). On Montezuma's Revenge, with an
  exploration bonus, raising the game reward's γ from 0.99 to 0.999 helped greatly ([[burda2019exploration#C5]]), and
  whether recurrent or convolutional policies did better depended on γ ([[burda2019exploration#C16]]). An adaptive
  controller could include 0.9999 without hurting other Atari games, but one fixed 0.9999 for all was unstable
  ([[badia2020agent57#C12]]).
- λ: 0.9 to 0.99 on simulated robots ([[schulman2016generalized#C12]]); 0.9 did well on short fragments, with modest
  gains from tuning ([[andrychowicz2021matters#C15]]).
- Rollout: on simulated robots, data per update matters ([[andrychowicz2021matters#C19]]) and more parallel
  environments hurt some tasks, likely through shorter fragments ([[andrychowicz2021matters#C18]]). From pixels on
  Montezuma's Revenge, more environments, with more frames, gave higher return ([[burda2019exploration#C6]]). No claim
  gives a range.
- Value clipping: it hurt at every threshold on the robots ([[andrychowicz2021matters#C16]]), and another robot
  ablation does not name it among the changes that mattered ([[engstrom2020implementation#C2]]).
- Reward scale: it matters. Reward scaling was one of the significant choices on robots
  ([[engstrom2020implementation#C2]]); a multi-game Atari learner without clipping or rescaling collapsed
  ([[hessel2019popart#C3]]); clipping changes what is learned ([[vanhasselt2016magnitude#C11]]).
- Learning-rate decay, on simulated robots: one study calls it significant ([[engstrom2020implementation#C2]]), another
  secondary ([[andrychowicz2021matters#C27]]).

## Evidence

### Which settings weigh most

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[andrychowicz2021matters#C25]] | (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) Learning rate influences performance very strongly; Adam's 3e-4 performs well on all tasks and is called a safe default (optimizer study sweep {3e-5, 1e-4, 3e-4, 1e-3}) | [[andrychowicz2021matters#A1]], [[andrychowicz2021matters#A2]], [[andrychowicz2021matters#A3]], [[andrychowicz2021matters#A4]], [[andrychowicz2021matters#A5]], [[andrychowicz2021matters#A6]], [[andrychowicz2021matters#A7]], [[andrychowicz2021matters#A8]], [[andrychowicz2021matters#A11]] | read | - |
| [[andrychowicz2021matters#C21]] | (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) (iteration size 2048 over 256 envs) Discount γ {0.95, 0.97, 0.99, 0.999}: performance depends heavily on it and 0.99 is reasonable on all five tasks; it is one of the most important hyperparameters. Recommendation: tune per task, starting at 0.99 | [[andrychowicz2021matters#A1]], [[andrychowicz2021matters#A2]], [[andrychowicz2021matters#A3]], [[andrychowicz2021matters#A4]], [[andrychowicz2021matters#A5]], [[andrychowicz2021matters#A6]], [[andrychowicz2021matters#A7]], [[andrychowicz2021matters#A8]], [[andrychowicz2021matters#A9]], [[andrychowicz2021matters#A11]] | read | - |
| [[andrychowicz2021matters#C19]] | (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) Minibatch size {64, 128, 256} does not appear to hurt sample efficiency, so it can be raised for faster iterations, whereas iteration size (transitions per policy iteration, {512 to 4096}) affects performance quite significantly and should be tuned | [[andrychowicz2021matters#A1]], [[andrychowicz2021matters#A2]], [[andrychowicz2021matters#A3]], [[andrychowicz2021matters#A4]], [[andrychowicz2021matters#A5]], [[andrychowicz2021matters#A6]], [[andrychowicz2021matters#A7]], [[andrychowicz2021matters#A8]], [[andrychowicz2021matters#A9]], [[andrychowicz2021matters#A11]] | read | - |
| [[engstrom2020implementation#C2]] | In the 2^4 ablation of value clipping, reward scaling, initialization and learning-rate annealing (Humanoid-v2 and Walker2d-v2, PPO, 5 seeds per configuration and a learning-rate grid, best learning rate per configuration), reward scaling, Adam annealing and network initialization each significantly change the distribution of final rewards and were needed for the highest PPO reward in the grid; the caption does not name value clipping among them | [[engstrom2020implementation#A1]], [[engstrom2020implementation#A2]], [[engstrom2020implementation#A3]], [[engstrom2020implementation#A5]] | read | - |

### Discount

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[schulman2016generalized#C2]] | γ and λ play different roles: γ mainly sets the scale of V^{π,γ} and γ < 1 biases the policy gradient whatever the value function's accuracy, while λ < 1 introduces bias only when the value function is inaccurate | [[schulman2016generalized#A1]], [[schulman2016generalized#A2]] | read | - |
| [[schulman2016generalized#C6]] | Using γ < 1 corresponds to dropping the effects of an action on rewards more than about 1/(1 − γ) steps later, so its error is small if those effects decay quickly | [[schulman2016generalized#A1]], [[schulman2016generalized#A4]] | read | - |
| [[burda2019exploration#C5]] | On Montezuma's Revenge, raising gamma_E from 0.99 to 0.999 at gamma_I 0.99 greatly improves return, and also raising gamma_I to 0.999 hurts. CNN policy; 5 seeds per footnote 1 but 10 per Table 6; the authors say these runs used an earlier code version and that results on this game are dominated by outliers | [[burda2019exploration#A1]], [[burda2019exploration#A3]], [[burda2019exploration#A4]] | read | - |
| [[burda2019exploration#C16]] | On Montezuma's Revenge, RNN policies are worse than CNN ones at gamma_E 0.99 but better at every scale at gamma_E 0.999 | [[burda2019exploration#A1]], [[burda2019exploration#A3]], [[burda2019exploration#A4]] | read | - |
| [[badia2020agent57#C12]] | The adaptive meta-controller lets very high discounts (gamma = 0.9999) be included without hurting other games, and enhances R2D2's final CHNS by nearly 20% on the challenging set; fixing gamma = 0.9999 for all games was unstable | [[badia2020agent57#A1]], [[badia2020agent57#A2]], [[badia2020agent57#A4]] | read | - |
| [[kapturowski2019recurrent#C8]] | Clipped rewards or γ = 0.99 give mixed effects against R2D2 across five games, better on some and worse on others; only the feed-forward ablation is always worse | [[kapturowski2019recurrent#A6]] | read | - |

### GAE λ

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[schulman2016generalized#C3]] | Empirically the best λ is much lower than the best γ, likely because λ introduces far less bias than γ when the value function is reasonably accurate | [[schulman2016generalized#A1]], [[schulman2016generalized#A2]], [[schulman2016generalized#A3]], [[schulman2016generalized#A5]], [[schulman2016generalized#A6]], [[schulman2016generalized#A7]], [[schulman2016generalized#A8]], [[schulman2016generalized#A9]], [[schulman2016generalized#A10]] | read | - |
| [[schulman2016generalized#C8]] | On 3D biped locomotion (MuJoCo, 33 state dimensions, 10 actuators, 100-50-25 tanh nets, 50,000 timesteps per batch, 9 seeds) the best performance is at γ in [0.99, 0.995] and λ in [0.96, 0.99] | [[schulman2016generalized#A1]], [[schulman2016generalized#A2]], [[schulman2016generalized#A5]], [[schulman2016generalized#A6]], [[schulman2016generalized#A7]], [[schulman2016generalized#A8]], [[schulman2016generalized#A9]], [[schulman2016generalized#A10]] | read | - |
| [[schulman2016generalized#C12]] | Across the simulated robotic locomotion experiments, an intermediate λ in [0.9, 0.99] usually gives the best performance | [[schulman2016generalized#A1]], [[schulman2016generalized#A2]], [[schulman2016generalized#A5]], [[schulman2016generalized#A6]], [[schulman2016generalized#A7]], [[schulman2016generalized#A8]], [[schulman2016generalized#A9]], [[schulman2016generalized#A10]] | read | - |
| [[andrychowicz2021matters#C15]] | (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) (iteration size 2048 over 64-256 envs) GAE or V-trace λ ({0.8, 0.9, 0.95, 0.99}, V-trace also 1.0): 0.9 performs well on all tasks with either; tuning it per task may give modest gains. Recommendation: GAE with λ = 0.9 | [[andrychowicz2021matters#A1]], [[andrychowicz2021matters#A2]], [[andrychowicz2021matters#A3]], [[andrychowicz2021matters#A4]], [[andrychowicz2021matters#A5]], [[andrychowicz2021matters#A6]], [[andrychowicz2021matters#A7]], [[andrychowicz2021matters#A8]], [[andrychowicz2021matters#A9]], [[andrychowicz2021matters#A11]] | read | - |

### Rollout length

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[andrychowicz2021matters#C18]] | (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) More parallel environments ({64, 128, 256}, iteration size {512, 1024, 2048, 4096}) sharply lower performance on some tasks, likely from shorter experience fragments and earlier bootstrapping, though they usually speed wall-clock training given enough CPU cores | [[andrychowicz2021matters#A1]], [[andrychowicz2021matters#A2]], [[andrychowicz2021matters#A3]], [[andrychowicz2021matters#A4]], [[andrychowicz2021matters#A5]], [[andrychowicz2021matters#A6]], [[andrychowicz2021matters#A7]], [[andrychowicz2021matters#A8]], [[andrychowicz2021matters#A9]], [[andrychowicz2021matters#A11]] | read | - |
| [[burda2019exploration#C6]] | On Montezuma's Revenge, 32, 128 and 1,024 parallel environments (0.5, 2 and 16B frames at an equal number of updates; 5 seeds) give higher mean return with more environments, for CNN and RNN policies; the effect seems to saturate earlier for the CNN | [[burda2019exploration#A1]], [[burda2019exploration#A3]], [[burda2019exploration#A4]] | read | - |
| [[vezhnevets2017feudal#C5]] | An LSTM baseline with BPTT unroll 100 is much worse than with 40, while FuN trains well at BPTT 400 thanks to the dilated LSTM | [[vezhnevets2017feudal#A1]], [[vezhnevets2017feudal#A5]], [[vezhnevets2017feudal#A7]] | read | - |

The λ study's fragments were only 8 to 32 steps per environment, by the note's own division
([[andrychowicz2021matters]], "Implementation notes"). The LSTM unroll result ([[vezhnevets2017feudal#C5]]) is for a
baseline, not for PPO.

Pixel-game agents used these, none sweeping λ or rollout length (from the notes' method sections, as γ, λ, steps):
[[schulman2017proximal]] on Atari 0.99, 0.95, 128; [[cobbe2020procedural]] on Procgen 0.999, 0.95, 256;
[[nichol2018gotta]] on Sonic 0.99, 0.95, 8192; [[burda2019exploration]] on Atari, game reward, 0.999, 0.95, 128.

### Value clipping

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[andrychowicz2021matters#C16]] | (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) (iteration size 2048 over 64-256 envs) PPO-style value-loss clipping hurts performance at every threshold tried ({0.001, 0.01, 0.1, 1.0}, against none), and Huber loss does worse than MSE on all five tasks whatever its delta. Recommendation: use neither | [[andrychowicz2021matters#A1]], [[andrychowicz2021matters#A2]], [[andrychowicz2021matters#A3]], [[andrychowicz2021matters#A4]], [[andrychowicz2021matters#A5]], [[andrychowicz2021matters#A6]], [[andrychowicz2021matters#A7]], [[andrychowicz2021matters#A8]], [[andrychowicz2021matters#A9]], [[andrychowicz2021matters#A11]] | read | - |

### Reward scale

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[andrychowicz2021matters#C12]] | (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) Value-function normalisation (value clipping disabled in this study) matters a lot but by task: crucial on HalfCheetah and Humanoid, slight help on Hopper and Ant, significant harm on Walker2d. Recommendation: check whether it helps | [[andrychowicz2021matters#A1]], [[andrychowicz2021matters#A2]], [[andrychowicz2021matters#A3]], [[andrychowicz2021matters#A4]], [[andrychowicz2021matters#A5]], [[andrychowicz2021matters#A6]], [[andrychowicz2021matters#A7]], [[andrychowicz2021matters#A8]], [[andrychowicz2021matters#A11]] | read | - |
| [[hessel2019popart#C3]] | PopArt-IMPALA performs almost the same with and without clipping, while IMPALA collapses to near 0 median without it | [[hessel2019popart#A1]], [[hessel2019popart#A2]], [[hessel2019popart#A3]], [[hessel2019popart#A4]], [[hessel2019popart#A5]], [[hessel2019popart#A6]], [[hessel2019popart#A8]] | read | - |
| [[vanhasselt2016magnitude#C11]] | Unclipped rewards change the learned behaviour: in Ms. Pac-Man the Pop-Art agent hunts ghosts; in Time Pilot it shoots the mothership to advance levels yet scores less in the long run than the clipped agent's strategy | [[vanhasselt2016magnitude#A5]], [[vanhasselt2016magnitude#A7]], [[vanhasselt2016magnitude#A10]] | read | - |

### Learning rate and its schedule

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[andrychowicz2021matters#C27]] | (MuJoCo state-based, 5 tasks, 1-2M steps, return averaged over training) Linearly decaying the learning rate to 0 raises performance on 4 of 5 tasks, by very little except on Ant (+15%); it is of secondary importance | [[andrychowicz2021matters#A1]], [[andrychowicz2021matters#A2]], [[andrychowicz2021matters#A3]], [[andrychowicz2021matters#A4]], [[andrychowicz2021matters#A5]], [[andrychowicz2021matters#A6]], [[andrychowicz2021matters#A7]], [[andrychowicz2021matters#A8]], [[andrychowicz2021matters#A11]] | read | - |
| [[mnih2016asynchronous#C14]] | For each method and game there is usually a range of learning rates giving good scores, and almost no zero scores inside it, so all four methods are fairly robust to learning rate and initial weights and do not collapse or diverge once learning (five Atari games, 50 learning rates and initialisations) | [[mnih2016asynchronous#A1]], [[mnih2016asynchronous#A2]], [[mnih2016asynchronous#A3]], [[mnih2016asynchronous#A4]], [[mnih2016asynchronous#A6]], [[mnih2016asynchronous#A10]], [[mnih2016asynchronous#A11]] | read | - |
| [[jaderberg2017population#C9]] | Training DM Lab UNREAL with the final hyperparameters PBT found (labelled top 3) gives 0.75 against 1.22 for adaptive PBT: the schedule matters, not just good values. The paper does not state this ablation's population or levels; its 1.22 equals the population-20 bar of Fig. 5c (reader's inference) | [[jaderberg2017population#A1]], [[jaderberg2017population#A2]], [[jaderberg2017population#A3]], [[jaderberg2017population#A4]], [[jaderberg2017population#A5]], [[jaderberg2017population#A6]], [[jaderberg2017population#A7]], [[jaderberg2017population#A8]] | read | - |
| [[jaderberg2017population#C10]] | PBT discovers schedules such as learning-rate decay and, on DM Lab nav_maze_random_goal_01, growing unroll length | [[jaderberg2017population#A1]], [[jaderberg2017population#A2]], [[jaderberg2017population#A3]], [[jaderberg2017population#A4]], [[jaderberg2017population#A5]], [[jaderberg2017population#A7]] | read | - |

The PPO paper's Atari runs anneal both the step size and the clip range linearly to zero
([[schulman2017proximal#A13]]).

### What γ and λ mean in our steps (our arithmetic, untested)

GAE sums the critic's errors with weight γλ per step ([[schulman2016generalized#C5]]), and γ < 1 amounts to dropping
effects more than about 1/(1 − γ) steps later ([[schulman2016generalized#C6]]). The weights decay gradually, so these
are time constants, not cutoffs. At 15 decisions a second (60 frames a second, one decision every 4):

| γ, λ | Time constant 1/(1 − γ) | Direct, 1/(1 − γλ) |
|---|---|---|
| 0.995, 0.95 | 200 steps, 13 s | 18 steps, 1.2 s |
| 0.995, 0.99 | 200 steps, 13 s | 67 steps, 4.5 s |
| 0.999, 0.99 | 1000 steps, 67 s | 91 steps, 6.1 s |

A rollout of 128 steps is 8.5 s and one of 512 steps 34 s. Past the rollout's end the advantage rests on the critic's
guess ([[schulman2017proximal#A3]]), so near its end a long time constant is cut short.

### Compatibility: a search range for γ and λ

Conjecture (several rows conflict): search γ in 0.99 to 0.999 and λ in 0.9 to 0.99 for PPO on the shmup.

Assume:
- S1: the observations are game pixels, stacked or through an LSTM
- S2: the learner is PPO with tens of millions of steps at most
- S3: the actions are discrete
- S4: the policy starts from imitating recorded human play, not from scratch
- S5: there is no exploration bonus

| Claim | Assumptions |
|---|---|
| [[schulman2016generalized#C12]] | [[schulman2016generalized#A1]], [[schulman2016generalized#A2]], [[schulman2016generalized#A5]], [[schulman2016generalized#A6]], [[schulman2016generalized#A7]], [[schulman2016generalized#A8]], [[schulman2016generalized#A9]], [[schulman2016generalized#A10]] |
| [[andrychowicz2021matters#C15]] | [[andrychowicz2021matters#A1]], [[andrychowicz2021matters#A2]], [[andrychowicz2021matters#A3]], [[andrychowicz2021matters#A4]], [[andrychowicz2021matters#A5]], [[andrychowicz2021matters#A6]], [[andrychowicz2021matters#A7]], [[andrychowicz2021matters#A8]], [[andrychowicz2021matters#A9]], [[andrychowicz2021matters#A11]] |
| [[andrychowicz2021matters#C21]] | [[andrychowicz2021matters#A1]], [[andrychowicz2021matters#A2]], [[andrychowicz2021matters#A3]], [[andrychowicz2021matters#A4]], [[andrychowicz2021matters#A5]], [[andrychowicz2021matters#A6]], [[andrychowicz2021matters#A7]], [[andrychowicz2021matters#A8]], [[andrychowicz2021matters#A9]], [[andrychowicz2021matters#A11]] |
| [[burda2019exploration#C5]] | [[burda2019exploration#A1]], [[burda2019exploration#A3]], [[burda2019exploration#A4]] |

Union: S1, S2, S3, S4, S5, [[schulman2016generalized#A1]], [[schulman2016generalized#A2]], [[schulman2016generalized#A5]], [[schulman2016generalized#A6]], [[schulman2016generalized#A7]], [[schulman2016generalized#A8]], [[schulman2016generalized#A9]], [[schulman2016generalized#A10]], [[andrychowicz2021matters#A1]], [[andrychowicz2021matters#A2]], [[andrychowicz2021matters#A3]], [[andrychowicz2021matters#A4]], [[andrychowicz2021matters#A5]], [[andrychowicz2021matters#A6]], [[andrychowicz2021matters#A7]], [[andrychowicz2021matters#A8]], [[andrychowicz2021matters#A9]], [[andrychowicz2021matters#A11]], [[burda2019exploration#A1]], [[burda2019exploration#A3]], [[burda2019exploration#A4]]

| Pair | Status | Gap | What would close it |
|---|---|---|---|
| [[schulman2016generalized#A6]] / S1 | conflicts | state vectors, no images | experiment: vary λ on the shmup |
| [[schulman2016generalized#A5]] / S2 | conflicts | TRPO, not PPO | experiment: vary λ under PPO |
| [[schulman2016generalized#A6]] / S3 | conflicts | continuous torques, not discrete actions | experiment: vary λ on the shmup |
| [[schulman2016generalized#A10]] / S4 | conflicts | trained from scratch; the critic we start from differs | experiment: vary λ after imitation |
| [[andrychowicz2021matters#A11]] / S4 | conflicts | trained from scratch | experiment: vary γ and λ after imitation |
| [[burda2019exploration#A4]] / S5 | conflicts | its Table 5 settings include an exploration bonus | experiment: γ 0.999 without a bonus |
| [[andrychowicz2021matters#A3]] / S1 | conflicts | state vectors, no images | experiment: vary γ and λ on the shmup |
| [[andrychowicz2021matters#A4]] / S3 | conflicts | Gaussian policy over continuous actions | experiment: the same runs |
| [[andrychowicz2021matters#A5]] / S2 | unverified | 1M to 2M steps; the best γ may move with a longer run | experiment: compare arms at more than one length |
| [[burda2019exploration#A3]] / S2 | conflicts | billions of frames | experiment: γ 0.999 at our budget |

## Conflicts

- **Learning-rate decay.** Annealing significantly changes final rewards and was needed for the best PPO result
  ([[engstrom2020implementation#C2]]); decay raises performance on 4 of 5 tasks by very little except one
  ([[andrychowicz2021matters#C27]]). Both are MuJoCo. The first is a full ablation on two tasks at the best learning
  rate, the second a 95th percentile over random settings on five tasks at 1M to 2M steps; which explains the gap is
  not known.
- **Learning-rate sensitivity.** Very strong on robots under PPO-family training ([[andrychowicz2021matters#C25]]);
  fairly robust on five Atari games for A3C and value-based methods ([[mnih2016asynchronous#C14]]). Method, task and
  the range of rates differ, so neither settles PPO on pixels. On DM Lab, too, the schedule mattered
  ([[jaderberg2017population#C9]]).
- **Reward scaling and normalisation.** Reward scaling was needed for the best PPO result on two tasks
  ([[engstrom2020implementation#C2]]); value normalisation significantly harmed one of them, Walker2d
  ([[andrychowicz2021matters#C12]]). These are different operations; the second paper's note records the difference and
  the authors' possible reason, value clipping being disabled ([[andrychowicz2021matters]], "Limitations").
- **Parallel environments.** More of them hurt some robot tasks, likely through shorter fragments
  ([[andrychowicz2021matters#C18]]), and helped PPO from pixels ([[burda2019exploration#C6]]). The second held the
  number of updates equal, so more environments also meant more frames.
- **High discounts.** γ 0.999 helped greatly on Montezuma's Revenge ([[burda2019exploration#C5]]), a fixed 0.9999 was
  unstable ([[badia2020agent57#C12]]), and on robots the note's plot reading has 0.999 far worse than 0.99 on two of
  five tasks ([[andrychowicz2021matters]], "Implementation notes"). Sparse hard exploration, a value-based agent and
  dense robot rewards are different settings, so these need not disagree. Smaller discounts helped an off-policy agent
  on two tasks ([[grigsby2024amago#C20]]).
- **λ.** A range of 0.9 to 0.99 ([[schulman2016generalized#C12]]) against a recommendation of 0.9
  ([[andrychowicz2021matters#C15]]). The ranges overlap; the second used PPO-family training on far shorter fragments.

## Gaps

- paper: a sweep of γ, λ and rollout length for PPO on a pixel game (Atari, Procgen or a retro game); the nine queries
  above found none.
- paper: value clipping and learning-rate schedules for PPO on pixels, above all for runs later extended.
- experiment: γ, λ and rollout length on the shmup, crossing λ with the rollout so that a long λ is not judged only on
  a short one.
- experiment: on the shmup, value clipping off against on, and the learning-rate schedule; `2026-12-12-gunbird-2x2`
  holds it fixed across its cells.

## What it means for us

Our starting values (γ 0.995, λ 0.95, 128-step rollouts) lie inside what the papers above use or search, but no claim
shows they are right for a pixel shmup (untested). The γ and λ comparison is worth running with λ and rollout length
crossed, since at λ 0.95 the direct weight fades with a time constant of about 1.2 s (our arithmetic, untested).
Turning value clipping off is a cheap test with some support from robot tasks only ([[andrychowicz2021matters#C16]]),
so read its result as new evidence and not as a confirmation (untested).

<!-- kb:written-against
andrychowicz2021matters status=read tldr=1ef6344d related=1de89eeb limitations=7c6723e6 experiments=d789759b C1=bef62c13 C2=30a330bc C3=f1fa30e5 C4=ad66ba2d C5=de3926c1 C6=6ef9085f C7=217447de C8=0e506edb C9=3eca3266 C10=3f30d61f C11=01327e9c C12=6c46126f C13=8db8013f C14=7c41c301 C15=511bd202 C16=252db366 C17=129b97dd C18=dbda1ce0 C19=48f8f5e6 C20=a2bf43dd C21=a2c5ffc7 C22=02883dea C23=430d7e42 C24=bcc74c5b C25=0e260180 C26=b5ca9ddc C27=2c6f813f C28=4fae72ed C29=1894ac5a A1=9d144d3d A2=5a716203 A3=1612f987 A4=035b6db1 A5=f66e5588 A6=ef17211f A7=642150c8 A8=e3aee24b A9=76776083 A10=4d621fa0 A11=829f1509 A12=b7eeb053
badia2020agent57 status=read tldr=efd5ae98 related=e8de111c limitations=2229f7a9 experiments=d789759b C1=ff3d2351 C2=f80a0c5c C3=4ce665dc C4=0b16f1f8 C5=02609dc0 C6=f543cd11 C7=d1698a09 C8=db8e4870 C9=984427a3 C10=d11a709c C11=30d0609b C12=7a9773a6 C13=490f2e52 C14=53c53be6 A1=a33baa0d A2=bb7acfe2 A3=7ea111ec A4=4512e29a A5=978ff191
burda2019exploration status=read tldr=2990af1b related=962a1e23 limitations=9e4f4266 experiments=d789759b C1=c6baab68 C2=b0a09f48 C3=2573dfe8 C4=cb92c282 C5=ad45f108 C6=c78e7d6f C7=8e881674 C8=a51b8b2a C9=4a8d61b2 C10=792e2456 C11=f0402a87 C12=962685b0 C13=9e8feda0 C14=96761770 C15=7c0fc180 C16=752fa052 C17=e2c3c295 C18=535407c7 C19=fc7eb1f3 A1=b6dc237c A2=fd1f7a7d A3=4adb9ebc A4=52fbe4d7
cobbe2020procedural status=read tldr=e40935ca related=c50272ec limitations=c6215dea experiments=d789759b C1=d53b4c2d C2=210b5a5e C3=ecc772f6 C4=59c0a253 C5=39a8e8ef C6=d3123936 C7=a0c2c4f1 C8=5bc0580f C9=fe545479 C10=1ad09449 C11=181aef52 A1=336902a9 A2=f4e57739 A3=696d3e0a A4=a72b0cc1 A5=e8bdb1d4 A6=84b55e2e A7=2ee21ef2
engstrom2020implementation status=read tldr=6c3d5b1f related=58bb3503 limitations=14c5829b experiments=d789759b C1=bbf0b592 C2=458a8e32 C3=41679d58 C4=0d6899c9 C5=20035c38 C6=6c612bce A1=2d88de16 A2=c1992c7b A3=3433de1f A4=39e9ec9a A5=cebf2996
grigsby2024amago status=read tldr=2d2c069c related=8b35b133 limitations=dd79d038 experiments=d789759b C1=bb300341 C2=9c7aadff C3=e55696d0 C4=e7c33703 C5=ee65b41d C6=b7a50caf C7=950f0860 C8=a1599d6f C9=7e993106 C10=cb17c983 C11=0835d446 C12=6a9b7482 C13=e3c704d7 C14=14d71032 C15=ae1852d7 C16=9e456ad2 C17=97e988c8 C18=24b2197f C19=48446763 C20=42855ecb A1=dcd8586e A2=13ec36c4 A3=b3a6af84 A4=75a23835 A5=c5c70433 A6=cccacf7c A7=03ce102a A8=401c7cec
hessel2019popart status=read tldr=ea2d9e72 related=d672e6cf limitations=b195b939 experiments=d789759b C1=c28a225a C2=d7107da8 C3=ca236425 C4=1ac897c3 C5=ed38a724 C6=616cbc2e C7=48ba0aef C8=66a034fd C9=a41b3a40 C10=3920c55e C11=e2b34e5a C12=a7693703 C13=6fa77bb1 A1=9f8fdedf A2=34982eb0 A3=3b64b0f1 A4=e48ec490 A5=9f605285 A6=63d2f72c A7=eae9bde4 A8=f9452d65
jaderberg2017population status=read tldr=2247b4e8 related=d9092e76 limitations=c3024b95 experiments=d789759b C1=7235ce2c C2=2529db71 C3=1cf14142 C4=c211a11c C5=d9c4d51b C6=70c0dab4 C7=246d8d09 C8=806e6a78 C9=ddc76891 C10=47f848ec C11=27bfeb8f C12=e06340da C13=1f546107 C14=6d0b6ea5 C15=656242e6 A1=0c04c08b A2=61ea7ddf A3=fb6ec395 A4=76d51261 A5=56c84854 A6=7d14bb6f A7=f7b0375c A8=1467c1c2
kapturowski2019recurrent status=read tldr=b589e274 related=dbf1d7ac limitations=076f1a78 experiments=d789759b C1=9ddf011c C2=fed4deb4 C3=bca3074d C4=f573d6df C5=5fa9a9c4 C6=03dd7a63 C7=99338773 C8=d09a40ef C9=78568c81 C10=4572a466 C11=466ffa4c C12=edd0e860 C13=74994a38 C14=1844d52f C15=6721b2d5 A1=6e0f5410 A2=522ead4a A3=7af6a7b1 A4=6f5f7418 A5=406bb45f A6=b4587f6c A7=9a10e464 A8=6b9719da A9=ead75c41 A10=2cd72463
mnih2016asynchronous status=read tldr=20098ad4 related=90dc0249 limitations=6a80b9db experiments=d789759b C1=361851ed C2=7acf6bec C3=17f45c84 C4=123b5498 C5=c27b544e C6=cba8e755 C7=bea8322e C8=e1669e5d C9=a43302be C10=01bce36c C11=5fc80ef5 C12=d2b696a6 C13=9a24254c C14=12bf7286 C15=9c00b72c C16=dcd36b97 C17=99e3818f C18=75b5833b A1=4dc5ef66 A2=f2455222 A3=7df3ba64 A4=ccc2752d A5=d15ab2f3 A6=8a1fa7d0 A7=c7773ec0 A8=6dda4b10 A9=13c5ca3f A10=ee50e581 A11=5ed0cccf
nichol2018gotta status=read tldr=57cb17e5 related=cdd90811 limitations=41e9e260 experiments=d789759b C1=61a9669d C2=365a321c C3=e7f6f5e0 C4=f56f5482 C5=9f93bcdf C6=5bff712c C7=0fbda80a C8=71ed4448 A1=782711bf A2=0691887a A3=bf0dbaff A4=ebec6054
schulman2016generalized status=read tldr=aaf11a99 related=739d0799 limitations=6603fa69 experiments=d789759b C1=913e97d9 C2=56f7d2e2 C3=691fc8c6 C4=74b2022a C5=af70fb07 C6=fb3851ef C7=ac7b56a8 C8=b230cdec C9=700a2011 C10=41ec84a9 C11=f27a2267 C12=b6877504 C13=748ce3ee C14=20ccb212 C15=a79e54bc C16=efef04ed C17=55f65ff7 A1=6053e595 A2=515ba0b3 A3=0c01a4ef A4=e044cc46 A5=17687316 A6=26a7dde5 A7=f837b88a A8=53f33f36 A9=57e000ce A10=6a275481
schulman2017proximal status=read tldr=747437c0 related=6df9c519 limitations=e83972d4 experiments=d789759b C1=f3d98cc5 C2=916e91c1 C3=a73696b8 C4=bf634e56 C5=694c413f C6=62b8d8ee C7=c5b33f49 C8=7cd3f380 C9=57de6f42 C10=a8f798a2 C11=6878c473 C12=d31441e9 C13=d817e977 C14=b650bcfa C15=e7c660cf C16=9f9f4736 C17=9bd45fac A1=3db2a921 A2=ebbaac20 A3=088d14f5 A4=790bb490 A5=f787567c A6=80103b41 A7=3ed3fcda A8=6a7dcc80 A9=1fdf30a0 A10=36aff32e A11=888de4ea A12=3b01bd9e A13=85e80018 A14=01e25207 A15=780da7d5 A16=1a69b030
vanhasselt2016magnitude status=read tldr=668e0116 related=a37b5b3b limitations=3db036e6 experiments=d789759b C1=a26b0d7e C2=c3be9c80 C3=184fd8f7 C4=db9b3efe C5=ce37d169 C6=04aaf1c8 C7=ce8ebf21 C8=04b5e649 C9=991743f7 C10=b46f6ecd C11=fdd4fb71 C12=600acae2 C13=10c5fb4b A1=0abecf20 A2=94edb985 A3=df59180d A4=03922ce3 A5=c7d033bd A6=4230b8d6 A7=31100a38 A8=9c94d3b2 A9=936b9865 A10=430c7cb7
vezhnevets2017feudal status=read tldr=c6a76d1b related=129793d5 limitations=a20335ac experiments=d789759b C1=89bbdee7 C2=281c5f6b C3=3144953a C4=62285cba C5=d26c37b5 C6=910b4194 C7=2475d6f1 C8=27154248 C9=86cda8ad C10=01bb734c C11=0888cb05 C12=23c60f12 C13=98209d72 A1=91747526 A2=f8f635f9 A3=aa79103f A4=fd9365b2 A5=6db06ad9 A6=fc67c921 A7=427fab33
2026-12-12-gunbird-2x2 status=done plan=09254e27 results=740af288
query "discount factor gamma effect on performance": andrychowicz2021matters badia2020agent57 donoho2006compressed farahmand2010propagation farahmand2011action grigsby2024amago henderson2018matters hester2018demonstrations munos2007bounds munos2008finite sandler2018mobilenetv2 vanhasselt2016magnitude vezhnevets2017feudal
query "GAE lambda bias variance advantage estimation": andrychowicz2021matters antos2008learning banino2021pondernet dick2013quasi gu2022efficiently huang2017arbitrary jiang2023importance machado2018revisiting munos2003error munos2008finite parisotto2020stabilizing schulman2016generalized veach1995combining
query "rollout length experience fragments bootstrapping": andrychowicz2021matters assran2025vjepa baker2022video czarnecki2019distilling dai2019transformerxl gao2025adaworld grigsby2024amago kirk2023survey lee2022multigame ma2018shufflenet mnih2016asynchronous ni2023decoupling schmidt2024actions shin2026remember uchendu2023jump wang2026audiovisual wu2023slotformer zakka2021xirl zhao2024expel
query "value function clipping PPO": andrychowicz2021matters derstroff2026relative engstrom2020implementation henderson2018matters hessel2019popart kirk2023survey schulman2016generalized schulman2017proximal
query "reward scaling clipping normalisation": agarwal2020optimistic andrychowicz2021matters chang2022object engstrom2020implementation grigsby2024amago henderson2018matters hessel2019popart kapturowski2019recurrent kumar2023diverse pascanu2013difficulty schaul2016prioritized schulman2017proximal vanhasselt2016magnitude
query "learning rate annealing schedule": bolya2023merging engstrom2020implementation godbole2024playbook jaderberg2017population kakade2001natural kingma2015adam radosavovic2020designing renda2020rewinding wortsman2022robust yang2021transfer zhu2018prune
query "PPO code-level optimizations that matter": andrychowicz2021matters bottou2018optimization cobbe2020procedural engstrom2020implementation fang2026coder green2019distillation jiang2021prioritized jiang2023importance mediratta2024generalization nichol2018gotta raileanu2021automatic savinov2019episodic schulman2017proximal vandenoord2017discrete
query "more parallel environments return": andrychowicz2021matters bohlinger2026forgetmenot burda2019exploration correia2023hierarchical grigsby2024amago mnih2016asynchronous yuan2022pretrained zhang2026balanced
query "learning rate sensitivity actor-critic Atari": alonso2024diffusion bacon2017option czarnecki2019distilling esser2021taming jaderberg2017population kostrikov2021augmentation magne2026nitrogen mnih2016asynchronous ni2023decoupling raileanu2021automatic uchendu2023jump wang2022vrl3 zhang2026balanced
-->
