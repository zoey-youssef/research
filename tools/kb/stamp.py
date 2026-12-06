"""The written-against block of a hand-written page (docs/knowledge-base.md, "Primers" and
"Questions"): the fingerprints of the notes and experiments a page was written against, what
changed since, and writing the block. The page type decides what a page covers (a primer: its
area's notes and the notes it links; a question page: the notes it links) and passes it in."""

import hashlib
import os
import re

from . import index
from .model import join_items
from .repo import read_text

CODE_RE = re.compile(r"`([^`]*)`")

# The note sections whose text is fingerprinted as a whole, with their keys.
WHOLE_SECTIONS = (("related", "Related"), ("limitations", "Limitations / open questions"))
LABELS = {"tldr": "TL;DR", "related": "Related", "limitations": "Limitations",
          "experiments": "experiments", "plan": "plan.md", "results": "results.json"}


def short_hash(text):
    return hashlib.sha256(" ".join(text.split()).encode("utf-8")).hexdigest()[:8]


def _section_text(note, name):
    s = note.section(name)
    return "\n".join(t.strip() for _, t in join_items(s.content())) if s is not None else ""


def prose(page):
    """[(line number, text)] of the page between its frontmatter and its block (or the end)."""
    end = (page.basis_lines[0] - 1) if page.basis_lines else len(page.lines)
    return [(i + 1, page.lines[i]) for i in range(page.fm.end, end)]


def named_experiments(repo, page):
    """The ids of the experiments the page's prose names in `code`, sorted."""
    exps = set()
    for _, text in prose(page):
        for m in CODE_RE.finditer(text):
            if m.group(1) in repo.experiments:
                exps.add(m.group(1))
    return sorted(exps)


def linked_notes(repo, page):
    """{id: note} for the real notes the page links."""
    notes = {}
    for _, _, pid, _, _ in page.links:
        note = repo.notes.get(pid)
        if note is not None and not note.is_example:
            notes.setdefault(pid, note)
    return notes


def fingerprint(repo, note):
    """[(key, value)] in a fixed order: the note's status and short hashes of its TL;DR,
    Related, Limitations, experiments block and each claim and assumption (prefixed with `x`
    when withdrawn)."""
    parts = [("status", note.status if isinstance(note.status, str) and note.status else "-"),
             ("tldr", short_hash(index.tldr_text(note)))]
    parts += [(key, short_hash(_section_text(note, name))) for key, name in WHOLE_SECTIONS]
    parts.append(("experiments", short_hash("\n".join(index.experiments_block(repo, note.id)))))
    for kind, section, table, order in (("C", "Claims", note.claims, note.claim_order),
                                        ("A", "Assumptions", note.assumptions, note.assumption_order)):
        s = note.section(section)
        joined = dict(join_items(s.content())) if s is not None else {}
        for num in order:
            item = table[num]
            value = short_hash(joined.get(item.line, item.text))
            parts.append(("%s%d" % (kind, num), ("x" + value) if item.withdrawn else value))
    return parts


def experiment_fingerprint(repo, exp_id):
    """[(key, value)]: the plan's status and short hashes of plan.md and results.json (`-` for
    a missing file)."""
    exp = repo.experiments[exp_id]
    status = exp.plan.fm.get("status") if exp.plan is not None else None
    parts = [("status", status if isinstance(status, str) and status else "-")]
    for key, name in (("plan", "plan.md"), ("results", "results.json")):
        path = repo.abspath(os.path.join(exp.dir, name))
        parts.append((key, short_hash(read_text(path)) if os.path.isfile(path) else "-"))
    return parts


def current(repo, notes, exps):
    """{id: {key: value}} for `notes` and the experiment ids `exps` as they are now."""
    out = {n.id: dict(fingerprint(repo, n)) for n in notes}
    out.update((e, dict(experiment_fingerprint(repo, e))) for e in exps)
    return out


def block_lines(repo, notes, exps, extra=()):
    """The written-against block's lines, markers included: the notes, the experiments, then
    the page type's `extra` lines (a question page's query lines)."""
    out = ["<!-- kb:written-against"]
    for note in notes:
        out.append(note.id + "".join(" %s=%s" % kv for kv in fingerprint(repo, note)))
    for exp_id in exps:
        out.append(exp_id + "".join(" %s=%s" % kv for kv in experiment_fingerprint(repo, exp_id)))
    out.extend(extra)
    out.append("-->")
    return out


def changes(recorded, current):
    """What changed in one note or experiment between two fingerprints ({key: value}), as
    phrases."""
    out = []
    if recorded.get("status") != current.get("status"):
        out.append("status %s -> %s" % (recorded.get("status", "?"), current.get("status", "?")))
    for key in ("tldr", "related", "limitations", "experiments", "plan", "results"):
        if recorded.get(key) != current.get(key):
            out.append("%s changed" % LABELS[key])
    items = [k for k in current if k[:1] in "CA" and k[1:].isdigit()]
    new = [k for k in items if k not in recorded]
    if new:
        out.append("new " + ", ".join(new))
    for k in items:
        if k in recorded and recorded[k] != current[k]:
            withdrawn = current[k].startswith("x") and not recorded[k].startswith("x")
            out.append("%s %s" % (k, "withdrawn" if withdrawn else "changed"))
    gone = [k for k in recorded if k[:1] in "CA" and k[1:].isdigit() and k not in current]
    if gone:
        out.append("no longer has " + ", ".join(gone))
    return out


def pending(repo, page, notes, exps, joined, left):
    """[(line, message)]: what changed since the page was stamped, one entry per note or
    experiment (the line is its block line, or the block's first for a new one). `joined` and
    `left` word a note or experiment the page started or stopped covering."""
    if page.basis is None:
        return []
    now = current(repo, notes, exps)
    out = []
    added = sorted(set(now) - set(page.basis))
    if added:
        out.append((page.basis_lines[0], "written before %s %s" % (", ".join(added), joined)))
    for key in sorted(page.basis):
        line, recorded = page.basis[key]
        if key not in now:
            out.append((line, "%s %s" % (key, left)))
            continue
        what = changes(recorded, now[key])
        if what:
            out.append((line, "%s: %s" % (key, "; ".join(what))))
    return out


def write(repo, page, block):
    """Replaces the page's block with `block` (or appends it) and writes the file."""
    if page.basis_lines is None and any(t.strip() == page.BEGIN for t in page.lines):
        raise ValueError("%s: the written-against block has no closing `-->` line" % page.path)
    lines = list(page.lines)
    if page.basis_lines is not None:
        begin, end = page.basis_lines
        lines[begin - 1:end] = block
    else:
        while lines and not lines[-1].strip():
            lines.pop()
        lines += [""] + block
    with open(repo.abspath(page.path), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

# TODO(K4): the page-type parameter beyond what primers and question pages need today (what a
# page covers, the two phrases of `pending`, the extra block lines): a per-type staleness
# wording, and the new-evidence comparison of a question page's query lines.
