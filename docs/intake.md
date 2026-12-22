# Paper intake

How papers get into the repo: who picks them, where the PDFs live, and how to read big ones.

## Choosing papers

The user picks the papers that are read:
- they supply arXiv ids, URLs or local PDFs; or
- they ask for a search, and pick from the candidates it lists.

The one exception (user, 2026-11-29): any agent on research work that needs information the
KB lacks gets it read rather than carrying on with a gap in its understanding. It nominates the
papers likely to fill the gap in its report, or asks mid-task when the answer could change its
work, and waits on the parts of its task that depend on the answer. The supervisor checks the KB
and queues a reader without asking the user for up to 3 nominations per task; a chain of pulls
(a pulled paper's reader nominating more, and so on) also totals at most 3 papers, counted from
the task's first pull. Only open-access copies
are fetched (arXiv, open proceedings, the authors' pages). Nominations past the cap, or with no
open-access copy, go to the user as a choice.

Otherwise agents never fetch or read papers nobody picked, and the nominating worker never
fetches papers itself. A reader lists papers its note can't be right without (the definition
or baseline it relies on) under "Papers to pull", which follow the rule above. Its general
"papers worth reading next" go to the user to choose from; it doesn't fetch them. Before reading a paper, check
`kb/INDEX.md`: a paper already in the KB is re-read only when asked, and a re-read keeps its
claim ids (`docs/knowledge-base.md`).

## Reader tasks

A reader task reads the papers its brief names into notes, on its own branch (`CLAUDE.md`,
"Branches"):
- **The brief** names what to focus on as claims or a topic in words, never as assumption ids:
  a note's assumption ids are assigned by its reader and don't exist before the note does. A
  note id in a brief is a suggestion ("Paper ids").
- **At setup**, list the notes on `main` with
  `git fetch origin && git ls-tree --name-only origin/main kb/papers/`: it shows taken ids and
  the notes a link may name ("Links and Related"). A brief's list of existing notes goes stale
  as sibling branches merge.
- **Before reporting**, `git fetch origin`, list the docs that changed on `main` since the
  branch forked (`git diff --stat HEAD...origin/main -- docs/`) and reread them, since a docs
  merge can overtake a brief. Then rebase onto `origin/main` (conflicts in generated files are
  resolved by regenerating, `CLAUDE.md`), bring the note in line with the docs, and rerun
  `kb.py index` and `kb.py check`.

The section names in quotes are in `docs/knowledge-base.md` unless a file is named.

## Storing PDFs

PDFs are **never committed**: their licenses vary and they are large. They live git-ignored in
the **main checkout**, not a worktree, because worktrees are removed after a merge:
```
<main>/papers/<id>/paper.pdf     the PDF that was read
<main>/papers/<id>/pages/pN.txt  per-page text (N counts PDF pages from 1)
<main>/papers/<id>/pages/pN.png  page renders, made on request
```
`<main>` is the main checkout, found from any worktree as the parent of
`git rev-parse --path-format=absolute --git-common-dir`; never hard-code a path. Wherever the
docs write `papers/<id>/…` (in `pdf_sha256`, in a review), they mean `<main>/papers/<id>/…`,
even when run from a worktree.

**Folder names.** `<id>` is the note id: a new intake uses `papers/<note id>/`. Some older
folders are named by the note's arXiv id instead (`papers/2402.13236/`, the note's `arxiv`
field, without version); they stay as they are. To find a note's PDF, look in
`papers/<note id>/`, then `papers/<arxiv>/`. No tool reads `papers/`: `kb.py` checks only
that `pdf_sha256` is well formed, and readers and reviewers open the files by hand, so both
names work and neither needs renaming.
Supplementary material goes next to it (`supp.pdf`, …). The note's `pdf_sha256` is the SHA-256
of `paper.pdf` (`shasum -a 256`), so a later reader or reviewer can tell it has the same file;
when re-fetching gives a different hash, the paper changed version, and the note says which
version it describes.

## Fetching

There is no fetch tool: a reader fetches by hand.
- Download (or copy) the PDF to `papers/<id>/paper.pdf` and record `pdf_sha256`.
- Look up arXiv metadata through the export.arxiv.org API, with the User-Agent
  `research-kb-reader/0.1` and at least 3 s between calls, as arXiv's API terms ask. Never put
  the user's name, email or other identity in a request's headers or URL.
- Scaffold the note with `kb.py new paper` and fill in the frontmatter from the paper's landing
  page (its `citation_title`, `citation_author` and `citation_date` meta tags are the quickest
  read). Prefer the arXiv or the authors' version when the publisher's is paywalled, and record
  which one was read in `url`.
- Fetch with `curl -L -A research-kb-reader/0.1` (a fetch tool that can't set the User-Agent is
  fine as long as nothing identifying is added), no identity, and 3 s between calls to arXiv.
- Query the export API over **https** (`https://export.arxiv.org/api/query?id_list=<id>`): plain
  http returned nothing. `-L` follows arXiv's redirects.
- Compare the API's title with the title printed on the PDF; versions get retitled. The note's
  `title` is the printed one, and a mismatch means the metadata may describe another version.
- **OpenReview** answers curl with 403 (a browser challenge). Take the paper from arXiv or the
  authors' page instead; if only OpenReview has it, that's a choice for the user.

## Venue lookup

The id's year and the note's `venue` depend on where the paper was published
(`docs/knowledge-base.md`, "Paper ids"), and arXiv often doesn't say: of two published papers
(COLM 2024, NeurIPS 2025) that readers wrote as `arXiv preprint`, neither had a journal
reference or a venue comment on arXiv, nor a venue line on the PDF read. So before choosing the
id, the reader tries these sources in this order, each with
`curl -L -A research-kb-reader/0.1` and 3 s between calls, and stops at the first that answers:

1. **arXiv's metadata**: `<arxiv:journal_ref>` and `<arxiv:comment>` in the export API's entry
   ("Fetching").
2. **The PDF**: the first page's header and footer and the running heads ("Published as a
   conference paper at …", a proceedings footer), on the version read and, when arXiv has a
   later one, on that.
3. **Crossref**, which indexes proceedings with DOIs (NeurIPS, PMLR, ACL, IEEE, ACM, journals):
   `https://api.crossref.org/works?query.bibliographic=<title words joined by +>&rows=5&select=title,container-title,type,published`.
   It answers only when an item's `title` is the paper's title, word for word; a near title is
   another paper. `container-title` names the proceedings (`Advances in Neural Information
   Processing Systems 38` is NeurIPS 2025) and `published` gives the year.
4. **The venue's own accepted-papers or proceedings page**, for a venue that the authors' page,
   the arXiv comment or the paper's template suggests: grep it for the title. These answered
   curl in 2026-12: `https://neurips.cc/virtual/<year>/papers.html`,
   `https://colmweb.org/<year>/AcceptedPapers.html`, `https://proceedings.mlr.press/` (ICML,
   CoRL, AISTATS), `https://openaccess.thecvf.com/` (CVPR, ICCV, WACV),
   `https://aclanthology.org/`.

A source answers when it names the venue where this paper (the title matching) was accepted
or published, and its year; "submitted to" or "under review at" is not an answer. Write down
only what a source said. **OpenReview's API** answers curl and settles venues:
`https://api.openreview.net/notes/search?term=<title words>&limit=5` returns notes with
`content.venue` (e.g. `ICLR 2023 poster`) and `content.venueid`; as for Crossref, the
`content.title` must be the paper's title, and a venue that reads "submitted to" or "under
review" is not an answer (learned on
papers-long-horizon, 2026-12). Not a source for an agent: **DBLP** answers curl with a bot
challenge or a 403 (a person can use it in a browser), and OpenReview's web pages do too. Semantic
Scholar's API rate-limits without a key and gave `arXiv.org` as the venue of the COLM paper.

The reader's report names the source of each venue (`venue: NeurIPS 2025 (Crossref)`). When
no source answers, the note says `arXiv preprint`, takes its year from the version read, and
the report says the lookup was **inconclusive**, listing the sources tried; the reviewer runs
the lookup again (`docs/kb-review.md`, "Note checklist"). A venue found after the note is on
`main` changes `venue`, never the id.

## Reading

- **Read tool first.** Read the PDF with the `pages` parameter, at most 20 pages per call, so
  figures, tables and equations are seen as printed. Read renders PDFs with poppler
  (`pdftoppm`), which is installed on the Mac with Homebrew (checked 2026-12-06; older notes
  saying it isn't are out of date). If `pdftoppm` is missing, run `brew install poppler`.
- **Page counts.** Trust the renderer's count (Read's, or `pdfinfo`'s): `file` reports wrong
  counts (it said 8 pages for a 34-page PDF), and `mdls`'s `kMDItemNumberOfPages` can be `(null)`.
  Front matter (title page, roman-numbered pages) shifts the printed page numbers from the PDF's:
  cite PDF pages, as `docs/knowledge-base.md` ("Claims") requires.
- **Big, scanned or broken PDFs.** When Read can't take the PDF (the 117 MB 3DGS PDF was too
  big), or a page has no text layer, or a page looks short (a broken xref can make Read drop a
  page column), use poppler directly: `pdftotext -f N -l N` for a page's text and
  `pdftoppm -r <dpi> -png` for renders. `pdftoppm` zero-pads the page number to the count's
  digits (`p-01.png` for a 10–99 page PDF, `p-001.png` for 100–999), so rename them to
  `pages/pN.png`. Keep the text under `pages/pN.txt`. Read the PNGs to see the page, and
  Grep the text to find where something is said. `pdftotext` scrambles table columns (and
  `-layout` garbles two-column tables) and renders check and cross marks as `3` and `7`: read
  tables from the PNGs. Check equations and numbers against the page image before writing
  them into a note. (`tools/pdf_pages.swift` was dropped: poppler covers it.)
- **Small labels in charts** that are drawn as graphics (no text layer) are unreadable at the
  normal render size: render the page at 4× and crop the region with
  `sips -c <height> <width> --cropOffset <y> <x> in.png --out crop.png` (macOS `sips` takes the
  offset Y first, then X). Crops are working files: keep them under `papers/<id>/pages/`, never
  commit them.
- Read appendices and the supplementary material the brief points to; the reader's report says
  what it didn't read.

### Web sources

Some sources are web pages, not papers (a launch post, a project page). Save the HTML and its
extracted text under `papers/<id>/` (for example `launch.html`, `launch.txt`), leave
`pdf_sha256` empty, and record in a comment at the top of the note which pages were read and
when they were fetched. Pages built with site generators often hide text from a plain text
dump:
- Framer sites keep collapsed content (FAQ answers, tabs) in the page's embedded JSON as text
  nodes; extract those too.
- Chart point labels are often only in SVG `<title>` elements or `aria-label` attributes.

How such a note numbers its sections for claim references is in `docs/knowledge-base.md`
("Claims").

**robots.txt first.** Read a site's `robots.txt` before any other request to it, scripts and APIs
included, and keep out of what it closes to our agents. Found closed to us (2026-12-21):
TASVideos, speedrun.com, fbneo.org, restartsyndrome.com and fightcadevids.com (whole sites), and
Zenodo's `/api` (all but `/api/records/*/files`; its record pages are open).

## Licensing

- Notes paraphrase. Quote only short passages where the exact wording matters, in double
  quotes with a page reference.
- Don't commit figures, tables or page images from papers, even cropped. Committed figures are
  produced by our own experiments (`docs/experiments.md`).
- Code from a paper's repository is used under its license; an experiment that vendors any
  records the URL, commit and license in its `plan.md` method.
