"""Measure 2's parts by hand: the label, the area under the curve, the carried share, the games drawn anew, and the read-out on made-up features."""

import numpy as np

KIND = "hand-worked"
WHAT = "the label on made-up ship counts, with a loss in the first decisions and at the last; the area under the curve against a count by hand, with ties and with rows counted several times; the carried share; the read-out on made-up features that carry over and on ones that don't"


def by_hand(scores, y):
    pos, neg = [s for s, t in zip(scores, y) if t], [s for s, t in zip(scores, y) if not t]
    return sum((p > n) + 0.5 * (p == n) for p in pos for n in neg) / (len(pos) * len(neg))


def run(smoke):
    from units import across, plan, readout

    # The label: the 30 decisions before the one at which the count has fallen.
    lives = np.array([3] * 5 + [2] * 60 + [1] * 40 + [0])
    y = readout.labels(lives)
    assert readout.losses(lives) == 3 and y[:5].all() and y[5:35].sum() == 0 and y[35:65].all() and y[65:75].sum() == 0 and y[75:105].all() and not y[105] and y.sum() == 65
    assert readout.labels([2, 2, 2]).sum() == 0 and readout.labels([2, 1], 30).tolist() == [True, False] and readout.labels([1, 2, 2]).sum() == 0  # a ship won isn't one lost
    assert readout.labels([3] * 40 + [2], 30).sum() == 30 and not readout.labels([3] * 40 + [2], 30)[:10].any()

    # The area, with ties, and with rows counted several times as if they were there so often.
    rng = np.random.default_rng(0)
    s, t = np.round(rng.normal(size=60), 1), rng.random(60) < 0.3
    assert abs(readout.area(s, t) - by_hand(s, t)) < 1e-12 and readout.area([0, 1, 2, 3], [0, 0, 1, 1]) == 1 and readout.area([3, 2, 1, 0], [0, 0, 1, 1]) == 0 and readout.area([1, 1, 1, 1], [0, 1, 0, 1]) == 0.5
    times = rng.integers(0, 4, size=(5, 60))
    got = readout.area(s, t, times)
    for row, value in zip(times, got):
        assert abs(value - by_hand(np.repeat(s, row), np.repeat(t, row))) < 1e-12
    assert abs(readout.area(s, t, times[0]) - got[0]) < 1e-12

    # The carried share, and its guard against a read-out of its own that is at chance.
    assert abs(readout.share(0.7, 0.9) - 0.5) < 1e-12 and readout.share(0.5, 0.9) == 0 and abs(readout.share(0.52, 0.5) - 2.0) < 1e-9 and readout.share(0.4, 0.9) < 0

    # Games drawn anew: every draw counts as many games as there are, and a game's rows together.
    games = np.repeat([1001, 1003, 1005, 1007], [3, 1, 4, 2])
    times = readout.drawn(games, 200)
    assert times.shape == (200, 10) and all(len(set(row[games == g])) == 1 for row in times for g in set(games)) and all(sum(row[games == g][0] for g in set(games)) == 4 for row in times)
    assert np.array_equal(times, readout.drawn(games, 200)) and len({tuple(r) for r in times}) > 20

    # The read-out. In game a and game b unit 0 tells the label: it carries. In game c unit 1 tells it and unit 0 says nothing: it doesn't.
    def made(n, unit, shift):
        y = rng.random(n) < 0.2
        x = rng.normal(size=(n, 6)) + shift
        x[:, unit] += 2.5 * y
        return x, y

    class Stored:
        def __init__(self, n, y):
            self.starts = np.repeat(np.arange(1000, 1000 + n // 50), 50)
            self.even, self.labels = self.starts % 2 == 0, y

    data = {"a": made(1000, 0, 0.0), "b": made(1000, 0, 5.0), "c": made(1000, 1, -3.0)}
    stored = {g: Stored(1000, y) for g, (_, y) in data.items()}
    scores = across.scores({g: x for g, (x, _) in data.items()}, stored, 200)
    areas = across.areas(scores, stored, 50)
    assert all(areas[g, g][0] > 0.9 for g in data) and areas["a", "b"][0] > 0.9 and areas["b", "a"][0] > 0.9 and abs(areas["a", "c"][0] - 0.5) < 0.1 and abs(areas["c", "a"][0] - 0.5) < 0.1, {k: v[0] for k, v in areas.items()}
    assert areas["a", "b"][1].shape == (50,) and abs(areas["a", "b"][1].mean() - areas["a", "b"][0]) < 0.02
    w1, w2 = readout.fit(data["a"][0][:400], data["a"][1][:400], 200), readout.fit(data["a"][0][:400], data["a"][1][:400], 200)
    assert np.array_equal(w1[0], w2[0]) and w1[1] == w2[1] and int(np.argmax(np.abs(w1[0]))) == 0
    x = readout.standard(data["b"][0], data["b"][0][:500])
    assert abs(x[:500].mean()) < 1e-9 and abs(x[:500].std(0) - 1).max() < 1e-9 and readout.standard(np.ones((4, 2)), np.ones((4, 2))).tolist() == [[0, 0]] * 4

    # The reading of a network whose read-out carries between a and b only, against floors that carry nothing.
    flat = {k: (0.5 + 0.4 * (k[0] == k[1]), np.full(50, 0.5 + 0.4 * (k[0] == k[1]))) for k in areas}
    got = across.reading(areas, [flat, flat], ["a", "b", "c"])
    assert got["pairs"]["a to b"]["mark"] == "reads across" == got["pairs"]["b to a"]["mark"] and got["pairs"]["a to c"]["mark"] == "no more than the floors" and got["reading"] == "no more than the floors"
    assert across.reading(areas, [flat, flat], ["a", "b"])["reading"] == "reads across" and across.reading(areas, [flat, areas], ["a", "b"])["reading"] == "no more than the floors"
    return "areas equal to the hand count on 60 rows with ties and on 5 draws; a read-out that carries reads %.2f across, one that doesn't %.2f" % (areas["a", "b"][0], areas["a", "c"][0])
