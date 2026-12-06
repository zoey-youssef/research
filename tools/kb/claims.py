"""`kb.py claims`: the evidence table a question page starts from (docs/kb-use.md,
"kb.py claims")."""

from . import related

DEFAULT_LIMIT = 20
HEADER = ("Claim", "Says", "Assumptions", "Status", "Verdict")
NO_VERDICT = "-"


def _cell(text):
    """`text` as one table cell: a `|` is written `\\|` (compat.split_row reads it back)."""
    return text.replace("|", "\\|")


def _assumptions_cell(record):
    """As a topic's compatibility table writes them: links, `none`, or `not read yet`."""
    ids = record.assumption_ids
    if ids is None:
        return "not read yet"
    return ", ".join("[[%s#%s]]" % (record.note_id, a) for a in ids) or "none"


def grouped(found):
    """`found` ([(score, record)], best first) with each note's claims together: the notes in
    the order of their best claim, a note's claims in rank order."""
    order, by_note = [], {}
    for _, r in found:
        if r.note_id not in by_note:
            order.append(r.note_id)
            by_note[r.note_id] = []
        by_note[r.note_id].append(r)
    return [r for n in order for r in by_note[n]]


def rows(records):
    """The table's lines for `records`, in the order given: a long claim stays on one row (a
    markdown row can't span lines; a renderer wraps it)."""
    lines = ["| %s |" % " | ".join(HEADER), "|" + "---|" * len(HEADER)]
    for r in records:
        lines.append("| [[%s]] | %s | %s | %s | %s |" % (
            r.id, _cell(r.text), _assumptions_cell(r), r.status, r.verdict or NO_VERDICT))
    return lines


def table(repo, query, limit=DEFAULT_LIMIT):
    """The lines `kb.py claims` prints: a markdown table of the top claims for `query` (read
    as `kb.py related` reads it), grouped by note, or the line `no related claims`."""
    found = related.hits(repo, query, limit)
    if not found:
        return [related.NO_HITS]
    return rows(grouped(found))
