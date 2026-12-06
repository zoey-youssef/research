---
name: kb-use
description: How to find, cite and check what the research knowledge base knows before relying on it - question pages, kb.py related and claims, claim ids, assumptions against our setting, and the Premises section of a plan. Load before answering a research question from the KB, planning research work or an experiment, or reviewing a plan's premises.
---

# Using the research knowledge base

Routing only: the rules are in the research repo's docs. Work from the
research repo root (your worktree, or the checkout your brief names) and read the docs there,
not from memory.

## When

- You need to know what the papers we have read say about something.
- You are writing or reviewing a plan that rests on research results.
- You are about to propose reading a paper: check whether the KB already covers it.

## Steps

1. Read docs/kb-use.md, "Search order". Don't read `kb/INDEX.md` whole.
2. A question page first: `ls kb/questions/`, then docs/kb-use.md, "Question pages first".
3. `python3 kb.py related "<words>"`, with two or three wordings, or
   `python3 kb.py related <id>#C<n>` from a claim you already have: docs/kb-use.md,
   "kb.py related".
4. `python3 kb.py show <id>` for a note's claims with line numbers; read the claim lines you
   will rely on, not only the hits: docs/kb-use.md, "Citing claims".
5. Check each claim's status, verdict and assumptions against the setting you are asking
   about: docs/kb-use.md, "Checking a claim against our setting".
6. In a plan, write what you take as given under `## Premises` and run
   `python3 kb.py premises <file>` (it takes any path, also outside the repo): docs/kb-use.md,
   "Premises".
7. Report what you found by claim id, and what the KB doesn't hold as "no claim found", with
   the queries you tried.

## Reviewing a plan

docs/kb-review.md, "Plan checklist".

## If a command says `not built yet`

It exits 2 on purpose: the behaviour is specified in the docs but not implemented. Use the
step before it in docs/kb-use.md, "Search order", and say so in your report.
