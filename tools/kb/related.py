"""`kb.py related` and `kb.py pairs`: the claims related to a query, and the contradiction
sweep's candidate pairs (docs/kb-use.md, "kb.py related"; docs/kb-review.md, "Contradiction
sweep")."""

import re

from . import corpus, rank
from .stub import NotBuilt

DEFAULT_LIMIT = 10
NOTE_LIMIT = 3  # per claim, under --note
NO_HITS = "no related claims"
CLAIM_QUERY_RE = re.compile(r"^([a-z0-9_]+)#C([0-9]+)$")


class QueryError(Exception):
    """A query that names a claim `related` can't search from."""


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


def hits(repo, query, limit, records=None):
    """[(score, record)]: the top `limit` claims for `query`, as resolve_query reads it."""
    records = corpus.records(repo) if records is None else records
    query_tokens, leave_out = resolve_query(repo, records, query)
    pool = [r for r in records if r.note_id != leave_out]
    return rank.rank(query_tokens, pool, limit)


def format_hit(record):
    """`<id>#C<n> (<note status>[, <latest verdict>]) [<assumption ids or "not read yet">]:
    <claim text>`."""
    state = record.status + (", " + record.verdict if record.verdict else "")
    ids = record.assumption_ids
    listed = "not read yet" if ids is None else ", ".join(ids)
    return "%s (%s) [%s]: %s" % (record.id, state, listed, record.text)


def related(repo, query=None, limit=None, area=None, status=None, note=None):
    """The lines `kb.py related` prints. Exactly one of `query` (words or a claim id) and
    `note` is given (the command line checks it). `limit` None is the default: DEFAULT_LIMIT
    hits for a query, NOTE_LIMIT per claim for a note."""
    # TODO(K1): --note <id> runs every live claim of that note as an `id#Cn` query and prints,
    # per claim, a line `<id>#C<n>:` and its top hits from other notes indented by two spaces
    # (`limit` is then per claim); `unknown id: <id>` when the note doesn't exist. --area keeps
    # hits whose note has that area or area2; --status those whose note has that status; both
    # apply with a query and with --note, and exit 2 on a value that isn't an area slug or a
    # status.
    for flag, value in (("--note", note), ("--area", area), ("--status", status)):
        if value is not None:
            raise NotBuilt("related %s" % flag, "K1")
    found = hits(repo, query, DEFAULT_LIMIT if limit is None else limit)
    return [format_hit(r) for _, r in found] or [NO_HITS]


def pairs(repo, since=None, limit=1, max_pairs=300):
    """The lines `kb.py pairs` prints (docs/kb-review.md, "Contradiction sweep")."""
    # TODO(K1): the whole body. For each live claim of each note whose `read` date is on or
    # after `since` (every note when it is None; a note whose `read` isn't a date is never on
    # that side), take its top `limit` hits among the claims of other notes (hits() with the
    # claim's id as the query). A pair is its two full claim ids, sorted; keep it once, with
    # its higher score. Leave out a pair whose notes are joined by a `contradicts` line under
    # either note's `## Related`. Sort by score, highest first, ties by the two ids; cut to
    # `max_pairs`. Print per pair two format_hit lines and a blank line, then
    # `pairs: <shown> of <found>`. Exit 2 when `since` isn't a date.
    raise NotBuilt("pairs", "K1")
