"""`kb.py related` and `kb.py pairs`: the claims related to a query, and the contradiction
sweep's candidate pairs (docs/kb-use.md, "kb.py related"; docs/kb-review.md, "Contradiction
sweep")."""

import re

from . import corpus, rank
from .model import AREA_SLUGS, STATUSES, full_id_key, join_items, valid_date

DEFAULT_LIMIT = 10
NOTE_LIMIT = 3  # per claim, under --note
PAIRS_LIMIT = 1  # hits per claim, under pairs
PAIRS_MAX = 300
NO_HITS = "no related claims"
CLAIM_QUERY_RE = re.compile(r"^([a-z0-9_]+)#C([0-9]+)$")
# A `## Related` line's relation and target (docs/knowledge-base.md, "Links and Related").
_RELATED_LINE_RE = re.compile(r"^- ([a-z]+) \[\[([^\[\]#]+)\]\]: ")


class QueryError(Exception):
    """A query or flag value `related`, `claims` or `pairs` can't search with: printed as
    `kb.py <command>: <message>`, exit 2."""


def resolve_query(repo, records, query):
    """(query tokens, the note id to leave out or None). A query of the form `<id>#C<n>` uses
    that claim's text and assumptions and leaves out its own note; anything else is text.
    Raises QueryError for a claim id that doesn't exist or is withdrawn (looked up in the note
    model: withdrawn claims are not corpus records)."""
    m = CLAIM_QUERY_RE.match(query.strip())
    if not m:
        return corpus.tokens(query), None
    note = repo.note(m.group(1))
    claim = note.claims.get(int(m.group(2))) if note is not None else None
    if claim is None:
        raise QueryError("unknown id: %s" % query.strip())
    if claim.withdrawn:
        raise QueryError("withdrawn claim: %s" % query.strip())
    record = next(r for r in records if r.id == query.strip())
    return corpus.tokens(record.own_text()), note.id


def hits(repo, query, limit, records=None, keep=None, index=None):
    """[(score, record)]: the top `limit` claims for `query`, as resolve_query reads it, among
    those `keep` accepts (all when None)."""
    if index is None:
        index = rank.Index(corpus.records(repo) if records is None else records)
    query_tokens, leave_out = resolve_query(repo, index.records, query)
    return index.search(query_tokens, limit, leave_out, keep)


def format_hit(record):
    """`<id>#C<n> (<note status>[, <latest verdict>]) [<assumption ids or "not read yet">]:
    <claim text>`."""
    state = record.status + (", " + record.verdict if record.verdict else "")
    ids = record.assumption_ids
    listed = "not read yet" if ids is None else ", ".join(ids)
    return "%s (%s) [%s]: %s" % (record.id, state, listed, record.text)


def hit_filter(area=None, status=None):
    """The `keep` predicate of --area and --status, or None when neither is given. Raises
    QueryError for a value that isn't an area slug or a status."""
    if area is not None and area not in AREA_SLUGS:
        raise QueryError("--area %r is not an area slug (%s)" % (area, ", ".join(AREA_SLUGS)))
    if status is not None and status not in STATUSES:
        raise QueryError("--status %r is not one of %s" % (status, ", ".join(STATUSES)))
    if area is None and status is None:
        return None
    return lambda r: ((area is None or area in (r.area, r.area2))
                      and (status is None or r.status == status))


def related(repo, query=None, limit=None, area=None, status=None, note=None):
    """The lines `kb.py related` prints. Exactly one of `query` (words or a claim id) and
    `note` is given (the command line checks it). `limit` None is the default: DEFAULT_LIMIT
    hits for a query, NOTE_LIMIT per claim for a note. Raises QueryError (exit 2)."""
    keep = hit_filter(area, status)
    if note is None:
        found = hits(repo, query, DEFAULT_LIMIT if limit is None else limit, keep=keep)
        return [format_hit(r) for _, r in found] or [NO_HITS]
    if repo.note(note) is None:
        raise QueryError("unknown id: %s" % note)
    index = rank.Index(corpus.records(repo))
    own = [r for r in index.records if r.note_id == note]
    lines = []
    for r in own:
        found = index.search(corpus.tokens(r.own_text()), NOTE_LIMIT if limit is None else limit,
                             note, keep)
        lines.append("%s:" % r.id)
        lines.extend("  " + format_hit(h) for _, h in found)
        if not found:
            lines.append("  " + NO_HITS)
    return lines or [NO_HITS]


def contradicted(repo):
    """The pairs of note ids joined by a `contradicts` line under either note's `## Related`,
    as frozensets."""
    joined = set()
    for note in repo.papers():
        section = note.section("Related")
        if section is None:
            continue
        for _, text in join_items(section.content()):
            m = _RELATED_LINE_RE.match(text)
            if m and m.group(1) == "contradicts" and m.group(2) != note.id:
                joined.add(frozenset((note.id, m.group(2))))
    return joined


def pairs(repo, since=None, limit=PAIRS_LIMIT, max_pairs=PAIRS_MAX):
    """The lines `kb.py pairs` prints (docs/kb-review.md, "Contradiction sweep"): candidate
    pairs, judged by nothing but the ranking. Raises QueryError (exit 2) when `since` isn't a
    date."""
    if since is not None and not valid_date(since):
        raise QueryError("--since %r is not a YYYY-MM-DD date" % since)
    sides = {n.id for n in repo.papers()
             if since is None or (valid_date(n.fm.get("read")) and n.fm.get("read") >= since)}
    index = rank.Index(corpus.records(repo))
    by_id = {r.id: r for r in index.records}
    recorded = contradicted(repo)
    best = {}  # (id, id) sorted -> the higher of its scores
    for r in index.records:
        if r.note_id not in sides:
            continue
        for score, h in index.search(corpus.tokens(r.own_text()), limit, r.note_id):
            if frozenset((r.note_id, h.note_id)) in recorded:
                continue
            key = tuple(sorted((r.id, h.id), key=full_id_key))
            if score > best.get(key, 0.0):
                best[key] = score
    ordered = sorted(best.items(), key=lambda kv: (-kv[1], full_id_key(kv[0][0]), full_id_key(kv[0][1])))
    lines = []
    for (a, b), _ in ordered[:max_pairs]:
        lines.extend([format_hit(by_id[a]), format_hit(by_id[b]), ""])
    lines.append("pairs: %d of %d" % (min(max_pairs, len(ordered)), len(ordered)))
    return lines
