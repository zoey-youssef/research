"""plan.md's marks by hand: every row of both readings on both sides of its limit, the parking rule, the outcomes table, the paired range against one worked out apart, and the movement numbers on made-up traces."""

import os
import tempfile

import numpy as np

KIND = "hand-worked"
WHAT = "every row of the readings, the parking rule and the outcomes at each limit and beside it; ships a minute and the paired range against numbers worked out by hand; the movement numbers on made-up traces"


def game(ships, frames):
    return {"terms": {"ships_before": ships, "ships_at": 0, "ships_after": 0, "frames_before": frames - 10, "frames_at": 4, "frames_after": 6}}


def d(value, low, high):
    return {"value": value, "low": low, "high": high, "starts": 100}


def rows(R):
    one, two = R.reading1, R.reading2
    assert one(None, False) == R.NO_READING and one(d(0.3, 0.1, 0.5), False, loaded=False) == R.NO_READING and two(None, True) == R.NO_READING
    assert one(d(0.3, 0.1, 0.5), True) == R.PARKS and one(d(0.0, -0.01, 0.01), True) == R.PARKS  # never "alike"
    assert one(d(0.15, 0.001, 0.3), False) == R.WORSE and one(d(0.149, 0.001, 0.3), False) == R.UNCLEAR and one(d(0.2, 0.0, 0.4), False) == R.UNCLEAR
    assert one(d(-0.15, -0.3, -0.001), False) == R.BETTER and one(d(-0.149, -0.3, -0.001), False) == R.UNCLEAR and one(d(-0.2, -0.4, 0.0), False) == R.UNCLEAR
    assert one(d(0.0, -0.15, 0.15), False) == R.ALIKE and one(d(0.0, -0.151, 0.1), False) == R.UNCLEAR and one(d(0.0, -0.1, 0.151), False) == R.UNCLEAR
    assert one(d(0.14, 0.13, 0.15), False) == R.ALIKE  # under the mark and the whole range inside it
    assert two(d(0.15, 0.001, 0.3), False) == R.SHOWS and two(d(0.149, 0.001, 0.3), False) == R.UNCLEAR and two(d(0.3, 0.0, 0.6), False) == R.UNCLEAR
    assert two(d(0.0, -0.15, 0.15), False) == R.NOT_IN_SHIPS and two(d(0.0, -0.1, 0.151), False) == R.UNCLEAR and two(d(-0.3, -0.5, -0.2), False) == R.UNCLEAR and two(d(0.3, 0.1, 0.5), True) == R.PARKS
    table = {
        (R.BETTER, R.SHOWS): R.REOPENS, (R.BETTER, R.UNCLEAR): R.REOPENS, (R.BETTER, R.NO_READING): R.REOPENS, (R.WORSE, R.NOT_IN_SHIPS): R.FIRMER, (R.WORSE, R.PARKS): R.FIRMER, (R.ALIKE, R.SHOWS): R.FOLLOWS,
        (R.ALIKE, R.NOT_IN_SHIPS): R.NO_YARDSTICK, (R.ALIKE, R.UNCLEAR): R.NO_CHANGE, (R.ALIKE, R.PARKS): R.NO_CHANGE, (R.ALIKE, R.NO_READING): R.NO_CHANGE, (R.PARKS, R.SHOWS): R.NO_CHANGE, (R.UNCLEAR, R.SHOWS): R.NO_CHANGE,
        (R.NO_READING, R.NOT_IN_SHIPS): R.NO_CHANGE, (R.UNCLEAR, R.NOT_IN_SHIPS): R.NO_CHANGE,
    }
    for (a, b), want in table.items():
        assert R.outcome(a, b) == want, (a, b)
    assert set(R.WORDS1) >= {R.NO_READING, R.PARKS, R.WORSE, R.BETTER, R.ALIKE, R.UNCLEAR} and set(R.WORDS2) >= {R.NO_READING, R.PARKS, R.SHOWS, R.NOT_IN_SHIPS, R.UNCLEAR} and set(R.THEN) == set(table.values())
    return len(table)


def parking(R, plan):
    park = lambda still, used: R.parks({"still": still, "most_used": used})  # noqa: E731
    assert plan.STILL == 0.25 and plan.SQUARE == 0.60 and plan.MARK == 0.15 and plan.NOTE == 0.075
    assert park(0.25, 0.0) and not park(0.2499, 0.5999) and park(0.0, 0.60) and park(1.0, 1.0)
    assert not park(0.148, 0.36)  # the teacher itself
    assert "unmeasured" in R.alike_note(None) and "hold for these copies only" in R.alike_note(d(-0.075, -0.2, 0.0)) and "under half the mark" in R.alike_note(d(0.074, -0.1, 0.2))


def ranges(R):
    fps = 60.0
    a = {s: game(s % 5, 3600 + 60 * (s % 7)) for s in range(1000, 1040)}
    b = {s: game((s + 2) % 4, 3600 + 90 * (s % 3)) for s in range(1000, 1050)}  # ten starts more: they don't count
    ships, frames = sum(s % 5 for s in a), sum(3600 + 60 * (s % 7) for s in a)
    assert abs(R.of_set(a, fps) - ships / (frames / 3600.0)) < 1e-12
    assert R.counts({"terms": {"ships_before": 1, "ships_at": 2, "ships_after": 4, "frames_before": 8, "frames_at": 16, "frames_after": 32}}) == (7, 56)
    got = R.difference(a, b, fps, draws=400, seed=1)
    both = sorted(a)
    assert got["starts"] == 40 and abs(got["value"] - (R.of_set(a, fps, both) - R.of_set(b, fps, both))) < 1e-12
    pick = np.random.default_rng(1).integers(40, size=(400, 40))  # by hand: the same starts for both
    drawn = [R.of_set({i: a[both[j]] for i, j in enumerate(row)}, fps) - R.of_set({i: b[both[j]] for i, j in enumerate(row)}, fps) for row in pick]
    low, high = np.quantile(drawn, [0.025, 0.975])
    assert abs(got["low"] - low) < 1e-9 and abs(got["high"] - high) < 1e-9 and got["low"] < got["value"] < got["high"]
    same = R.difference(a, a, fps, draws=200, seed=1)  # paired: a set against itself is 0 with no range; drawn apart it would have one
    assert same["value"] == 0 and same["low"] == 0 and same["high"] == 0
    assert R.difference(a, {s + 5000: g for s, g in b.items()}, fps, draws=10, seed=1) is None
    few = R.difference(a, b, fps, draws=50, seed=1, starts=[1000, 1001, 2000])
    assert few["starts"] == 2
    return got


def movement():
    from plays import numbers
    from powerups.layout import COLUMNS

    with tempfile.TemporaryDirectory() as folder:
        def trace(seed, xs, ys, decisions):
            steps = np.zeros((len(xs), len(COLUMNS)))
            steps[:, COLUMNS.index("plays")], steps[:, COLUMNS.index("x")], steps[:, COLUMNS.index("y")] = 1, xs, ys
            np.savez(os.path.join(folder, "%d.npz" % seed), steps=steps, decisions=np.array(decisions, dtype=np.int16))

        directions = [0, 0, 1, 2]
        trace(1, [100] * 40, [100] * 40, [0, 1] * 20)  # never a direction, one place
        trace(2, list(range(60, 260, 5)), [150] * 40, [2, 3] * 20)  # always one, across the screen
        trace(3, [0] * 40, [0] * 40, [0] * 40)  # not of the set: it must not count
        still = numbers.movement(folder, [1], directions)
        assert still == {"still": 1.0, "places": 0.0, "most_used": 1.0}, still
        both = numbers.movement(folder, [1, 2], directions)
        assert both["still"] == 0.5 and 0.5 < both["most_used"] < 0.75 and both["places"] > 20, both


def whole_read():
    """`plays.whole.read` on made-up sets: which sets each reading takes, a cut set's hint, the starts nobody saw, and the two copies trained alike only when both are whole."""
    from plays import plan, whole
    from plays import readings as R

    names, scale = [c.name for c in plan.COPIES], plan.Scale(games=30, draws=300)
    starts = range(1000, 1030)
    ships = dict(zip(names, (6, 3, 1, 2, 2)))  # the transformer loses most, today's at 0.86 fewest
    games = {n: {s: game(k + s % 2, 3600) for s in starts} for n, k in ships.items()}
    moving, loaded = {"still": 0.1, "most_used": 0.3}, {n: True for n in names}
    rows = {n: moving for n in names}
    got = whole.read(games, rows, loaded, 60.0, scale, [1000, 1001, 1002])
    assert abs(got["pair"]["value"] - 3.0) < 1e-9 and abs(got["gap"]["value"] - 2.0) < 1e-9 and abs(got["stop"]["value"] - 5.0) < 1e-9 and got["alike"]["value"] == 0
    assert (got["reading1"], got["reading2"], got["outcome"]) == (R.WORSE, R.SHOWS, R.FIRMER) and got["pair_unseen"]["starts"] == 3 and got["hint"] == {"pair": False, "gap": False}
    cut = {**games, names[1]: {s: g for s, g in games[names[1]].items() if s < 1010}, names[4]: {s: g for s, g in games[names[4]].items() if s < 1029}}
    got = whole.read(cut, rows, loaded, 60.0, scale, [1000])
    assert got["pair"]["starts"] == 10 and got["hint"] == {"pair": True, "gap": True} and got["alike"] is None and "unmeasured" in got["note"]
    got = whole.read(games, {**rows, names[0]: {"still": 0.3, "most_used": 0.3}}, loaded, 60.0, scale, [1000])
    assert (got["reading1"], got["reading2"]) == (R.PARKS, R.SHOWS) and got["parked"][names[0]] and got["outcome"] == R.NO_CHANGE
    got = whole.read({**games, names[2]: {}}, {**rows, names[2]: None}, {**loaded, names[2]: False}, 60.0, scale, [1000])
    assert (got["reading1"], got["reading2"], got["gap"], got["stop"]) == (R.WORSE, R.NO_READING, None, None)
    got = whole.read({**games, names[0]: {}}, {**rows, names[0]: None}, loaded, 60.0, scale, [1000])  # loaded, and the time reached none of its games
    assert got["reading1"] == R.NO_READING and got["pair"] is None


def run(smoke):
    from plays import plan
    from plays import readings as R

    n = rows(R)
    parking(R, plan)
    got = ranges(R)
    movement()
    whole_read()
    return "%d rows of the outcomes table, every limit of both readings on both sides; a paired range of %+.3f to %+.3f equal to the hand-drawn one" % (n, got["low"], got["high"])
