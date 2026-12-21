"""Which games, places and measure of progress feed each metric, on a few hand-made games; the
savestate effects; and what the results say first."""

import numpy as np

from checks.tables import GAME, table
from scoring import analysis, experiment, report, rules, steps

KIND = "hand-worked"
WHAT = "every ranking metric, the same-place and boss games, the savestate effects and their failed arms, and the results' opening"


def game(name, kind, lost, *, boss=None, cleared=None):
    """A credit whose stage moves 4 frames a step; ships go at the rows ``lost``. The boss stands
    from row ``boss`` to the row ``cleared``, where the next stage begins."""
    rows = [{} for _ in range(lost[-1] + 1)]
    for t in range(1, len(rows)):
        rows[t]["scroll0"] = t
    for left, t in zip((2, 1, 0), lost):
        rows[t]["lives"] = left
    if boss:
        rows[boss]["boss"] = 1
    if cleared:
        rows[cleared].update(boss=0, stage=1)
    t = table(rows)
    (credit,) = steps.credits(t, GAME.ships)
    return {"id": name, "kind": kind, "group": kind, "table": t, "credit": credit, "clock": steps.clock(t), "bonus": {}, "frozen": {}}


# (reach, distance): A gets farther than B but loses its first ships early, so the two disagree.
GAMES = [
    game("A", "agent", (15, 16, 50)),  # 200, 108
    game("B", "agent", (38, 39, 40)),  # 160, 156
    game("C", "agent", (10, 14, 18), boss=6),  # 20, 20
    game("D", "agent", (3, 8, 9), boss=6),  # 20, 17.3; meets the boss with two ships
    game("R", "random", (11, 12, 13)),  # 52, 48
    game("H", "human", (20, 24, 30), boss=6, cleared=12),  # 96, 74.7; beats the boss
    game("L", "human", (8, 9, 10), boss=6),  # 20, 20
]


def run(smoke):
    ranking()
    effects()
    failing()
    opening()
    return "%d games, 6 metrics; failed arms on both sides of the limit" % len(GAMES)


def ranking():
    r = analysis.Ranking(GAMES, GAME)
    assert [f["reach"] for f in r.far] == [200, 160, 20, 20, 52, 96, 20]
    assert np.allclose([f["distance"] for f in r.far], [108, 156, 20, 52 / 3, 48, 224 / 3, 20])

    # At the clocks 40, 100 and 160: (game, step, 100 x place + ships left, progress to come).
    want = [
        (0, 10, 3, 68, 160), (0, 25, 101, 100, 100), (0, 40, 201, 40, 40),
        (1, 10, 3, 116, 120), (1, 25, 103, 56, 60), (4, 10, 3, 8, 12),
    ]
    assert [(i, k, p, c["distance"], c["reach"]) for i, k, p, c in r.at] == want, r.at
    assert r.boss == [(2, 6, False), (5, 6, True), (6, 6, False)] and r.boss_losers() == ["L"]

    m = r.measure("out-1")
    # Whole credits, by reach: 5 agent and random games, of which C and D tie.
    assert (m["agree_agent"]["value"], m["agree_agent"]["n"]) == (1.0, 9)
    # A and B get farther than H, but H is paid for a stage; C and D tie with L.
    assert np.isclose(m["agree_cross"]["value"], 4 / 6) and m["agree_cross"]["n"] == 6
    # At clock 40 with 3 ships: A, B and R. A loses ships sooner, so it is paid less than B.
    assert (m["disc_agent"]["value"], m["disc_agent"]["n"]) == (1.0, 3)
    other = r.measure("out-1", whole_by="distance", later_by="reach")
    assert np.isclose(other["agree_agent"]["value"], 8 / 9) and np.isclose(other["disc_agent"]["value"], 2 / 3), other
    # Agent games only: 0.3 for ships and 0.5 at game over in each of four, over 400 frames.
    assert np.isclose(r.measure("out-0.1")["loss_share"], 3.2 / 3.6)

    # `alive` pays 1 a step, so a return is a geometric sum over the steps still to come.
    alive = r.measure("alive")
    g = analysis.GAMMA
    paid = lambda n: (1 - g ** np.asarray(n, dtype=float)) / (1 - g)  # noqa: E731
    gap = (paid(24) - paid([12, 4]).mean()) / paid([40, 25, 10, 30, 15, 3]).std()
    assert (alive["agree_boss"]["value"], alive["agree_boss"]["n"]) == (1.0, 2) and np.isclose(alive["boss_gap"], gap), (alive, gap)


def changed(count=20, kept=lambda stage, arm, seed: True):
    """Every arm's games: a high value adds 100 frames of power and 50 of bombs, and takes 30 of lives."""
    adds = {"power-high": 100, "bombs-high": 50, "lives-high": -30}
    return [
        {"stage": stage, "arm": arm, "start": str(s), "seed": s, "changed": True, "kept": kept(stage, arm, s), "progress": 1000 + s + adds.get(arm, 0) * (2 if stage == "s2" else 1)}
        for stage in ("s1", "s2") for arm in experiment.arms(GAME) for s in range(count)
    ]


def effects():
    arms = experiment.arms(GAME)
    assert arms["power-high"] == {"power": 3, "power_time": 900, "lives": 1} and arms["power-low"] == {"power": 0, "lives": 1}
    assert arms["lives-high"] == {"lives": 3} and arms["lives-low"] == {"lives": 1} and arms["control"] == {}
    got = analysis.effects(changed(), GAME)
    assert {k: e["value"] for k, e in got["effects"].items()} == {
        "power_effect_s1": 100, "power_effect_s2": 200, "bombs_effect_s1": 50, "bombs_effect_s2": 100, "lives_effect_s1": -30, "lives_effect_s2": -60,
    }
    assert got["failed_arms"] == {} and got["gone_a_step_later"] == 0


def failing():
    """At most a tenth of an arm's games may lose the value, but one always may."""
    for count, gone, fails in ((20, 2, False), (20, 3, True), (5, 1, False), (5, 2, True)):
        rows = changed(count, lambda stage, arm, s: (stage, arm) != ("s1", "bombs-low") or s >= gone)
        # Games that ended before the change don't count.
        rows += [{"stage": "s1", "arm": "bombs-low", "start": "x%d" % i, "seed": i, "changed": False} for i in range(50)]
        got = analysis.effects(rows, GAME)
        assert got["gone_a_step_later"] == gone and list(got["failed_arms"]) == (["s1 bombs-low"] if fails else []), (count, gone, got["failed_arms"])
        assert (got["effects"]["bombs_effect_s1"] is None) == fails
        assert all(e is not None for k, e in got["effects"].items() if k != "bombs_effect_s1")
    none = analysis.effects([c for c in changed() if (c["stage"], c["arm"]) != ("s2", "power-high")], GAME)
    assert none["effects"]["power_effect_s2"] is None and none["failed_arms"]


def said(first, score, *, every=(0.1, 0.2), effects=True, off=(-1, 1), credits=5):
    up = lambda low, high: {"value": (low + high) / 2, "ci": (low, high, 0.95), "n": 9}  # noqa: E731
    names = [n for n, _ in GAME.resources]
    a = {
        "rank": {"first": {"outcome": first}, "score": {"outcome": score}},
        "resources": {
            "predicts": {n: up(0.1, 0.2) for n in names}, "predicts_every_row": {n: up(*every) for n in names},
            "errors": {"left out": {"credits": credits, "mean": up(*off)}},
            "effects": {"%s_effect_%s" % (n, s): up(1, 2) if effects else None for n in names for s in ("s1", "s2")},
        },
    }
    return report.opening(a, ("first", "score"), GAME), report.rule_c(a, GAME)


def opening():
    (one,), c = said(rules.DELAY, rules.NO_PAIRS)
    assert "catches `first`," in one and "does not reject `score` (no pairs)" in one and "known before the run" in one and "nothing here shows" in one
    assert set(c.values()) == {rules.POTENTIAL}
    (both,), _ = said(rules.DELAY, rules.WRONG)
    assert "`first` and `score`" in both and "does not reject" not in both and "known before the run" in both and "nothing here shows" not in both
    (late,), _ = said(rules.PASSED, rules.WRONG)
    assert "does not reject `first` (not rejected)" in late and "known before" not in late
    assert said(rules.PASSED, rules.BLIND)[0] == [rules.TOO_WEAK]
    # Rule C both ways: said at the top when the outcomes differ.
    lines, _ = said(rules.DELAY, rules.WRONG, every=(-0.1, 0.2))
    assert len(lines) == 2 and "power is \"%s\" without them and \"%s\" with them" % (rules.POTENTIAL, rules.NOTHING) in lines[1]
    # And when the rows left out aren't noise, unless too few credits have any.
    assert "not just noise" in said(rules.DELAY, rules.WRONG, off=(1, 2))[0][1]
    assert len(said(rules.DELAY, rules.WRONG, off=(1, 2), credits=4)[0]) == 1
    assert set(said(rules.DELAY, rules.WRONG, effects=False)[1].values()) == {rules.NOT_SCORED}
