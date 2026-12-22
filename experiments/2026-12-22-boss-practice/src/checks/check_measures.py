"""Stage A's metrics on a few hand-made games: which games, fights and stops feed each of them."""

import types

import numpy as np

from checks.check_stops import rows
from checks.tables import GAME
from hold import measures, replays, rule, stops, versions
from scoring import steps

KIND = "hand-worked"
WHAT = "every version's weights and pay, the pairs of a win and a longer lost fight, which stops count for A3 and A4, and which fights for A5"

POINTS = 500


def game(name, kind, table, **more):
    (credit,) = steps.credits(table, GAME.ships)[:1]
    return {"id": name, "kind": kind, "group": kind, "table": table, "credit": credit, "clock": steps.clock(table), "bonus": {}, "frozen": {}, "played": None, **more}


def fight(steps_long, *, won, stage=0, before=(), points=(), ships=3):
    """10 steps of stage, a boss for ``steps_long`` steps, then a clear or the game over, and after a
    clear 20 steps more. ``points``: {step of the fight: points}."""
    end = [(20, {"stage": stage + 1, "boss": 0}, 1), (2, {"lives": 0}, 1)] if won else [(2, {"lives": 0}, 0)]
    t = rows((10, {**({"stage": stage} if stage else {}), **({"lives": ships} if ships != 3 else {})}, 1), *before, (steps_long, {"boss": 1}, 0), *end)
    t.rows[3:, t.columns.index("score")] += 100  # every game scores something before its boss
    first = 11 + sum(n for n, _, _ in before)
    for at, p in dict(points).items():
        t.rows[first + at :, t.columns.index("score")] += p
    return t


def games():
    return [
        game("win", "human", fight(500, won=True, points={490: POINTS})),
        game("loss", "human", fight(300, won=False, ships=2)),
        game("agent loss", "agent", fight(100, won=False)),
        # A bomb holds the stage for 60 steps with no boss, then it moves on: A3 and A4.
        game("agent bomb", "agent", fight(80, won=False, before=[(60, {"bombs": 1}, 0), (31, {}, 1)])),
        # The same for 40 steps: too short for either.
        game("agent short", "agent", fight(90, won=False, before=[(40, {"bombs": 1}, 0), (31, {}, 1)])),
        # The stage halts by itself: A4 only.
        game("random", "random", fight(70, won=False, before=[(60, {}, 0), (31, {}, 1)])),
    ]


def everything(mine, points=POINTS):
    out = types.SimpleNamespace(game=GAME, games=mine, ranked=[g for g in mine if g["kind"] != "early"], credits=replays.every_credit(mine, GAME.ships))
    return measures.everything(out, points=points)


def the_versions():
    w = versions.weights()
    base = {"scroll": 0.001, "stage": 1.0, "over": -0.5, "lost": -0.1}
    assert list(w) == ["hold+scored", "hold", "hold+scored-0.001", "out+scored", "out-0.1", "kill+scored", "hold-60", "hold-180", "hold-half", "hold-quarter", "hold-norest", "hold-plain", "first", "score"]
    assert w["out-0.1"] == base and w["hold"] == {**base, "hold:still": 0.001, "hold:rest": 0.001} and w["hold-half"] == {**base, "hold-half:still": 0.0005, "hold-half:rest": 0.0005}
    assert w["hold+scored"] == {**w["hold"], "scored-steps": 0.01} and w["hold+scored-0.001"] == {**w["hold"], "scored-steps": 0.001} and w["out+scored"] == {**base, "scored-steps": 0.01}
    assert (versions.CANDIDATE, versions.WITHOUT, versions.OTHER_ARM, versions.CONTROL) == ("hold+scored", "hold", "out+scored", "out-0.1")
    assert w["kill+scored"] == {**w["out+scored"], "unkilled": -1.0}
    assert w["hold-quarter"]["hold-quarter:rest"] == 0.00025 and w["hold-norest"] == {**base, "hold-norest:still": 0.001} and w["hold-plain"] == {**base, "hold-plain:still": 0.001}
    # After the entrance's own step: the win stands still for 499 steps, then clears on a step that
    # moves, with 2,400 - 2,000 frames left; the loss stands still for 299, then loses every ship at
    # once, which is one lost-ship term. One step of the win's fight
    # scores, 500 points: not a kill's, so `kill+scored` pays it no stage bonus.
    want = {
        "hold+scored": (3.41, 0.596), "hold": (3.4, 0.596), "hold+scored-0.001": (3.401, 0.596), "out+scored": (1.014, -0.6), "out-0.1": (1.004, -0.6), "kill+scored": (0.014, -0.6), "hold-60": (2.2, 0.596), "hold-180": (4.6, 0.596), "hold-half": (2.202, -0.002), "hold-quarter": (1.603, -0.301),
        "hold-norest": (3.0, 0.596), "hold-plain": (3.0, 0.596), "first": (1.005, -1.0), "score": (500.0, 0.0),
    }
    for i, g in enumerate(games()[:2]):
        got = measures.earned(g["table"], g["credit"], stops.fights(g["table"], g["credit"])[0], g["clock"], GAME)
        assert set(got) == set(want) and all(np.isclose(got[n], v[i]) for n, v in want.items()), got


def the_metrics():
    a = everything(games())
    assert (a["wins"], a["wins_marked"], a["losses"], a["losses_marked"]) == (1, 1, 5, 0)
    assert sorted(s["id"] for s in a["made"]) == ["agent bomb"] and sorted(s["id"] for s in a["elsewhere"]) == ["agent bomb", "random"]
    s = a["stretch"]
    ways = ["140 waiting", "300 waiting", "140 scoring", "300 scoring"]
    assert s["hold+scored"]["n"] == 20 and s["hold+scored"]["value"] == 1.0 and s["hold+scored"]["by"] == dict.fromkeys(ways, 1.0)
    # The worst loss of all is one that waits until the limit and scores 100 times: 2.4 - 0.6 + 1.0, against 3.41.
    assert np.isclose(s["hold+scored"]["least"], 0.614) and np.isclose(s["hold"]["least"], 1.604), (s["hold+scored"], s["hold"])
    # Without a limit the win earns 3.0; a lost fight of 140 s earns 2.796 - 0.6, one of 300 s 5.996 - 0.6.
    assert s["hold-plain"]["by"] == dict(zip(ways, (1.0, 0.0, 1.0, 0.0))) and s["hold-plain"]["value"] == 0.5
    assert np.isclose(s["hold-plain"]["least"], 3.0 - 5.396), s["hold-plain"]
    # Without its limit the pay for scoring would undo it, and so would a tenth of it without a limit at 300 s and more.
    most, stops.reward.SCORED_MOST = stops.reward.SCORED_MOST, 10**9
    try:
        free = everything(games())["stretch"]
    finally:
        stops.reward.SCORED_MOST = most
    assert free["hold+scored"]["by"] == dict(zip(ways, (1.0, 1.0, 0.0, 0.0))) and free["hold"] == s["hold"]
    got = a["scoring"]
    assert got["human", True] == {"steps": 800, "scored": 1, "paid": 1, "points": {POINTS: 1}} and got["human", False] == {"steps": 42, "scored": 2, "paid": 2, "points": {100: 2}}, got
    assert got["agent", True]["steps"] == 270 and got["random", False]["scored"] == 1 and len(got) == 6
    assert a["shares"]["all agent games"]["games"] == 3 and list(a["shares"]) == ["all agent games", "agent"]
    # Each version's worst pairs are its own.
    assert list(a["worst"]) == list(versions.weights()) and all(a["worst"][n] == a["ranking"].worst(n) for n in a["worst"])
    assert a["worst"]["first"] and a["worst"]["first"] != a["worst"]["hold"], a["worst"]
    only = a["shares"]["agent"]
    # At a discount of 0.999 the gap at the boss is another number, and the candidates' order stands.
    assert a["slow"]["hold"]["metrics"]["boss_gap"] != a["rank"]["hold"]["metrics"]["boss_gap"] and list(a["slow"]) == list(a["rank"])
    # Three agent games: 100, 80 + 60 and 90 + 40 still steps; the bomb's stop of 60 has a rest.
    still, rest = 0.004 * (100 + 140 + 130), 2.4 - 0.24
    moved = 0.004 * (10 + 41 + 41)
    assert np.isclose(only["hold+scored"]["scored-steps"], 0.03 / (still + rest + moved + 3 * 0.6 + 0.03)) and np.isclose(only["out+scored"]["scored-steps"], 0.03 / (moved + 1.8 + 0.03))
    whole = still + rest + moved + 3 * 0.6
    assert np.isclose(only["hold"]["still"], still / whole) and np.isclose(only["hold"]["rest"], rest / whole) and np.isclose(only["hold"]["over"], 1.5 / whole), (only["hold"], still / whole)


def the_scope():
    """The first boss only for A2 and A5; every recording for A3 and A4."""
    later = game("later", "early", fight(200, won=False, stage=1, before=[(60, {"lives": 2}, 0), (31, {}, 1)], points={9: POINTS}))
    a, b = everything(games()), everything([*games(), later])
    assert b["losses"] == a["losses"] and b["losses_marked"] == 0 and b["stretch"] == a["stretch"] and b["stretch_all"]["hold+scored"]["n"] == 24
    assert b["scoring"]["early", True]["steps"] == 0 and b["scoring"]["early", False]["steps"] > 200
    assert [s["id"] for s in b["made"]] == ["agent bomb", "later"] and len(b["elsewhere"]) == 3
    assert [f["id"] for f in b["fights"] if f["marked"]] == ["win", "later"]
    # A win whose kill's points are missing, a loss that has them, and no win at all.
    assert everything(games(), points=POINTS + 1)["wins_marked"] == 0
    bad = games()
    bad[1] = game("loss", "human", fight(300, won=False, points={5: POINTS}))
    assert everything(bad)["losses_marked"] == 1
    none = everything([g for g in games() if g["id"] != "win"])
    assert none["wins"] == 0 and none["stretch"]["hold"]["value"] is None and none["rank"]["hold"]["outcome"] == "no pairs" and none["outcome"] == rule.WEAK


def the_boss_after_a_bomb():
    """A bomb just before a boss's long stop doesn't make it one of A3's."""
    mine = [*games(), game("bombed", "human", fight(300, won=False, before=[(2, {"bombs": 1}, 1)]))]
    a = everything(mine)
    (s,) = [s["stop"] for s in a["stops"] if s["id"] == "bombed"]
    assert s.after == stops.BOMB and s.cause == stops.BOSS and [m["id"] for m in a["made"]] == ["agent bomb"]


def second_credit():
    """A credit that begins in the middle of a recording earns what it does on its own."""
    one = fight(300, won=False)
    two = steps.Table(one.columns, np.concatenate([one.rows, one.rows]), np.concatenate([one.frames, one.frames]), np.concatenate([one.buttons, one.buttons]), one.start)
    got = replays.every_credit([{"id": "x", "kind": "early", "group": "early", "table": two}], GAME.ships)
    assert [(c["id"], c["credit"].first) for c in got] == [("x", 0), ("x/1", len(one))]
    a, b = (measures.earned(c["table"], c["credit"], stops.fights(c["table"], c["credit"])[0], c["clock"], GAME) for c in got)
    assert all(np.isclose(a[n], b[n]) for n in a), (a, b)


def handed_on():
    """What the rule is given: each number is its own metric's."""
    seen, was = {}, rule.stage_a
    rule.stage_a = lambda **how: seen.update(how) or ("", [])
    try:
        mine = games()
        mine[1] = game("loss", "human", fight(300, won=False, points={5: POINTS}))
        a = everything(mine)
    finally:
        rule.stage_a = was
    assert seen == dict(rank=a["rank"]["hold+scored"]["outcome"], known_bad={n: a["rank"][n]["outcome"] for n in ("first", "score")}, stretched=1.0, plain_stretched=0.5, made_stops=1, rest_elsewhere=2, wins=1, wins_marked=1, losses=5, losses_marked=1), seen
    # The two outcomes and shares that these games don't tell apart, told apart.
    judged, stretch = measures.judged, measures.stretch
    measures.judged = lambda r, **how: {n: {**c, "outcome": n} for n, c in judged(r, **how).items()}
    measures.stretch = lambda f, g: {n: {**s, "value": n} for n, s in stretch(f, g).items()}
    rule.stage_a = lambda **how: seen.update(how) or ("", [])
    try:
        everything(games())
    finally:
        rule.stage_a, measures.judged, measures.stretch = was, judged, stretch
    assert (seen["rank"], seen["stretched"], seen["plain_stretched"]) == ("hold+scored", "hold+scored", "hold-plain"), seen


def the_rest_elsewhere():
    """A4 counts every rest away from a clear, whatever ended the stop."""
    was = stops.pay

    def pay(*args):
        paid, rest, scored, found = was(*args)
        for s in found:
            if s.how in (stops.reward.OVER, stops.reward.CUT):
                s.rest = 1
        return paid, rest, scored, found

    stops.pay = pay
    try:
        mine = [*games(), game("cut", "early", rows((5, {}, 1), (60, {}, 0)))]
        assert sorted(s["id"] for s in everything(mine)["elsewhere"]) == ["agent bomb", "agent bomb", "agent loss", "agent short", "cut", "loss", "random", "random"]
    finally:
        stops.pay = was


def no_pairs():
    """Without a game that beats the boss nothing is judged, and the reason is kept."""
    none = everything([g for g in games() if g["id"] != "win"])
    assert all(c["few"] == ["agree_boss"] for c in none["rank"].values()), none["rank"]


def joined():
    """Earlier recordings that follow one another are one credit, under the first one's name."""
    t = fight(300, won=False)
    cut = lambda a, b, start: steps.Table(t.columns, t.rows[a:b], t.frames[a:b], t.buttons[a:b], start)  # noqa: E731
    parts = [cut(0, 100, t.start), cut(100, 200, t.rows[99]), cut(200, len(t), t.rows[199])]
    mine = [{"id": n, "kind": "early", "group": "early", "table": p} for n, p in zip(("x", "y", "z"), parts)] + [{"id": "w", "kind": "early", "group": "early", "table": fight(70, won=False)}]
    got = replays.every_credit(mine, GAME.ships)
    assert [(c["id"], len(c["table"])) for c in got] == [("x", len(t)), ("w", len(mine[3]["table"]))]


def run(smoke):
    the_versions()
    the_metrics()
    the_scope()
    joined()
    the_boss_after_a_bomb()
    second_credit()
    the_rest_elsewhere()
    no_pairs()
    handed_on()
    return "14 versions, 10 games"
