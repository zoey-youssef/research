"""Whether an agent parks (plan.md, "Two more lines beside the reading"): the share of its decisions without a direction, and how far its ship's places spread, from the traces of its normal test games."""

from __future__ import annotations

import os

import numpy as np

from powerups.layout import COLUMNS

LEAST = 15
"""A life shorter than so many rows, a second, says nothing about its places."""
WRAPS = 256
"""The traces of 2026-12-26-gunhed-color hold the low byte of a place only. A ship moves by a few points a row, so a jump by more than half of it is a wrap; in later traces there are none, and nothing changes."""


def places(rows):
    """The spread of a game's ship: the root of the summed variances of its two coordinates within each life, the mean over the lives by their time; None without one that is long enough. ``rows``: a trace's steps."""
    plays = np.diff(np.concatenate([[0], rows[:, COLUMNS.index("plays")] > 0, [0]]).astype(int))
    out = []
    for a, b in zip(np.flatnonzero(plays == 1), np.flatnonzero(plays == -1)):
        if b - a >= LEAST:
            out.append((b - a, sum(np.unwrap(rows[a:b, COLUMNS.index(k)], period=WRAPS).var() for k in ("x", "y")) ** 0.5))
    return sum(n * s for n, s in out) / sum(n for n, _ in out) if out else None


BIN, SIDE = 8, 64
"""Points. The ship's part of the picture is about 235 by 200 of them."""


def cells(rows):
    """The rows in which a ship plays, counted by its place in bins of `BIN` points. Places are taken by their low byte, so old traces and new ones count alike: in Gunhed no two places of a ship share one (x is 44 to 279, y is 88 to 287)."""
    plays = rows[:, COLUMNS.index("plays")] > 0
    x, y = (rows[plays, COLUMNS.index(k)].astype(int) % WRAPS // BIN for k in ("x", "y"))
    out = np.zeros((WRAPS // BIN,) * 2, int)
    np.add.at(out, (x, y), 1)
    return out


def most_used(counts):
    """The share of the counts of `cells` in the square of `SIDE` points, wherever it lies, that holds most of them. One without a count is 1."""
    n = SIDE // BIN
    sums = sum(np.roll(np.roll(counts, -i, 0), -j, 1) for i in range(n) for j in range(n))
    return float(sums.max() / counts.sum()) if counts.sum() else 1.0


def summary(folder, directions):
    """{"still": the share of all decisions without a direction, "places": the games' mean spread, "most_used": the share of all play in the most used square of `SIDE` points (`most_used`): a ship that sits in a corner moves enough for the other two} of a folder of traces. ``directions``: `env.directions`."""
    still, spreads, used, none = [], [], np.zeros((WRAPS // BIN,) * 2, int), np.array(directions) == 0
    for f in sorted(os.listdir(folder)):
        if f.endswith(".npz"):
            with np.load(os.path.join(folder, f)) as z:
                still.append(none[z["decisions"]])
                spreads.append(places(z["steps"]))
                used = used + cells(z["steps"])
    spreads = [s for s in spreads if s is not None]
    return {"still": float(np.concatenate(still).mean()), "places": float(sum(spreads) / len(spreads)) if spreads else 0.0, "most_used": most_used(used)}
