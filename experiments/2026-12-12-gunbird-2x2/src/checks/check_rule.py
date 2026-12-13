"""plan.md's rule at and beside every boundary, and the two chances it states."""

import itertools
from fractions import Fraction

KIND = "table, exhaustive"
WHAT = "each reading and outcome of the rule with values on and beside every boundary, ties as half wins, and the 2% and 4% plan.md states for a clear reading by luck, by counting all 400 arrangements"


def ranks(wins, n=3):
    """(a, b): two lists of ``n`` distinct numbers of which ``a`` wins exactly ``wins`` pairs."""
    for low in itertools.combinations(range(2 * n), n):
        a, b = list(low), [i for i in range(2 * n) if i not in low]
        if sum(x > y for x in a for y in b) == wins:
            return a, b
    raise AssertionError(wins)


def run(smoke):
    import rule

    for won, want in ((18, rule.CLEARLY_FARTHER), (16, rule.CLEARLY_FARTHER), (15.5, rule.NOT_SETTLED), (9, rule.NOT_SETTLED), (2.5, rule.NOT_SETTLED), (2, rule.CLEARLY_LESS), (0, rule.CLEARLY_LESS)):
        assert rule.reading(won, 18) == want, (won, rule.reading(won, 18))
    assert rule.wins([1, 2, 3], [2, 2, 0]) == 1 + 2 + 3 == 6 and rule.wins([5], [5]) == 0.5 and rule.wins([3, 4, 5], [0, 1, 2]) == 9

    # Both choices, from runs placed so that each comparison has a known number of wins.
    for i, j in itertools.product(range(10), repeat=2):
        (a, b), (c, d) = ranks(i), ranks(j)
        cells = {"lstm": a, "stack": b, "lstm-kick": c, "stack-kick": d}
        assert rule.choices(cells)["history_wins"][:2] == (i + j, 18), (i, j)
        assert rule.choices({"stack-kick": a, "stack": b, "lstm-kick": c, "lstm": d})["kickstart_wins"][:2] == (i + j, 18), (i, j)

    # By luck: every way to deal 6 ranks to 3 and 3 runs, in both networks, equally likely.
    per = [sum(x > y for x in low for y in set(range(6)) - set(low)) for low in itertools.combinations(range(6), 3)]
    totals = [x + y for x, y in itertools.product(per, per)]
    far, less = (Fraction(sum(rule.reading(t, 18) == r for t in totals), len(totals)) for r in (rule.CLEARLY_FARTHER, rule.CLEARLY_LESS))
    assert len(totals) == 400 and far == less and round(100 * far) == 2 and round(100 * (far + less)) == 4, (far, less)

    def runs(**cells):
        return {c: [{"distance_mean": v, "past_stage1_rate": p, "score_mean": s} for v in vs] for c, (vs, p, s) in cells.items()} | {}

    def outcome(stack, lstm, kick=((1, 1, 1), 0, 0), lkick=((2, 2, 2), 0, 0), high=5.0):
        r = runs(stack=stack, lstm=lstm)
        r.update({"stack-kick": runs(x=kick)["x"], "lstm-kick": runs(x=lkick)["x"]})
        return rule.outcome(r, high)

    eight, other = ranks(8)
    a, b = [10 + x for x in eight], [10 + x for x in other]
    got = outcome((a, 0.0, 1), (b, 0.5, 9))
    assert (got["outcome"], got["best"], got["wins"], got["suggested"]) == ("winner", "stack", 8, "stack"), got
    seven, other = ranks(7)
    a, b = [10 + x for x in seven], [10 + x for x in other]
    for (pa, sa), (pb, sb), want in (((0.0, 1), (0.1, 0), "lstm"), ((0.1, 0), (0.0, 9), "stack"), ((0.1, 1), (0.1, 2), "lstm"), ((0.1, 2), (0.1, 1), "stack"), ((0.1, 1), (0.1, 1), "stack")):
        got = outcome((a, pa, sa), (b, pb, sb))
        assert (got["outcome"], got["wins"], got["suggested"]) == ("close", 7, want), (got, want)
    # 7 wins and a tie are 7.5: still close. 8.5 isn't.
    assert outcome(([10, 12, 13], 0, 0), ([9, 10, 11], 0, 0))["wins"] == 7.5 and outcome(([10, 12, 13], 0, 0), ([9, 10, 11], 0, 0))["outcome"] == "close"
    assert outcome(([10, 12, 13], 0, 0), ([9, 9, 10], 0, 0))["outcome"] == "winner"
    # Random play's interval comes first: on it isn't above it.
    assert outcome(([5, 5, 5], 1, 9), ([1, 1, 1], 0, 0))["outcome"] == "no winner" and outcome(([5, 5, 5.1], 1, 9), ([1, 1, 1], 0, 0))["outcome"] == "winner"
    assert set(rule.FOLLOWS) == {"no winner", "winner", "close"}
    return "every boundary of 18 pairs and of 9; 100 pairs of win counts; by luck %s one way and %s either way" % (far, far + less)
