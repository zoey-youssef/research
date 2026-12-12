"""Area primers (docs/knowledge-base.md, "Primers"): what a primer was written against (the
area's notes, the other notes it links and the experiments it names), the staleness warning
`kb.py check` gives when they change, and `kb.py stamp`. The block itself is stamp.py's."""

import re

from . import compat, index, stamp as stamp_mod
from .model import AREA_SLUGS, PRIMER_KEYS

_CODE_RE = stamp_mod.CODE_RE

# A primer's prose (everything but its frontmatter and written-against block) over this many
# lines gets a warning: a primer is an orientation, read before the notes, not a survey.
MAX_PRIMER_LINES = 120
JOINED = "joined the area or was linked"
LEFT = "is no longer in the area or linked"

prose = stamp_mod.prose


def area_notes(repo, slug):
    """The notes in the area `slug`: area or area2 is `slug`, by id."""
    primary, secondary = index.area_notes(repo, slug)
    return sorted(primary + secondary, key=lambda n: n.id)


def covered(repo, primer):
    """What the primer is written against: ([notes], [experiment ids]), each sorted by id. The
    notes are the area's plus every other note the primer links; the experiments are those
    the prose names in `code` (an experiment id)."""
    notes = {n.id: n for n in area_notes(repo, primer.file_id)}
    for pid, note in stamp_mod.linked_notes(repo, primer).items():
        notes.setdefault(pid, note)
    return [notes[k] for k in sorted(notes)], stamp_mod.named_experiments(repo, primer)


def pending(repo, primer):
    """[(line, message)]: what changed since the primer was stamped (stamp.pending)."""
    notes, exps = covered(repo, primer)
    return stamp_mod.pending(repo, primer, notes, exps, JOINED, LEFT)


def _check_markup(checker, primer):
    """Warnings for what kb.py browse wouldn't render, too wide a table and text after the block."""
    for n, text in prose(primer):
        bare = _CODE_RE.sub("", text)
        if "**" in bare or "__" in bare or "](" in bare:
            checker.warn(primer.path, n, "markup kb.py browse doesn't render (`**`/`__` emphasis "
                         "or a markdown link); use plain text, `code` or [[links]] (KB Primers)")
        for m in re.finditer(r"[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9-]+", bare):
            if m.group(0) in checker.repo.experiments:
                checker.warn(primer.path, n, "experiment %s is named outside `code`, so its results "
                             "are not tracked; put it in a code span (KB Primers)" % m.group(0))
    compat.check_widths(checker, primer.path, prose(primer), "KB Primers")
    if primer.basis_lines is not None:
        for i in range(primer.basis_lines[1], len(primer.lines)):
            if primer.lines[i].strip():
                checker.warn(primer.path, i + 1, "text after the written-against block is ignored; "
                             "the block ends the file (KB Primers)")
                break


def check(checker, primer):
    """The primer rules of `kb.py check`: errors for its format, warnings when it is stale."""
    p, fm = primer.path, primer.fm
    if fm.end:
        primer.check_keys(PRIMER_KEYS)
    checker.issues.extend(primer.issues)
    slug = primer.file_id
    if slug not in AREA_SLUGS:
        checker.error(p, 0, "a primer's file name is an area slug, not %r (KB Primers)" % slug)
        return
    if fm.end:
        if fm.get("id") != slug:
            checker.error(p, fm.lines.get("id", 1), "id %r does not equal the file name %s"
                          % (fm.get("id"), slug))
        if not fm.get("title"):
            checker.error(p, fm.lines.get("title", 1), "title is empty")
        from .model import valid_date
        if not valid_date(fm.get("updated")):
            checker.error(p, fm.lines.get("updated", 1), "updated is not a YYYY-MM-DD date")
    if primer.title is None:
        checker.error(p, fm.end + 1 if fm.end else 1, "missing `# <title>` heading")
    checker._check_links(primer)
    _check_markup(checker, primer)
    if primer.prose_lines() > MAX_PRIMER_LINES:
        checker.warn(p, 0, "primer has %d lines of prose; keep it within %d (KB Primers)"
                     % (primer.prose_lines(), MAX_PRIMER_LINES))
    if primer.basis is None:
        if primer.basis_lines is None:
            checker.error(p, 0, "no written-against block; run kb.py stamp %s (KB Primers)" % slug)
        return
    hint = "; update the primer if it needs it, then run kb.py stamp %s (KB Primers)" % slug
    for line, message in pending(checker.repo, primer):
        checker.warn(p, line, "stale: %s%s" % (message, hint))


def stamp(repo, slug):
    """Records what kb/primers/<slug>.md is written against as it is now, replacing its block
    or appending one. Returns (path, [the pending changes it cleared]), or raises ValueError."""
    primer = repo.primers.get(slug)
    if slug not in AREA_SLUGS:
        raise ValueError("%r is not an area slug" % slug)
    if primer is None:
        raise ValueError("no primer kb/primers/%s.md; kb.py new primer %s writes one" % (slug, slug))
    cleared = [m for _, m in pending(repo, primer)]
    notes, exps = covered(repo, primer)
    stamp_mod.write(repo, primer, stamp_mod.block_lines(repo, notes, exps))
    return primer.path, cleared
