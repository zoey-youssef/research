"""The ranking's tuning table (tools/kb/ranking-tuning.md): run by hand, from the repo root,
after changing rank.py's weights or when the KB has grown. Not a unit test: the KB changes.

    python3 tools/kb/ranking_tuning.py           # the table for rank.py's current weights
    python3 tools/kb/ranking_tuning.py --sweep   # the weight settings that meet every target

A query's targets: its expected note's first claim within `rank` (10, the default `--limit`,
unless the query says otherwise), and no note holding more than half of the top 20 unless its
claims' own text earns it: the note holds as many rows when only the claim field is ranked, or
its extra rows push out none of the claims that ranking puts in its top 20 (a query that few
claims say leaves the rest of the window to note-level matches).
A probe's expected note is SAYS: then the target is a claim whose own text holds every word of
the query (a rare tag must not bury the claims that say it)."""

import collections
import itertools
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from kb import corpus, rank  # noqa: E402
from kb.repo import Repo  # noqa: E402

SAYS = "(a claim that says it)"

# (query, the note it must find, within this rank)
QUERIES = [
    ("policy distillation student teacher", "rusu2016policy", 5),
    ("object-centric slot representations for control", "locatello2020slot", 10),
    ("offline reinforcement learning from replay datasets", "agarwal2020optimistic", 10),
    ("domain adversarial training gradient reversal", "ganin2016domain", 10),
    ("decision transformer return conditioning", "chen2021decision", 10),
    ("deep Q network Atari replay", "mnih2015human", 10),
    ("DQN", "mnih2015human", 10),
    ("action gap advantage learning operator", "bellemare2016increasing", 10),
    ("recurrent Q learning LSTM flickering Pong partial observability", "hausknecht2015deep", 10),
    # Single words that are also one note's rare tag (review 2): the tag must not win as a block.
    ("imitation", SAYS, 10),
    ("crafter", "hafner2024mastering", 10),
]
TOP = 20  # the window in which no note may hold more than half the rows
WEIGHTS = ("BM25_K1", "B", "W_CLAIM", "W_ASSUMPTIONS", "W_CONTEXT", "W_TAG", "TAG_CAP")
SWEEP = {
    "BM25_K1": [1.2, 2.0],
    "B": [0.5, 0.75],
    "W_CLAIM": [2.0],
    "W_ASSUMPTIONS": [0.25, 0.5, 1.0],
    "W_CONTEXT": [0.05, 0.1, 0.25],
    "W_TAG": [0.5, 1.0, 2.0, 3.0, 4.0],
    "TAG_CAP": [0.25, 0.5, 0.75],
}


def measure(records):
    """[(query, note, within, its first rank or None, (the note with most rows in the top 20,
    its rows), the top 20's claim ids)] under rank.py's current weights."""
    index = rank.Index(records)
    out = []
    for query, note, within in QUERIES:
        words = set(corpus.tokens(query))
        ranked = [r for _, r in index.search(corpus.tokens(query))]
        first = next((i + 1 for i, r in enumerate(ranked)
                      if (words <= set(corpus.tokens(r.text)) if note == SAYS else r.note_id == note)),
                     None)
        top = collections.Counter(r.note_id for r in ranked[:TOP]).most_common(1)
        out.append((query, note, within, first, top[0] if top else ("", 0),
                    {r.id for r in ranked[:TOP]}))
    return out


def earned(records):
    """{query: the top 20 claims when only the claim's own text is ranked}. A claim whose own
    text holds no query word scores 0 there and is left out."""
    saved = {w: getattr(rank, w) for w in WEIGHTS}
    for w, v in (("W_ASSUMPTIONS", 0.0), ("W_CONTEXT", 0.0), ("W_TAG", 0.0)):
        setattr(rank, w, v)
    try:
        index = rank.Index(records)
        return {q: [r for s, r in index.search(corpus.tokens(q)) if s > 0.0][:TOP]
                for q, _, _ in QUERIES}
    finally:
        for w, v in saved.items():
            setattr(rank, w, v)


def misses(rows, claim_only):
    """The targets a measurement misses, as text."""
    out = []
    for query, note, within, first, (top_note, n), top in rows:
        if first is None or first > within:
            out.append("%s: %s at %s (target %d)" % (query, note, first or "no hit", within))
        said = claim_only[query]
        pushed_out = [r for r in said if r.id not in top]
        if n > max(TOP // 2, sum(r.note_id == top_note for r in said)) and pushed_out:
            out.append("%s: %s holds %d of %d, pushing out %d claim-text matches"
                       % (query, top_note, n, TOP, len(pushed_out)))
    return out


def table(rows):
    lines = ["| Query | Expected note | Its first rank (target) | Most rows in the top %d |" % TOP,
             "|---|---|---|---|"]
    for query, note, within, first, (top_note, n), _ in rows:
        lines.append("| %s | %s | %s (%d) | %s %d |" % (query, note, first or "no hit", within, top_note, n))
    return lines


def main(argv):
    records = corpus.records(Repo(os.getcwd()))
    claim_only = earned(records)
    if "--sweep" not in argv:
        rows = measure(records)
        print("KB: %d notes, %d claims" % (len({r.note_id for r in records}), len(records)))
        print("\n".join(table(rows)))
        print("weights: " + ", ".join("%s %s" % (w, getattr(rank, w)) for w in WEIGHTS))
        print("misses: " + ("; ".join(misses(rows, claim_only)) or "none"))
        return 0
    for values in itertools.product(*(SWEEP[w] for w in WEIGHTS)):
        for w, v in zip(WEIGHTS, values):
            setattr(rank, w, v)
        rows = measure(records)
        missed = misses(rows, claim_only)
        worst = max(n for *_, (_, n), _ in rows)
        print("%d misses, max rows %d: %s%s" % (len(missed), worst, dict(zip(WEIGHTS, values)),
                                                 "" if not missed else "  [" + "; ".join(missed) + "]"))
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
