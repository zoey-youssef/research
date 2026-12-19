---
id: kalman1960filtering
title: "A New Approach to Linear Filtering and Prediction Problems"
authors: [R. E. Kalman]
year: 1960
venue: Journal of Basic Engineering (Trans. ASME) 82(D):35-45, 1960
url: https://www.cs.yale.edu/homes/yry/readings/general/Kalman1960.pdf
arxiv:
doi: 10.1115/1.3662552
pdf_sha256: 843702a802f72ff71417bd122fd4e82644a51bbd0f2fd7941601880079052c3b
tags: [kalman-filter, state-space, filtering, prediction, recursive-estimation, control, duality, gaussian, theory]
area: maths-foundations
area2: memory
status: read
read: 2026-12-17
---

# A New Approach to Linear Filtering and Prediction Problems

<!-- Version read: a retyping of the 1960 paper made in 2002 by John Lukesh from a photocopy, hosted on a
Yale page. The transcriber keeps what he took for errors in the original and warns that subscripts and
equations may hold transcription mistakes (p. 12). Page references are PDF pages; the transcriber says
pages break at about the same points as the original (p. 12), so PDF page N is about journal page 34 + N
(N = 1 to 11). -->

## TL;DR

Estimates the hidden state of a noisy linear system from its observations by a recursion that keeps
only the last estimate and an error covariance (the Kalman filter), for stationary or changing
statistics, and shows this problem is the mathematical dual of noise-free optimal control.

## Problem

Given noisy observations up to now, estimate a signal in the past (smoothing), now (filtering) or
ahead (prediction) (Sec. Optimal Estimates, p. 2). Wiener's approach specified the answer as an
impulse response that was hard to synthesise and compute, needed a new derivation for each
generalisation and obscured its assumptions (p. 1).

## Method

### Setup

- Time is discrete. A hidden state vector x evolves as x(t+1) = Φ(t+1;t) x(t) + u(t), where u is
  independent Gaussian noise with zero mean and covariance Q(t); the observation is y(t) = M(t) x(t)
  (Eq. 16-17, p. 6). There is no separate measurement-noise term: noise in the measurements is put
  into the state (Example 1, p. 9).
- Wanted: the estimate x*(t1|t) of x(t1) from y(t0), ..., y(t) with the smallest expected loss
  (Problem I, p. 6).

### Architecture and sizes

- State of size n, observation of size p ≤ n (p. 6). The filter is a linear system of the same size:
  x*(t+1|t) = Φ*(t+1;t) x*(t|t-1) + Δ*(t) y(t) (Eq. 21, p. 6).
- Recursion, started from the covariance P*(t0) of the initial state (Eq. 28-30, p. 7): gain
  Δ* = Φ P* M' [M P* M']⁻¹; filter matrix Φ* = Φ - Δ* M; error covariance
  P*(t+1) = Φ* P*(t) Φ' + Q(t), where ' is transpose.

### Objective

- The expected value of a loss L of the estimation error, with L zero at zero, symmetric and
  non-decreasing in the size of the error; squared error is one example (Eq. 2, Eq. 3, p. 3).

### Training and compute

- none

### Design choices

- Describe random signals by states and state transitions (first-order difference equations) instead
  of impulse responses: one derivation then covers the variants (C9) (pp. 1-2).
- Treat estimation as orthogonal projection onto the span of the observations, so only first and
  second order averages are needed (C2, C3) (pp. 3-4).
- Keep the time step discrete to stay rigorous and elementary (p. 2).

## Assumptions

- A1: Time is discrete, at equally spaced sampling instants (p. 2).
- A2: The observed signal comes from a linear dynamic system, Eq. 16-17, whose matrices Φ and M are
  nonrandom functions of time (p. 6).
- A3: The driving noise u(t) is Gaussian, zero mean and independent from step to step (pp. 5-6).
- A4: Φ, M, Q and the initial covariance are known; obtaining the model from data is a separate
  question (pp. 6-7).
- A5: M(t) P*(t) M'(t) is invertible; it is if Q and P*(t0) are positive definite and no row of M is
  linearly dependent on the others (p. 7).
- A6: The loss is zero at zero, symmetric and non-decreasing in the error (Eq. 2, p. 3).
- A7: The conditional distribution of the wanted variable is symmetric about its mean and convex
  below it (p. 3).
- A8: Either the processes are Gaussian, or the estimate is restricted to a linear function of the
  observations and the loss is squared error (p. 4).
- A9: The processes have zero mean (p. 4).
- A10: In the control problem every state variable is measured exactly, there is no noise, and the
  cost is a sum of quadratic forms of the state with positive definite matrices (p. 8).

## Claims

- C1: For a loss as in A6 and a conditional distribution as in A7, the estimate with the smallest
  average loss is the conditional expectation; this holds in particular for Gaussian processes
  [A6, A7] (Thm. 1, p. 3).
- C2: (Theorem 1-a) For squared error the conditional expectation is optimal without the symmetry and convexity
  conditions [] (p. 3).
- C3: With zero-mean processes that are Gaussian, or with a linear estimate and squared error, the
  optimal estimate is the orthogonal projection of the wanted variable onto the linear span of the
  observations [A6, A8, A9] (Thm. 2, p. 4).
- C4: Nonlinear estimation can beat linear estimation only when the processes are non-Gaussian, and
  then only by using at least third-order statistics [] (p. 3).
- C5: The optimal one-step predictor is the linear system of Eq. 21 with gain, filter matrix and error
  covariance given by the recursion Eq. 28-30; the expected squared error is the trace of P*(t)
  [A1, A2, A3, A4, A5, A9] (Thm. 3, pp. 6-7).
- C6: The optimal filter needs only the model of the process and the gain Δ*(t): its state is the
  previous estimate and its input the last measurement [A1, A2, A3, A4, A5, A9] (Fig. 3, p. 6).
- C7: Predictions further ahead are x*(t+s|t) = Φ(t+s;t+1) x*(t+1|t) for s ≥ 1
  [A1, A2, A3, A4, A5, A9] (p. 7).
- C8: The same formulation and solution apply to stationary and nonstationary statistics and to
  growing-memory and infinite-memory filters [A1, A2, A3, A4] (Abstract, p. 1, p. 2).
- C9: If Φ and M are constant, the filter becomes a stationary system as t → ∞, the case of classical
  Wiener theory (stated as "it can be shown") [A2, A3, A4, A5] (p. 8).
- C10: Duality: the estimation recursion (Eq. 28-30) and the recursion of the noise-free optimal
  regulator (Eq. 35-37) turn into each other by transposing the matrices and reversing time
  [A1, A2, A3, A4, A5, A10] (Thm. 4, p. 8).
- C11: In the example of a first-order signal in white noise the solution reduces to one scalar
  recursion C(t+1) = 1 - b²/(a² + b² + φ² b² C(t)), with C(0) = 0, a² and b² the variances of the
  signal's driving noise and the measurement noise, and φ the signal's coefficient
  [A1, A2, A3, A4] (Eq. 38, p. 9).
- C12: For a particle moving at constant unknown velocity whose position is measured in correlated
  noise, after many observations (t ≫ 1) current measurements are used almost only to estimate the noise; with
  uncorrelated noise the mean squared position error is, for t ≫ 1, about a²b²t²/(b² + a²t³/3), matching earlier
  continuous-data results (a² is the velocity variance, b² the noise variance)
  [A1, A2, A3, A4] (Eq. 39, p. 10).

## Implementation notes

- Equation 32, the single recursion for P*, is printed with the factor "P*(t)M(t)"; it should read
  M(t)P*(t), which is what substituting Eq. 28-29 into Eq. 30 gives (source: p. 7, p. 12; the
  substitution is the reader's).
- The recursion needs no observations, so gains can be computed ahead of time when the matrices are
  known ahead (source: Eq. 28-30, p. 7).
- The now-common form with separate measurement noise and a predict/update split is not in this
  paper (source: Eq. 16-17, p. 6).

## Limitations / open questions

- The assumptions behind the gain formula, convergence and stability of the covariance recursion and
  stability of the filter are deferred to a later paper (Remark i, Remark m, pp. 7-8).
- Finding the model (the matrices and noise covariance) from data is not treated (p. 6).
- It is not known which processes other than Gaussian ones satisfy the conditions of Theorem 1 (p. 3).
- Better nonlinear filters may exist for non-Gaussian problems; little is known about obtaining them
  (footnote 4, p. 1).
- The noise covariance is written G(t) after Eq. 15 (p. 5) and Q(t) elsewhere (Eq. 24, p. 7).

## Related

- related [[hausknecht2015deep]]: an agent's recurrent state is a learned, nonlinear counterpart of
  this filter's fixed-size summary of past observations under partial observability; neither paper
  draws the link.
- related [[samsami2024mastering]]: its world model uses linear state-space layers for memory; the
  state-transition form is the same, but the matrices there are learned and not an estimator of a
  known model.
- related: Gu et al. 2020 (gu2020hippo, not on main yet) also compresses a history into a fixed-size
  state updated by a linear recursion, for a different goal (approximating the past signal).
- related (our setting): narrow and untested. Tracking a sprite or bullet of unknown,
  constant velocity from noisy position detections is this paper's Example 2 (Eq. 39, p. 10); the
  filter gives velocity and a predicted position with a fixed memory and a few small matrix products.
  It assumes linear motion, known noise levels and known identity of the tracked object, none of which
  pixels give for free.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
