"""What stands in the table for a set of games: ships a minute, the first mini-boss, what a game earns, and how the ship moves (`boss.parking`)."""

from __future__ import annotations

import os

import numpy as np

from boss import parking, progress

from . import readings


def games_in(folder, seeds, snapshot_id=None):
    """{seed: totals} of the games kept whole in ``folder``; ``snapshot_id``: only this network's."""
    out = {}
    for s in seeds:
        path = os.path.join(folder, "%d.json" % s)
        if os.path.exists(path) and os.path.exists(path[:-4] + "npz"):
            got = progress.read_json(path)
            if snapshot_id is None or got["snapshot_id"] == snapshot_id:
                out[s] = got
    return out


def movement(folder, seeds, directions):
    """`boss.parking.summary` over the traces of ``seeds`` alone: {"still", "places", "most_used"}."""
    still, spreads, used, none = [], [], np.zeros((parking.WRAPS // parking.BIN,) * 2, int), np.array(directions) == 0
    for s in seeds:
        with np.load(os.path.join(folder, "%d.npz" % s)) as z:
            still.append(none[z["decisions"]])
            spreads.append(parking.places(z["steps"]))
            used = used + parking.cells(z["steps"])
    spreads = [s for s in spreads if s is not None]
    return {"still": float(np.concatenate(still).mean()), "places": float(sum(spreads) / len(spreads)) if spreads else 0.0, "most_used": parking.most_used(used)}


def row(folder, games, fps, directions):
    """A set's numbers. ``games``: `games_in`'s."""
    if not games:
        return None
    n = len(games)
    ships, frames = (sum(x) for x in zip(*(readings.counts(g) for g in games.values())))
    return {
        "games": n, "ships": ships, "frames": frames, "ships_per_min": readings.rate(ships, frames, fps), "reached_mini": sum(g["terms"]["minis_reached"] > 0 for g in games.values()),
        "return": sum(g["return"] for g in games.values()) / n, "truncated": sum(bool(g["truncated"]) for g in games.values()), "seconds": sum(g["seconds"] for g in games.values()) / n, **movement(folder, sorted(games), directions),
    }
