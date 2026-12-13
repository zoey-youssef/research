"""plan.md's decision rule, with values on and just under every boundary, the bootstrap
intervals and the training log's bins."""

KIND = "table"
WHAT = "each outcome of the rule with values on and just under every boundary, 5 and 4 of 100 games past stage 1 through gthrl's own summary; the bootstrap intervals of a mean, a rate and a difference; the training table's edges and sums"

CASES = (
    # score_mean, frames_mean, past_stage1_rate, outcome
    (26_058, 4_438, 0.0, "carry"),
    (26_057.9, 4_438, 0.0, "unclear"),
    (26_058, 4_437.9, 0.0, "unclear"),
    (0, 0, 0.05, "carry"),  # distance wins over everything
    (0, 0, 0.049, "drop"),
    (26_057.9, 4_437.9, 0.05, "carry"),
    (20_846, 3_994, 0.0, "unclear"),
    (20_845.9, 3_994, 0.0, "drop"),
    (20_846, 3_993.9, 0.0, "drop"),
    (90_000, 3_993.9, 0.0, "drop"),
    (20_845.9, 9_000, 0.0, "drop"),
    (18_642, 5_142, 0.0, "drop"),  # the pilot's training games, 2M to 3M
)


def run(smoke):
    from gthrl.evaluate import summarize

    import report
    import rule

    for score, frames, past, want in CASES:
        got = rule.outcome({"frames_mean": frames, "score_mean": score, "past_stage1_rate": past})
        assert got == want, "score %s, frames %s, past stage 1 %s: %s, not %s" % (score, frames, past, got, want)
    assert set(rule.FOLLOWS) == {c[3] for c in CASES}
    game = lambda i, stage: dict(seed=i, frames=5000, score=100, stage=stage, cleared=False, lives_lost=3, length=1000, truncated=False)  # noqa: E731
    for cleared, want in ((5, "carry"), (4, "drop")):
        assert rule.outcome(summarize([game(i, int(i < cleared)) for i in range(100)])) == want, "%d of 100 games past stage 1" % cleared

    # Intervals, against the normal approximation worked by hand.
    per_game = {m[0]: m[4] for m in report.MEASURES}
    near = lambda got, mid, se: abs(got[0] - (mid - 1.96 * se)) < 0.15 * se and abs(got[1] - (mid + 1.96 * se)) < 0.15 * se and got[2] == 0.95  # noqa: E731
    a = [dict(game(i, 0), score=float(i)) for i in range(100)]
    se = ((100**2 - 1) / 12 / 100) ** 0.5
    v, samples = report.resampled(a, per_game["score_mean"])
    assert v == 49.5 and near(report.interval(samples), 49.5, se), (v, report.interval(samples), se)
    assert report.interval(report.resampled([dict(g, score=5) for g in a], per_game["score_mean"])[1])[:2] == (5.0, 5.0)
    # Two sets with the same scores: their difference is 0, with sqrt(2) times one set's spread
    # (a paired resampling would give no spread at all).
    v, ci = report.difference(a, a, per_game["score_mean"])
    assert v == 0 and near(ci, 0.0, 2**0.5 * se), (v, ci, se)
    v, _ = report.difference([dict(g, score=g["score"] + 10) for g in a], a, per_game["score_mean"])
    assert abs(v - 10) < 1e-9, "the difference has the wrong sign or size: %r" % v
    # A rate is a ratio of sums, not a mean of ratios: 1 and 3 losses over 100 and 900 steps.
    assert report.resampled([dict(a[0], lives_lost=1, length=100), dict(a[0], lives_lost=3, length=900)], per_game["lives_lost_per_10k_steps"])[0] == 40.0

    # Rows of 10 steps up to 45, so the last rollout ends at 50: bins of 20 hold rows 1-2, 3-4
    # and 5; the row and the game at 60 are past the end.
    row = lambda i: dict(iteration=i, global_step=10 * i, reward_terms={"0": {"life_loss": i, "score": 1000 * i, "score_rise": 3 * i, "stage_clear": 0, "stage_bonus": 0}}, entropy=float(i), explained_variance=float("nan") if i == 1 else 0.5, approx_kl=0.0, clipfrac=0.0, shot_steps=4, shot_held_steps=1)  # noqa: E731
    ep = lambda step, frames: dict(global_step=step, frames=frames, score=frames, stage=0)  # noqa: E731
    got = report.bins([row(i) for i in range(1, 7)], [ep(20, 100), ep(30, 200), ep(40, 400), ep(50, 800), ep(60, 9)], width=20, end=45, batch=10, frameskip=4, weights={"life_loss": -1.0, "score_rise": 1.0})
    assert [(b["from"], b["to"], b["steps"], b["games"], b["frames_mean"]) for b in got] == [(0, 20, 20, 1, 100), (20, 40, 20, 2, 300), (40, 45, 10, 1, 800)], got
    b = got[1]
    assert (b["lives_lost_per_10k_steps"], b["points_per_1k_steps"], b["entropy"], b["counts"]["score_rise"]) == (3500.0, 350_000.0, 3.5, 21), b
    assert (b["shot_share"], b["shot_held_share"], b["presses_per_1k_steps"]) == (0.4, 0.25, 300.0) and b["shares"]["life_loss"] == 0.25, b
    assert got[0]["explained_variance"] == 0.5, got
    return "%d cases; 5 of 100 games past stage 1 carries, 4 doesn't; intervals and bins as worked by hand" % len(CASES)
