"""Ranking claim records against a query (docs/kb-use.md, "What is ranked").

The score is BM25 with three fields (BM25F): the claim's own text, the text of the assumptions
it uses, and its note's tags and TL;DR, weighted in that order. Word frequencies are saturated
per record and lengths normalised per field, so a long TL;DR doesn't drown a short claim, and a
word that most claims hold counts for little. A note's claims often share assumptions, so the
claim's own text weighs most: otherwise a note with long shared assumptions wins as a block.

A fourth signal is note-level but can't win as a block: when the query holds one of the note's
tags whole (`dqn`, or both words of `experience-replay`), the score each claim of the note gets
from the tag's words through its assumptions, tags and TL;DR is lifted to at least the tag's
gain, once, for its best such tag. The gain is W_TAG times the tag's idf over notes, capped at
TAG_CAP times the weakest score a claim's own text gives any word of the tag. It doesn't grow
with the number of shared words, and it doesn't add to what the assumptions already give, so a
claim that says the word outranks the tagged note's claims that only carry it.

A fifth signal finds the paper a query describes: the query's BM25F against each note's title
and TL;DR (two fields, idf over notes), added to the note's best claim alone, so a note whose
summary matches gets one row and can't fill the results as a block. It is how a paraphrase that
names a paper's method in other words than its claims finds the paper. A word some claim says
scores here at most SUMMARY_CAP times the weakest score a claim's own text gives it, so a
claim that states a topic stays above a note that only names it in its title or TL;DR. Only a
text query uses it: `kb.py pairs`, `--note` and a claim-id query rank a claim against claims
(`summary=False`).

Query words can carry weights below 1 (`extra`): the glossary's expansions of the query
(related.expand) count W_GLOSS of a word the query says."""

import math

from . import corpus

# Tuned on the real KB against the queries and targets in tools/kb/ranking-tuning.md (rerun
# `python3 tools/kb/ranking_tuning.py` after changing any of these).
BM25_K1 = 1.2  # how fast repeats of a word stop adding to its weight
B = 0.5  # how much a field's length (against the field's average) discounts its words
W_CLAIM = 2.0  # the claim's own text
W_ASSUMPTIONS = 0.5  # the text of the assumptions it uses (often shared by a note's claims)
W_CONTEXT = 0.05  # the note's tags and TL;DR (shared by all its claims)
W_TAG = 1.0  # a tag of the note that the query holds whole: a floor on its words' note-level score
TAG_CAP = 0.5  # the tag's gain at most this times the weakest claim-text score of its words
W_TITLE = 1.0  # the note's title, in the summary signal (added to the note's best claim only)
W_TLDR = 1.0  # the note's TL;DR, in the summary signal
SUMMARY_CAP = 0.25  # a word's summary score at most this times its weakest claim-text score
W_GLOSS = 0.5  # a word the glossary adds to the query, against 1 for a word the query says


class Index:
    """The term index of a list of records, built once and searched many times (`kb.py pairs`
    ranks every claim against all the others).

    `postings[token]` is [(record position, the token's score in that record)]: a token's
    score in a record doesn't depend on the query, so a query only adds them up."""

    def __init__(self, records):
        self.records = list(records)
        weights = (W_CLAIM, W_ASSUMPTIONS, W_CONTEXT)
        fields = []
        for r in self.records:
            claim = corpus.tokens(r.text)
            assumptions = corpus.tokens(" ".join(text for _, text in r.assumptions or []))
            # r.tokens is the claim, its assumptions, then the tags and TL;DR.
            fields.append((claim, assumptions, r.tokens[len(claim) + len(assumptions):]))
        n = len(fields)
        averages = [(sum(len(f[k]) for f in fields) / n) if n else 0.0 for k in range(3)]
        df = {}
        for f in fields:
            for t in set(f[0]).union(f[1], f[2]):
                df[t] = df.get(t, 0) + 1
        idf = {t: math.log(1.0 + (n - k + 0.5) / (k + 0.5)) for t, k in df.items()}  # always > 0
        self.postings = {}
        floor = {}  # word -> its weakest score from a claim's own text (over claims saying it)
        for f in fields:
            if not f[0]:
                continue
            w = W_CLAIM / _norm(len(f[0]), averages[0])
            counts = {}
            for t in f[0]:
                counts[t] = counts.get(t, 0.0) + w
            for t, tf in counts.items():
                s = idf[t] * tf * (BM25_K1 + 1.0) / (BM25_K1 + tf)
                floor[t] = min(floor.get(t, s), s)
        self._tags = _tag_index(self.records, floor)
        self._notes = {}  # note id -> the positions of its records, in claim order
        for i, r in enumerate(self.records):
            self._notes.setdefault(r.note_id, []).append(i)
        self._summary = _summary_index(self.records, self._notes, floor)
        tag_words = {i: set() for i in range(n)}
        for entries in self._tags.values():
            for words, _, positions in entries:
                for i in positions:
                    tag_words[i].update(words)
        self._note_level = []  # per record: {a word of its tags: its score from the other fields}
        for i, f in enumerate(fields):
            counts = {}
            for k in range(3):
                if not f[k]:
                    continue
                w = weights[k] / _norm(len(f[k]), averages[k])
                for t in f[k]:
                    counts[t] = counts.get(t, 0.0) + w
            for t in sorted(counts):
                tf = counts[t]
                self.postings.setdefault(t, []).append((i, idf[t] * tf * (BM25_K1 + 1.0) / (BM25_K1 + tf)))
            other = {}
            for k in (1, 2):
                if f[k]:
                    w = weights[k] / _norm(len(f[k]), averages[k])
                    for t in f[k]:
                        if t in tag_words[i]:
                            other[t] = other.get(t, 0.0) + w
            self._note_level.append({t: idf[t] * tf * (BM25_K1 + 1.0) / (BM25_K1 + tf)
                                     for t, tf in other.items()})

    def search(self, query_tokens, limit=None, leave_out=None, keep=None, extra=None, summary=True):
        """[(score, record)] for the records sharing a token with the query, best first, at
        most `limit` (None for all). `leave_out` is a note id whose claims are never hits;
        `keep(record)`, when given, says which records may be hits. `extra` is {word: weight}
        of words added to the query at a weight below 1 (a word the query says keeps 1);
        `summary` adds the title and TL;DR signal. Ties go by claim id."""
        weight = dict.fromkeys(query_tokens, 1.0)
        for t, w in sorted((extra or {}).items()):
            weight.setdefault(t, w)
        scores = {}
        for t in sorted(weight):  # a fixed order, so the float sums are reproducible
            for i, s in self.postings.get(t, ()):
                scores[i] = scores.get(i, 0.0) + weight[t] * s
        tagged = {}  # record position -> the lift of its best tag the query holds whole
        held = set(weight)
        for t in sorted(held):
            for words, gain, positions in self._tags.get(t, ()):
                if held.issuperset(words):
                    # A tag held only through added words lifts by their weight.
                    lift = gain * min(weight[w] for w in words)
                    for i in positions:
                        # The tag lifts the score the tag's words get from the assumptions,
                        # tags and TL;DR up to `lift`; it doesn't add to it.
                        have = sum(weight[w] * self._note_level[i].get(w, 0.0) for w in sorted(words))
                        tagged[i] = max(tagged.get(i, 0.0), lift - have)
        for i in sorted(tagged):
            if tagged[i] > 0.0:
                scores[i] = scores.get(i, 0.0) + tagged[i]

        def allowed(i):
            r = self.records[i]
            return r.note_id != leave_out and (keep is None or keep(r))

        if summary:
            by_note = {}
            for t in sorted(weight):
                for note_id, s in self._summary.get(t, ()):
                    by_note[note_id] = by_note.get(note_id, 0.0) + weight[t] * s
            for note_id in sorted(by_note):
                # The note's best claim among those that may be hits (the first on a tie).
                best = None
                for i in self._notes[note_id]:
                    if allowed(i) and (best is None or scores.get(i, 0.0) > scores.get(best, 0.0)):
                        best = i
                if best is not None:
                    scores[best] = scores.get(best, 0.0) + by_note[note_id]
        hits = [(s, self.records[i]) for i, s in scores.items() if allowed(i)]
        hits.sort(key=lambda sr: (-sr[0], sr[1].note_id, sr[1].num))
        return hits if limit is None else hits[:limit]


def _tag_index(records, floor):
    """{a tag's first word: [(the tag's words, its gain, the positions of the records whose
    note has it)]}. The gain is W_TAG times the tag's idf over notes (a note with many claims
    doesn't make its own tags look common), capped at TAG_CAP times `floor` (the weakest
    score any claim's own text gives each word) of the tag's words: a claim that says a word
    of the tag outranks one that only carries the tag."""
    notes = {}  # note id -> its tags' words
    holders = {}  # a tag's words -> record positions
    for i, r in enumerate(records):
        for tag in r.tags:
            words = tuple(corpus.tokens(tag))
            if words:
                notes.setdefault(r.note_id, set()).add(words)
                holders.setdefault(words, []).append(i)
    df = {}
    for words_set in notes.values():
        for words in words_set:
            df[words] = df.get(words, 0) + 1
    n = len(notes)
    out = {}
    for words in sorted(holders):
        gain = W_TAG * math.log(1.0 + (n - df[words] + 0.5) / (df[words] + 0.5))
        said = [floor[w] for w in words if w in floor]
        if said:
            gain = min(gain, TAG_CAP * min(said))
        out.setdefault(words[0], []).append((frozenset(words), gain, sorted(set(holders[words]))))
    return out


def _summary_index(records, notes, floor):
    """{word: [(note id, the word's score in the note's title and TL;DR)]}: BM25F over the
    notes, with the title weighted W_TITLE and the TL;DR W_TLDR, and idf over notes. A word
    some claim says scores at most SUMMARY_CAP times `floor` (the weakest score a claim's own
    text gives it): one summary word is worth less than a claim saying it, so a short topic
    query keeps the claims that state it, and the signal wins only where many words agree."""
    fields = {}
    for note_id, positions in notes.items():
        r = records[positions[0]]
        fields[note_id] = (corpus.tokens(r.title), corpus.tokens(r.tldr))
    n = len(fields)
    averages = [(sum(len(f[k]) for f in fields.values()) / n) if n else 0.0 for k in range(2)]
    df = {}
    for f in fields.values():
        for t in set(f[0]).union(f[1]):
            df[t] = df.get(t, 0) + 1
    out = {}
    for note_id in sorted(fields):
        counts = {}
        for k, w_field in enumerate((W_TITLE, W_TLDR)):
            f = fields[note_id][k]
            if not f:
                continue
            w = w_field / _norm(len(f), averages[k])
            for t in f:
                counts[t] = counts.get(t, 0.0) + w
        for t in sorted(counts):
            tf = counts[t]
            idf = math.log(1.0 + (n - df[t] + 0.5) / (df[t] + 0.5))
            score = idf * tf * (BM25_K1 + 1.0) / (BM25_K1 + tf)
            if t in floor:
                score = min(score, SUMMARY_CAP * floor[t])
            out.setdefault(t, []).append((note_id, score))
    return out


def _norm(length, average):
    """BM25's length normalisation of one field; 1 for an empty field (it holds no token)."""
    return 1.0 - B + B * (length / average) if average else 1.0


def rank(query_tokens, records, limit=None, extra=None):
    """[(score, record)] for the records that share a token with the query (or, through the
    summary signal, whose note's title or TL;DR does), best first, at most `limit` (None for
    all). `extra` as in Index.search. Ties are broken by claim id (note id, then claim number), so
    the same tree gives the same order. The score is BM25 over the records given (see the
    module): a record sharing no token is not a hit."""
    return Index(records).search(query_tokens, limit, extra=extra)
