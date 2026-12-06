"""Question pages (docs/knowledge-base.md, "Questions"): `kb/questions/<slug>.md`, an answer to
one research question built from claim ids. What a page is written against (the notes it
links, the experiments it names and what its stored queries returned), its checks in
`kb.py check`, and `kb.py stamp`."""

import re

from . import corpus, rank, stamp as stamp_mod
from .model import AREA_SLUGS, QUESTION_KEYS, TOPIC_ID_RE, valid_date
from .related import CLAIM_QUERY_RE

# A stored query's line records the notes of its top QUERY_TOP claims (the default size of a
# `kb.py claims` table).
QUERY_TOP = 20
# A query is plain words: it sits between double quotes in the written-against block, which is
# an HTML comment.
QUERY_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9 _.'/+-]*[A-Za-z0-9])?$")
JOINED = "was linked or named"
LEFT = "is no longer linked or named"
NOT_BUILT = ("not built yet: section order, compatibility blocks, length, table width and the "
             "new-evidence warning are not checked (TODO(K4))")


def query_problem(query):
    """Why `query` can't be a stored query, or None."""
    if isinstance(query, str) and CLAIM_QUERY_RE.match(query):
        return "query %r is a claim id; a stored query is text" % query
    if not isinstance(query, str) or not QUERY_RE.match(query) or "--" in query:
        return ("query %r must be plain words: letters, digits, spaces and _ . ' / + -, "
                "starting and ending with a letter or digit, without `--`" % (query,))
    if not corpus.tokens(query):
        return "query %r holds only stopwords" % query
    return None


def covered(repo, page):
    """What the page is written against: ([notes], [experiment ids]), each sorted by id: the
    notes it links and the experiments its prose names in `code`."""
    notes = stamp_mod.linked_notes(repo, page)
    return [notes[k] for k in sorted(notes)], stamp_mod.named_experiments(repo, page)


def query_notes(query, records):
    """The ids of the notes holding the top QUERY_TOP claims for the text `query`, sorted."""
    top = rank.rank(corpus.tokens(query), records, QUERY_TOP)
    return sorted({r.note_id for _, r in top})


def query_lines(repo, page):
    """The block's query lines, one per query of the frontmatter, in its order:
    `query "<text>": <note id> <note id> ...`."""
    records = corpus.records(repo)
    return ['query "%s":%s' % (q, "".join(" " + i for i in query_notes(q, records)))
            for q in page.list_value("queries")]


def pending(repo, page):
    """[(line, message)]: what changed in the linked notes and named experiments since the
    page was stamped (stamp.pending)."""
    # TODO(K4): also the stored queries. A frontmatter query without a block line, or a block
    # line whose query left the frontmatter, is `query "<q>" added` / `removed`. For each
    # query, query_notes() now minus its line's ids minus the notes the page links is new
    # evidence: one warning per note, `new related note <id> for "<query>"`, at the query's
    # block line. A note that left a query's top QUERY_TOP never warns. Stamping clears both.
    notes, exps = covered(repo, page)
    return stamp_mod.pending(repo, page, notes, exps, JOINED, LEFT)


def id_problem(repo, slug):
    """Why `slug` can't be a question page's id, or None. The id is not an area slug (so
    `kb.py stamp <x>` is unambiguous) nor a note's or a topic's id (so `kb.py show <x>` is)."""
    if not TOPIC_ID_RE.match(slug):
        return "a question page's file name is lowercase kebab-case, not %r" % slug
    if slug in AREA_SLUGS:
        return "a question page's id can't be the area slug %r" % slug
    if slug in repo.notes or slug in repo.topics:
        return "a question page's id can't be %r: a note or topic has it" % slug
    return None


def _check_frontmatter(checker, page):
    p, fm = page.path, page.fm

    def line(key):
        return fm.lines.get(key, 1)

    if fm.get("id") != page.file_id:
        checker.error(p, line("id"), "id %r does not equal the file name %s" % (fm.get("id"), page.file_id))
    if not fm.get("title") or not isinstance(fm.get("title"), str):
        checker.error(p, line("title"), "title is empty")
    for key, what in (("areas", "area slugs"), ("queries", "the queries the page was built from")):
        value = fm.get(key)
        if value is None:
            continue  # check_keys reports the missing key
        if not isinstance(value, list) or not value:
            checker.error(p, line(key), "%s must be a non-empty inline list of %s" % (key, what))
        elif len(set(value)) != len(value):
            checker.error(p, line(key), "%s lists an entry twice" % key)
    for area in page.list_value("areas"):
        if area not in AREA_SLUGS:
            checker.error(p, line("areas"), "areas: %r is not one of the research areas (KB Research areas)" % area)
    for query in page.list_value("queries"):
        problem = query_problem(query)
        if problem:
            checker.error(p, line("queries"), "queries: %s (KB Questions)" % problem)
    if not valid_date(fm.get("updated")):
        checker.error(p, line("updated"), "updated is not a YYYY-MM-DD date")


def check(checker, page):
    """The question-page rules of `kb.py check`: errors for its name, frontmatter, links and
    block; warnings when a note it links or an experiment it names changed."""
    # TODO(K4): the sections of model.QUESTION_SECTIONS, all present and in order; each
    # `### Compatibility:` block (compat.check_compatibility takes the page as it takes a
    # topic); a warning above MAX_QUESTION_LINES = 200 lines of prose; a warning on a table
    # wider than five columns (the pages are read on a phone; `kb.py claims` prints five, a
    # compatibility table two or four); every `## Gaps` item starting with `paper:`,
    # `experiment:` or `assume:`; a warning on text after the block;
    # the staleness wording per page type; and the query warnings described in pending().
    # Then NOT_BUILT and its seam test go.
    p, fm = page.path, page.fm
    if fm.end:
        page.check_keys(QUESTION_KEYS)
    checker.issues.extend(page.issues)
    problem = id_problem(checker.repo, page.file_id)
    if problem:
        checker.error(p, 0, "%s (KB Questions)" % problem)
        return
    if fm.end:
        _check_frontmatter(checker, page)
    if page.title is None:
        checker.error(p, fm.end + 1 if fm.end else 1, "missing `# <title>` heading")
    checker._check_links(page)
    checker.warn(p, 0, NOT_BUILT)
    if page.basis is None:
        if page.basis_lines is None:
            checker.error(p, 0, "no written-against block; run kb.py stamp %s (KB Questions)" % page.file_id)
        return
    hint = "; update the page if it needs it, then run kb.py stamp %s (KB Questions)" % page.file_id
    for line, message in pending(checker.repo, page):
        checker.warn(p, line, "stale: %s%s" % (message, hint))


def stamp(repo, slug):
    """Records what kb/questions/<slug>.md is written against as it is now, replacing its
    block or appending one. Returns (path, [the pending changes it cleared]), or raises
    ValueError."""
    page = repo.questions.get(slug)
    if page is None:
        raise ValueError("no question page kb/questions/%s.md; kb.py new question %s writes one" % (slug, slug))
    queries = page.fm.get("queries")
    if not isinstance(queries, list) or not queries:
        raise ValueError("%s: queries must be a non-empty inline list" % page.path)
    for query in queries:
        problem = query_problem(query)
        if problem:
            raise ValueError("%s: %s" % (page.path, problem))
    cleared = [m for _, m in pending(repo, page)]
    notes, exps = covered(repo, page)
    stamp_mod.write(repo, page, stamp_mod.block_lines(repo, notes, exps, query_lines(repo, page)))
    return page.path, cleared
