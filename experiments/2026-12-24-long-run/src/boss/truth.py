"""How well the critic knew what was coming: the values it gave while a game was played, against the discounted rewards that really came until the game's
end. A step's value was given before anything was learned from that step, so this is always on data the critic hasn't seen; the update's own
``explained_variance`` grades it against targets that are made mostly of its own later values. Numpy only."""

from __future__ import annotations

import numpy as np

NAMES = ("n", "y", "yy", "e", "ee")
"""Of the steps of finished games: how many; the sums of the real returns and of their squares; the same of the errors (return less value)."""


def returns(rewards, gamma):
    out, after = np.empty(len(rewards)), 0.0
    for t in range(len(rewards) - 1, -1, -1):
        after = rewards[t] + gamma * after
        out[t] = after
    return out


class Truth:
    """Fed every rollout; keeps the unfinished game of each environment. A resumed run begins new games, so what is lost with them is the same."""

    def __init__(self, n, gamma, late):
        self.gamma, self.late, self.parts = gamma, [bool(x) for x in late], [[] for _ in range(n)]

    def add(self, rewards, values, dones):
        """``rewards``, ``values`` [T, N] of a rollout, and ``dones`` [T, N]: whether each step's observation starts a game.
        Returns {"full" and "late": the sums (`NAMES`) over the games that this shows to have ended}."""
        out = {"full": np.zeros(5), "late": np.zeros(5)}
        for n, parts in enumerate(self.parts):
            begin = 0
            for t in np.flatnonzero(dones[:, n] > 0).tolist():
                parts.append((rewards[begin:t, n].copy(), values[begin:t, n].copy()))
                r, v = (np.concatenate(x).astype(np.float64) for x in zip(*parts))
                if len(r):
                    y = returns(r, self.gamma)
                    e = y - v
                    out["late" if self.late[n] else "full"] += (len(y), y.sum(), (y**2).sum(), e.sum(), (e**2).sum())
                parts.clear()
                begin = t
            parts.append((rewards[begin:, n].copy(), values[begin:, n].copy()))
        return {k: v.tolist() for k, v in out.items()}


def chance(rows, kinds=("full", "late"), draws=1000):
    """[low, high]: between these the explained share of `score` lies in 95% of the draws, with replacement, of as many of the ``rows`` in which games ended. None with fewer than 8 of them."""
    parts = np.array([np.sum([r[k] for k in kinds], 0) for r in rows]).reshape(-1, 5)
    parts = parts[parts[:, 0] > 0]
    if len(parts) < 8:
        return None
    rng = np.random.default_rng(0)
    n, y, yy, e, ee = np.array([parts[rng.integers(len(parts), size=len(parts))].sum(0) for _ in range(draws)]).T
    var = yy / n - (y / n) ** 2
    if (var <= 1e-12).any():
        return None
    return [float(x) for x in np.percentile(1 - (ee / n - (e / n) ** 2) / var, [2.5, 97.5])]


def score(rows, kinds=("full", "late")):
    """{"n", "explained" (1 less the errors' variance over the returns'), "bias" (the mean error), "spread" (the returns')} of the sums in ``rows``: [`Truth.add`'s]. None without two steps or any spread."""
    n, y, yy, e, ee = np.sum([r[k] for r in rows for k in kinds], 0) if len(rows) else np.zeros(5)
    if n < 2 or yy / n - (y / n) ** 2 <= 1e-12:
        return None
    var = yy / n - (y / n) ** 2
    return {"n": int(n), "explained": float(1 - (ee / n - (e / n) ** 2) / var), "bias": float(e / n), "spread": float(var**0.5)}
