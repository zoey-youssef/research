---
id: long-horizon-exploration-shmup
title: What helps a policy explore and remember over long horizons, and which methods could fit a pixel shmup on one credit?
areas: [exploration, memory, hierarchical-rl]
queries: [episodic memory intrinsic reward exploration bonus, long-horizon exploration hard exploration, memory benchmark horizon length recurrent, Crafter score achievements]
updated: 2026-12-10
---

# What helps a policy explore and remember over long horizons, and which methods could fit a pixel shmup on one credit?

## Question

What does the KB say helps a policy explore and remember over long horizons in games: exploration
bonuses, episodic memory, recurrent or attention memory, hierarchy? And which of that could fit our
setting: pixel shoot-'em-ups played on one credit (one coin: several lives, the episode ends at
game over, no continues), trained with PPO on a Mac with 16 GB or a single desktop GPU? Each claim below is
read against that setting; where its assumptions break ours it is a hypothesis for us.

## Short answer

- RND, a bonus on how new an observation is across all of training, handles local but not global
  exploration: on Montezuma's Revenge it rarely saves keys for the last doors
  ([[burda2019exploration#C18]]); treating the intrinsic return as non-episodic found more rooms
  ([[burda2019exploration#C2]], [[burda2019exploration#C3]]).
- Adding a within-episode novelty (nearest neighbours in a memory emptied each episode), a slow RND
  factor and a family of reward-weight mixtures took R2D2 to a positive score on Pitfall!
  ([[badia2020never#C2]], [[badia2020never#C3]]), but with 256 actors and 35 B frames per run
  ([[badia2020never#C9]]); the ablations credit RND and the mixtures
  ([[badia2020never#C4]], [[badia2020never#C5]]), and the single-policy version failed on Pong
  ([[badia2020never#C7]]).
- A cheaper episodic bonus exists for PPO: reachability in steps, in 3D mazes at 20M steps, ahead of
  ICM and PPO on the harder levels, without ICM's firing behaviour, ahead of ICM in the randomized-TV
  settings, and not significantly deteriorating PPO on two dense-reward tasks, in the authors' words
  ([[savinov2019episodic#C2]], [[savinov2019episodic#C3]], [[savinov2019episodic#C7]], [[savinov2019episodic#C5]]), but it adds a 13M-parameter network and 1.84x the run time
  ([[savinov2019episodic#C11]]).
- For memory, among the PPO baselines in POPGym the GRU is the best general core and a memory-free
  MLP wins almost all navigation tasks ([[morad2023popgym#C3]], [[morad2023popgym#C5]]); on Procgen,
  which includes a scrolling shooter (StarPilot), non-recurrent policies match recurrent ones
  ([[cobbe2020procedural#C11]]); against the GRU, transformers solved a T-Maze to length 1500 where
  LSTMs falter from 250 ([[ni2023decoupling#C4]]) and an AMAGO transformer far outscored a GRU on
  recall-intensive POPGym tasks ([[grigsby2024amago#C2]]); in 3D mazes with episodes of 1000 to
  4000 steps, carrying recurrent state across batches gave Dreamer a clear boost and every agent was
  far below the human on the largest maze ([[pasukonis2023mazes#C3]], [[pasukonis2023mazes#C2]]);
  sequence length in training mattered too ([[samsami2024mastering#C13]]).
- Hierarchy was shown to need an exploration bonus on the manager in a 3000-step ant maze
  ([[hafner2022director#C7]], [[hafner2022director#C1]]).
- Deep dependency chains stay unsolved at small budgets: in Crafter none of the reward-trained
  agents learned to collect and use iron at 1M steps, and the unsupervised bonuses (RND, Plan2Explore) score about
  2% against 1.6% for random ([[hafner2022spectrum#C2]], [[hafner2022spectrum#C1]]).
- No shmup-specific study found (queries below); the nearest evidence is on Atari shooters such as Beam
  Rider ([[badia2020never#C7]], [[badia2020agent57#C3]]) and Procgen's StarPilot ([[cobbe2020procedural#C11]]).

## Evidence

### Exploration bonuses, episodic and not

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[burda2019exploration#C2]] | On Montezuma's Revenge with intrinsic reward only (5 seeds), the non-episodic agents find more rooms and score more than the episodic one (gamma_I 0.99); non-episodic gamma_I 0.999 finds more rooms than 0.99, one run reaching 21 rooms, and 4 of its 5 runs reach a best return of 6,700 | [[burda2019exploration#A1]], [[burda2019exploration#A3]], [[burda2019exploration#A4]] | read | - |
| [[burda2019exploration#C3]] | With extrinsic reward and gamma_I = gamma_E = 0.99 on Montezuma's Revenge (5 seeds), non-episodic intrinsic with episodic extrinsic reward finds more rooms than both streams episodic, with similar mean return; the difference is larger for RNN than for CNN policies | [[burda2019exploration#A1]], [[burda2019exploration#A3]], [[burda2019exploration#A4]] | read | - |
| [[burda2019exploration#C18]] | RND handles local exploration (such as whether to interact with an object) but not global exploration over long horizons: on Montezuma's Revenge level 1 it rarely saves keys for the final two doors, getting too little intrinsic reward for doing so | [[burda2019exploration#A1]] | read | - |
| [[badia2020never#C2]] | NGU(N=32) scores 14.1k, 10.4k, 8.4k, 100.0k, 4.9k, 1.7k on Gravitar, Montezuma's Revenge, Pitfall!, Private Eye, Solaris and Venture; the best of the earlier baselines (R2D2, DQN+PixelCNN, DQN+CTS, RND, PPO+CoEx) is 15.7k, 11.6k, 0.0, 11k, 5.5k, 2.0k | [[badia2020never#A1]], [[badia2020never#A2]], [[badia2020never#A6]] | read | - |
| [[badia2020never#C3]] | NGU is, per the authors, the first algorithm to get a positive score on Pitfall! with no demonstrations, hand-crafted features or state manipulation: NGU(N=32) 8.4k and NGU(N=1)-RND 15.2k with a large spread (±9.4k), against R2D2(Retrace) at -3.5 | [[badia2020never#A1]], [[badia2020never#A2]] | read | - |
| [[badia2020never#C4]] | In Fig. 3's ablations on 8 games, removing RND is harmful on hard-exploration games (on average, lower human-normalised score than the full agent), removing the extrinsic reward is worst there, and beta = 0.3 is best on average over the hard-exploration games of Fig. 3 (beta = 0.2 and 0.5 are worse there), but on Gravitar, Solaris and Venture beta = 0.2 scores higher (6.4k on Solaris, 2.3k on Venture, 14.2k on Gravitar against 4.9k, 1.7k, 14.1k) and beta = 0.5 scores higher on Solaris and Venture (5.5k, 2.0k); on the 5 dense-reward games every change except dropping r_e has little effect, error bars overlapping | [[badia2020never#A1]], [[badia2020never#A2]], [[badia2020never#A5]], [[badia2020never#A6]] | read | - |
| [[badia2020never#C5]] | Using more mixtures helps hard-exploration games on average (N = 2 and N = 8 have lower mean human-normalised score than N = 16 or 32 on the 3 hard games of Table 3), and sharing data across mixtures (CMR = 0.5) slightly hurts them, which the authors read as the benefit coming from shared weights rather than shared data; CMR = 0.5 scores best on Montezuma's Revenge (12.0k against 10.4k) | [[badia2020never#A1]], [[badia2020never#A4]] | read | - |
| [[badia2020never#C7]] | NGU(N=1) fails catastrophically on some dense-reward games (Pong -9.4±2.6 against 21.0 for R2D2), because the intrinsic reward can be misaligned with the goal and there is no purely exploitative mode; NGU(N=32) recovers Pong (19.6±0.1) but stays below R2D2 on Breakout (532.8 vs 837.7) and Beam Rider (68.7k vs 188.2k) | [[badia2020never#A1]], [[badia2020never#A4]] | read | - |
| [[badia2020agent57#C3]] | On the 10-game challenging set (Beam Rider, Freeway, Montezuma's Revenge, Pitfall!, Pong, Private Eye, Skiing, Solaris, Surround, Venture) each of the three changes to NGU (separate networks, meta-controller with longer trace) raises final CHNS, and all are needed for the consistent 100% | [[badia2020agent57#A1]], [[badia2020agent57#A2]], [[badia2020agent57#A4]] | read | - |
| [[badia2020agent57#C11]] | The separate-network parameterisation fixes NGU's failure when intrinsic reward scale grows, shown on a 15x15 "random coin" task after 150M frames, and on Surround, where NGU scores like random and the new parameterisation is near-optimal | [[badia2020agent57#A1]], [[badia2020agent57#A2]] | read | - |
| [[hafner2022director#C1]] | In egocentric Ant Maze S/M/L/XL (sparse reward for touching the goal, first-person camera plus proprioception, 3000-step episodes at 50 Hz), Director learns to reach the goal on all four mazes, while flat Dreamer succeeds only on the smallest and Plan2Explore on none reliably | [[hafner2022director#A1]], [[hafner2022director#A2]], [[hafner2022director#A3]], [[hafner2022director#A5]] | read | - |
| [[hafner2022director#C7]] | An exploration bonus on the manager is needed for Ant Maze, and a bonus on the worker hurts (chaotic leg movements); on short-horizon standard tasks it is not needed | [[hafner2022director#A1]], [[hafner2022director#A2]], [[hafner2022director#A3]] | read | - |

Reachability bonus on PPO (Savinov et al.):

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[savinov2019episodic#C2]] | On three DMLab goal-reaching levels at 20M steps (30 seeds), mean reward Sparse / Very Sparse / Sparse+Doors is PPO 27.0 / 8.6 / 1.5, ICM 23.8 / 11.2 / 2.7, EC 26.2 / 24.7 / 8.5, ECO 41.6 / 40.5 / 19.8, Grid Oracle (uses (x, y)) 56.7 / 54.3 / 29.4; on the Sparse level EC (26.2) is below PPO (27.0) (reader's comparison) | [[savinov2019episodic#A1]], [[savinov2019episodic#A4]], [[savinov2019episodic#A5]], [[savinov2019episodic#A6]] | read | - |
| [[savinov2019episodic#C3]] | ICM learns a persistent firing behaviour in the sparse DMLab levels (entertaining itself by firing until out of ammunition), whereas the authors say they do not observe such dramatic firing for EC, since an observation right after firing is one step from the one before | [[savinov2019episodic#A1]] | read | - |
| [[savinov2019episodic#C5]] | On two dense-reward DMLab tasks the authors say the curiosity bonus does not significantly deteriorate PPO: Dense 1 PPO 22.8, ICM 20.9, EC 19.9 (13% below PPO), ECO 22.9; Dense 2 PPO 9.41, ICM 9.39, EC 9.53, ECO 9.60 | [[savinov2019episodic#A1]], [[savinov2019episodic#A4]], [[savinov2019episodic#A6]] | read | - |
| [[savinov2019episodic#C7]] | With a randomized-TV (noise or random images) in the lower right quadrant of the view, in almost all cases the performance of all methods deteriorates (authors), but EC and ECO stay ahead of PPO and ICM in every setting of Tables S12 and S13. On "Sparse": Noise PPO 11.6, ICM 7.7, EC 18.7, ECO 28.2; Noise Action PPO 9.8, ICM 7.6, EC 14.8, ECO 18.9; the original task 27.0, 23.8, 26.2, 41.6. On "Very Sparse", PPO is level under Noise (8.7 against 8.6) and lower under Noise Action (6.1) while ECO falls from 40.5 to 26.0 (Noise) and 12.5 (Noise Action) | [[savinov2019episodic#A1]], [[savinov2019episodic#A5]], [[savinov2019episodic#A6]] | read | - |

Go-Explore ([[ecoffet2021return#C1]]) saves and restores simulator states in its exploration phase
([[ecoffet2021return#A1]]); whether that fits depends on whether our harness can save and restore the
emulator's state during training.

### Memory and horizon length

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[morad2023popgym#C3]] | Averaged over all environments, the mean MMER (raw, in [-1, 1]; the table beside Fig. 3's normalised box plot) is GRU 0.349, IndRNN 0.259, LSTM 0.255, Elman 0.249, TCN 0.233, LMU 0.229, frame stack 0.190, FART 0.138, FWP 0.112, MLP 0.067, DNC 0.065, PosMLP 0.064, S4D -0.180; without the Labyrinth tasks GRU 0.326 stays best, then IndRNN 0.302, LSTM 0.294 | [[morad2023popgym#A1]], [[morad2023popgym#A3]], [[morad2023popgym#A4]], [[morad2023popgym#A5]] | read | - |
| [[morad2023popgym#C5]] | On the navigation tasks the memory-free MLP gets the highest score on almost all of them, beating every memory model (Fig. 4); in the per-environment table (MMER in [-1, 1], 3 trials), on Labyrinth Explore Hard MLP 0.858, GRU 0.796, TCN 0.559, LSTM -0.206, and on Labyrinth Escape Hard MLP -0.245 (σ 0.948) against between -0.733 and -0.907 for every other model, while on Escape Medium GRU scores 0.230 against MLP's -0.093; the authors say this fits their wall-following hypothesis, "raises doubts" about models evaluated only on navigation, and ask whether new methods win "just because" they have more trainable parameters | [[morad2023popgym#A1]], [[morad2023popgym#A2]], [[morad2023popgym#A3]], [[morad2023popgym#A4]], [[morad2023popgym#A5]] | read | - |
| [[morad2023popgym#C7]] | On Autoencode and Battleship, all 13 models converge to nearly the same reward, and memory models do not noticeably outperform the MLP, which the authors suspect is a limitation of PPO and not of the memory models | [[morad2023popgym#A1]], [[morad2023popgym#A4]], [[morad2023popgym#A5]] | read | - |
| [[pasukonis2023mazes#C2]] | After 100M steps the scores (9x9 / 11x11 / 13x13 / 15x15) are IMPALA 23.4 / 28.2 / 27.5 / 17.7, Dreamer 28.2 / 20.4 / 11.6 / 4.1, Dreamer (TBTT) 33.2 / 31.4 / 21.4 / 5.6; the agents beat the human on 9x9 (26.4) with Dreamer and Dreamer (TBTT), and fall far below it on 15x15 (67.7) | [[pasukonis2023mazes#A1]], [[pasukonis2023mazes#A2]], [[pasukonis2023mazes#A3]], [[pasukonis2023mazes#A7]], [[pasukonis2023mazes#A8]] | read | - |
| [[pasukonis2023mazes#C3]] | Training Dreamer with truncated backpropagation through time (TBTT, carrying the recurrent state across batches) improves it on all four sizes (9x9 28.2 to 33.2; 11x11 20.4 to 31.4; 13x13 11.6 to 21.4; 15x15 4.1 to 5.6); the authors call it "a clear boost" across all sizes | [[pasukonis2023mazes#A1]], [[pasukonis2023mazes#A3]], [[pasukonis2023mazes#A7]] | read | - |
| [[pasukonis2023mazes#C4]] | Dreamer (TBTT) beats IMPALA on 9x9 and 11x11 but IMPALA is best on 13x13 and 15x15; the authors speculate that a model-free objective makes the encoder and RNN keep only task-relevant information, while the world model tries to remember everything | [[pasukonis2023mazes#A1]], [[pasukonis2023mazes#A3]], [[pasukonis2023mazes#A7]], [[pasukonis2023mazes#A8]] | read | - |
| [[pasukonis2023mazes#C5]] | Adding an auxiliary object-location probe loss to Dreamer (TBTT) raises scores to 33.9 / 44.5 / 37.3 / 14.7 (from 33.2 / 31.4 / 21.4 / 5.6), the authors take this as evidence that memory is the bottleneck; it is privileged and not a baseline | [[pasukonis2023mazes#A1]], [[pasukonis2023mazes#A3]] | read | - |
| [[pasukonis2023mazes#C9]] | Trained for 400M steps, IMPALA makes steady progress beyond 100M steps on 15x15, reaching 27.7±0.2, but it is "flattening out far below the Human baseline" (67.7) | [[pasukonis2023mazes#A1]], [[pasukonis2023mazes#A8]] | read | - |
| [[cobbe2020procedural#C11]] | Procgen's default games need little to no memory: non-recurrent policies reach about the same performance as recurrent ones | [[cobbe2020procedural#A1]], [[cobbe2020procedural#A2]], [[cobbe2020procedural#A3]] | read | - |
| [[grigsby2024amago#C2]] | In 9 recall-intensive POPGym environments the GRU baseline gets a normalised score of 0.19 against AMAGO's 0.999; swapping AMAGO's trajectory encoder for a GRU, with the rest of the update unchanged, loses the gain | [[grigsby2024amago#A1]], [[grigsby2024amago#A2]], [[grigsby2024amago#A4]], [[grigsby2024amago#A8]] | read | - |
| [[ni2023decoupling#C4]] | Transformer (GPT-2) agents consistently solve Passive T-Maze at memory lengths 50 to 1500, which the authors believe may be the longest memory length an RL agent has solved; LSTM agents falter from 250 and fall below the optimal Markovian policy's return of 0.5 | [[ni2023decoupling#A1]], [[ni2023decoupling#A2]], [[ni2023decoupling#A3]], [[ni2023decoupling#A4]], [[ni2023decoupling#A6]], [[ni2023decoupling#A8]] | read | - |
| [[samsami2024mastering#C13]] | Training sequence length is critical: with 64-step batch sequences R2I fails BSuite Memory Length once episodes exceed 64 steps while 256-step sequences keep working, and Memory Maze returns rise with sequence length from 64 to 1024; caveats: the 256-step model also fails at about 100 memory steps (Fig. 22), and in Memory Maze 15x15 the 64-step run ends above the 128-step one (Fig. 23) | [[samsami2024mastering#A1]], [[samsami2024mastering#A2]] | read | - |
| [[kapturowski2019recurrent#C11]] | Restricting R2D2's policy to k steps of history degrades play gradually on MsPacman and emstm_watermaze, as well as the max-Q value and the share of greedy actions matching the unrestricted agent; the stored-state agent scores higher with full history but decays faster than the zero-state agent, and the gap matters on watermaze (a memory task) but is not visible as a score difference on MsPacman; the authors read this as evidence that zero start limits the agent's ability to use its memory, and say it may explain the gap to Reactor, which trains its LSTM policy from replay with zero state | [[kapturowski2019recurrent#A3]], [[kapturowski2019recurrent#A9]] | read | - |
| [[pleines2025memorygym#C4]] | In Endless Mortar Mayhem GRU executes 84-120 commands after about 300M steps (best run 140; best mean of 5 runs 115 ± 15) while both TrXL variants average 17 | [[pleines2025memorygym#A1]], [[pleines2025memorygym#A2]], [[pleines2025memorygym#A3]], [[pleines2025memorygym#A6]], [[pleines2025memorygym#A7]] | read | - |
| [[pleines2025memorygym#C8]] | Endless tasks reveal more memory than the finite ones: episodes last 274 steps for 10 finite Mortar Mayhem commands but over 3000 (GRU) and 400 (TrXL) in the endless version; about 100 vs over 600 and about 400 in Mystery Path; under 50 vs 691 and 240 in Searing Spotlights | [[pleines2025memorygym#A1]], [[pleines2025memorygym#A2]], [[pleines2025memorygym#A3]], [[pleines2025memorygym#A6]], [[pleines2025memorygym#A7]] | read | - |
| [[pleines2025memorygym#C14]] | Memory-less PPO, 4- or 16-frame stacking and a time-step input fail where commands or cues are hidden, confirming the tasks need memory; only GRU and TrXL are effective on Mortar Mayhem Grid | [[pleines2025memorygym#A1]], [[pleines2025memorygym#A7]] | read | - |
| [[ni2023decoupling#C2]] | Many tasks designed for memory also need long-term credit assignment, and some credit-assignment tasks also need long memory; some POMDP benchmarks need only short-term memory and credit assignment | [[ni2023decoupling#A5]] | read | - |

### Benchmarks and cost

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[hafner2022spectrum#C1]] | At 1M steps the Crafter score (success-rate geometric mean) and return are: human experts 50.5±6.8% and 14.3±2.3; DreamerV2 10.0±1.2% and 9.0±1.7; PPO 4.6±0.3% and 4.2±1.2; Rainbow 4.3±0.2% and 5.0±1.3; Plan2Explore (no reward) 2.1±0.1% and 2.1±1.5; RND (no reward) 2.0±0.1% and 0.7±1.3; random 1.6±0.0% and 2.1±1.3 | [[hafner2022spectrum#A1]], [[hafner2022spectrum#A2]], [[hafner2022spectrum#A4]], [[hafner2022spectrum#A5]], [[hafner2022spectrum#A7]], [[hafner2022spectrum#A8]] | read | - |
| [[hafner2022spectrum#C2]] | With reward, the success rate of Collect Iron, Collect Diamond, Make Iron Pickaxe and Make Iron Sword is 0.0% (rounded) for Rainbow, PPO and DreamerV2, and the authors say none of the agents learned to collect and use iron (the training curves show isolated iron collections by PPO and DreamerV2); DreamerV2 reaches Collect Coal 14.7%, Collect Stone 42.7%, Make Wood Pickaxe 59.6%, Place Furnace 1.8%, Make Stone Pickaxe 0.2%, Make Stone Sword 0.3%, Eat Plant 0.1%; PPO gets coal 0.4% and Place Furnace 0.1%; Rainbow 0.0% on both | [[hafner2022spectrum#A1]], [[hafner2022spectrum#A2]], [[hafner2022spectrum#A3]], [[hafner2022spectrum#A4]], [[hafner2022spectrum#A7]] | read | - |
| [[hafner2022spectrum#C3]] | Without reward, Plan2Explore and RND beat the random agent on some achievements (Collect Drink 48.7% and 52.1% against 9.3%; Make Wood Pickaxe 3.3% and 2.5% against 0.3%; RND collects stone 0.6% and places a furnace 0.1%), while random is far ahead on Wake Up (93.6% against 7.8% for RND and 47.8% for Plan2Explore); random leads also on Collect Sapling (50.2% against 34.1% for RND and 25.5% for Plan2Explore) and Place Plant (44.6% against 21.4% for RND and 14.0% for Plan2Explore); no agent unlocks an iron or diamond achievement | [[hafner2022spectrum#A1]], [[hafner2022spectrum#A2]], [[hafner2022spectrum#A4]], [[hafner2022spectrum#A7]] | read | - |
| [[badia2020never#C9]] | Costs: 256 actors and 35 B frames per run (R2D2 baselines the same; DQN+PixelCNN and DQN+CTS use 150 M and 1 actor, RND 16 B or 2 B and PPO+CoEx 2 B, both with 1024 actors), "several days" of wall-clock time, with a single GPU learner at about 5 updates per second | [[badia2020never#A2]] | read | - |
| [[savinov2019episodic#C11]] | Cost: EC runs 1.84 times slower than PPO (ICM 1.09), the R-network adds 13M parameters (PPO 1.7M, ICM 2M); the algorithm is "reasonably fast" at memory 200, and much larger memories would need better parallelised reachability queries | [[savinov2019episodic#A3]] | read | - |
| [[pasukonis2023mazes#C8]] | Compute: Dreamer takes 14 days per run on one GPU learner with 8 CPU actors and IMPALA 20 hours with 128 CPU actors and one GPU learner, for 100M steps each | [[pasukonis2023mazes#A3]], [[pasukonis2023mazes#A7]], [[pasukonis2023mazes#A8]] | read | - |

### Fit with our setting

Each assumption read against pixel shmups, one credit, PPO, a Mac with 16 GB or one desktop GPU:
- Meets: PPO as the learner ([[morad2023popgym#A1]], [[savinov2019episodic#A6]],
  [[burda2019exploration#A4]]); an episodic memory emptied at the episode's end
  ([[badia2020never#A8]]).
- Breaks: 256 actors and 35 B frames per run ([[badia2020never#A2]]); billions of frames per game from
  many parallel copies ([[burda2019exploration#A3]]); a simulator whose state can be saved and
  restored during exploration ([[ecoffet2021return#A1]]); first-person 3D navigation where steps
  between views measure novelty ([[savinov2019episodic#A1]]).
- Can't tell: a one-credit episode spans several lives and so is long, which presses on a
  200-entry episodic memory whose larger sizes need faster queries ([[savinov2019episodic#A3]],
  [[savinov2019episodic#C11]]) and on the 1024-step episode cap of the PPO memory comparison
  ([[morad2023popgym#A1]]); whether a bonus scale tuned on 8 Atari games or one DMLab level
  ([[badia2020never#A6]], [[savinov2019episodic#A4]]) carries to a shmup's score; whether NGU's
  episode boundary (probably game over, an inference from R2D2's protocol; the paper doesn't say)
  matches ours ([[badia2020never#A1]]).

### Compatibility: an episodic bonus on a recurrent PPO policy

Conjecture (the A2/S2 row conflicts; the other open rows are unverified): a PPO agent with a GRU core
and a per-episode novelty bonus loses about 13% on one dense DMLab task (EC 19.9 against PPO's 22.8)
and nothing on the other (9.53 against 9.41, [[savinov2019episodic#C5]]), and gains on hard exploration
in an R2D2 ablation ([[badia2020never#C4]]), with the GRU core under PPO ([[morad2023popgym#C3]]).

Assume:
- S1: the game is a pixel shmup on one credit: several lives, the episode ends at game over, no continues
- S2: the learner is PPO with a GRU core on one consumer GPU, with far fewer frames than 35 B
- S3: the bonus is computed from learned embeddings of the game frame, with its memory emptied each episode
- S4: the game's own score is the dense reward, and the bonus scale is tuned on the game itself

| Claim | Assumptions |
|---|---|
| [[badia2020never#C4]] | [[badia2020never#A1]], [[badia2020never#A2]], [[badia2020never#A5]], [[badia2020never#A6]] |
| [[savinov2019episodic#C5]] | [[savinov2019episodic#A1]], [[savinov2019episodic#A4]], [[savinov2019episodic#A6]] |
| [[morad2023popgym#C3]] | [[morad2023popgym#A1]], [[morad2023popgym#A3]], [[morad2023popgym#A4]], [[morad2023popgym#A5]] |

Union: S1, S2, S3, S4, [[badia2020never#A1]], [[badia2020never#A2]], [[badia2020never#A5]], [[badia2020never#A6]], [[savinov2019episodic#A1]], [[savinov2019episodic#A4]], [[savinov2019episodic#A6]], [[morad2023popgym#A1]], [[morad2023popgym#A3]], [[morad2023popgym#A4]], [[morad2023popgym#A5]]

| Pair | Status | Gap | What would close it |
|---|---|---|---|
| [[badia2020never#A2]] / S2 | conflicts | A2 is 256 actors and 35 B frames per run; the learner here is one PPO process on one consumer GPU | experiment: the bonus at our budget, to see how much of the gain is left |
| [[badia2020never#A1]] / S1 | unverified | NGU's Atari runs don't zero the discount at a life loss and cap episodes at 30 minutes; whether a one-credit episode ends where NGU's does (probably at game over) isn't stated, and our dynamics may differ | experiment: the bonus on recorded one-credit shmup play |
| [[badia2020never#A5]] / S4 | unverified | beta depends on the scale of the extrinsic reward, which a shmup score may not match | experiment: sweep the bonus scale on a shmup |
| [[badia2020never#A6]] / S4 | unverified | A6 tuned on 8 Atari games, none a shmup | experiment: the same sweep |
| [[savinov2019episodic#A1]] / S1 | unverified | step distance between views is informative in first-person mazes; a scrolling screen full of bullets may differ | paper: a reachability or episodic bonus on a 2D scrolling game |
| [[savinov2019episodic#A6]] / S2 | unverified | A6 uses a feed-forward CNN policy at 20M steps; ours has a GRU core | experiment: the bonus with a GRU policy |
| [[morad2023popgym#A1]] / S1 | unverified | A1 caps episodes at 1024 steps and tunes on two easy tasks | paper: PPO memory comparisons with longer episodes |
| [[morad2023popgym#A5]] / S2 | unverified | A5 is 15M steps per trial on small environments; a shmup run may need many more | experiment: the GRU core's learning curve on a shmup |
| [[morad2023popgym#A4]] / S4 | unverified | A4 reports the best epoch's mean; a deployed policy is the final one | experiment: report the final policy's score |

## Conflicts

- Burda et al. do not cut the intrinsic return at game over and find more rooms
  ([[burda2019exploration#C2]]), while NGU and Savinov et al. empty a novelty memory every episode
  (the method of [[badia2020never]], [[savinov2019episodic#A3]]). The word "episodic" means two different
  things (the return, against the novelty memory), so these don't disagree; whether both together
  is better is not tested in these notes.
- A memory-free MLP beats every memory model on the POPGym navigation tasks
  ([[morad2023popgym#C5]]), while memory-less PPO fails where cues are hidden in Memory Gym
  ([[pleines2025memorygym#C14]]). The setting explains it: POPGym's authors attribute the MLP's
  wins to wall-following strategies in mazes ([[morad2023popgym#C5]]), and Memory Gym hides
  commands on purpose.
- The GRU is the best general PPO core in POPGym ([[morad2023popgym#C3]]) and beats transformers in
  Endless Mortar Mayhem ([[pleines2025memorygym#C4]]), while a transformer solves T-Maze to length
  1500 against an LSTM's failure from 250 ([[ni2023decoupling#C4]]) and AMAGO's transformer far
  outscores a GRU on recall-intensive POPGym tasks ([[grigsby2024amago#C2]]). The settings differ (PPO
  against an off-policy learner, recall length); which factor decides is not established here.
- The authors call the reachability bonus's loss on dense DMLab tasks not significant (EC 13% below
  PPO on Dense 1, [[savinov2019episodic#C5]]), while NGU with one policy fails on Pong
  ([[badia2020never#C7]]). Settings differ (DMLab 20M steps, Atari 35 B frames), as do bonus form and
  scale, so which factor matters is open.

## Gaps

- paper: an exploration or memory study on a shmup played on one credit (several lives, game over ends the episode); none of this page's four queries returns one, and the nearest are Atari shooters ([[badia2020agent57#C3]]) and Procgen's StarPilot ([[cobbe2020procedural#C11]]).
- paper: a per-episode novelty bonus on PPO at Atari scale; NGU uses R2D2 and Savinov et al. use 3D mazes.
- paper: the per-frame cost of a nearest-neighbour or reachability bonus on a single consumer GPU; the notes give a 1.84x slowdown for one setup ([[savinov2019episodic#C11]]) and no equivalent for NGU's.
- paper: memory results under PPO at low frame budgets; Memory Maze and Memory Gym report 100M to 800M steps ([[pasukonis2023mazes#C8]], [[pleines2025memorygym#C8]]).
- experiment: an episodic novelty bonus on recorded one-credit shmup play, with and without a GRU core, scoring how far into a stage the agent gets.
- experiment: how many steps back a shmup policy must remember, e.g. by restricting history as in [[kapturowski2019recurrent#C11]], before choosing a memory architecture.

## What it means for us

NGU's recipe is out of reach as published (256 actors, 35 B frames), so the candidate to test first
is a per-episode novelty bonus on a recurrent PPO policy, treated as a hypothesis because its
evidence comes from Atari at scale and first-person 3D mazes. Whether a shmup needs long memory at
all is not known: tasks a simple strategy solves are won by memory-free policies, so measure the
history a policy needs before paying for a larger memory core. Hierarchy and Go-Explore-style
restoration are not warranted by this evidence for a one-credit game.

<!-- kb:written-against
badia2020agent57 status=read tldr=efd5ae98 related=e8de111c limitations=2229f7a9 experiments=d789759b C1=ff3d2351 C2=f80a0c5c C3=4ce665dc C4=0b16f1f8 C5=02609dc0 C6=f543cd11 C7=d1698a09 C8=db8e4870 C9=984427a3 C10=d11a709c C11=30d0609b C12=7a9773a6 C13=490f2e52 C14=53c53be6 A1=a33baa0d A2=bb7acfe2 A3=7ea111ec A4=4512e29a A5=978ff191
badia2020never status=read tldr=6839490e related=d4fdab42 limitations=7bb68980 experiments=d789759b C1=9a2407a6 C2=9f8eff3e C3=a8b2f5cc C4=b52a4336 C5=fb5fb377 C6=0a231249 C7=f4ed3061 C8=24eaf0f3 C9=d29935ba C10=d0918214 C11=c7495ba0 C12=9563ab75 C13=9e2626e9 A1=402c04d1 A2=17a2aa39 A3=b9af41ce A4=21ac127b A5=b3421a74 A6=5a6f8a5c A7=81ade955 A8=c6b6f28d A9=524a22f9
burda2019exploration status=read tldr=2990af1b related=962a1e23 limitations=9e4f4266 experiments=d789759b C1=c6baab68 C2=b0a09f48 C3=2573dfe8 C4=cb92c282 C5=ad45f108 C6=c78e7d6f C7=8e881674 C8=a51b8b2a C9=4a8d61b2 C10=792e2456 C11=f0402a87 C12=962685b0 C13=9e8feda0 C14=96761770 C15=7c0fc180 C16=752fa052 C17=e2c3c295 C18=535407c7 C19=fc7eb1f3 A1=b6dc237c A2=fd1f7a7d A3=4adb9ebc A4=52fbe4d7
cobbe2020procedural status=read tldr=e40935ca related=c50272ec limitations=c6215dea experiments=d789759b C1=d53b4c2d C2=210b5a5e C3=ecc772f6 C4=59c0a253 C5=39a8e8ef C6=d3123936 C7=a0c2c4f1 C8=5bc0580f C9=fe545479 C10=1ad09449 C11=181aef52 A1=336902a9 A2=f4e57739 A3=696d3e0a A4=a72b0cc1 A5=e8bdb1d4 A6=84b55e2e A7=2ee21ef2
ecoffet2021return status=read tldr=4ae89a34 related=fcab61b2 limitations=4809c4e2 experiments=d789759b C1=2845ccf7 C2=9a5d87a1 C3=a6852f1f C4=af15ee1c C5=0e4490cf C6=e8210950 C7=718bc84d C8=9b1cc3fa C9=b982b272 C10=8d21eb64 C11=be450264 C12=b666a468 C13=76aa227b C14=bfca0e01 C15=78fa02cc A1=fa864fcb A2=ddfdd52b A3=5f1c1287 A4=c5ae0665 A5=35c30026 A6=5e0828e4 A7=22be160b
grigsby2024amago status=read tldr=2d2c069c related=8b35b133 limitations=dd79d038 experiments=d789759b C1=bb300341 C2=9c7aadff C3=e55696d0 C4=e7c33703 C5=ee65b41d C6=b7a50caf C7=950f0860 C8=a1599d6f C9=7e993106 C10=cb17c983 C11=0835d446 C12=6a9b7482 C13=e3c704d7 C14=14d71032 C15=ae1852d7 C16=9e456ad2 C17=97e988c8 C18=24b2197f C19=48446763 C20=42855ecb A1=dcd8586e A2=13ec36c4 A3=b3a6af84 A4=75a23835 A5=c5c70433 A6=cccacf7c A7=03ce102a A8=401c7cec
hafner2022director status=read tldr=dfb92180 related=1d7163ce limitations=00312d14 experiments=d789759b C1=f743fc73 C2=de06cfdb C3=65fbea59 C4=9986c459 C5=8f81a35c C6=493546cc C7=45ac7578 C8=465eb3af C9=b70866f0 C10=7a98028e A1=471f2132 A2=50479554 A3=4b2dda90 A4=dfc2cdcb A5=35d66fb3 A6=2bfd09d2
hafner2022spectrum status=read tldr=857a5a87 related=6f8698ba limitations=aa2dda5e experiments=d789759b C1=1220ea92 C2=c15fce32 C3=4cccf973 C4=b9c5a28f C5=766b18af C6=07d832e5 C7=80595b28 A1=e568d6bb A2=c6108d87 A3=0369e14a A4=2fb6e571 A5=f40798b6 A6=602bd9db A7=9d70d459 A8=332f1616
kapturowski2019recurrent status=read tldr=b589e274 related=dbf1d7ac limitations=076f1a78 experiments=d789759b C1=9ddf011c C2=fed4deb4 C3=bca3074d C4=f573d6df C5=5fa9a9c4 C6=03dd7a63 C7=99338773 C8=d09a40ef C9=78568c81 C10=4572a466 C11=466ffa4c C12=edd0e860 C13=74994a38 C14=1844d52f C15=6721b2d5 A1=6e0f5410 A2=522ead4a A3=7af6a7b1 A4=6f5f7418 A5=406bb45f A6=b4587f6c A7=9a10e464 A8=6b9719da A9=ead75c41 A10=2cd72463
morad2023popgym status=read tldr=65707669 related=114b7a15 limitations=ba393da9 experiments=d789759b C1=18b5937e C2=a8e5c1e3 C3=a21a176f C4=29ea8ea3 C5=df027406 C6=863dee15 C7=ed009a4c C8=acca67d7 C9=58cf8ea0 C10=46eeb1da A1=d5a56e07 A2=51276d4f A3=fb231497 A4=97393bfe A5=5eee002e A6=8b7a6d19 A7=1aebf63e
ni2023decoupling status=read tldr=fb08f74c related=49374052 limitations=99da83f0 experiments=d789759b C1=0366e07d C2=e44db97f C3=da422685 C4=259386ee C5=ef593d15 C6=01909771 C7=e6237eda C8=87978079 C9=c9fcab07 C10=3d0b4b09 C11=62692c5c C12=3ab1e449 C13=78483703 C14=c5d1a470 C15=7fca3d44 C16=dccdfae1 A1=603cf8b6 A2=b0680a58 A3=1dffdb0c A4=868b7db6 A5=2b812de1 A6=6c76e0a5 A7=d5d4d248 A8=0c740357 A9=2f395728
pasukonis2023mazes status=read tldr=0987d2b9 related=263b8ab5 limitations=717d5bd4 experiments=d789759b C1=b68dd7f5 C2=de930896 C3=6e6433f7 C4=ce03462b C5=1040d6e7 C6=4af11227 C7=d5bc77f1 C8=af51c7f2 C9=daf4de7f C10=80fffc7b A1=f35ef333 A2=6a2bb5db A3=985e02ea A4=3b469084 A5=8c8992f5 A6=7c1db274 A7=ea00ea72 A8=08713337
pleines2025memorygym status=read tldr=dcdaae76 related=2b4390be limitations=7900de1d experiments=d789759b C1=7abda011 C2=7ec84edd C3=700cc23e C4=804042cb C5=5e3b634d C6=cc466f31 C7=10fb81e1 C8=717e68df C9=9c8dba32 C10=8f52e8a1 C11=00e33677 C12=2111868f C13=c8760a5a C14=4f2aa4eb C15=16f42431 C16=0c7dbbfa C17=54f1f0ea A1=d85d6d80 A2=9d2ecf6e A3=7b925c4f A4=eb774e6a A5=42075158 A6=c594ae13 A7=5e52cb32 A8=649e84ff
samsami2024mastering status=read tldr=2d679e8e related=d83bfd2a limitations=5b61fa31 experiments=d789759b C1=d395ced2 C2=a2e692b3 C3=51922e84 C4=ffd4acc9 C5=3971202b C6=0f351982 C7=3230857c C8=073cb4e2 C9=ad5afe25 C10=cc43093e C11=113cd7b7 C12=fc4cd6ca C13=2045aa9f C14=158f3490 C15=156c713c C16=04412db8 C17=e3e4e6f2 A1=10022e49 A2=d643d45a A3=ac49de95 A4=f5b4c496 A5=a04d94ab A6=82c9eb09 A7=737ed8e6 A8=075d9c6d
savinov2019episodic status=read tldr=27c2ad55 related=59e1d855 limitations=9f9d28b0 experiments=d789759b C1=896adcf9 C2=bdd69891 C3=3efaac47 C4=a327249e C5=594db0d6 C6=cfe4c5ab C7=076d07eb C8=4e3c23a8 C9=2fb0c9b7 C10=0d91ee24 C11=0ebffa00 A1=2d6320df A2=e96a63c5 A3=85ae2bd2 A4=3563714e A5=6937a75a A6=cfc32098 A7=b3caa853
query "episodic memory intrinsic reward exploration bonus": badia2020agent57 badia2020never burda2019exploration dean2020hear ecoffet2021return gan2020noisy hafner2022director jiang2023importance liu2025prototypes savinov2019episodic shinn2023reflexion
query "long-horizon exploration hard exploration": assran2025vjepa aytar2018youtube badia2020never burda2019exploration correia2023hierarchical dean2020hear gan2020noisy grigsby2024amago grigsby2025pokemon hafner2022director hafner2022spectrum hester2018demonstrations jiang2023importance kirk2023survey laskin2023incontext samsami2024mastering sen2026chronos uchendu2023jump
query "memory benchmark horizon length recurrent": assran2025vjepa bulatov2022recurrent cherepanov2026recurrent cobbe2020procedural dehghani2019universal gu2022efficiently gu2024mamba hochreiter1997long katharopoulos2020transformers morad2023popgym ni2023decoupling ryoo2023turing samsami2024mastering uchendu2023jump vaswani2017attention
query "Crafter score achievements": gan2020noisy grigsby2024amago hafner2022director hafner2022spectrum hafner2024mastering jiang2023importance
-->
