"""The claim corpus: one record per live claim, with what a search or a table needs from its
note, and the tokenizer every ranking uses (docs/kb-use.md, "What is ranked")."""

import re

from . import index, results

_TOKEN_RE = re.compile(r"[a-z0-9]+")
# Words too common to tell two claims apart. Short on purpose: a ranking's own weighting
# (rank.py) handles the rest.
STOPWORDS = frozenset(
    "a an and are as at be by for from has have in is it its not of on or than that the their "
    "this to was were which with".split())


def tokens(text):
    """The words of `text` that rankings compare: lowercase runs of ASCII letters and digits
    (so a hyphen or `#` splits), without stopwords, and with a plural's trailing `s` dropped
    from words of four letters or more that don't end in `ss` (`students` and `student` are
    one token; `loss` stays). In text order, repeats kept."""
    out = []
    for t in _TOKEN_RE.findall(text.lower()):
        if t in STOPWORDS:
            continue
        if len(t) >= 4 and t.endswith("s") and not t.endswith("ss"):
            t = t[:-1]
        out.append(t)
    return out


class Record:
    """One live claim.

    `id` is the full claim id (`<note id>#C<n>`); `text` the claim without its assumption
    list and reference; `ref` the reference group's content. `assumptions` is the list of
    (label, text) pairs (`("A1", "...")`) the claim uses, `[]` when it uses none, and None
    when the note's `## Assumptions` holds `- not read yet`: unrecorded, not none. `verdict`
    is the claim's latest verdict (`supports`, `contradicts`, `inconclusive`) or None.
    `title` is the note's frontmatter title (its `#` heading when that is missing), shared by
    the note's claims like `tags` and `tldr`."""

    def __init__(self, note, claim, assumptions, tldr, verdict):
        fm = note.fm
        self.note_id = note.id
        self.num = claim.num
        self.id = "%s#C%d" % (note.id, claim.num)
        self.text = claim.text
        self.ref = claim.ref
        self.assumptions = assumptions
        self.status = note.status if isinstance(note.status, str) else ""
        self.area = fm.get("area") if isinstance(fm.get("area"), str) else ""
        self.area2 = fm.get("area2") if isinstance(fm.get("area2"), str) else ""
        self.tags = list(fm.get("tags")) if isinstance(fm.get("tags"), list) else []
        self.tldr = tldr
        title = fm.get("title")
        self.title = title if isinstance(title, str) else (note.title or "")
        self.verdict = verdict
        self._tokens = None

    @property
    def assumption_ids(self):
        """The labels (`["A1", "A3"]`), or None when unrecorded."""
        return None if self.assumptions is None else [label for label, _ in self.assumptions]

    def own_text(self):
        """The claim's text and its assumptions' text: what an `id#Cn` query searches with."""
        return " ".join([self.text] + [text for _, text in self.assumptions or []])

    def ranked_text(self):
        """What a ranking compares a query with: the claim, its assumptions, and the note's
        tags and TL;DR."""
        return " ".join([self.own_text(), " ".join(self.tags), self.tldr])

    @property
    def tokens(self):
        if self._tokens is None:
            self._tokens = tokens(self.ranked_text())
        return self._tokens


def records(repo):
    """One Record per live claim of the real notes, in note id then claim number order. A
    withdrawn claim is not a record."""
    latest = results.latest_verdicts(repo)
    out = []
    for note in repo.papers():
        not_read = note.assumptions_not_read()
        tldr = index.tldr_text(note)
        for num in sorted(note.claims):
            claim = note.claims[num]
            if claim.withdrawn:
                continue
            if not_read or claim.assumptions is None:
                assumptions = None
            else:
                assumptions = [("A%d" % a, note.assumptions[a].text) for a in claim.assumptions
                               if a in note.assumptions]
            verdict = latest.get("%s#C%d" % (note.id, num))
            out.append(Record(note, claim, assumptions, tldr, verdict[2] if verdict else None))
    return out
