"""Ranking claim records against a query (docs/kb-use.md, "What is ranked")."""


def rank(query_tokens, records, limit=None):
    """[(score, record)] for the records that share a token with the query, best first, at
    most `limit` (None for all). Ties are broken by claim id (note id, then claim number), so
    the same tree gives the same order.

    The score is plain term overlap: how many distinct query tokens the record's ranked text
    holds."""
    # TODO(K1): BM25 over the same tokens (corpus.tokens) with field weights (the claim and its
    # assumptions above the note's tags and TL;DR). The signature, the tie-break and "a record
    # sharing no token is not a hit" stay.
    query = set(query_tokens)
    scored = []
    for r in records:
        score = len(query.intersection(r.tokens))
        if score:
            scored.append((score, r))
    scored.sort(key=lambda sr: (-sr[0], sr[1].note_id, sr[1].num))
    return scored if limit is None else scored[:limit]
