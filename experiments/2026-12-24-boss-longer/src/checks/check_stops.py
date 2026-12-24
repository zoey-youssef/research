"""Stops, fights, the kill's points and lost fights made longer, on hand-made tables. The made-up
game runs 20 frames a second: 10 s are 50 steps, 3 s are 15, 12 s are 60, two minutes are 600."""

import numpy as np

from checks.tables import GAME, table
from hold import reward, stops
from scoring import steps

KIND = "hand-worked"
WHAT = "each stop's rows, length, pay, end and cause; each fight's rows and result; the kill's points on and beside the 12 s; a lost fight made longer"


def rows(*parts):
    """A table from (how many rows, {changes on the first of them}, whether the stage moves)."""
    out, at = [{}], 0
    for n, change, moves in parts:
        for k in range(n):
            at += moves
            out.append({"scroll0": at, **(change if k == 0 else {})})
    return table(out)


def paid(t, **how):
    (credit,) = [c for c in steps.credits(t, GAME.ships)][:1]
    p, r, _, found = stops.pay(t, credit, steps.clock(t), reward.Hold.of(GAME.fps, **how), GAME.fps)
    return p, r, found


def as_tuple(s):
    return s.stage, s.begin, s.end, s.held, s.paid, s.rest, s.how, s.boss, s.after, s.cause


def found():
    # Rows 1-10 move. Bomb on row 11, the stage stands still from it: 20 rows, then moves for 30.
    # Row 61 on: 100 still rows, of which the boss is up from row 71. Row 161: the next stage.
    t = rows((10, {}, 1), (20, {"bombs": 1}, 0), (30, {}, 1), (10, {}, 0), (90, {"boss": 1}, 0), (5, {"stage": 1, "boss": 0}, 0), (9, {"lives": 0}, 0))
    p, r, got = paid(t)
    assert [as_tuple(s) for s in got] == [
        (0, 11, 60, 80, 80, 0, reward.MOVED, False, stops.BOMB, stops.BOMB),
        (0, 61, 161, 400, 400, 2000, reward.CLEARED, True, None, stops.BOSS),
        (1, 162, 166, 16, 16, 0, reward.OVER, False, None, stops.STAGE),
    ], [as_tuple(s) for s in got]
    assert np.flatnonzero(p).tolist() == [*range(10, 30), *range(60, 160), *range(161, 165)] and np.flatnonzero(r).tolist() == [160] and set(p) == {0, 4}
    # A long stop that ends by moving on gets its rest there.
    _, r, (one,) = paid(rows((5, {}, 1), (50, {}, 0), (30, {}, 1), (3, {}, 1)))
    assert as_tuple(one) == (0, 6, 85, 200, 200, 2200, reward.MOVED, False, None, stops.STAGE) and np.flatnonzero(r).tolist() == [84]
    # A pause on the way: not in play, not paid, and the stop goes on. A stop on the very first step.
    p, r, (one,) = paid(rows((5, {}, 1), (30, {}, 0), (10, {"playing": 0}, 0), (30, {"playing": 1}, 0), (2, {"stage": 1}, 1)))
    assert as_tuple(one) == (0, 6, 76, 240, 240, 2160, reward.CLEARED, False, None, stops.STAGE) and np.flatnonzero(p == 0).tolist() == [*range(5), *range(35, 45), 75, 76]
    assert [(s.begin, s.held, s.paid) for s in paid(rows((20, {}, 0)))[2]] == [(1, 80, 80)]
    # The ship goes on row 26: its step isn't paid, the one before is.
    p, _, (one,) = paid(rows((5, {}, 1), (20, {}, 0), (3, {"lives": 0}, 0)))
    assert (one.end, one.held) == (26, 80) and np.flatnonzero(p).tolist() == [*range(5, 25)]
    # The recording ends in a stop.
    _, _, (cut,) = paid(rows((5, {}, 1), (60, {}, 0)))
    assert as_tuple(cut) == (0, 6, 65, 240, 240, 0, reward.CUT, False, None, stops.STAGE)
    # A bomb or a ship 15 steps before a stop is near it, 16 isn't; the later one is the cause; a
    # bomb that goes with the ship isn't one; and more bombs aren't either.
    for change, gap, want in (({"bombs": 1}, 15, stops.BOMB), ({"bombs": 1}, 16, None), ({"lives": 2}, 15, stops.SHIP), ({"lives": 2, "bombs": 0}, 3, stops.SHIP), ({"bombs": 3}, 3, None)):
        _, _, got = paid(rows((5, {}, 1), (gap, change, 1), (60, {}, 0)))
        assert [s.after for s in got] == [want], (change, gap, got)
    _, _, got = paid(rows((5, {}, 1), (4, {"lives": 2}, 1), (4, {"bombs": 1}, 1), (60, {}, 0)))
    assert got[0].after == stops.BOMB
    # A continue in the middle of a stop: the game over before it is the other credit's, and so is a
    # bomb there. A bomb of the new credit's own counts.
    for own, want in (({}, None), ({"bombs": 1}, stops.BOMB)):
        t = rows((5, {}, 1), (20, {}, 0), (2, {"bombs": 1}, 0), (3, {"lives": 0}, 0), (1, {"lives": 3, "bombs": 2}, 0), (60, own, 0))
        first, second = steps.credits(t, GAME.ships)
        got = stops.pay(t, second, steps.clock(t), reward.Hold.of(GAME.fps), GAME.fps)[3]
        assert [(s.after, s.held >= 200) for s in got] == [(want, True)], (second, got)
    # Without a limit, and without the rest.
    long = rows((5, {}, 1), (700, {}, 0), (2, {"stage": 1}, 1))
    assert [paid(long, **k)[2][0].paid for k in ({}, {"limit_s": None, "rest": False}, {"limit_s": 60.0}, {"limit_s": 180.0})] == [2400, 2800, 1200, 2800]
    assert [paid(long, **k)[2][0].rest for k in ({}, {"rest": False}, {"limit_s": 60.0}, {"limit_s": 180.0})] == [0, 0, 0, 800]


WON = [(10, {}, 1), (10, {}, 0), (100, {"boss": 1}, 0)]


def fight():
    # The boss enters on row 21 and again on row 71; the ship lost on the way stays in the fight. The
    # scene before the next stage isn't in play. The second stage's fight is lost, the third unseen.
    t = rows((10, {}, 1), (10, {}, 0), (30, {"boss": 1}, 0), (20, {"boss": 0, "lives": 2}, 0), (30, {"boss": 1}, 0), (25, {"boss": 0, "playing": 0}, 0),
             (10, {"stage": 1, "playing": 1}, 1), (40, {"boss": 1}, 0), (3, {"lives": 0}, 0))
    (credit,) = steps.credits(t, GAME.ships)
    a, b = stops.fights(t, credit)
    assert (a.stage, a.begin, a.end, a.won, a.ships) == (0, 21, 126, True, 3) and (b.stage, b.begin, b.end, b.won, b.ships) == (1, 136, 176, False, 2), (a, b)
    # Rows 22 to 100 and 126 are in play; rows 137 to 176.
    assert np.isclose(stops.seconds(t, a, GAME.fps), 80 * 4 / 20) and np.isclose(stops.seconds(t, b, GAME.fps), 40 * 4 / 20)
    cut = rows(*WON)
    assert stops.fights(cut, steps.credits(cut, GAME.ships)[0]) == []
    # The last ship goes as the boss enters: no fight. One step later: a fight of one step.
    for n, want in ((0, []), (1, [(11, 12)])):
        t = rows((10, {}, 1), *[(n, {"boss": 1}, 0)] * n, (3, {"boss": 1, "lives": 0}, 0))
        got = stops.fights(t, steps.credits(t, GAME.ships)[0])
        assert [(f.begin, f.end) for f in got] == want, got
        assert all(stops.seconds(stops.stretched(t, steps.credits(t, GAME.ships)[0], f, 140.0, GAME.fps, 4)[0], stops.Fight(0, 11, 711, False, 3), GAME.fps) == 140.0 for f in got)


def kill():
    """The clear is on row 121: its last 12 s are the steps of rows 61 to 121."""
    for won in (True, False):
        for at, points, want in ((61, 10_000, True), (60, 10_000, not won), (61, 9_999, False), (121, 10_000, True), (21, 10_000, False)):
            t = rows(*WON, (3, {"stage": 1} if won else {"lives": 0}, 0))
            score = t.columns.index("score")
            t.rows[at:, score] += points
            (one,) = stops.fights(t, steps.credits(t, GAME.ships)[0])
            assert (one.begin, one.end, one.won) == (21, 121, won)
            assert stops.marked(t, one, GAME.fps) == want, (won, at, points)
    t = rows(*WON, (3, {"stage": 1}, 0))
    t.rows[100:, t.columns.index("score")] += 700
    (one,) = stops.fights(t, steps.credits(t, GAME.ships)[0])
    assert stops.marked(t, one, GAME.fps, 700) and not stops.marked(t, one, GAME.fps, 701)


def longer():
    t = rows(*WON, (3, {"lives": 0}, 0))
    credit = steps.credits(t, GAME.ships)[0]
    (f,) = stops.fights(t, credit)
    assert stops.seconds(t, f, GAME.fps) == 20.0
    new, c, g = stops.stretched(t, credit, f, 140.0, GAME.fps, 4)
    assert (len(new), c.last, g.begin, g.end) == (len(t) + 600, credit.last + 600, f.begin, f.end + 600) and stops.seconds(new, g, GAME.fps) == 140.0
    assert steps.credits(new, GAME.ships)[0] == c and stops.fights(new, c) == [g] and np.array_equal(new.rows[:121], t.rows[:121]) and np.array_equal(new.rows[-3:], t.rows[-3:])
    assert np.array_equal(steps.clock(new)[[0, 10, -1]], steps.clock(t)[[0, 10, -1]])
    # Scoring on each added step, and the score never falls back after them.
    score = t.columns.index("score")
    scoring = stops.stretched(t, credit, f, 140.0, GAME.fps, 4, 100)[0]
    gained = np.diff(scoring.rows[:, score])
    assert np.flatnonzero(gained).tolist() == list(range(120, 720)) and set(gained[120:720]) == {100} and gained.min() == 0
    assert np.array_equal(np.delete(scoring.rows, score, 1), np.delete(new.rows, score, 1)) and np.array_equal(scoring.frames, new.frames)
    # Already as long, or longer: as it was. Between two steps: the next whole one.
    for s, more in ((20.0, 0), (15.0, 0), (20.1, 1), (20.2, 1), (20.21, 2)):
        assert len(stops.stretched(t, credit, f, s, GAME.fps, 4)[0]) == len(t) + more, s


def run(smoke):
    found()
    fight()
    kill()
    longer()
    return "15 stops, 4 fights, 12 markers, 6 stretches"
