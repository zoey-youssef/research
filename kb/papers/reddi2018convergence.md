---
id: reddi2018convergence
title: "On the Convergence of Adam and Beyond"
authors: [Sashank J. Reddi, Satyen Kale, Sanjiv Kumar]
year: 2018
venue: ICLR 2018
url: https://arxiv.org/abs/1904.09237
arxiv: 1904.09237
doi:
pdf_sha256: 75a949b0751e81c490e7eee76efadd1eb8868c64f44275d8d1542a8f42cb7c01
tags: [optimization, adam, amsgrad, adaptive-learning-rate, convergence, online-convex-optimization]
area: training-tuning
area2:
status: read
read: 2026-12-17
---

# On the Convergence of Adam and Beyond

## TL;DR

Adam and RMSProp can fail to converge on simple convex problems, because their averaged squared
gradients forget, and the original Adam proof is wrong. AMSGrad divides by the running maximum
instead, has a convex regret bound, and did as well or better in a preliminary study.

## Problem

Adam, RMSProp, Adadelta and Nadam scale each coordinate by an exponential average of past squared
gradients, so they rely on roughly the last few gradients only. They had been observed to fail to
converge in some settings, such as learning with large output spaces, where rare large gradients
are informative but their influence dies out quickly (Abstract, Sec. 1, p. 1).

## Method

### Setup

- Online convex optimisation: at step t the learner picks x_t in a feasible set F, then sees the
  loss f_t; regret is the summed loss minus that of the best fixed point of F (Sec. 2, p. 2).
- A generic adaptive method: m_t = φ_t(g_1..g_t), V_t = ψ_t(g_1..g_t), x_{t+1} = the projection
  onto F, in the norm weighted by √V_t, of x_t − α_t m_t/√V_t; SGD, AdaGrad and Adam are choices
  of φ, ψ (Alg. 1, Sec. 2, p. 3).

### Architecture and sizes

- AMSGrad: m_t = β1t m_{t−1} + (1−β1t) g_t, v_t = β2 v_{t−1} + (1−β2) g_t², v̂_t = max(v̂_{t−1},
  v_t), x_{t+1} = projection, in the norm
  weighted by √V̂_t, of x_t − α_t m_t/√v̂_t; no ε and no bias correction (Alg. 2, p. 5).
- AdamNc: Adam's form with per-step β1t and β2t; β2t rises over time (Sec. 5.1, p. 8, Alg. 3,
  p. 19).
- Experiment models: logistic regression on MNIST (784-d, 10 classes); an MLP with one hidden layer
  of 100 ReLU units on MNIST; CIFARNET on CIFAR-10 (two convolution layers of 64 channels, 6×6
  kernels, 2×2 max pooling, local response normalisation, fully connected layers of 384 and 192,
  dropout with keep probability 0.5) (Sec. 5, p. 7).

### Objective

- Minimise the regret R_T, so that the average regret goes to zero (Sec. 2, p. 2).

### Training and compute

- Minibatch 128; β1 = 0.9 and β2 fixed at a value from {0.99, 0.999}; α (and β2) by grid search.
  α_t = α/√t for logistic regression, constant α for the neural networks (Sec. 5, p. 7).
- The plots run to 5000 iterations (logistic regression, MLP) and about 2e6 (CIFARNET) (Fig. 2,
  p. 7). Seeds, hardware and wall-clock time: not stated.

### Design choices

- Keep the maximum of v_t, so the learning rate α_t/√v̂_t never increases (C9, compared with Adam
  in C14-C16).
- Alternative: keep Adam's form and raise β2 over time (C11, C12); no experiment compares it.
- A plain average of all v_t instead of the maximum would be close to AdaGrad with smoothed
  gradients, with similar convergence (p. 6; stated, not shown).

## Assumptions

- A1: The loss functions are convex (Sec. 2, p. 2, Sec. 4, p. 6).
- A2: The feasible set has bounded diameter D∞, gradients are bounded by G∞ in every coordinate,
  and updates are projected onto the set (Sec. 2, p. 2, Thm. 4, p. 6).
- A3: The Adam analysed has its bias correction removed; the authors say their arguments also apply
  with it (footnote 1, p. 3).
- A4: The step size is α_t = α/√t (Sec. 2, p. 3, Thm. 4, p. 6).
- A5: β1t never exceeds β1; the O(√T) corollaries let it decay, as β1 λ^(t−1) or β1/t (Thm. 4,
  p. 6, p. 8).
- A6: β2 is constant and β1 < √β2 (Thm. 2, p. 4, Thm. 4, p. 6).
- A7: β1 is held constant over time in the counterexamples (Sec. 3, p. 5).
- A8: In the counterexamples of Theorems 2 and 3 the problem is built for the given β1, β2: a rare
  large gradient C, chosen large enough for them (App. B, p. 12, App. C, p. 14).
- A9: AdamNc's β2t schedule satisfies both conditions of Theorem 5, among them that √v_t/α_t never
  decreases (Thm. 5, p. 8).
- A10: The real-data results are supervised classification on MNIST and CIFAR-10 with grid-searched
  hyperparameters (Sec. 5, pp. 6–7).
- A11: In the counterexamples of Theorems 1 and 6 it is the other way round: β1 = 0, and β2 is set
  small from the gradient size C and held constant: 1/(1+C²) with C > 2 (Theorem 1), or
  2/((1+C²)C²) with C ≥ 2, at most 0.1 (Theorem 6) (Sec. 3, p. 4, App. A, p. 10, App. F, p. 22).

## Claims

- C1: The change in inverse learning rate, Γ_{t+1} = √V_{t+1}/α_{t+1} − √V_t/α_t, is positive
  semi-definite for SGD and AdaGrad but can be indefinite for Adam and RMSProp, so their learning
  rate can increase [A3] (Sec. 3, Eq. 2, p. 4).
- C2: There is an online convex problem where Adam has non-zero average regret: on F = [−1, 1], loss
  Cx every third step and −x otherwise, C > 2, β1 = 0, β2 = 1/(1+C²), α_t = α/√t with α < √(1−β2);
  the iterates go to x = +1, the worst point, instead of −1 [A1, A2, A3, A4, A7, A11] (Thm. 1,
  Sec. 3, p. 4, App. A, pp. 10–11).
- C3: The same example also defeats Adam with a constant step size, while SGD and AdaGrad have
  average regret going to zero on it [A1, A2, A3, A7, A11] (Sec. 3, p. 4).
- C4: For any constant β1, β2 in [0, 1) with β1 < √β2 there is an online convex problem where Adam
  has non-zero average regret [A1, A2, A3, A4, A6, A7, A8] (Thm. 2, p. 4, App. B, pp. 12–14).
- C5: For any such β1, β2 there is also a stochastic convex problem, with losses drawn i.i.d., on
  which Adam does not converge to the optimum; the proof drops the projection and starts at
  x_1 ≥ 0 [A1, A3, A6, A7, A8] (Thm. 3, p. 5, App. C, pp. 14–16).
- C6: Adding ε to the denominator does not help: for any ε > 0 there is a problem and a setting
  meeting Kingma and Ba's conditions, β1 = 0 and β2 = 2/((1+C²)C²) with the losses rescaled by
  √ε, on which Adam has non-zero average regret; no other β1, β2 are shown with ε
  [A1, A2, A3, A4, A7, A11] (Thm. 6, App. F, pp. 21–23, Sec. 3, p. 4).
- C7: So with constant β1 and β2 neither momentum nor ε secures convergence; ε, β1 and β2 would have
  to depend on the problem, in high dimensions typically per coordinate [A6, A7, A8, A11] (Sec. 3,
  pp. 4–5).
- C8: The convergence proof of Adam in Kingma and Ba is incorrect: it assumes Γ_t is positive
  semi-definite, and the authors also found problems in its Lemmas 10.3 and 10.4 [] (Sec. 4, p. 5,
  App. D, p. 16).
- C9: AMSGrad's step size per coordinate is non-increasing, so Γ_t is positive semi-definite even
  with constant β2 [A4] (Sec. 4, Alg. 2, p. 5).
- C10: AMSGrad's regret is bounded by the sum of three terms, in D∞²√T Σ_i √v̂_{T,i} / (α(1−β1)),
  in the decaying momentum, and in α √(1+log T) Σ_i ‖g_{1:T,i}‖₂ / ((1−β1)²(1−γ)√(1−β2)) with
  γ = β1/√β2; its worst case in T is O(√T) [A1, A2, A4, A5, A6] (Thm. 4, p. 6, App. D, p. 19).
- C11: The bound can be considerably better than SGD's O(√(dT)) when Σ_i √v̂_{T,i} ≪ √d and
  Σ_i ‖g_{1:T,i}‖₂ ≪ √(dT), and momentum decaying only as β1/t still gives O(√T)
  [A1, A2, A4, A5, A6] (Sec. 4, p. 6).
- C12: AdamNc has a data-dependent regret bound under conditions on β2t; with β2t = 1 − 1/t it is a
  momentum version of AdaGrad whose regret can be much better than SGD's O(√(dT)) when
  Σ_i ‖g_{1:T,i}‖₂ ≪ √(dT) [A1, A2, A4, A5, A9] (Thm. 5, p. 8).
- C13: Adadelta, Nadam, and more generally any method that scales by essentially a fixed-size window
  of past squared gradients, have the same problem; the general analysis is omitted
  [A1, A2, A7, A8, A11] (Sec. 1, p. 2, Sec. 6, p. 8).
- C14: On synthetic problems (loss 1010x every 101st step, or with probability 0.01, else −10x, on
  [−1, 1]; β1 = 0.9, β2 = 0.99) Adam goes to the wrong end x = +1. In the online case AMSGrad
  reaches the optimum −1 and its average regret goes to zero, while Adam's stays away from zero; in
  the stochastic case AMSGrad moves towards −1, about −0.85 at the end of the plot (read from the
  figure) [A1, A2] (Sec. 5, Fig. 1, pp. 6–7).
- C15: On MNIST logistic regression AMSGrad beats Adam in both train and test loss, and was observed
  to be more robust to parameter changes (no data shown for that) [A10] (Sec. 5, p. 7, Fig. 2).
- C16: On CIFAR-10 with CIFARNET, AMSGrad does considerably better than Adam in train loss and
  accuracy, and the gain carries over to test loss (accuracy is not plotted) [A10] (Sec. 5,
  pp. 7–8, Fig. 2).
- C17: In a preliminary study, one of the proposed variants performs similarly to or better than
  Adam on common machine learning problems [A10] (Sec. 1, p. 2, Sec. 6, p. 8).
- C18: On the MNIST network with one hidden layer, AMSGrad's plotted train loss stays below Adam's
  through most of the 5000 iterations; no test curve is shown and the text does not discuss the plot
  [A10] (Fig. 2, p. 7).

## Implementation notes

- AMSGrad keeps a third vector of the parameters' size, v̂, beside m and v (source: Alg. 2, p. 5);
  the paper says the variants have the same time and space requirements as Adam (source: Sec. 1,
  p. 2).
- With F = R^d the projection is the identity (source: Sec. 2, p. 3).
- Algorithm 2 has no ε; an implementation needs one to avoid dividing by zero, as library versions
  add (source: assumption).
- The α grid and the chosen values are not given (source: Sec. 5, p. 7).

## Limitations / open questions

- The regret theory is for convex losses only; the neural-network results are empirical (Sec. 5,
  p. 6).
- The authors call the empirical study preliminary and the counterexample carefully constructed,
  while finding it not unrealistic that such an issue could at least slow convergence (Sec. 1, p. 2,
  Sec. 3, p. 5).
- The examples are said to extend to decreasing β1 as long as β2 stays bounded away from 1; only
  constant β1 is proven (Sec. 3, p. 5).
- With ε, only β1 = 0 and a very small β2 are shown to fail, so no theorem covers the usual β1 =
  0.9, β2 = 0.999 together with ε; Theorem 2 covers those betas but has no ε (reader's
  observation, p. 4, pp. 21–23).
- AMSGrad is analysed with decaying β1t but typically run with constant β1 (Sec. 4, p. 5).
- The version read (arXiv v1, 2019) says its proof supplies a constant factor 2/(1−β1) that the
  original proof's bound was missing (footnote 3, p. 18).
- The momentum term of Corollaries 1 and 2 has no 1/α, although the theorems' corresponding term
  divides by α_t = α/√t (reader's observation, p. 6, p. 8).
- C2 says C > 2 in the main text and C ≥ 2 in the appendix, whose regret 2C−4 is zero at C = 2
  (reader's observation, p. 4, pp. 10–11).
- Appendix B states the condition β1 < √β2 as Kingma and Ba's, Appendix A writes β1²/√β2 < 1; the
  first implies the second (reader's observation, p. 10, p. 12).
- The plots show single curves with no spread (reader's observation, Fig. 1, p. 6, Fig. 2, p. 7).
- Open question: none of the experiments uses a non-stationary data distribution, such as RL's
  (reader's observation, Sec. 5, pp. 6–7).

## Related

- contradicts kingma2015adam (not on main yet): C2, C4 and C8 reject its convergence result, its
  claims C5 to C7 (regret bound, average regret and sparse-feature rate).
- related (our setting): our PPO trainer (`lib/gthrl/ppo.py`) uses `torch.optim.Adam` with default
  betas, a set ε, gradient-norm clipping and, in its Atari preset, a linearly annealed rate. No
  theorem here covers default betas together with ε. Whether Adam's non-convergence shows up there,
  or AMSGrad would change anything, is untested.
- related [[andrychowicz2021matters]]: PPO ablations on Adam's learning rate, momentum and RMSProp
  ([[andrychowicz2021matters#C24]]); AMSGrad is not among the claims there.
- related [[mnih2016asynchronous]]: asynchronous deep RL with RMSProp, one of the methods C1 and C13
  say can fail ([[mnih2016asynchronous#C11]]).
- related [[godbole2024playbook]]: advice on which Adam hyperparameters to tune at which budget,
  β2 among the last ([[godbole2024playbook#C9]]).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
