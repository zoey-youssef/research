"""Question pages: loading, the frontmatter and id checks, `kb.py new question`, `kb.py stamp`
and the block's query lines. Staleness is in test_seams.py."""

from kb import questions
from kb.tests import fixtures
from kb.tests.helpers import RepoTest

PAGE = fixtures.QUESTION_PATH
QID = fixtures.QUESTION_ID


class QuestionTest(RepoTest):
    def stamped(self):
        self.write(PAGE, fixtures.question())
        self.assertEqual(self.cli("stamp", QID), (0, PAGE + "\n", ""))

    def test_stamp_writes_linked_notes_and_query_lines(self):
        self.stamped()
        text = self.read(PAGE)
        block = text.split("<!-- kb:written-against\n", 1)[1].split("\n-->\n")[0].split("\n")
        # Only the note the page links, not its area's notes; then one line per query.
        self.assertEqual([l.split(" ")[0] for l in block], ["example2000jittered", "query"])
        self.assertEqual(block[1], 'query "grid run time linear": example2000jittered sample1999grid sample2001hashing')
        self.assertClean()
        self.assertEqual(self.cli("stamp", QID)[0], 0)  # again: the same bytes
        self.assertEqual(self.read(PAGE), text)

    def test_a_page_without_a_block_fails(self):
        self.write(PAGE, fixtures.question())
        self.assertError("no written-against block; run kb.py stamp %s" % QID)

    def test_frontmatter_errors(self):
        for old, new, fragment in (
                ("id: grid-sampling-speed", "id: other", "does not equal the file name"),
                ("title: How fast is grid sampling?", "title:", "title is empty"),
                ("areas: [graphics]", "areas: [rendering]", "'rendering' is not one of the research areas"),
                ("areas: [graphics]", "areas: []", "areas must be a non-empty inline list"),
                ("areas: [graphics]", "areas: [graphics, graphics]", "areas lists an entry twice"),
                ("queries: [grid run time linear]", "queries: []", "queries must be a non-empty inline list"),
                ("queries: [grid run time linear]", "queries: [\"say \\\"x\\\"\"]", "must be plain words"),
                ("queries: [grid run time linear]", "queries: [example2000jittered#C1]", "is a claim id"),
                ("queries: [grid run time linear]", "queries: [the of]", "holds only stopwords"),
                ("updated: 2026-01-06", "updated: soon", "updated is not a YYYY-MM-DD date"),
                ("updated: 2026-01-06\n", "updated: 2026-01-06\ntags: [x]\n", "unknown frontmatter key(s) tags"),
                ("[[example2000jittered#C1]]", "[[example2000jittered#C9]]", "doesn't resolve"),
                ("# How fast is grid sampling?\n", "", "missing `# <title>` heading")):
            self.stamped()
            self.edit(PAGE, old, new)
            self.assertError(fragment, path=PAGE)

    def test_id_rules(self):
        for name, fragment in (("graphics", "can't be the area slug"), ("Grid_Speed", "lowercase kebab-case"),
                               ("sample1999grid", "a note or topic has it")):
            self.write("kb/questions/%s.md" % name, fixtures.question())
            self.assertError(fragment, path="kb/questions/%s.md" % name)
            self.assertEqual(self.cli("new", "question", name)[0], 1)
            import os
            os.remove(self.path("kb/questions/%s.md" % name))

    def test_new_question_fails_check_until_written(self):
        code, out, _ = self.cli("new", "question", "why-grids")
        self.assertEqual((code, out), (0, "kb/questions/why-grids.md\n"))
        text = self.read("kb/questions/why-grids.md")
        self.assertTrue(text.startswith("---\nid: why-grids\n"))
        self.assertNotIn("<YYYY-MM-DD>", text)
        for section in ("Question", "Short answer", "Evidence", "Conflicts", "Gaps", "What it means for us"):
            self.assertIn("\n## %s\n" % section, text)
        self.assertError("is not one of the research areas", path="kb/questions/why-grids.md")
        self.assertError("must be plain words", path="kb/questions/why-grids.md")
        self.assertEqual(self.cli("stamp", "why-grids")[0], 1)  # not with the template's query
        self.assertEqual(self.cli("new", "question", "why-grids")[0], 1)  # exists

    def test_stamp_errors(self):
        code, _, err = self.cli("stamp", "no-such-page")
        self.assertEqual(code, 1)
        self.assertIn("neither an area slug nor a question page", err)

    def test_query_notes_are_the_top_claims_notes(self):
        from kb import corpus
        from kb.repo import Repo
        records = corpus.records(Repo(self.root))
        self.assertEqual(questions.query_notes("zebra", records), [])
        self.assertEqual(questions.query_notes("accepted points apart", records),
                         ["example2000jittered", "sample1999grid", "sample2001hashing"])

    def test_search_and_show_include_question_pages(self):
        self.stamped()
        self.assertIn("%s §Short answer L17: Linearly" % QID, self.cli("search", "linearly")[1])
        self.assertIn("%s:17 [[example2000jittered#C1]]" % PAGE, self.cli("show", "example2000jittered")[1])
        code, out, _ = self.cli("show", QID)
        self.assertEqual(code, 0)
        self.assertIn("## What it means for us", out)
