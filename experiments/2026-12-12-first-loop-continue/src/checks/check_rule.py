"""plan.md's decision rule, with values on and just under every boundary, the bootstrap interval
and the training log's bins."""

import criteria

KIND = "table"
WHAT = "each outcome of the rule with values on and just under every boundary, 3 and 2 of 30 games past stage 1 through gthrl's own summary; the bootstrap interval; the per-million bins' edges and sums"

CASES = (
    # frames_mean, score_mean, past_stage1_rate, outcome
    (8876, 41692, 0.0, "learned"),
    (8876, 41692, 1.0, "learned"),
    (20000, 90000, 0.5, "learned"),
    (8875.97, 41692, 0.0, "stalled"),
    (8875.97, 90000, 0.1, "progressing"),
    (8876, 41691.9, 0.0, "progressing"),
    (8876, 0, 0.0, "progressing"),
    (8875.97, 41691.9, 0.1, "progressing"),
    (0, 0, 0.1, "progressing"),
    (8875.97, 0, 0.0999, "stalled"),
    (7444.87, 15780, 0.0, "stalled"),  # the pilot at 10M
    (4438.21, 20846, 0.0, "stalled"),  # random play
)


def run(smoke):
    from gthrl.evaluate import summarize

    import report

    for frames, score, past, want in CASES:
        got = criteria.outcome({"frames_mean": frames, "score_mean": score, "past_stage1_rate": past})
        assert got == want, "frames %s, score %s, past stage 1 %s: %s, not %s" % (frames, score, past, got, want)
    assert set(criteria.FOLLOWS) == {c[3] for c in CASES}
    for cleared, want in ((3, "progressing"), (2, "stalled")):
        played = [dict(seed=i, frames=5000, score=100, stage=int(i < cleared), cleared=False, lives_lost=3, length=1000, truncated=False) for i in range(30)]
        assert criteria.outcome(summarize(played)) == want, "%d of 30 games past stage 1" % cleared

    xs = [float(x) for x in range(30)]
    lo, hi, level = report.boot_mean(xs)
    se = (sum((x - 14.5) ** 2 for x in xs) / 30 / 30) ** 0.5
    assert level == 0.95 and abs(lo - (14.5 - 1.96 * se)) < 0.15 * se and abs(hi - (14.5 + 1.96 * se)) < 0.15 * se, (lo, hi, se)
    assert report.boot_mean(xs) == (lo, hi, level) and report.boot_mean([5.0] * 30)[:2] == (5.0, 5.0)

    # Two steps of 10 a row: 10 and 20 belong to the first bin of 20, 30 and 40 to the second.
    row = lambda i, n: dict(iteration=i, global_step=10 * i, reward_terms={"0": {"life_loss": n, "score": 1000 * n, "stage_clear": 0}}, entropy=float(i), explained_variance=float("nan") if i == 1 else 0.5, approx_kl=0.0, clipfrac=0.0, shot_steps=4, shot_held_steps=1)  # noqa: E731
    ep = lambda step, frames: dict(global_step=step, frames=frames, length=10, score=frames, stage=0, lives_lost=3)  # noqa: E731
    got = report.bins([row(i, i) for i in (1, 2, 3, 4)], [ep(20, 100), ep(30, 200), ep(40, 400)], width=20, batch=10, frameskip=4, weights={"stage_clear": 1.0, "life_loss": -1.0, "score": 0.00001})
    assert [(b["from"], b["to"], b["games"], b["frames_mean"]) for b in got] == [(0, 20, 1, 100), (20, 40, 2, 300)], got
    b = got[1]
    assert (b["lives_lost_per_10k_steps"], b["points_per_1k_steps"], b["entropy"]) == (3500.0, 350_000.0, 3.5), b
    assert (b["shot_share"], b["shot_held_share"], b["presses_per_1k_steps"], b["played_frames_mean"]) == (0.4, 0.25, 300.0, 40), b
    assert got[0]["explained_variance"] == 0.5 and abs(b["share_life_loss"] - 7 / 7.07) < 1e-12, got
    return "%d cases; 3 of 30 is progressing, 2 of 30 stalled; interval and bins as worked by hand" % len(CASES)
