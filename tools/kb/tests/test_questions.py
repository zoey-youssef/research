"""Question pages: loading, the frontmatter, id, section and prose checks, `kb.py new
question`, `kb.py stamp` and the block's query lines, and the staleness and new-evidence
warnings."""

import os
import subprocess
from unittest import mock

from kb import questions, rank
from kb.tests import fixtures, helpers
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


class QuestionStalenessTest(RepoTest):
    """The staleness warnings and `kb.py stamp` clearing them. The new-evidence tests run
    against a fixed ranker (ORDER below), so they hold whatever rank.rank does."""

    def setUp(self):
        super().setUp()
        self.order = ["example2000jittered", "sample1999grid", "sample2001hashing"]

        def fixed_rank(query_tokens, records, limit=None):
            hits = sorted((r for r in records if r.note_id in self.order),
                          key=lambda r: (self.order.index(r.note_id), r.num))
            hits = [(1, r) for r in hits]
            return hits if limit is None else hits[:limit]

        patcher = mock.patch.object(rank, "rank", fixed_rank)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.write(PAGE, fixtures.question())
        self.assertEqual(self.cli("stamp", QID)[0], 0)
        self.assertEqual(self.stale(), [])

    def stale(self):
        return [w for w in self.messages(level="warning") if w.startswith(PAGE) and "stale:" in w]

    def assertStale(self, *messages):
        hint = "; update the page if it needs it, then run kb.py stamp %s (KB Questions)" % QID
        self.assertEqual([w.split(": warning: stale: ", 1)[1] for w in self.stale()],
                         [m + hint for m in messages])

    def assertStampClears(self, *messages):
        code, out, _ = self.cli("stamp", QID)
        self.assertEqual((code, out), (0, "".join("cleared: %s\n" % m for m in messages) + PAGE + "\n"))
        self.assertEqual(self.stale(), [])

    def block_line(self, prefix):
        lines = self.read(PAGE).split("\n")
        return [i + 1 for i, t in enumerate(lines) if t.startswith(prefix)][0]

    def git_at(self, date, *args):
        """Runs git in the repo with author and committer date `date` (seconds matter: two
        commits within one second would tie)."""
        env = helpers.git_free_env(GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
                                   GIT_COMMITTER_EMAIL="t@t", GIT_AUTHOR_DATE=date,
                                   GIT_COMMITTER_DATE=date)
        subprocess.run(["git", "-C", self.root] + list(args), check=True, env=env,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def commit(self, date, message="fixture"):
        """Commits everything at `date`."""
        if not os.path.isdir(self.path(".git")):
            self.git("init", "-q", "-b", "main")
        self.git("add", "-A")
        self.git_at(date, "commit", "-q", "-m", message)

    def restamp_with_query(self):
        """Adds a query to the page and stamps it, so the block changes."""
        self.edit(PAGE, "queries: [grid run time linear]", "queries: [grid run time linear, accepted points apart]")
        self.assertStampClears('query "accepted points apart" added')

    NEW_BOTH = ('new related note new2002grid for "grid run time linear"',
                'new related note new2002grid for "accepted points apart"')

    def test_an_old_note_entering_the_top_does_not_warn(self):
        self.write("kb/papers/old1998grid.md", helpers.derived_note("old1998grid", 1998))
        self.commit("2026-12-01T00:00:00Z")  # the note and the stamped page together
        self.order.insert(1, "old1998grid")  # a ranking change brings it into the top
        self.assertStale()

    def test_a_note_added_after_the_stamp_warns(self):
        self.commit("2026-12-01T00:00:00Z")
        self.write("kb/papers/new2002grid.md", helpers.derived_note("new2002grid", 2002))
        self.commit("2026-12-02T00:00:00Z")
        self.order.insert(1, "new2002grid")
        self.assertStale('new related note new2002grid for "grid run time linear"')
        # A commit that leaves the block alone keeps the stamp's time.
        self.edit(PAGE, "Use a grid.", "Use a grid, always.")
        self.commit("2026-12-03T00:00:00Z")
        self.assertStale('new related note new2002grid for "grid run time linear"')
        self.assertStampClears('new related note new2002grid for "grid run time linear"')
        self.commit("2026-12-04T00:00:00Z")  # the restamp, committed
        self.assertStale()

    def test_a_note_merged_after_the_stamp_warns_whenever_it_was_written(self):
        self.commit("2026-12-01T00:00:00Z")
        self.git("checkout", "-q", "-b", "reader", "HEAD")
        self.write("kb/papers/new2002grid.md", helpers.derived_note("new2002grid", 2002))
        self.commit("2026-12-01T00:00:01Z")  # read on a branch before the stamp below
        self.git("checkout", "-q", "main")
        self.edit(PAGE, "Use a grid.", "Use a grid, always.")
        self.assertStampClears()
        self.commit("2026-12-02T00:00:00Z")  # restamped on main
        self.git_at("2026-12-03T00:00:00Z", "merge", "-q", "--no-ff", "-m", "merge", "reader")
        self.order.insert(1, "new2002grid")
        self.assertStale('new related note new2002grid for "grid run time linear"')

    def test_a_rebased_stamp_commit_keeps_its_time(self):
        self.commit("2026-12-01T00:00:00Z")
        self.git("checkout", "-q", "-b", "q")
        self.restamp_with_query()
        self.commit("2026-12-01T01:00:00Z")  # stamped on a branch
        self.git("checkout", "-q", "main")
        self.write("kb/papers/new2002grid.md", helpers.derived_note("new2002grid", 2002))
        self.commit("2026-12-02T00:00:00Z")  # a note reaches main after the stamp
        self.git_at("2026-12-03T00:00:00Z", "rebase", "-q", "main", "q")  # new committer time
        self.order.insert(1, "new2002grid")
        self.assertStale(*self.NEW_BOTH)

    def test_a_merge_of_a_restamped_branch_keeps_the_branch_stamp_time(self):
        # A pull request's merge ref: main as first parent, the restamping branch second.
        self.commit("2026-12-01T00:00:00Z")
        self.git("checkout", "-q", "-b", "q")
        self.restamp_with_query()
        self.commit("2026-12-01T01:00:00Z")
        self.git("checkout", "-q", "main")
        self.write("kb/papers/new2002grid.md", helpers.derived_note("new2002grid", 2002))
        self.commit("2026-12-02T00:00:00Z")
        self.git_at("2026-12-03T00:00:00Z", "merge", "-q", "--no-ff", "-m", "merge", "q")
        self.order.insert(1, "new2002grid")
        self.assertStale(*self.NEW_BOTH)

    def test_a_note_renamed_before_the_stamp_is_old(self):
        self.write("kb/papers/old1998grid.md", helpers.derived_note("old1998grid", 1998))
        self.commit("2026-12-01T00:00:00Z")
        self.git("mv", "kb/papers/old1998grid.md", "kb/papers/old1998gridx.md")
        self.edit("kb/papers/old1998gridx.md", "id: old1998grid", "id: old1998gridx")
        self.commit("2026-12-01T01:00:00Z")  # an id corrected with git mv
        self.restamp_with_query()
        self.commit("2026-12-02T00:00:00Z")
        self.order.insert(1, "old1998gridx")
        self.assertStale()

    def test_a_linked_claim_changed(self):
        self.edit("kb/papers/example2000jittered.md", "Run time is linear", "Run time is quadratic")
        self.assertStale("example2000jittered: C1 changed")
        self.assertIn("%s:%d:" % (PAGE, self.block_line("example2000jittered ")), self.stale()[0])
        self.assertStampClears("example2000jittered: C1 changed")

    def test_a_linked_note_gained_a_claim(self):
        self.edit("kb/papers/example2000jittered.md", "\n\n## Implementation notes",
                  "\n- C5: Works in three dimensions too [A1] (Sec. 5, p. 6).\n\n## Implementation notes")
        self.assertStale("example2000jittered: new C5")
        self.assertStampClears("example2000jittered: new C5")

    def test_a_new_note_returned_by_a_stored_query_warns_until_stamped(self):
        self.write("kb/papers/new2002grid.md", helpers.derived_note("new2002grid", 2002))
        self.index()
        self.assertStale()  # the ranker doesn't return it yet
        self.order.insert(1, "new2002grid")
        message = 'new related note new2002grid for "grid run time linear"'
        self.assertStale(message)
        self.assertIn("%s:%d:" % (PAGE, self.block_line("query ")), self.stale()[0])
        self.assertStampClears(message)
        self.assertIn('query "grid run time linear": example2000jittered new2002grid sample1999grid '
                      'sample2001hashing\n', self.read(PAGE))

    def test_a_new_order_of_the_same_notes_or_a_note_leaving_the_top_does_not_warn(self):
        self.order.reverse()
        self.assertStale()
        self.order.remove("sample1999grid")
        self.assertStale()

    def test_a_new_note_the_page_links_does_not_warn_as_new_evidence(self):
        self.write("kb/papers/new2002grid.md", helpers.derived_note("new2002grid", 2002))
        self.index()
        self.order.append("new2002grid")
        self.edit(PAGE, "Use a grid.", "Use a grid ([[new2002grid#C1]]).")
        # Linked, so the block's notes say it joined; the query has nothing new to say.
        self.assertStale("written before new2002grid was linked or named")

    def test_a_query_added_or_removed(self):
        self.edit(PAGE, "queries: [grid run time linear]", "queries: [grid run time linear, accepted points apart]")
        self.assertStale('query "accepted points apart" added')
        self.assertStampClears('query "accepted points apart" added')
        self.edit(PAGE, "queries: [grid run time linear, accepted points apart]", "queries: [accepted points apart]")
        self.assertStale('query "grid run time linear" removed')
        self.assertIn("%s:%d:" % (PAGE, self.block_line('query "grid')), self.stale()[0])
        self.assertStampClears('query "grid run time linear" removed')
        self.assertNotIn('query "grid run time linear"', self.read(PAGE))
