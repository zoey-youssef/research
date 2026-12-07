"""Question pages (docs/knowledge-base.md, "Questions"): `kb/questions/<slug>.md`, an answer to
one research question built from claim ids. What a page is written against (the notes it
links, the experiments it names and what its stored queries returned), its checks in
`kb.py check`, and `kb.py stamp`."""

import re
import subprocess
import time

from . import compat, corpus, related, stamp as stamp_mod
from .model import AREA_SLUGS, QUESTION_KEYS, QUESTION_SECTIONS, TOPIC_ID_RE, join_items, valid_date
from .related import CLAIM_QUERY_RE
from .repo import rev_parse

# A stored query's line records the notes of its top QUERY_TOP claims (the default size of a
# `kb.py claims` table).
QUERY_TOP = 20
# A query is plain words: it sits between double quotes in the written-against block, which is
# an HTML comment.
QUERY_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9 _.'/+-]*[A-Za-z0-9])?$")
JOINED = "was linked or named"
LEFT = "is no longer linked or named"
# A page's prose (between its frontmatter and its block) over this many lines gets a warning.
MAX_QUESTION_LINES = 200
# A table wider than this gets a warning: the pages are read on a phone. `kb.py claims` prints
# five columns, a compatibility table two or four.
MAX_TABLE_COLUMNS = 5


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


def query_notes(repo, query, records):
    """The ids of the notes holding the top QUERY_TOP claims for the text `query` (read as
    `kb.py claims` reads it), sorted."""
    top = related.hits(repo, query, QUERY_TOP, records)
    return sorted({r.note_id for _, r in top})


def query_lines(repo, page):
    """The block's query lines, one per query of the frontmatter, in its order:
    `query "<text>": <note id> <note id> ...`."""
    records = corpus.records(repo)
    return ['query "%s":%s' % (q, "".join(" " + i for i in query_notes(repo, q, records)))
            for q in page.list_value("queries")]


def _git(repo, *args):
    """git's stdout in the repo's root, or None when it fails."""
    proc = subprocess.run(("git",) + args, cwd=repo.root, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, encoding="utf-8")
    return proc.stdout if proc.returncode == 0 else None


def _note_add_times(repo):
    """{note id: commit time of the first commit adding kb/papers/<id>.md}, following first
    parents so that a note merged from a side branch counts from its merge. Renames count as
    adds (--no-renames), so a note moved with `git mv` counts from its move whatever the
    user's diff.renames. One git call per run, cached on the repo."""
    cached = getattr(repo, "_question_add_times", None)
    if cached is not None:
        return cached
    out = _git(repo, "log", "--first-parent", "-m", "--no-renames", "--diff-filter=A",
               "--format=%x00%ct", "--name-only", "--", "kb/papers") or ""
    times = {}
    for entry in out.split("\0")[1:]:
        lines = entry.strip().split("\n")
        for path in lines[1:]:
            m = re.match(r"^kb/papers/([^/]+)\.md$", path.strip())
            if m:
                times[m.group(1)] = int(lines[0])  # newest first: the last seen is the first add
    repo._question_add_times = times
    return times


def _block(text):
    """The written-against block's lines in `text`, or None."""
    lines = [t.strip() for t in text.split("\n")]
    if "<!-- kb:written-against" not in lines:
        return None
    begin = lines.index("<!-- kb:written-against")
    end = lines.index("-->", begin) if "-->" in lines[begin:] else len(lines)
    return lines[begin:end + 1]


def _stamp_time(repo, page):
    """The author time of the last non-merge commit that changed the page's block; the current
    time when the page is not committed or its block differs from HEAD's. Author time, and
    every parent's history rather than first parents, so that a rebased stamp commit and a
    pull request's merge ref both keep the time the block was written."""
    path = page.path.replace("\\", "/")
    now = int(time.time()) + 1
    head = _git(repo, "show", "HEAD:" + path)
    if head is None or _block(head) != _block("\n".join(page.lines)):
        return now
    log = _git(repo, "log", "--no-merges", "--format=%H %at", "--", path) or ""
    for line in log.split("\n"):
        if not line.strip():
            continue
        sha, at = line.split()
        here = _git(repo, "show", "%s:%s" % (sha, path))
        before = _git(repo, "show", "%s^:%s" % (sha, path))
        if here is None or before is None or _block(here) != _block(before):
            return int(at)
    return now


def _new_since_stamp(repo, page):
    """A function telling whether a note id was added after the page was last stamped: its
    first adding commit is newer than the last commit that changed the page's block, or it
    isn't committed. An amended stamp commit keeps its old author date, so it can warn too
    much, never too little. Outside a git repository every note counts as new (no history to
    tell an old note entering a query's top from a new one)."""
    if rev_parse(repo.root, "HEAD") is None:
        return lambda note_id: True
    added = _note_add_times(repo)
    stamped = _stamp_time(repo, page)
    return lambda note_id: note_id not in added or added[note_id] > stamped


def query_pending(repo, page):
    """[(line, message)]: how the page's stored queries moved since it was stamped. A
    frontmatter query without a block line is `query "<q>" added` (at the block's first
    line), a block line whose query left the frontmatter is `removed` (at that line). For
    every other query, each note in its top QUERY_TOP claims now that is not on its line, not
    linked from the page and added after the page was stamped (_new_since_stamp) is `new
    related note <id> for "<q>"`, at its line. A change of ranking alone never warns: an old
    note entering the top, a note leaving it, a new order. A query that isn't a valid stored
    query is left to the frontmatter check."""
    if page.basis is None:
        return []
    queries = [q for q in page.list_value("queries") if query_problem(q) is None]
    linked = set(stamp_mod.linked_notes(repo, page))
    out = []
    records = is_new = None
    for q in queries:
        if q not in page.basis_queries:
            out.append((page.basis_lines[0], 'query "%s" added' % q))
            continue
        line, seen = page.basis_queries[q]
        if records is None:
            records, is_new = corpus.records(repo), _new_since_stamp(repo, page)
        for note_id in query_notes(repo, q, records):
            if note_id not in seen and note_id not in linked and is_new(note_id):
                out.append((line, 'new related note %s for "%s"' % (note_id, q)))
    for q, (line, _) in sorted(page.basis_queries.items(), key=lambda kv: kv[1][0]):
        if q not in queries:
            out.append((line, 'query "%s" removed' % q))
    return out


def pending(repo, page):
    """[(line, message)]: what changed since the page was stamped: the linked notes and named
    experiments (stamp.pending), then the stored queries (query_pending)."""
    notes, exps = covered(repo, page)
    return stamp_mod.pending(repo, page, notes, exps, JOINED, LEFT) + query_pending(repo, page)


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


def _check_sections(checker, page):
    """Errors: the sections of QUESTION_SECTIONS, each once, in order, none empty, and no
    other `## ` section; the `## Gaps` items (_check_gaps)."""
    p = page.path
    end = page.basis_lines[0] if page.basis_lines else len(page.lines) + 1
    seen = []
    for s in page.sections:
        if s.name not in QUESTION_SECTIONS:
            checker.error(p, s.line, "unknown section `## %s`; a question page has %s, in that order (KB Questions)"
                          % (s.name, ", ".join(QUESTION_SECTIONS)))
        elif s.name in seen:
            checker.error(p, s.line, "section `## %s` appears twice (KB Questions)" % s.name)
        else:
            seen.append(s.name)
    missing = [name for name in QUESTION_SECTIONS if name not in seen]
    if missing:
        checker.error(p, 0, "missing section(s) %s (KB Questions)" % ", ".join("`## %s`" % m for m in missing))
    order = [name for name in QUESTION_SECTIONS if name in seen]
    if seen != order:
        checker.error(p, 0, "sections out of order: %s; the order is %s (KB Questions)"
                      % (", ".join(seen), ", ".join(order)))
    for s in page.sections:
        if s.name not in QUESTION_SECTIONS:
            continue
        content = [(n, t) for n, t in s.content() if n < end]
        if not content:
            checker.error(p, s.line, "section `## %s` is empty%s (KB Questions)"
                          % (s.name, "; write `- none`" if s.name == "Conflicts" else ""))
        if s.name == "Gaps":
            _check_gaps(checker, page, content)


def _check_gaps(checker, page, content):
    """Errors: `## Gaps` is `- none` alone, or `- ` items each starting with a kind of
    compat.CLOSING_KINDS (paper:, experiment:, assume:), as in a topic's gaps."""
    items = join_items(content)
    if len(items) == 1 and items[0][1].strip() == "- none":
        return
    for n, text in items:
        if text[:1] in (" ", "\t"):
            continue  # a sub-item belongs to the gap above it
        if text.strip() == "- none":
            checker.error(page.path, n, "`- none` under `## Gaps` stands alone (KB Questions)")
        elif not any(text.startswith("- " + k + " ") for k in compat.CLOSING_KINDS):
            checker.error(page.path, n, "a gap is one `- ` item starting with paper:, experiment: or "
                          "assume:, or the section is `- none` (KB Questions)")


def _check_prose(checker, page):
    """Warnings: the length, tables wider than MAX_TABLE_COLUMNS, text after the block."""
    p = page.path
    if page.prose_lines() > MAX_QUESTION_LINES:
        checker.warn(p, 0, "question page has %d lines of prose; keep it within %d (KB Questions)"
                     % (page.prose_lines(), MAX_QUESTION_LINES))
    for header, line, _ in compat._tables(stamp_mod.prose(page)):
        if len(header) > MAX_TABLE_COLUMNS:
            checker.warn(p, line, "a table of %d columns; keep tables within %d, the pages are read "
                         "on a phone (KB Questions)" % (len(header), MAX_TABLE_COLUMNS))
    if page.basis_lines is not None:
        for i in range(page.basis_lines[1], len(page.lines)):
            if page.lines[i].strip():
                checker.warn(p, i + 1, "text after the written-against block is ignored; "
                             "the block ends the file (KB Questions)")
                break


def check(checker, page):
    """The question-page rules of `kb.py check`: errors for its name, frontmatter, sections,
    compatibility blocks, links and block; warnings for its length, wide tables and text
    after the block, and when it is stale: a note it links or an experiment it names changed,
    or a stored query moved (pending)."""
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
    _check_sections(checker, page)
    compat.check_compatibility(checker, page)
    _check_prose(checker, page)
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
