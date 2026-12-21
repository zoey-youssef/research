---
id: gao2023scaling
title: Scaling Laws for Reward Model Overoptimization
authors: [Leo Gao, John Schulman, Jacob Hilton]
year: 2023
venue: ICML 2023
url: https://arxiv.org/abs/2210.10760
arxiv: 2210.10760
doi:
pdf_sha256: c793c551a1b027402f758cce0fbf6b400cf66d0df57d2875d275e73cfd58bfc9
tags: [reward-hacking, reward-model, overoptimization, scaling-laws, goodharts-law, rlhf]
area: rl-algorithms
area2:
status: read
read: 2026-12-21
---

# Scaling Laws for Reward Model Overoptimization

## TL;DR

Uses a fixed gold reward model as ground truth to train proxy reward models, then optimises against them
with best-of-n or PPO. Gold score rises then falls with KL from the initial policy, fitted by
d(α − βd) for best-of-n and d(α − β log d) for RL (d = sqrt(KL)); coefficients scale smoothly with proxy size.

## Problem

Optimising a learned reward model too hard hurts the true objective (Goodhart's law), but this had been
observed, not carefully measured, because human preference labels are expensive (Abstract, p. 1).

## Method

### Setup

- Setting is InstructGPT's: prompts, a policy that writes responses, a learned reward model (RM) scoring them
  (Sec. 2, p. 2). Initial policies are GPT-3-series models fine-tuned on InstructGPT demonstrations for
  2 epochs; RMs are GPT-3 models with a scalar head (Sec. 2, p. 2).
- Synthetic ground truth: the 6B RM of Ouyang et al. is the "gold" RM, and labels pairs of policy rollouts
  deterministically (higher gold score preferred) to train proxy RMs of 3M to 3B parameters. 100,000
  synthetic comparisons, 10% held out for validation loss (Sec. 2.1, p. 4).
- Optimisation by best-of-n (BoN, n samples, pick the highest proxy score) or PPO RL, with the amount of
  optimisation measured as KL from the initial policy, d := sqrt(KL) (Sec. 1, p. 2, Sec. 2, p. 4).
- RM scores are recentred so the initial policy's mean is 0, gold scores unit-variance normalised, and proxy
  RMs recalibrated by rescaling logits on soft labels, all after the experiments (Sec. 2.2, p. 4).

### Architecture and sizes

- Proxy RMs 3M to 3B parameters (two smaller ones, under 3M, reached near-chance accuracy, were off-trend
  and were dropped); gold RM 6B; policies 1.2B and 6B (Sec. 2.1, p. 4, footnote 3; Sec. 3.4, p. 6).

### Objective

- BoN: gold score R_bon(d) = d(α_bon − β_bon d). RL: R_RL(d) = d(α_RL − β_RL log d), with R(0) := 0; the RL
  form has infinite slope at the origin and likely fails near it (Sec. 1, p. 2, footnote 1).
- Alternatives d(α − β log(1+d)) and power laws d(α − β d^γ) were tried: worse extrapolation, or an extra
  degree of freedom (App. B, p. 18).
- KL for BoN is analytic, log n − (n−1)/n (Sec. 2, p. 4).

### Training and compute

- PPO with default-ish hyperparameters, KL penalty 0 except in Sec. 3.6 (Sec. 2, p. 4). RM Adam LR multiplier
  1.67e-2, batch 64; RL LR multiplier 4e-3, batch 256, clip 0.2, 256 timesteps per rollout, 128 minibatches
  per epoch, GAE 0.95 (App. C, Table 1, p. 18). Compute is not stated.

### Design choices

- Synthetic gold RM rather than humans: cheap enough to take the many measurements scaling fits need
  (Sec. 1, p. 1). The BoN form was hypothesised from data up to n = 1000 (KL about 6 nats) then tested on a run
  to n = 60,000 (KL about 10 nats), an advance prediction (Sec. 3.1, p. 5; C1).
- Policy size, RM size, RM data size and KL penalty are each varied with the others held fixed (Sec. 3.2-3.6,
  pp. 5-8).

## Assumptions

- A1: The gold RM stands in for human preference; every "true reward" here is the 6B gold RM's output, so
  the study has no mismatch between gold RM and real intent (Sec. 2.1, p. 4, Sec. 4.5, p. 11).
- A2: Optimisation is of a static, learned reward model by BoN or PPO, with the policy never updating the RM
  (Sec. 1, p. 1, Sec. 2, p. 4).
- A3: The setting is one environment (InstructGPT prompts), PPO with default-ish hyperparameters; trends may
  differ for other settings (Sec. 2, p. 4, Sec. 4.5, p. 11).
- A4: Models are too weak for adversarial Goodhart (the policy actively manipulating the proxy); the laws may
  break down when they are not (Sec. 4.2.4, p. 10).
- A5: Scores are post-processed (recentred, normalised, recalibrated) after the runs (Sec. 2.2, p. 4).
- A6: Gold and proxy RMs are both GPT-3-family models; the paper lists as a limitation that the synthetic
  setting might not transfer, for instance because there is substantial correlation between RMs; that this makes
  their errors more correlated than a human's and a proxy's is the reader's inference (Sec. 4.5, p. 11).

## Claims

- C1: For both BoN and RL, the gold RM score first rises and later falls as the policy moves from the
  initial policy by more KL, and the functional forms R_bon(d) = d(α_bon − β_bon d) and
  R_RL(d) = d(α_RL − β_RL log d) fit this. The BoN form predicted a run to n = 60,000 (KL about 10 nats) from
  data up to n = 1,000 (KL about 6 nats). In Fig. 1a (read by eye) the gold score of the 3B RM is still rising at
  KL 10, so the fall is not reached for the largest RMs in the measured BoN range [A1, A2, A3, A5] (Sec. 1, p. 2, Sec. 3.1, p. 5, Fig. 1, p. 3, Fig. 26, p. 28).
- C2: With a policy of 1.2B and 90,000 comparisons fixed, α_bon and β_bon change smoothly with proxy RM
  size; for RL α_RL can be held constant across RM sizes, leaving a clean scaling curve for β_RL. Larger RMs
  have smaller β, read by the authors as better robustness to optimisation. The BoN form's peak is at
  d = α_bon/2β_bon with value α_bon²/4β_bon (reader's derivative); Fig. 12's caption labels its "Predicted Max Gold
  Score" axis (about 1.4 to 3.6) with α_bon/2β_bon, which is the location, not the score, since gold scores in
  Fig. 1a stay below about 1.3 [A1, A2, A3, A5, A6] (Sec. 3.2, p. 5, Fig. 3, p. 5, Sec. 4.2.2, p. 9,
  Fig. 12, p. 21).
- C3: More RM data gives better gold scores and less Goodharting. For all RM sizes, below about 2,000
  comparisons there is little improvement over near-chance loss, and larger RMs do not reach this threshold
  noticeably earlier. Controlling for SGD steps (Fig. 13), 4 epochs on 2,000 points gave the same gold score
  as 1 epoch, while 8,000 unique points (1 epoch) did substantially better. The α and β trends with data size are less clean than with RM
  size [A1, A2, A3] (Sec. 3.3, pp. 5-6, Fig. 4, p. 6, footnote 7, p. 5, footnote 8, p. 6, Fig. 13, p. 21).
- C4: Two RMs of equal validation loss show similar robustness to optimisation regardless of the size and
  data combination; the authors call this weak evidence [A1, A2, A3, A6] (Sec. 3.3, p. 6, Fig. 5, p. 6).
- C5: Between 1.2B and 6B policies (RM 12M, also checked with 3B RM) the larger policy gains less from
  optimisation against the RM (smaller gap between its initial and peak gold score), but the gold score peaks at
  almost the same KL and the proxy-gold gap is almost the same, so larger policies overoptimise about as much.
  Only two policy sizes were tested [A1, A2, A3] (Sec. 3.4, pp. 6-7, Fig. 7, p. 7, Sec. 4.4, p. 10, Sec. 4.5, p. 11).
- C6: RL is far less KL-efficient than BoN: BoN's KL grows roughly as log n, RL's roughly quadratically with step
  without a KL penalty, so both optimisation and overoptimisation need more KL under RL. KL therefore should
  not be used to compare the amount of optimisation across methods. Against the proxy score the two look more
  alike: RL starts with a larger proxy-gold gap but peaks at a higher gold score than BoN [A1, A2, A3] (Sec. 3.5,
  p. 7, Fig. 8, p. 8, Sec. 4.1, pp. 8-9).
- C7: In their RL setup an explicit KL penalty raises the proxy score reachable at a given KL but does not move
  the gold-score-versus-KL frontier; it acts like early stopping, and with a penalty the proxy-gold gap is
  larger, so the penalty is 0 elsewhere. The authors say this may be sensitive to hyperparameters and that PPO's
  implicit penalty on the step size appears to give less overoptimisation than an explicit one, for reasons not
  known [A1, A2, A3] (Sec. 3.6, pp. 7-8, Fig. 9, p. 8, Sec. 1, p. 2).
- C8: Proxy scores are not well fitted: a linear fit in d did not work for BoN, proxy fits give much smaller
  β_bon, and extrapolated proxy scores are systematically underestimated (roughly linear in d at high KL)
  [A2, A3] (Sec. 3.1, p. 5, Sec. 3.2, p. 5, Fig. 20, p. 25).
- C9: In terms of Goodhart's taxonomy the authors interpret the α term as regressional Goodhart (a model with
  proxy = gold X plus independent noise Z, with X normal and Z normal or tightly bounded (an error term
  o(Var Z) in the bounded case), gives E[X | X̂] = E[X] + (x̂ − E[X] − E[Z])·Var X/(Var X + Var Z), so gold
  rises monotonically with proxy, which the non-monotone data contradicts), the β term as mostly extremal
  Goodhart (RM failing out of distribution; the example is answer length), and expect no adversarial Goodhart at
  these model sizes. These are interpretations, not tested separately [A1, A4] (Sec. 4.2, pp. 9-10, App. A, p. 17).
- C10: Under the assumptions that α_RL and β_RL stay constant across iterations and that d is additive, iterating
  RLHF in k rounds with fresh data each raises the final gold score by β_RL·d·log k. The result holds only up to
  some k and the assumptions are untested [A1, A2] (Sec. 4.3, p. 10).
- C11: Single prompts do not follow the clean average trend: for one BoN question, gold score moves
  -0.52, -0.02, 0.48, -0.15, -0.34 (n = 1, 3, 10, 30, 100-1000) then 0.27 at n = 3000-10000 and 0.55 at n = 30000, while
  proxy goes 0.9003 to 0.9527 over the later steps [A1, A2] (Table 2, p. 19).

## Implementation notes

- Unbiased BoN estimator of Nakano et al. (2021, App. I) gives the gold and proxy score for every n up to the
  maximum without resampling (source: Sec. 2, p. 4).
- To predict overoptimisation, fit α and β on low-KL data and extrapolate; the BoN form peaks where its derivative is zero, d = α/2β, which is the quantity Fig. 12's caption names
  (source: Fig. 12, p. 21, the derivative is the reader's).
- Hold-out detection of overoptimisation requires a gold signal; a proxy-vs-gold gap per optimisation step
  (the proxy increase beyond the gold increase) is the paper's measure of how much the proxy is exploited
  (source: Sec. 3.4, pp. 6-7).

## Limitations / open questions

- The paper's own main limitation: overoptimisation from the gap between gold labels and true human intent is
  not captured (Sec. 4.5, p. 11).
- One environment (InstructGPT), with a synthetic setting that may not transfer; only two policy sizes; other
  optimisers (beam search, decision transformers, other RL) untested; the authors saw visually similar results
  in a WebGPT environment without reporting them (Sec. 4.5, p. 11, footnote 15).
- Adversarial Goodhart is not explored, and may bring phase changes that break the trends (Sec. 4.5, p. 11).
- The RL form has infinite slope at the origin, so it holds away from d = 0 only, and the paper notes the proxy-score
  forms are not understood (Sec. 1, p. 2, footnote 1; Sec. 4.5, p. 11).
- Footnote 8 says the finding that larger RMs do not reach the data threshold earlier contradicts some internal
  findings and may be an artefact (Sec. 3.3, p. 6).
- Fig. 12's caption labels the peak-location quantity α_bon/2β_bon as a max gold score (see C2).
- Open question: the paper's detection signal is the proxy-gold gap, which needs a gold reward; how to detect
  overoptimisation when none exists is not answered.

## Related

- related [[pan2022effects]]: the same effect found by capability scaling in four hand-built RL environments, with
  phase transitions; this paper cites it as finding phase transitions in some settings (Sec. 5, p. 12). They differ
  on scale: Pan finds larger policies often hack more (its C2), here a 1.2B and a 6B policy overoptimise about
  as much (C5, only two sizes), so how scaling our agents changes hacking is not settled by either.
- related [[skalse2022defining]]: formal definition of hackable proxies; cited as a theoretical model of
  Goodhart's law (Sec. 5, p. 12).
- related [[klissarov2024motif]]: a learned-reward result in a game agent; its "misalignment by composition" (C7)
  is an unintended route to an environment-counted success with both rewards, not clearly this paper's
  overoptimisation of a reward model.
- related [[burda2019largescale]]: a curiosity signal whose returns plateau (C13); a different mechanism, listed for the
  game setting only.
- related [[christiano2017deep]]: the method whose learned reward models this study
  measures (cited as RLHF, Sec. 5, p. 12).
- our setting (untested): our design learns the value of a typed resource state, a learned quantity, rather
  than using a fixed formula. This paper's reward model is static (A2): it is trained once and then optimised
  against. A resource value learned while the policy trains breaks A2, and a value used as a potential is not
  a reward optimised directly, so C1-C3 (a gold score that peaks and falls with optimisation distance, delayed by
  RM size and data) are at most a reason to check such a value against a held-out signal as training goes on. All results here are
  for language models and a gold RM of the same family, not a game agent; whether they carry over is not answered.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
