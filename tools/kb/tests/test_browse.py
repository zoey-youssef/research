import io
import os
import re
import tempfile
import shutil
from contextlib import redirect_stderr

from kb import browse, claims, cli, corpus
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
        self.assertHas('<section class="group" data-group="graphics"><h2>Graphics and neural rendering '
                      '<span class="count" data-total="3">3</span>', page)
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

    def test_primer_under_its_area(self):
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
        group = page.split('data-group="graphics"', 1)[1].split("</section>", 1)[0]
        primer = group.split('<details class="primer" id="primer-graphics">', 1)[1].split("</details>", 1)[0]
        self.assertLess(group.index("primer-graphics"), group.index('class="paper"'))
        self.assertIn('<span class="title">Graphics: a primer</span>', primer)
        self.assertIn("<h3>Key ideas</h3><p>Grids make sampling fast (<a href=\"#c-example2000jittered-C1\">"
                      "example2000jittered#C1</a>) with <code>cells</code>.</p>", primer)
        self.assertIn("<ul><li>First point, wrapped onto a second line.</li><li>Second &lt;point&gt;.</li></ul>",
                      primer)
        for absent in ("note to the author", "written-against", "# Graphics"):
            self.assertNotIn(absent, primer)
        # Areas without a primer render no block.
        self.assertEqual(page.count('<details class="primer"'), 1)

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
    """K6: question pages in browse (docs/knowledge-base.md, "Questions")."""

    def setUp(self):
        super().setUp()
        self.write(fixtures.QUESTION_PATH, fixtures.question(EVIDENCE).replace(
            "areas: [graphics]", "areas: [graphics, rl-algorithms, memory]"))
        self.assertEqual(cli.main(["stamp", fixtures.QUESTION_ID], root=self.root, out=io.StringIO()), 0)

    def question(self, page, area):
        anchor = 'id="q-%s-%s"' % (area, fixtures.QUESTION_ID)
        return page.split(anchor, 1)[1].split("</div></details>", 1)[0]

    def test_under_each_area_after_the_primer_collapsed(self):
        self.edit("kb/papers/sample1999grid.md", "area: graphics\n", "area: rl-algorithms\n")
        self.write("kb/primers/graphics.md", "---\nid: graphics\ntitle: Graphics\nupdated: 2026-01-05\n---\n\n"
                                             "# Graphics\n\n## Key ideas\n\nGrids.\n")
        page = self.browse()
        group = page.split('data-group="graphics"', 1)[1].split("</section>", 1)[0]
        self.assertLess(group.index('<details class="primer"'), group.index('<details class="question"'))
        self.assertLess(group.index('<details class="question"'), group.index('<details id="p-'))
        self.assertHas('<details class="question" id="q-graphics-grid-sampling-speed"><summary>'
                       '<span class="title">How fast is grid sampling?</span>', page)
        self.assertHas('<details class="question" id="q-rl-algorithms-grid-sampling-speed"><summary>', page)
        # An area without papers has no group, as for a primer.
        self.assertLacks('id="q-memory-', page)
        self.assertEqual(page.count('<details class="question"'), 2)
        self.assertLacks("<details open", page)

    def test_sections_tables_and_links(self):
        page = self.browse()
        q = self.question(page, "graphics")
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

    def test_a_pasted_claims_table_with_a_pipe_in_code(self):
        # `kb.py claims` escapes every `|` of a claim, code spans included; the page shows `|`.
        self.edit("kb/papers/example2000jittered.md", "- C1: Run time is linear",
                  "- C1: Run time `T(n|k)` **is linear**")
        record = [r for r in corpus.records(Repo(self.root)) if r.id == "example2000jittered#C1"]
        table = "\n".join(claims.rows(record))
        self.assertIn("`T(n\\|k)`", table)
        self.write(fixtures.QUESTION_PATH, fixtures.question(table))
        q = self.question(self.browse(), "graphics")
        self.assertIn('<td class="w">Run time <code>T(n|k)</code> <strong>is linear</strong>', q)
        self.assertNotIn("\\|", q)

    def test_pages_whose_areas_have_no_papers_go_to_a_last_group(self):
        self.write(fixtures.QUESTION_PATH, fixtures.question().replace("areas: [graphics]", "areas: [memory]"))
        page = self.browse()
        self.assertLacks('id="q-memory-', page)
        last = page.split('<section class="group" data-group="other-questions"><h2>Other questions</h2>', 1)[1]
        self.assertTrue(last.startswith('<details class="question" id="q-other-questions-grid-sampling-speed">'))
        self.assertLess(page.index('data-group="graphics"'), page.index('data-group="other-questions"'))
        self.assertLess(page.index('data-group="other-questions"'), page.index('id="experiments"'))
        self.assertHas("if(!c){g.hidden=!!filtered;return;}", page)
        # A page with one area that has papers isn't repeated there.
        self.write(fixtures.QUESTION_PATH, fixtures.question().replace("areas: [graphics]", "areas: [memory, graphics]"))
        page = self.browse()
        self.assertLacks("<h2>Other questions</h2>", page)
        self.assertEqual(page.count('<details class="question"'), 1)

    def test_glossary_marks_question_pages(self):
        self.write("kb/glossary.md", "# Glossary\n\n## Terms\n\n- grid cell | cell: a square of the grid\n")
        q = self.question(self.browse(), "graphics")
        self.assertEqual(q.count('<abbr title="a square of the grid">'), 1)  # first occurrence only
        self.assertIn('<abbr title="a square of the grid">cells</abbr>', q)

    def test_same_tree_same_bytes_and_no_network(self):
        first = self.browse()
        self.assertEqual(first, self.browse())
        hrefs = set(re.findall(r'(?:href|src|action)="([^"#][^"]*)"', first))
        self.assertEqual(hrefs, {"https://example.org/papers/jittered-grids"})


class TableCellsTest(RepoTest):
    def test_cells(self):
        # Split on an unescaped `|` as compat.split_row does, code spans included; then `\|` is `|`.
        self.assertEqual(browse.table_cells("| a | `x|y` | b\\|c |"), ["a", "`x", "y`", "b|c"])
        self.assertEqual(browse.table_cells("| `x\\|y` | b |"), ["`x|y`", "b"])
        self.assertEqual(browse.table_cells("| a | b\\|"), ["a", "b|"])
        self.assertEqual(browse.table_cells("a | b"), ["a", "b"])
        self.assertEqual(browse.table_cells("| a | |"), ["a", ""])
