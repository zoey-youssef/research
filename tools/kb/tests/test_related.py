"""corpus.py, rank.py and `kb.py related`. The stubbed flags are asserted in test_seams.py."""

from kb import corpus, rank
from kb.repo import Repo
from kb.tests.helpers import RepoTest

C1 = "Run time is linear in the number of grid cells, for a fixed dimension"


class CorpusTest(RepoTest):
    def records(self):
        return corpus.records(Repo(self.root))

    def test_tokens(self):
        self.assertEqual(corpus.tokens("The Students' loss on Q*bert, and policy-distillation#C2 is"),
                         ["student", "loss", "q", "bert", "policy", "distillation", "c2"])

    def test_one_record_per_live_claim(self):
        ids = [r.id for r in self.records()]
        self.assertEqual(ids[:3], ["example2000jittered#C1", "example2000jittered#C2", "example2000jittered#C4"])
        self.assertEqual(len(ids), 9)  # three notes, C3 withdrawn in each; the `_` example is not a note
        r = self.records()[0]
        self.assertEqual((r.note_id, r.num, r.text, r.ref), ("example2000jittered", 1, C1, "Sec. 3, p. 3"))
        self.assertEqual((r.status, r.area, r.area2, r.tags), ("read", "graphics", "", ["sampling", "blue-noise", "example"]))
        self.assertEqual(r.assumptions, [("A1", "The dimension is fixed, so a cell's neighbourhood has a "
                                          "constant number of cells")])
        self.assertTrue(r.tldr.startswith("Places one random point per cell"))
        self.assertIsNone(r.verdict)
        self.assertEqual(self.records()[1].assumptions, [])  # `[]`: none, and recorded as none

    def test_unread_assumptions_are_none_not_empty(self):
        self.skim("kb/papers/sample2001hashing.md")
        self.assertEqual(self.messages(), [])
        by_id = {r.id: r for r in self.records()}
        self.assertIsNone(by_id["sample2001hashing#C2"].assumptions)
        self.assertIsNone(by_id["sample2001hashing#C2"].assumption_ids)
        self.assertEqual(by_id["sample2001hashing#C2"].status, "skimmed")


class RankTest(RepoTest):
    def test_overlap_order_ties_and_limit(self):
        records = corpus.records(Repo(self.root))
        ranked = rank.rank(corpus.tokens("accepted points apart"), records)
        # C2 holds all three words; the notes are copies, so ties go by claim id.
        self.assertEqual([r.id for _, r in ranked[:3]],
                         ["example2000jittered#C2", "sample1999grid#C2", "sample2001hashing#C2"])
        self.assertEqual(ranked[0][0], 3)
        self.assertEqual(len(rank.rank(corpus.tokens("accepted points apart"), records, 2)), 2)
        self.assertEqual(rank.rank(corpus.tokens("zebra"), records), [])
        self.assertEqual(rank.rank([], records), [])


class RelatedTest(RepoTest):
    def test_text_query_default_limit_and_no_hits(self):
        code, out, _ = self.cli("related", "accepted", "points", "apart")
        self.assertEqual(code, 0)
        self.assertEqual(out.split("\n")[0], "example2000jittered#C2 (read) []: Every pair of accepted points is at least r apart")
        self.assertEqual(len(out.strip().split("\n")), 9)  # under the default limit of 10
        self.assertEqual(self.cli("related", "accepted points apart", "--limit", "1")[1].count("\n"), 1)
        self.assertEqual(self.cli("related", "zebra")[:2], (0, "no related claims\n"))
        self.assertEqual(self.cli("related", "the")[:2], (0, "no related claims\n"))
        self.assertEqual(self.cli("related", "grid")[1], self.cli("related", "grid")[1])  # same tree, same output

    def test_claim_query_leaves_out_its_note(self):
        code, out, _ = self.cli("related", "sample1999grid#C1")
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("example2000jittered#C1 (read) [A1]: " + C1 + "\n"))
        self.assertNotIn("sample1999grid#", out)

    def test_unknown_withdrawn_and_bad_limit(self):
        self.assertEqual(self.cli("related", "nobody2000x#C1"), (2, "", "kb.py related: unknown id: nobody2000x#C1\n"))
        self.assertEqual(self.cli("related", "sample1999grid#C9")[2], "kb.py related: unknown id: sample1999grid#C9\n")
        self.assertEqual(self.cli("related", "sample1999grid#C3"),
                         (2, "", "kb.py related: withdrawn claim: sample1999grid#C3\n"))
        self.assertEqual(self.cli("related", "grid", "--limit", "0")[0], 2)

    def test_exactly_one_of_a_query_and_note(self):
        self.assertEqual(self.cli("related"), (2, "", "kb.py related: give a query or --note <id>\n"))
        self.assertEqual(self.cli("related", "grid", "--note", "example2000jittered"),
                         (2, "", "kb.py related: give a query or --note <id>, not both\n"))
        self.assertEqual(self.cli("related", "--limit", "5")[0], 2)

    def test_limit_defaults_are_applied_by_related(self):
        from kb import related
        from kb.repo import Repo
        self.assertEqual((related.DEFAULT_LIMIT, related.NOTE_LIMIT), (10, 3))
        repo = Repo(self.root)
        self.assertEqual(len(related.related(repo, "grid")), 9)  # under the default of 10
        self.assertEqual(len(related.related(repo, "grid", 4)), 4)
        self.assertEqual(self.cli("related", "grid", "--limit", "10")[1], self.cli("related", "grid")[1])

    def test_unread_assumptions_show_as_not_read_yet(self):
        self.skim("kb/papers/sample2001hashing.md")
        out = self.cli("related", "accepted points apart")[1]
        self.assertIn("sample2001hashing#C2 (skimmed) [not read yet]: Every pair", out)
