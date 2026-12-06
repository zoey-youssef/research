"""The Method outline (docs/knowledge-base.md, "Method outline"): the five `###` headings a
note's `## Method` holds when the note was read on or after the cut-over date."""

import re

from .model import valid_date

# Notes whose `read` date is on or after this carry the outline; older notes are not
# backfilled. A rule is in force from the day its check exists.
METHOD_OUTLINE_FROM = "2026-12-06"
HEADINGS = ("Setup", "Architecture and sizes", "Objective", "Training and compute", "Design choices")
# A line that is still the template's placeholder, `<...>`, alone or as a list item.
_PLACEHOLDER_RE = re.compile(r"^(?:- )?<[^<>]*>\.?$")


def required(note):
    """Whether the note must carry the outline: it isn't `skimmed`, and its `read` date is on
    or after the cut-over. A `read` value that isn't a date (the template's placeholder)
    counts as after it, so a fresh note fails until it is filled."""
    if note.status == "skimmed":
        return False
    read = note.fm.get("read")
    return not valid_date(read) or read >= METHOD_OUTLINE_FROM


def problems(note):
    """[(line, message)] for the outline of the note's `## Method`, whatever its date."""
    section = note.section("Method")
    if section is None:
        return []  # the missing section is check_sections' error
    found = []  # (name, heading line, filled)
    in_fence = False
    for n, text in section.body:
        if text.startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence and text.startswith("### "):
            found.append([text[4:].strip(), n, False])
            continue
        s = text.strip()
        if found and s and not (s.startswith("<!--") and s.endswith("-->")) and not _PLACEHOLDER_RE.match(s):
            found[-1][2] = True
    out = []
    names = [f[0] for f in found]
    missing = [h for h in HEADINGS if h not in names]
    if missing:
        out.append((section.line, "## Method misses %s (KB Method outline)"
                    % ", ".join("### " + m for m in missing)))
    for h in HEADINGS:
        if names.count(h) > 1:
            out.append((found[names.index(h)][1], "duplicate heading ### %s" % h))
    positions = [names.index(h) for h in HEADINGS if h in names]
    if positions != sorted(positions):
        out.append((section.line, "## Method's headings are out of order: expected %s (KB Method outline)"
                    % ", ".join(HEADINGS)))
    for name, line, filled in found:
        if name in HEADINGS and not filled:
            out.append((line, "### %s is empty or still the template's placeholder; write its content, "
                        "`- none` or `- not stated` (KB Method outline)" % name))
    return out


def check(checker, note):
    if not required(note):
        return
    for line, message in problems(note):
        checker.error(note.path, line, message)
