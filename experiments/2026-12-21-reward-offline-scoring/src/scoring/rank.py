"""How often a reward puts two games in the order progress does, with intervals over games."""

from __future__ import annotations

import numpy as np

DRAWS = 2000
LEVEL = 0.95


def pairs(progress, returns, tie, allowed):
    """(right, count): n x n arrays over ordered pairs. ``count`` is 1 where ``allowed`` and the
    progress differs by more than ``tie``; ``right`` is 1 where the return orders them alike,
    0.5 where the returns are equal (to rounding)."""
    p, r = np.asarray(progress, dtype=float), np.asarray(returns, dtype=float)
    dp, dr = p[:, None] - p[None], r[:, None] - r[None]
    count = np.asarray(allowed, dtype=bool) & (np.abs(dp) > tie)
    same = np.abs(dr) <= 1e-9 * np.maximum(1.0, np.maximum(np.abs(r)[:, None], np.abs(r)[None]))
    right = np.where(same, 0.5, (np.sign(dr) == np.sign(dp)).astype(float))
    return np.where(count, right, 0.0), count.astype(float)


def by_owner(matrix, owner, n):
    """Sums an item x item array into game x game: a game can give several items."""
    owner = np.asarray(owner, dtype=np.int64)
    out = np.zeros((n, n))
    np.add.at(out, (owner[:, None], owner[None]), matrix)
    return out


def draws(groups, rng, n=DRAWS):
    """[n, games] how often each game is drawn, resampled within each group of games."""
    groups = np.asarray(groups)
    out = np.zeros((n, len(groups)))
    for g in np.unique(groups):
        at = np.flatnonzero(groups == g)
        out[:, at] = rng.multinomial(len(at), np.full(len(at), 1 / len(at)), size=n)
    return out


def ratio_draws(top, bottom, weights):
    """The ratio of two game x game sums in every draw; NaN where a draw has no pair."""
    t = np.einsum("dj,dj->d", weights @ top, weights)
    b = np.einsum("dj,dj->d", weights @ bottom, weights)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(b > 0, t / np.where(b > 0, b, 1), np.nan)


def interval(values, level=LEVEL):
    v = np.asarray(values, dtype=float)
    v = v[np.isfinite(v)]
    if not len(v):
        return None
    low, high = np.quantile(v, [(1 - level) / 2, (1 + level) / 2])
    return float(low), float(high), level


def share(top, bottom, groups, rng, n=DRAWS):
    """{"value", "ci", "n" (pairs), "most" (the largest share of the pairs that one game is in)} of
    sum(top) / sum(bottom), or None without a pair."""
    total = bottom.sum()
    if not total > 0:
        return None
    values = ratio_draws(top, bottom, draws(groups, rng, n))
    return {"value": float(top.sum() / total), "ci": interval(values), "n": int(round(total / 2)), "most": float((bottom.sum(1) + bottom.sum(0) - np.diag(bottom)).max() / total)}


def agreement(progress, returns, *, tie, groups, rng, allowed=None, owner=None, n=DRAWS):
    """The share of pairs of items in the right order. ``owner``: each item's game (default: an
    item a game); ``groups``: each game's bootstrap group."""
    count = len(progress)
    if allowed is None:
        allowed = np.ones((count, count), dtype=bool)
    right, counted = pairs(progress, returns, tie, allowed)
    if owner is not None:
        right, counted = by_owner(right, owner, len(groups)), by_owner(counted, owner, len(groups))
    return share(right, counted, groups, rng, n)


def across(a, b):
    """Allowed pairs: one item of ``a`` and one of ``b`` (bool per item)."""
    a, b = np.asarray(a, dtype=bool), np.asarray(b, dtype=bool)
    m = a[:, None] & b[None]
    return m | m.T


def worst(progress, returns, tie, allowed, k=10):
    """The ``k`` pairs with the largest return gap in the wrong order: (ahead, behind, gap), where
    ``ahead`` got farther but was paid less."""
    p, r = np.asarray(progress, dtype=float), np.asarray(returns, dtype=float)
    right, count = pairs(p, r, tie, allowed)
    wrong = np.where((count > 0) & (right == 0) & (p[:, None] > p[None]), r[None] - r[:, None], -np.inf)
    order = np.argsort(-wrong, axis=None, kind="stable")[:k]
    return [(int(i), int(j), float(wrong[i, j])) for i, j in zip(*np.unravel_index(order, wrong.shape)) if np.isfinite(wrong[i, j])]


def chance_larger(credit_a, a, credit_b, b, n):
    """(top, bottom) as n x n arrays over credits: over pairs of a value of ``a`` and one of
    ``b``, how often a's is larger (a tie counts half). Their ratio is the AUC."""
    top, bottom = np.zeros((n, n)), np.zeros((n, n))
    credit_a, credit_b = np.asarray(credit_a), np.asarray(credit_b)
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    for j in np.unique(credit_b):
        vs = np.sort(b[credit_b == j])
        score = (np.searchsorted(vs, a, side="left") + np.searchsorted(vs, a, side="right")) / 2
        for i in np.unique(credit_a):
            mine = credit_a == i
            top[i, j], bottom[i, j] = score[mine].sum(), mine.sum() * len(vs)
    return top, bottom
