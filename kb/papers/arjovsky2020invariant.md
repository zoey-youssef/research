---
id: arjovsky2020invariant
title: Invariant Risk Minimization
authors: [Martin Arjovsky, Léon Bottou, Ishaan Gulrajani, David Lopez-Paz]
year: 2020
venue: arXiv preprint
url: https://arxiv.org/abs/1907.02893
arxiv: 1907.02893
doi:
pdf_sha256: 281d6e66cc3762113f8c2090e5216dce170e45867f8bea6a8273f4708bd48e66
tags: [domain-generalization, invariance, causality, out-of-distribution, irm, theory, colored-mnist]
area: generalization
area2: representation-learning
status: read
read: 2026-12-05
---

# Invariant Risk Minimization

## TL;DR

IRM learns a representation on which one classifier is optimal in every training environment
(practical form IRMv1: ERM plus a gradient-norm penalty). A linear theorem ties this to invariance
in all environments; on Colored MNIST it reaches 66.9% test accuracy against ERM's 17.1%.

## Problem

Minimising pooled training error absorbs spurious correlations (cows on grass), and shuffling data
from different sources destroys the information about which correlations are stable (pp. 1-2). The
goal is a predictor with low worst-case risk R_OOD(f) = max over e in E_all of R^e(f), using data
from a few training environments E_tr in E_all (Sec. 2, p. 3). Prior routes each fail on a
three-variable Gaussian example X1 → Y → X2 (Example 1): ERM, robust (worst-case) learning, matching
feature distributions across domains, and invariant causal prediction (ICP) (Sec. 2, pp. 3-4).

## Method

- **Definition** (Def. 3): a representation Φ elicits an invariant predictor w∘Φ across E if one
  classifier w is optimal on top of Φ for every e in E. For MSE and cross-entropy this means
  E[Y^e | Φ(X^e) = h] is equal across environments on shared support (Sec. 3, p. 5).
- **IRM** (bi-level): minimise Σ_e R^e(w∘Φ) over Φ, w subject to w ∈ argmin R^e(w̄∘Φ) for every
  training e (Sec. 3, p. 5).
- **IRMv1**: min over Φ of Σ_e [R^e(Φ) + λ ‖∇_{w|w=1.0} R^e(w·Φ)‖²]; Φ is the whole predictor, w a
  fixed scalar dummy classifier, λ ∈ [0, ∞) (Sec. 3, p. 5). Multi-output Φ is multiplied by the
  same scalar (Sec. 3.1.5, p. 8).
- **Derivation**: the constraint becomes a penalty; for linear least squares, the distance to each
  environment's optimal w (Eq. 3) is discontinuous at the invariant solution, so the normal-equation
  residual D_lin (Eq. 4) replaces it. (γΦ, w/γ) could shrink the penalty for free, so w is fixed
  (Sec. 3.1.1-3.1.3, pp. 6-7).
- **Mini-batches**: the product of the dummy-gradients from two independent batches of one
  environment gives an unbiased estimate of the squared norm (Sec. 3.2, p. 9; code in App. D, p. 31).
- **Causal frame**: environments are interventions on one acyclic structural equation model (SEM).
  An intervention is valid if the graph stays acyclic, E[Y | Pa(Y)] is unchanged and V[Y | Pa(Y)]
  stays in a finite range (Def. 5-7, pp. 10-11).

## Assumptions

- A1: training data come split into known, distinct environments, each sampled i.i.d. from its own distribution over the same variables (Sec. 2, pp. 2-3)
- A2: the invariant classifier w on top of Φ is linear (Sec. 3.1.2, Sec. 3.3, p. 9)
- A3: the losses R^e are convex and differentiable (Thm. 4, p. 8)
- A4: Y^e = Z1^e·γ + ε^e with ε^e independent of Z1^e and E[ε^e] = 0; X^e = S(Z1^e, Z2^e) with S linear and Z1 recoverable from X by a linear map (Thm. 9, p. 12)
- A5: the training environments lie in linear general position of degree r, where r is the rank of Φ: more than d − r + d/r environments (d the input dimension) with enough non-collinearity (Sec. 4.1, p. 12)
- A6: environments in E_all are valid interventions on one acyclic SEM: E[Y | Pa(Y)] unchanged and V[Y | Pa(Y)] within a finite range (Sec. 4, pp. 10-11)
- A7: the robust-learning problem satisfies KKT differentiability and qualification conditions (Prop. 2, p. 4)
- A8: Colored MNIST: label noise 0.25 and colour-label flip probabilities 0.2 and 0.1 in training, 0.9 in test; digit-shape and label distributions are identical across environments (Sec. 5.2, pp. 16-17)
- A9: synthetic data: linear Gaussian SEM, 10-dimensional causes and effects, 3 training environments, 1000 samples each (Sec. 5.1, pp. 14-15)

## Claims

- C1: In Example 1 the only predictor with finite worst-case risk over all environments is Ŷ = 1·X1 + 0·X2, the causal one; regressions that use X2 have coefficients that change with the environment [A6] (Sec. 2, pp. 3-4)
- C2: The minimiser of worst-case risk with baselines, max_e R^e(f) − r_e, is a first-order stationary point of a non-negatively weighted sum of training risks, so robust learning (and ERM) cannot discover the invariance in Example 1 and gets infinite R_OOD [A1, A7] (Prop. 2, p. 4, App. B.1, p. 27)
- C3: Matching the distribution of Φ(X) across environments can enforce the wrong invariance, since the causal feature's own distribution (and the target's) can change across environments [A1] (Sec. 2, p. 4, App. C, p. 30)
- C4: For convex differentiable R^e, v = Φᵀw with w simultaneously optimal for all e exists iff vᵀ∇R^e(v) = 0 for all e; so any linear invariant predictor decomposes with representations of several ranks, including rank 1 with w = 1.0 [A2, A3] (Thm. 4, p. 8)
- C5: The relaxed objective with fixed linear w remains non-convex (for squared loss the solutions are intersections of ellipsoids, including v = 0), hence sensitive to initialisation [A2] (Sec. 3.1.4, Fig. 2, pp. 8-9)
- C6: With at least d − r + d/r training environments in linear general position of degree r, a rank-r Φ satisfies the normal equations with classifier w in every training environment iff Φᵀw is an invariant predictor over all of E_all; higher-rank Φ needs fewer environments [A1, A2, A4, A5] (Thm. 9, Sec. 4.1, pp. 12-13)
- C7: The set of environment covariances that do not satisfy general position has measure zero [A4] (Thm. 10, App. A, p. 27)
- C8: A predictor is invariant across all valid environments of the SEM iff it attains optimal R_OOD iff it predicts from Y's direct causal parents only, E_N[f_Y(Pa(Y), N)] (asserted, no proof given) [A6] (Sec. 4, p. 11)
- C9: Theorem 9 is pessimistic: it needs environments linear in the number of parameters of Φ, while in the experiments two or three often suffice; no nonlinear-case guarantee is proved [A1, A4, A5] (Sec. 4.2, p. 13)
- C10: Robust learning generalises across interpolations of training environments while IRM can extrapolate: in Example 1 with training environments that set σ² to 10 and to 20, robust learning works for σ in [10, 20] (as printed) and IRM for all σ [A1, A2, A4, A6] (Sec. 2, p. 3, Sec. 4.1, p. 13)
- C11: On synthetic SEMs (8 setups, λ cross-validated on environment e = 5) the authors report IRM estimates causal and non-causal weights most accurately in all conditions, often orders of magnitude better than ERM, and beats ICP by a large margin; ICP rejects most covariates [A1, A2, A9] (Sec. 5.1, Fig. 4, pp. 15-16)
- C12: Colored MNIST (MLPs, mean ± std over 10 runs), train / test accuracy: ERM 87.4±0.2 / 17.1±0.6; IRM 70.8±0.9 / 66.9±2.5; grayscale ERM oracle 73.5±0.2 / 73.0±0.4; optimal invariant model 75 / 75; chance 50 / 50 [A1, A8] (Table 1, p. 17)
- C13: On Colored MNIST IRM's P(y=1 | h, e) is closer to invariant than ERM's but not perfectly, notably in the tails, which the authors suspect is finite-sample error; the curves also show that a linear w cannot always express P(y=1 | h) [A1, A8] (Sec. 5.2, Fig. 5, pp. 16-17)
- C14: Domain adaptation that matches P(Φ(X)) fails under label shift: with P(Y=1) = 1/2 in source and 9/10 in target, matched features force matched prediction rates, and the paper states target accuracy is then at most 20% although source-only training generalises [A1] (App. C, p. 30)
- C15: Conditional alignment, matching P(Φ(X) | Y), can solve Colored MNIST because digit and label distributions are equal across environments, but for discrete X with Y = F(X) ⊕ Bernoulli(p) and only P(X) varying it almost surely rejects every non-zero representation that elicits invariance, including the identity [A1] (Sec. 5.2, p. 17, App. C, p. 30)
- C16: The λ* term of the Ben-David domain-adaptation bound depends on Φ, a trade-off often ignored when it is treated as constant [] (App. C, pp. 30-31)

## Implementation notes

- Unbiased penalty: split each environment's per-sample losses into even and odd halves, take the dummy-w gradient of each mean with create_graph=True, sum their product (source: App. D, p. 31)
- Toy code: Example 1 with environments of scale 0.1 and 1.0, 10000 samples, Φ a 4×1 matrix initialised to ones, SGD lr 1e-3, 50000 iterations, loss 1e-5·error + penalty, i.e. an effective λ of 1e5 (source: App. D, p. 31)
- The paper gives no MLP size, optimiser, λ, λ schedule or selection rule for Colored MNIST (source: Sec. 5.2, pp. 15-17); the code is at github.com/facebookresearch/InvariantRiskMinimization, not read (source: Sec. 5, p. 14)
- With non-negative or vector outputs the dummy scalar multiplies the logits before the loss (source: Sec. 3.1.5, p. 8)
- Games as domains: take each training game (or each game variant) as an environment and put the penalty on the action-head logits of the policy's cross-entropy (source: assumption)
- Environments must differ in the spurious correlations but share P(action | invariant state features); different games with different action semantics may break this (source: assumption)

## Limitations / open questions

- No guarantee for nonlinear Φ (a "nonlinear general position" condition could not be stated) or for non-linear invariant classifiers (Sec. 3.3, Sec. 4.2, pp. 9, 13)
- It is open whether some non-invariant predictors survive both the ERM and invariance terms (Sec. 3.3, p. 9)
- The penalty is non-convex in general (Sec. 3.1.2, p. 7)
- Without prior knowledge there is no reason to expect generalisation outside the union of the training supports; IRM relies on the linear w for that (Sec. 6, pp. 18-19)
- With too little capacity invariance can force a null predictor (Y = X² has only the zero linear invariant rule); the dialogue suggests cross-validating λ down towards ERM (Sec. 6, p. 21)
- In the realisable case, zero training error across many environments may already give invariance (Sec. 6, pp. 21-22)
- Inconsistency: C11's "most accurate in all conditions" disagrees with Fig. 4, where ICP's non-causal error is lower than IRM's in every setup except FEU (in the four P setups the ICP bars lie below the axis floor), while IRM is lowest on causal error in all eight (figure reading) (Sec. 5.1, Fig. 4, pp. 15-16)
- Inconsistency: Assumption 8 asks for strictly more than d − r + d/r environments, Theorem 9 for at least that many (p. 12)
- Inconsistency: the dialogue points to App. D for the support-matching shortcomings; they are in App. C (p. 19, p. 30)
- Reader's check on C14: with a perfect source classifier the predicted positive rate is 1/2, which bounds target accuracy by 60%, not 20%; the 20% figure is not derived in the paper (p. 30)
- Open question: the synthetic λ is chosen on e = 5, which is listed among the training environments; the Colored MNIST selection rule is not stated, so C12 gives no held-out-domain selection protocol (p. 15)
- Open question: all evidence is synthetic or Colored MNIST; whether IRMv1 helps a transformer policy on unseen games is untested

## Related

- contradicts [[ganin2016domain]]: argues that matching feature marginals across domains, DANN's objective, can enforce the wrong invariance and fails under label shift
- related [[kirk2023survey]]: environments-as-contexts is the supervised counterpart of zero-shot generalisation across training contexts
- Gulrajani & Lopez-Paz 2021 (gulrajani2021search, same batch): benchmarks IRM against ERM under explicit model selection
- Zhao et al. 2019 (zhao2019invariant, same batch): lower bound for invariant representations under label shift

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
