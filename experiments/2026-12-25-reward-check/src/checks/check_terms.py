"""Every term of both rewards on made-up games, worked out by hand."""

import numpy as np

import pays
from checks import made_up

KIND = "hand-worked"
WHAT = "a made-up game pays each term what plan.md's table says, for a kill and for an outlasted boss; `simple` and `now` agree without an outlasted boss, and differ with one by just what `now` leaves out"


def run(smoke):
    # 75 rows of 4 frames scroll: 3.0. Before the boss's stop 10 steps score, in it 100 are paid of 150, after it 5.
    want = {"scroll": 3.0, "stage": 10.0, "scored-steps": 0.1 * 115, "lost": -2.0, "over": -5.0}
    left_out = {"scroll": 1.0, "stage": 10.0, "scored-steps": 0.5}
    for kill in (True, False):
        table, words, credit = made_up.fight(kill)
        simple, now = (pays.counts(table, words, credit, r) for r in ("simple", "now"))
        for k, v in want.items():
            assert np.isclose(simple[k].sum(), v), (kill, k, simple[k].sum(), v)
            assert np.isclose(now[k].sum(), v - (0 if kill else left_out.get(k, 0))), (kill, k, now[k].sum())
        if kill:
            assert all(np.array_equal(simple[k], now[k]) for k in want)
    table, words, credit = made_up.game((40, {}, 1, 100, 0), (1, {"lives": 0}, 0, 0, 0))
    simple, now = (pays.counts(table, words, credit, r) for r in ("simple", "now"))
    assert all(np.array_equal(simple[k], now[k]) for k in want) and np.isclose(pays.total(simple), 1.6 + 4.0 - 6.0)
    assert np.isclose(pays.discounted([0, 0, 1.0]), 0.999**2)
    return "3 games, 5 terms each"
