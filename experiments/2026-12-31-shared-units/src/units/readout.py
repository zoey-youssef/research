"""Measure 2, reading across (plan.md): the label, a straight-line read-out fitted to its end, the area under the curve with games drawn anew, and the carried share."""

from __future__ import annotations

import numpy as np
import torch

from . import plan


def labels(lives, ahead=plan.AHEAD):
    """bool per decision: whether a ship is lost within the next ``ahead`` decisions. ``lives``: the ship count at every decision of one game."""
    lives = np.asarray(lives)
    lost = np.flatnonzero(lives[1:] < lives[:-1]) + 1  # the decisions at which it has fallen
    out = np.zeros(len(lives), bool)
    for k in lost:
        out[max(0, k - ahead) : k] = True
    return out


def losses(lives):
    lives = np.asarray(lives)
    return int((lives[1:] < lives[:-1]).sum())


def standard(x, like):
    """``x`` with every unit at mean 0 and spread 1 by the rows ``like``. A unit that never changes there stays at 0."""
    mean, spread = like.mean(0), like.std(0)
    return (x - mean) / np.where(spread > 0, spread, 1.0)


def fit(x, y, steps, penalty=plan.PENALTY):
    """The read-out's (weights [U], shift): a logistic one on ``x`` [n, U], both labels weighted alike, with ``penalty`` on its squared weights, by L-BFGS to its end (at most ``steps`` rounds). Depends on nothing
    but its arguments."""
    x, y = torch.from_numpy(np.asarray(x, np.float64)), torch.from_numpy(np.asarray(y, np.float64))
    if not 0 < float(y.sum()) < len(y):
        raise ValueError("the labels to fit on are all alike")
    each = torch.where(y > 0, 0.5 / y.sum(), 0.5 / (len(y) - y.sum()))
    w, b = torch.zeros(x.shape[1], dtype=torch.float64, requires_grad=True), torch.zeros(1, dtype=torch.float64, requires_grad=True)
    opt = torch.optim.LBFGS([w, b], max_iter=steps, tolerance_grad=1e-9, tolerance_change=1e-12, history_size=20, line_search_fn="strong_wolfe")

    def loss():
        opt.zero_grad()
        out = (each * torch.nn.functional.binary_cross_entropy_with_logits(x @ w + b, y, reduction="none")).sum() + penalty * (w * w).sum()
        out.backward()
        return out

    opt.step(loss)
    return w.detach().numpy(), float(b.detach())


def area(scores, y, weights=None):
    """The area under the curve: how often a row with the label scores above one without, ties counting half. ``weights``: [n] or [draws, n], how often each row counts; then one area a draw."""
    scores, y = np.asarray(scores, np.float64), np.asarray(y, bool)
    order = np.argsort(scores, kind="stable")
    s, y = scores[order], y[order]
    w = np.ones((1, len(s))) if weights is None else np.atleast_2d(np.asarray(weights, np.float64))[:, order]
    first = np.concatenate([[True], s[1:] != s[:-1]])
    start = np.maximum.accumulate(np.where(first, np.arange(len(s)), 0))  # of each row's group of equal scores
    end = len(s) - 1 - np.maximum.accumulate(np.where(np.concatenate([s[:-1] != s[1:], [True]])[::-1], np.arange(len(s)), 0))[::-1]
    neg = np.concatenate([np.zeros((len(w), 1)), np.cumsum(w * ~y, 1)], 1)  # neg[:, i]: the weight without the label before row i
    below, same = neg[:, start], neg[:, end + 1] - neg[:, start]
    pos, n_neg = (w * y).sum(1), neg[:, -1]
    with np.errstate(invalid="ignore", divide="ignore"):
        out = (w * y * (below + 0.5 * same)).sum(1) / (pos * n_neg)
    return float(out[0]) if weights is None or np.ndim(weights) == 1 else out


def share(across, own):
    """The carried share: the gain over chance of the read-out from another game, over that of the game's own; the own gain counts as at least `plan.LEAST_GAIN`."""
    return (np.asarray(across) - 0.5) / np.maximum(np.asarray(own) - 0.5, plan.LEAST_GAIN)


def drawn(games, draws, seed=plan.SEED):
    """[draws, n]: how often each row counts when its game is drawn anew, with replacement, among the games of the rows. ``games``: [n], each row's game."""
    names, at = np.unique(games, return_inverse=True)
    picks = np.random.default_rng(seed).integers(len(names), size=(draws, len(names)))
    times = np.stack([np.bincount(p, minlength=len(names)) for p in picks])
    return times[:, at]


def mark(own, carried, floors, low):
    """A pair's reading (plan.md's table). ``own``: the area of the game's own read-out; ``carried``: the share; ``floors``: the floors' shares; ``low``: the lower end of the range of the share less the larger floor."""
    if own < plan.READABLE:
        return "can't be read"
    if carried > max(floors) and low > 0:
        return "reads across" if carried >= plan.ACROSS else "a little"
    return "no more than the floors"


def of_most(marks):
    """A network's reading from its pairs': what most of them read (4 of 6, both of 2), else "mixed"."""
    need = {6: 4, 2: 2}[len(marks)]
    for word in ("reads across", "a little", "no more than the floors", "can't be read"):
        if sum(m == word for m in marks) >= need:
            return word
    return "mixed"
