"""The training report's own arithmetic, on games made up for it."""

import dataclasses

KIND = "hand-worked"
WHAT = "practice games by part of the run, with both ends of each; kills by level; ships lost before the boss, with a game that never got there; a cheated reward's signs, and a return that isn't its counts'"


def term(**more):
    return {"late": 1, "late_open": 1, "first_kill": 0, "first_wait": 0, "first_bombs": 0, "stray_kill": 0, "unpaid": 0, "unkilled": 0, "scroll": 0, "stage": 0, "over": 0, "lost": 0, "scored-steps": 0, **more}


def run(smoke):
    from boss import report, reward, settings

    f = settings.FULL
    game = lambda step, ret=0.0, **t: {"global_step": step, "return": ret, "frames": 200, "terms": term(**t)}  # noqa: E731
    rows = [game(500_000, first_kill=1, first_bombs=2), game(500_001, first_wait=1), game(1_000_000), game(1_500_001, first_kill=1), game(f.stop_steps, first_bombs=3), game(9, late=0, first_kill=1)]
    got = report.practice(rows, f)
    assert [(p["from"], p["to"]) for p in got] == [(0, 500_000), (500_000, 1_000_000), (1_000_000, 1_500_000), (1_500_000, f.stop_steps)], got
    assert [(p["games"], p["killed"], p["outlasted"], p["lost"], p["bombs"]) for p in got] == [(1, 1, 0, 0, 2.0), (2, 0, 1, 1, 0.0), (0, 0, 0, 0, None), (2, 1, 0, 1, 1.5)], got
    assert report._late(rows, f) == {"games": 2, "killed": 1, "outlasted": 0}
    small = dataclasses.replace(f, stop_steps=settings.SHAKE.stop_steps)
    assert report.practice([], small)[-1]["to"] == small.stop_steps and abs(report.practice([], small)[0]["to"] - small.stop_steps / 4) < 200
    assert report.levels({("L1-000", 1): {"how": "killed"}, ("L5-001", 2): {"how": "outlasted"}, ("L1-001", 3): {"how": "killed"}}) == {1: 2, 5: 0}
    assert report.before_the_boss([{"ships_at_boss": 3}, {"ships_at_boss": 1}, {"how": "no boss"}], 3) == 5 / 3
    # A clear without a kill: 10 for the stage in `later`, nothing in `later+kill`; and a stray kill.
    for arm, ret, paid in ((settings.CONTROL, 10.0, 1), (settings.KILL, 0.0, 0)):
        seen = report.signs(arm, [game(1, ret, stage=1, unkilled=1), game(2, 0.0, stray_kill=2, unpaid=4)], [{"frames": 900}], 60.0)
        assert seen == {"clears_without_a_kill": 1, "of_them_paid_the_bonus": paid, "stray_kills": 2, "longest_training_s": 200 / 60, "longest_game_s": 15.0, "unpaid_scoring_steps": 4}, seen
        try:
            report.signs(arm, [game(1, ret + 1, stage=1, unkilled=1)], [], 60.0)
        except ValueError:
            continue
        raise AssertionError("a return that isn't its counts' passed")
    assert set(reward.weights(settings.KILL)) <= set(term())
    return "8 games"
