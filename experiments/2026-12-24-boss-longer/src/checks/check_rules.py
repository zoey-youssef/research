"""plan.md's rules on numbers worked by hand, at their boundaries."""

KIND = "hand-worked"
WHAT = "whether an agent meets its bars, one game on either side of each; what the two agents come to; the check at 4M stops at 52 games and not at 53"


def run(smoke):
    from boss import rules as R

    passes = lambda name, reach, kills, stopped=None: R.agent(name, reach=reach, kills=kills, stopped=stopped)["passes"]  # noqa: E731
    assert passes("C-seed1", 80, 236) and not passes("C-seed1", 79, 236) and not passes("C-seed1", 80, 235)
    assert passes("LR-seed1", 70, 253) and not passes("LR-seed1", 69, 253) and not passes("LR-seed1", 70, 252) and not passes("LR-seed1", 70, 253, "x")
    assert [R.both(p) for p in ([True, True], [True, False], [False, True], [False, False], [True], [])] == [R.WORKS, R.UNSETTLED, R.UNSETTLED, R.NOT_SHOWN, R.UNSETTLED, R.NOT_SHOWN]
    assert set(R.MEANING) == {R.WORKS, R.UNSETTLED, R.NOT_SHOWN}
    assert R.look(0) and "52 of its games" in R.look(52) and R.look(53) is None and R.look(300) is None
    return "17 cases"
