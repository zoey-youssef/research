"""The reward in training is the scorer's, step by step, and says what happened to the bosses."""

import numpy as np

from checks.check_stops import rows
from checks.training import column, fed, scorer, toy_table
from hold import reward as H
from hold import stops, versions
from scoring import game as G
from scoring import steps

KIND = "reference"
WHAT = "on made-up games each arm's training reward is ten times what the scorer pays, step by step, for the reward it trains with; the logged clears, kills and lost ships are the scorer's fights'"


def same(table, game):
    from boss import reward, settings

    out = {}
    for arm, how in settings.ARMS.items():
        c = reward.Counter(game)
        c.begin(table.rows[0].tolist())
        got, (want, paid) = fed(c, table), scorer(table, game, how.reward)
        weight = reward.weights(arm)
        assert np.allclose([reward.pay(weight, g) for g in got], settings.REWARD_SCALE * paid, rtol=0, atol=1e-9), arm
        for ours, theirs in (("scroll", "scroll"), ("stage", "stage"), ("lost", "lost"), ("over", "over"), ("points", "points"), ("hold:still", "hold:still"), ("hold:rest", "hold:rest"), (versions.SCORED, versions.SCORED), (versions.UNKILLED, versions.UNKILLED)):
            assert np.array_equal(column(got, ours), want[theirs]), ours
        out[arm] = got
    first, *others = out.values()
    assert all(first == o for o in others)
    return first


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
    assert (column(got, "hold:rest") > 0).sum() == 2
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


def run(smoke):
    won = kills = steps_seen = 0
    for seed in range(24):
        t = toy_table(seed, skill=0.3 + 0.05 * (seed % 14))
        got = same(t, G.TOY)
        w, k = bosses(t, G.TOY, got)
        won, kills, steps_seen = won + w, kills + k, steps_seen + len(got)
    assert won > kills > 0
    edges()
    return "24 games, %d steps, %d stages cleared, %d of them by a kill" % (steps_seen, won, kills)
