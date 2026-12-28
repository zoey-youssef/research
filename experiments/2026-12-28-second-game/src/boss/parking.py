"""Whether an agent parks (plan.md, "Pair A needs three things more"): the share of its decisions without a direction, and how far its ship's places spread, from the traces of its normal test games."""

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


def summary(folder, directions):
    """{"still": the share of all decisions without a direction, "places": the games' mean spread} of a folder of traces. ``directions``: `env.directions`."""
    still, spreads, none = [], [], np.array(directions) == 0
    for f in sorted(os.listdir(folder)):
        if f.endswith(".npz"):
            with np.load(os.path.join(folder, f)) as z:
                still.append(none[z["decisions"]])
                spreads.append(places(z["steps"]))
    spreads = [s for s in spreads if s is not None]
    return {"still": float(np.concatenate(still).mean()), "places": float(sum(spreads) / len(spreads)) if spreads else 0.0}
