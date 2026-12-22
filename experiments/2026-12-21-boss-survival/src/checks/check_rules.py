"""Rules 1 and 2 and the stop after two pairs, on and beside every boundary."""

import itertools
import json
import os
import tempfile
import types

from checks import training

KIND = "hand-worked, exhaustive"
WHAT = "every outcome of both rules on and beside each boundary; the exact p over all 64 swaps; when the first two pairs end stage B; which results of stage A, the shake-down and the start points let it begin; which late games are the starting agent's own"


def rules_1(R):
    zero = [0.0] * 6
    assert R.rule_1(zero, zero) == R.NEITHER and R.rule_1([0.04] * 6, [0.049] * 6) == R.NEITHER and R.rule_1([0.04] * 6, [0.05] * 6) == R.UNCLEAR
    assert R.rule_1([0.1] * 6, [0.2] * 6) == R.HELPS and R.rule_1([0.1] * 6, [0.19] * 6) == R.UNCLEAR
    assert R.rule_1([0.2] * 6, [0.1] * 6) == R.HURTS and R.rule_1([0.25] * 6, [0.25] * 6) == R.ENOUGH and R.rule_1([0.24] * 6, [0.24] * 6) == R.UNCLEAR
    # A lead of one pair alone isn't enough, however large.
    assert R.swap_p(zero, [0.9, 0, 0, 0, 0, 0]) == 0.5 and R.rule_1(zero, [0.9, 0, 0, 0, 0, 0]) == R.UNCLEAR
    assert R.swap_p(zero, [0.1] * 6) == 1 / 64 and R.swap_p(zero, [0.5, 0.4, 0.3, 0.2, 0.1, -0.05]) == 2 / 64
    assert R.rule_1(zero, [0.5, 0.4, 0.3, 0.2, 0.1, -0.05]) == R.UNCLEAR  # 2 / 64 is over 0.025
    for signs in itertools.product((1, -1), repeat=6):
        d = [s * x for s, x in zip(signs, (1, 2, 4, 8, 16, 32))]
        better = sum(sum(t * x for t, x in zip(u, (1, 2, 4, 8, 16, 32))) >= sum(d) for u in itertools.product((1, -1), repeat=6))
        assert R.swap_p(zero, d) == better / 64


def rules_2(R, arms):
    a, b = arms
    good, poor = [0.4, 0.4, 0.4, 0.3, 0.0, 0.0], [0.5, 0.5, 0.45, 0.05, 0.0, 0.0]
    rule = lambda x, y, p, q: R.rule_2({a: x, b: y}, {a: p, b: q})  # noqa: E731
    assert rule(good, good, 0.5, 1.0) == (R.YES, a) and rule(good, good, 0.49, 0.5) == (R.YES, b) and rule(good, good, 0.49, 0.0) == (R.WAITS, a)
    assert rule(poor, good, 1.0, 0.2) == (R.WAITS, b) and rule(poor, poor, 1.0, 1.0) == (R.NO, None) and rule([0.0] * 6, poor, None, 1.0) == (R.NO, None)


def stops_early(R):
    ten = lambda near: [20.0] * near + [80.0] * (10 - near)  # noqa: E731
    assert R.stop_after_two([[30.0] * 10] * 4, [5000] * 4) and not R.stop_after_two([ten(9)] * 3 + [ten(4)], [5000] * 4) and R.stop_after_two([ten(6)] * 4, [5000] * 4)
    assert not R.stop_after_two([ten(5)] * 4, [5000] * 4) and not R.stop_after_two([[30.1] * 10] * 4, [2000] * 4)
    assert R.stop_after_two([ten(0)] * 4, [1999] * 4) and not R.stop_after_two([ten(0)] * 4, [1999] * 3 + [2000])


def begins():
    from boss import stage
    from hold import rule

    stop = lambda s, rest=100, how="the stage moved on": {"stage": s, "rest": rest, "ended_by": how}  # noqa: E731
    a = lambda outcome, why=(), stops=(): stage.may_train({"outcome": outcome, "why": list(why), "stops": list(stops)})  # noqa: E731
    four = "A4: the rest was paid away from a clear"
    assert a(rule.PASSED) is None and a(rule.ASK, [four], [stop(6), stop(0, how="stage clear"), stop(1, rest=0)]) is None
    assert a(rule.ASK, [four], [stop(6), stop(0)]) and a(rule.ASK, [four, "A3: x"], [stop(6)]) and a(rule.ASK, [four]) and a(rule.ASK) and a("rejected")
    found = {"passed": True, "why": [], "inputs": {"a": 1}, "starts_sha256": "s"}
    assert stage.shaken(found, {"a": 1}, "s") is None and stage.shaken({**found, "passed": False}, {"a": 1}, "s") and stage.shaken(found, {"a": 2}, "s") and stage.shaken(found, {"a": 1}, "t")


def first():
    """Only late games in a first window, over before the policy moves, say what the starting agent does there."""
    game = lambda step, level, kill=0, wait=0: {"global_step": step, "terms": {"late": int(level > 0), "late_level": level, "first_kill": kill, "first_wait": wait}}  # noqa: E731
    rows = [game(1, 1, kill=1), game(100, 1), game(100, 1, wait=1), game(101, 1, kill=1), game(50, 2, kill=1), game(50, 0, kill=1)]
    from boss import settings, stage

    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, "episodes.jsonl"), "w", encoding="utf-8", newline="\n") as f:
            f.writelines(json.dumps(r) + "\n" for r in rows)
        ctx = types.SimpleNamespace(runs=[(settings.CONTROL, 1)], scale=types.SimpleNamespace(critic_steps=100), run_dir=lambda name: d)
        assert stage.first_windows(ctx) == {settings.run_name(settings.CONTROL, 1): {"games": 3, "kills": 1, "waits": 1}}


def run(smoke):
    if training.skips():
        return training.SKIPPED
    from boss import rules as R
    from boss import settings

    rules_1(R)
    rules_2(R, list(settings.ARMS))
    stops_early(R)
    begins()
    first()
    return "5 outcomes of rule 1, 3 of rule 2, 64 swaps, 7 early stops, 12 beginnings"
