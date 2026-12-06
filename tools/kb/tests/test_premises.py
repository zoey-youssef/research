"""The Premises grammar (premises.parse), `kb.py premises` with its claim links resolved, and
`kb.py check`'s rule for proposed experiment plans (docs/kb-use.md and docs/experiments.md,
"Premises")."""

import os
import tempfile
from unittest import mock

from kb import new, premises
from kb.tests import fixtures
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


class LinkTest(RepoTest):
    """Claim links resolved against the KB of the repo kb.py runs in."""

    def lint(self, body, path=None):
        path = path or self.path("plan.md")
        with open(path, "w", encoding="utf-8") as f:
            f.write(PLAN % body)
        return self.cli("premises", path)

    def test_each_cited_claim_prints_with_its_status_verdict_and_assumptions(self):
        code, out, err = self.lint(
            "- P1: Grids are fast [[example2000jittered#C1]], [[sample1999grid#C2]],\n"
            "  again [[example2000jittered#C1]] beside [[example2000jittered]] (prior: we measured it)\n"
            "- P2: Fewer points [[example2000jittered#C4]]")
        self.assertEqual((code, err), (0, ""))
        a = {1: "The dimension is fixed, so a cell's neighbourhood has a constant number of cells",
             2: "The domain is the unit square in 2D",
             3: "Candidates in different cells are drawn independently"}
        self.assertEqual(out.split("\n"), [
            "P1: Grids are fast [[example2000jittered#C1]], [[sample1999grid#C2]], again "
            "[[example2000jittered#C1]] beside [[example2000jittered]] (prior: we measured it)",
            "  example2000jittered#C1 (read) [A1]: Run time is linear in the number of grid cells, for a fixed dimension",
            "    A1: " + a[1],
            "  sample1999grid#C2 (read) []: Every pair of accepted points is at least r apart",
            "  prior: we measured it",
            "P2: Fewer points [[example2000jittered#C4]]",
            "  example2000jittered#C4 (read) [A2, A3]: Accepts 0.6 ± 0.05 times as many points as dart "
            "throwing, over 10 runs",
            "    A2: " + a[2],
            "    A3: " + a[3],
            "2 premise(s), 0 error(s), 0 warning(s)",
            ""])

    def test_a_link_that_does_not_resolve_is_an_error(self):
        code, out, _ = self.lint("- P1: Grids are fast [[nobody2000x#C1]]\n"
                                 "- P2: Faster [[example2000jittered#C9]] (prior: a hunch)")
        self.assertEqual(code, 1)
        self.assertIn("plan.md:9: P1: link [[nobody2000x#C1]] doesn't resolve: no note nobody2000x", out)
        self.assertIn("plan.md:10: P2: link [[example2000jittered#C9]] doesn't resolve: "
                      "example2000jittered has no C9", out)
        # The premises still print, without the claims that didn't resolve.
        self.assertIn("P2: Faster [[example2000jittered#C9]] (prior: a hunch)\n  prior: a hunch\n", out)
        self.assertTrue(out.endswith("2 premise(s), 2 error(s), 0 warning(s)\n"))

    def test_the_example_note_is_not_a_claim_to_rest_on(self):
        code, out, _ = self.lint("- P1: Grids are fast [[_example#C1]]")
        self.assertEqual(code, 1)
        self.assertIn("P1: link [[_example#C1]] doesn't resolve: no note _example", out)

    def test_a_zero_padded_number_names_the_same_claim(self):
        self.write("experiments/%s/plan.md" % fixtures.EXP, fixtures.plan())
        self.write("experiments/%s/results.json" % fixtures.EXP,
                   fixtures.results(verdict="contradicts", exploratory=False))
        code, out, _ = self.lint("- P1: Grids are fast [[example2000jittered#C01]]")
        self.assertEqual(code, 0)
        self.assertIn("plan.md:9: warning: P1 cites [[example2000jittered#C1]], whose latest verdict is "
                      "contradicts", out)
        self.assertIn("  example2000jittered#C1 (read, contradicts) [A1]: Run time", out)
        self.assertIn("1 premise(s), 0 error(s), 1 warning(s)", out)
        # Both forms on one line: one claim, listed once.
        code, out, _ = self.lint("- P1: Grids are fast [[example2000jittered#C01]], again "
                                 "[[example2000jittered#C1]]")
        self.assertEqual(code, 0)
        self.assertIn("plan.md:9: warning: P1 cites [[example2000jittered#C1]], whose latest verdict is "
                      "contradicts", out)
        self.assertEqual(out.count("  example2000jittered#C1 (read, contradicts) [A1]"), 1)
        self.assertIn("1 premise(s), 0 error(s), 1 warning(s)", out)

    def test_a_withdrawn_claim_is_an_error(self):
        code, out, _ = self.lint("- P1: Many points [[example2000jittered#C3]], [[example2000jittered#C4]]")
        self.assertEqual(code, 1)
        self.assertIn("plan.md:9: P1 cites [[example2000jittered#C3]], which is withdrawn (the paper "
                      "reports 0.6 of dart throwing's count, not 0.9; see C4)", out)
        self.assertIn("  example2000jittered#C4 (read)", out)
        self.assertNotIn("  example2000jittered#C3", out)
        self.assertIn("1 premise(s), 1 error(s), 0 warning(s)", out)

    def test_a_claim_of_a_skimmed_note_is_a_warning(self):
        self.skim("kb/papers/sample1999grid.md")
        code, out, _ = self.lint("- P1: Spaced [[sample1999grid#C2]]")
        self.assertEqual(code, 0)
        self.assertIn("plan.md:9: warning: P1 cites [[sample1999grid#C2]] of a skimmed note", out)
        self.assertIn("  sample1999grid#C2 (skimmed) [not read yet]: Every pair of accepted points is at "
                      "least r apart\n    not read yet\n", out)
        self.assertIn("1 premise(s), 0 error(s), 1 warning(s)", out)

    def test_a_claim_whose_latest_verdict_contradicts_is_a_warning(self):
        self.write("experiments/%s/plan.md" % fixtures.EXP, fixtures.plan())
        self.write("experiments/%s/results.json" % fixtures.EXP,
                   fixtures.results(verdict="contradicts", exploratory=False))
        code, out, _ = self.lint("- P1: Grids are fast [[example2000jittered#C1]]")
        self.assertEqual(code, 0)
        self.assertIn("plan.md:9: warning: P1 cites [[example2000jittered#C1]], whose latest verdict is "
                      "contradicts (%s)" % fixtures.EXP, out)
        self.assertIn("  example2000jittered#C1 (read, contradicts) [A1]", out)
        self.assertIn("1 premise(s), 0 error(s), 1 warning(s)", out)
        # Another verdict is shown but doesn't warn.
        self.write("experiments/%s/results.json" % fixtures.EXP,
                   fixtures.results(verdict="supports", exploratory=False))
        code, out, _ = self.lint("- P1: Grids are fast [[example2000jittered#C1]]")
        self.assertEqual(code, 0)
        self.assertIn("  example2000jittered#C1 (read, supports) [A1]", out)
        self.assertIn("0 warning(s)", out)

    def test_errors_and_warnings_print_together_in_line_order(self):
        self.skim("kb/papers/sample1999grid.md")
        code, out, _ = self.lint("- P1: Spaced [[sample1999grid#C2]]\n- P2: Nothing\n- P3: Gone [[nobody2000x#C1]]")
        self.assertEqual(code, 1)
        problems = [l for l in out.split("\n") if l.startswith(self.path("plan.md"))]
        self.assertEqual([l.split(":")[1] for l in problems], ["9", "10", "11"])
        self.assertIn("3 premise(s), 2 error(s), 1 warning(s)", out)

    def test_a_file_outside_the_repo_resolves_against_this_kb(self):
        with tempfile.TemporaryDirectory() as elsewhere:
            path = os.path.join(elsewhere, "plan.md")
            code, out, _ = self.lint("- P1: Grids are fast [[example2000jittered#C1]]", path=path)
            self.assertEqual(code, 0)
            self.assertIn("  example2000jittered#C1 (read) [A1]", out)
            code, out, _ = self.lint("- P1: Grids are fast [[nobody2000x#C1]]", path=path)
            self.assertEqual(code, 1)
            self.assertIn("%s:9: P1: link [[nobody2000x#C1]] doesn't resolve" % path, out)


CUT_OVER = "2026-03-01"
IN_FORCE = "2026-03-04-grid-speed"  # dated after CUT_OVER
SECTION = "## Premises\n\n%s\n\n## Success criteria"


@mock.patch.object(premises, "PREMISES_FROM", CUT_OVER)
class CheckPlansTest(RepoTest):
    """`kb.py check` requires the section, and the lint, in proposed plans from the cut-over."""

    def plan(self, premises_body=None, exp_id=IN_FORCE, status="proposed", approved=""):
        text = fixtures.plan(exp_id, status=status, approved=approved)
        if premises_body is not None:
            text = text.replace("## Success criteria", SECTION % premises_body)
        self.write("experiments/%s/plan.md" % exp_id, text)
        self.index()
        return "experiments/%s/plan.md" % exp_id

    def test_a_proposed_plan_from_the_cut_over_needs_the_section(self):
        rel = self.plan()
        self.assertError("no `## Premises` section", path=rel)
        self.assertNotIn(":0:", "\n".join(self.messages()))  # no line for a missing section
        self.plan("- P1: Grids are fast [[example2000jittered#C1]]")
        self.assertClean()

    def test_the_lint_errors_are_errors_at_the_plan_lines(self):
        rel = self.plan("- P1: Grids are fast\n- P3: Gone [[nobody2000x#C1]]\n- P4: Gone [[example2000jittered#C3]]")
        msgs = [m for m in self.messages() if m.startswith(rel)]
        line = self.read(rel).split("\n").index("- P1: Grids are fast") + 1
        self.assertEqual(msgs, [
            "%s:%d: P1 rests on nothing: link the claim it rests on ([[id#C<n>]]) or write "
            "(prior: <why>) (docs/kb-use.md, Premises)" % (rel, line),
            "%s:%d: P3 is out of order: premises are P1, P2, ... in order, with none missing "
            "(expected P2)" % (rel, line + 1),
            "%s:%d: P3: link [[nobody2000x#C1]] doesn't resolve: no note nobody2000x "
            "(docs/kb-use.md, Premises)" % (rel, line + 1),
            "%s:%d: P4 is out of order: premises are P1, P2, ... in order, with none missing "
            "(expected P3)" % (rel, line + 2),
            "%s:%d: P4 cites [[example2000jittered#C3]], which is withdrawn (the paper reports 0.6 of "
            "dart throwing's count, not 0.9; see C4): cite the claim that replaces it "
            "(docs/kb-use.md, Premises)" % (rel, line + 2)])

    def test_the_lint_warnings_are_warnings(self):
        self.skim("kb/papers/sample1999grid.md")
        rel = self.plan("- P1: Spaced [[sample1999grid#C2]]")
        self.assertClean()
        self.assertTrue([m for m in self.messages(level="warning")
                         if m.startswith(rel) and "warning: P1 cites [[sample1999grid#C2]] of a skimmed note" in m])

    def test_history_is_exempt(self):
        self.plan(exp_id="2026-02-28-grid-speed")  # before the cut-over
        self.plan(status="approved", approved="zach-youssef 2026-03-05")
        self.plan(exp_id="2026-03-05-grid-done", status="done", approved="zach-youssef 2026-03-05")
        self.plan(exp_id="2026-03-06-grid-dropped", status="abandoned")
        self.assertEqual([m for m in self.messages() if "Premises" in m], [])

    def test_the_cut_over_day_is_in_force(self):
        self.assertTrue(premises.in_force(CUT_OVER + "-x"))
        self.assertFalse(premises.in_force("2026-02-28-x"))
        self.assertTrue(premises.in_force("2026-02-30-x"))  # not a date: not exempt
        with mock.patch.object(premises, "PREMISES_FROM", None):
            self.assertFalse(premises.in_force(CUT_OVER + "-x"))
            rel = self.plan()
            self.assertEqual([m for m in self.messages() if m.startswith(rel)], [])

    def test_a_scaffolded_experiment_fails_check_until_its_premises_are_labelled(self):
        rel = new.new_experiment(self.root, "grid-speed", today="2026-03-04")
        self.assertError("P1 rests on nothing", path=rel)
        self.edit(rel, "- P1: <a statement the plan takes as given, with its claim link or its prior>",
                  "- P1: The domain is the unit square (prior: we generate it)")
        self.assertEqual([m for m in self.messages() if m.startswith(rel) and "Premises" in m], [])
