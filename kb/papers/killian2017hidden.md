---
id: killian2017hidden
title: Robust and Efficient Transfer Learning with Hidden Parameter Markov Decision Processes
authors: [Taylor Killian, Samuel Daulton, George Konidaris, Finale Doshi-Velez]
year: 2017
venue: NeurIPS 2017
url: https://arxiv.org/abs/1706.06544
arxiv: 1706.06544
doi:
pdf_sha256: 3fc3061c5fd421fbfe89354765673d1d07c4fd7370de7fcbf2e44cea4c55bf5e
tags: [hip-mdp, transfer, dynamics-model, latent-context, model-based-rl, bayesian-neural-network]
area: cross-domain-transfer
area2: model-based-rl
status: read
read: 2026-12-21
---

# Robust and Efficient Transfer Learning with Hidden Parameter Markov Decision Processes

## TL;DR

One Bayesian network predicts the dynamics of a family of tasks from state, action and a learned
5-number code per task. On a new task, fitting the code and then the network from one episode gives
a good policy on acrobot, simulated HIV and a 2D toy (whose new task is one of 2 trained variants).

## Problem

The earlier HiP-MDP used Gaussian processes, scaled poorly, combined the latent code linearly with
basis functions and needed every training task to visit the same state-action pairs (p. 1, p. 3).

## Method

### Setup

- A family of MDPs sharing states, actions and reward, differing in hidden parameters that are fixed
  within a task; the agent is told when the task changes, and the reward function is given
  (Sec. 2, p. 2).
- Training data: transitions from 2 (toy), 8 (acrobot) and 5 (HIV) task instances, 500 episodes per
  instance (App. C.1, p. 16).

### Architecture and sizes

- Feed-forward BNN on (state, one-hot action, code) predicting the state change: 3 layers of 25
  units (toy), 2 of 32 (acrobot, HIV); code of 5 numbers (App. C.1, p. 15, App. C.2, p. 16).
- Policy: a DDQN with layers of 256 and 512, trained only on episodes simulated by the model
  (App. C.3, p. 16, p. 17).

### Objective

- α-divergence between model predictions and observed transitions, for the code and then the
  weights (Sec. 4.1, p. 5, App. C.1, p. 16).

### Training and compute

- On a new instance: one real episode, then update the code with the weights fixed, then the weights
  too; 500 simulated episodes train the policy (Alg. 1, p. 5, App. C.3, p. 17).
- Toy domain: about 8 h for 300 episodes, against close to 70 h for the Gaussian-process version
  (App. A.1, p. 12).

### Design choices

- The code is a network input, not a linear weight on basis outputs (C2).
- Code and weights take alternating small updates (C3).
- A BNN in place of Gaussian processes, for run time (App. A.1, p. 12).

## Assumptions

- A1: tasks differ only in a finite set of hidden parameters of one dynamical system, fixed within a
  task (Sec. 2, p. 2)
- A2: low-dimensional continuous observed state, discrete actions, and a known reward function
  (Sec. 2, p. 2, Alg. 1, p. 5)
- A3: a large batch of transitions from several training instances is available (Sec. 7, p. 9)
- A4: the new instance's parameters are drawn like the training ones: in acrobot and HIV small
  perturbations of one setting, in the toy domain one of two binary classes both seen in training
  (reader's inference, Sec. 5.1, p. 6, App. B, p. 14, p. 15)

## Claims

- C1: On new instances of the three domains the HiP-MDP has a good policy after one episode, above
  the from-scratch model, a single shared model without a code, and model-free DDQN over the first
  10 episodes on the toy and HIV domains. The toy model was trained on one instance of each of its
  two classes, so there it recognises a known variant rather than adapting to a new one (reader's
  reading) [A1, A2, A3, A4] (Fig. 2, p. 6, Sec. 5.1, p. 6, Fig. 4, p. 8)
- C2: A network taking the code as input predicts and controls at least as well as linearly combined
  basis functions, clearly better on the toy domain, whose dynamics are nonlinear in the hidden
  parameter, and in HIV reward [A1, A2, A3, A4] (Sec. 5.1, p. 6, Fig. 4, p. 8, Fig. 6, p. 13)
- C3: Small alternating updates of the code and of the shared weights transferred best; large ones
  make the network ignore either the code or the state [A1, A2, A3] (Sec. 4.1, p. 5)
- C4: On acrobot the from-scratch model and the linear version end close to the HiP-MDP within a few
  episodes (read off the figure); the text puts the HiP-MDP one episode ahead of the model-based
  baselines [A1, A2, A3, A4] (Fig. 3b, p. 7, Sec. 5.2, p. 7)
- C5: One model trained on all instances without a code does worse than training from scratch on
  acrobot and far better than from scratch on HIV (read off the figures)
  [A1, A2, A3, A4] (Fig. 3b, p. 7, Fig. 4b, p. 8)
- C6: Given many more episodes the baselines also learn good policies for the new instance
  [A1, A2, A4] (App. D, p. 17, Fig. 8, p. 17)

## Implementation notes

- HIV states are standardised to zero mean and unit variance (source: App. C.1, p. 16)
- Unstable HIV parameter draws are filtered out (source: App. B.3, p. 15)
- Code: github.com/dtak/hip-mdp-public, not read here (source: footnote 4, p. 6)

## Limitations / open questions

- The method assumes a batch of data already collected; learning the network online from the first
  instance overfits to early instances (Sec. 7, p. 9).
- Acrobot and HIV instances are the same equations with perturbed constants. The toy domain's
  binary hidden parameter flips what the direction keys do, moves the wall and changes the wind's
  direction, but both values are in training (p. 3, Sec. 5.1, p. 6, App. B.1, p. 14). No experiment
  has a new task with unseen rules or observations (reader's observation).
- Results are curves without tables; no arm updates only the code through all 10 episodes
  (reader's observation, Alg. 1, p. 5).

## Related

- related [[bouammar2015autonomous]]: transfer across a sequence of control tasks through a shared
  latent basis.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
