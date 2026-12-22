"""The reward in training is the scorer's (stage A's), step by step, and says what happened to the bosses."""

import numpy as np

from checks import training
from checks.check_stops import rows
from checks.training import column, fed, scorer, toy_table
from hold import reward as H
from hold import stops, versions
from scoring import game as G
from scoring import steps

KIND = "reference"
WHAT = "on made-up games each arm's training reward is ten times what the scorer pays, step by step, for the reward stage A judges and for the other arm's; the logged clears, kills and lost ships are the scorer's fights'; only steps on the way to the first boss are pulled"


def same(table, game):
    from boss import reward, settings

    out = {}
    for arm, name in settings.ARMS.items():
        c = reward.Counter(game)
        c.begin(table.rows[0].tolist())
        got, (want, paid) = fed(c, table), scorer(table, game, name)
        weight = reward.weights(arm)
        assert np.allclose([reward.pay(weight, g) for g in got], settings.REWARD_SCALE * paid, rtol=0, atol=1e-9), arm
        for ours, theirs in (("scroll", "scroll"), ("stage", "stage"), ("lost", "lost"), ("over", "over"), ("points", "points"), ("hold:still", "hold:still"), ("hold:rest", "hold:rest"), (versions.SCORED, versions.SCORED)):
            assert np.array_equal(column(got, ours), want[theirs]), ours
        out[arm] = got
    a, b = out.values()
    assert a == b
    return a


def bosses(table, game, got):
    credit = steps.Credit(0, len(table) - 1, True, True)
    fights = stops.fights(table, credit)
    won = [f for f in fights if f.won]
    kills = [stops.marked(table, f, game.fps) for f in won]
    clear = np.flatnonzero(column(got, "clears"))
    assert (clear + 1).tolist() == [f.end for f in won] and column(got, "kills")[clear].tolist() == [float(k) for k in kills]
    first = next((f for f in fights if f.stage == 0), None)
    ended = first is not None and first.won
    assert column(got, "first_kill").sum() == (ended and kills[0]) and column(got, "first_wait").sum() == (ended and not kills[0])
    lost = sum(int(np.maximum(0, -np.diff(table["lives"][f.begin : f.end + 1])).sum()) for f in fights)
    assert column(got, "lost_at_boss").sum() == lost, (column(got, "lost_at_boss").sum(), lost)
    assert column(got, "clear_ships").sum() == sum(table["lives"][f.end] for f in won) and column(got, "clear_bombs").sum() == sum(table["bombs"][f.end - 1] for f in won)
    rose = (np.diff(table["score"]) > 0) & (table["playing"][1:] > 0) & (table["lives"][1:] > 0)
    assert np.array_equal(column(got, "unpaid") + column(got, versions.SCORED), rose)
    return len(won), sum(kills)


def edges():
    """The limit of paid scoring steps in a stop, the rest at a clear and away from one, and a wait."""
    t = rows((5, {}, 1), (300, {"boss": 1}, 0), (3, {"stage": 1, "boss": 0}, 1), (60, {}, 0), (40, {}, 1))
    score = t.columns.index("score")
    t.rows[:, score] = np.arange(len(t)) * 100
    got = same(t, G.TOY)
    assert column(got, versions.SCORED)[5:305].sum() == H.SCORED_MOST and column(got, "unpaid").sum() == 201 and column(got, versions.SCORED).sum() == 100 + 5 + 2 + 60 + 40  # the clear's own step is the old stop's
    assert bosses(t, G.TOY, got) == (1, 0) and column(got, "first_wait").sum() == 1
    assert column(got, "rest_away").sum() == 1 and (column(got, "hold:rest") > 0).sum() == 2


    # Two ships gone at once at the end; a score that starts again; a ship lost on the clear's own step.
    t = rows((5, {}, 1), (100, {"boss": 1, "lives": 2}, 0), (3, {"stage": 1, "boss": 0, "lives": 1}, 1), (9, {"lives": 2}, 1), (3, {"lives": 0}, 1))
    t.rows[:, score] = 900
    t.rows[50:, score] = 40
    got = same(t, G.TOY)
    assert column(got, "lost").sum() == 3 and column(got, "over").sum() == 1 and column(got, versions.SCORED).sum() == 0 and column(got, "points").sum() == 40
    bosses(t, G.TOY, got)
    # Three bombs at the boss, one of them on the step that takes a ship; one more after the clear.
    t = rows((5, {"bombs": 3}, 1), (4, {"boss": 1, "bombs": 2, "lives": 3}, 0), (4, {"boss": 1, "bombs": 1, "lives": 3}, 0), (4, {"boss": 1, "bombs": 0, "lives": 2}, 0), (4, {"boss": 1, "bombs": 3, "lives": 2}, 0), (3, {"stage": 1, "boss": 0, "bombs": 3, "lives": 2}, 1), (3, {"stage": 1, "bombs": 2, "lives": 2}, 1), (2, {"stage": 1, "bombs": 2, "lives": 0}, 1))
    assert column(same(t, G.TOY), "first_bombs").sum() == 2
    # A kill's points 12 s before the clear (60 steps) count, a step more doesn't.
    for ahead, kills in ((60, 1), (61, 0)):
        t = rows((5, {}, 1), (150, {"boss": 1}, 0), (3, {"stage": 1, "boss": 0}, 1), (3, {"lives": 0}, 1))
        t.rows[156 - ahead :, score] = 10_000
        assert bosses(t, G.TOY, same(t, G.TOY)) == (1, kills), ahead


def on_the_way():
    from boss import env, settings

    e = env.make_training(env.Spec.of("toy", settings.TOY_PROTOCOL), settings.CONTROL, None)
    e.reset(seed=1)
    names, row = G.TOY.columns, e.row()
    like = lambda **k: [{**dict(zip(names, row)), **k}[n] for n in names]  # noqa: E731
    e.row = lambda: like()  # noqa: E731  nothing moves: a stop on the way, without a boss
    e.step(1)
    assert e.step(1)[4]["pull"] == 0
    for fields, moved, want in (({}, True, 1), ({}, False, 0), ({"boss": 1}, True, 0), ({"stage": 1}, True, 0), ({"playing": 0}, True, 0)):
        e.counter.row = dict(zip(names, like(**fields)))
        assert e.on_the_way(moved) == want, (fields, moved)
    e.close()


def pulled():
    """`info["pull"]` over whole games in the training environment, against the game's own memory; stage 2 gets none."""
    from boss import env, reward, settings

    spec = env.Spec.of("toy", settings.TOY_PROTOCOL)
    seen = {0: [0, 0], 1: [0, 0]}
    for seed in range(12):
        e = env.make_training(spec, settings.CANDIDATE, None)
        core, rng = e.unwrapped._core, np.random.default_rng(seed)
        _, info = e.reset(seed=seed)
        assert info["pull"] == 1 and info["reward_terms"] == {}
        over, total, terms, was = False, 0.0, {}, core["scroll"]
        while not over:
            core["lives"] = max(core["lives"], 2) if rng.random() < 0.95 else core["lives"]  # far enough to see stage 2
            _, r, over, cut, info = e.step(int(rng.integers(8)) | 1)
            over = over or cut
            total += r
            terms = {k: terms.get(k, 0) + v for k, v in info["reward_terms"].items()}
            want = int(core["stage"] == 0 and not core["boss"] and core["playing"] == 1 and core["scroll"] != was)
            assert info["pull"] == want, (core["stage"], core["boss"], info["pull"])
            seen[min(1, core["stage"])][want] += 1
            was = core["scroll"]
        assert np.isclose(total, reward.pay(reward.weights(settings.CANDIDATE), terms)) and terms["late"] == 0
        e.close()
    assert min(seen[0]) > 100 and seen[1][0] > 100 and seen[1][1] == 0, seen
    return seen


def run(smoke):
    if training.skips():
        return training.SKIPPED
    won = kills = steps_seen = 0
    for seed in range(24):
        t = toy_table(seed, skill=0.3 + 0.05 * (seed % 14))
        got = same(t, G.TOY)
        w, k = bosses(t, G.TOY, got)
        won, kills, steps_seen = won + w, kills + k, steps_seen + len(got)
    assert won > kills > 0
    edges()
    on_the_way()
    seen = pulled()
    return "24 games, %d steps, %d stages cleared, %d of them by a kill; %d steps pulled in stage 1 and none of %d in stage 2" % (steps_seen, won, kills, seen[0][1], seen[1][0])
