"""Where the ship sits, on made-up fights whose answer is known (`survival.made_up`)."""

import numpy as np

KIND = "planted signal, hand-worked"
WHAT = "a planted fixed path is found as one, a ship that stays put as one place, and one that wanders as neither; a planted dodger moves out of the way, and a wanderer, a path and a place that never look don't; the best square, the distance between paths and the closest ball by hand"


def run(smoke):
    from survival import count, made_up, place

    want = {"path": (True, False, False), "place": (None, True, False), "wanders": (False, False, False), "dodges": (False, False, True)}
    n = 8 if smoke else 12
    for how, (path, one_place, moves) in want.items():
        got = place.reading(place.facts(made_up.fights(how, n, seconds=90), count.draws(n, times=200)))
        assert path is None or got["path"] == path, (how, got)
        assert got["place"] == one_place and got["moves"] == moves, (how, got)

    h = np.zeros((80, 56))
    h[10:22, 20:32], h[60, 5] = 1, 36
    share, corner = place.best_square(h)
    assert share == 0.8 and corner.tolist() == [80, 40]

    still = lambda x: {"t": np.arange(100) * 4 / 59.29, "xy": np.tile([float(x), 100.0], (100, 1)), "ok": np.ones(100, bool)}  # noqa: E731
    same = place.paths([still(0), still(30), still(60)], np.array([[1.0, 1, 1], [1, 1, 0]]))["same"]
    assert same.tolist() == [30.5, 30.5]  # the medians of 30, 30, 60 and of 30, to the pixel
    assert place.closest(np.array([[0.0, 0], [10, 0], [np.nan, 0]]), [np.array([[3.0, 4]]), np.zeros((0, 2)), np.array([[0.0, 0]])]) == 5.0
    return "%d made-up fights of each kind" % n
