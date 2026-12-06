# KB process: the contracts

The interfaces that the knowledge-base commands, page types and docs agree on, each with the
decision taken and the alternative that wasn't. This page states no format (one exception:
contract 5, whose doc sections don't exist yet): each row points at the section that does. It
exists so the contracts can be read and reviewed in one place before the code behind them is
filled in; it is trimmed once that is done.

A section whose behaviour isn't built carries a line `Not built yet (<id>).`, and the code a
matching `TODO(<id>)`; the last column gives that id.

| # | Contract | Stated in | Decision | Alternative not taken | Filled in by |
|---|---|---|---|---|---|
| 1 | The claim record: what every ranking and table knows about a claim | `tools/kb/corpus.py` (`Record`); `docs/kb-use.md`, "What is ranked" | One record per live claim; withdrawn claims are not records; the assumptions of a claim whose note says `- not read yet` are `None`, never `[]` (unrecorded is not none) | Records for withdrawn claims with a flag: every consumer would have to remember to skip them | built |
| 2 | `kb.py related` | `docs/kb-use.md`, "kb.py related" | Keyword ranking over claims, their assumptions, tags and TL;DRs, standard library only; a query is words or one claim id, or `--note <id>` in its place (exactly one of the two, exit 2 otherwise); `--limit` defaults to 10, or 3 per claim under `--note`; one line per hit carrying status, verdict and assumption ids | Embeddings (a dependency, and not reproducible from the tree); searching notes instead of claims | K1: BM25, `--note`, `--area`, `--status` |
| 3 | `kb.py claims` | `docs/kb-use.md`, "kb.py claims" | A five-column markdown table that a question page accepts unchanged; it is not a compatibility table | One table serving both uses: the compatibility table's two columns are fixed and checked | K1: wrapping, grouping |
| 4 | Question pages | `docs/knowledge-base.md`, "Questions" | A hand-written page per research question with a fixed outline, built from claim links, stamped like a primer over the notes it links, and warning on new evidence through its stored queries | Generated pages (no judgement, no review); a new area with a primer (no tables, one page for several questions); warning only when linked notes change (a new contradicting paper would never warn) | K4: full validation and the warnings; K6: browse |
| 5 | The two-level index | below, "The two-level index" | `INDEX.md` holds one line per paper; TL;DRs, status and tags live on the area pages | Keeping the one large index; dropping `INDEX.md` | K5 |
| 6 | Premises | `docs/kb-use.md`, "Premises"; `docs/experiments.md`, "Premises" | A `## Premises` section, each premise resting on a claim link or a `prior:`, linted by `kb.py premises` on any file and required by `kb.py check` in new proposed plans | A rule in the docs only (nothing fails when it is skipped); re-checking every cited claim against its PDF (kept for claims that gate GPU time) | K3: link resolution, the check |
| 7 | The Method outline | `docs/knowledge-base.md`, "Method outline" | Five fixed `###` headings under `## Method`, each filled (`- none` or `- not stated` count), required by `read` date | A key-value schema for methods (papers don't fit one); backfilling old notes | built |
| 8 | Cut-over dates | `docs/knowledge-base.md`, "Method outline"; `docs/experiments.md`, "Premises" | A rule is in force from the day its check exists: a constant per rule (`METHOD_OUTLINE_FROM`, `PREMISES_FROM`), compared with a note's `read` date or a plan's id date; nothing older is rewritten | Enforcing on every file touched (a link fix would force a Method rewrite) | K3 sets `PREMISES_FROM` |
| 9 | The two skills | `skills/kb-use/SKILL.md`, `skills/kb-write/SKILL.md` | `kb-use` (finding, citing, checking, planning on the KB) and `kb-write` (notes, question pages, reviews); they hold routing only: when to load, the steps by command name, pointers to doc headings. They name the repository as the research repo root, never by an absolute path | Rules in the skills (a second copy that drifts from the docs) | built |
| 10 | Where each rule lives | `CLAUDE.md` | One home each: formats in `docs/knowledge-base.md`, use in `docs/kb-use.md`, review in `docs/kb-review.md`, intake in `docs/intake.md`, plans in `docs/experiments.md` | A single large document | built |
| 11 | Unbuilt behaviour fails loudly | `tools/kb/stub.py` | A flag or check that is parsed but not implemented prints `not built yet: <what> (TODO(<id>))` and exits 2; it never prints a partial result that looks complete and never exits 0. A check that can't stop `kb.py check` (a page type that is only partly validated) prints the same text as a warning on every such page | Stubs that return empty results; undocumented gaps | removed with each stub |
| 12 | `kb.py pairs` and the contradiction sweep | `docs/kb-review.md`, "Contradiction sweep" | The tool only proposes pairs (ranked, de-duplicated, recorded contradictions left out, the cut reported); a labeller judges; `contradicts` needs both pages opened; a finding is a `contradicts` line under `## Related` of the later paper's note | A judging tool in the repository; a new file format for contradictions | K1 |

## The two-level index

TODO(K5): build this, and write it into `docs/knowledge-base.md`, "INDEX.md" and "Area pages",
in the commit that changes `tools/kb/index.py`. Until then those two sections describe what
`kb.py index` writes today.

- `kb/INDEX.md` keeps its first line, its heading and one `### <name> (`<area>`)` heading per
  area, in the order of "Research areas". Under each: the line `Scope: <scope>`; the counts by
  status, `Notes: <n> (<k> skimmed, <k> read, <k> verified)`; the line
  `Area page: [areas/<area>.md](areas/<area>.md)`, followed as today by the primer link when
  there is one; one line `Questions: [<title>](questions/<id>.md), ...` listing the question
  pages whose `areas` name the area, sorted by id, or no such line; then one line per note
  whose primary `area` it is, sorted by id: `- <id> (<year>): <title>`, or `- none`.
- The `## Experiments` table stays as it is.
- Each area page gains, after its `Primer:` line, a `## Questions` section: one line per
  question page whose `areas` name the area, `- [<title>](../questions/<id>.md)`, or `- none`.
  Its paper lines keep the TL;DR and status and gain the tags, which leave the index:
  `- [<id>](../papers/<id>.md) (<year>, <status>; <tag>, <tag>): <title>. <TL;DR>`.

TODO(K6): `kb.py browse` shows each question page, collapsed, under each of its areas after
the primer, rendering its tables within a phone's width; the written-against block and HTML
comments are left out, as for a primer.
