# Using the knowledge base

How to find what the KB knows about a question, cite it, and check that it holds in our
setting, before a plan or an experiment rests on it. The formats (notes, claims, question
pages) are in [knowledge-base.md](knowledge-base.md); what a reviewer checks is in
[kb-review.md](kb-review.md); experiment plans are in [experiments.md](experiments.md).

Run the commands from the repository root: `python3 kb.py <command>`. `kb.py` reads the
checkout it sits in, so a file outside the repository can be checked against this KB by
calling this checkout's `kb.py` with the file's path.

## Search order

The order of the steps is in `docs/knowledge-base.md`, "Searching the KB": a question page
first, then `kb.py related`, then the area's primer and page, then `kb.py search` and
`kb.py show`, then the line ranges you need. Don't read `kb/INDEX.md` whole to find a claim:
it lists papers, not what they found. The sections below say how to use each step.

After the question pages, also `ls kb/topics/`: a topic page (`docs/knowledge-base.md`,
"Topics") that covers your question is read before `kb.py related`, and its claims are cited,
not the page.

## Question pages first

`kb/questions/<slug>.md` answers one research question from claim ids
(`docs/knowledge-base.md`, "Questions"). When one covers your question:
- read its `## Short answer`, then the rows of `## Evidence` you will rely on, then
  `## Conflicts` and `## Gaps`;
- run `python3 kb.py check` and look for warnings at the page: `stale: ...` means a note it
  rests on changed since it was written, and `new related note ...` means a paper read since
  then may bear on it. Trust the notes' claims over the page's sentences, and say in your
  report that the page needs a refresh. No warning means no linked note changed and no
  note added since the stamp entered a stored query's top 20; a paper the queries don't
  reach can still be missing, so for a decision that rests on the page, also run
  `kb.py related` with your own wording;
- cite the claims, not the page ("Citing claims").

When none covers it, use `kb.py related`, and consider whether the answer you assemble should
become a page ("Writing a question page").

## kb.py related

```
kb.py related <query> [--limit n] [--area a] [--status s]
kb.py related --note <id> [--limit n] [--area a] [--status s]
```

Ranks the live claims of every note against the query and prints the best, one per line.
Exactly one of a query and `--note` is given; neither, or both, exits 2.

```
<id>#C<n> (<note status>[, <latest verdict>]) [<assumption ids or "not read yet">]: <claim text>
```

for example `example2000jittered#C4 (read) [A2, A3]: Accepts 0.6 ± 0.05 times as many points as
dart throwing, over 10 runs` (the ids in this file's examples are those of the fictional
`kb/papers/_example.md`). `[]` means the claim rests on no
recorded condition; `[not read yet]` means its note was only skimmed and its conditions are
unrecorded, which is not the same.

- **The query.** One claim id `<id>#C<n>` searches with that claim's text and its assumptions'
  text, and leaves out the claim's own note: "what else says something like this?". Anything
  else is words.
- **`--limit`** is the number of hits, 10 by default, 1 or more.
- **`--note <id>`** takes the place of the query: it runs every live claim of that note as a
  query and prints, per claim, a line `<id>#C<n>:` and its top hits from other notes, indented
  by two spaces; `--limit` is then per claim and defaults to 3. A reader runs it on a finished note and adds `## Related` lines for
  the hits that are real relations. For Atari papers it over-returns game-score claims; a text
  query (`kb.py related "<words>"`) narrows it.
- **`--area <slug>`** keeps hits whose note has that `area` or `area2`; **`--status <s>`** keeps
  hits whose note has that status. Both apply with a query and with `--note`.
- **Exit codes.** 0 with hits, or with the one line `no related claims`. 2 with
  `unknown id: <id>` for a claim id that doesn't exist, `withdrawn claim: <id>` for one that is
  withdrawn, a bad flag value, or a call without exactly one of a query and `--note`. The same tree gives the same output.

### What is ranked

Each live claim is compared through its own text, the text of the assumptions it uses, and
its note's tags and TL;DR. Withdrawn claims are never hits. Words are lowercase runs of ASCII
letters and digits (a hyphen splits a word), without a short list of stopwords, and with a
plural's final `s` dropped; nothing else is stemmed. A claim sharing no word with the query
is not a hit, unless its note's title or TL;DR does for a text query (below); ties are broken by claim id.

The score is BM25 with the claim and its assumptions weighted above the note's tags and TL;DR.
A query that holds one of a note's tags whole (`dqn`, or `experience replay` for
`experience-replay`) lifts each of that note's claims once, but not past a claim that says the
tag's words: a rare tag doesn't bury the claims that say it.

A text query that describes a paper finds it through the paper's title and TL;DR: the query
is also ranked against each note's title and TL;DR, and that score goes to the note's best
claim alone. So a paraphrase of a paper's method ("learn Atari control straight from raw pixels
with a value network and replay buffer") finds the paper, as one row, even when its claims use
other words. A word that claims say counts here for at most a fraction of what a claim saying
it gets, so a short topic query ("random seeds") still lists the claims that state the topic
first, not the papers whose title names it. A claim-id query, `--note` and `kb.py pairs` rank a
claim against claims and leave this out. A text query is also expanded through the glossary
(`kb/glossary.md`), at a lower weight (W_GLOSS) than the words it says: a name adds its aliases
and what an abbreviation stands for (`DQN` adds "deep Q-network"), and the words an
abbreviation stands for, two or more, consecutive and in any case, add the abbreviation
(`deep Q-network` adds `DQN`; a one-word long form such as "Baseline" adds nothing, and a
meaning that starts with an article is a description, not a long form). A name with a capital matches only as written,
as the glossary's own rule says (`dqn` adds nothing; the `dqn` tag still matches). Entries
scoped to notes or areas are left out. A claim-id query and `--note` aren't expanded.

There are no other synonyms, so "domain confusion" doesn't find "style invariance", and a
paraphrase whose words are in neither the paper's claims nor its title and TL;DR can still
miss: try two or three wordings, and the words a paper would use, or `--note <id>` once you
know the paper. The weights and the queries they were tuned on are in
`tools/kb/ranking-tuning.md`.

## kb.py claims

```
kb.py claims <query> [--limit n]
```

The same ranking as `kb.py related`, with the same two query forms and the same errors,
printed as a markdown table to start a question page's `## Evidence` from:

```
| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[example2000jittered#C4]] | Accepts 0.6 ± 0.05 times as many points as dart throwing, over 10 runs | [[example2000jittered#A2]], [[example2000jittered#A3]] | read | - |
```

`Assumptions` is `none` for a claim that uses none and `not read yet` for a claim of a skimmed
note; `Verdict` is the claim's latest verdict from our experiments, or `-`. `--limit` is the
number of rows, 20 by default. With no hit it prints `no related claims` and exits 0.

The table pasted into a question page passes `kb.py check` as it is. Delete the rows that
don't bear on the question and regroup the rest; never edit a `Says` cell into something the
claim doesn't say. It is not a compatibility table: a `### Compatibility:` block needs its own
`| Claim | Assumptions |` table (`docs/knowledge-base.md`, "Combining claims").

A `|` inside a claim is written `\|` in its cell, a long claim stays on one row (a renderer
wraps it), and a note's claims are grouped together.

## Citing claims

- Cite a result by its full claim id, `<paper id>#C<n>`, as a link `[[id#Cn]]` wherever links
  are checked (notes, topics, primers, question pages, plans). A page or a paper is not a
  citation: the claim is.
- Before you rest on a claim, read its line in the note (`kb.py show <id>` prints the claims
  with their line numbers), not only the hit: the reference in parentheses says where in the
  paper it is, and the list before it which assumptions it uses.
- State the claim as its note does, with its numbers and conditions. If you need more than it
  says, that is a gap, not a citation.
- A withdrawn claim (`[withdrawn: ...]`) is never cited; its reason usually names the claim
  that replaces it.
- What the KB doesn't hold, say so: "no claim found for X (queries: ...)" is a result. Papers
  worth reading are proposed, not fetched (`docs/intake.md`).

## Checking a claim against our setting

A claim holds under its assumptions, in its paper's setting. Before using one:
1. **Status.** `skimmed`: only the TL;DR and main claims were read, and the conditions are
   unrecorded (`not read yet`), so the claim may not be treated as unconditional; ask for a
   full reading before a plan depends on it. `read`: the whole paper was read. `verified`: an
   experiment of ours supports at least one of the note's claims, not necessarily this one.
2. **Verdict.** The claim's own latest verdict, shown by `related` and `claims`: `supports`,
   `contradicts` or `inconclusive`, from our experiments. `contradicts` means we failed to
   reproduce it: don't build on it without saying why our case differs.
3. **Assumptions.** Read each assumption the claim lists (`## Assumptions` of its note) and say,
   for each, whether our setting meets it, breaks it, or can't tell. One that our setting
   breaks makes the claim a hypothesis for us, not a premise.
4. **Several claims at once.** A conclusion that combines claims from more than one paper rests
   on all their assumptions together: write the compatibility block
   (`docs/knowledge-base.md`, "Combining claims").

## Premises

A plan says what it takes as given in a `## Premises` section, so that a reviewer can check
each premise against the KB and nothing a plan rests on is left implicit. This applies to
experiment plans (`docs/experiments.md`, "Premises") and to any other plan that draws on the
research. One premise per line:

```
## Premises

- P1: A jittered grid samples in time linear in the number of cells [[example2000jittered#C1]]
- P2: Its points keep the minimum distance [[example2000jittered#C2]], [[sample1999grid#C2]]
- P3: Our domain is the unit square (prior: we generate it ourselves)
```

- A premise is `- P<n>: <statement>` followed by what it rests on: one or more claim links
  `[[id#C<n>]]`, or `(prior: <why>)`, or both. Ids are `P1`, `P2`, ... in order, with none
  missing. A long premise may wrap onto indented lines.
- **Only a claim link labels a premise.** A note link `[[id]]` or an assumption link
  `[[id#A<n>]]` may sit beside one but doesn't count alone, and a link inside `` `code` ``
  doesn't count.
- **`prior:`** is for what we hold without a claim: a fact about our own setup, common
  knowledge, or a belief we are choosing to act on. `<why>` says which, in a few words, and
  holds no parentheses. A prior that a paper could settle is also a gap worth naming.
- The section holds nothing but premises (and HTML comments). A plan that takes nothing as
  given doesn't exist: `- none` is rejected.

```
kb.py premises <file>
```

lints the section of any markdown file, in or outside the repository, against this KB. It
prints each premise, and under it each claim it cites in `kb.py related`'s line format,
indented by two spaces, followed by that claim's assumptions (`    A<n>: <text>`, or
`    not read yet`): the status, verdict and assumptions are what the plan's reviewer checks
against our setting. A premise resting on a prior prints `  prior: <why>`. Problems print as
`<file>[:<line>]: <message>` (no line for a missing section), and the last line is
`<n> premise(s), <e> error(s), <w> warning(s)`.

- Exit 2: the file is missing or unreadable.
- Exit 1 (errors): there is no `## Premises` section; the section is empty; a line isn't a
  premise; the section holds a code block; an id is out of order; a premise rests on nothing; a claim link doesn't resolve or
  names a withdrawn claim.
- Exit 0, with warnings: a cited claim belongs to a `skimmed` note; a cited claim's latest
  verdict is `contradicts`.

## Writing a question page

1. `python3 kb.py new question <slug>` writes `kb/questions/<slug>.md` from the template.
2. `python3 kb.py claims "<words>"` for each wording of the question; put each query you keep
   in the frontmatter's `queries`, and its useful rows under `## Evidence`.
3. Write the sections (`docs/knowledge-base.md`, "Questions"). Check each claim you keep as in
   "Checking a claim against our setting"; put disagreements under `## Conflicts` and what is
   missing under `## Gaps`.
4. `python3 kb.py stamp <slug>`, then `python3 kb.py check`.

The reviewer's list is `docs/kb-review.md`, "Question-page checklist".
