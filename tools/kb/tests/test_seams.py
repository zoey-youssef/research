"""Seam tests: each joins the real sides of an interface between the KB tools, templates, docs
and skills (docs/kb-contracts.md), by running `kb.py` on a repo built from the real templates
and example note, or by reading the real docs.

The last class asserts, for each flag or check that is wired but not built, that it stops
with exit 2 and `not built yet` (contract 11). Whoever builds one deletes its assertion with
the stub and replaces it with a test of the behaviour."""

import os
import re
import tempfile
from unittest import mock

from kb import cli, method, model, premises, questions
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
        self.assertEqual(lines[0], "example2000jittered#C1 (read, supports) [A1]: Run time is linear in the "
                                   "number of grid cells, for a fixed dimension")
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


class PremisesSeam(RepoTest):
    """Premises grammar -> template -> `new experiment` -> the lint (-> `check`, once built)."""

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


class MarkerSeam(RepoTest):
    """What isn't built says so in the docs, with a task id that exists."""

    IDS = {"K1", "K3", "K4", "K5", "K6", "W1"}

    def test_markers_carry_known_ids(self):
        found = set()
        for top in ("tools", "docs", "skills", "templates"):
            for d, _, files in os.walk(os.path.join(REAL_ROOT, top)):
                for name in files:
                    if not name.endswith((".py", ".md")) or name == "test_seams.py":
                        continue
                    text = real(d, name)
                    found.update(re.findall(r"TODO\(([^)]*)\)", text))
                    found.update(re.findall(r"Not built yet \(([^)]*)\)", text))
        found -= {"<id>", "%s"}  # the format itself, in stub.py and the docs
        self.assertEqual(found - self.IDS, set())

    def test_each_stub_has_its_doc_line(self):
        use, review, kb = real("docs", "kb-use.md"), real("docs", "kb-review.md"), real("docs", "knowledge-base.md")
        self.assertEqual(use.count("Not built yet (K1)"), 4)  # --note, the filters, the score, the table
        self.assertEqual(use.count("Not built yet (K3)"), 1)
        self.assertEqual(use.count("Not built yet (K4)"), 1)  # the new-evidence warning a reader looks for
        self.assertEqual(review.count("Not built yet (K1)"), 1)
        self.assertEqual(review.count("Not built yet (K3)"), 1)  # the lint the plan checklist runs
        for task in ("K1", "K4", "K5", "K6"):
            self.assertIn("Not built yet (%s)" % task, kb)
        self.assertIn("Not built yet (K3)", real("docs", "experiments.md"))


class NotBuiltSeam(RepoTest):
    """scaffold stubs -> callers: each exits 2 with `not built yet`, and prints no result."""

    def assertNotBuilt(self, result, what, todo):
        code, out, err = result
        self.assertEqual((code, out), (2, ""))
        self.assertEqual(err, "kb.py: not built yet: %s (TODO(%s))\n" % (what, todo))

    def test_related_note(self):
        self.assertNotBuilt(self.cli("related", "--note", "example2000jittered"), "related --note", "K1")
        self.assertNotBuilt(self.cli("related", "--note", "example2000jittered", "--limit", "2"),
                            "related --note", "K1")

    def test_related_area(self):
        self.assertNotBuilt(self.cli("related", "grid", "--area", "graphics"), "related --area", "K1")

    def test_related_status(self):
        self.assertNotBuilt(self.cli("related", "grid", "--status", "read"), "related --status", "K1")

    def test_pairs(self):
        self.assertNotBuilt(self.cli("pairs"), "pairs", "K1")
        self.assertNotBuilt(self.cli("pairs", "--since", "2026-01-01", "--limit", "2", "--max", "5"), "pairs", "K1")
        self.assertNotBuilt(self.cli("pairs", "--since", "yesterday"), "pairs", "K1")
        # The counts' bounds are checked already: 1 or more.
        self.assertEqual(self.cli("pairs", "--limit", "0"), (2, "", "kb.py pairs: --limit is 1 or more, not 0\n"))
        self.assertEqual(self.cli("pairs", "--max", "-1"), (2, "", "kb.py pairs: --max is 1 or more, not -1\n"))

    def test_premises_with_a_claim_link(self):
        self.write("plan.md", "## Premises\n\n- P1: Grids are fast [[example2000jittered#C1]]\n- P2: Nothing\n")
        code, out, err = self.cli("premises", self.path("plan.md"))
        self.assertEqual(code, 2)  # never 0, never 1: an unresolved link must not pass
        self.assertIn("plan.md:4: P2 rests on nothing", out)
        self.assertNotIn("premise(s)", out)  # no summary line: the lint didn't finish
        self.assertEqual(err, "kb.py: not built yet: premises link resolution (TODO(K3))\n")
        # Even a link to a claim that doesn't exist: nothing is resolved yet.
        self.write("plan.md", "## Premises\n\n- P1: Grids are fast [[nobody2000x#C1]]\n")
        self.assertEqual(self.cli("premises", self.path("plan.md"))[0], 2)

    def test_the_plan_check_is_not_in_force_and_cannot_be_switched_on_unbuilt(self):
        self.assertIsNone(premises.PREMISES_FROM)
        with mock.patch.object(premises, "PREMISES_FROM", "2026-01-01"):
            self.assertNotBuilt(self.cli("check", "--base", "none"), "the Premises check of proposed plans", "K3")

    def test_check_says_what_it_does_not_check_on_a_question_page(self):
        self.write(PAGE, fixtures.question())
        self.cli("stamp", QID)
        self.assertIn("%s: warning: %s" % (PAGE, questions.NOT_BUILT), self.messages(level="warning"))
        # Unchecked today: a page without its sections still has no error.
        self.edit(PAGE, "## Conflicts\n\n- none\n\n", "")
        self.assertClean()
