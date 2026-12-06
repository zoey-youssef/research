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
