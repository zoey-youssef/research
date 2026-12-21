---
id: rafailov2024scaling
title: Scaling Laws for Reward Model Overoptimization in Direct Alignment Algorithms
authors: [Rafael Rafailov, Yaswanth Chittepu, Ryan Park, Harshit Sikchi, Joey Hejna, W. Bradley Knox, Chelsea Finn, Scott Niekum]
year: 2024
venue: NeurIPS 2024
url: https://arxiv.org/abs/2406.02900
arxiv: 2406.02900
doi:
pdf_sha256: b92241e5714f35fb6f248429dc3735fe3d399a40609336a1b887cbffac3cee49
tags: [reward-hacking, overoptimization, scaling-laws, direct-alignment, human-preferences, offline]
area: rl-algorithms
area2:
status: read
read: 2026-12-21
---

# Scaling Laws for Reward Model Overoptimization in Direct Alignment Algorithms

<!-- Read from arXiv v2 (5 Nov 2024, 36 pages incl. appendix and checklist). -->

## TL;DR

DPO, IPO and SLiC train no separate reward model yet still over-optimise: GPT-4-judged quality on
summarization rises then falls as the policy moves (in KL) from its reference, worst for the 1B model.
Fit accuracy and loss don't predict quality. Single runs; the second model and dataset check is weak.

## Problem

Over-optimisation of a learned reward model in RLHF had been measured (Gao et al. 2023). Direct alignment
algorithms (DAAs) fit no explicit reward and sample nothing on-policy, so whether and why they degrade the
same way was unclear (Sec. 1, p. 2, Sec. 2.3, p. 4).

## Method

### Setup

- Reddit TL;DR, 92K preferred/dispreferred pairs; Pythia models supervised fine-tuned on TL;DR, then
  aligned for 1 epoch (App. B, p. 16).
- Quality: GPT-4 (gpt-4-turbo-2024-04-09) win rate against the dataset's summary on 256 held-out prompts,
  sampled at temperature 1.0; this stands in for Gao et al.'s gold reward (Sec. 3.2, p. 5, App. B, p. 16).
- Three losses, seven β (0.01 to 0.5), three sizes, checkpoints at each quarter epoch (Sec. 3.1, p. 4,
  Fig. 2, p. 5).

### Architecture and sizes

- Pythia 1B, 2.8B and 6.9B; extra runs with Gemma2-2b on Anthropic HH (Sec. 3, p. 4, App. F, p. 30).
- Toy check: a tree MDP with three actions per state and an RNN policy (Fig. 6, p. 10, App. E.1, p. 19).

### Objective

- DAA loss: E g(β log π/π_ref(y_w) − β log π/π_ref(y_l)) with g = −log σ (DPO), (x − 1)² (IPO) or
  max(0, 1 − x) (SLiC) (Eq. 4, Sec. 2.3, p. 3).
- Fitted law: R(d) = d(α − β log d), d = sqrt(KL(π ‖ π_ref)), R the win rate (Eq. 5, p. 5).

### Training and compute

- Batch 128 (8 accumulation steps), RMSProp, learning rate 0.5e-6 with 150 warmup steps, 1 epoch; 2 or 4
  A40 GPUs for 1B and 2.8B, 4 A100 for 6.9B; wall-clock not stated (App. B, p. 16).

### Design choices

- GPT-4 win rate as the gold signal, since there is no gold reward model (C3).
- One run per configuration, the budget spent on many configurations instead of seeds (checklist item 7,
  p. 33).

## Assumptions

- A1: The policy is trained offline on fixed pairs as a contextual bandit, with no on-policy samples
  (Sec. 2.3, p. 3, Sec. 4, p. 7).
- A2: A GPT-4 win rate against the dataset answer measures true quality (Sec. 3.2, p. 5, Fig. 1, p. 4).
- A3: The setting is Reddit TL;DR summarization with Pythia models of 1B to 6.9B, supervised fine-tuned
  first and trained for at most one epoch (Sec. 3, p. 4, App. B, p. 16).
- A4: One training run per configuration; no seed variance is measured (p. 33).
- A5: The dataset of pairs covers a vanishing part of prompt-response space, and for each prompt some
  response is absent from it (Sec. 4, p. 8, Prop. 1, p. 8).
- A6: Preferences follow the Bradley-Terry model, which DPO's loss g = −log σ encodes; IPO and SLiC use
  other losses (Sec. 2.1, p. 2, Sec. 2.3, p. 3).

## Claims

- C1: For DPO, IPO and SLiC the win rate is hump-shaped in the KL from the reference: past a point a
  larger KL budget lowers quality, as in RLHF with a reward model [A1, A2, A3, A4] (Sec. 3.1, p. 4,
  Fig. 1, p. 4).
- C2: With weak KL constraints most runs are best at the first quarter-epoch checkpoint and then degrade
  while KL mostly rises (at 6.9B, DPO with β = 0.01 goes from about 0.55 to about 0.0 by three quarters);
  tighter runs need not (DPO β = 0.1 holds near 0.5, and β = 0.5 peaks only at three quarters; values read by
  eye) [A2, A3, A4]
  (Sec. 3.1, p. 4, Fig. 2, p. 5, Fig. 8, p. 17).
- C3: Gao et al.'s RL form d(α − β log d) relates d = sqrt(KL) to the win rate, halving the RMSE of a
  quadratic in KL, but a quadratic in d does about as well; no coefficients or errors are reported
  [A2, A3, A4] (Sec. 3.2, p. 5, Eq. 5).
- C4: DPO and SLiC behave alike; IPO reaches lower KL at the same β and the authors find it less prone
  to over-optimisation [A2, A3, A4] (Sec. 3.1, p. 5, Fig. 1, p. 4, Fig. 2, p. 5).
- C5: The 1B model wins less, reaches much higher KL under the same β and over-optimises almost at once
  under all three losses; the 6.9B model tends to be less prone, and with IPO shows "little to no"
  over-optimisation [A2, A3, A4] (Sec. 3.1, p. 5, Fig. 1, p. 4).
- C6: Length-regularised DPO (2.8B) still over-optimises; it wins less than standard DPO at low KL and more
  only at high KL [A2, A3, A4] (Sec. 3.3, p. 6, Fig. 3, p. 6).
- C7: The implicit reward's correlation with response length is higher for smaller models and, the authors
  say, for smaller KL budgets; they hypothesise that limited capacity makes a model extrapolate on simple
  features. In the figure R² is at most about 0.36 and stays near 0.26-0.36 for 1B at all KL [A3, A4]
  (Sec. 3.3, p. 6, Fig. 3, p. 6).
- C8: Neither the implicit reward's accuracy on held-out preferences (best-fit R² 0.016 DPO, 0.163 IPO,
  0.054 SLiC) nor the loss (R² about 0, 0.045, 0) predicts win rate; IPO's weak trend with accuracy comes
  from model size [A2, A3, A4] (Sec. 3.4, p. 6, Fig. 4, p. 7).
- C9: Win rate against the forward KL (the falling implicit reward of preferred answers) has the same hump,
  so falling likelihoods of preferred answers are needed for gains up to a point, after which quality
  drops [A2, A3, A4] (Sec. 3.5, p. 7, Fig. 5, p. 8).
- C10: With finite pairs the DAA loss is not strictly convex: under conditions on the comparison matrix and
  given unseen responses, infinitely many minimisers put weight on out-of-distribution responses
  [A1, A5] (Sec. 4, p. 8, Prop. 1, p. 8).
- C11: In a toy tree MDP with one preference pair, DPO, IPO and SLiC put substantial probability on unseen
  trajectories and the preferred trajectory's probability falls; DPO is noisy, three repeats ending near
  0, 0.1 and 0.85 for the preferred one (read by eye) [A1, A5] (Sec. 4, p. 9, Fig. 7, p. 9, Fig. 18,
  p. 30).
- C12: Proposed cause: the logits act as soft Q-values, so offline DAA training bootstraps on unseen
  tokens, more optimistically for small β (an argument, not tested) [A1, A6] (App. D, p. 18).
- C13: With Gemma2-2b on Anthropic HH the authors report the same trend. The plots show win rate rising from
  about 0.64 to about 0.76-0.79 and then falling little (DPO about 0.73 at the largest KL) or hardly (SLiC),
  the later points within each other's error bars (read by eye) [A2, A4] (App. F, p. 30, Fig. 19, p. 30).

## Implementation notes

- Evaluate intermediate checkpoints, not only the end of the epoch, and pick β and the stopping point on a
  quality measure separate from the training loss and accuracy (source: Sec. 3.4, p. 6, Fig. 2, p. 5,
  the advice is an assumption).
- The code is the DPO authors' with unchanged hyperparameters except those in App. B (source: App. B,
  p. 16).

## Limitations / open questions

- The paper shows the problem and gives a partial theoretical account but no fix, and still assumes a model
  of human preferences (App. A, p. 16).
- No larger models could be tried (Sec. 6, p. 10).
- The text says 6.9B with IPO shows little to no over-optimisation, yet in Fig. 2 several IPO runs at 6.9B
  still fall between the first quarter and the end (Sec. 3.1, p. 5, Fig. 2, p. 5).
- The toy MDP's preferred trajectory is given as the a1 path in the setup, while the plot legends label the
  a0 path "chosen" (App. E.1, p. 19, Fig. 7, p. 9, Fig. 9, p. 21).
- In the Gemma2 plots KL is not ordered by β (DPO: the largest KL, about 49, is at β = 0.1, and β = 0.01
  reaches only about 22), unlike the Pythia pattern, which weakens C13 further (Fig. 19, p. 30).
- The error bars are not defined, and the checklist says no seeds were repeated (checklist item 7, p. 33).
- Open question (reader's): the same GPT-4 judge both defines quality and has its own biases; no human
  evaluation checks the hump.

## Related

- extends [[gao2023scaling]]: the same question and functional form, asked of direct methods with a GPT-4
  win rate in place of a gold reward model.
- related [[rafailov2023direct]]: studies the over-optimisation DPO left open. Its sentiment frontier kept
  high reward at every KL (its C6) and it said no significant tuning is needed (its C11); here quality
  depends strongly on β and stopping point, in another task with another judge.
- uses [[hejna2024contrastive]]: Prop. 1 is adapted from its finite-data argument (its C3).
- related [[skalse2022defining]]: cited for reward hacking; the implicit reward here is one more proxy.
- related [[pan2022effects]]: cited for over-optimisation in RL; there larger policies often hack more,
  here larger language models over-optimise less.
- related [[kumar2020conservative]]: cited for out-of-distribution bootstrapping in offline RL, the account
  C12 applies to DAAs.
- related (our setting): untested, reader's view. It answers whether a DPO-style method escapes
  over-optimisation on pairs ranked by progress or taken from recordings: not by having no reward model.
  There are two separate risks. (a) Flaws in the ranking are learned (reader's inference; no experiment here
  varies the labels). (b) The policy drifts to behaviour the pairs do not cover, which needs no flaw in the
  ranking: with finite pairs the loss leaves unseen responses free (C10-C12, and
  CPL's C3), and one preference was enough in the toy MDP (C11). So fixing the ranking
  would not by itself remove it. β, a regulariser such as CPL's λ, and the stopping point are the controls,
  and setting them needs a quality check that the loss and preference accuracy don't give (C8): in a game,
  rollouts judged by something other than the ranking, such as a one-credit run. Language models with a
  GPT-4 judge; nothing here is sequential control. Not tested.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
