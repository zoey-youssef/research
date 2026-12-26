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

    def __init__(self, n, gamma):
        self.gamma, self.parts = gamma, [[] for _ in range(n)]

    def add(self, rewards, values, dones, covered=None):
        """``rewards``, ``values`` [T, N] of a rollout, ``dones`` [T, N]: whether each step's observation starts a game, and ``covered`` [T, N]: whether it is of ground already covered.
        Returns {"truth": the sums (`NAMES`) over the games that this shows to have ended, "truth_covered": those of their steps on covered ground}; the difference is new ground's."""
        out = {"truth": np.zeros(5), "truth_covered": np.zeros(5)}
        covered = np.zeros(rewards.shape, dtype=bool) if covered is None else covered
        for n, parts in enumerate(self.parts):
            begin = 0
            for t in [*np.flatnonzero(dones[:, n] > 0).tolist(), None]:
                parts.append(tuple(x[begin:t, n].copy() for x in (rewards, values, covered)))
                if t is None:
                    break
                r, v, c = (np.concatenate(x) for x in zip(*parts))
                if len(r):
                    y = returns(r.astype(np.float64), self.gamma)
                    e = y - v.astype(np.float64)
                    for k, on in (("truth", slice(None)), ("truth_covered", c)):
                        out[k] += (len(y[on]), y[on].sum(), (y[on] ** 2).sum(), e[on].sum(), (e[on] ** 2).sum())
                parts.clear()
                begin = t
        return {k: v.tolist() for k, v in out.items()}


def score(rows):
    """{"n", "explained" (1 less the errors' variance over the returns'), "bias" (the mean error), "spread" (the returns')} of ``rows``: [the sums of `NAMES`]. None without two steps or any spread."""
    n, y, yy, e, ee = np.sum(rows, 0) if len(rows) else np.zeros(5)
    if n < 2 or yy / n - (y / n) ** 2 <= 1e-12:
        return None
    var = yy / n - (y / n) ** 2
    return {"n": int(n), "explained": float(1 - (ee / n - (e / n) ** 2) / var), "bias": float(e / n), "spread": float(var**0.5)}
