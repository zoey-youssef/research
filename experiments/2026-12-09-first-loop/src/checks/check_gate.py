"""plan.md, "Correctness checks": the stop rule, the "learned" bar and both criteria on
made-up evaluation tables."""

import criteria

KIND = "table"
WHAT = "go and stop, the learned bar with its random score floor, the stopped run's placeholders, each verdict of each criterion with the near misses, the budget rule"

RND = {"random_frames_mean": 1000.0, "random_score_mean": 100.0, "random_score_sd": 60.0}


def s(frames, score, clear=0.0, stage=0.0):
    return {"frames_mean": frames, "score_mean": score, "clear_rate": clear, "stage_mean": stage}


def run(smoke):
    cases = 0

    def eq(got, want, what):
        nonlocal cases
        cases += 1
        if got != want:
            raise AssertionError("%s: %r, expected %r" % (what, got, want))

    eq(criteria.gate(s(2000, 230), RND), True, "go at the bar")
    eq(criteria.gate(s(1999, 1000), RND), False, "stop: frames under 2x")
    eq(criteria.gate(s(5000, 199), RND), False, "stop: score under 2x")
    eq(criteria.gate(s(5000, 220), RND), False, "stop: score at mean + 2 SD (220) is not above it")
    eq(criteria.gate(s(5000, 220.5), RND), True, "go: just above the floor")
    eq(criteria.gate(s(5000, 200), dict(RND, random_score_sd=0.0)), True, "go: 2x with no spread")
    m = criteria.PLACEHOLDERS
    eq((m["depth_u"], m["history_u"], m["nature_learned"], m["stack_learned"], m["lstm_learned"]), (4.5, 4.5, 0, 0, 0), "placeholders")
    eq(criteria.verdict_impala(m), "inconclusive", "C10 on placeholders")
    eq(criteria.verdict_drqn(m), "inconclusive", "C4 on placeholders")
    base = dict(depth_u=4.5, history_u=4.5, nature_learned=0, stack_learned=0, lstm_learned=0)
    v = lambda f, **k: f(dict(base, **k))
    I, D = criteria.verdict_impala, criteria.verdict_drqn
    eq(v(I, depth_u=9, stack_learned=2), "supports", "C10 supports")
    eq(v(I, depth_u=8.5, stack_learned=3), "inconclusive", "C10 near miss on U")
    eq(v(I, depth_u=9, stack_learned=1), "inconclusive", "C10 near miss on learned")
    eq(v(I, depth_u=0, nature_learned=2), "contradicts", "C10 contradicts")
    eq(v(I, depth_u=0.5, nature_learned=3), "inconclusive", "C10 near miss contradicts")
    eq(v(D, lstm_learned=2, history_u=2), "supports", "C4 supports low edge")
    eq(v(D, lstm_learned=2, history_u=7), "supports", "C4 supports high edge")
    eq(v(D, lstm_learned=2, history_u=1), "inconclusive", "C4 history_u 1")
    eq(v(D, lstm_learned=2, history_u=8), "inconclusive", "C4 history_u 8")
    eq(v(D, lstm_learned=1, history_u=4), "inconclusive", "C4 lstm 1")
    eq(v(D, lstm_learned=2, history_u=9), "contradicts", "C4 lstm far ahead")
    eq(v(D, history_u=0, stack_learned=2, lstm_learned=1), "contradicts", "C4 stack far ahead")
    eq(v(D, lstm_learned=0, stack_learned=2, history_u=4.5), "contradicts", "C4 lstm learned nothing")
    eq(v(D, lstm_learned=0, stack_learned=1, history_u=4.5), "inconclusive", "C4 neither learned enough")
    finals = {"nature-stack4": [s(1, 1)] * 3, "impala-stack4": [s(3000, 500, stage=1)] * 3, "impala-lstm": [s(3000, 500, stage=1)] * 3}
    cm = criteria.criterion_metrics(finals, RND)
    eq((cm["depth_u"], cm["history_u"], cm["stack_learned"], cm["lstm_learned"], cm["nature_learned"], cm["learned_runs"]), (9.0, 4.5, 3, 3, 0, 6), "criterion metrics from tables")
    eq(criteria.verdict_impala(cm), "supports", "C10 from tables")
    eq(criteria.verdict_drqn(cm), "supports", "C4 from tables")
    eq(criteria.budget_decision(4100, 4100, 8460), "ok", "budget at the share")
    eq(criteria.budget_decision(4101, 4100, 8460), "over", "budget past the share")
    eq(criteria.budget_decision(8460, 4100, 8460), "over", "budget at the cap")
    eq(criteria.budget_decision(8461, 4100, 8460), "blocked", "budget past the cap")
    eq(criteria.budget_decision(float("inf"), 4100, 8460), "blocked", "budget unmeasurable")
    # The pilot evaluator rules (plan.md, "Plan changes", 2026-12-10): skip fraction, backlog, groups.
    E = {"seconds": 60.0, "games": 5}
    C = {"seconds": 120.0, "games": 1}
    SK = {"skipped": True}

    def st(eval5, backlog=(0, 0), clips=(C,), wall_s=3600.0, steps=1000, snap_after=500, total_steps=2500):
        return criteria.pilot_eval_stats(list(eval5), list(clips), list(backlog), wall_s, steps, snap_after, total_steps, 6.0)

    nine = lambda k: [SK] * k + [E] * (9 - k)  # noqa: E731
    eq(criteria.eval_priority(st(nine(2))), "low", "2 of 9 skipped")
    eq(criteria.eval_priority(st(nine(3))), "normal", "3 of 9 skipped")
    eq(criteria.eval_priority(st([SK] + [E] * 3)), "low", "exactly a quarter skipped")
    eq(criteria.eval_priority(st([SK, SK] + [E] * 6)), "low", "2 of 8 skipped (a quarter)")
    eq(criteria.eval_priority(st([E, None, None])), "low", "unfinished evaluations aren't skips")
    eq(criteria.eval_priority(st(nine(0), backlog=(0, 1, 0))), "low", "a backlog that empties again")
    eq(criteria.eval_priority(st(nine(0), backlog=(0, 0, 1))), "normal", "a backlog grown by one")
    eq(criteria.eval_priority(st(nine(0), backlog=(2, 2))), "low", "a backlog that stays")
    x = st([E, E, SK, None], clips=(C, C), wall_s=1200.0, steps=1000, snap_after=500)
    eq((x["eval5_done"], x["eval5_skipped"], x["eval5_pending"], x["busy_s"], x["busy_fraction"], x["games_per_busy_min"]), (2, 1, 1, 360.0, 0.3, 12 / 6), "pilot stats")
    # A run of 5 snapshots: 4 x 60 s (5-game) + 5 x 120 s (clips) + 6 x 60 s (the 30-game
    # final) = 1,200 s over 2,500 steps of 1.2 s/step; without the final it would be 0.28.
    eq(round(x["busy_fraction_full"], 6), 0.4, "full-run busy fraction, the final counted")
    at = lambda sec: st([{"seconds": sec, "games": 5}], clips=(), wall_s=100.0, steps=1000, snap_after=1000, total_steps=5000)  # noqa: E731
    eq(criteria.env_groups_for_full(at(17.0)), 2, "groups at the breakeven busy fraction ((4 + 6) x 17 s of 500)")
    eq(criteria.env_groups_for_full(at(16.99)), 1, "groups just below the breakeven")
    eq(criteria.env_groups_for_full(at(25.0)), 2, "groups when the evaluator is busy")
    return "%d cases" % cases
