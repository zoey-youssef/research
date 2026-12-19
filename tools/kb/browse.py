"""`kb.py browse`: one self-contained HTML page for reading the knowledge base on a phone.

The page reads first: a "Start here" section with every primer, topic page and question page
once (primers and question pages with their areas), then one pill per area, then every paper,
with the filters, in one collapsed block. Everything is rendered here, in Python, so the page reads without JavaScript (the
block opens by tap like any `<details>`); the inline script only filters, searches, opens the
papers on a search, a filter or an area pill, opens the paper a link points to and shows a
glossary term's meaning on tap (on hover, the `<abbr title>` shows it without the script).
Nothing in the page loads from the network: the only URLs in it are the notes' own `url`
values. The output depends only on the tree (no dates, no git state), so the same tree gives
the same bytes. As a site (`--site`) the page also links each experiment's results page
(exppage.py).
"""

import html
import re

from . import compat, exppage, glossary, stamp as stamp_mod
from .index import UNKNOWN_AREA, has_results, plan_claims, tldr_text, verdict_of
from .model import AREAS, AREA_SLUGS, LINK_TARGET_RE, NONE, NOT_READ, STATUSES, join_items

# Inline markup the page renders: `code` and [[links]]; everything else is escaped text.
_INLINE_RE = re.compile(r"`([^`]*)`|\[\[([^\[\]]*)\]\]")
# Topic and question pages also render **strong** text. Code spans are matched whole, outside and inside
# the strong text, so that a `**` inside one stays code.
_STRONG_RE = re.compile(r"`[^`]*`|\*\*(?=\S)((?:`[^`]*`|[^`])+?)(?<=\S)\*\*")
# An item of a numbered list. One or two digits, so that a wrapped line starting with a year
# isn't taken for one.
_NUMBERED_RE = re.compile(r"^([0-9]{1,2})\. +(?=\S)")
_TABLE_RULE_RE = re.compile(r"^\|?\s*:?-+:?\s*(?:\|\s*:?-+:?\s*)*\|?$")
# A table column whose longest cell (as markdown) is longer than this many characters gets the
# wider class, so that on a narrow screen its text wraps in a readable width and the table
# scrolls sideways.
WIDE_CELL = 40


def esc(text):
    return html.escape(text, quote=True)


def _str(value):
    if isinstance(value, list):
        return ", ".join(value)
    return value if isinstance(value, str) else ""


def _list(value):
    if isinstance(value, list):
        return value
    return [value] if isinstance(value, str) and value else []


def paper_anchor(paper_id):
    return "p-" + paper_id


def item_anchor(paper_id, label):
    """The anchor of a claim (`C2`) or assumption (`A1`) of a paper."""
    return "%s-%s" % ("c" if label[0] == "C" else "a", paper_id) + "-" + label


def experiment_anchor(exp_id):
    return "e-" + exp_id


def question_anchor(question_id):
    """A question page shows once, in the start section."""
    return "q-" + question_id


def topic_anchor(topic_id):
    """A topic page shows once, in the start section."""
    return "t-" + topic_id


def area_anchor(slug):
    """An area's group of papers (the unknown-area group has no slug and no anchor)."""
    return "area-" + slug


class Page:
    """Renders one repository; `repo` is a loaded kb.repo.Repo. `results_pages` are the
    exppage.ExpPage objects to link: none when the page stands alone, without their files."""

    def __init__(self, repo, results_pages=()):
        self.repo = repo
        self.results_pages = results_pages
        self.papers = repo.papers()
        self.ids = {n.id for n in self.papers}
        self.glossary = glossary.load(repo.root)
        # full claim id -> [(experiment id, verdict or None when it has no results yet)]
        self.tests = {}
        for exp_id in sorted(repo.experiments):
            exp = repo.experiments[exp_id]
            for c in plan_claims(exp):
                v = verdict_of(exp, c) if has_results(exp) else None
                self.tests.setdefault(c, []).append((exp_id, v))

    # Text ------------------------------------------------------------------------------

    def link(self, target, label=None):
        """An in-page link to a note, claim or assumption, or the escaped text when the target
        isn't in the KB (check rejects that, but the page still renders)."""
        label = esc(target if label is None else label)
        m = LINK_TARGET_RE.match(target)
        if not m or m.group(1) not in self.ids:
            return label
        note = self.repo.note(m.group(1))
        if m.group(2):
            num = int(m.group(3))
            table = note.claims if m.group(2) == "C" else note.assumptions
            if num in table:
                return '<a href="#%s">%s</a>' % (esc(item_anchor(note.id, "%s%d" % (m.group(2), num))), label)
        return '<a href="#%s">%s</a>' % (esc(paper_anchor(note.id)), label)

    def matcher(self, note=None):
        """The glossary matcher for a note's text (None: the global entries), or None."""
        return self.glossary.matcher(note) if self.glossary is not None else None

    def gloss(self, text, matcher, seen):
        """Escaped plain text with each glossary name wrapped in <abbr>, the first time its
        entry occurs in the block (`seen` holds the entries already wrapped)."""
        if matcher is None:
            return esc(text)
        out = []
        pos = 0
        for start, end, entry in matcher.spans(text):
            if id(entry) in seen:
                continue
            seen.add(id(entry))
            out.append(esc(text[pos:start]))
            out.append('<abbr title="%s">%s</abbr>' % (esc(entry.meaning), esc(text[start:end])))
            pos = end
        out.append(esc(text[pos:]))
        return "".join(out)

    def inline(self, text, matcher=None, seen=None):
        """`code`, [[links]] and escaped text; with a glossary matcher, the text between them
        is glossed, sharing `seen` across the calls for one block."""
        seen = set() if seen is None else seen
        out = []
        pos = 0
        for m in _INLINE_RE.finditer(text):
            out.append(self.gloss(text[pos:m.start()], matcher, seen))
            if m.group(1) is not None:
                out.append("<code>%s</code>" % esc(m.group(1)))
            else:
                out.append(self.link(m.group(2)))
            pos = m.end()
        out.append(self.gloss(text[pos:], matcher, seen))
        return "".join(out)

    # Primers, topic pages and question pages --------------------------------------------

    def prose_blocks(self, page):
        """[(kind, text, indent)] of a primer's, topic page's or question page's prose: kind is
        "h" for a `##` heading, "sub" for a `###` or deeper one, "li" for an item of a bulleted
        list and "ol" for one of a numbered list (other indented lines continue the item), "p"
        for a paragraph and "tr" for a table row (a line starting with `|`). `indent` is the
        number of spaces before an item, which says what it is nested in, and 0 for the rest.
        The title heading, HTML comments and the written-against block are left out."""
        blocks = []

        def numbered(text, indent):
            """Whether the line starts a numbered item. As in GFM, under a line of text only
            "1." starts a list; another number needs a blank line or an item beside it."""
            if not _NUMBERED_RE.match(text):
                return False
            if text.startswith("1. ") or not blocks or blocks[-1] is None:
                return True
            for b in reversed(blocks):
                if b is None or b[0] not in ("li", "ol") or b[2] < indent:
                    return False
                if b[2] == indent:
                    return b[0] == "ol"
            return False

        for _, raw in compat.without_comments(stamp_mod.prose(page)):
            text = raw.strip()
            indent = len(raw) - len(raw.lstrip(" "))
            if not text or text.startswith("# "):
                blocks.append(None)
            elif text.startswith("###"):
                blocks.append(("sub", text.lstrip("#").strip(), 0))
            elif text.startswith("#"):
                blocks.append(("h", text.lstrip("#").strip(), 0))
            elif text.startswith("|"):
                blocks.append(("tr", text, 0))
            elif text.startswith("- "):
                blocks.append(("li", text[2:], indent))
            elif numbered(text, indent):
                blocks.append(("ol", _NUMBERED_RE.sub("", text), indent))
            elif blocks and blocks[-1] is not None and blocks[-1][0] != "tr" and (
                    indent or blocks[-1][0] == "p"):
                kind, before, at = blocks[-1]
                blocks[-1] = (kind, before + " " + text, at)
            else:
                blocks.append(("p", text, 0))
        return [b for b in blocks if b is not None]

    def list_html(self, items):
        """Nested lists from [(kind, indent, html)]: an item indented by two spaces or more
        beyond another goes inside it."""
        out, tag, i = [], None, 0
        while i < len(items):
            kind, indent, text = items[i]
            end = i + 1
            while end < len(items) and items[end][1] >= indent + 2:
                end += 1
            want = {"li": "ul", "ol": "ol"}[kind]
            if want != tag:
                out.append("</%s><%s>" % (tag, want) if tag else "<%s>" % want)
                tag = want
            out.append("<li>%s%s</li>" % (text, self.list_html(items[i + 1:end])))
            i = end
        return "".join(out) + ("</%s>" % tag if tag else "")

    def area_names(self, slugs):
        """The areas' names in AREAS order, then any unknown slugs as typed, sorted."""
        slugs = set(slugs)
        known = [name for slug, name in AREAS if slug in slugs]
        return known + sorted(slugs - set(AREA_SLUGS))

    def areas_line(self, slugs):
        return '<span class="areas">%s</span>' % esc(" · ".join(self.area_names(slugs)))

    def primer_html(self, primer):
        """The primer as a collapsed block in the start section, with its area's name."""
        title = primer.title or primer.id
        return ('<details class="primer" id="primer-%s"><summary><span class="title">%s</span>'
                '<span class="sub">The area in plain language; read it first.</span>%s</summary>'
                '<div class="body">%s</div></details>' % (
                    esc(primer.id), esc(title), self.areas_line([primer.id]),
                    self.body_html(primer, self.inline)))

    def strong(self, text, matcher, seen):
        """inline(), with `**text**` rendered as <strong> (topic and question pages)."""
        out, pos = [], 0
        for m in _STRONG_RE.finditer(text):
            if m.group(1) is None:
                continue
            out.append(self.inline(text[pos:m.start()], matcher, seen))
            out.append("<strong>%s</strong>" % self.inline(m.group(1), matcher, seen))
            pos = m.end()
        out.append(self.inline(text[pos:], matcher, seen))
        return "".join(out)

    def table_html(self, rows, label, text):
        """A markdown table: its first row is the header when a rule row (`|---|`) follows it.
        The table sits in a focusable region that scrolls sideways on a narrow screen.
        `text` renders a cell's markdown."""
        rows = [compat.table_cells(r) for r in rows]
        head = []
        if len(rows) > 1 and _TABLE_RULE_RE.match("|".join(rows[1])):
            head, rows = rows[0], rows[2:]
        width = max([len(head)] + [len(r) for r in rows])
        wide = [max([len(r[i]) for r in [head] + rows if i < len(r)] + [0]) > WIDE_CELL for i in range(width)]

        def cells(row, tag):
            return "".join("<%s%s>%s</%s>" % (tag, ' class="w"' if wide[i] else "", text(c), tag)
                           for i, c in enumerate(row))

        out = ['<div class="table" role="region" tabindex="0" aria-label="%s"><table>' % esc(label)]
        if head:
            out.append("<thead><tr>%s</tr></thead>" % cells(head, "th"))
        out.append("<tbody>%s</tbody></table></div>" % "".join("<tr>%s</tr>" % cells(r, "td") for r in rows))
        return "".join(out)

    def body_html(self, page, inline):
        """The body of a primer, topic page or question page: its `##` headings as h3, deeper
        ones as h4, lists, paragraphs and tables. `inline(text, matcher, seen)` renders the text in
        them."""
        matcher, seen = self.matcher(), set()
        out, items, rows = [], [], []
        heading = page.title or page.id

        def text_html(text):
            return inline(text, matcher, seen)

        def flush():
            if items:
                out.append(self.list_html(items))
                del items[:]
            if rows:
                out.append(self.table_html(rows, "Table: " + heading, text_html))
                del rows[:]

        for kind, text, indent in self.prose_blocks(page):
            if kind == "tr":
                if items:
                    flush()
                rows.append(text)
                continue
            if kind in ("li", "ol"):
                if rows:
                    flush()
                items.append((kind, indent, text_html(text)))
                continue
            flush()
            if kind in ("h", "sub"):
                heading = text
            tag = {"h": "h3", "sub": "h4"}.get(kind, "p")
            out.append("<%s>%s</%s>" % (tag, text_html(text), tag))
        flush()
        return "".join(out)

    def topic_html(self, topic):
        """A topic page as a collapsed block in the start section. Its frontmatter names no
        areas, so it shows none."""
        title = _str(topic.fm.get("title")) or topic.title or topic.id
        return ('<details class="topic" id="%s"><summary><span class="title">%s</span>'
                '<span class="sub">What the papers say about one topic, across areas.</span></summary>'
                '<div class="body">%s</div></details>' % (
                    esc(topic_anchor(topic.id)), esc(title), self.body_html(topic, self.strong)))

    def question_html(self, question):
        """A question page as a collapsed block in the start section, with its areas' names."""
        title = _str(question.fm.get("title")) or question.title or question.id
        return ('<details class="question" id="%s"><summary><span class="title">%s</span>'
                '<span class="sub">A research question, answered from the claims.</span>%s</summary>'
                '<div class="body">%s</div></details>' % (
                    esc(question_anchor(question.id)), esc(title),
                    self.areas_line(question.list_value("areas")),
                    self.body_html(question, self.strong)))

    def start_html(self):
        """Every primer (in AREAS order, then any other by id), every topic page and every
        question page (both by id), once each, whether or not their areas hold papers."""
        primers = self.repo.primers
        order = [slug for slug in AREA_SLUGS if slug in primers]
        order += sorted(set(primers) - set(order))
        cards = [self.primer_html(primers[k]) for k in order]
        cards += [self.topic_html(self.repo.topics[k]) for k in sorted(self.repo.topics)]
        cards += [self.question_html(self.repo.questions[k]) for k in sorted(self.repo.questions)]
        return '<section id="start"><h2>Start here</h2>%s</section>' % "".join(cards) if cards else ""

    # Papers ----------------------------------------------------------------------------

    def groups(self):
        """[(slug, name, notes)] in AREAS order, empty areas left out, then the notes whose
        area is missing or unknown."""
        by_area = {slug: [] for slug in AREA_SLUGS}
        unknown = []
        for note in self.papers:
            area = note.fm.get("area")
            (by_area[area] if isinstance(area, str) and area in by_area else unknown).append(note)
        out = [(slug, name, by_area[slug]) for slug, name in AREAS if by_area[slug]]
        if unknown:
            out.append(("", UNKNOWN_AREA, unknown))
        return out

    def section_items(self, note, name):
        """(items, marker): the section's items with their `- ` removed, or ([], "none" or
        "not read yet") when it holds only that marker."""
        s = note.section(name)
        if s is None:
            return [], None
        content = s.content()
        if len(content) == 1 and content[0][1].strip() in (NONE, NOT_READ):
            return [], content[0][1].strip()[2:]
        return [t.strip()[2:] if t.strip().startswith("- ") else t.strip() for _, t in join_items(content)], None

    def claim_html(self, note, claim, kind):
        g, seen = self.matcher(note), set()
        anchor = item_anchor(note.id, claim.label)
        cls = "item withdrawn" if claim.withdrawn else "item"
        out = ['<li id="%s" class="%s"><a class="cid" href="#%s">%s</a> ' % (
            esc(anchor), cls, esc(anchor), esc(claim.label))]
        if claim.withdrawn:
            out.append('<span class="why">withdrawn: %s</span> ' % self.inline(claim.why or "", g, seen))
        text = self.inline(claim.text.strip(), g, seen)
        out.append('<span class="s">%s</span>' % text if kind == "C" else text)
        if kind == "C" and claim.assumptions is not None:
            refs = [self.link("%s#A%d" % (note.id, a), "A%d" % a) for a in claim.assumptions]
            out.append(' <span class="alist">[%s]</span>' % ", ".join(refs))
        if claim.ref:
            out.append(' <span class="ref">(%s)</span>' % esc(claim.ref))
        if kind == "C":
            chips = []
            for exp_id, verdict in self.tests.get("%s#%s" % (note.id, claim.label), []):
                chips.append('<a class="chip v-%s" href="#%s">%s: %s</a>' % (
                    esc(verdict or "planned"), esc(experiment_anchor(exp_id)), esc(exp_id),
                    esc(verdict or "planned")))
            if chips:
                out.append('<span class="tests">%s</span>' % " ".join(chips))
        out.append("</li>")
        return "".join(out)

    def items_html(self, note, name, kind, table, order):
        _, marker = self.section_items(note, name)
        if marker is not None or not order:
            return '<p class="muted">%s</p>' % esc(marker or "none")
        return '<ul class="items">%s</ul>' % "".join(self.claim_html(note, table[k], kind) for k in order)

    def paper_html(self, note):
        fm = note.fm
        title = _str(fm.get("title")) or note.title or note.id
        area, area2 = _str(fm.get("area")), _str(fm.get("area2"))
        tags = _list(fm.get("tags"))
        status = _str(fm.get("status"))
        attrs = 'id="%s" class="paper" data-area="%s" data-area2="%s" data-tags="%s" data-status="%s"' % (
            esc(paper_anchor(note.id)), esc(area), esc(area2), esc(" ".join(tags)), esc(status))
        names = dict(AREAS)
        meta = [esc(_str(fm.get("authors"))), esc(_str(fm.get("venue")))]
        url = _str(fm.get("url"))
        if url.startswith("https://") or url.startswith("http://"):
            meta.append('<a href="%s" rel="noreferrer">paper</a>' % esc(url))
        arxiv = _str(fm.get("arxiv"))
        if arxiv:
            meta.append("arXiv " + esc(arxiv))
        areas = [esc(names.get(area, area))] + ([esc(names.get(area2, area2))] if area2 else [])
        related, marker = self.section_items(note, "Related")
        rel_html = ('<ul class="related">%s</ul>' % "".join(
            "<li>%s</li>" % self.inline(r, self.matcher(note)) for r in related)
                    if related else '<p class="muted">%s</p>' % esc(marker or "none"))
        return "".join([
            "<details %s>" % attrs,
            '<summary><span class="title s">%s</span>' % self.inline(title),
            '<span class="sub"><span class="s">%s</span> · %s · <span class="st st-%s">%s</span></span></summary>' % (
                esc(note.id), esc(_str(fm.get("year"))), esc(status), esc(status)),
            '<div class="body">',
            '<p class="meta">%s</p>' % " · ".join(m for m in meta if m),
            '<p class="meta">%s</p>' % " / ".join(areas),
            '<p class="tags">%s</p>' % " ".join(
                '<button type="button" class="tag s" data-tag="%s">%s</button>' % (esc(t), esc(t)) for t in tags),
            "<h4>TL;DR</h4><p class=\"s\">%s</p>" % self.inline(tldr_text(note), self.matcher(note)),
            "<h4>Claims</h4>", self.items_html(note, "Claims", "C", note.claims, note.claim_order),
            "<h4>Assumptions</h4>",
            self.items_html(note, "Assumptions", "A", note.assumptions, note.assumption_order),
            "<h4>Related</h4>", rel_html,
            "</div></details>",
        ])

    # Experiments -----------------------------------------------------------------------

    def results_page_html(self, page):
        """A results page's card, at the top of the experiments section."""
        return ('<a class="results-page" href="%s"><span class="title">%s</span><span class="sub">%s</span></a>' % (
            esc(exppage.page_href(page.exp.id)), esc(page.title), esc(page.summary)))

    def experiment_html(self, exp_id):
        exp = self.repo.experiments[exp_id]
        title = _str(exp.plan.fm.get("title")) if exp.plan is not None else ""
        sub = [esc(exp.status or "no plan")]
        if has_results(exp):
            sub.append("run " + esc(_str(exp.results.get("date"))))
            if exp.results.get("exploratory") is True:
                sub.append("exploratory")
        sub += ['<a href="%s">results page</a>' % esc(exppage.page_href(exp_id))
                for p in self.results_pages if p.exp.id == exp_id]
        rows = []
        for c in plan_claims(exp):
            v = verdict_of(exp, c) if has_results(exp) else None
            label = v or ("no verdict" if has_results(exp) else "planned")
            rows.append('<li>%s <span class="chip v-%s">%s</span></li>' % (
                self.link(c), esc(v or "planned"), esc(label)))
        return "".join([
            '<div class="exp" id="%s">' % esc(experiment_anchor(exp_id)),
            '<div class="title">%s</div>' % esc(exp_id),
            '<div>%s</div>' % self.inline(title, self.matcher()) if title else "",
            '<div class="sub">%s</div>' % " · ".join(sub),
            '<ul class="items">%s</ul>' % "".join(rows) if rows else '<p class="muted">no claims</p>',
            "</div>",
        ])

    # Page ------------------------------------------------------------------------------

    def options(self, values_counts, all_label):
        out = ['<option value="">%s</option>' % esc(all_label)]
        for value, label, count in values_counts:
            out.append('<option value="%s">%s (%d)</option>' % (esc(value), esc(label), count))
        return "".join(out)

    def render(self):
        area_counts = {}
        tag_counts = {}
        status_counts = {}
        for n in self.papers:
            for a in (_str(n.fm.get("area")), _str(n.fm.get("area2"))):
                if a:
                    area_counts[a] = area_counts.get(a, 0) + 1
            for t in _list(n.fm.get("tags")):
                tag_counts[t] = tag_counts.get(t, 0) + 1
            s = _str(n.fm.get("status"))
            status_counts[s] = status_counts.get(s, 0) + 1
        areas = [(slug, name, area_counts[slug]) for slug, name in AREAS if slug in area_counts]
        tags = [(t, t, tag_counts[t]) for t in sorted(tag_counts)]
        statuses = [(s, s, status_counts[s]) for s in STATUSES if s in status_counts]
        statuses += [(s, s or "(none)", status_counts[s]) for s in sorted(status_counts) if s not in STATUSES]

        groups, pills = [], []
        for slug, name, notes in self.groups():
            anchor = ' id="%s"' % esc(area_anchor(slug)) if slug else ""
            groups.append('<section class="group"%s data-group="%s"><h2>%s <span class="count" data-total="%d">%d</span></h2>%s</section>' % (
                anchor, esc(slug), esc(name), len(notes), len(notes), "".join(self.paper_html(n) for n in notes)))
            if slug:  # counted as the area filter counts: `area` or `area2`, as its <option>
                pills.append('<li><a href="#%s" data-area="%s">%s<span>%d</span></a></li>' % (
                    esc(area_anchor(slug)), esc(slug), esc(name), area_counts[slug]))
        exps = [self.experiment_html(e) for e in sorted(self.repo.experiments)]
        return TEMPLATE % {
            "css": CSS,
            "js": JS,
            "summary": "%d papers · %d experiments" % (len(self.papers), len(exps)),
            "start": self.start_html(),
            "pills": "".join(pills),
            "npapers": len(self.papers),
            "areas": self.options(areas, "All areas"),
            "tags": self.options(tags, "All tags"),
            "statuses": self.options(statuses, "Any status"),
            "groups": "".join(groups),
            "results_pages": "".join(self.results_page_html(p) for p in self.results_pages),
            "experiments": "".join(exps) or '<p class="muted">none</p>',
        }


def render(repo, results_pages=()):
    return Page(repo, results_pages).render()


def write_site(repo, site):
    """Writes the page as `site`/index.html with the results pages it links; returns what
    exppage.write_site does."""
    return exppage.write_site(repo, site, render(repo, exppage.pages(repo)))


TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>Knowledge base</title>
<style>%(css)s</style>
</head>
<body>
<header>
<h1>Knowledge base</h1>
<p class="muted">%(summary)s · <a href="#experiments">experiments</a></p>
<div class="controls">
<input id="q" type="search" placeholder="Search papers: id, title, TL;DR, tags, claims" aria-label="Search papers" autocomplete="off">
</div>
<div class="countline"><p id="shown" class="muted" aria-live="polite"></p><button type="button" id="clear" hidden>clear</button></div>
</header>
<main>
%(start)s
<section id="areas"><h2>Areas</h2><ul class="arealist">%(pills)s</ul></section>
<details id="papers"><summary>All %(npapers)d papers<span class="sub">Search above, or open to filter by area, tag and status.</span></summary>
<div class="controls">
<select id="area" aria-label="Area" autocomplete="off">%(areas)s</select>
<label class="check"><input id="area2" type="checkbox" checked autocomplete="off"> incl. area2</label>
<select id="tag" aria-label="Tag" autocomplete="off">%(tags)s</select>
<select id="status" aria-label="Status" autocomplete="off">%(statuses)s</select>
<button id="reset" type="button">Reset</button>
</div>
%(groups)s
</details>
<section id="experiments"><h2>Experiments</h2>%(results_pages)s%(experiments)s</section>
</main>
<div id="gloss" role="tooltip" hidden></div>
<script>%(js)s</script>
</body>
</html>
"""

# Light and dark palettes (dark follows the system setting); the start section reads in a serif.
CSS = """
:root{--bg:#fbfbfa;--fg:#1d1d1f;--muted:#6b6e76;--faint:#8b8e96;--line:#e3e3e0;--card:#fff;
--link:#1f5fbf;--accent:#1f5fbf;--t:#5b4a9e;--q:#a35f00;--ok:#1e7b34;--bad:#b3261e;--mid:#946200;
--chip:#ececea;--shadow:0 1px 2px rgba(0,0,0,.05);--stripe:rgba(60,60,20,.06);--more:rgba(0,0,0,.18)}
@media (prefers-color-scheme: dark){:root{--bg:#121316;--fg:#e7e7ea;--muted:#a0a3ab;--faint:#7c7f87;
--line:#2c2e34;--card:#1a1b1f;--link:#8ab4f8;--accent:#8ab4f8;--t:#b7a6f2;--q:#e8b35a;
--ok:#6fcf86;--bad:#f28b82;--mid:#e0b552;--chip:#26282e;--shadow:none;--stripe:rgba(0,0,0,.2);
--more:rgba(255,255,255,.16)}}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%;text-size-adjust:100%}
a{color:var(--link);text-underline-offset:2px;text-decoration-thickness:1px}
code{font:.88em/1 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;background:var(--chip);
padding:.1em .3em;border-radius:4px}
abbr[title]{text-decoration:underline dotted var(--faint);text-underline-offset:3px;cursor:help}
@media (hover:none){abbr[title]{cursor:pointer}}
#gloss{position:absolute;z-index:10;max-width:min(340px,calc(100vw - 24px));padding:8px 11px;
background:var(--card);color:var(--fg);border:1px solid var(--line);border-radius:8px;
box-shadow:0 4px 16px rgba(0,0,0,.18);font-size:.9em;line-height:1.45}
#gloss[hidden],section.group[hidden],details.paper[hidden]{display:none}
:target{outline:2px solid var(--accent);outline-offset:2px;border-radius:6px}
.v-supports,.st-verified{color:var(--ok)}
.v-contradicts{color:var(--bad)}
.v-inconclusive{color:var(--mid)}

body{margin:0 auto;max-width:46rem;padding:16px 16px 64px;background:var(--bg);color:var(--fg);
font:16px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",sans-serif;overflow-wrap:anywhere;font-feature-settings:"tnum" 0}
header{padding:8px 0 4px}
h1{font-size:1.5rem;line-height:1.2;margin:.25em 0 .15em;letter-spacing:-.01em}
header>.muted{margin:0 0 12px;font-size:.9rem}
h2{font-size:1.15rem;line-height:1.3;margin:2.2em 0 .6em;padding-bottom:.35em;
border-bottom:1px solid var(--line);display:flex;align-items:baseline;gap:.5em;letter-spacing:-.005em}
h2 .count{font-size:.75rem;font-weight:600;color:var(--muted);background:var(--chip);
padding:.1em .55em;border-radius:999px}
.muted,.sub,.ref,.meta{color:var(--muted)}
.controls{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.controls input[type=search]{grid-column:1/-1}
input,select,button{font:inherit;font-size:16px;color:inherit;background:var(--card);
border:1px solid var(--line);border-radius:10px;padding:9px 11px;min-width:0;min-height:44px}
input[type=search]{padding-left:12px}
button{cursor:pointer}
.check{display:flex;align-items:center;gap:8px;font-size:.92rem;color:var(--muted)}
.check input{min-height:0;width:18px;height:18px}
#shown{font-size:.9rem;margin:.6em 0 0}
#shown:empty{display:none}
.countline{display:flex;flex-wrap:wrap;align-items:center;column-gap:8px}
#clear{font-size:.9rem;min-height:36px;padding:3px 12px;margin-top:.6em;color:var(--link)}
details.paper,details.primer,details.topic,details.question,.exp{background:var(--card);border:1px solid var(--line);
border-radius:12px;margin:10px 0;box-shadow:var(--shadow)}
details.primer{border-left:4px solid var(--accent)}
details.topic{border-left:4px solid var(--t)}
details.question{border-left:4px solid var(--q)}
summary{cursor:pointer;padding:12px 14px;list-style:none;position:relative;padding-right:36px}
summary::-webkit-details-marker{display:none}
summary::after{content:"";position:absolute;right:16px;top:20px;width:7px;height:7px;
border-right:2px solid var(--faint);border-bottom:2px solid var(--faint);transform:rotate(45deg);
transition:transform .15s}
details[open]>summary::after{transform:rotate(-135deg);top:23px}
summary .title{display:block;font-weight:600;line-height:1.35}
summary .sub{display:block;font-size:.85rem;margin-top:.2em}
details[open]>summary{border-bottom:1px solid var(--line)}
.body{padding:6px 14px 14px}
.body p{margin:.55em 0}
.body h3{font-size:1.02rem;margin:1.3em 0 .35em}
.body h4{font-size:.75rem;font-weight:700;text-transform:uppercase;letter-spacing:.06em;
color:var(--muted);margin:1.3em 0 .35em}
details.primer .body h4,details.topic .body h4,details.question .body h4{text-transform:none;letter-spacing:0;font-size:.95rem;color:var(--fg)}
.body ul{margin:.3em 0;padding-left:1.2em}
.body ol{margin:.3em 0;padding-left:1.6em}
.body li{margin:.35em 0}
.meta{font-size:.88rem;margin:.25em 0}
.items li,.related li{margin:.5em 0}
.cid{font-weight:700;text-decoration:none;font-variant-numeric:tabular-nums;margin-right:3px}
.withdrawn{opacity:.6}
.why{font-style:italic}
.alist,.ref{font-size:.85em}
.chip,.tag{display:inline-block;font-size:.78rem;line-height:1.5;padding:1px 9px;border-radius:999px;
background:var(--chip);border:0;margin:3px 3px 0 0;text-decoration:none;color:var(--fg);min-height:0}
.tags{margin:.5em 0}
.tests{display:block}
.st{font-weight:600}
.table{overflow-x:auto;margin:.7em -14px;padding:0 14px;-webkit-overflow-scrolling:touch;
/* A shadow on each side with more to scroll to: the shadows stay at the box's edges, and a
card-coloured cover that scrolls with the table hides each one at that end of it. */
background:linear-gradient(to right,var(--card) 40%,transparent) left/40px 100% no-repeat local,
linear-gradient(to left,var(--card) 40%,transparent) right/40px 100% no-repeat local,
linear-gradient(to right,var(--more),transparent) left/14px 100% no-repeat scroll,
linear-gradient(to left,var(--more),transparent) right/14px 100% no-repeat scroll}
.table table{border-collapse:collapse;font-size:.88rem;line-height:1.45;overflow-wrap:normal}
.table th,.table td{padding:7px 10px;text-align:left;vertical-align:top;min-width:7em;
border-bottom:1px solid var(--line)}
.table th.w,.table td.w{min-width:16em}
.table thead th{font-size:.78rem;text-transform:uppercase;letter-spacing:.04em;color:var(--muted);
border-bottom:2px solid var(--line);background:none}
.table tbody tr:nth-child(even){background:var(--stripe)}
.exp{padding:12px 14px}
.exp .title{font-weight:600}
.exp .sub{font-size:.85rem}
a.results-page{display:block;padding:16px 18px;margin:12px 0;border-radius:14px;text-decoration:none;
background:#245b5b;color:#fff}
a.results-page .title{display:block;font-weight:600;font-size:1.15rem;line-height:1.3}
a.results-page .sub{display:block;margin-top:.35em;font-size:.9rem;color:#dcebe9}
#experiments h2{margin-top:2.6em}

header .controls{display:block}
header .controls #q{width:100%}
#start h2,#areas h2{border:0;margin:1.6em 0 .4em;font-size:.78rem;text-transform:uppercase;
letter-spacing:.07em;color:var(--muted)}
#start details.primer,#start details.topic,#start details.question{border:0;border-radius:14px;margin:12px 0;
box-shadow:0 1px 3px rgba(0,0,0,.07)}
#start details.primer{border-top:4px solid var(--accent)}
#start details.topic{border-top:4px solid var(--t)}
#start details.question{border-top:4px solid var(--q)}
#start summary{padding:16px 18px;padding-right:40px}
#start summary .title{font:600 1.22rem/1.3 Charter,"Bitstream Charter","Iowan Old Style",Georgia,"Noto Serif",serif;letter-spacing:-.005em}
#start summary .sub{font-size:.88rem}
#start summary .areas{display:block;font-size:.78rem;margin-top:.5em;color:var(--muted)}
#start .body{padding:8px 18px 20px;font:17.5px/1.62 Charter,"Bitstream Charter","Iowan Old Style",Georgia,"Noto Serif",serif;max-width:38em}
#start .body h3{font:700 1.05rem/1.3 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",sans-serif;margin:1.6em 0 .4em}
#start .body h4{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",sans-serif}
#start .table{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",sans-serif}
.arealist{list-style:none;padding:0;margin:0;display:flex;flex-wrap:wrap;gap:8px}
.arealist a{display:inline-block;padding:7px 12px;border:1px solid var(--line);border-radius:999px;
background:var(--card);text-decoration:none;color:var(--fg);font-size:.9rem}
.arealist a span{color:var(--muted);margin-left:.35em;font-variant-numeric:tabular-nums}
details#papers{margin-top:1.8em;border-top:1px solid var(--line)}
details#papers>summary{padding:16px 0;font-weight:600;font-size:1.02rem}
details#papers>summary::after{right:4px}
details#papers>summary .sub{font-weight:400}
details#papers[open]>summary{border:0}
#papers>.controls{margin-bottom:6px}
#papers h2{font-size:1.02rem}
"""

JS = """
(function(){
var q=document.getElementById('q'),area=document.getElementById('area'),area2=document.getElementById('area2'),
tag=document.getElementById('tag'),status=document.getElementById('status'),shown=document.getElementById('shown');
var papers=Array.prototype.slice.call(document.querySelectorAll('details.paper'));
// The search text: id, title, TL;DR, tags and claim text (the elements marked .s).
papers.forEach(function(p){p.s=Array.prototype.map.call(p.querySelectorAll('.s'),function(e){return e.textContent;}).join(' ').toLowerCase().replace(/\\s+/g,' ');});
var groups=Array.prototype.slice.call(document.querySelectorAll('section.group'));
var box=document.getElementById('papers');  // the collapsed block of papers and filters
// The count line names what filters it, since the filters may be out of sight, and clears it.
// The button stays outside the live region, so its label isn't read out with each update.
var clear=document.getElementById('clear');
function chosen(e){return e.options[e.selectedIndex].textContent.replace(/ \\(\\d+\\)$/,'');}
function active(){
  var out=[],text=q.value.trim();
  if(text)out.push('search: '+text);
  if(area.value)out.push('area: '+chosen(area)+(area2.checked?'':' (without area2)'));
  if(tag.value)out.push('tag: '+chosen(tag));
  if(status.value)out.push('status: '+chosen(status));
  return out.join(' · ');
}
function apply(){
  var terms=q.value.toLowerCase().split(/\\s+/).filter(Boolean),a=area.value,t=tag.value,s=status.value,n=0;
  var filtered=terms.length||a||t||s;
  papers.forEach(function(p){
    var ok=(!a||p.dataset.area===a||(area2.checked&&p.dataset.area2===a))&&
      (!t||(' '+p.dataset.tags+' ').indexOf(' '+t+' ')>=0)&&(!s||p.dataset.status===s)&&
      terms.every(function(w){return p.s.indexOf(w)>=0;});
    p.hidden=!ok;if(ok)n++;
  });
  groups.forEach(function(g){
    var c=g.querySelector('.count'),k=g.querySelectorAll('details.paper:not([hidden])').length;
    g.hidden=k===0;c.textContent=filtered?k+' / '+c.dataset.total:c.dataset.total;
  });
  shown.textContent=filtered?n+' of '+papers.length+' papers match · '+active():'';
  clear.hidden=!filtered;
  if(filtered)box.open=true;  // a search or a filter opens the papers
  hideGloss();
}
function reset(){q.value='';area.value='';tag.value='';status.value='';area2.checked=true;apply();}
function dec(h){try{return decodeURIComponent(h);}catch(e){return h;}}
function reveal(id){
  var el=id&&document.getElementById(id);if(!el)return;
  if(el.closest('[hidden]'))reset();
  for(var d=el.closest('details');d;d=d.parentElement&&d.parentElement.closest('details'))d.open=true;
  el.scrollIntoView({block:'start'});
}
[q,area,area2,tag,status].forEach(function(e){e.addEventListener('input',apply);e.addEventListener('change',apply);});
document.getElementById('reset').addEventListener('click',reset);
// Clearing hides the button. From the keyboard (a click with no pointer: detail 0), move focus
// to the search box so it isn't lost; a tap leaves it, so that no phone keyboard opens.
clear.addEventListener('click',function(e){reset();if(!e.detail)q.focus();});
// Glossary: a tap or click shows the meaning under the term. iOS Safari sends a tap on a
// term to this document listener only because of its cursor:pointer (the CSS above).
var gloss=document.getElementById('gloss'),glossFor=null;
function hideGloss(){gloss.hidden=true;glossFor=null;}
function showGloss(t){
  if(glossFor===t){hideGloss();return;}
  gloss.textContent='';var b=document.createElement('b');b.textContent=t.textContent;
  gloss.appendChild(b);gloss.appendChild(document.createTextNode(': '+t.title));
  gloss.hidden=false;glossFor=t;
  var r=t.getBoundingClientRect(),w=gloss.offsetWidth,max=document.documentElement.clientWidth-w-12;
  gloss.style.left=Math.max(12,Math.min(r.left+window.scrollX,max+window.scrollX))+'px';
  gloss.style.top=(r.bottom+window.scrollY+4)+'px';
}
document.addEventListener('keydown',function(e){if(e.key==='Escape')hideGloss();});
Array.prototype.forEach.call(document.querySelectorAll('details.paper,details.primer,details.topic,details.question,#papers'),function(p){p.addEventListener('toggle',function(){if(!p.open&&glossFor&&p.contains(glossFor))hideGloss();});});
document.addEventListener('click',function(e){
  var g=e.target.closest('abbr[title]');
  if(g){e.preventDefault();showGloss(g);return;}
  if(!e.target.closest('#gloss'))hideGloss();
  var b=e.target.closest('button.tag');
  if(b){tag.value=b.dataset.tag;apply();return;}
  var a=e.target.closest('a[href^="#"]');
  // An area pill sets the area filter; the link then opens the papers at that area's group.
  if(a&&a.dataset.area){area.value=a.dataset.area;apply();}
  if(a)setTimeout(function(){reveal(dec(a.getAttribute('href').slice(1)));},0);
});
window.addEventListener('hashchange',function(){reveal(dec(location.hash.slice(1)));});
// A browser may put back a control's value without an event (a page shown again from history):
// filter again by what the controls show.
window.addEventListener('pageshow',apply);
apply();
if(location.hash)reveal(dec(location.hash.slice(1)));
})();
"""
