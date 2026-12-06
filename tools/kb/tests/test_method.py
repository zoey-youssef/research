"""The Method outline (method.py): required by `read` date, five headings, each filled."""

import os
from unittest import mock

from kb import method
from kb.tests.helpers import REAL_ROOT, RepoTest

NOTE = "kb/papers/sample1999grid.md"
REAL_FROM = method.METHOD_OUTLINE_FROM  # before setUp moves it for the fixtures


class MethodTest(RepoTest):
    def setUp(self):
        super().setUp()
        # The fixture notes are read on 2026-10-25: put the cut-over before that.
        patcher = mock.patch.object(method, "METHOD_OUTLINE_FROM", "2026-10-01")
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_example_carries_the_outline(self):
        self.assertClean()

    def test_missing_heading(self):
        self.edit(NOTE, "### Objective\n\n", "")
        self.assertError("sample1999grid.md:34: ## Method misses ### Objective (KB Method outline)")

    def test_empty_heading_and_placeholder(self):
        self.edit(NOTE, "### Training and compute\n\n- none\n", "### Training and compute\n")
        self.assertError("### Training and compute is empty or still the template's placeholder")
        self.edit(NOTE, "### Training and compute\n", "### Training and compute\n\n<Data volume, steps.>\n")
        self.assertError("### Training and compute is empty or still the template's placeholder")
        self.edit(NOTE, "<Data volume, steps.>", "- not stated")
        self.assertClean()

    def test_order_and_duplicates(self):
        self.edit(NOTE, "### Training and compute\n\n- none\n\n", "")
        self.edit(NOTE, "### Objective\n", "### Training and compute\n\n- none\n\n### Objective\n")
        self.assertError("## Method's headings are out of order")
        self.edit(NOTE, "### Design choices\n", "### Setup\n\n- again\n\n### Design choices\n")
        self.assertError("duplicate heading ### Setup")

    def test_other_headings_and_none_per_heading(self):
        self.edit(NOTE, "### Design choices\n", "### Sections of the source\n\n- Sec. 1: the grid\n\n### Design choices\n")
        self.assertClean()
        self.edit(NOTE, "### Training and compute\n\n- none\n", "### Training and compute\n\n- none\n- one more\n")
        self.assertError("## Method mixes `- none` with content")

    def test_notes_read_before_the_cut_over_are_exempt(self):
        self.edit(NOTE, "### Objective\n\n", "")
        with mock.patch.object(method, "METHOD_OUTLINE_FROM", "2026-10-26"):
            self.assertClean()
        with mock.patch.object(method, "METHOD_OUTLINE_FROM", "2026-10-25"):  # the day itself counts
            self.assertError("## Method misses ### Objective")

    def test_skimmed_notes_are_exempt(self):
        self.skim(NOTE)
        self.edit(NOTE, "### Objective\n\n", "")
        self.assertClean()

    def test_template_and_docs_name_the_headings(self):
        with open(os.path.join(REAL_ROOT, "templates", "paper-note.md"), encoding="utf-8") as f:
            template = f.read()
        with open(os.path.join(REAL_ROOT, "docs", "knowledge-base.md"), encoding="utf-8") as f:
            docs = f.read()
        positions = [template.index("### %s\n" % h) for h in method.HEADINGS]
        self.assertEqual(positions, sorted(positions))
        for h in method.HEADINGS:
            self.assertIn("`### %s`" % h, docs)
        # The cut-over date is stated once in the docs and equals the constant.
        self.assertIn("on or after %s (`METHOD_OUTLINE_FROM`" % REAL_FROM, docs)
