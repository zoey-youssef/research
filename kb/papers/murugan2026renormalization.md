---
id: murugan2026renormalization
title: "Renormalization Group Flow in Persistent Homology"
authors: [Jeff Murugan]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2612.24768
arxiv: 2612.24768
doi:
pdf_sha256: ed421d8235b389473805600523989f3f0c5335ebde4e687b9f33c72d90e972df
tags: [persistent-homology, topological-data-analysis, renormalization-group, fractal-dimension, theory]
area: maths-foundations
area2:
status: read
read: 2026-12-17
---

# Renormalization Group Flow in Persistent Homology

## TL;DR

Defines a flow on persistence diagrams that shrinks all filtration scales and deletes short bars, with
persistent entropy as its monotone and power-law lifetime densities as its scaling states. Theory with
toy examples; some formulas and statements don't hold as printed (reader's observations, Limitations).

## Problem

Persistent homology records which topological features survive across scales but has no dynamics:
nothing says how a summary transforms when fine scales are removed, unlike the renormalisation
group of physics (Sec. 1, p. 3).

## Method

### Setup

- Input: a persistence diagram of one homological degree, intervals [b, d) with lifetime d − b, or
  more generally a locally finite measure on the half-plane (Sec. 2, p. 5, Sec. 4, p. 7).

### Architecture and sizes

- R_t rescales births and deaths by e^(−t) and deletes a bar once its lifetime falls below a fixed
  Λ > 0; essential bars are carried along (Sec. 4, Eq. 9, Eq. 10, p. 7).
- Continuous form: ∂_t ρ = ∂_b(bρ) + ∂_d(dρ) − Γ_Λ ρ, and for the lifetime density n(ℓ),
  ∂_t n = ∂_ℓ(ℓ n) for ℓ > Λ (Eq. 14, Eq. 15, p. 8).

### Objective

- No optimisation. Monitored functionals: p-total persistence C^(p) = Σ ℓ^p and persistent entropy
  E = −Σ p_a log p_a with p_a = ℓ_a / Σ ℓ over finite bars, E = 0 for at most one bar
  (Eq. 17, p. 10, Eq. 20, p. 11).

### Training and compute

- none

### Design choices

- Deletion by lifetime only, which makes R_t a semigroup (C1, C2); a rule depending on birth and
  death separately generally doesn't (Sec. 4, p. 8).
- Entropy rather than total persistence as the monotone, because total persistence decays by
  rescaling alone (C4, C5) (Sec. 5, p. 10).
- Measure-valued diagrams, because no finite diagram is scale covariant (C8).

## Assumptions

- A1: Single-parameter persistence diagrams in one homological degree; essential bars are unchanged and lifetime statements concern finite bars (Sec. 4, p. 7)
- A2: Bars are deleted by a cutoff on lifetime alone, at a fixed scale Λ > 0 (Sec. 4, p. 8)
- A3: The diagram is finite (Thm. 5.4, p. 11)
- A4: Vietoris-Rips filtration of the four corners of a unit square (Sec. 6, p. 12)
- A5: Finite bars have bounded lifetimes (Prop. 7.1, p. 15)
- A6: A measure-valued diagram whose lifetime density is supported on [Λ, ∞) (Sec. 7, p. 15)
- A7: The exponent α exceeds 1, so total persistence is finite (Sec. 7, pp. 15-16)
- A8: Suitably self-similar data, in degree zero (Eq. 33, Sec. 7, p. 16)
- A9: A power-law lifetime density bounded above by ℓ_max, seen in the window Λe^t much smaller than ℓ_max (Sec. 7, p. 17)
- A10: The translation between the physics and topology vocabularies and the literature survey, both
  done with GPT-6.2's help, are right; the author takes responsibility for the results (p. 20)

## Claims

- C1: R_t B equals the initial diagram restricted to lifetimes at least Λe^t and then rescaled by
  e^(−t) [A1, A2] (Lemma 4.1, p. 7).
- C2: The maps satisfy R_t ∘ R_s = R_(t+s), and the paper states R_0 = id (see Limitations)
  [A1, A2] (Prop. 4.2, p. 8).
- C3: d_B(R_t B, R_t B') ≤ e^(−t) d_B(B, B') + Λ in bottleneck distance, and the additive Λ
  cannot be removed [A1, A2] (Prop. 4.4, p. 9).
- C4: p-total persistence never increases, decays at rate p between deletions and jumps down at each
  deletion, for every p > 0; it is stationary only when it vanishes [A1, A2, A3]
  (Prop. 5.1, p. 10).
- C5: Persistent entropy never increases, is constant exactly while no bar is deleted, drops
  strictly at deletions while at least two bars remain, and is 0 at the trivial fixed point, making
  it a c-function (see Limitations) [A1, A2, A3, A10] (Thm. 5.4, pp. 11-12).
- C6: For the unit square the H1 loop (lifetime √2 − 1) is deleted at log((√2 − 1)/Λ), before the
  three finite H0 bars at log(1/Λ); the H0 entropy is log 3 and then 0, the H1 entropy stays 0
  [A2, A4] (Sec. 6, pp. 13-14).
- C7: A diagram with finite lifetimes bounded by ℓ_max reaches its essential part at RG time
  log(ℓ_max/Λ), so every finite diagram flows to a trivial fixed point in finite time
  [A1, A2, A5] (Prop. 7.1, p. 15).
- C8: The only scale-covariant lifetime densities, R_t n = e^(−αt) n, are power laws ℓ^(−(1+α)),
  and no finite diagram realises them [A2, A6] (Eq. 29-31, Sec. 7, p. 15).
- C9: Their entropy, taken over the persistence-weighted lifetime density, is the constant
  α/(α − 1) + log(Λ/(α − 1)) (see Limitations) [A2, A6, A7] (Eq. 32, p. 16).
- C10: The exponent α is the persistent-homology fractal dimension, and equals the Hausdorff
  dimension [A8, A10] (Eq. 33, Sec. 7, p. 16).
- C11: The degree-zero barcode of the middle-thirds Cantor set has 2^(n−1) finite bars of length
  3^(−n), giving α = log_3 2 ≈ 0.631; it still flows to triviality in finite time [A2]
  (Sec. 7, p. 16).
- C12: In the scaling window total persistence decays as e^(−pt) for p > α and e^(−αt) for p < α,
  with a logarithmic correction at p = α [A1, A2, A9] (Eq. 35, p. 17).
- C13: The paper summarises C12 as a decay exponent γ(p) = min(p, α) with a kink at p = α, against
  γ(p) = p for generic finite data, and offers it as a test for fractal data (see Limitations)
  [A2, A9] (Eq. 36, p. 17).
- C14: Exactly self-similar data have only discrete scale invariance, so total persistence shows
  log-periodic oscillation (period log 3 for the Cantor set); statistically self-similar data should
  show the exponent without it [A2, A9] (Sec. 7, p. 17).
- C15: Data fall into universality classes fixed by the essential barcode and the decay exponents of
  each degree (trivial, manifold and fractal classes), ordered by persistent entropy
  [A1, A2, A8, A10] (Sec. 7, p. 18).

## Implementation notes

- Because of C1 the flow needs no time stepping: filter the initial diagram at Λe^t and rescale
  (source: Lemma 4.1, p. 7).
- The deletion times in Fig. 2 (about 2.1 and 3.0) correspond to Λ = 0.05, which the text doesn't
  state (source: assumption).
- To measure γ(p), fit the slope of log C^(p)(t) against t over the window; the paper says standard
  TDA software suffices and gives no fit procedure (source: Sec. 7, p. 17).

## Limitations / open questions

- Admitted: the flow acts on diagrams, not on complexes or data; stability holds only down to the
  cutoff; worked examples are mostly H0; the power-law analysis is only asymptotic for real data,
  with no rate of approach (Sec. 8, pp. 19-20).
- Reader's observation: Eq. 35 gives γ(p) = p for p > α and α for p < α, which is max(p, α), not
  the min(p, α) of Eq. 36, repeated in the introduction and discussion (p. 4, p. 17, p. 18).
  Eq. 35 is right, so C12 holds; only Eq. 36 and its repeats are wrong.
- Reader's observation: by Lemma 4.1, R_0 deletes bars shorter than Λ, so R_0 = id holds only for
  diagrams without them (p. 7, p. 8).
- Reader's observation: with one finite bar left, E = 0 before and after its deletion, so "constant
  only if nothing is deleted" and "stationary precisely at fixed points" fail; the square's H1 bar
  is such a case (p. 11, p. 14).
- Reader's observation: "stationary precisely at fixed points" also fails for any finite diagram
  between deletions, where E is constant while R_t still moves the diagram (p. 1, p. 11, p. 14); and
  distinct fixed points don't get distinct values, since every trivial one has E = 0 (p. 4, p. 14).
- Reader's observation: E* in Eq. 32 is the entropy of a density over lifetime values, not the
  continuum form of Eq. 20 over bars; weighting bars as Eq. 20 does, E would fall as the eigen-diagram's
  mass decays (p. 16).
- Reader's observation: E* is negative for small Λ, against the text's E* > 0 (p. 12, p. 16).
- Inconsistency: the discussion lists the c-function result as "a conjecture", though Thm. 5.4
  states and proves it (p. 11, p. 18).
- Eq. 31 is printed as ℓ^(1+α); the derivation and check next to it use ℓ^(−(1+α)) (p. 15).
- No numerical test of the diagnostic on data (Sec. 8, p. 20).
- The acknowledgements say OpenAI's GPT-6.2 helped translate between the physics and mathematics
  vocabularies and survey the literature, and that the author takes full responsibility (p. 20).

## Related

- related [[carlsson2009topology]]: survey of persistent homology and its barcodes, the same
  information as the persistence diagrams this paper's flow acts on.
- related (our setting, untested): none; no concrete connection to our agents, GPU kernels or graphics.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
