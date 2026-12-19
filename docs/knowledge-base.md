# Knowledge base

The knowledge base (KB) is markdown under `kb/`: one note per paper, optional topic syntheses,
hand-written area primers and question pages, and a generated index. The markdown is the source of truth; everything generated from it can be
rebuilt with `kb.py index`.

```
kb/INDEX.md            generated: one line per paper, plus the experiments table
kb/areas/<area>.md     generated: one page per research area, one line per note
kb/papers/<id>.md      one note per paper
kb/papers/_*.md        format examples (not papers; see "Examples" below)
kb/topics/<topic>.md   optional hand-written syntheses across papers
kb/primers/<area>.md   optional hand-written plain-language introduction to one area
kb/questions/<slug>.md optional hand-written answer to one research question, built from claim ids
kb/glossary.md         terms and abbreviations, shown on hover or tap by `kb.py browse`
```

## Paper ids

`<firstauthor><year><keyword>`, all lowercase ASCII, matching `^[a-z]+[0-9]{4}[a-z0-9]+$`:
- `firstauthor`: the first author's family name, with diacritics folded and spaces, hyphens and
  apostrophes dropped (`Müller-Brockmann` → `mullerbrockmann`). A group author listed first is
  the first author, whole (`SIMA Team` → `simateam2024instructable`), and stays first in
  `authors`;
- `year`: follows the note's own `venue` (frontmatter, below): when `venue` names a
  publication (a conference, journal or workshop), its year, even when the arXiv version was
  read; otherwise (`arXiv preprint`, a blog post) the year of the version read, for arXiv the
  date of that version in the abstract page's submission history, not the first version's. So
  look up the venue before choosing the id, in the order `docs/intake.md` "Venue lookup" gives;
  a paper published after the note was written keeps its id;
- `keyword`: the most distinctive word of the title, not necessarily the first
  (`kerbl2023gaussian`, `bridson2007poisson`).

If an id is taken, pick a different keyword. An id never changes once it's on `main`: other
notes, experiments and results refer to it. An id in a brief is a suggestion: the reader derives
the id from the version it reads, by these rules, and reports any difference.

## Note format

A note is `kb/papers/<id>.md`: frontmatter, a `# <title>` heading, then these sections, all
present and in this order. `templates/paper-note.md` is the starting point, and
`kb/papers/_example.md` shows a filled-in note.

| Section | Contents |
|---|---|
| `## TL;DR` | At most 3 non-empty source lines (wrap at about 100 columns): what the paper does and its main result. It feeds the note's area pages ("Area pages"). |
| `## Problem` | What problem it solves, and what was lacking before. |
| `## Method` | How it works, with references (`Eq. 5, Sec. 4, p. 4`), under the five headings of "Method outline" below. |
| `## Assumptions` | The conditions the claims rest on, stated or inferred, one per line, with stable ids (below). |
| `## Claims` | The paper's testable claims, one per line, with stable ids and the assumptions each uses (below). |
| `## Implementation notes` | What an implementation needs that the paper doesn't state, each with its source. |
| `## Limitations / open questions` | Limitations the paper admits, and the reader's open questions (marked as such). A paper's internal inconsistency (its numbers or claims disagree with each other) goes here; it becomes a claim only when our plan depends on the number. |
| `## Related` | Links to other notes, each with a relation. |
| `## Experiments` | Generated block: the experiments that test this paper's claims. |

A section with nothing to say holds `- none`. A `skimmed` note may hold `- not read yet` in
`Problem`, `Method`, `Assumptions`, `Implementation notes` and `Limitations / open questions`;
`TL;DR` and `Claims` are always filled in (never `- none` or `- not read yet`). When `Assumptions` holds `- not read yet`, the claims
carry no assumption lists: their conditions are unrecorded, not absent, so nothing may treat
those claims as unconditional. A later full reading fills the section in and adds the lists.

Keep notes under about 250 lines (`kb.py check` warns above that): the KB is searched, not read
end to end. Paraphrase; quote only short passages where the wording matters, in double quotes
with a reference. Don't copy figures (see `docs/intake.md`).

When a note uses an abbreviation that `kb/glossary.md` defines in another sense (`SA` is
Slot Attention in one note and Segment Anything in another), add a `[notes: <id>]` entry for it
there ("Glossary"); otherwise the page shows the wrong meaning.

### Frontmatter

Between `---` lines at the top of the file. Every key is present in every note, in this order:

| Key | Value |
|---|---|
| `id` | The paper id; equals the file name without `.md`. |
| `title` | The paper's title, as printed. |
| `authors` | Inline list, `Given Family` form: `[Robert Bridson]`. |
| `year` | Four digits. |
| `venue` | Short venue name and kind: `SIGGRAPH 2007 sketch`, `arXiv preprint`. |
| `url` | The canonical landing page (publisher, project page or arXiv abstract). |
| `arxiv` | arXiv id without version (`2308.04079`), or empty. |
| `doi` | DOI without `https://doi.org/`, or empty. |
| `pdf_sha256` | SHA-256 of the PDF that was read (`papers/<id>/paper.pdf`), lowercase hex; empty only if no PDF was read. |
| `tags` | Inline list of lowercase kebab-case tags: `[sampling, blue-noise]`. |
| `area` | The note's primary research area: one slug from "Research areas" below. |
| `area2` | An optional secondary area, another slug from that list, or empty. |
| `status` | `skimmed`, `read` or `verified` (below). |
| `read` | Date of the last reading, `YYYY-MM-DD`. |

Statuses:
- `skimmed`: TL;DR and the main claims only; the other sections may say `- not read yet`
  (`Assumptions` included, and then the claims carry no assumption lists).
- `read`: the whole paper was read; every section is filled in and every claim is referenced.
  This is what a reader task produces.
- `verified`: a `read` note at least one of whose claims (not withdrawn) has a `supports`
  latest verdict. Per claim, the latest verdict counts: among the `results.json` files with
  `exploratory: false` that are not under an `abandoned` plan, the one with the latest `date`
  (ties broken by run id) decides. So a later `contradicts` or `inconclusive` removes
  `verified` and the note goes back to `read`. All verdicts show in the note's `Experiments`
  block and in `INDEX.md`.

`verified` is derived, and `kb.py check` enforces it exactly: a note whose status is `read` or
`verified` must say `verified` if and only if such a latest verdict exists. So:
- the experimenter sets `verified` on the `read` notes that gain a qualifying latest verdict,
  in the commit that records the results;
- a re-read writes `verified` when a qualifying verdict exists (the reader checks the note's
  `Experiments` block) and `read` otherwise, so it never downgrades a verified note;
- a `skimmed` note stays `skimmed` whatever its verdicts; when it is later read in full, the
  reader sets `verified` or `read` by the same rule;
- when the last qualifying verdict goes away (a later non-supporting verdict, results removed or
  abandoned, or the claim withdrawn), the note goes back to `read`, and `kb.py check` fails until it does.

The frontmatter is a restricted YAML subset, so the stdlib-only tools can parse it without a
YAML library (and the same subset is used by experiment plans, `docs/experiments.md`):
- one `key: value` per line; keys are lowercase `[a-z0-9_]+`; no nesting, no multi-line values;
- the value is the rest of the line after the first `:`, trimmed; `key:` with nothing after it
  is an empty value;
- a value wrapped in double quotes has them removed (`\"` inside is a literal quote); quote a
  value that starts with `[` or `"` but isn't a list;
- a value starting with `[` and ending with `]` is a list; items are separated by commas and
  trimmed, and an item containing a comma is double-quoted; a `"` opens a quoted item only at
  the item's start, so elsewhere it is literal (`Linxi "Jim" Fan`); `[]` is the empty list;
- there are no comments: `#` is an ordinary character (`example2000jittered#C1`).

### Research areas

Every note has one primary `area`, the topic it is mainly about, and an optional `area2`, a
second area it contributes to; `INDEX.md` groups the papers by `area`. Pick from this list
only (`kb.py check` rejects any other value, an empty `area`, and an `area2` equal to `area`);
tags stay free-form for everything finer. When a paper fits two areas, `area` is the one a
reader looking for it would try first. Adding, renaming or splitting an area changes this
table and `AREAS` and `AREA_SCOPES` in `tools/kb/model.py` together (a test compares them),
and reassigns the notes it affects in the same commit.

| Area | Name | Scope |
|---|---|---|
| `object-centric` | Object-centric representation | Slots, unsupervised object discovery and tracking, object and entity states for RL. |
| `segmentation` | Segmentation and tracking | Image, video and motion segmentation, and promptable segmenters. |
| `representation-learning` | Visual representation learning | Self-supervised and pretrained image and video encoders and tokenizers, in general and for RL and control. |
| `world-models` | World models | Learned generative or predictive models of environments, from video with or without actions. |
| `model-based-rl` | Model-based RL and planning | Agents that learn or plan with a learned model: MuZero, Dreamer, TD-MPC and their kin. |
| `memory` | Memory and sequence models | Memory in agents and models, long context and its compression, sequence model architecture. |
| `offline-in-context-rl` | Offline and in-context RL | RL from fixed datasets, return-conditioned sequence models, in-context and meta RL. |
| `hierarchical-rl` | Hierarchical RL and skills | Options, manager-worker agents, subgoals, latent plans and skill abstractions. |
| `exploration` | Exploration and curricula | Exploration strategies, intrinsic motivation and task curricula. |
| `generalization` | Generalization and robustness | Zero-shot generalisation to new levels or variants, overfitting, robustness. |
| `cross-domain-transfer` | Cross-domain and cross-embodiment transfer | Transfer across state and action spaces, morphologies and domains, cross-domain imitation, domain adaptation. |
| `imitation-from-video` | Imitation from video and latent actions | Learning to act from action-free video: inverse dynamics, latent action models, video rewards. |
| `game-agents` | Generalist game agents | One agent across many games or tasks, trained at scale from play data. |
| `rl-algorithms` | RL algorithms and benchmarks | Core model-free algorithms and theory, benchmarks, evaluation protocols and statistics. |
| `distillation-compression` | Distillation and compression | Distilling policies and models, model compression (pruning, quantization), efficient architectures and on-device inference. |
| `training-tuning` | Training and tuning | Hyperparameter search and tuning practice, scaling recipes and transfer of settings, reproducibility of training. |
| `llm-agents` | LLM agents | Language-model agents that act through prompts, memory and code, without weight updates. |
| `audio-representation` | Audio representation and generation | Audio and speech self-supervision, codecs and tokenizers, audio language models and generation. |
| `audio-visual-agents` | Audio-visual agents | Agents and environments that use sound alongside vision: audio-visual navigation, game sound. |
| `graphics` | Graphics and neural rendering | Rendering, sampling, avatars and Gaussian splatting. |
| `maths-foundations` | Mathematical foundations | Foundational mathematics that work in the other areas rests on: probability and sampling (Monte Carlo and quasi-Monte Carlo), optimisation theory and optimal transport, information theory and signal recovery, linear algebra and random matrices, fast numerical algorithms, dynamical systems and filtering, topology, and learning theory. |

### Method outline

`## Method` holds five `###` headings, in this order, so that two papers' methods can be
compared heading by heading:

| Heading | Contents |
|---|---|
| `### Setup` | Inputs, outputs and data. |
| `### Architecture and sizes` | The model or algorithm, and its sizes (layers, widths, parameter counts, resolutions). |
| `### Objective` | What is optimised: the losses and their weights. |
| `### Training and compute` | Data volume, steps, batch size, hardware and wall-clock time. |
| `### Design choices` | Each choice the paper argues for, tied to its ablation or to a claim id (`C3`). |

- **Filled.** Each heading is present with at least one line under it that isn't blank and
  isn't a template placeholder (`<...>`). A heading with nothing to report holds `- none`
  (a sampling algorithm has no training), or `- not stated` when the paper omits something it
  should have said. `- none` stands alone under its heading.
- **Other headings.** Further `###` headings may sit among the five (the section numbering of
  a source without pages, "Claims"); the five keep their order and appear once each.
- **Which notes.** Notes whose `read` date is on or after 2026-12-06 (`METHOD_OUTLINE_FROM` in
  `tools/kb/method.py`); `kb.py check` rejects such a note without the outline. A `read` value
  that isn't a date (the template's placeholder) counts as after it, so a fresh note fails
  until it is filled. Older notes are not backfilled: a note gains the outline when it is
  re-read, since the re-read moves its `read` date. `skimmed` notes are exempt.

### Assumptions

The conditions the paper's claims hold under, one per line under `## Assumptions`, so that a
synthesis combining claims from several papers can check that their conditions are compatible
(see "Topics"):
```
- A1: <the condition> (<reference>)
- A2: <the condition> (reader's inference)
- A3: <the condition> (reader's inference, <reference>)
```
- **What counts.** Anything a claim needs that a different setting could break: the setting
  (discrete actions, full observability, deterministic dynamics), the data (a label distribution
  shared by source and target, the scale of the training data, a single embodiment), and the
  theory's conditions (DANN's bound is useful only when the ideal joint error β is low). Every
  such condition goes here and is listed on the claims that rely on it, even when the claim
  text repeats it (a claim saying "for a fixed dimension" still lists `A1: the dimension is
  fixed`): a synthesis sees only the lists. Write the condition so it can be checked against
  another paper's: say what holds, not why it matters. Details of one experiment (a learning
  rate, a seed count) belong in the claim or in `Implementation notes`, not here.
- **Stated or inferred.** A condition the paper states takes a reference, with the claim
  grammar below. One the paper doesn't state but its claims evidently rely on (every benchmark
  it uses has discrete actions; the theorem's proof needs a finite hypothesis class) is marked
  `(reader's inference)`, optionally followed by a comma and the reference that shows it
  (`(reader's inference, Sec. 5, p. 13)`). Mark an inference as one even when you are sure of
  it: only stated conditions are the paper's.
- **Ids** follow the claim rules: `A1`, `A2`, … in the order assigned, never renumbered, reused
  or deleted once on `main`; a re-read adds new ones after the last id; one that turns out wrong
  in the note is kept and marked `- A2 [withdrawn: <why>]: …`. Full ids are `<paper id>#A<n>`.
- **None.** When no claim rests on a condition another setting could break, the section holds
  `- none` and every claim's list is `[]`.
- **Not implementation notes.** An implementation note with `source: assumption` is the
  reader's guess at a value the paper leaves out; an entry here is a condition the paper's
  results depend on.

### Claims

One claim per line under `## Claims`:
```
- C1: <the claim, paraphrased with its numbers and conditions> [<assumption ids>] (<reference>)
```
The line ends with the assumption list and the reference group, optionally followed by a
single `.`. A long line may wrap at about 100 columns: an indented line that doesn't start with
`- ` continues the item above it, here and in every `- ` list of a note (Assumptions, Related).
- **The assumption list** is the bracketed group just before the reference group: the ids from
  `## Assumptions` that this claim relies on, comma-separated in id order (`[A1, A3]`), or `[]`
  when it rests on no condition another setting could break. Every claim that isn't withdrawn
  has one, so a missing list is an error rather than an unrecorded "none"; on a withdrawn claim
  it is optional, since withdrawn claims are neither tested nor combined. Each id must be
  defined in the note, and a claim that isn't withdrawn must not use a withdrawn assumption.
  Claims carry no lists when a skimmed note's section holds `- not read yet`.
- **Ids** are `C1`, `C2`, … in the order assigned. Once a note is on `main`, an id is never
  renumbered, reused or deleted; a re-read adds new claims after the last id. A claim that turns
  out wrong in the note (not in the paper) is kept and marked `- C4 [withdrawn: <why>]: …`;
  `<why>` must not contain `]`.
- **Full claim ids** are `<paper id>#C<n>` (`example2000jittered#C1`). Experiments and other
  notes use them; within a note, `C1` is enough.
- **The reference** is the last parenthesized group on the line (it contains no parentheses
  itself; the claim text before it may) and holds at least a page or a section. Its parts are
  separated by commas, from: `p. N`, `pp. N–M` (or `N-M`), `Sec. X`, `Eq. X`, `Fig. X`, `Table X`,
  `Alg. X`, `App. X`, `Prop. X`, `Thm. X`, `Lemma X`, `footnote X`, `Abstract`. A page, a `Sec.`
  or `Abstract` counts as the page or section. `kb.py check` rejects a claim without one. Page numbers `N` and `M` are
  digits. A label `X` is written as the paper prints it: arabic or Roman numerals and capital
  letters, joined by `.` or `-`, with an optional one-letter sub-label (`Sec. 3.2.1`,
  `Sec. VI-E`, `Sec. III-C7`, `Table III`, `Table 1c`, `Fig. 9a`, `Fig. 3A`, `App. A.2`). A
  caption is cited as its figure or table (`Fig. 6`).
- **Page numbers** are PDF pages counted from 1, the numbers the Read tool's `pages` parameter
  takes, not the page numbers printed on the paper; a reviewer must be able to open the page
  directly.
- A claim is something the paper asserts and an experiment could check: a bound, a measured
  result, a property of the method. Background and definitions go in `Method`.
- **A survey's claims are its own assertions.** A survey's claims are what the survey itself
  says, cited to its own pages. The results of the papers it surveys are not its claims: they
  go in those papers' notes, read from the papers.

Reference examples (`kb.py check` rejects the right-hand column):

| Write | Not |
|---|---|
| `(Sec. 3, p. 3)`: parts separated by commas | `(Sec. 3; p. 3)`: no `;` anywhere in the group |
| `(p. 16, p. 19)`: two pages that aren't adjacent | `(pp. 16, 19)` |
| `(Fig. 3a, Fig. 3b)`, `(Sec. 3, Sec. 4)`: one singular keyword per part | `(Figs. 3a-b)`, `(Fig. 3a-b)`, `(Secs. 3-4)` |
| `(Thm. 2, Sec. 3.3, p. 7)`, `(Lemma 1, p. 4)`, `(Prop. 1, p. 4)` | `(Theorem 2, p. 7)`, `(Thm. 2)`: `Thm.` is the keyword, and a page or section is needed |
| `(Fig. 6, p. 5)` for its caption | `(Fig. 6 caption, p. 5)` |
| `(p. 7)` for a section the paper doesn't number | `(Sec. Related Work)` |
| `(Table 15-18, p. 12)`, `(App. A.2, p. 9)` | `(Tables 15-18)`, `(App.)`, `(appendix)`: no plural keywords, no bare labels |
| `(Fig. 4, p. 3)`, `(Sec. 2, Eq. 5)` | `(Def. 2)`, `(Remark 3)`, `(Assumption 1)`: these keywords aren't accepted, so cite the page or section |

A range between numbered labels is one part (`Sec. 5.1.3-5.1.4`, `Eq. 16-18`); a range of
lowercase sub-labels isn't (`Fig. 3a-b`).

**Sources without pages** (web pages and other sources with no PDF): the reader numbers the source's
sections in reading order (`Sec. 1`, `Sec. 2`, …, sub-items such as FAQ entries cited by the
section and named in the text), writes that numbering under `## Method`, and cites `Sec. N`.

### Implementation notes

What an implementation needs that the paper leaves out or leaves vague, one per line, each with
its source:
```
- <value or decision> (source: <reference in this paper | [[other-id]] | authors' code <url>@<commit> | assumption>)
```
A value with `source: assumption` is the reader's guess and is labelled as one. `kb.py check`
rejects an item without `(source: `; an indented `- ` sub-item shares its parent's source, and a
parent with no source of its own passes only when each of its sub-items gives one.

### Links and Related

`[[id]]` links a paper note, `[[id#C2]]` one of its claims and `[[id#A1]]` one of its
assumptions. Links can appear in any hand-written section; every link must resolve to an
existing note (and claim or assumption), which
`kb.py check` enforces. `## Related` lists the notes this one is related to, one per line:
```
- <relation> [[id]]: <one line on how>
```
Relations, from this paper's point of view: `extends` (builds on and improves it), `uses` (uses
its method or results as a component), `contradicts` (reports results or claims that conflict
with it), `related` (anything else worth following). Reverse links aren't written by hand:
`kb.py show` lists backlinks.

**Notes written in parallel.** Notes from one batch are on separate branches, and a link must
resolve when its note is checked, so link only notes already on `main` (or on your branch).
Mention an unmerged sibling in plain text (`Kurin et al. 2021, kurin2021cage, not on main yet`);
under `## Related` that is a `- ` line with no `[[`, which `kb.py check` accepts as it is.
One direction is enough, since backlinks show the other: once both are merged, a follow-up
commit adds the link and its `Related` line to one of them.

### Generated blocks

`kb.py index` writes the content between these markers; never edit it by hand:
```
<!-- kb:begin experiments -->
...
<!-- kb:end experiments -->
```
The `## Experiments` section holds only this block. Its content is one line per experiment
whose `plan.md` lists a claim of this paper, sorted by experiment id:
- with a `results.json`:
  `- [<experiment>](../../experiments/<experiment>/results.md): C1 supports, C3 inconclusive`
- without one:
  `- [<experiment>](../../experiments/<experiment>/plan.md) (<plan status>): tests C1, C3`
- with no experiments: `- none`

Claims within a line are in id order, and the verdicts are the ones in `results.json`.

## INDEX.md

`kb/INDEX.md` is generated by `kb.py index` and committed, so a session can read it in one call.
It is the first level: one short line per paper, so the list stays scannable; the TL;DRs,
status and tags are on the area pages ("Area pages"). It contains, in order:
1. the line `<!-- Generated by kb.py index; do not edit. -->` and a `# Knowledge base index`
   heading;
2. `## Papers`: one `### <name> (`<area>`)` heading per research area, in the order of
   "Research areas". Under each, as separate paragraphs:
   - the line `Scope: <scope>` from the areas table;
   - the counts by status, `Notes: <n> (<k> skimmed, <k> read, <k> verified)`;
   - the line `Area page: [areas/<area>.md](areas/<area>.md)`, followed, when the area has a
     primer, by ` · primer: [primers/<area>.md](primers/<area>.md)` ("Primers");
   - when question pages name the area in their `areas`, one line
     `Questions: [<title>](questions/<id>.md), ...`, sorted by id ("Questions"); otherwise no
     such line;
   - one line per note whose primary `area` it is, sorted by id: `- <id> (<year>): <title>`, or
     `- none`. `area2` doesn't place a note a second time.

   Notes with a missing or unknown area (which `kb.py check` rejects) go under a last
   `### Unknown area` heading, as note lines only;
3. `## Experiments`: a table `| experiment | status | claims | verdicts |`, one row per
   experiment, sorted by id. `claims` lists full claim ids in id order; `verdicts` lists
   `<claim id> <verdict>` pairs from `results.json`, or is empty; `|` in a cell is escaped as
   `\|`.

`_*.md` examples are left out of both levels.

## Area pages

`kb/areas/<area>.md`, one per slug in "Research areas" (empty areas too), is generated by
`kb.py index` and committed: the second level, so a session working in one area reads its
notes in one call without the rest of the KB. Each holds, in order:
1. the line `<!-- Generated by kb.py index; do not edit. -->`, a `# <name> (`<area>`)` heading
   and the line `Scope: <scope>` from the areas table, then the line
   `Primer: [primers/<area>.md](../primers/<area>.md), the area in plain language; read it first.`
   or `Primer: none yet.` ("Primers");
2. `## Questions`: one line per question page whose `areas` name this one, sorted by id:
   `- [<title>](../questions/<id>.md)`, or `- none` ("Questions");
3. `## Papers`: one line per note whose `area` is this one, sorted by id:
   `- [<id>](../papers/<id>.md) (<year>, <status>; <tag>, <tag>): <title>. <TL;DR>` (without
   the `; <tags>` part when the note has none), the TL;DR lines joined with spaces (no `.` is
   added after a title ending in `.`, `?` or `!`), or `- none`;
4. `## Also in this area (`area2`)`: the same lines for the notes whose `area2` is this one;
5. `## Experiments`: one line per experiment whose plan lists a claim of a note above, sorted by
   id, naming only those claims (full ids, in id order): with a `results.json`,
   `- [<experiment>](../../experiments/<experiment>/results.md): <claim id> <verdict>, ...`
   (`no verdict` when it records none for a claim); without one,
   `- [<experiment>](../../experiments/<experiment>/plan.md) (<plan status>): tests <claim ids>`;
   or `- none`.

`kb.py index` removes any other `.md` file in `kb/areas/` (other files and directories are left
alone), and `kb.py index --check` reports it as
stale. `kb.py check` and `kb.py search` don't read the area pages: they repeat the notes.

**Conflicts.** Parallel reader or experiment branches all touch `INDEX.md` and the area pages,
and an experiment touches the `Experiments` blocks of the notes it tests. When a rebase
conflicts in generated content, take either side, run `kb.py index`, and `git add` the result.
CI runs `kb.py index --check`, so a stale merge fails.

## Primers

`kb/primers/<area>.md` is an optional hand-written introduction to one research area, for a
reader new to it: a person, or an agent orienting before it reads notes. It is not a survey and
adds no knowledge of its own: every statement about a paper's results links the claim it rests
on (`[[id#C2]]`), and the notes stay the source of truth.
- **Frontmatter:** `id` (the area slug, equal to the file name, which must be a slug from
  "Research areas"), `title`, `updated` (`YYYY-MM-DD`, the last hand edit). Then a `# <title>`
  heading.
- **Body:** plain language, in the sections `## Key ideas`, `## How the papers relate`,
  `## Open problems` and `## Where our experiments sit` (`templates/primer.md`). Use the markdown
  `kb.py browse` renders: `##` and `###` headings, paragraphs, `- ` lists, tables, `` `code` ``
  and `[[...]]` links (in table cells too); no figures, emphasis or other links (name an
  experiment by its id in `` `code` ``). A table's rows start and end with `|`, and
  it has at most five columns, as on a question page. `kb.py check` warns on a wider table (its
  widest row counts), `**`/`__` emphasis or a markdown link.
  Paraphrase; the repository is public. `kb/primers/object-centric.md` is the pilot.
- **Length:** at most 120 lines of prose (everything between the frontmatter and the
  written-against block, `MAX_PRIMER_LINES` in `tools/kb/primers.py`); `kb.py check` warns above
  that. A longer primer is a sign it repeats the notes.
- **Written-against block:** the file ends with a generated HTML comment, invisible when
  rendered (`kb.py check` warns on text after it, which browse drops), recording what the primer
  was written against: one line per note of the area (`area` or `area2`) and per other note the
  primer links, sorted by id, then one per experiment the prose names in `` `code` ``:
  ```
  <!-- kb:written-against
  locatello2020slot status=read tldr=1a2b3c4d related=... limitations=... experiments=... C1=... A1=...
  2026-11-28-object-encoder status=done plan=5e6f7a8b results=9c0d1e2f
  -->
  ```
  A note's values are its status and the first 8 hex digits of a SHA-256 over the
  whitespace-normalised text of its TL;DR, Related and Limitations sections, its generated
  `Experiments` block and each claim and assumption (a withdrawn one's value starts with `x`). An
  experiment's are its plan's status and the hashes of `plan.md` and `results.json` (`-` when
  missing). `kb.py stamp <area>` writes it, replacing the old block; never edit it by hand
  (one exception, below).
- **Not covered:** a note's Problem, Method and Implementation notes sections and its other
  frontmatter, and an experiment's other files, don't move the fingerprint, so a corrected
  Method doesn't warn: when a note's Method changes materially, reread the primer's sentences
  about that paper yourself.
- **Staleness:** `kb.py check` compares the block with the notes as they are and **warns** (it
  doesn't fail), one warning per changed note at its block line, naming what changed:
  `status read -> verified`, `TL;DR changed`, `Related changed`, `Limitations changed`,
  `experiments changed`, `new C5`, `C3 changed`, `C3 withdrawn`, `no longer has A2`,
  `plan.md changed`, `results.json changed`; and for notes that joined or left the area (or the
  primer's links) and experiments it started or stopped naming. Areas without a primer never
  warn. On a warning, reread the primer against the changed items, fix any sentence they make
  wrong (and `updated`), then run `kb.py stamp <area>`. Stamping accepts every pending change at
  once, including ones another branch made: it prints each as `cleared: <id>: <what changed>`
  before the path, so read the list, check each item you didn't cause, and put the list in the
  commit message.
- **A change that moves no sentence** (a cosmetic `results.json` or `plan.md` edit: a typo,
  formatting, a field the primer doesn't use) still warns. If `kb.py check` showed no warning
  for that experiment's line of the block before the edit, whoever made it updates only that
  line: run `kb.py stamp <area>`, then restore every other line it changed (`git diff` shows
  them), so the other pending changes stay pending for whoever rereads the primer. If the line
  already warned, the stamped line would also accept that earlier change: follow the
  staleness path above (reread, then stamp). This is the one hand edit of the block.
- **Conflicts:** a rebase conflict in the block is not like one in generated files: taking a
  side and stamping would silently accept the other side's changes. Take the older side (the
  one with more pending changes), then `kb.py check` lists what both sides changed; reread
  those items, then stamp. A reader or experimenter whose change makes a primer stale says so in
  its report rather than rewriting the primer, unless its brief covers that.

`kb.py browse` shows the primer, collapsed, in its "Start here" section, naming its area. `kb.py check` errors
on a bad file name or frontmatter, broken links and a missing or malformed
block. `kb.py search` and `kb.py show`'s backlinks include primers (a primer's id in search
output is its area slug).

## Questions

`kb/questions/<slug>.md` answers one research question from the claims in the notes: what the
evidence says, where the papers conflict, what is missing, and what it means for our work. It
is the first thing to read before planning on that question (`docs/kb-use.md`, "Question
pages first"). Like a primer it adds no knowledge of its own: every statement about a result
links the claim it rests on, and the notes stay the source of truth. A primer introduces one
area in plain language; a question page cuts across areas. The existing topic stays a topic.

- **Id:** the file name, lowercase kebab-case
  (`policy-distillation-per-game-student`). Never an area slug, so `kb.py stamp <x>` names one
  page, and never a note's or a topic's id, so `kb.py show <x>` does.
- **Frontmatter:** `id`, `title` (the question, in one line), `areas` (an inline list of one
  or more slugs from "Research areas": the areas whose readers should find the page),
  `queries` (an inline list of at least one text query: the `kb.py claims` or `kb.py related`
  queries the page was built from, kept so that the page can warn about new evidence, below),
  `updated` (`YYYY-MM-DD`, the last hand edit). Then a `# <title>` heading. A query is plain
  words: letters, digits, spaces and `_ . ' / + -`, starting and ending with a letter or
  digit, without `--`; a claim id is not a stored query.
- **Sections,** exactly these six `##` sections, each once, in this order, and no other `##`
  section; none is empty (`templates/question.md`):

  | Section | Contents |
  |---|---|
  | `## Question` | The question, and the setting it is asked for. |
  | `## Short answer` | A few lines, each resting on linked claims. |
  | `## Evidence` | The claims, grouped by what they support. Tables are allowed. |
  | `## Conflicts` | Claims that disagree, and whether a difference of setting explains it; `- none` when there are none. |
  | `## Gaps` | What the KB doesn't answer, one per line, each starting with `paper:`, `experiment:` or `assume:` as in a topic's gaps ("Combining claims"); `- none` when nothing is missing. |
  | `## What it means for us` | Two or three sentences on what the evidence above implies for our work. Public, like the rest of the repository: no private paths, plan text, budgets or names. |

- **Evidence tables** start from `kb.py claims <query>` (`docs/kb-use.md`, "kb.py claims"),
  whose table `| Claim | Says | Assumptions | Status | Verdict |` can be pasted as it is. Five
  columns is the limit for any table of a page: the pages are read on a phone, and
  `kb.py check` warns on a wider one. It is not a compatibility table.
- **Combining claims:** a statement that combines claims from more than one paper carries a
  `### Compatibility: <short name>` block, exactly as in a topic ("Combining claims"), with
  its own `| Claim | Assumptions |` table.
- **Length:** at most 200 lines between the frontmatter and the written-against block;
  `kb.py check` warns above that.
- **Written-against block:** the file ends with the generated comment of "Primers", written by
  `kb.py stamp <id>`. It covers the notes the page links (not whole areas) and the experiments
  its prose names in `` `code` ``, with the same values, and then one line per query of the
  frontmatter, in its order, listing the notes that held the query's top 20 claims when the
  page was stamped, sorted by id:
  ```
  <!-- kb:written-against
  example2000jittered status=read tldr=1a2b3c4d related=... limitations=... experiments=... C1=... A1=...
  query "grid run time linear": example2000jittered sample1999grid sample2001hashing
  -->
  ```
  A new page has no block (`kb.py new question` doesn't stamp it): stamp it once it is written.
- **Staleness:** as for a primer, `kb.py check` warns (it doesn't fail) when a note the page
  links or an experiment it names changed since the stamp, with the same phrases. It also
  warns about **new evidence**: `new related note <id> for "<query>"` when a stored query now
  returns, in its top 20 claims, a note that isn't on that query's line, that the page
  doesn't link and whose file was added after the page was last stamped; and `query "<q>"
  added` or `removed` when the frontmatter's queries and the block's lines differ. Added is
  the commit time of the first commit adding `kb/papers/<id>.md` on first-parent history (a
  rename counts as an add; an uncommitted note is new); stamped is the author time of the
  last non-merge commit that changed the written-against block (an uncommitted or changed
  block counts as now). So a change of ranking alone never warns, a rebased stamp keeps its
  time, a note read before the stamp but merged after it warns, and an amended stamp can warn
  too much, never too little. Outside a git repository every such note counts as new.
  On a warning, reread the page against the changed or new items, fix what they make wrong
  (and `updated`), then run `kb.py stamp <id>`, which records every pending change and new
  note as seen and prints each as `cleared: ...`. A rebase conflict in the block is resolved
  as for a primer ("Primers", "Conflicts").

`kb.py search` and `kb.py show` include question pages (search hits, backlinks, and `kb.py show
<id>` for a page's outline). `kb.py browse` shows each page once, collapsed, in its "Start
here" section after the primers (pages by id), naming its areas in `AREAS` order whether or not
they hold notes, at the anchor `#q-<id>`; with the primer's markdown plus `**strong**`
text. On both, `###` headings show a level below the `##` ones, and tables scroll sideways
within a phone's width, with a shadow on each side that has more to scroll to. The
written-against block and HTML comments are left out.
`INDEX.md` and the area pages list each page under its areas.

## Topics

`kb/topics/<topic>.md` is an optional synthesis across papers (`<topic>` lowercase kebab-case).
Frontmatter: `id` (the file name), `title`, `tags`, `updated` (`YYYY-MM-DD`). The body is free
markdown; its `[[id]]`, `[[id#C2]]` and `[[id#A1]]` links are checked like a note's, and any
statement about a paper's results cites the claim.

`kb.py browse` shows each topic page once, collapsed, in its "Start here" section, between the
primers and the question pages. It renders what a question page may hold ("Questions"),
numbered lists (`1. `) and lists nested in either kind (indented by two spaces or more). Other
markdown isn't rendered: its marks show in the text.

### Combining claims

A statement that combines claims from more than one paper ("A's encoder with B's adversarial
loss should transfer across games") rests on all their assumptions at once, and on the setting
it is about. Instead of a formal proof, the topic shows that these are compatible, under a
`### Compatibility: <short name>` heading next to the statement, in four parts:

1. **Assume**: the topic's own conditions, one per line with a local id, starting with the
   conditions of the target setting the statement is about; entries added later to close a gap
   (below) follow:
   ```
   Assume:
   - S1: the target games have continuous actions
   - S2: one policy is trained across all target games
   - S3: B's per-game result carries over to one policy shared across games
   ```
2. **Claims**: a table of the combined claims and the assumptions each uses, copied from the
   notes' assumption lists (`kb.py check` compares them). A claim whose list is `[]` shows
   `none`; a claim from a skimmed note whose `Assumptions` holds `- not read yet` shows
   `not read yet`:
   ```
   | Claim | Assumptions |
   |---|---|
   | [[a2020x#C2]] | [[a2020x#A1]], [[a2020x#A2]] |
   | [[b2021y#C5]] | [[b2021y#A1]], [[b2021y#A3]] |
   | [[c2019z#C1]] | none |
   | [[d2022w#C3]] | not read yet |
   ```
3. **Union**: one line listing every assumption in the table and every `Assume` entry, the set
   the combined statement holds under:
   `Union: S1, S2, S3, [[a2020x#A1]], [[a2020x#A2]], [[b2021y#A1]], [[b2021y#A3]]`.
4. **Gaps**: every pair in the union whose members come from different sources (two papers, or
   a paper and the `Assume` list) is considered; the pairs that conflict, or whose
   compatibility hasn't been established, get a row (pairs that are plainly compatible are left
   out). A `not read yet` claim is `unverified` against everything, in one row with the pair
   `<claim> / all`:
   ```
   | Pair | Status | Gap | What would close it |
   |---|---|---|---|
   | [[a2020x#A1]] / S1 | conflicts | A1 needs discrete actions; the target's are continuous | experiment: discretise the target's actions and rerun A's benchmark |
   | [[a2020x#A2]] / [[b2021y#A1]] | unverified | B's label distribution may differ between games | paper: a label-shift result for adversarial alignment |
   | [[b2021y#A3]] / S2 | unverified | B trains one policy per game | assume: S3 |
   | [[d2022w#C3]] / all | unverified | its conditions aren't recorded | paper: read [[d2022w]] in full |
   ```
   `Status` is `conflicts` or `unverified`. `What would close it` starts with `experiment:`
   (one that could be proposed, `docs/experiments.md`), `paper:` (what kind of result to look
   for, or a skimmed paper to read in full; who picks the papers is in `docs/intake.md`) or
   `assume:` and the id of a new `Assume` entry the topic adds (which then joins the union and
   the pairs). With no rows, write `Gaps: none`.

The combined statement is written as holding under the union. While a `conflicts` row is open
it is a conjecture and is labelled as one; an `unverified` row makes it conditional, and the
statement says so.

## Glossary

`kb/glossary.md` gives the meaning of the abbreviations and terms of art the notes use, in
plain language: `kb.py browse` marks them in the page's TL;DRs, claims, assumptions, Related
lines and experiment titles, and shows the meaning on hover, or on tap on a phone. Paper titles
aren't marked (a tap there opens the paper). The notes themselves stay unchanged. `kb.py
related` and `kb.py claims` expand a text query through the global entries' names and the
part of a meaning before its first `: ` when it is at most six words (docs/kb-use.md, "What is ranked").

Under `## Terms`, one entry per list item; a long one wraps onto lines indented by two spaces.
Other sections and prose are ignored, except `## Not terms` (below), and so are fenced code
blocks and `<!-- ... -->` comments, which may span lines (text after a `-->` on its line is
ignored too).

```
- BLEU: Bilingual Evaluation Understudy: a machine-translation score from word-sequence overlap with reference translations
- behaviour cloning | behavior cloning: learning a policy by copying an expert's actions
- SR: success rate: the share of episodes that reach the goal
- SR [notes: author2020paper, other2021paper]: successor representation: ...
- MPC [areas: model-based-rl]: model predictive control: ...
- cell [notes: example2000jittered]: -
```

- **Names**: the term, then any aliases, separated by ` | `. Each starts and ends with a letter
  or digit and holds no brackets, colons, `|` or backticks. A name like `C3`, `A1` or `S2` is
  rejected and such words are never marked, so algorithm names of that shape (`C51`, `S4`,
  `S5`) can't be glossed; the undefined-term warning doesn't report them either.
- **Case**: a name with a capital letter matches only as written (`SAC` doesn't mark "sac"); an
  all-lower-case name matches in any case (`slot attention` marks "Slot Attention"). Add an
  alias for another spelling.
- **Plurals**: every name also matches with a trailing `s` (`GPUs`, `world models`); an
  irregular plural needs an alias.
- **Meaning**: the tooltip text, plain text (no markup). For an abbreviation, the expansion,
  then `: ` and a short plain-language gloss; for a term, the gloss. Take it from the notes or
  the paper that defines the term, not from memory.
- **Scopes**: `[notes: <ids>]` or `[areas: <slugs>]` before the `: ` limits an entry to those
  notes, or to notes whose `area` or `area2` is one of those areas. For a note, global entries
  apply first, then entries for its `area2`, its `area` and the note itself, each replacing the
  entries before it that share a name with it (aliases and all). Use a scope when a note uses
  an abbreviation in another sense; the meaning `-` turns the names off in that scope.

Matching is on whole words (ASCII letters, digits and `_` bound a word; a hyphen or a letter
such as `Δ` doesn't, so `VAE` marks the VAE of "VQ-VAE" unless `VQ-VAE` has its own entry), the
longest name first, and never inside `code`, `[[links]]`, URLs, claim, assumption and source
ids (`C3`, `x#A1`, `S2`) or experiment ids. Within one block (a TL;DR, a claim with its withdrawal reason, an assumption, a
Related line) only the first occurrence of each entry is marked.

`## Not terms` lists `- <TOKEN>` or `- <TOKEN>: <reason>`: words in capitals that need no
entry (an ordinary word in capitals, a fragment of a longer name). `kb.py check` validates the
file: every line of `## Terms` and `## Not terms` has this form, scoped note ids and areas
exist, no name appears twice within one scope (ignoring case), and no `Not terms` token is also
a name. It warns, without failing, about each acronym-shaped token (two or more capitals, such
as `PPO` or `D4RL`, with an optional plural `s`; roman numerals and `TL;DR` excepted) found in
at least 3 notes whose glossary entries don't cover it and that `## Not terms` doesn't list:
add an entry when a note or the paper gives the meaning, or list it.

**Branches that add terms.** `.gitattributes` merges `kb/glossary.md` with git's `union`
driver, so a rebase, cherry-pick or merge of branches that edit it never stops on a conflict:
where both sides changed the same place, it keeps both sides' lines. `kb.py check` catches
only a name that ends up on two lines: a term both sides added, or an entry both sides edited
on its first line. It reports `name '<term>' is also on line <n>`; keep `main`'s line and
delete yours (merge your meaning into it if it adds something). Two cases pass the check
silently: both sides editing an entry's wrapped lines (both continuation lines are kept under
one name), and an entry one side deleted while the other edited it (the edited line is kept).
So after every replay, `git diff origin/main -- kb/glossary.md` is the check: read it and
leave each entry as one line set with one meaning.

## Examples

Files in `kb/papers/` whose names start with `_` are format examples, not papers.
`kb/papers/_example.md` describes a fictional paper: `kb.py check` validates it like a note,
except that its id needn't match the file name and its links needn't resolve; `kb.py index`,
`kb.py search` and `kb.py show`'s backlinks skip it. The tests use it as a known-good note.

## Tools

`tools/kb` (entry point `kb.py` at the repo root) is stdlib-only Python for 3.9 and later. Its
tests are `python3 -m unittest discover -s tools/kb/tests -t tools`; they use `_example.md` as the
known-good note and edit it into one bad fixture per rejection. Their git calls (the fixtures'
and the tools') run with every `GIT_*` variable removed (`git_free_env` in
`tools/kb/tests/helpers.py`), so they stay in their temp repos under `git rebase --exec` or a hook,
where `GIT_DIR` and friends may be set. Commands:
- `kb.py check [--base <ref>]`: validates the frontmatter (including the areas), the Method outline, ids, links, claim references and their stability
  (against the base), the assumptions (unique ids in order, stable against the base
  like claim ids; every claim that isn't withdrawn has a list, unless the section holds
  `- not read yet`; lists name only defined ids, and none withdrawn unless the claim is; a note
  without the section fails, "Note format"), topics'
  compatibility blocks (an `Assume:` list, each claim's assumptions match its note's list, the
  union line is the table's assumptions plus the `Assume` entries, gap rows name union members
  from different sources or `<claim> / all` and have a valid status and closing kind, every
  `not read yet` claim has its `/ all` row with status `unverified`, and a gaps table has rows,
  "Combining claims"; whether a pair left out is plainly compatible is the reviewer's call),
  implementation notes' sources, note length, the
  glossary (its format; acronyms frequent in the notes but missing from it are warnings,
  "Glossary"), primers and question pages ("Primers", "Questions"), the `verified` rule, experiment plans and results (including their input fingerprints and `eval`
  blocks, `docs/experiments.md`), and that generated content is current. It prints
  `path:line: message` per problem and a count, and exits 1 on any error (warnings, such as a
  long note, don't fail). The base defaults to `origin/main`; ids are compared at the merge
  base of `HEAD` and the base, so notes that reached the base after the branch forked don't
  count as deleted; `--base none` skips the stability check;
- `kb.py index [--check]`: regenerates `INDEX.md`, the area pages and the `Experiments` blocks,
  printing `wrote <path>` (or `removed <path>`) per change; `--check` writes nothing, prints
  `stale: <path>` per out-of-date file and exits 1 when any is stale;
- `kb.py new paper <id>`, `kb.py new experiment <slug>`, `kb.py new primer <area>`,
  `kb.py new question <slug>`: scaffold from
  `templates/` with the id filled in (an experiment's is today's date plus the slug, and it gets
  the runnable scaffold in `templates/experiment/` next to its plan: docs/experiments.md,
  "Starting an experiment"; a primer is stamped at once, a question page when it is written),
  refusing a bad id or an existing file;
- `kb.py stamp <area | question id>`: rewrites the written-against block of
  `kb/primers/<area>.md` or `kb/questions/<id>.md` from what it covers as it is now, printing
  `cleared: <id>: <what changed>` per pending change it accepts, then the path ("Primers",
  "Questions");
- `kb.py search <query> [--tag t] [--status s] [--limit n]`: prints `id §section L<line>: snippet`
  for lines of notes, topics, primers and question pages that hold every term (case-insensitive); the section is the
  nearest `##` or `###` heading, `frontmatter` or `title`; `--limit` defaults to 20, 0 for all;
- `kb.py show <id>`: frontmatter, heading outline with line numbers, claims and backlinks (from
  notes, topics, primers, question pages and experiment plans), without the body; `<id>` is a
  note, a topic or a question page;
- `kb.py related`, `kb.py claims`, `kb.py premises`: ranked claims for a query, the evidence
  table a question page starts from, and the lint of a plan's `## Premises`; their reference
  is `docs/kb-use.md`. `kb.py pairs`, the candidate pairs of a contradiction sweep, is in
  `docs/kb-review.md`, "Contradiction sweep";
- `kb.py browse --out <file>` or `--site <dir>` (one of the two): writes the KB for reading on a
  phone. `--out` writes one self-contained HTML page. `--site` writes the published site: the
  same page as `<dir>/index.html`, plus `experiments/<id>/index.html` for each experiment with a
  results page (docs/experiments.md, "Results pages"), linked from the top of the page's
  experiments section. Clips missing from the directory are named on stderr and on their page; a
  clip that isn't the listed file is an error. The page (inline CSS and script, nothing loaded
  from the network; the only URLs are the notes' `url` links) reads first: a "Start here" section
  with every primer (in `AREAS` order; its title heading, HTML comments and written-against block
  left out), every topic page ("Topics") and every question page ("Questions"), each once as a
  collapsed block, the primers and question pages naming their areas; then one pill per area that
  holds papers, linking to its group (`#area-<slug>`), with the count the area filter shows
  (papers with that `area` or `area2`) and, with the script, setting that filter; then all papers
  in one collapsed block ("All N papers"), which opens by tap. With the script it also opens
  itself on a search, a filter, a pill or a link or page load whose `#` target is inside it;
  without the script a pill or link into it may need the block opened first. Inside it: papers
  grouped by `area` with counts, filters by area (optionally matching `area2`), tag and status;
  the header keeps a search over id, title, TL;DR, tags and claim text. The browser doesn't
  restore the controls, and the page filters by what they show whenever it is shown (a return
  from history included). While a search or a filter is active, the header's count line names
  each one and has a "clear" button that resets them all. Each paper expands to its TL;DR, claims
  (with assumption ids and the experiments testing them), assumptions and Related links, which
  jump within the page (and open the blocks around their target); then the experiments with their
  verdicts. Glossary terms are marked with `<abbr title>`, so hovering shows their meaning
  without the script and screen readers read it; a tap or click shows it in a popover
  ("Glossary"), which Escape, a tap elsewhere, a filter change or closing the paper hides. Terms
  aren't tab stops, which would add thousands, so the popover isn't reachable from the keyboard.
  It follows the system's light or dark theme, and the same tree gives the same bytes. Write it
  outside the repo (`--out /tmp/kb.html`, `--site /tmp/site`) and never commit it, since it
  duplicates the notes. `.github/workflows/pages.yml` runs `kb.py media` and `kb.py browse
  --site` on every push to `main` and publishes the site to GitHub Pages at
  <https://zoey-youssef.github.io/research/>;
- `kb.py media --site <dir>`: downloads the results pages' clips from this repository's GitHub
  releases into the site directory, keeps the files that are already right, and exits 1 at the
  first that is missing or isn't the file its `page.json` lists (docs/experiments.md, "Results
  pages").

CI (`.github/workflows/kb.yml`) runs the tests, `kb.py check` and `kb.py index --check` on every
push and pull request with Python 3.9 and full history. A pull request's base is its target
branch; a push to `main` compares with the commit `main` was at before the push (and skips the
stability check when there is none; after a force-push to `main` that commit may be unreachable,
and the check then fails on the base until the next push); a push to another branch compares
with `origin/main`.

## Searching the KB

To find something without loading notes whole, in this order (how to use what each step
finds, and how to cite it, is `docs/kb-use.md`):
1. If a question page answers your question, read it first: `ls kb/questions/`, or
   `kb.py search <terms>`, whose hits include the pages ("Questions"). When `kb.py check`
   reports it stale, trust the notes' claims over its sentences. Then a topic page that
   covers it (`ls kb/topics/`, "Topics"); cite its claims, not the page.
2. `kb.py related <words>` (or `kb.py related <id>#C<n>` from a claim you already have) ranks
   the claims of every note against the query, whatever their area (`docs/kb-use.md`,
   "kb.py related"). The ranking is keyword (BM25) and weighs claims and assumptions above
   tags and the TL;DR, so a paraphrase can miss: try several wordings, in a claim's words.
3. If you know the area: read `kb/primers/<area>.md` if it exists (when `kb.py check` reports
   it stale, trust the notes' claims over its sentences), then `kb/areas/<area>.md`. Otherwise
   read `INDEX.md` to find the area, and then its primer and page.
4. `kb.py search <terms>`, then `kb.py show <id>` for a note's outline, claims and backlinks.
5. Read only the line ranges you need (Grep works as a fallback).
