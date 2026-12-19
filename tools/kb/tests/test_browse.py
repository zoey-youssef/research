import io
import os
import re
import tempfile
import shutil
from contextlib import redirect_stderr

from kb import browse, claims, cli, compat, corpus
from kb.repo import Repo
from kb.tests import fixtures
from kb.tests.helpers import RepoTest

IDS = ("example2000jittered", "sample1999grid", "sample2001hashing")


class BrowseBase(RepoTest):
    def setUp(self):
        super().setUp()
        self.out_dir = tempfile.mkdtemp(prefix="kbbrowse-")
        self.addCleanup(shutil.rmtree, self.out_dir)

    def browse(self):
        path = os.path.join(self.out_dir, "kb.html")
        out = io.StringIO()
        self.assertEqual(cli.main(["browse", "--out", path], root=self.root, out=out), 0)
        self.assertEqual(out.getvalue(), path + "\n")
        with open(path, encoding="utf-8") as f:
            return f.read()

    def assertHas(self, fragment, page):
        self.assertTrue(fragment in page, "not in the page: %r" % fragment)

    def assertLacks(self, fragment, page):
        self.assertFalse(fragment in page, "in the page: %r" % fragment)


class BrowseTest(BrowseBase):

    def test_runs_and_holds_every_note(self):
        self.edit("kb/papers/sample2001hashing.md", "- C2: Every pair", "- C2: As [[sample1999grid#C2]], `[[x]]`, every pair")
        page = self.browse()
        self.assertTrue(page.startswith("<!doctype html>"))
        for paper_id in IDS:
            self.assertHas('id="p-%s"' % paper_id, page)
        self.assertLacks("p-_example", page)
        self.assertHas('id="c-example2000jittered-C4"', page)
        self.assertHas('id="a-sample1999grid-A2"', page)
        # Related and inline links point within the page.
        self.assertHas('extends <a href="#p-sample1999grid">sample1999grid</a>: replaces', page)
        self.assertHas('<a href="#c-sample1999grid-C2">sample1999grid#C2</a>, <code>[[x]]</code>, every', page)
        self.assertHas('[<a href="#a-example2000jittered-A2">A2</a>, <a href="#a-example2000jittered-A3">A3</a>]', page)
        self.assertHas('<section class="group" id="area-graphics" data-group="graphics"><h2>Graphics and neural '
                      'rendering <span class="count" data-total="3">3</span>', page)
        self.assertHas('<span class="why">withdrawn: the paper reports', page)
        # Every in-page link resolves to an id in the page.
        ids = set(re.findall(r' id="([^"]+)"', page))
        targets = set(re.findall(r'href="#([^"]+)"', page))
        self.assertEqual(targets - ids, set())

    def test_deterministic(self):
        self.write("experiments/%s/plan.md" % fixtures.EXP, fixtures.plan())
        self.write("experiments/%s/results.json" % fixtures.EXP, fixtures.results())
        first = self.browse()
        self.assertEqual(first, self.browse())
        self.assertEqual(first, browse.render(Repo(self.root)))

    def test_experiments_and_verdicts(self):
        self.write("experiments/%s/plan.md" % fixtures.EXP, fixtures.plan())
        page = self.browse()
        self.assertHas('<div class="exp" id="e-%s">' % fixtures.EXP, page)
        self.assertHas('<a class="chip v-planned" href="#e-%s">%s: planned</a>' % (fixtures.EXP, fixtures.EXP), page)
        self.write("experiments/%s/results.json" % fixtures.EXP, fixtures.results(verdict="supports"))
        page = self.browse()
        self.assertHas('<a class="chip v-supports" href="#e-%s">%s: supports</a>' % (fixtures.EXP, fixtures.EXP), page)
        self.assertHas('<li><a href="#c-example2000jittered-C1">example2000jittered#C1</a> '
                      '<span class="chip v-supports">supports</span></li>', page)
        self.assertHas("run 2026-01-03 · exploratory", page)

    def test_escapes_note_text(self):
        note = "kb/papers/sample1999grid.md"
        self.edit(note, "## TL;DR\n\n", "## TL;DR\n\n<script>alert(1)</script> & \"q\" `<b>` ")
        self.edit(note, "- C1: Run time", "- C1: <img src=x onerror=alert(2)> Run time")
        self.edit(note, 'title: "Jittered Grids', 'title: "<i>Grids</i> Jittered Grids')
        page = self.browse()
        self.assertLacks("<script>alert", page)
        self.assertLacks("<img", page)
        self.assertLacks("<i>Grids", page)
        self.assertLacks("<b>", page)
        self.assertHas("&lt;script&gt;alert(1)&lt;/script&gt; &amp; &quot;q&quot; <code>&lt;b&gt;</code>", page)
        self.assertHas("&lt;img src=x onerror=alert(2)&gt; Run time", page)
        self.assertHas("&lt;i&gt;Grids&lt;/i&gt;", page)
        self.assertEqual(page.count("<script>"), 1)  # the page's own

    def test_no_external_urls_but_the_notes(self):
        self.edit("kb/papers/sample2001hashing.md", "url: https://example.org/papers/jittered-grids",
                  "url: https://example.org/hashing")
        self.edit("kb/papers/sample1999grid.md", "## Problem\n", "## Problem\n\nSee https://evil.example/x.\n")
        self.edit("kb/papers/sample1999grid.md", "- C1: Run time", "- C1: See http://evil.example/y. Run time")
        page = self.browse()
        urls = set(re.findall(r"(?:https?:)?//[^\s\"'<>)]+", page))
        self.assertHas("https://example.org/hashing", urls)
        allowed = {"https://example.org/papers/jittered-grids", "https://example.org/hashing"}
        # Claim text is shown as text, never as a link.
        self.assertEqual(urls - allowed, {"http://evil.example/y."})
        self.assertHas("See http://evil.example/y. Run time", page)
        self.assertLacks('href="http://evil', page)
        hrefs = set(re.findall(r'(?:href|src|action)="([^"#][^"]*)"', page))
        self.assertEqual(hrefs, allowed)
        for marker in ("<link", "<iframe", "<img", "@import", "url(", " src="):
            self.assertLacks(marker, page)

    def test_primer_in_the_start_section(self):
        self.write("kb/primers/graphics.md", """---
id: graphics
title: "Graphics: a primer"
updated: 2026-01-05
---

# Graphics: a primer

<!-- A note to the author,
over two lines. -->

## Key ideas

Grids make sampling
fast ([[example2000jittered#C1]]) with `cells`.

- First point, wrapped
  onto a second line.
- Second <point>.
""")
        self.assertEqual(cli.main(["stamp", "graphics"], root=self.root, out=io.StringIO()), 0)
        page = self.browse()
        start = page.split('<section id="start"><h2>Start here</h2>', 1)[1].split("</section>", 1)[0]
        primer = start.split('<details class="primer" id="primer-graphics">', 1)[1].split("</details>", 1)[0]
        self.assertLess(page.index('id="start"'), page.index('<details id="papers">'))
        self.assertIn('<span class="title">Graphics: a primer</span><span class="sub">The area in plain language; '
                      'read it first.</span><span class="areas">Graphics and neural rendering</span></summary>', primer)
        self.assertIn("<h3>Key ideas</h3><p>Grids make sampling fast (<a href=\"#c-example2000jittered-C1\">"
                      "example2000jittered#C1</a>) with <code>cells</code>.</p>", primer)
        self.assertIn("<ul><li>First point, wrapped onto a second line.</li><li>Second &lt;point&gt;.</li></ul>",
                      primer)
        for absent in ("note to the author", "written-against", "# Graphics"):
            self.assertNotIn(absent, primer)
        # Areas without a primer render no block.
        self.assertEqual(page.count('<details class="primer"'), 1)

    def test_tables_in_a_primer(self):
        self.write("kb/primers/graphics.md", """---
id: graphics
title: "Graphics: a primer"
updated: 2026-01-05
---

# Graphics: a primer

## Key ideas

### Samplers

- A list before the table.
| Sampler | Claim |
|---|---|
| `a\\|b` grid | [[example2000jittered#C1]] |
| **plain** | a much longer cell, so that its column gets the wider class |

After the table.
""")
        self.assertEqual(cli.main(["stamp", "graphics"], root=self.root, out=io.StringIO()), 0)
        page = self.browse()
        primer = page.split('id="primer-graphics">', 1)[1].split("</details>", 1)[0]
        # The link is the one prose gets; `**` stays text, as in the rest of a primer.
        self.assertIn('<h3>Key ideas</h3><h4>Samplers</h4><ul><li>A list before the table.</li></ul>'
                      '<div class="table" role="region" tabindex="0" aria-label="Table: Samplers"><table>'
                      '<thead><tr><th>Sampler</th><th class="w">Claim</th></tr></thead><tbody>'
                      '<tr><td><code>a|b</code> grid</td><td class="w"><a href="#c-example2000jittered-C1">'
                      'example2000jittered#C1</a></td></tr><tr><td>**plain**</td><td class="w">a much longer cell, '
                      'so that its column gets the wider class</td></tr></tbody></table></div>'
                      '<p>After the table.</p>', primer)
        self.assertHas('id="c-example2000jittered-C1"', page)

    def test_subheadings_in_a_primer(self):
        self.write("kb/primers/graphics.md", "---\nid: graphics\ntitle: Graphics\nupdated: 2026-01-05\n---\n\n"
                                             "# Graphics\n\n## Key ideas\n\n### Samplers\n\nGrids.\n")
        page = self.browse()
        self.assertHas("<h3>Key ideas</h3><h4>Samplers</h4><p>Grids.</p>", page)
        # Styled as a heading, as on a question page, not as a note's small section label.
        self.assertHas("details.primer .body h4,details.topic .body h4,details.question .body h4{text-transform:none;", page)

    def test_reading_first_layout(self):
        self.edit("kb/papers/sample1999grid.md", "area: graphics\n", "area: memory\n")
        page = self.browse()
        main = page.split("<main>", 1)[1]
        # No primer or question page: no start section; then the areas, the papers, the experiments.
        self.assertLacks('id="start"', page)
        self.assertLess(main.index('<section id="areas">'), main.index('<details id="papers">'))
        self.assertLess(main.index('<details id="papers">'), main.index('<section id="experiments">'))
        # One pill per area with papers, in AREAS order, with its count of papers; each opens its group.
        self.assertHas('<ul class="arealist"><li><a href="#area-memory" data-area="memory">Memory and sequence '
                       'models<span>1</span></a></li><li><a href="#area-graphics" data-area="graphics">Graphics '
                       'and neural rendering<span>2</span></a></li></ul>', page)
        self.assertHas('<section class="group" id="area-memory" data-group="memory">', page)
        # The papers and every filter but the search are in one collapsed block; the header has the search.
        header = page.split("<header>", 1)[1].split("</header>", 1)[0]
        self.assertIn('<input id="q" type="search"', header)
        self.assertNotIn("<select", header)
        papers = main.split('<details id="papers">', 1)[1].split("</details>\n", 1)[0]
        self.assertTrue(papers.startswith("<summary>All 3 papers<"), papers[:40])
        for control in ('<select id="area"', '<select id="tag"', '<select id="status"', '<button id="reset"'):
            self.assertIn(control, papers)
        self.assertEqual(papers.count('<details id="p-'), 3)
        self.assertLacks("<details open", page)
        self.assertLacks("<details id=\"papers\" open", page)
        # The script opens the papers on a search or filter, and an area pill sets the filter.
        self.assertHas("if(filtered)box.open=true;", page)
        self.assertHas("if(a&&a.dataset.area){area.value=a.dataset.area;apply();}", page)
        # A pill's link, a hash change and a page loaded with a hash reveal the target, opening
        # every <details> around it (#papers included).
        self.assertHas("if(a)setTimeout(function(){reveal(", page)
        self.assertHas("window.addEventListener('hashchange',function(){reveal(", page)
        self.assertHas("if(location.hash)reveal(", page)

    def test_controls_and_filter_agree_when_the_page_is_shown(self):
        # The browser must not restore a control behind the script's back, and the page filters
        # again by the controls whenever it is shown.
        page = self.browse()
        controls = re.findall(r"<(?:input|select)\b[^>]*>", page)
        self.assertEqual([re.search(r'id="(\w+)"', c).group(1) for c in controls],
                         ["q", "area", "area2", "tag", "status"])
        for control in controls:
            self.assertIn('autocomplete="off"', control)
        self.assertHas("window.addEventListener('pageshow',apply);", page)

    def test_count_line_names_the_filters_and_clears_them(self):
        page = self.browse()
        # Empty without a filter, so the line is hidden.
        self.assertHas("shown.textContent=filtered?n+' of '+papers.length+' papers match · '+active():'';", page)
        self.assertHas("clear.hidden=!filtered;", page)
        for part in ("'search: '+text", "'area: '+chosen(area)", "'tag: '+chosen(tag)", "'status: '+chosen(status)"):
            self.assertHas("out.push(%s" % part, page)
        # An option's count is left out of the name.
        self.assertHas(r"replace(/ \(\d+\)$/,'')", page)
        # The button is fixed markup outside the live region: replacing it during a tap would
        # lose the click, and inside the region its label would be read out.
        self.assertHas('<p id="shown" class="muted" aria-live="polite"></p>'
                       '<button type="button" id="clear" hidden>clear</button>', page)
        # A keyboard activation moves focus to the search box, as the button is then hidden.
        self.assertHas("clear.addEventListener('click',function(e){reset();if(!e.detail)q.focus();});", page)

    def test_pill_counts_as_the_area_filter(self):
        # A pill counts the papers its filter shows: `area` or `area2`, as the area <option>.
        self.edit("kb/papers/sample1999grid.md", "area: graphics\narea2:", "area: memory\narea2: graphics")
        self.edit("kb/papers/sample2001hashing.md", "area: graphics\narea2:", "area: graphics\narea2: memory")
        page = self.browse()
        self.assertHas('data-area="memory">Memory and sequence models<span>2</span></a>', page)
        self.assertHas('data-area="graphics">Graphics and neural rendering<span>3</span></a>', page)
        self.assertHas('<option value="memory">Memory and sequence models (2)</option>', page)
        self.assertHas('<option value="graphics">Graphics and neural rendering (3)</option>', page)
        # The group's own count is its papers by `area`.
        self.assertHas('id="area-memory" data-group="memory"><h2>Memory and sequence models '
                       '<span class="count" data-total="1">1</span>', page)

    def test_unknown_area_papers_have_a_group_but_no_pill(self):
        self.edit("kb/papers/sample1999grid.md", "area: graphics\n", "area: nowhere\n")
        page = self.browse()
        self.assertHas('<section class="group" data-group=""><h2>', page)
        self.assertLacks('data-area="nowhere"><', page)
        self.assertLacks('href="#area-"', page)

    def test_out_is_required(self):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as e:
            cli.main(["browse"], root=self.root, out=io.StringIO())
        self.assertEqual(e.exception.code, 2)

    def test_unwritable_out(self):
        err = io.StringIO()
        with redirect_stderr(err):
            code = cli.main(["browse", "--out", os.path.join(self.out_dir, "no", "kb.html")], root=self.root,
                            out=io.StringIO())
        self.assertEqual(code, 1)
        self.assertIn("kb.py browse:", err.getvalue())


EVIDENCE = """<!-- Built from `kb.py claims`. -->

### What the run time rests on

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[example2000jittered#C1]] | **Linear** in the number of cells, as `a\\|b` shows | [[example2000jittered#A2]] | read | - |
| [[sample1999grid#C2]] | A grid cell \\| once | none | read | - |

A paragraph after the table,
over two lines.

- A list item, wrapped
  onto a second line."""


class QuestionBrowseTest(BrowseBase):
    """Question pages in browse (docs/knowledge-base.md, "Questions")."""

    def setUp(self):
        super().setUp()
        self.write(fixtures.QUESTION_PATH, fixtures.question(EVIDENCE).replace(
            "areas: [graphics]", "areas: [graphics, rl-algorithms, memory]"))
        self.assertEqual(cli.main(["stamp", fixtures.QUESTION_ID], root=self.root, out=io.StringIO()), 0)

    def question(self, page):
        anchor = 'id="q-%s"' % fixtures.QUESTION_ID
        return page.split(anchor, 1)[1].split("</div></details>", 1)[0]

    def test_once_in_the_start_section_after_the_primers(self):
        self.edit("kb/papers/sample1999grid.md", "area: graphics\n", "area: rl-algorithms\n")
        self.write("kb/primers/graphics.md", "---\nid: graphics\ntitle: Graphics\nupdated: 2026-01-05\n---\n\n"
                                             "# Graphics\n\n## Key ideas\n\nGrids.\n")
        page = self.browse()
        start = page.split('<section id="start">', 1)[1].split("</section>", 1)[0]
        self.assertLess(start.index('<details class="primer"'), start.index('<details class="question"'))
        # Once, with one anchor, and its areas named in AREAS order (memory has no papers).
        self.assertIn('<details class="question" id="q-grid-sampling-speed"><summary>'
                      '<span class="title">How fast is grid sampling?</span><span class="sub">A research question, '
                      'answered from the claims.</span><span class="areas">Memory and sequence models · RL '
                      'algorithms and benchmarks · Graphics and neural rendering</span></summary>', start)
        self.assertEqual(page.count('<details class="question"'), 1)
        self.assertEqual(page.count('id="q-'), 1)
        # The area groups hold only papers.
        papers = page.split('<details id="papers">', 1)[1]
        self.assertNotIn('class="question"', papers)
        self.assertNotIn('class="primer"', papers)
        self.assertLacks("<details open", page)

    def test_primers_in_areas_order_then_questions_by_id(self):
        for slug in ("graphics", "memory"):
            self.write("kb/primers/%s.md" % slug, "---\nid: %s\ntitle: P %s\nupdated: 2026-01-05\n---\n\n"
                                                  "# P\n\n## Key ideas\n\nText.\n" % (slug, slug))
        self.write("kb/questions/a-first.md", fixtures.question(EVIDENCE).replace(
            "id: %s" % fixtures.QUESTION_ID, "id: a-first"))
        start = self.browse().split('<section id="start">', 1)[1].split("</section>", 1)[0]
        ids = re.findall(r'<details class="\w+" id="([^"]+)"', start)
        self.assertEqual(ids, ["primer-memory", "primer-graphics", "q-a-first", "q-grid-sampling-speed"])

    def test_sections_tables_and_links(self):
        page = self.browse()
        q = self.question(page)
        self.assertIn("<h3>Question</h3><p>How does a grid sampler&#x27;s run time grow", q)
        self.assertIn("<h3>Evidence</h3><h4>What the run time rests on</h4>", q)
        self.assertIn('<div class="table" role="region" tabindex="0" aria-label="Table: What the run time rests on">'
                      '<table><thead><tr><th>Claim</th><th class="w">Says</th><th>Assumptions</th><th>Status</th>'
                      '<th>Verdict</th></tr></thead><tbody><tr><td><a href="#c-example2000jittered-C1">'
                      'example2000jittered#C1</a></td><td class="w"><strong>Linear</strong> in the number of cells, '
                      'as <code>a|b</code> shows</td>', q)
        self.assertIn("<td class=\"w\">A grid cell | once</td><td>none</td>", q)
        self.assertNotIn("\\|", q)
        self.assertIn("</table></div><p>A paragraph after the table, over two lines.</p>"
                      "<ul><li>A list item, wrapped onto a second line.</li></ul>", q)
        self.assertIn("<h3>Gaps</h3><ul><li>paper: a result for more than two dimensions.</li></ul>", q)
        for absent in ("kb.py claims", "written-against", "# How fast", "query &quot;", "|---"):
            self.assertNotIn(absent, q)
        # Claim links jump within the page: every in-page link resolves.
        ids = set(re.findall(r' id="([^"]+)"', page))
        self.assertEqual(set(re.findall(r'href="#([^"]+)"', page)) - ids, set())
        # A link inside a collapsed block opens every block around its target.
        self.assertIn("for(var d=el.closest('details');d;", page)

    def test_tables_scroll_inside_their_wrapper(self):
        # On a phone a wide table scrolls within its own box, so the page never scrolls sideways.
        page = self.browse()
        self.assertEqual(page.count("<table>"), 1)
        self.assertEqual(len(re.findall(r'<div class="table"[^>]*><table>', page)), 1)
        self.assertHas("</table></div>", page)
        self.assertRegex(page, r"\n\.table\{overflow-x:auto;")

    def test_tables_are_shaded_where_there_is_more_to_scroll_to(self):
        # CSS only: covers that scroll with the table (`local`) over shadows that stay (`scroll`).
        page = self.browse()
        rule = re.search(r"\n\.table\{[^}]*\}", page).group(0)
        for side, other in (("right", "left"), ("left", "right")):
            self.assertIn("linear-gradient(to %s,var(--card) 40%%,transparent) %s/40px 100%% no-repeat local"
                          % (side, other), rule)
            self.assertIn("linear-gradient(to %s,var(--more),transparent) %s/14px 100%% no-repeat scroll"
                          % (side, other), rule)
        # Both themes define the shadow, and the striped rows let it show through.
        self.assertEqual(len(re.findall(r"--more:rgba\(", page)), 2)
        self.assertEqual(len(re.findall(r"--stripe:rgba\(", page)), 2)
        self.assertHas(".table tbody tr:nth-child(even){background:var(--stripe)}", page)
        self.assertLacks("url(", page)

    def test_a_pasted_claims_table_with_a_pipe_in_code(self):
        # `kb.py claims` escapes every `|` of a claim, code spans included; the page shows `|`.
        self.edit("kb/papers/example2000jittered.md", "- C1: Run time is linear",
                  "- C1: Run time `T(n|k)` **is linear**")
        record = [r for r in corpus.records(Repo(self.root)) if r.id == "example2000jittered#C1"]
        table = "\n".join(claims.rows(record))
        self.assertIn("`T(n\\|k)`", table)
        self.write(fixtures.QUESTION_PATH, fixtures.question(table))
        q = self.question(self.browse())
        self.assertIn('<td class="w">Run time <code>T(n|k)</code> <strong>is linear</strong>', q)
        self.assertNotIn("\\|", q)

    def test_pages_whose_areas_have_no_papers_still_show(self):
        self.write(fixtures.QUESTION_PATH, fixtures.question().replace("areas: [graphics]", "areas: [memory]"))
        page = self.browse()
        self.assertHas('<span class="areas">Memory and sequence models</span></summary>', page)
        self.assertEqual(page.count('id="q-grid-sampling-speed"'), 1)
        self.assertLacks("Other questions", page)
        self.assertLacks('data-area="memory"><', page)  # no pill for an area without papers

    def test_glossary_marks_question_pages(self):
        self.write("kb/glossary.md", "# Glossary\n\n## Terms\n\n- grid cell | cell: a square of the grid\n")
        q = self.question(self.browse())
        self.assertEqual(q.count('<abbr title="a square of the grid">'), 1)  # first occurrence only
        self.assertIn('<abbr title="a square of the grid">cells</abbr>', q)

    def test_same_tree_same_bytes_and_no_network(self):
        first = self.browse()
        self.assertEqual(first, self.browse())
        hrefs = set(re.findall(r'(?:href|src|action)="([^"#][^"]*)"', first))
        self.assertEqual(hrefs, {"https://example.org/papers/jittered-grids"})


class TopicBrowseTest(BrowseBase):
    def setUp(self):
        super().setUp()
        self.write("kb/topics/sampling.md", fixtures.TOPIC)

    def topic(self, page):
        return page.split('<details class="topic" id="t-sampling">', 1)[1].split("</details>", 1)[0]

    def test_once_in_the_start_section_between_primers_and_questions(self):
        self.assertEqual(cli.main(["new", "primer", "graphics"], root=self.root, out=io.StringIO()), 0)
        self.write(fixtures.QUESTION_PATH, fixtures.question())
        self.write("kb/topics/another.md", fixtures.TOPIC.replace("id: sampling", "id: another"))
        page = self.browse()
        start = page.split('<section id="start">', 1)[1].split("</section>", 1)[0]
        self.assertEqual(re.findall(r'<details class="\w+" id="([^"]+)"', start),
                         ["primer-graphics", "t-another", "t-sampling", "q-" + fixtures.QUESTION_ID])
        self.assertEqual(page.count('id="t-sampling"'), 1)

    def test_alone_it_still_makes_the_start_section(self):
        topic = self.topic(self.browse())
        self.assertIn('<span class="title">Sampling</span>', topic)
        self.assertIn('Links <a href="#p-example2000jittered">example2000jittered</a>.', topic)
        self.assertIn("<h4>Compatibility: grid timing with spacing</h4>", topic)
        self.assertIn('<a href="#c-example2000jittered-C1">', topic)
        self.assertNotIn("updated:", topic)

    def test_numbered_lists_and_strong_text(self):
        self.edit("kb/topics/sampling.md", "Links [[example2000jittered]].", """Stages:
1. **First**, wrapped
   onto a second line.
2. Second.

- A bullet.

1. A new list.

A paragraph wrapped so that a line starts with
12. It is not a list, nor is
2019. A year.""")
        topic = self.topic(self.browse())
        self.assertIn("<p>Stages:</p><ol><li><strong>First</strong>, wrapped onto a second line.</li>"
                      "<li>Second.</li></ol><ul><li>A bullet.</li></ul><ol><li>A new list.</li></ol>"
                      "<p>A paragraph wrapped so that a line starts with 12. It is not a list, nor is "
                      "2019. A year.</p>", topic)

    def test_nested_lists(self):
        self.edit("kb/topics/sampling.md", "Links [[example2000jittered]].", """- **Main open problems:**
  1. extracting a typed state without
     access;
  2. alignment;
  3. a shared interface.
- Nearest results:
  - first, wrapped
    12. onto a second line;
    - deeper;
  - second.

- After a blank line.""")
        topic = self.topic(self.browse())
        self.assertIn("<ul><li><strong>Main open problems:</strong><ol><li>extracting a typed state without access;"
                      "</li><li>alignment;</li><li>a shared interface.</li></ol></li><li>Nearest results:<ul>"
                      "<li>first, wrapped 12. onto a second line;<ul><li>deeper;</li></ul></li><li>second.</li></ul>"
                      "</li><li>After a blank line.</li></ul>", topic)


class TableCellsTest(RepoTest):
    def test_cells(self):
        # Split on an unescaped `|` as compat.split_row does, code spans included; then `\|` is `|`.
        self.assertEqual(compat.table_cells("| a | `x|y` | b\\|c |"), ["a", "`x", "y`", "b|c"])
        self.assertEqual(compat.table_cells("| `x\\|y` | b |"), ["`x|y`", "b"])
        self.assertEqual(compat.table_cells("| a | b\\|"), ["a", "b|"])
        self.assertEqual(compat.table_cells("a | b"), ["a", "b"])
        self.assertEqual(compat.table_cells("| a | |"), ["a", ""])
