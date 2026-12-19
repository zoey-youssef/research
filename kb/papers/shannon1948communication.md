---
id: shannon1948communication
title: A Mathematical Theory of Communication
authors: [Claude E. Shannon]
year: 1948
venue: Bell System Technical Journal 1948 (27:379-423, 623-656)
url: https://doi.org/10.1002/j.1538-7305.1948.tb01338.x
arxiv:
doi: 10.1002/j.1538-7305.1948.tb01338.x
pdf_sha256: 6e4e3411984f3edf99dbfe8b941cb5e8a321379ff0cae6ae5c1f592ad8882ca8
tags: [information-theory, entropy, channel-capacity, compression, foundational]
area: distillation-compression
area2: representation-learning
status: read
read: 2026-12-17
---

# A Mathematical Theory of Communication

<!-- The PDF read is the typeset reprint "with corrections" of BSTJ 27:379-423 and 623-656,
served by the Computer History Museum (55 pages; printed page numbers equal PDF pages). -->

## TL;DR

Founds information theory: entropy measures the information a random source produces, and every
channel has a capacity. Sources can be coded near entropy, and data sent reliably over a noisy
channel at any rate below capacity, but not above it; the proofs don't give practical codes.

## Problem

Communication engineering had a logarithmic measure of information from Nyquist and Hartley, but
no theory of how noise in the channel and the statistics of the message limit what can be sent
(p. 1). The paper treats the meaning of messages as irrelevant: what matters is that a message is
one chosen from a set of possible messages (p. 1).

## Method

### Setup

- A system has five parts: information source, transmitter (encoder), channel with noise,
  receiver (decoder) and destination (Fig. 1, p. 2).
- Three cases: discrete (symbols), continuous (functions of time) and mixed (p. 3). Part I is
  discrete without noise, Part II discrete with noise, Parts III and IV continuous, Part V the
  rate of a continuous source under a fidelity criterion.

### Architecture and sizes

- A discrete source is a stochastic process, modelled as a finite-state Markoff chain that emits
  a symbol per transition (Sec. 2, Sec. 4, pp. 5-8). "Ergodic" means long sequences almost
  surely have the same statistics (Sec. 5, pp. 9-10).
- Entropy of probabilities p_i: H = -sum p_i log p_i, in bits for base 2 (Sec. 6, p. 11).
  Conditional entropy H_x(y) is the uncertainty left in y when x is known, and
  H(x,y) = H(x) + H_x(y) (Sec. 6, p. 12). A source's entropy is the average over its states
  (Sec. 7, p. 13).
- Redundancy is one minus the ratio of entropy to the maximum for the same alphabet (Sec. 7,
  p. 14).
- Noiseless capacity: C = lim log N(T) / T, N(T) the number of allowed signals of duration T
  (Sec. 1, p. 3). Noisy capacity: C = max over input sources of H(x) - H_y(x), where the
  "equivocation" H_y(x) is the uncertainty about the input given the output (Sec. 12, pp. 20-22).
  The difference is what is now called mutual information (the paper calls it the rate R).
- Continuous case: entropy H = -integral p log p (Sec. 20, p. 35); rate and capacity written as
  the integral of P(x,y) log [P(x,y) / (P(x) P(y))] (Sec. 24, p. 42).
- Entropy power: the power of white noise with the same entropy (Sec. 21, p. 39).
- Rate of a source for fidelity v1: the minimum of that integral over all systems P_x(y) whose
  average distortion rho(x,y) equals v1 (Sec. 28, p. 49). This is rate-distortion theory.

### Objective

- Source coding: maximise source symbols sent per second (Sec. 9, p. 16).
- Channel coding: maximise the rate at which the error frequency can be made arbitrarily small
  (Sec. 13, p. 22).
- Lossy coding: minimise rate for a given average distortion (Sec. 28, pp. 49-50).

### Training and compute

- none

### Design choices

- A logarithmic measure: it is additive over independent parts and matches how engineering
  quantities scale (p. 1); the entropy form follows from three axioms (C1).
- A constructive source code from cumulative probabilities (near Fano's method), used to prove
  C9 (Sec. 9, p. 17).
- The noisy-channel proof averages the error over random codes instead of constructing one
  (C12, C13; Sec. 13, pp. 23-24).

## Assumptions

- A1: The source (or finite-state transducer input) is discrete, over a finite alphabet, and a
  finite-state Markoff process (Sec. 2, Sec. 4, pp. 5-8).
- A2: The source is ergodic: long sequences have the same statistics (Sec. 5, pp. 9-10).
- A3: The noiseless channel has a finite set of symbols with fixed durations, and its constraints
  on sequences are a finite-state graph (Sec. 1, pp. 3-4).
- A4: Arbitrarily long blocks, and so arbitrarily long coding delay, are allowed
  (Sec. 10, p. 18, Sec. 14, p. 25).
- A5: The noisy discrete channel has finitely many states and fixed transition probabilities
  (Sec. 11, p. 19).
- A6: Signals are limited to a band of W cycles per second, so a duration T is 2TW numbers
  (Sec. 19, pp. 34-35, Sec. 24, p. 41).
- A7: The noise is added to the signal and is independent of it (Sec. 24, pp. 42-43).
- A8: The noise is white Gaussian noise of power N (Sec. 25, p. 43).
- A9: The transmitter's limit is on average power P (Sec. 25, p. 43).
- A10: Source and system are ergodic, fidelity is judged by a "reasonable" criterion that long
  samples estimate, and the distance rho(x,y) is continuous (Sec. 27, Sec. 28, pp. 48-49).
- A11: The source is white noise and fidelity is mean-square error (Sec. 29, p. 51).
- A12: A block of seven binary symbols arrives intact or with exactly one symbol wrong, the eight
  cases equally likely (Sec. 17, p. 27).

## Claims

- C1: The only measure H(p_1..p_n) that is continuous in the p_i, increases with n for equal
  probabilities, and adds up as a weighted sum when a choice is split into successive choices
  is H = -K sum p_i log p_i with K > 0 [] (Thm. 2, p. 11, App. 2).
- C2: H is zero only for a certain outcome, maximal (log n) for equal probabilities, subadditive
  (H(x,y) <= H(x) + H(y), equality iff independent), and conditioning never increases it on
  average (H(y) >= H_x(y)) [] (Sec. 6, pp. 11-12).
- C3: For long sequences of length N, all but a set of arbitrarily small total probability have
  (log 1/p)/N arbitrarily close to H, so there are about 2^(HN) likely sequences [A1, A2]
  (Thm. 3, Thm. 4, pp. 13-14).
- C4: The per-symbol entropy of N-blocks and the conditional entropy of the next symbol given the
  previous N-1 both decrease monotonically to H [A1, A2] (Thm. 5, Thm. 6, p. 14).
- C5: A finite-state transducer's output has entropy per unit time no larger than its input's,
  and equal if the transducer is invertible [A1] (Thm. 7, p. 15).
- C6: Over statistics reaching about eight letters, ordinary English is roughly 50% redundant
  [] (Sec. 7, pp. 14-15).
- C7: A finite-state constrained channel of capacity C = log W has a transition-probability
  assignment whose symbol entropy equals C [A3] (Thm. 8, p. 16, App. 4).
- C8: A noiseless channel's capacity is log W, W the largest real root of a determinant equation
  built from the symbol durations [A3] (Thm. 1, p. 4, App. 1).
- C9: A source of entropy H bits per symbol can be sent over a noiseless channel of capacity C at
  an average C/H - eps symbols per second for any eps > 0, and never faster than C/H
  [A1, A2, A3, A4] (Thm. 9, p. 16).
- C10: Coding blocks of N symbols by cumulative probability uses H' bits per symbol with
  G_N <= H' < G_N + 1/N, G_N the block entropy per symbol [A1] (Sec. 9, p. 17).
- C11: A side "correction channel" can fix all but an arbitrarily small fraction of errors if its
  capacity equals the equivocation H_y(x), and cannot if it is smaller [A5]
  (Thm. 10, pp. 20-21).
- C12: A source of entropy per second H <= C can be sent over a noisy channel with arbitrarily
  small error frequency; if H > C the equivocation can be brought below H - C + eps and no code
  gets it below H - C [A2, A4, A5] (Thm. 11, p. 22).
- C13: Following the proof of C12 to build a code is generally impractical, and apart from trivial
  and limiting cases no explicit series of near-ideal codes was known [] (Sec. 14, p. 24).
- C14: The number of signals of duration T that can be told apart with error probability at most
  q grows as 2^(C T), for any q other than 0 or 1 [A5] (Thm. 12, p. 25).
- C15: For the seven-symbol one-error channel, capacity is 4/7 bit per symbol and Hamming's code
  (4 message, 3 parity symbols) corrects every error at that rate [A12] (Sec. 17, pp. 27-28).
- C16: A function with no frequencies above W is determined by its samples spaced 1/(2W)
  seconds, via a sum of sin(x)/x terms [A6] (Thm. 13, p. 34).
- C17: For a fixed variance the Gaussian has the largest differential entropy; unlike discrete
  entropy, differential entropy depends on the coordinates and can be negative, but rates and
  capacities don't [] (Sec. 20, pp. 36-38, Sec. 24, p. 42).
- C18: A linear filter with response Y(f) changes entropy per degree of freedom by
  (1/W) integral of log |Y(f)|^2 over the band [A6] (Thm. 14, p. 39).
- C19: The entropy power of a sum of two ensembles is at least the sum of their entropy powers
  and at most the sum of their average powers [A6] (Thm. 15, p. 41, App. 6).
- C20: With additive independent noise, the rate is H(y) - H(n), and capacity is its maximum over
  input distributions [A7] (Thm. 16, p. 43).
- C21: The capacity of a band-W channel with white Gaussian noise power N and average signal
  power P is W log((P+N)/N) [A6, A7, A8, A9] (Thm. 17, p. 43).
- C22: With arbitrary noise of average power N and entropy power N1,
  W log((P+N1)/N1) <= C <= W log((P+N)/N1) [A6, A7, A9] (Thm. 18, p. 44).
- C23: Writing C = W log((P+N-eta)/N1), eta decreases monotonically to 0 as P grows
  [A6, A7, A9] (Thm. 19, p. 45).
- C24: With peak power S instead, C >= W log(2S/(pi e^3 N)), for large S/N
  C <= W log(((2/(pi e))S + N)/N) (1+eps), and C / (W log(1+S/N)) -> 1 as S/N -> 0
  (band starting at 0) [A6, A7, A8] (Thm. 20, p. 46).
- C25: Processing the received signal, even randomly, cannot increase the rate [] (App. 7, p. 54).
- C26: A source with rate R1 at fidelity v1 can be sent over a channel of capacity C with
  fidelity as near v1 as desired if R1 <= C, and not if R1 > C [A4, A10] (Thm. 21, p. 50).
- C27: A white-noise source of power Q and band W1 has rate W1 log(Q/N) at mean-square error N
  [A11] (Thm. 22, p. 51).
- C28: For any band-W1 source of power Q and entropy power Q1,
  W1 log(Q1/N) <= R <= W1 log(Q/N) at mean-square error N [A6, A10] (Thm. 23, p. 51).

## Implementation notes

- Entropy in bits uses log base 2; natural log gives nats ("natural units") (source: pp. 1-2).
- The block code of C10 gives message s the first m_s binary digits of the cumulative
  probability of the more probable messages, log2(1/p_s) <= m_s < 1 + log2(1/p_s)
  (source: Sec. 9, p. 17).
- The Hamming code's parity positions are 1, 2 and 4, and the three parity checks read as a
  binary number give the wrong position, 0 for none (source: Sec. 17, p. 28).
- Modern texts call R = H(x) - H_y(x) mutual information, and C25 the data-processing
  inequality; neither name is in the paper (source: assumption).

## Limitations / open questions

- The coding theorems are asymptotic: near-ideal coding needs long delays (p. 18, p. 25).
- The continuous case is not fully rigorous by the author's own account (Part III, p. 32).
- Capacity under a peak power limit is only bounded (Sec. 26, p. 45).
- The formal rate-distortion solutions are hard to evaluate and were computed in only a few
  simple cases (Sec. 29, p. 51).
- The sampling theorem (C16) is stated without proof, citing the author's 1949 paper (p. 34).
- The semantic content of messages is outside the theory (p. 1).
- Open question (reader): Appendix 6, behind the lower bound in C19, shows that Gaussians with
  proportional covariances satisfy the conditions for a stationary point; we saw no argument
  there that it is the global minimum.

## Related

- related [[vandenoord2019contrastive]]: (C2) its InfoNCE loss bounds mutual information, the rate quantity
  H(x) - H_y(x) defined here.
- related [[eysenbach2022maximum]]: (C4) ties a policy's expected entropy, as defined here, to the size
  of the set of dynamics and reward changes it is robust to.
- related (our setting, untested): the entropy bonus in PPO is this H of the action
  distribution (C1, C2), and policy distillation's cross-entropy and KL losses are built on it.
- related (our setting, untested): a fixed-size agent memory is a finite channel from past to
  future frames; C12 and C26 say what it can carry at a given error, but need a known source
  distribution and long blocks, which a game-playing agent's history doesn't give.
- related (our setting, untested): quantised or downsampled observations are lossy codes (C26);
  no concrete design rule for a pixel-input agent follows from the paper alone.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
