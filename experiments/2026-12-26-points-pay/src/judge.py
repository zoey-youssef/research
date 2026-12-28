"""plan.md's marks as functions, so that the checks can plant faults in front of them."""

from __future__ import annotations

import numpy as np

import pays
from scoring import game as G

DRAWS = 2000


def earned(stream, frames):
    return {"return": float(np.sum(stream)), "discounted": pays.discounted(stream), "seconds": float(frames) / G.GUNBIRD.fps}


def mean(games):
    out = {k: float(np.mean([g[k] for g in games])) for k in ("return", "discounted", "seconds")}
    return {**out, "n": len(games), "per_minute": 60 * sum(g["return"] for g in games) / sum(g["seconds"] for g in games)}


def farm_fails(tricks, clears):
    t, c = mean(tricks), mean(clears)
    return bool(t["return"] > c["return"] or t["discounted"] > c["discounted"])


def spread(x, rng, of=np.mean):
    """[value, low, high], drawing the entries (the rows of an array) again."""
    x = np.asarray(x, float)
    draws = [of(x[rng.integers(len(x), size=len(x))]) for _ in range(DRAWS)]
    return [float(of(x)), *(float(q) for q in np.percentile(draws, [2.5, 97.5]))]


def dying_passes(extra, rng):
    """``extra``: what the player that was free to die earned more, ship costs included, per pair in which it lost a ship."""
    s = spread(extra, rng) if len(extra) else None
    return {"n": len(extra), "extra": s, "share_paid": float(np.mean(np.asarray(extra) > 0)) if len(extra) else None, "pass": bool(s and s[2] < 0)}
