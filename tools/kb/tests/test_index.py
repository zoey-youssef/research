import io
import os

from kb import cli, index
from kb.model import AREAS
from kb.repo import Repo
from kb.tests import fixtures
from kb.tests.helpers import RepoTest

NOTE = "kb/papers/example2000jittered.md"


class IndexTest(RepoTest):
    def run_cli(self, *argv):
        out = io.StringIO()
        code = cli.main(list(argv), root=self.root, out=out)
        return code, out.getvalue()

    def test_index_layout(self):
        text = self.read("kb/INDEX.md")
        lines = text.split("\n")
        self.assertEqual(lines[:4], [index.HEADER, "# Knowledge base index", "", "## Papers"])
        self.assertIn("| experiment | status | claims | verdicts |", text)
        # One short line per note: no table, tags, status or TL;DR (those are on the area pages).
        self.assertNotIn("| id |", text)
        self.assertNotIn("blue-noise", text)
        self.assertNotIn("Places one random point", text)
        self.assertIn("### Graphics and neural rendering (`graphics`)\n\n"
                      "Scope: Rendering, sampling, avatars and Gaussian splatting.\n\n"
                      "Notes: 3 (0 skimmed, 3 read, 0 verified)\n\n"
                      "Area page: [areas/graphics.md](areas/graphics.md)\n\n"
                      "- example2000jittered (2000): Jittered Grids: Fast Sampling with a Minimum Distance\n"
                      "- sample1999grid (1999): ", text)
        self.assertIn("### Exploration and curricula (`exploration`)\n\nScope: ", text)
        exploration = text.split("(`exploration`)\n", 1)[1].split("\n### ", 1)[0]
        self.assertIn("\nNotes: 0 (0 skimmed, 0 read, 0 verified)\n", exploration)
        self.assertNotIn("Questions:", exploration)
        self.assertTrue(exploration.endswith("\n- none\n"), exploration)

    def test_status_counts(self):
        self.skim("kb/papers/sample1999grid.md")
        self.edit("kb/papers/sample2001hashing.md", "status: read", "status: verified")
        self.index()
        self.assertIn("\nNotes: 3 (1 skimmed, 1 read, 1 verified)\n", self.read("kb/INDEX.md"))

    def test_papers_grouped_by_area(self):
        self.edit("kb/papers/sample1999grid.md", "area: graphics\narea2:\n", "area: memory\narea2: graphics\n")
        self.index()
        text = self.read("kb/INDEX.md")
        papers = text.split("## Papers\n", 1)[1].split("\n## Experiments", 1)[0]
        headings = [l[4:] for l in papers.split("\n") if l.startswith("### ")]
        self.assertEqual(headings, ["%s (`%s`)" % (name, slug) for slug, name in AREAS])
        groups = {}
        for block in papers.split("\n### ")[1:]:
            head, body = block.split("\n", 1)
            groups[head] = [l[2:].split(" ")[0] for l in body.split("\n") if l.startswith("- ") and l != "- none"]
            if not groups[head]:
                self.assertEqual(body.strip().split("\n")[-1], "- none", head)
        # area2 doesn't list a note twice.
        self.assertEqual(groups["Graphics and neural rendering (`graphics`)"],
                         ["example2000jittered", "sample2001hashing"])
        self.assertEqual(groups["Memory and sequence models (`memory`)"], ["sample1999grid"])
        self.assertEqual(sum(len(v) for v in groups.values()), 3)
        self.assertIn("Notes: 1 (0 skimmed, 1 read, 0 verified)\n\nArea page: [areas/memory.md](areas/memory.md)\n\n"
                      "- sample1999grid (1999): ", text)
        self.assertNotIn(index.UNKNOWN_AREA, text)

    def test_unknown_area_still_indexed(self):
        self.edit("kb/papers/sample1999grid.md", "area: graphics\n", "area: rendering\n")
        self.index()
        text = self.read("kb/INDEX.md")
        self.assertIn("\n### %s\n\n- sample1999grid (1999): " % index.UNKNOWN_AREA, text)
        self.assertLess(text.index("`graphics`"), text.index(index.UNKNOWN_AREA))
        self.assertLess(text.index(index.UNKNOWN_AREA), text.index("## Experiments"))

    def test_question_pages_in_both_levels(self):
        page = fixtures.question().replace("areas: [graphics]", "areas: [memory, graphics]")
        self.write(fixtures.QUESTION_PATH, page)
        other = page.replace("id: %s" % fixtures.QUESTION_ID, "id: a-first-question").replace(
            "title: How fast is grid sampling?", "title: Which grid first?").replace(
            "areas: [memory, graphics]", "areas: [graphics]")
        self.write("kb/questions/a-first-question.md", other)
        self.index()
        text = self.read("kb/INDEX.md")
        # Sorted by id, after the area page line and before the notes.
        self.assertIn("Area page: [areas/graphics.md](areas/graphics.md)\n\n"
                      "Questions: [Which grid first?](questions/a-first-question.md), "
                      "[How fast is grid sampling?](questions/grid-sampling-speed.md)\n\n"
                      "- example2000jittered (2000): ", text)
        self.assertIn("Area page: [areas/memory.md](areas/memory.md)\n\n"
                      "Questions: [How fast is grid sampling?](questions/grid-sampling-speed.md)\n\n- none\n", text)
        self.assertEqual(text.count("Questions: "), 2)
        self.assertIn("Primer: none yet.\n\n## Questions\n\n"
                      "- [Which grid first?](../questions/a-first-question.md)\n"
                      "- [How fast is grid sampling?](../questions/grid-sampling-speed.md)\n\n## Papers\n",
                      self.read("kb/areas/graphics.md"))
        self.assertIn("## Questions\n\n- [How fast is grid sampling?](../questions/grid-sampling-speed.md)\n\n",
                      self.read("kb/areas/memory.md"))
        self.assertIn("## Questions\n\n- none\n\n## Papers\n", self.read("kb/areas/exploration.md"))
        # Changing a page's title or areas makes both levels stale.
        self.edit(fixtures.QUESTION_PATH, "title: How fast is grid sampling?", "title: How fast?")
        self.assertEqual([p for p, _ in index.stale(Repo(self.root))],
                         ["kb/INDEX.md", "kb/areas/memory.md", "kb/areas/graphics.md"])  # AREAS order

    def test_experiment_rows_and_blocks(self):
        self.write("experiments/%s/plan.md" % fixtures.EXP, fixtures.plan())
        later = "2026-02-01-grid-later"
        self.write("experiments/%s/plan.md" % later, fixtures.plan(later, status="proposed", approved="")
                   .replace("claims: [example2000jittered#C1]", "claims: [example2000jittered#C4, example2000jittered#C1, sample1999grid#C2]")
                   .replace("assumptions: [example2000jittered#A1]", "assumptions: [example2000jittered#A1, example2000jittered#A2, example2000jittered#A3, sample1999grid#A1]"))
        self.index()
        note = self.read(NOTE)
        self.assertIn("<!-- kb:begin experiments -->\n"
                      "- [2026-01-02-grid-timing](../../experiments/2026-01-02-grid-timing/plan.md) (done): tests C1\n"
                      "- [2026-02-01-grid-later](../../experiments/2026-02-01-grid-later/plan.md) (proposed): tests C1, C4\n"
                      "<!-- kb:end experiments -->", note)
        self.assertIn("tests C2\n", self.read("kb/papers/sample1999grid.md"))
        self.assertIn("<!-- kb:begin experiments -->\n- none\n", self.read("kb/papers/sample2001hashing.md"))
        self.write("experiments/%s/results.json" % fixtures.EXP, fixtures.results())
        self.index()
        self.assertIn("- [2026-01-02-grid-timing](../../experiments/2026-01-02-grid-timing/results.md): C1 inconclusive\n",
                      self.read(NOTE))
        idx = self.read("kb/INDEX.md")
        self.assertIn("| 2026-01-02-grid-timing | done | example2000jittered#C1 | example2000jittered#C1 inconclusive |", idx)
        self.assertIn("| 2026-02-01-grid-later | proposed | example2000jittered#C1, example2000jittered#C4, "
                      "sample1999grid#C2 |  |", idx)

    def test_pipe_escaped(self):
        self.write("experiments/%s/plan.md" % fixtures.EXP, fixtures.plan(status="done | later"))
        self.index()
        self.assertIn("| %s | done \\| later | example2000jittered#C1 |" % fixtures.EXP, self.read("kb/INDEX.md"))

    def test_area_pages(self):
        self.edit("kb/papers/sample1999grid.md", "area: graphics\narea2:\n", "area: memory\narea2: graphics\n")
        self.write("experiments/%s/plan.md" % fixtures.EXP, fixtures.plan()
                   .replace("claims: [example2000jittered#C1]", "claims: [example2000jittered#C1, sample1999grid#C2]")
                   .replace("assumptions: [example2000jittered#A1]",
                            "assumptions: [example2000jittered#A1, sample1999grid#A1]"))
        self.index()
        for slug, _ in AREAS:
            self.assertTrue(os.path.isfile(self.path("kb/areas/%s.md" % slug)), slug)
        graphics = self.read("kb/areas/graphics.md").split("\n")
        self.assertEqual(graphics[:12], [
            index.HEADER, "# Graphics and neural rendering (`graphics`)", "",
            "Scope: Rendering, sampling, avatars and Gaussian splatting.", "", "Primer: none yet.", "",
            "## Questions", "", "- none", "", "## Papers"])
        text = "\n".join(graphics)
        papers = text.split("## Papers\n\n", 1)[1].split("\n\n", 1)[0].split("\n")
        self.assertEqual([l.split("]")[0][3:] for l in papers], ["example2000jittered", "sample2001hashing"])
        self.assertTrue(papers[0].startswith(
            "- [example2000jittered](../papers/example2000jittered.md) (2000, read; sampling, blue-noise, "
            "example): Jittered Grids: Fast "
            "Sampling with a Minimum Distance. Places one random point per cell"), papers[0])
        self.assertNotIn("\n", papers[0])
        # area2 lists the note under its own heading, and the experiment only with this area's claims.
        self.assertIn("## Also in this area (`area2`)\n\n- [sample1999grid](../papers/sample1999grid.md) (1999, read; ",
                      text)
        self.assertIn("## Experiments\n\n- [2026-01-02-grid-timing](../../experiments/2026-01-02-grid-timing/plan.md) "
                      "(done): tests example2000jittered#C1, sample1999grid#C2\n", text)
        memory = self.read("kb/areas/memory.md")
        self.assertIn("## Also in this area (`area2`)\n\n- none\n", memory)
        self.assertIn("(done): tests sample1999grid#C2\n", memory)
        self.assertIn("## Papers\n\n- none\n\n## Also in this area (`area2`)\n\n- none\n\n## Experiments\n\n- none\n",
                      self.read("kb/areas/exploration.md"))
        self.write("experiments/%s/results.json" % fixtures.EXP, fixtures.results())
        self.index()
        self.assertIn("(../../experiments/2026-01-02-grid-timing/results.md): sample1999grid#C2 no verdict\n",
                      self.read("kb/areas/memory.md"))

    def test_area_page_stale_and_extra(self):
        self.edit("kb/areas/memory.md", "- none", "- my note")
        self.write("kb/areas/old-area.md", "anything\n")
        code, out = self.run_cli("index", "--check")
        self.assertEqual(code, 1)
        self.assertIn("stale: kb/areas/memory.md\n", out)
        self.assertIn("stale: kb/areas/old-area.md\n", out)
        self.assertError("generated content is stale", path="kb/areas/old-area.md")
        code, out = self.run_cli("index")
        self.assertIn("removed kb/areas/old-area.md\n", out)
        self.assertFalse(os.path.exists(self.path("kb/areas/old-area.md")))
        self.assertEqual(self.run_cli("index", "--check"), (0, ""))
        # Files that aren't markdown pages, and directories, are left alone.
        self.write("kb/areas/.DS_Store", "x")
        self.write("kb/areas/notes.txt", "x")
        os.makedirs(self.path("kb/areas/sub.md"))
        self.assertEqual(self.run_cli("index", "--check"), (0, ""))
        self.assertEqual(self.run_cli("index"), (0, ""))

    def test_examples_left_out(self):
        self.assertNotIn("_example", self.read("kb/INDEX.md"))
        # The example's own block is not rewritten either.
        self.assertEqual(self.read("kb/papers/_example.md"), self.read(NOTE))

    def test_check_flag(self):
        self.assertEqual(self.run_cli("index", "--check"), (0, ""))
        self.edit(NOTE, "status: read", "status: skimmed")
        code, out = self.run_cli("index", "--check")
        self.assertEqual(code, 1)
        self.assertIn("stale: kb/INDEX.md", out)
        self.assertError("generated content is stale")
        self.assertEqual(self.run_cli("index")[0], 0)
        self.assertEqual(self.run_cli("index", "--check"), (0, ""))

    def test_hand_edit_in_block_is_stale(self):
        self.edit(NOTE, "<!-- kb:begin experiments -->\n- none", "<!-- kb:begin experiments -->\n- my note")
        self.assertError("generated content is stale", path=NOTE)

    def test_idempotent(self):
        self.assertEqual(index.stale(Repo(self.root)), [])

    def test_check_command_exit(self):
        code, out = self.run_cli("check", "--base", "none")
        self.assertEqual(code, 0, out)
        self.assertTrue(out.endswith("0 error(s), 0 warning(s)\n"))
        self.edit(NOTE, "[A1] (Sec. 3, p. 3).", "[A1].")
        code, out = self.run_cli("check", "--base", "none")
        self.assertEqual(code, 1)
        self.assertIn("kb/papers/example2000jittered.md:68: C1 has no reference group", out)
