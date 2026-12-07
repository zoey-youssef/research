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
the query (a rare tag must not bury the claims that say it).

KNOWN_PAIRS are fifteen queries written without the ranker, each for a note picked by reading
the KB (most paraphrase the note in words its claims don't use), and measured like QUERIES; a
pair with two notes is found by either. Queries are read as `kb.py related` reads them: the
glossary's expansions and the title and TL;DR signal included.

TOPICS are short topic queries, as `kb.py claims` and question pages ask them: the claims whose
own text holds every word of the query must keep their places in the top 10, that is, the
ranking holds as many of them there as it does without the summary signal and the glossary."""

import collections
import itertools
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from kb import corpus, glossary, rank, related  # noqa: E402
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
# (query, the note or notes it must find, within this rank): written 2026-12-06 by a search
# that didn't use kb.py, so the expected notes don't depend on the ranker. Keep them as written.
KNOWN_PAIRS = [
    ("learn features that stay the same between source and target domain using an adversarial "
     "domain classifier", "ganin2016domain", 10),
    ("learn Atari control straight from raw pixels with a value network and replay buffer",
     "mnih2015human", 10),
    ("train small student to match large model class probabilities with softmax temperature",
     "hinton2014distilling", 10),
    ("slot attention exchangeable slots competing via attention normalised over slots",
     "locatello2020slot", 10),
    ("compress a DQN agent's gameplay into much smaller networks that still play well",
     "rusu2016policy", 10),
    ("reuse activations from earlier text segments without backprop to extend context length",
     "dai2019transformerxl", 10),
    ("merge parallel branches into a single convolution after training for faster inference",
     "ding2021repvgg", 10),
    ("one agent across many games with wildly different reward magnitudes, avoid clipping",
     "vanhasselt2016magnitude", 10),
    ("infer action labels from unlabeled gameplay videos to pretrain a policy",
     "schmidt2024actions", 10),
    ("object-centric slots where the number of slots adapts per image instead of fixed K",
     "fan2024adaptive", 10),
    ("extra learned tokens passed between segments to carry state in a transformer",
     "bulatov2022recurrent", 10),
    ("unsupervised object discovery on real-world images by reconstructing features of a frozen "
     "pretrained ViT", ("seitzer2023bridging", "locatello2020slot"), 10),
    ("recurrent Q-learning with prioritised replay and stale LSTM hidden state burn-in",
     "kapturowski2019recurrent", 10),
    ("hierarchical agent with manager choosing latent goals trained in imagination of a world model",
     "hafner2022director", 10),
    ("diffusion world model as environment for training an agent on Atari 100k",
     "alonso2024diffusion", 10),
]
TOP = 20  # the window in which no note may hold more than half the rows
WEIGHTS = ("BM25_K1", "B", "W_CLAIM", "W_ASSUMPTIONS", "W_CONTEXT", "W_TAG", "TAG_CAP",
           "W_TITLE", "W_TLDR", "SUMMARY_CAP", "W_GLOSS")
# The claim-level weights' grid was swept first (the earlier table); this one holds them near
# their values and sweeps the title and TL;DR signal and the glossary's weight.
SWEEP = {
    "BM25_K1": [1.2],
    "B": [0.5],
    "W_CLAIM": [2.0],
    "W_ASSUMPTIONS": [0.5],
    "W_CONTEXT": [0.05],
    "W_TAG": [1.0],
    "TAG_CAP": [0.5],
    "W_TITLE": [0.0, 0.5, 1.0],
    "W_TLDR": [0.5, 1.0, 2.0],
    "SUMMARY_CAP": [0.25, 0.5, 1.0, 2.0, 1e9],
    "W_GLOSS": [0.0, 0.5, 1.0],
}


# Short topic queries (review 1 of the title and TL;DR signal): claims that state the topic must
# not give way to notes whose title or TL;DR merely mentions a word of it.
TOPICS = [
    "random seeds",
    "action repeat",
    "weight decay",
    "linear probe",
    "gradient clipping",
    "sticky actions",
    "frame stacking",
    "learning rate schedule",
    "entropy bonus",
    "replay ratio",
]


def queries():
    return QUERIES + KNOWN_PAIRS


def expected(note, record):
    return record.note_id in (note if isinstance(note, tuple) else (note,))


def measure(records, gloss):
    """[(query, note, within, its first rank or None, (the note with most rows in the top 20,
    its rows), the top 20's claim ids)] under rank.py's current weights."""
    index = rank.Index(records)
    out = []
    for query, note, within in queries():
        words = set(corpus.tokens(query))
        ranked = [r for _, r in index.search(corpus.tokens(query), extra=related.expand(gloss, query))]
        first = next((i + 1 for i, r in enumerate(ranked)
                      if (words <= set(corpus.tokens(r.text)) if note == SAYS else expected(note, r))),
                     None)
        top = collections.Counter(r.note_id for r in ranked[:TOP]).most_common(1)
        out.append((query, note, within, first, top[0] if top else ("", 0),
                    {r.id for r in ranked[:TOP]}))
    return out


def stating(records, index, query, **kw):
    """How many of the claims whose own text holds every word of `query` are in its top 10,
    and how many could be (at most 10)."""
    words = set(corpus.tokens(query))
    state = {r.id for r in records if words <= set(corpus.tokens(r.text))}
    top = {r.id for _, r in index.search(corpus.tokens(query), limit=10, **kw)}
    return len(state & top), min(len(state), 10)


def topics(records, gloss):
    """[(query, the stating claims in the top 10, the same without the summary signal and the
    glossary, of how many)] under rank.py's current weights."""
    index = rank.Index(records)
    out = []
    for query in TOPICS:
        found, of = stating(records, index, query, extra=related.expand(gloss, query))
        plain, _ = stating(records, index, query, summary=False)
        out.append((query, found, plain, of))
    return out


def topic_misses(rows):
    return ["%s: %d of %d claims that state it in the top 10, %d without the new signals"
            % (query, found, of, plain) for query, found, plain, of in rows if found < plain]


def earned(records):
    """{query: the top 20 claims when only the claim's own text is ranked}. A claim whose own
    text holds no query word scores 0 there and is left out."""
    saved = {w: getattr(rank, w) for w in WEIGHTS}
    for w, v in (("W_ASSUMPTIONS", 0.0), ("W_CONTEXT", 0.0), ("W_TAG", 0.0)):
        setattr(rank, w, v)
    try:
        index = rank.Index(records)
        return {q: [r for s, r in index.search(corpus.tokens(q), summary=False) if s > 0.0][:TOP]
                for q, _, _ in queries()}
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
        note = " or ".join(note) if isinstance(note, tuple) else note
        lines.append("| %s | %s | %s (%d) | %s %d |" % (query, note, first or "no hit", within, top_note, n))
    return lines


def recall(rows):
    """(known pairs found within their rank, of how many)."""
    pairs = rows[len(QUERIES):]
    return sum(first is not None and first <= within for _, _, within, first, _, _ in pairs), len(pairs)


def main(argv):
    repo = Repo(os.getcwd())
    records = corpus.records(repo)
    gloss = glossary.load(repo.root)
    claim_only = earned(records)
    if "--sweep" not in argv:
        rows = measure(records, gloss)
        topic_rows = topics(records, gloss)
        print("KB: %d notes, %d claims" % (len({r.note_id for r in records}), len(records)))
        print("\n".join(table(rows)))
        print("weights: " + ", ".join("%s %s" % (w, getattr(rank, w)) for w in WEIGHTS))
        print("known pairs in the top 10: %d of %d" % recall(rows))
        print("topic queries, claims that state them in the top 10: %d of %d (%d without the new signals)"
              % (sum(t[1] for t in topic_rows), sum(t[3] for t in topic_rows), sum(t[2] for t in topic_rows)))
        print("misses: " + ("; ".join(misses(rows, claim_only) + topic_misses(topic_rows)) or "none"))
        return 0
    for values in itertools.product(*(SWEEP[w] for w in WEIGHTS)):
        for w, v in zip(WEIGHTS, values):
            setattr(rank, w, v)
        rows = measure(records, gloss)
        topic_rows = topics(records, gloss)
        missed = misses(rows, claim_only) + topic_misses(topic_rows)
        worst = max(n for *_, (_, n), _ in rows)
        found, of = recall(rows)
        print("%d misses, pairs %d of %d, topics %d of %d, max rows %d: %s%s" % (
            len(missed), found, of, sum(t[1] for t in topic_rows), sum(t[3] for t in topic_rows),
            worst, dict(zip(WEIGHTS, values)),
            "" if not missed else "  [" + "; ".join(missed) + "]"))
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
