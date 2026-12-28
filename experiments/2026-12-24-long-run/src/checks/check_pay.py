"""The reward in training, step by step, against the same rules over whole tables (`boss.pay`): the kill's sign, and what an outlasted boss ends."""

import dataclasses

import numpy as np

from checks.check_stops import rows
from checks.training import column, fed, scorer, toy_table, with_words
from hold import reward as H
from hold import stops, versions
from scoring import game as G
from scoring import steps

KIND = "reference, hand-worked"
WHAT = "on made-up games the training reward is ten times what the rules pay over the whole table, step by step, under this experiment's rules and boss-longer's, and those are the copied scorer's; a kill with a medal in its step counts, two parts at once don't, nor do a kill's points alone or the sign alone; an outlasted boss pays nothing and ends all pay but the costs; the logged clears, kills and lost ships are the scorer's fights'"


def same(table, game, rules=None):
    from boss import pay, reward, settings

    rules = rules or pay.NOW
    c = reward.Counter(game, rules)
    c.begin(table.rows[0].tolist(), table.words[0])
    got, (want, paid) = fed(c, table), scorer(table, game, settings.REWARD, rules)
    assert np.allclose([reward.pay(reward.weights(), g) for g in got], settings.REWARD_SCALE * paid, rtol=0, atol=1e-9)
    for ours, theirs in (("scroll", "scroll"), ("stage", "stage"), ("lost", "lost"), ("over", "over"), ("points", "points"), ("hold:still", "hold:still"), ("hold:rest", "hold:rest"), (versions.SCORED, versions.SCORED), (versions.UNKILLED, versions.UNKILLED), ("shut_scroll", "shut:scroll"), ("shut_stage", "shut:stage"), ("shut_scored", "shut:" + versions.SCORED)):
        assert np.array_equal(column(got, ours), want[theirs]), ours
    return got


def bosses(table, game, got, rules=None):
    from boss import pay

    rules = rules or pay.NOW
    credit = steps.Credit(0, len(table) - 1, True, True)
    fights = stops.fights(table, credit)
    won = [f for f in fights if f.won]
    kills = [bool(pay.kill_steps(table, table.words, f, game.fps, rules)) for f in won]
    clear = np.flatnonzero(column(got, "clears"))
    assert (clear + 1).tolist() == [f.end for f in won] and column(got, "kills")[clear].tolist() == [float(k) for k in kills]
    first = next((f for f in fights if f.stage == 0), None)
    ended = first is not None and first.won
    assert column(got, "first_kill").sum() == (ended and kills[0]) and column(got, "first_wait").sum() == (ended and not kills[0])
    lost = sum(int(np.maximum(0, -np.diff(table["lives"][f.begin : f.end + 1])).sum()) for f in fights)
    assert column(got, "lost_at_boss").sum() == lost, (column(got, "lost_at_boss").sum(), lost)
    assert column(got, "clear_ships").sum() == sum(table["lives"][f.end] for f in won) and column(got, "clear_bombs").sum() == sum(table["bombs"][f.end - 1] for f in won)
    rose = (np.diff(table["score"]) > 0) & (table["playing"][1:] > 0) & (table["lives"][1:] > 0)
    assert np.array_equal(column(got, "unpaid") + column(got, versions.SCORED) + column(got, "shut_scored"), rose)
    return len(won), sum(kills)


def old(table, game):
    """boss-longer's rules: the copied scorer's counts to the last number."""
    from boss import pay

    credit = steps.Credit(0, len(table) - 1, True, True)
    ours, theirs = pay.counts(table, table.words, credit, steps.clock(table), game.fps, pay.BEFORE), versions.counts(table, credit, steps.clock(table), game.fps)
    assert all(np.array_equal(ours[k], theirs[k]) for k in theirs) and not any(ours["shut:" + k].any() for k in pay.SHUT)
    return bosses(table, game, same(table, game, pay.BEFORE), pay.BEFORE)


def won(gains, changes, after=20, lives=2):
    """5 moving rows, a boss from row 6 on, the clear on row 106, then ``after`` moving rows that all score, and the end. ``gains``: [(row, points)]."""
    t = rows((5, {}, 1), (100, {"boss": 1}, 0), (1, {"stage": 1, "boss": 0}, 1), (after, {}, 1), (1, {"lives": 0}, 1))
    score = t.columns.index("score")
    for at, points in [*gains, *((k, 100) for k in range(107, 107 + after))]:
        t.rows[at:, score] += points
    return with_words(t, changes=changes)


def signs():
    """By hand: which steps are kills, and what is paid from the clear on."""
    from boss import reward

    paid_after = 10 * (22 * 0.004 + 20 * 0.01)  # the distance of the clear's step, of 20 more and of the one that takes the last ship, and 20 scoring steps
    end = -10 * (0.5 + 0.1)
    for what, gains, changes, kill, points_alone, sign_alone in (
        ("a kill, the sign on the next step", [(80, 10_000)], [81], 1, 0, 0), ("on the same step", [(80, 10_000)], [80], 1, 0, 0),
        ("a medal in the kill's step", [(80, 12_000)], [81], 1, 0, 0), ("two parts at once", [(40, 12_000)], [], 0, 1, 0),
        ("two parts at once, then outlasted", [(40, 12_000)], [80], 0, 1, 1), ("outlasted", [], [80], 0, 0, 1), ("the sign two steps late", [(80, 10_000)], [82], 0, 1, 1),
        ("the sign a step early", [(80, 10_000)], [79], 0, 1, 1), ("a part with the sign", [(80, 6_000)], [80], 0, 0, 1), ("a kill long before the clear", [(20, 10_000)], [21], 1, 0, 0),
        ("two steps of a kill's points, one signed", [(40, 12_000), (80, 10_000)], [81], 1, 1, 0), ("two in a row, the sign on the second", [(79, 12_000), (80, 10_000)], [80], 1, 0, 0),
    ):
        t = won(gains, changes)
        got = same(t, G.TOY)
        assert bosses(t, G.TOY, got) == (1, kill), what
        assert (column(got, "points_alone").sum(), column(got, "sign_alone").sum()) == (points_alone, sign_alone), what
        pays = [reward.pay(reward.weights(), g) for g in got]
        assert np.isclose(sum(pays[105:]), end + (10 + paid_after if kill else 0)), (what, sum(pays[105:]))
        assert kill or max(pays[105:]) == 0
    # The last ship goes on the kill's own step, before any sign: counted as unconfirmed, and nothing is paid for it.
    t = with_words(rows((5, {}, 1), (50, {"boss": 1}, 0), (1, {"lives": 0, "score": 10_000}, 0)))
    assert column(same(t, G.TOY), "points_alone").sum() == 1
    # A later boss that is outlasted still pays its clear and ends nothing; and once the first was outlasted, a later kill pays nothing either.
    for first, both in ((True, 2), (False, 0)):
        t = rows((5, {}, 1), (50, {"boss": 1}, 0), (10, {"stage": 1, "boss": 0}, 1), (50, {"boss": 1}, 0), (10, {"stage": 2, "boss": 0}, 1), (2, {"lives": 0}, 1))
        if first:
            t.rows[40:, t.columns.index("score")] += 10_000
        got = same(with_words(t, changes=[41, 100]), G.TOY)
        assert column(got, "stage").sum() == both and column(got, "clears").sum() == 2 and column(got, "shut_stage").sum() == 2 - both
    # A boss that dies in a late start's wait: the word is already changed at the first observation.
    c, row = reward.Counter(G.TOY), dict(zip(G.TOY.columns, won([], []).rows[50].tolist()))
    line = lambda **k: [int({**row, **k}[n]) for n in G.TOY.columns]  # noqa: E731
    c.begin(line(score=10_000), 256, start={"held": None, "moving": 0, "used": 0, "row": line()}, frames=20)
    c.step(line(score=10_000), 256, 4)
    got = c.step(line(score=10_000, stage=1, boss=0), 256, 4)
    assert (got["kills"], got["stage"], got["shut_stage"]) == (1, 1, 0)


def edges():
    """The limit of paid scoring steps in a stop, the rest at a clear and away from one, and a wait, by boss-longer's rules, whose pay goes on after it."""
    from boss import pay

    t = with_words(rows((5, {}, 1), (300, {"boss": 1}, 0), (3, {"stage": 1, "boss": 0}, 1), (60, {}, 0), (40, {}, 1)))
    score = t.columns.index("score")
    t.rows[:, score] = np.arange(len(t)) * 100
    got = same(t, G.TOY, pay.BEFORE)
    assert column(got, versions.SCORED)[5:305].sum() == H.SCORED_MOST and column(got, "unpaid").sum() == 201 and column(got, versions.SCORED).sum() == 100 + 5 + 2 + 60 + 40  # the clear's own step is the old stop's
    assert bosses(t, G.TOY, got, pay.BEFORE) == (1, 0) and column(got, "first_wait").sum() == 1
    assert (column(got, "hold:rest") > 0).sum() == 2
    # Two ships gone at once at the end; a score that starts again; a ship lost on the clear's own step.
    t = with_words(rows((5, {}, 1), (100, {"boss": 1, "lives": 2}, 0), (3, {"stage": 1, "boss": 0, "lives": 1}, 1), (9, {"lives": 2}, 1), (3, {"lives": 0}, 1)))
    t.rows[:, score] = 900
    t.rows[50:, score] = 40
    got = same(t, G.TOY)
    assert column(got, "lost").sum() == 3 and column(got, "over").sum() == 1 and column(got, versions.SCORED).sum() == 0 and column(got, "points").sum() == 40
    bosses(t, G.TOY, got)
    # Three bombs at the boss, one of them on the step that takes a ship; one more after the clear.
    t = with_words(rows((5, {"bombs": 3}, 1), (4, {"boss": 1, "bombs": 2, "lives": 3}, 0), (4, {"boss": 1, "bombs": 1, "lives": 3}, 0), (4, {"boss": 1, "bombs": 0, "lives": 2}, 0), (4, {"boss": 1, "bombs": 3, "lives": 2}, 0), (3, {"stage": 1, "boss": 0, "bombs": 3, "lives": 2}, 1), (3, {"stage": 1, "bombs": 2, "lives": 2}, 1), (2, {"stage": 1, "bombs": 2, "lives": 0}, 1)))
    assert column(same(t, G.TOY), "first_bombs").sum() == 2
    # Under boss-longer's rules a kill's points 12 s before the clear (60 steps) count, a step more doesn't.
    for ahead, kills in ((60, 1), (61, 0)):
        t = rows((5, {}, 1), (150, {"boss": 1}, 0), (3, {"stage": 1, "boss": 0}, 1), (3, {"lives": 0}, 1))
        t.rows[156 - ahead :, score] = 10_000
        assert old(with_words(t), G.TOY) == (1, kills), ahead


def run(smoke):
    from boss import pay

    beaten = kills = steps_seen = shut = 0
    for seed in range(160):
        t = toy_table(seed, skill=0.3 + 0.05 * (seed % 14))
        got = same(t, G.TOY)
        w, k = bosses(t, G.TOY, got)
        beaten, kills, steps_seen, shut = beaten + w, kills + k, steps_seen + len(got), shut + int(column(got, "shut_scored").sum() > 0)
        old(t, G.TOY)
        only = dataclasses.replace(pay.NOW, stages=())  # no boss has to be killed: nothing ends
        assert not any(column(same(t, G.TOY, only), "shut_" + k).any() for k in ("scroll", "stage", "scored"))
    assert beaten > kills > 0 and shut > 3, (beaten, kills, shut)
    edges()
    signs()
    return "160 games, %d steps, %d stages cleared, %d of them by a kill, pay ended in %d; 12 hand-made endings" % (steps_seen, beaten, kills, shut)
