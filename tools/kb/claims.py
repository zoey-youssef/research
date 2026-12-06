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


def table(repo, query, limit=DEFAULT_LIMIT):
    """The lines `kb.py claims` prints: a markdown table of the top claims for `query` (read
    as `kb.py related` reads it), or the line `no related claims`."""
    found = related.hits(repo, query, limit)
    if not found:
        return [related.NO_HITS]
    lines = ["| %s |" % " | ".join(HEADER), "|" + "---|" * len(HEADER)]
    for _, r in found:
        # TODO(K1): wrap long claims for a narrow screen, and group a note's claims together.
        lines.append("| [[%s]] | %s | %s | %s | %s |" % (
            r.id, _cell(r.text), _assumptions_cell(r), r.status, r.verdict or NO_VERDICT))
    return lines
