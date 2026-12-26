---
id: 2026-12-26-power-habit
title: <one line>
claims: [<paper id>#C<n>, <paper id>#C<n>]
assumptions: [<paper id>#A<n>, <paper id>#A<n>]
status: proposed
gpu: <yes | no>
budget_wall_min: <minutes, all runs>
budget_downloads_mb: <MB>
ci_smoke: <true | false>
uses_lib: [gthrun]
approved:
---

# <title>

## Hypothesis

<What we expect and why, in a few lines, citing the claims.>

## Premises

<!-- What the plan takes as given, one per line. Each premise links the claim it rests on, as a
claim link, or says why we hold it without one, as a prior in parentheses. Format:
docs/experiments.md, "Premises". -->

- P1: <a statement the plan takes as given, with its claim link or its prior>

## Success criteria

- <paper id>#C<n>: supports if <metric> <comparison>; contradicts if <metric> <comparison>; otherwise inconclusive.
- tolerance <metric>: <number, or number%>

## Method

<Inputs, parameters, seeds, repetitions, what is measured and how. How the setup meets each
listed assumption, or which one it breaks on purpose and why. The correctness checks in
src/checks/ (SymPy, gradient checks, Hypothesis, Z3; Lean only if asked for here). Domain-repo
code needed, if any. Anything vendored, with its URL, commit and license.>

## Budget

<How the wall-clock and download numbers were estimated, and why the GPU is or isn't needed.>
