"""Which games, places and measure of progress feed each metric, on a few hand-made games; the
savestate effects; and what the results say first."""

import types

import numpy as np

from checks.tables import GAME, table
from scoring import analysis, experiment, report, rules, steps

KIND = "hand-worked"
WHAT = "every ranking metric, the same-place and boss games, the savestate effects and their failed arms, which held-out rows decide question C, and what the results say of it"


def game(name, kind, lost, *, boss=None, cleared=None, power=None, **more):
    """A credit whose stage moves 4 frames a step; ships go at the rows ``lost``. The boss stands
    from row ``boss`` to the row ``cleared``, where the next stage begins. ``power``: the row on
    which it rises to 2."""
    rows = [{} for _ in range(lost[-1] + 1)]
    for t in range(1, len(rows)):
        rows[t]["scroll0"] = t
    for left, t in zip((2, 1, 0), lost):
        rows[t]["lives"] = left
    if boss:
        rows[boss]["boss"] = 1
    if power:
        rows[power]["power"] = 2
    if cleared:
        rows[cleared].update(boss=0, stage=1)
    t = table(rows)
    (credit,) = steps.credits(t, GAME.ships)
    return {"id": name, "kind": kind, "group": kind, "table": t, "credit": credit, "clock": steps.clock(t), "bonus": {}, "frozen": {}, **more}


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
    predictions()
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


def predictions():
    """Question C's three tests count every held-out row; beside each, the value without the rows
    at places no fitted credit reached. A row is 20 frames of clock, here 5 steps."""
    games = [
        # 200, 180, 188 and 320 frames: 10, 9, 10 and 16 rows, and only the last gets past 200.
        game("a", "human", (15, 16, 50), power=10), game("b", "human", (38, 39, 45), power=30), game("c", "human", (20, 30, 47)), game("far", "human", (30, 60, 80), power=50),
        # 400 frames, 80 more than any of those: 20 rows, 4 of them past the last.
        game("e", "early", (40, 60, 100), power=20),
        # Fitted on 100 frames, tested on 200: 5 rows of 10 are past the fitted credit.
        game("even", "agent", (5, 10, 25), power=12, seed=0), game("odd", "agent", (15, 16, 50), power=10, seed=1),
    ]
    r = analysis.resources(types.SimpleNamespace(game=GAME, games=games, changed=changed()))
    for test, rows, left in (("predicts", 45, 6), ("early", 20, 4), ("agent", 10, 5)):
        known = r[test + analysis.KNOWN]
        assert r[test]["rows"] == {"tested": rows, "left_out": 0} and known["rows"] == {"tested": rows - left, "left_out": left}, (test, r[test]["rows"], known["rows"])
        assert r[test]["everything"]["value"] != known["everything"]["value"] and r[test]["power"]["value"] != known["power"]["value"]
    assert {k: (e["rows"], e["credits"]) for k, e in r["errors"].items()} == {"known": (39, 4), "unknown": (6, 1)}
    # The far rows have little left to come, and the model takes their places for average ones.
    assert r["errors"]["unknown"]["mean"]["value"] > 0


def made_up(first, score, *, known=(0.1, 0.2), effects=True):
    """An analysis with these outcomes. Every row says that each resource predicts; ``known``: what
    the rows at known places say."""
    up = lambda low, high: {"value": (low + high) / 2, "ci": (low, high, 0.95), "n": 9}  # noqa: E731
    names = [n for n, _ in GAME.resources]
    a = {
        "rank": {n: {"outcome": o, "metrics": None} for n, o in (("first", first), ("score", score))},
        "resources": {
            **{k + end: {**{n: up(*v) for n in [*names, "everything"]}, "rows": {"tested": 45 - out, "left_out": out}} for k in ("predicts", "early", "agent") for end, v, out in (("", (0.1, 0.2), 0), (analysis.KNOWN, known, 6))},
            "errors": {"known": {"rows": 39, "credits": 4, "mean": up(-1, 1), "typical": up(90, 110)}, "unknown": {"rows": 6, "credits": 1, "mean": up(500, 700), "typical": up(600, 800)}},
            "effects": {"%s_effect_%s" % (n, s): up(1, 2) if effects else None for n in names for s in ("s1", "s2")},
            "arms": {}, "failed_arms": {}, "never_changed": 0, "gone_a_step_later": 0,
        },
        "bonus": {"by": {}},
    }
    return a


def said(*outcomes, **more):
    a = made_up(*outcomes, **more)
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
    # Every row decides rule C and is the metric; a differing outcome without some is said at the
    # top and in section C, with both values.
    other = made_up(rules.DELAY, rules.WRONG, known=(-0.4, 0.2))
    lines, section = report.opening(other, ("first", "score"), GAME), "\n".join(report._section_c(other, GAME))
    assert set(report.rule_c(other, GAME).values()) == {rules.POTENTIAL} and sorted(report.unsettled(other, GAME)) == ["bombs", "lives", "power"]
    assert np.isclose(report.metrics(other, GAME, lambda v, *more: v, 1)["power_predicts"], 0.15)
    assert len(lines) == 2 and "unsettled" in lines[1] and "power is \"%s\" with them and \"%s\" without them" % (rules.POTENTIAL, rules.NOTHING) in lines[1]
    row = "| power | 0.1500 (0.1000 to 0.2000) | -0.1000 (-0.4000 to 0.2000) |"
    assert row + " %s | %s |" % (rules.POTENTIAL, rules.NOTHING) in section and row + " 0.1500 (0.1000 to 0.2000) | -0.1000 (-0.4000 to 0.2000) |" in section
    assert "| power | **%s** (unsettled, below) |" % rules.POTENTIAL in section and "6 of the 45" in section
    assert "At places no other credit reached | 6 | 1 | 700 (600 to 800) | 600 (500 to 700) |" in section
    same = made_up(rules.DELAY, rules.WRONG)
    assert "unsettled" not in "\n".join(report._section_c(same, GAME)) and "is the same both ways" in "\n".join(report._section_c(same, GAME))
    assert set(said(rules.DELAY, rules.WRONG, effects=False)[1].values()) == {rules.NOT_SCORED}
