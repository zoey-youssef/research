# research

A knowledge base of research-paper notes (`kb/`), experiments that test their claims
(`experiments/`), and the stdlib-only Python tools that check and search them (`tools/`).

Read the docs for the area you touch:

- [docs/knowledge-base.md](docs/knowledge-base.md): before writing or changing a note, searching
  the KB, or changing `tools/kb`. Note format, ids, the Method outline, claims, links, generated
  blocks, `INDEX.md`, area pages, primers, question pages, and the search order.
- [docs/kb-use.md](docs/kb-use.md): before answering a research question from the KB, planning
  on it, or writing a question page. `kb.py related` and `kb.py claims`, citing claims, checking
  a claim's status and assumptions against our setting, and a plan's `## Premises`.
- [docs/kb-review.md](docs/kb-review.md): before reviewing a note, a plan's premises or a
  question page, or running a contradiction sweep (`kb.py pairs`).
- [docs/kb-contracts.md](docs/kb-contracts.md): before changing a KB command, the question-page
  format or the index. The interfaces between them, each with its decision.
- [docs/intake.md](docs/intake.md): before fetching or reading a paper. Who picks papers, where
  PDFs live, reading big PDFs, licensing.
- [docs/recent-work-scan.md](docs/recent-work-scan.md): before checking for new papers the KB
  doesn't cover. The saved searches and arXiv queries, and the scan log.
- [docs/experiments.md](docs/experiments.md): before proposing, running or reviewing an
  experiment. Layout, `plan.md`, `results.json` (and its `eval` block), comparisons with
  published numbers, results pages (the site's pages with clips), reproducibility, running on
  TheaterPC (Windows, CUDA), budgets, the GPU slot.
- [docs/pc-launcher.md](docs/pc-launcher.md): before starting a long run on TheaterPC, or
  changing `tools/pc`. The scheduled-task launcher that keeps runs alive through ssh drops and
  reboots: queueing a job, resumable jobs, status and logs, the user's one-time setup.
- [docs/training-data.md](docs/training-data.md): before copying training logs from TheaterPC, asking a
  question across runs (DuckDB), drawing learning curves, or changing `lib/traindata`.
- [docs/pods.md](docs/pods.md): before renting a GPU machine (today at Runpod), or changing `tools/pods`.
  The job list, the spending cap, how results come back and pods are deleted, what a provider must
  guarantee and how to add one, keys, and what only the real service can show. Nothing is rented
  before the user approves the plan and its cap.
- [docs/data-sources.md](docs/data-sources.md): before downloading or using third-party data
  (replays, videos, datasets). Each source's licence and terms, and its verdict.
- [surveys/shmups-wiki/README.md](surveys/shmups-wiki/README.md): before using the survey of shmup
  mechanics from Shmups Wiki (table, summary, schema; CC BY-SA 4.0 data) or changing
  `tools/shmupswiki`.
- [docs/style-pairs.md](docs/style-pairs.md): before choosing games for the input-arms
  experiment or any look-invariance work. Candidate pairs of the same game in different looks
  (ports, regional versions), whether the gameplay is identical, and each side's harness config.
- [lib/gthbaselines/README.md](lib/gthbaselines/README.md): before changing the baseline
  policies for the harness's evaluation runner (GPL adapters such as JOWA), their pinned venv or
  `check.sh`, the check every commit touching them runs.
- [lib/gthrl/README.md](lib/gthrl/README.md): before writing or changing RL training on the
  harness's games (PPO, encoders, the LSTM core, distillation, per-game heads), exporting or
  training on a person's recordings ("Demonstrations"), bringing a new game into the training code
  ("Psikyo's games"), its `check.sh` or the Pong check.
- [lib/gthrun/README.md](lib/gthrun/README.md): before writing an experiment's run machinery
  (shards, memory caps, resumable loaders, measuring settings, profiling, the results writer)
  or changing `lib/gthrun`, its pinned venv or `check.sh`.

Templates for new notes, plans, question pages and results are in `templates/`;
`kb/papers/_example.md` is a filled-in note.

Each rule has one home: formats in `docs/knowledge-base.md`, use in `docs/kb-use.md`, review in
`docs/kb-review.md`, intake in `docs/intake.md`, plans in `docs/experiments.md`. The skills in
`skills/` (`kb-use`, `kb-write`) hold routing only: when to load, the steps by command name,
and pointers to those docs.

Rules that apply everywhere:

- Never commit PDFs, page renders or figures from papers; PDFs live in the main checkout's
  git-ignored `papers/<id>/`.
- `kb/INDEX.md`, the area pages `kb/areas/*.md` and the notes' `Experiments` blocks are
  generated: run `kb.py index`, never edit them by hand, and resolve rebase conflicts in them by
  regenerating.
- Claim and assumption ids (`<paper id>#C<n>`, `#A<n>`) are never renumbered, reused or deleted
  once on `main`.
- Branches: `paper-<id>` (or `papers-<topic>`) for notes, `exp-<slug>` for experiments.
- Tools target Python 3.9 (the system `python3`) with the standard library only; experiments,
  `lib/gthbaselines`, `lib/gthrun` and `lib/traindata` pin their own dependencies.

Check and index with `python3 kb.py check` and `python3 kb.py index` (docs/knowledge-base.md,
"Tools"); CI runs both.
