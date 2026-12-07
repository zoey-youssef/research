"""`kb.py related` and `kb.py pairs`: the claims related to a query, and the contradiction
sweep's candidate pairs (docs/kb-use.md, "kb.py related"; docs/kb-review.md, "Contradiction
sweep")."""

import re

from . import corpus, glossary, rank
from .model import AREA_SLUGS, STATUSES, full_id_key, join_items, valid_date

DEFAULT_LIMIT = 10
NOTE_LIMIT = 3  # per claim, under --note
PAIRS_LIMIT = 1  # hits per claim, under pairs
PAIRS_MAX = 100
PAIRS_CAP = 3  # pairs per paper pair, under pairs
NO_HITS = "no related claims"
CLAIM_QUERY_RE = re.compile(r"^([a-z0-9_]+)#C([0-9]+)$")
# A `## Related` line's relation and target (docs/knowledge-base.md, "Links and Related").
_RELATED_LINE_RE = re.compile(r"^- ([a-z]+) \[\[([^\[\]#]+)\]\]: ")
# What makes two claims share a quantity, under pairs (docs/kb-review.md, "Contradiction
# sweep"). A glossary entry names a benchmark when its description (its meaning after the long
# form) opens with an article and one of these nouns within its first five words, none of the
# words before it `of` (so the noun heads the phrase: "the overlay of score" is an overlay), and
# a metric when it opens so with a metric noun or its long form ends in one. A long form ending
# in a bare `rate` (`Learning rate`) is a setting; `error rate`, `success rate` and the like are
# metrics.
_HEAD = r"^(?:an?|the)\s+(?:(?!of\s)\S+\s+){0,3}?"
_BENCHMARK_HEAD_RE = re.compile(_HEAD + r"(?:benchmark|dataset|suite|corpus)s?\b", re.I)
_METRIC_NOUNS = r"(?:score|metric|measure|rate|error|accuracy|distance|precision|mean)s?"
_METRIC_HEAD_RE = re.compile(_HEAD + r"%s\b" % _METRIC_NOUNS, re.I)
_METRIC_LONG_RE = re.compile(r"(?:\b(?:score|metric|measure|error|accuracy|distance|precision|mean)s?"
                             r"|\b(?:error|success|win|hit|match|pass) rates?)$", re.I)
# Metrics named without a glossary entry. As in the glossary, an all-lower-case word matches in
# any case and one with a capital exactly.
METRIC_WORDS = ("accuracy", "AUC", "error rate", "F1", "IoU", "J&F", "mAP", "mIoU", "normalised score",
                "normalized score", "success rate", "top-1", "top-5")
_METRIC_WORD_RES = [(w.lower(), re.compile(r"(?<![A-Za-z0-9])%s(?![A-Za-z0-9])" % re.escape(w),
                                           re.I if w == w.lower() else 0)) for w in METRIC_WORDS]
# A reported value: a decimal number (`84.3`, `0.603`), not part of a longer number or version,
# with three significant digits or more (leading zeros don't count, trailing ones do), so that
# settings such as `0.1`, `1.0` or `0.99` aren't taken for results.
_VALUE_RE = re.compile(r"(?<![\w.])[0-9]+\.[0-9]+(?!\w|\.[0-9])")
VALUE_DIGITS = 3
SHARED_VALUES = 2  # decimal values two claims must both print to share a quantity by value


class QueryError(Exception):
    """A query or flag value `related`, `claims` or `pairs` can't search with: printed as
    `kb.py <command>: <message>`, exit 2."""


def expand(gloss, text):
    """{word: rank.W_GLOSS} of the words the glossary's global entries add to the text query
    `text` (none for words the query says). A name the query holds (as the glossary matches
    names: an all-lower-case name in any case, one with a capital exactly) adds the entry's
    other names and its long form (`DQN` adds `deep q network`); a long form the query holds
    as consecutive words, in any case, adds the entry's names (`deep Q-network` adds `dqn`),
    if it is two words or more: a one-word long form is often a common word (`Baseline`,
    `In-Distribution`), which would add the name to any query saying it.
    `gloss` None (no kb/glossary.md) adds nothing."""
    if gloss is None:
        return {}
    said = corpus.tokens(text)
    entries = gloss.entries_for(None)
    named = {id(e): e for _, _, e in gloss.matcher(None).spans(text)}
    for e in entries:
        words = corpus.tokens(e.long_form or "")
        if len(words) >= 2 and _holds_run(said, words):
            named[id(e)] = e
    added = set()
    for key in sorted(named):
        e = named[key]
        for text_ in list(e.names) + [e.long_form or ""]:
            added.update(corpus.tokens(text_))
    return {t: rank.W_GLOSS for t in sorted(added.difference(said))}


def _holds_run(said, words):
    """Whether the token list `said` holds `words` as consecutive tokens."""
    n = len(words)
    return any(said[i:i + n] == words for i in range(len(said) - n + 1))


def resolve_query(repo, records, query):
    """(query tokens, the note id to leave out or None, the glossary's added words, whether
    the query is text). A query of the form `<id>#C<n>` uses that claim's text and
    assumptions, leaves out its own note and adds no words; anything else is text, expanded
    through the glossary (expand). Only a text query gets the title and TL;DR signal: a claim
    ranked against claims isn't a description of a paper (as in `pairs` and `--note`). Raises
    QueryError for a claim id that doesn't exist or is withdrawn (looked up in the note model:
    withdrawn claims are not corpus records)."""
    m = CLAIM_QUERY_RE.match(query.strip())
    if not m:
        return corpus.tokens(query), None, expand(glossary.load(repo.root), query), True
    note = repo.note(m.group(1))
    claim = note.claims.get(int(m.group(2))) if note is not None else None
    if claim is None:
        raise QueryError("unknown id: %s" % query.strip())
    if claim.withdrawn:
        raise QueryError("withdrawn claim: %s" % query.strip())
    record = next(r for r in records if r.id == query.strip())
    return corpus.tokens(record.own_text()), note.id, {}, False


def hits(repo, query, limit, records=None, keep=None, index=None):
    """[(score, record)]: the top `limit` claims for `query`, as resolve_query reads it, among
    those `keep` accepts (all when None)."""
    if index is None:
        index = rank.Index(corpus.records(repo) if records is None else records)
    query_tokens, leave_out, extra, text = resolve_query(repo, index.records, query)
    return index.search(query_tokens, limit, leave_out, keep, extra, summary=text)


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
                             note, keep, summary=False)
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


class Quantities:
    """What each claim's text names, for `shares`: its benchmarks and metrics (glossary
    entries, as they apply to the claim's note, and METRIC_WORDS) and its decimal values.
    Only the claim's own text counts, not its assumptions: a note's assumptions are shared by
    its claims and name the note's setting, not the quantity a claim reports."""

    def __init__(self, repo):
        self.repo = repo
        self.gloss = glossary.load(repo.root)
        self.kinds = {}  # id(entry) -> "benchmark", "metric" or None
        self.seen = {}  # claim id -> (benchmarks, metrics, values)

    def kind(self, entry):
        if id(entry) not in self.kinds:
            head = entry.meaning.partition(": ")[2] if entry.long_form else entry.meaning
            if _BENCHMARK_HEAD_RE.search(head):
                kind = "benchmark"
            elif _METRIC_HEAD_RE.search(head) or _METRIC_LONG_RE.search(entry.long_form or ""):
                kind = "metric"
            else:
                kind = None
            self.kinds[id(entry)] = kind
        return self.kinds[id(entry)]

    def of(self, record):
        if record.id not in self.seen:
            benchmarks, metrics = set(), set()
            if self.gloss is not None:
                for _, _, e in self.gloss.matcher(self.repo.note(record.note_id)).spans(record.text):
                    kind = self.kind(e)
                    if kind is not None:
                        (benchmarks if kind == "benchmark" else metrics).add(e.term.lower())
            metrics.update(w for w, r in _METRIC_WORD_RES if r.search(record.text))
            values = {v for v in _VALUE_RE.findall(record.text)
                      if len(v.replace(".", "").lstrip("0")) >= VALUE_DIGITS}
            self.seen[record.id] = (benchmarks, metrics, values)
        return self.seen[record.id]

    def shares(self, a, b):
        """Whether claims `a` and `b` share a quantity: both name the same benchmark and the
        same metric, or both print SHARED_VALUES or more of the same decimal values (the same
        table cells, copied or measured again)."""
        (ba, ma, va), (bb, mb, vb) = self.of(a), self.of(b)
        return bool(ba & bb and ma & mb) or len(va & vb) >= SHARED_VALUES


def pairs(repo, since=None, limit=PAIRS_LIMIT, max_pairs=PAIRS_MAX, cap=PAIRS_CAP):
    """The lines `kb.py pairs` prints (docs/kb-review.md, "Contradiction sweep"): candidate
    pairs, judged by nothing but the ranking and the quantity rule (Quantities.shares). Raises
    QueryError (exit 2) when `since` isn't a date."""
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
        # Claims against claims: the summary signal is for queries that describe a paper.
        for score, h in index.search(corpus.tokens(r.own_text()), limit, r.note_id, summary=False):
            if frozenset((r.note_id, h.note_id)) in recorded:
                continue
            key = tuple(sorted((r.id, h.id), key=full_id_key))
            if score > best.get(key, 0.0):
                best[key] = score
    quantities = Quantities(repo)
    shared = {key: quantities.shares(by_id[key[0]], by_id[key[1]]) for key in best}
    ordered = sorted(best, key=lambda k: (not shared[k], -best[k], full_id_key(k[0]), full_id_key(k[1])))
    kept, per_paper_pair, over = [], {}, 0
    for key in ordered:
        paper_pair = (by_id[key[0]].note_id, by_id[key[1]].note_id)
        n = per_paper_pair.get(paper_pair, 0)
        if n >= cap:
            over += 1
            continue
        per_paper_pair[paper_pair] = n + 1
        kept.append(key)
    shown = kept[:max_pairs]
    lines = []
    for a, b in shown:
        lines.extend([format_hit(by_id[a]), format_hit(by_id[b]), ""])
    lines.append("pairs: %d of %d (%d over the cap of %d per paper pair; %d shown share a quantity)"
                 % (len(shown), len(ordered), over, cap, sum(shared[k] for k in shown)))
    return lines
