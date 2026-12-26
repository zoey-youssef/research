"""The four terms on made-up games, worked out by hand."""

import numpy as np

import pays
import terms
from checks import made_up
from scoring import game as G

KIND = "hand-worked"
WHAT = "a made-up game pays each term what plan.md's table says; two games with equal scoring steps and different points are told apart by all but today's; the step-by-step counter pays what the whole-table one does; `today` is `reward-check`'s own count"
FPS = G.GUNBIRD.fps


def total(game, m=100.0):
    table, words, c = game
    s = terms.streams(terms.paid_points(table, c), terms.stops_of(table, c, FPS), m, m)
    for name in terms.NAMES:
        assert np.allclose(terms.fed(name, m, table, c, FPS), s[name], atol=1e-9), name
    assert np.allclose(s[terms.TODAY], pays.counts(table, words, c, "simple")["scored-steps"])
    return {k: float(v.sum()) for k, v in s.items()}


def run(smoke):
    # Before the boss: 10 steps of one typical score, 2 of three (2 units), 1 of 100 (capped at 5 units). At the boss 150 steps of three.
    way = ((40, {}, 1, 0, 0), (10, {}, 1, 100, 0), (2, {}, 1, 300, 0), (1, {}, 1, 10_000, 0))
    got = total(made_up.game(*way))
    assert np.isclose(got["today"], 1.3) and all(np.isclose(got[k], 1.0 + 0.4 + 0.5) for k in terms.NAMES[1:]), got
    got = total(made_up.game(*way, (150, {"boss": 1}, 0, 300, 0)))
    assert np.isclose(got["today"], 1.3 + 10) and np.isclose(got["log"], 1.9 + 10), got
    assert np.isclose(got["log, tapered"], 1.9 + 10 * (1 - np.exp(-3.0))), got
    # A step in which the last ship goes pays nothing, and neither does a scene.
    got = total(made_up.game((5, {}, 1, 100, 0), (3, {"playing": 0}, 0, 100, 0), (1, {"lives": 0, "playing": 1}, 0, 100, 0)))
    assert all(np.isclose(v, 0.5) for v in got.values()), got
    # Equal scoring steps, different points.
    weak, strong = (total(made_up.game((20, {}, 1, 0, 0), (60, {"boss": 1}, 0, p, 0))) for p in (100, 200))
    assert np.isclose(weak["today"], strong["today"]) and all(strong[k] > weak[k] + 0.5 for k in terms.NAMES[1:]), (weak, strong)
    return "5 games, 4 terms each"
