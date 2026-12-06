"""`kb.py claims`. The table pasted into a question page is in test_seams.py."""

from kb.tests.helpers import RepoTest


class ClaimsTest(RepoTest):
    def test_table(self):
        self.skim("kb/papers/sample2001hashing.md")
        code, out, _ = self.cli("claims", "linear", "run", "time", "accepted")
        self.assertEqual(code, 0)
        lines = out.strip().split("\n")
        self.assertEqual(lines[:2], ["| Claim | Says | Assumptions | Status | Verdict |", "|---|---|---|---|---|"])
        self.assertIn("| [[example2000jittered#C1]] | Run time is linear in the number of grid cells, for a "
                      "fixed dimension | [[example2000jittered#A1]] | read | - |", lines)
        self.assertIn("| [[example2000jittered#C2]] | Every pair of accepted points is at least r apart "
                      "| none | read | - |", lines)
        self.assertTrue([l for l in lines if l.startswith("| [[sample2001hashing#C1]] |")
                         and l.endswith("| not read yet | skimmed | - |")])

    def test_limit_and_no_hits(self):
        self.assertEqual(len(self.cli("claims", "grid", "--limit", "2")[1].strip().split("\n")), 4)
        self.assertEqual(self.cli("claims", "zebra")[:2], (0, "no related claims\n"))
        self.assertEqual(self.cli("claims", "grid", "--limit", "0")[0], 2)
        self.assertEqual(self.cli("claims", "nobody2000x#C1")[::2], (2, "kb.py claims: unknown id: nobody2000x#C1\n"))


class FormatTest(RepoTest):
    """Formatting over a fixed list of records, so it doesn't depend on rank order."""

    def records(self):
        from kb import corpus
        from kb.repo import Repo
        return {r.id: r for r in corpus.records(Repo(self.root))}

    def test_rows_are_grouped_by_note_in_order_of_each_notes_best_claim(self):
        from kb import claims
        by_id = self.records()
        found = [(9.0, by_id["sample1999grid#C2"]), (8.0, by_id["example2000jittered#C4"]),
                 (7.0, by_id["sample1999grid#C1"]), (6.0, by_id["example2000jittered#C1"]),
                 (5.0, by_id["sample2001hashing#C4"]), (4.0, by_id["sample1999grid#C4"])]
        self.assertEqual([r.id for r in claims.grouped(found)],
                         ["sample1999grid#C2", "sample1999grid#C1", "sample1999grid#C4",
                          "example2000jittered#C4", "example2000jittered#C1", "sample2001hashing#C4"])

    def test_cells(self):
        from kb import claims, compat
        by_id = self.records()
        r = by_id["example2000jittered#C4"]
        r.text = "Accepts a | b points, " + "and more words " * 20 + "in all"
        r.verdict = "contradicts"
        lines = claims.rows([r, by_id["example2000jittered#C2"]])
        self.assertEqual(lines[0], "| Claim | Says | Assumptions | Status | Verdict |")
        self.assertEqual(len(lines), 4)  # a long claim stays on one row
        self.assertEqual(lines[2], "| [[example2000jittered#C4]] | Accepts a \\| b points, " + "and more words " * 20
                         + "in all | [[example2000jittered#A2]], [[example2000jittered#A3]] | read | contradicts |")
        self.assertEqual(len(compat.split_row(lines[2])), 5)
        self.assertEqual(lines[3], "| [[example2000jittered#C2]] | Every pair of accepted points is at least r apart "
                                   "| none | read | - |")

    def test_the_table_groups_a_real_query(self):
        out = self.cli("claims", "accepted", "points", "apart", "linear")[1]
        notes = [l.split("]]")[0].split("[[")[1].split("#")[0] for l in out.strip().split("\n")[2:]]
        self.assertEqual(notes, sorted(notes, key=notes.index))  # each note's rows together
        self.assertEqual(len(notes), 9)
