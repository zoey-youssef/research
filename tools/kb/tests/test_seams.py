"""Seam tests: each joins the real sides of an interface between the KB tools, templates, docs
and skills (docs/kb-contracts.md), by running `kb.py` on a repo built from the real templates
and example note, or by reading the real docs."""

import contextlib
import io
import os
import re
import tempfile
from unittest import mock

from kb import cli, method, model
from kb.tests import fixtures
from kb.tests.helpers import REAL_ROOT, RepoTest

PAGE = fixtures.QUESTION_PATH
QID = fixtures.QUESTION_ID
NOTE = "kb/papers/example2000jittered.md"
TODAY = "2026-03-04"


def real(*parts):
    with open(os.path.join(REAL_ROOT, *parts), encoding="utf-8") as f:
        return f.read()


class RelatedSeam(RepoTest):
    """corpus -> rank -> `related` output."""

    def test_a_claim_is_found_by_text_and_by_id_with_its_note_status_assumptions_and_verdict(self):
        self.write("experiments/%s/plan.md" % fixtures.EXP, fixtures.plan())
        self.write("experiments/%s/results.json" % fixtures.EXP,
                   fixtures.results(verdict="supports", exploratory=False))
        self.skim("kb/papers/sample2001hashing.md")
        code, out, _ = self.cli("related", "run time linear in grid cells")
        self.assertEqual(code, 0)
        lines = out.strip().split("\n")
        self.assertEqual(lines[:2], [
            "example2000jittered#C1 (read, supports) [A1]: Run time is linear in the number of grid "
            "cells, for a fixed dimension",
            "sample1999grid#C1 (read) [A1]: Run time is linear in the number of grid cells, for a "
            "fixed dimension"])
        self.assertIn("sample2001hashing#C1 (skimmed) [not read yet]: Run time is linear in the number of "
                      "grid cells, for a fixed dimension", lines)
        code, out, _ = self.cli("related", "sample1999grid#C1", "--limit", "2")
        self.assertEqual(code, 0)
        self.assertEqual([l.split(" ")[0] for l in out.strip().split("\n")],
                         ["example2000jittered#C1", "sample2001hashing#C1"])


class QuestionPageSeams(RepoTest):
    def test_the_claims_table_pasted_into_a_question_page_passes_check(self):
        """`claims` table -> question page."""
        self.skim("kb/papers/sample2001hashing.md")  # a `not read yet` row too
        code, table, _ = self.cli("claims", "grid", "run", "time", "linear")
        self.assertEqual(code, 0)
        self.assertEqual(len(table.strip().split("\n")), 2 + 9)
        self.write(PAGE, fixtures.question(evidence=table.strip()))
        self.assertEqual(self.cli("stamp", QID)[0], 0)
        self.index()  # the page is listed on INDEX.md and its areas' pages
        self.assertClean()
        # Every row's claim and assumption links were read as links of the page.
        self.assertIn("%s:" % PAGE, self.cli("show", "sample2001hashing")[1])

    def test_a_pipe_in_a_claim_is_escaped_and_the_row_still_reads_as_five_cells(self):
        from kb import compat
        self.edit(NOTE, "Run time is linear in the number", "Run time is O(n|m) in the number")
        code, table, _ = self.cli("claims", "run", "time", "grid", "cells")
        self.assertEqual(code, 0)
        row = [l for l in table.split("\n") if l.startswith("| [[example2000jittered#C1]] |")][0]
        self.assertIn("| Run time is O(n\\|m) in the number of grid cells, for a fixed dimension |", row)
        self.assertEqual(len(compat.split_row(row)), 5)
        self.write(PAGE, fixtures.question(evidence=table.strip()))
        self.assertEqual(self.cli("stamp", QID)[0], 0)
        self.index()  # the page is listed on INDEX.md and its areas' pages
        self.assertClean()

    def test_a_changed_linked_claim_warns_at_the_page_and_stamp_clears_it(self):
        """question page -> stamp -> staleness."""
        self.write(PAGE, fixtures.question())
        self.assertEqual(self.cli("stamp", QID)[0], 0)
        stale = [w for w in self.messages(level="warning") if "stale" in w]
        self.assertEqual(stale, [])
        self.edit(NOTE, "Run time is linear in the number of grid cells", "Run time is quadratic in the number of grid cells")
        self.edit("kb/papers/sample1999grid.md", "Run time is linear", "Run time is cubic")  # not linked: no warning
        stale = [w for w in self.messages(level="warning") if "stale" in w]
        self.assertEqual(len(stale), 1, stale)
        self.assertTrue(stale[0].startswith("%s:" % PAGE))
        self.assertIn("example2000jittered: C1 changed; update the page if it needs it, then run "
                      "kb.py stamp %s" % QID, stale[0])
        code, out, _ = self.cli("stamp", QID)
        self.assertEqual((code, out), (0, "cleared: example2000jittered: C1 changed\n%s\n" % PAGE))
        self.assertEqual([w for w in self.messages(level="warning") if "stale" in w], [])

    def test_the_template_holds_the_sections_and_keys_the_model_names(self):
        template = real("templates", "question.md")
        positions = [template.index("\n## %s\n" % s) for s in model.QUESTION_SECTIONS]
        self.assertEqual(positions, sorted(positions))
        keys = re.findall(r"^([a-z0-9_]+):", template.split("---\n")[1], re.M)
        self.assertEqual(tuple(keys), model.QUESTION_KEYS)
        docs = real("docs", "knowledge-base.md")
        for s in model.QUESTION_SECTIONS:
            self.assertIn("| `## %s` |" % s, docs)


class QuestionPageIndexBrowseSeams(RepoTest):
    """question page -> `index` (INDEX.md and the area pages) and -> `browse`."""

    def page(self):
        """A stamped page with a pasted `claims` table, a `###` group and strong text."""
        code, table, _ = self.cli("claims", "grid", "run", "time", "linear")
        self.assertEqual(code, 0)
        evidence = "### Run time\n\n**Linear** in the cells.\n\n" + table.strip()
        self.write(PAGE, fixtures.question(evidence=evidence).replace(
            "areas: [graphics]", "areas: [graphics, representation-learning]"))
        self.assertEqual(self.cli("stamp", QID)[0], 0)

    def test_index_lists_the_page_under_each_of_its_areas_and_check_sees_it_current(self):
        self.page()
        self.assertEqual(self.cli("index", "--check")[0], 1)  # the new page isn't listed yet
        self.assertEqual(self.cli("index")[0], 0)
        self.assertEqual(self.cli("index", "--check")[0], 0)
        self.assertClean()
        link = "[How fast is grid sampling?](questions/%s.md)" % QID
        self.assertIn(link, self.read("kb/INDEX.md"))
        for area in ("graphics", "representation-learning"):
            self.assertIn("- [How fast is grid sampling?](../questions/%s.md)" % QID,
                          self.read("kb/areas/%s.md" % area), area)
        self.edit(PAGE, "title: How fast is grid sampling?", "title: How fast is a grid?")
        self.assertEqual(self.cli("index", "--check")[0], 1)  # a retitled page makes them stale
        self.assertEqual(self.cli("index")[0], 0)
        self.assertIn("[How fast is a grid?](questions/%s.md)" % QID, self.read("kb/INDEX.md"))

    def test_browse_shows_the_page_once_with_its_areas_without_its_block(self):
        from kb import browse
        self.page()
        # A page shows once, in the start section, naming its areas.
        self.edit("kb/papers/sample2001hashing.md", "area: graphics", "area: representation-learning")
        self.assertEqual(self.cli("index")[0], 0)
        out = self.path("kb.html")
        self.assertEqual(self.cli("browse", "--out", out)[0], 0)
        with open(out, encoding="utf-8") as f:
            html = f.read()
        self.assertEqual(html.count('id="%s"' % browse.question_anchor(QID)), 1)
        self.assertIn('<span class="areas">Visual representation learning · Graphics and neural rendering</span>', html)
        self.assertEqual(html.count("<h4>Run time</h4>"), 1)
        self.assertEqual(html.count("<strong>Linear</strong>"), 1)
        # The pasted claims table, as a table under its heading, with its claim links.
        self.assertEqual(html.count('aria-label="Table: Run time"'), 1)
        self.assertEqual(html.count('<td><a href="#c-sample2001hashing-C1">'), 1)
        self.assertFalse("kb:written-against" in html or "grid run time linear" in html)


class PremisesSeam(RepoTest):
    """Premises grammar -> template -> `new experiment` -> the lint (-> `check`: test_premises.py)."""

    def test_a_scaffolded_plan_fails_the_lint_until_its_premises_are_labelled(self):
        from kb import new
        rel = new.new_experiment(self.root, "grid-speed", today=TODAY)
        text = self.read(rel)
        self.assertLess(text.index("## Hypothesis"), text.index("## Premises"))
        self.assertLess(text.index("## Premises"), text.index("## Success criteria"))
        code, out, _ = self.cli("premises", self.path(rel))
        self.assertEqual(code, 1)
        self.assertIn("P1 rests on nothing", out)
        self.edit(rel, "- P1: <a statement the plan takes as given, with its claim link or its prior>",
                  "- P1: The domain is the unit square (prior: we generate it)")
        self.assertEqual(self.cli("premises", self.path(rel))[0], 0)

    def test_check_accepts_a_plan_with_the_section_in_its_place_only(self):
        body = fixtures.plan(status="proposed", approved="").replace(
            "## Success criteria", "## Premises\n\n- P1: The grid fits (prior: it is small)\n\n## Success criteria")
        self.write("experiments/%s/plan.md" % fixtures.EXP, body)
        self.index()
        self.assertClean()
        self.write("experiments/%s/plan.md" % fixtures.EXP, fixtures.plan(status="proposed", approved="").replace(
            "## Budget", "## Premises\n\n- P1: The grid fits (prior: it is small)\n\n## Budget"))
        self.assertError("sections out of order")

    def test_a_file_outside_the_repo_lints(self):
        with tempfile.TemporaryDirectory() as elsewhere:
            path = os.path.join(elsewhere, "plan.md")
            with open(path, "w", encoding="utf-8") as f:
                f.write("# A supervisor-side plan\n\n## Premises\n\n- P1: We have one GPU (prior: our hardware)\n")
            self.assertEqual(self.cli("premises", path)[0], 0)
            with open(path, "w", encoding="utf-8") as f:
                f.write("# A supervisor-side plan\n\nNo premises here.\n")
            code, out, _ = self.cli("premises", path)
            self.assertEqual(code, 1)
            self.assertIn("no `## Premises` section", out)


class MethodSeam(RepoTest):
    """Method outline -> template -> `new paper` -> `check`."""

    def test_a_scaffolded_note_fails_until_the_five_headings_are_filled(self):
        self.assertEqual(self.cli("new", "paper", "doe2024widgets")[0], 0)
        rel = "kb/papers/doe2024widgets.md"
        errors = [m for m in self.messages() if m.startswith(rel)]
        for h in method.HEADINGS:
            self.assertTrue([m for m in errors if "### %s is empty or still the template's placeholder" % h in m], h)
        # Filled in as a real note (the example's content under the template's headings), read
        # on the cut-over date: clean.
        self.write(rel, self.read("kb/papers/sample1999grid.md")
                   .replace("id: sample1999grid", "id: doe2024widgets").replace("year: 1999", "year: 2024")
                   .replace("read: 2026-10-25", "read: %s" % method.METHOD_OUTLINE_FROM))
        self.index()
        self.assertClean()
        self.edit(rel, "### Setup\n", "### Set-up\n")
        self.assertError("## Method misses ### Setup", path=rel)

    def test_a_note_read_before_the_cut_over_passes_without_the_outline(self):
        rel = "kb/papers/sample1999grid.md"
        text = self.read(rel)
        for h in method.HEADINGS:
            text = text.replace("### %s\n\n" % h, "")
        self.write(rel, text.replace("- none\n\n- One candidate", "- One candidate"))
        self.assertLess("2026-10-25", method.METHOD_OUTLINE_FROM)
        self.assertClean()


def kb_commands(text):
    """(command, rest) for each `kb.py <command> <rest>` code span of a markdown text, also
    when the span wraps across lines."""
    found = []
    for span in re.findall(r"`([^`]*)`", text):
        m = re.search(r"\bkb\.py ([a-z]+)(.*)", span, re.S)
        if m:
            found.append(m.groups())
    return found


class SkillSeam(RepoTest):
    """skills -> commands and docs: what a SKILL.md names exists."""

    FILES = (("skills", "kb-use", "SKILL.md"), ("skills", "kb-write", "SKILL.md"),
             ("docs", "kb-use.md"), ("docs", "kb-review.md"), ("docs", "kb-contracts.md"))
    POINTER_RE = re.compile(r'`?(docs/[a-z-]+\.md)`?((?:,\s+"[^"]+")+)')

    def test_every_command_a_skill_names_exists(self):
        named = set()
        for parts in self.FILES[:2]:
            named.update(re.findall(r"kb\.py ([a-z]+)", real(*parts)))
        self.assertTrue({"related", "claims", "premises", "pairs", "stamp", "new", "check", "show"} <= named, named)
        for command in sorted(named):
            with self.assertRaises(SystemExit) as stop, mock.patch("sys.stdout"):
                cli.main([command, "--help"], root=self.root)
            self.assertEqual(stop.exception.code, 0, command)

    def test_every_flag_and_subcommand_a_skill_names_exists(self):
        """`kb.py <command> [<word>] ... --flag` in a skill: the word (new's page type) and
        each flag are in that command's --help."""
        uses = 0
        for parts in self.FILES[:2]:
            for command, rest in kb_commands(real(*parts)):
                buf = io.StringIO()
                with self.assertRaises(SystemExit), contextlib.redirect_stdout(buf):
                    cli.main([command, "--help"], root=self.root)
                for flag in re.findall(r"(--[a-z-]+)", rest):
                    uses += 1
                    self.assertRegex(buf.getvalue(), r"\[%s\b(?!-)" % re.escape(flag),
                                     "%s: kb.py %s %s" % (parts[1], command, flag))
                if command == "new":
                    kind = rest.split()[0]
                    self.assertRegex(buf.getvalue(), r"[{,]%s[,}]" % re.escape(kind),
                                     "%s: kb.py new %s" % (parts[1], kind))
        self.assertGreater(uses, 0)

    def test_a_command_wrapped_across_lines_keeps_its_flags(self):
        self.assertEqual(kb_commands("run `python3 kb.py related foo\n   --area x` and `kb.py check`"),
                         [("related", " foo\n   --area x"), ("check", "")])

    def test_every_repo_path_a_skill_names_exists(self):
        for parts in self.FILES[:2]:
            for path in re.findall(r"\b((?:kb|docs|templates|tools)/[A-Za-z0-9_./-]*)", real(*parts)):
                self.assertTrue(os.path.exists(os.path.join(REAL_ROOT, path.rstrip("."))),
                                "%s names %s" % (parts[1], path))

    def test_every_doc_and_heading_named_exists(self):
        pointers = 0
        for parts in self.FILES:
            text = real(*parts)
            for path in re.findall(r"docs/[a-z-]+\.md", text):
                self.assertTrue(os.path.isfile(os.path.join(REAL_ROOT, path)), "%s names %s" % (parts[-1], path))
            for path, headings in self.POINTER_RE.findall(text):
                target = real(*path.split("/"))
                for heading in re.findall(r'"([^"]+)"', headings):
                    pointers += 1
                    self.assertRegex(target, r"(?m)^###? %s$" % re.escape(heading),
                                     "%s names %s, %r" % ("/".join(parts), path, heading))
        self.assertGreater(pointers, 30)

    def test_skills_hold_routing_only(self):
        for parts in self.FILES[:2]:
            text = real(*parts)
            self.assertLessEqual(len(text.split("\n")), 61, parts)
            self.assertTrue(text.startswith("---\nname: %s\ndescription: " % parts[1]))
            self.assertNotRegex(text, r"/(Users|home)/|~/")  # the repo root is never an absolute path
            self.assertIn("research repo root", text)


class NoStubSeam(RepoTest):
    """Everything specified is built: no unbuilt-behaviour marker text is left in the tools,
    docs, skills or templates, and no stub module."""

    def test_no_not_built_yet_text_is_left(self):
        left = []
        for top in ("tools", "docs", "skills", "templates"):
            for d, _, files in os.walk(os.path.join(REAL_ROOT, top)):
                for name in files:
                    if name.endswith((".py", ".md")):
                        if re.search(r"(?i)not\s+built\s+yet", real(d, name)):
                            left.append(os.path.join(d, name))
        self.assertEqual(left, [])
        self.assertFalse(os.path.exists(os.path.join(REAL_ROOT, "tools", "kb", "stub.py")))
