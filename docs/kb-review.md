# Reviewing knowledge-base work

What a reviewer checks, by kind of work, and how a contradiction sweep is run. The formats are
in [knowledge-base.md](knowledge-base.md), the use of the KB in [kb-use.md](kb-use.md), and
experiment reviews in [experiments.md](experiments.md). `python3 kb.py check` passing is the
start of a review, not the review: it checks form, and these lists are about substance.

## Note checklist

For `kb/papers/<id>.md`, against the paper. Read the PDF yourself (Read with `pages`, at most
20 per call), or, for a PDF Read can't take, the page text and renders the reader left in
`<main>/papers/<id>/pages/` (`docs/intake.md`, "Reading"). Don't render pages yourself: a
reader who left none for such a PDF is a finding. A claim the paper doesn't make, or makes
more weakly, is a high finding; a claim missing a condition it needs (item 6) is a medium one.

1. **Each claim says what its page says.** Open every reference (pages are PDF pages counted
   from 1, not the printed numbers: "Claims") and check the claim's numbers, conditions and
   caveats against it. Recount every count and table the note quotes row by row against the
   table on the page (its image, not `pdftotext`), never from the paper's own prose summary
   of it: dense tables have been miscounted by readers and reviewers alike.
2. **The claim lines follow "Claims"**: the reference grammar, claim and assumption ids never
   renumbered or reused against `main`, withdrawn claims marked as it says. `kb.py check`
   catches the grammar; you catch a reference that parses but points to a page that doesn't hold
   the claim.
3. **The important claims are there**: at least every result the abstract and the conclusion
   state, each as a claim with an id.
4. **No inference inside a claim.** A claim holds what the paper asserts. The reader's own
   reasoning (a reconciliation of two numbers, a value worked out, a "presumably") goes in
   `## Implementation notes` as `source: assumption` or in `## Assumptions` marked
   `(reader's inference)`, even when it is labelled inside the claim.
5. **Implementation notes** give a source for every value the paper doesn't state
   ("Implementation notes"), and a guess is marked as one.
6. **Assumptions** follow "Assumptions": every condition another setting could break is
   listed (a method's core premise too, even when the paper phrases it as motivation), each
   with a reference or marked `(reader's inference)`. Every live claim's list names each
   condition it needs: a claim that needs a condition the list leaves out is a medium finding,
   whether the condition is missing from the section or only from that claim's list.
7. **The Method outline** ("Method outline") is filled from the paper: the sizes, objective,
   data volume and compute under their headings match the pages they come from, `- not stated`
   is used only where the paper is silent (search it before accepting one), and each entry of
   `### Design choices` names its ablation or claim id.
8. **Frontmatter matches the paper**: `title` as printed on the PDF, `authors` in order,
   `year`, `venue` and the id by "Paper ids", `url`, `arxiv`, `doi`. Run
   `shasum -a 256 <main>/papers/<id>/paper.pdf` (or `papers/<arxiv>/`, `docs/intake.md`,
   "Storing PDFs") and compare it with `pdf_sha256`. The venue
   carries its source in the reader's report (`docs/intake.md`, "Venue lookup"): check it,
   and when the report says the lookup was inconclusive, run the lookup again yourself.
9. **The TL;DR** keeps to "Note format" and says nothing the claims don't.
10. **Related.** The reader ran `kb.py related --note <id>`
    (`docs/kb-use.md`, "kb.py related") and added a `## Related` line for each hit that is a
    real relation, or said in its report why none was added. Each link resolves and its
    relation is right ("Links and Related").
11. **Status and sections**: `status` is `read`, or `verified` where "Frontmatter" ("Statuses") says so; every
    section is filled in, with `- none` where there is nothing to say.
12. `kb.py check` and `kb.py index --check` exit 0, and the note is under the length "Note
    format" gives.

The section names in quotes are in `docs/knowledge-base.md`.

## Plan checklist

For a plan with a `## Premises` section (`docs/kb-use.md`, "Premises"): an experiment plan, or
any plan that draws on the research.

1. Run `python3 kb.py premises <file>`. It must exit 0; read its warnings.
2. **Completeness.** Read the plan's hypothesis and method and list what they rely on. Every
   item is a premise, or is tested by the plan (an experiment plan's `claims`). A result used
   in the text but missing from the section is a finding.
3. **Each claim link says what the premise says.** Open the claim's line in its note. The
   premise may not be broader than the claim (other games, larger scale, a stronger verb), and
   the claim's numbers are quoted as the note has them.
4. **Each cited claim holds in the plan's setting.** For every assumption the lint prints under
   the claim: does the plan's setting meet it? One it breaks or can't show makes the premise a
   hypothesis: the plan says so, and either tests it or names the risk.
5. **Status and verdict.** A claim of a `skimmed` note is not enough for a premise that money
   or GPU time rests on: ask for a full reading first. A claim whose latest verdict is
   `contradicts` needs a sentence on why this case differs.
6. **Each `prior:` is a prior.** A fact about our setup, common knowledge, or a stated choice.
   If a paper could settle it, run `python3 kb.py related "<the premise>"`: a hit that settles
   it replaces the prior with a link; none is worth a line in the plan's open questions.
7. **Nothing contradicts a premise.** `python3 kb.py related` on each premise that carries the
   plan's weight, and a look at the `contradicts` lines under `## Related` of the notes it
   cites.

## Question-page checklist

For `kb/questions/<slug>.md` (`docs/knowledge-base.md`, "Questions").

1. `python3 kb.py check` shows no error or warning at the page, and the page was stamped
   after its last edit.
2. **Every statement about a result links its claim**, and says no more than the claim: open
   the claim line for each link in `## Short answer` and for a sample of `## Evidence`.
3. **The evidence is the evidence.** Rerun each query of the frontmatter with
   `python3 kb.py claims "<query>"`. A row the page left out is either off the question or
   missing: ask about the ones that look on it, above all those that cut against the short
   answer.
4. **Conflicts are real and complete.** Each one names both claims and says whether a
   difference of setting explains it. The notes' `contradicts` lines among the linked notes
   all appear.
5. **Combined statements carry a compatibility block**, and its gaps are honest: `unverified`
   is the default between two papers' assumptions, not "plainly compatible".
6. **Gaps** start with `paper:`, `experiment:` or `assume:` and are things the KB really
   lacks (search before accepting one); `- none` only when nothing is.
7. **"What it means for us"** follows from the claims above it, in two or three sentences, and
   holds nothing private: no paths, plan text, budgets or names.
8. **It reads on a phone**: no table wider than five columns, no line that needs sideways
   scrolling to make sense. Look at it in `python3 kb.py browse --out /tmp/kb.html`, which
   renders `##` and `###` headings, paragraphs, `- ` lists, `` `code` ``, `[[...]]` links,
   `**strong**` text and tables, and shows any other markdown as typed. For a screenshot at a
   phone's width, use headless Firefox (on the Mac it isn't on `PATH`:
   `/Applications/Firefox.app/Contents/MacOS/firefox`), run outside an agent's command
   sandbox (inside it, it hangs; macOS has no `timeout` to stop it). It captures only the top
   of the window and doesn't scroll to a `#q-<slug>` anchor, so screenshot a scratch
   copy of `kb.html` that shows only that page: one that opens the page's
   `<details id="q-<slug>">`, removes every other card of `<section id="start">` (keeping the
   section, whose styles the card's look depends on) and every other element of `<main>`.
   Then:
   ```
   firefox --headless --no-remote --profile "$(mktemp -d)" --window-size=390,6000 \
     --screenshot /tmp/page.png file:///tmp/kb-page.html
   ```

## Contradiction sweep

A sweep looks for pairs of claims from different papers that contradict each other and that
no note records yet. A tool proposes candidate pairs; a labeller judges each one against the
papers.

```
kb.py pairs [--since <YYYY-MM-DD>] [--limit n] [--max m] [--cap c]
```

prints candidate pairs. It judges nothing. A sweep takes 100 pairs, the `--max` default.

- For each live claim of each note whose `read` date is on or after `--since` (every note
  without the flag; a note whose `read` isn't a date is never on that side), it takes the
  claim's top `--limit` hits (default 1) among the claims of other notes, ranked as
  `kb.py related` ranks a claim id (`docs/kb-use.md`, "kb.py related").
- A pair is unordered and identified by its two full claim ids, sorted. It is printed once
  however often it is found, with its higher score.
- Left out: two claims of one note, and a pair whose notes are already joined by a
  `contradicts` line under either note's `## Related` (it is recorded, so it isn't asked
  again).
- Pairs that share a quantity come first, then the rest; within each, by score, highest
  first, ties by the two ids. Two claims share a quantity when their claim texts (not their
  assumptions, which a note's claims share) either
  - name the same benchmark and the same metric: a benchmark is a glossary entry
    (`kb/glossary.md`, as it applies to the claim's note) whose description, the meaning
    after its long form, opens with an article and `benchmark`, `dataset`, `suite` or
    `corpus` within its first five words, with no `of` before it (`a benchmark suite of
    Atari 2600 games`; not `the overlay of score`); a metric is an entry whose description
    opens so with `score`, `metric`, `measure`, `rate`, `error`, `accuracy`, `distance`,
    `precision` or `mean` (`a score of structural similarity`), or whose long form ends in
    one of them other than a bare `rate` (`Human-Normalised Score`, `Word Error Rate`; not
    `Learning rate`), or one of the words in `METRIC_WORDS`
    (`tools/kb/related.py`: `top-1`, `mAP`, `success rate`, ...), matched like glossary
    names (an all-lower-case word in any case, one with a capital exactly); or
  - both print two or more of the same decimal values (`84.3`, `0.603`) with three
    significant digits or more, so that two-digit settings such as `0.1`, `1.0` or `0.99`
    don't count: the same table cells, copied or measured again.

  A benchmark the glossary has no entry for doesn't count; giving it an entry does. An entry
  taken for the wrong kind is fixed by rewording its description.
- In that order, at most `--cap` pairs (default 3) are kept per pair of notes, so a few paper
  pairs with many similar claims don't fill the sweep; then the list is cut to `--max`
  (default 100). `--limit`, `--max` and `--cap` are 1 or more.
- Output: per pair, two lines in `kb.py related`'s line format and a blank line; then a last
  line `pairs: <shown> of <found> (<n> over the cap of <c> per paper pair; <q> shown share a
  quantity)`, which says what the cap and the cut hid. `<found>` counts the pairs before the
  cap.
- Exit 0, also for `pairs: 0 of 0 (...)`; exit 2 when `--since` isn't a date or `--limit`,
  `--max` or `--cap` is below 1. The same tree gives the same output, so a sweep records the
  commit it ran on.

**Labels.** Each pair gets one:

| Label | Meaning | What it needs |
|---|---|---|
| `contradicts` | Both claims can't be true in one setting: the same quantity, comparable conditions, results that disagree beyond what either paper reports as noise. | Both cited pages opened and read (the references' PDF pages), and a sentence naming the quantity and the two results. |
| `agrees` | They assert the same thing, or one restates the other's result. | The two claim lines. |
| `different setting` | They look opposed, but an assumption, benchmark, scale or metric differs and explains it. | The differing condition named, from the notes' assumptions or the pages. |
| `compatible` | Same subject (often the same benchmark and metric), different findings that can both be true without a condition to explain them: different methods or models measured, or one claim adds to the other. | The two claim lines and, in a few words, what each one reports. |
| `unrelated` | They share words, not a subject. | The two claim lines. |

A suspected contradiction whose pages can't be opened (no PDF at hand) is listed as
`unchecked`, with what was suspected; it is never labelled `contradicts`. A difference of
setting is the usual explanation: before `contradicts`, check each claim's assumptions against
the other's.

**Counting.** The sweep's yield is its `contradicts` per 100 pairs, what decides whether
sweeps go on. Its hit rate is the pairs on one subject per 100: `contradicts`, `unchecked`,
`agrees`, `different setting` and `compatible`; it measures the pairing, not the KB.
`compatible` counts toward the hit rate, never the yield; `unrelated` toward neither.

**Where a finding goes.** A `contradicts` label becomes one line under `## Related` of the
later paper's note (by `year`, then by id), in the notes' format (`docs/knowledge-base.md`,
"Links and Related"), naming both claim ids in its text:

```
- contradicts [[sample1999grid]]: C4 reports 0.6 of dart throwing's point count, against sample1999grid#C4's 0.9, both on the unit square (Table 1, p. 4)
```

One direction is enough: backlinks show the other, and `kb.py pairs` then leaves the pair of
notes out. The line is reviewed like any note change, against both pages. Question pages
that link either note warn through their stamp, and their writers move the conflict into
`## Conflicts`. The other labels change nothing in the KB; the sweep's own record (the commit,
the command, every pair with its label, and the counts) is kept by whoever ran it.
