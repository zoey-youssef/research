---
name: kb-write
description: How to write into the research knowledge base - paper notes (ids, the Method outline, assumptions, claims with references, Related lines), question pages built from claim ids, the checks to run, and the review checklists. Load before writing or changing a note or a question page, or reviewing one.
---

# Writing to the research knowledge base

Routing only: the formats and rules are in the research repo's docs. Work from the
research repo root (your worktree, or the checkout your brief names) and read the docs there,
not from memory: they change with the tools.

## A paper note

1. docs/intake.md first: where the PDF lives and how to read a big one.
2. `python3 kb.py new paper <id>`; the id rules are docs/knowledge-base.md, "Paper ids".
3. Fill every section: docs/knowledge-base.md, "Note format", "Method outline", "Assumptions",
   "Claims", "Implementation notes", "Links and Related". `kb/papers/_example.md` is a
   filled-in note.
4. Related lines: `python3 kb.py related <id>#C<n>` for the note's main claims, and add a line
   for each hit that is a real relation: docs/kb-use.md, "kb.py related".
5. `python3 kb.py index`, then `python3 kb.py check`: no errors, and no new warnings from your
   files. A warning at a primer or question page that your note made stale goes in your report.

## A question page

1. docs/knowledge-base.md, "Questions", for the format.
2. docs/kb-use.md, "Writing a question page", for the steps: `python3 kb.py new question <slug>`,
   `python3 kb.py claims "<words>"`, write, `python3 kb.py stamp <slug>`,
   `python3 kb.py check`.
3. Check every claim you keep: docs/kb-use.md, "Checking a claim against our setting".

## Reviewing

- A note: docs/kb-review.md, "Note checklist".
- A question page: docs/kb-review.md, "Question-page checklist".
- A contradiction sweep: docs/kb-review.md, "Contradiction sweep" (`python3 kb.py pairs`).

## If a command says `not built yet`

It exits 2 on purpose: the behaviour is specified in the docs but not implemented. Do the step
by hand as the doc section describes, and say so in your report.
