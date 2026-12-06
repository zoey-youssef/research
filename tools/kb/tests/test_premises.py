"""The Premises grammar (premises.parse) and `kb.py premises` on files without claim links.
Link resolution isn't built: its exit 2 is asserted in test_seams.py."""

from kb import premises
from kb.tests.helpers import RepoTest

PLAN = """# A plan

## Hypothesis

It works.

## Premises

%s

## Method

Do it.
"""


class PremisesTest(RepoTest):
    def lint(self, body, name="plan.md"):
        self.write(name, PLAN % body)
        return self.cli("premises", self.path(name))

    def test_parse(self):
        _, found, problems = premises.parse(PLAN % (
            "- P1: Grids are fast [[example2000jittered#C1]], [[sample1999grid#C2]]\n"
            "- P2: Our domain is a square (prior: we build it that way)\n"
            "- P3: Both forms, wrapped onto\n  a second line [[example2000jittered#C2]] (prior: also measured by us)"))
        self.assertEqual(problems, [])
        self.assertEqual([(p.num, p.claims, p.prior) for p in found], [
            (1, ["example2000jittered#C1", "sample1999grid#C2"], None),
            (2, [], "we build it that way"),
            (3, ["example2000jittered#C2"], "also measured by us")])

    def test_priors_only_pass(self):
        code, out, _ = self.lint("- P1: Our domain is a square (prior: we build it that way)")
        self.assertEqual(code, 0)
        self.assertEqual(out, "P1: Our domain is a square (prior: we build it that way)\n"
                              "  prior: we build it that way\n1 premise(s), 0 error(s), 0 warning(s)\n")

    def test_missing_section(self):
        self.write("plan.md", "# A plan\n\n```\n## Premises\n```\n")
        code, out, _ = self.cli("premises", self.path("plan.md"))
        self.assertEqual(code, 1)
        self.assertIn("plan.md: no `## Premises` section", out)

    def test_a_premise_needs_a_claim_link_or_a_prior(self):
        for body in ("- P1: Grids are fast",
                     "- P1: Grids are fast [[example2000jittered]]",      # a note link doesn't count
                     "- P1: Grids are fast [[example2000jittered#A1]]",   # nor an assumption link
                     "- P1: Grids are fast `[[example2000jittered#C1]]`",  # nor a link in code
                     "- P1: Grids are fast (prior: )"):
            code, out, _ = self.lint(body)
            self.assertEqual(code, 1, body)
            self.assertIn("plan.md:9: P1 rests on nothing", out)

    def test_format_errors(self):
        code, out, _ = self.lint("Some prose.\n- P1: A (prior: b)\n- P3: C (prior: d)")
        self.assertEqual(code, 1)
        self.assertIn("plan.md:9: not a premise", out)
        self.assertIn("plan.md:11: P3 is out of order", out)
        code, out, _ = self.lint("<!-- nothing yet -->")
        self.assertEqual(code, 1)
        self.assertIn("## Premises is empty", out)
        self.assertEqual(self.lint("- none")[0], 1)

    def test_a_code_block_is_reported_once_at_its_opening_fence(self):
        code, out, _ = self.lint("- P1: A (prior: b)\n\n```\n- P2: an example (prior: c)\n```\n\n- P2: C (prior: d)")
        self.assertEqual(code, 1)
        self.assertIn("plan.md:11: a code block is not a premise", out)
        self.assertEqual(out.count("plan.md:"), 1)  # not its content, not its closing fence
        self.assertIn("2 premise(s), 1 error(s)", out)

    def test_unreadable_file(self):
        code, out, err = self.cli("premises", self.path("nowhere.md"))
        self.assertEqual((code, out), (2, ""))
        self.assertIn("kb.py premises:", err)
