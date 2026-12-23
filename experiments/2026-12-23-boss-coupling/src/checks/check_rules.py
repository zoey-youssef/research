"""plan.md's rules on numbers worked by hand, at their boundaries."""

KIND = "hand-worked"
WHAT = "what an agent, an arm and the coupling come to, one game on either side of every bar; every pattern of arms has its meaning, and the arm to keep is the one with the higher reach; harms that overlap aren't called help, and a stopped run leaves the coupling unsaid; the look at 1M steps stops on too few kills near the clear or too few presses, only where the arm has that change, and says nothing on too few games"


def run(smoke):
    from boss import rules as R
    from boss import settings as S

    bar = lambda k, start, stored: R.reach_bar((k, 300), (start, 300), (stored, 300))  # noqa: E731
    assert bar(78, 60, 50) and not bar(77, 60, 50) and not bar(78, 50, 61) and bar(79, 50, 61)
    assert [R.presses(*x) for x in ((9, 1000), (10, 1000), (249, 1000), (250, 1000), (0, 0))] == [R.STOPPED_USING, R.STAYED_RARE, R.STAYED_RARE, R.CLIMBED, R.STOPPED_USING]
    good = dict(reach=(100, 300), start=(60, 300), stored=(60, 300), kills=236, pressed=50, steps=1000, stopped=None)
    passes = lambda arm=S.BOTH, name="C-seed1", **change: R.agent(arm, name, **{**good, **change})["passes"]  # noqa: E731
    assert passes() and not passes(kills=235) and not passes(name="LR-seed1", kills=252) and passes(name="LR-seed1", kills=253) and not passes(reach=(77, 300)) and not passes(stopped="x")
    assert not passes(pressed=9) and passes(pressed=900) and passes(arm=S.WHOLE, pressed=0) and R.agent(S.WHOLE, "C-seed1", **good)["presses"] is None
    assert [R.arm(p) for p in ([True, True], [True, False], [False, False], [True], [])] == [R.WORKS, R.UNSETTLED, R.NOT_SHOWN, R.UNSETTLED, R.NOT_SHOWN]
    assert len(R.MEANING) == 8 and all((a, b, c) in R.MEANING for a in (True, False) for b in (True, False) for c in (True, False))
    cell = lambda n, w, b, both: {S.NEITHER: (n, 300), S.WHOLE: (w, 300), S.BOMB: (b, 300), S.BOTH: (both, 300)}  # noqa: E731
    # (both - whole) - (bomb - neither): 30 games of 300 are 10 points.
    for first, second, want in ((cell(60, 60, 60, 90), cell(60, 60, 60, 90), R.HELP), (cell(60, 60, 60, 90), cell(60, 60, 60, 89), R.UNSEEN), (cell(60, 60, 60, 160), cell(60, 60, 60, 60), R.UNSEEN), (cell(60, 60, 60, 119), cell(60, 60, 60, 61), R.HELP),
                                (cell(60, 90, 90, 90), cell(60, 90, 90, 90), R.HINDER), (cell(60, 90, 90, 120), cell(60, 90, 90, 120), R.UNSEEN), (cell(60, 90, 90, 91), cell(60, 90, 90, 90), R.UNSEEN)):
        got, each = R.coupled([first, second])
        assert got == want, (first, second, got)
    # Review 1's two cases, 5 points and more of harm that don't add up, and the bounds of "the best of the four".
    for one, want in ((cell(57, 27, 24, 24), R.LOSSES), (cell(57, 102, 12, 90), R.LOSSES), (cell(60, 60, 30, 60), R.LOSSES), (cell(60, 60, 30, 61), R.HELP), (cell(60, 90, 30, 90), R.LOSSES), (cell(60, 90, 30, 91), R.HELP)):
        assert R.coupled([one, one])[0] == want, (one, want)
    assert R.coupled([cell(60, 60, 60, 120), cell(60, 90, 30, 90)])[0] == R.LOSSES  # for both agents
    assert R.coupled([cell(60, 60, 60, 160)] * 2, stopped=True)[0] == R.UNSAID
    arms = lambda *w: dict(zip((S.WHOLE, S.BOMB, S.BOTH), (R.WORKS if x else R.UNSETTLED for x in w)))  # noqa: E731
    counts = lambda w, b, both: {S.WHOLE: [(w, 300)] * 2, S.BOMB: [(b, 300)] * 2, S.BOTH: [(both, 300)] * 2}  # noqa: E731
    assert [R.keep(arms(*w), counts(*c)) for w, c in (((1, 0, 1), (90, 200, 91)), ((1, 0, 1), (90, 200, 90)), ((1, 0, 1), (91, 200, 90)), ((0, 0, 0), (90, 90, 90)), ((1, 1, 1), (80, 95, 90)))] == [S.BOTH, S.WHOLE, S.WHOLE, None, S.BOMB]
    assert [float(x) for x in R.coupled([cell(60, 90, 75, 120), cell(60, 60, 60, 60)])[1]] == [0.05, 0.0]
    # The look: 40 games near the clear since 750,000 steps, so 8 kills are enough.
    f, game = S.FULL, lambda kill, ds=200, step=800_000, late=1: {"global_step": step, "terms": {"late": late, "late_ds": ds, "first_kill": kill}}
    near = lambda kills, n=40: [game(1)] * kills + [game(0)] * (n - kills) + [game(1, ds=99), game(1, ds=401), game(1, step=750_000), game(1, late=0)] * 20  # noqa: E731
    row = lambda share, step=950_000: {"global_step": step, "bomb_share": share}  # noqa: E731
    many, few = [row(0.0, 900_000), row(0.01), row(0.01)], [row(0.9, 900_000), row(0.01), row(0.0099)]
    assert R.early(S.WHOLE, near(8), few, f) is None and "7 kills in 40" in R.early(S.WHOLE, near(7), many, f) and R.early(S.WHOLE, near(0, 29), many, f) is None and R.early(S.WHOLE, near(0, 30), many, f)
    assert R.early(S.BOMB, near(0), many, f) is None and "bomb" in R.early(S.BOMB, near(40), few, f) and "bomb" in R.early(S.BOTH, near(40), few, f) and "kills" in R.early(S.BOTH, near(0), few, f) and R.early(S.BOTH, near(40), many, f) is None
    return "46 cases"
