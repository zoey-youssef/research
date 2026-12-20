---
id: hamrick2021planning
title: "On the role of planning in model-based deep reinforcement learning"
authors: [Jessica B. Hamrick, Abram L. Friesen, Feryal Behbahani, Arthur Guez, Fabio Viola, Sims Witherspoon, Thomas Anthony, Lars Buesing, Petar Veličković, Théophane Weber]
year: 2021
venue: ICLR 2021
url: https://arxiv.org/abs/2011.04021
arxiv: 2011.04021
doi:
pdf_sha256: 62b7e04acff845d5ebac42dd5d019ea96ee6da361cb31e578f0eb2a5d91f4f79
tags: [planning, muzero, mcts, ablation, generalization]
area: model-based-rl
area2: generalization
status: read
read: 2026-12-20
---

# On the role of planning in model-based deep reinforcement learning

## TL;DR

Ablates MuZero in 8 environments: search helps mostly during training (policy targets and the
data it collects), shallow Monte-Carlo search is usually enough, search at test time adds little
except in Acrobot and 9x9 Go, and planning alone does not give strong generalization.

## Problem

Model-based methods mix planning for acting, for learning and for data collection, with
differing model types and depths, so it was unclear which parts drive performance and whether
planning helps generalization (Sec. 1, pp. 1-3).

## Method

### Setup

- MuZero variants by where search is used (Fig. 3, p. 5, App. B.2, p. 18): One-Step (depth-1
  targets, acting from the policy), Learn (deep search for targets only), Data (deep search for
  acting in training only), Learn+Data, Learn+Data+Eval (MuZero).
- Environments: Acrobot, Cheetah, Humanoid (actions discretised to 5 bins per dimension), Ms.
  Pacman, Hero, Minipacman, Sokoban, 9x9 Go (Sec. 4, p. 5, App. C.3, p. 21).
- Planner knobs: tree depth D_tree, depth of pUCT selection D_UCT (prior sampling below it),
  simulations B, learned model or simulator, MCTS or breadth-first search (Sec. 3, p. 4,
  App. B.4, p. 19).

### Architecture and sizes

- MuZero: encoder, recurrent dynamics, and policy, value and reward heads; residual networks for
  most environments, small linear networks for control, a DRC LSTM dynamics for Sokoban, 6 blocks
  of 128 channels for Go (App. C, pp. 19-23).
- Baseline B: 10 (Minipacman), 25 (Sokoban), 150 (Go), 50 (others) (Sec. 4.1, p. 5).

### Objective

- Sum over unroll steps of reward, value and policy cross-entropy plus L2 (Eq. 8, p. 17). Value
  targets are n-step returns with the search value; Go uses lambda returns (App. C.5, p. 23).
- The search-budget experiments replace visit-count targets with an MPO-style target,
  prior times exp(Q / 0.1) (App. B.3, p. 18, footnote 1).

### Training and compute

- Learner steps: 2e5 Minipacman, 1.5e5 Atari, 5e6 control, 3e5 Sokoban, 1e5 Go; batch 512, 2048,
  1024, 2048 and 16 (Table 2-6, pp. 20-23).
- 400 to 2,048 CPU actors with 1 or 4 V100s, or 2 TPUs (App. C, pp. 20-22).
- 10 seeds, 5 in Go (Fig. 4, p. 6).

### Design choices

- MuZero as the testbed, for its overlap with Dyna, MPC and policy iteration (Sec. 1, pp. 2-3);
  no ablation, it frames C1-C11.
- Normalised reward, 0 = untrained agent, 1 = full MuZero (Sec. 4.2, p. 5), used in C1-C3.
- D_UCT = 1 (pUCT at the root only) in the budget experiments except Go (C6, C7).
- An observation-reconstruction loss was tried as a check on the value-only model (C12).

## Assumptions

- A1: The agent is MuZero: approximate policy iteration with a learned policy prior, value and
  value-equivalent latent model guiding the search (Sec. 2, pp. 3-4).
- A2: Single-task environments that are mostly fully observed and deterministic (Sec. 5, p. 9).
- A3: Discrete actions, continuous control being discretised (Sec. 4, p. 5, App. C.3, p. 21).
- A4: What is measured is performance after a large fixed number of learner steps, not data
  efficiency (Sec. 1, p. 3).
- A5: Training and test environments are the same, except in the maze experiments (reader's
  inference, Sec. 4.4, pp. 8-9).
- A6: The search-budget experiments use the MPO-style policy target instead of visit counts, and
  D_UCT = 1 except in Go (Sec. 4.3, p. 7, footnote 1, p. 4, App. B.3, p. 18).

## Claims

- C1: Median normalised reward over 8 environments is 46.7% for One-Step, 68.5% for Learn, 66.7%
  for Data, 90.3% for Learn+Data and 100% with search at evaluation too: search for targets and
  search for collecting data each help, and together they are the main driver
  [A1, A2, A3, A4, A5] (Sec. 4.2, pp. 5-6, Table 11, p. 33).
- C2: Which training use matters more depends on the environment: Cheetah, Sokoban and Go gain
  more from search targets (Sokoban 69.4% Learn vs 0.0% Data), while Acrobot, Humanoid, Hero,
  Ms. Pacman and Minipacman gain more from search-collected data [A1, A2, A3, A4, A5]
  (Sec. 4.2, p. 6, Table 11, p. 33).
- C3: Search at evaluation time adds only a small boost in most environments but is crucial in
  Acrobot and 9x9 Go (Learn+Data reaches 32.6% and 55.5% of full MuZero there); the authors
  suggest it may be prudent to drop test-time search [A1, A2, A3, A4, A5]
  (Sec. 4.2, p. 6, Sec. 5, p. 9, Table 11, p. 33).
- C4: Tree depth during training matters little in most environments; depth 2 recovers reasonable
  performance even in Sokoban and Go. Deeper trees correlate positively with reward in Acrobot,
  Ms. Pacman, Sokoban and Go and negatively in Minipacman [A1, A2, A3, A4, A5]
  (Sec. 4.3, p. 7, Fig. 4a, p. 6, Table 13, p. 34).
- C5: Using pUCT only at the root and sampling from the prior below it (D_UCT = 1) does as well
  as deeper exploration in every environment except 9x9 Go, where the correlation with D_UCT
  is 0.52 (p = 0.06) and drives the overall effect [A1, A2, A3, A4, A5]
  (Sec. 4.3, p. 7, Fig. 4b, p. 6, Table 14, p. 34).
- C6: The number of training simulations has a strong positive effect on the strength of the
  learned policy (significant in seven environments, p = 0.05 in Go), and Go does not learn at
  small budgets
  [A1, A2, A3, A4, A5, A6] (Sec. 4.3, p. 7, Fig. 4c, p. 6, Table 15, p. 35).
- C7: Past a point more training simulations hurt in many environments (a significant negative
  quadratic term) [A1, A2, A3, A4, A5, A6] (Sec. 4.3, pp. 7-8, Table 15, p. 35).
- C8: At evaluation, search with the learned model beats no search by a small but significant 7.4
  points, and going to 625 simulations ends 4.7 points below the baseline budget; Acrobot and
  Sokoban gain, Minipacman gets worse, the others show no clear effect [A1, A2, A3, A4, A5]
  (Sec. 4.4, p. 8, Fig. 5a, p. 7, Table 16, p. 36).
- C9: With the true simulator as model, evaluation search does somewhat better (Ms. Pacman more
  than doubles at 625 simulations, partly from leaked hidden state), but the median gain at 25 to
  625 simulations is only about 2 points [A1, A2, A3, A4, A5]
  (Sec. 4.4, p. 8, Fig. 5b, p. 7, footnote 2).
- C10: Breadth-first search, which ignores the policy prior, collapses performance at any amount
  of search with the learned model or the simulator; the authors infer that value errors are
  larger on actions the prior considers unlikely [A1, A2, A3, A4, A5]
  (Sec. 4.4, p. 8, Fig. 5c, p. 7, Fig. 11, p. 24).
- C11: On new Minipacman mazes, search with the learned model gains very slightly up to 125
  simulations and then drops sharply; the simulator helps more, most for agents trained on few
  mazes, but stays well below training on the task directly [A1, A2, A3, A4]
  (Sec. 4.4, p. 9, Fig. 6, p. 8, Fig. 12, p. 24).
- C12: Adding an observation-reconstruction loss leaves the pattern across Learn, Learn+Data and
  full search largely unchanged, speeds early learning except in Humanoid, and lets the Learn
  variant get reward in Acrobot [A1, A2, A3, A4, A5] (App. D.2, p. 25, Fig. 13, p. 25).

## Implementation notes

- pUCT constants c1 = 1.25, c2 = 19652; Dirichlet noise at the root, alpha 0.3 with fraction 0.25
  (Go: 0.25 and 0.4) (source: p. 15, Table 1, p. 20, Table 6, p. 23).
- The acting temperature starts at 1 and is multiplied by 0.95 every 5,000 learner steps
  (source: p. 17).
- MPO-style targets set the Q of unvisited actions to 0, which beat using the value (source: App.
  B.3, p. 18).
- Go uses a different implementation: a queue instead of a replay buffer (source: p. 23).

## Limitations / open questions

- The authors name single-task, mostly fully observed, deterministic environments as the limit
  of the study (Sec. 5, p. 9).
- Exploration is only studied as acting from the search during training (the Data variant);
  no intrinsic reward or planning-to-explore is tested (reader's observation, p. 4).
- The text says Ms. Pacman shows two simulations can be enough to learn well (Sec. 4.3, p. 8),
  while Fig. 4c and Fig. 19 show 2 simulations below larger budgets there (p. 6, p. 29).
- Fig. 4a's Go curve at depth 2 is well below the unlimited tree, so "reasonable" in C4 is weaker
  than full strength (p. 6).

## Related

- uses [[schrittwieser2020mastering]]: the MuZero algorithm it ablates; its Go scaling with
  search and Atari plateau are consistent with C8.
- related [[silver2018general]]: the search-and-learn loop with exact rules that MuZero extends.
- related [[danihelka2022gumbel]]: both replace visit-count targets at low budgets (here an
  MPO-style target, App. B.3, p. 18); Gumbel's completed-Q target is the principled version, for
  the low-simulation regime where C6 finds training weaker even with MPO-style targets.
- related [[hubert2021learning]]: how many sampled actions the search needs in large action spaces.
- related [[hansen2024tdmpc2]]: ablates test-time planning against the policy prior in
  continuous control, where planning on top of the policy prior gives a clear gain.
- related [[hafner2024mastering]]: a learned-model agent that trains in imagination and acts from
  the policy without test-time search.
- related [[alonso2024diffusion]]: also trains the policy inside a learned world model and acts
  without search; lookahead-search EfficientZero scores higher on Atari 100k there.
- related (our setting, untested): a shmup at 15 decisions/s with a learned model and one RTX
  3080 may favour spending search in training and acting from the policy (C1, C3), with shallow
  search (C4, C5). But these results are performance after a large fixed number of learner steps
  on hundreds to thousands of actors (A4), not data efficiency, which limited compute may break;
  a shmup needs precise short-horizon dodging that may behave like Acrobot or Go (C3), and it is
  not among the tested environments.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
