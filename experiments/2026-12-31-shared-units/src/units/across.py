"""Measure 2 on what step 2 stored: a read-out fitted in every game on its even starts, tested in every game on its odd ones, for a network and for the floors, with the test games drawn anew."""

from __future__ import annotations

import numpy as np

from . import data, plan, readout
from .instrument import name

PART = 200
"""Draws worked out at once: each takes a number a row."""


def scores(last, stored, steps):
    """{(a, b): the scores on b's test rows of the read-out fitted in a}. ``last``: {game: a layer's outputs on its rows}. Every unit is at mean 0 and spread 1 within its game, by its rows to fit on."""
    x = {g: readout.standard(np.asarray(last[g], np.float64), np.asarray(last[g], np.float64)[s.even]) for g, s in stored.items()}
    fitted = {g: readout.fit(x[g][s.even], s.labels[s.even], steps) for g, s in stored.items()}
    return {(a, b): x[b][~stored[b].even] @ fitted[a][0] + fitted[a][1] for a in stored for b in stored}


def areas(got, stored, draws):
    """{(a, b): (the area, the areas with b's test games drawn anew [draws])}; the same games are drawn for whatever is scored."""
    out = {}
    for (a, b), s in got.items():
        test = ~stored[b].even
        y, times = stored[b].labels[test], readout.drawn(stored[b].starts[test], draws)
        out[a, b] = (readout.area(s, y), np.concatenate([readout.area(s, y, times[i : i + PART]) for i in range(0, draws, PART)]))
    return out


def reading(own, floors, games):
    """Measure 2 for one network: {"pairs": {pair: {"own", "across", "share", "floors", "low", "high", "mark"}}, "reading"}; the marks' count is over the pairs among ``games``. ``own``, ``floors``: `areas` of the
    network and of each floor."""
    every, pairs = sorted({a for a, _ in own}), {}
    for a, b in data.pairs(every):
        share = lambda x: readout.share(x[a, b][0], x[b, b][0])  # noqa: E731, B023
        drawn = lambda x: readout.share(x[a, b][1], x[b, b][1])  # noqa: E731, B023
        less = drawn(own) - np.max([drawn(f) for f in floors], 0)
        low, high = np.nanquantile(less, [0.025, 0.975])
        floor = [float(share(f)) for f in floors]
        pairs[name(a, b)] = {
            "own": own[b, b][0], "across": own[a, b][0], "share": float(share(own)), "floors": floor, "low": float(low), "high": float(high),
            "mark": readout.mark(own[b, b][0], float(share(own)), floor, float(low)),
        }
    marks = [pairs[name(a, b)]["mark"] for a, b in data.pairs(list(games))]
    return {"pairs": pairs, "reading": readout.of_most(marks)}


def value(stored, network):
    """{game: how well the critic's number alone tells the label apart on the test rows, as an area; a low number before a loss counts as telling}."""
    return {g: readout.area(-s.of(network)["value"][~s.even].astype(np.float64), s.labels[~s.even]) for g, s in stored.items()}
