---
id: krueger2021extrapolation
title: Out-of-Distribution Generalization via Risk Extrapolation
authors: [David Krueger, Ethan Caballero, Joern-Henrik Jacobsen, Amy Zhang, Jonathan Binas, Dinghuai Zhang, Remi Le Priol, Aaron Courville]
year: 2021
venue: ICML 2021
url: https://arxiv.org/abs/2003.00688
arxiv: 2003.00688
doi:
pdf_sha256: 1d152dbd1dcde6db4501b481b277f5c8d091fd710eedc8beda0420d21f981104
tags: [domain-generalization, risk-extrapolation, v-rex, invariance, irm]
area: generalization
area2: cross-domain-transfer
status: read
read: 2026-12-19
---

# Out-of-Distribution Generalization via Risk Extrapolation

## TL;DR

REx makes training-domain risks more equal (V-REx: penalise their variance). Proves that exact
equality can recover the causal mechanism; beats IRM under covariate plus interventional shift,
but fails when label noise differs between domains and ties ERM on DomainBed.

## Problem

Models fail under distribution shift; robust optimisation covers only mixtures of the training
domains, and IRM targets invariant prediction but not covariate shift (Sec. 1, pp. 1-3, Table 1).

## Method

### Setup

- m training domains with their own P_e(X,Y), a fixed loss, no data from the test domain
  (Sec. 2, p. 2).

### Architecture and sizes

- Model-agnostic. CMNIST uses the IRM paper's hyperparameters (Sec. 4.1, p. 7); the RL agent is
  Soft Actor-Critic with an auxiliary 3-step reward predictor (App. G.3, p. 23); the financial
  task an MLP with two hidden layers of 128, tanh, dropout 0.5 (App. H.3, p. 28).

### Objective

- MM-REx: maximise over affine weights of the domain risks with each weight ≥ λ_min, equal to
  (1 − m λ_min) max risk + λ_min × sum of risks; λ_min = 0 is risk interpolation, negative values
  extrapolate (Eq. 6, Eq. 7, p. 5).
- V-REx: β × variance of the domain risks + their sum; β = 0 is ERM (Eq. 8, p. 6).

### Training and compute

- CMNIST: two training domains and one test domain; random search of 340 samples over hidden size
  2^7 to 2^12, L2 1e-4 to 1e-2, learning rate 10^-4.3 to 10^-2.8, anneal 50-250 iterations,
  penalty weight 1e2 to 1e6, steps 201-601 (App. G.1, p. 21).
- RL: batch 1,024, replay 1e6, actor, critic and encoder learning rates 1e-5, about 1e5 steps
  plotted, 10 runs (Table 6, p. 24, Fig. 5, p. 8). Hardware and time: not stated.

### Design choices

- V-REx over MM-REx: simpler, stabler and better on CMNIST, attributed to a smoother gradient field
  (belief, not tested) (p. 6, App. F, p. 18).
- Penalty on risks only, not on residual distributions as ICP does (C2) (Sec. 3.2, p. 6).
- Raise the penalty weight late, when the generalisation gap starts to grow (C13) (App. H.1, p. 25).

## Assumptions

- A1: several labelled training domains with known membership, whose variation represents the test
  variation, which may be larger (Abstract, p. 1)
- A2: all causes of Y are observed, Pa(Y) ⊆ X (Sec. 3.2, p. 6)
- A3: domains are interventions on X, leaving Y's mechanism unchanged (Sec. 3.2, p. 6)
- A4: homoskedasticity: the Bayes error of the causal mechanism is the same for every input
  (Sec. 3.2, p. 6)
- A5: linear SEM with normal noise and mean-squared error (Thm. 1, App. E.1, p. 16)
- A6: the loss is a strictly proper scoring rule and risks are exactly equal over every
  intervention on X (Thm. 2, p. 6)
- A7: Colored MNIST setups: binary label, colour spuriously correlated and reversed at test
  (Sec. 4.1, p. 7)
- A8: DeepMind Control states with appended spurious copies of state dimensions, scaled per domain
  (App. G.3, p. 23)
- A9: the IRM paper's linear SEM tasks (App. G.2, pp. 22-23)

## Claims

- C1: On Colored MNIST, raising the V-REx penalty flattens risk across test domains as the model
  ignores colour and uses shape; this can require raising the best training domain's risk
  [A7] (Sec. 3, p. 4, p. 5, Fig. 2)
- C2: In a linear SEM, a predictor with equal MSE across domains containing 3 distinct do()
  interventions on each X_i has the causal coefficients, so identification needs a number of
  domains linear in the dimension [A2, A3, A4, A5] (Thm. 1, Sec. 3.2, p. 6)
- C3: Over all interventions on X, a predictor that satisfies REx under a strictly proper scoring
  rule outputs Y's causal mechanism for every x [A2, A3, A4, A6] (Thm. 2, p. 6, App. E.1, p. 17)
- C4: ERM does not in general recover the causal mechanism even then, since its solution depends on
  the distribution over domains [A3] (Sec. 3.2, p. 6)
- C5: Colored MNIST train / test accuracy with hyperparameters tuned on the test set: V-REx
  71.5±1.0 / 68.7±0.9, IRM 70.8±0.9 / 66.9±2.5, MM-REx 72.4±1.8 / 66.1±1.5, risk interpolation
  88.9±0.3 / 22.3±4.6, ERM 87.4±0.2 / 17.1±0.6; optimum 75 [A7] (Table 2, p. 7)
- C6: With added covariate shift (class, digit or colour imbalance) and the IRM paper's
  hyperparameters, V-REx beats IRM at every imbalance level, though both fall below chance as the
  shift grows [A7] (Sec. 4.1, p. 7, Fig. 4)
- C7: Over 340 random hyperparameter draws, at small p IRM never beats chance while REx does in
  4.4%, 23.7% and 2.0% of trials for class, digit and colour imbalance at p = 0.1, 0.1 and 0.2
  [A7] (Sec. 4.1, p. 7)
- C8: With each method tuned per p, REx is at or above IRM for class and digit imbalance (tied at
  class p = 0.4, error bars overlapping at some points), but IRM is above REx for colour imbalance
  at p = 0.1 and 0.0 (bars overlapping at 0.0) [A7] (Fig. 11, App. G.1, p. 21)
- C9: On DomainBed's four cheapest datasets with training-domain validation, V-REx, IRM and ERM are
  comparable: V-REx 52.1 / 77.9 / 85.8 / 66.7, ERM 52.0 / 77.4 / 85.7 / 67.5, IRM 51.8 / 78.1 / 84.4 /
  66.6 on ColoredMNIST / VLCS / PACS / OfficeHome, 3 splits [A1] (Table 3, Sec. 4.3, p. 8)
- C10: REx does well when noise varies only in the anti-causal features but poorly when the target's
  noise varies across domains, where IRM does well; subtracting Var(Y_e) as a baseline does not fix
  it [A9] (App. G.2, pp. 22-23, Table 5)
- C11: In modified DeepMind Control tasks with spurious features, REx gets higher reward than IRM
  and ERM on finger_spin and walker_walk (10 runs, tuned on cartpole_swingup)
  [A8] (Sec. 4.4, p. 8, Fig. 5)
- C12: On 20 financial-indicator tasks IRM and REx behave alike, and neither differs significantly
  from ERM on average (ERM 54.6±4.6, IRM 55.3±5.9, REx 55.5±6.0) [A1] (App. H.3, pp. 28-29,
  Table 9)
- C13: REx and IRM are very sensitive to the penalty schedule; on CMNIST the best point to raise the
  penalty is after predictive features are learned and before memorisation, about 100 epochs
  (observational evidence only) [A7] (App. H.1, pp. 25-26, Fig. 14)
- C14: Given enough training, plain ERM with a deep network drives both the REx and IRMv1 penalties
  to near zero on CMNIST, so the penalties stop giving a training signal [A7] (Fig. 15, p. 27)
- C15: As λ_min → −∞ or β → ∞ the MM-REx or V-REx objective diverges unless all training risks are
  equal; the V-REx penalty is the mean pairwise squared risk difference (up to a factor), and with
  two domains MM-REx is an absolute-difference penalty [] (App. F.1, App. F.2, pp. 19-20)
- C16: MM-REx's perturbation set can include signed "distributions" with negative probabilities, so
  extrapolated risks need not be convex even when the training risks are [] (App. E.2, p. 17, Fig. 8, p. 18)
- C17: On PACS, average test accuracy over 10 runs is REx 71.07, IRM 70.91, ERM 70.60, Jigsaw
  71.11, with each method's batch size, learning rate and penalty
  weight chosen on VLCS using held-out-domain test performance [A1] (App. H.2, pp. 25-28, Table 8)
- C18: Counting random draws that are both above chance and higher in training than test accuracy,
  IRM has more than REx at p = 0.4 in all three imbalance variants and at p = 0.3 for class and
  digit (figure reading) [A7] (Fig. 12, p. 22)

## Implementation notes

- CMNIST: replace only the IRMv1 penalty, keeping the IRM paper's hyperparameters (source:
  Sec. 4.1, p. 7).
- RL: o = (s + noise, η·s'), s' 1 or 2 state dimensions, η = 1 and 2 in training and 3 at test
  (source: App. G.3, p. 23); penalty weight 1 applied after 10k iterations (source: Fig. 13, p. 24).
- Code link: https://anonymous.4open.science/r/12747e81-8505-43cb-b54e-e75e2344a397/ (source:
  App. A, p. 13).

## Limitations / open questions

- REx cannot tell underfitting from inherent noise, so it can force equally bad predictions where
  some examples are less noisy (Sec. 3, p. 5).
- Theorem 2 needs an uncountable set of domains; the authors offer it as insight only (p. 6).
- Extending REx to the weaker assumption E(Y|Pa(Y)) invariant is future work (App. G.2, p. 23).
- DomainBed was limited to four datasets for compute reasons (Sec. 4.3, p. 8).
- Internal inconsistency: the abstract and Sec. 4.1 claim outperformance of IRM under covariate
  shift (C6), but with per-p tuning IRM wins on two colour-imbalance levels (C8); the Fig. 12
  caption says REx often has more
  satisfactory draws for p below .5, against its own p = 0.4 points, and speaks of p greater than
  .5, outside the plotted range (Fig. 11, p. 21, Fig. 12, p. 22).
- Open question: the Theorem 1 proof compares each do() domain with observational data, which its
  statement does not list (p. 16).
- arXiv v5 was read; the proceedings version was not compared.

## Related

- related [[arjovsky2020invariant]]: the IRM comparison; REx penalises risk spread, not classifier
  gradients, and fails where target noise differs between domains.
- uses [[peters2016causal]]: Theorem 1 adapts the invariant-prediction identifiability proof.
- uses [[gulrajani2021search]]: the DomainBed suite and its baseline numbers.
- related [[johansson2019support]]: cited for the shortcomings of invariant representations.
- related [[zhao2019invariant]]: same point, for label shift.
- related [[ganin2016domain]]: argues invariant predictors over DANN-style invariant representations,
  which fail when the label marginal changes (Sec. 2.2).
- related (our setting), untested: V-REx over per-look or per-port losses is a one-line penalty an
  imitation or distillation loss could take; it assumes equal irreducible error across looks, and
  RL returns or targets whose noise differs by port would break that.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
