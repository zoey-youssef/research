"""Question C's prediction: does holding more of a resource say anything about the progress still
to come, beyond the place in the stage and the other resources?"""

from __future__ import annotations

import dataclasses

import numpy as np

from . import rank, steps

RIDGE = 1.0


@dataclasses.dataclass
class Rows:
    """One row per ``row_every`` frames of a credit's clock. ``place``: (stage, bin)."""

    credit: np.ndarray
    place: list
    held: np.ndarray
    to_come: np.ndarray


def rows_of(items, game):
    """``items``: [(table, credit)]. The stage's position must be known, so a recording that
    starts in the middle of a stage gives no rows before the next one."""
    names = [r for r, _ in game.resources]
    credit_of, place, held, to_come = [], [], [], []
    for i, (table, credit) in enumerate(items):
        clocks = steps.clock(table)
        position = steps.stage_position(table, clocks, game.ships)
        seen = set()
        for t in range(credit.first, credit.last):
            if position[t] < 0 or not table["playing"][t]:
                continue
            key = (int(table["stage"][t]), int(position[t] // game.row_every))
            if key in seen:
                continue
            seen.add(key)
            credit_of.append(i)
            place.append(key)
            held.append([int(table[n][t]) for n in names])
            to_come.append(int(clocks[credit.last] - clocks[t]))
    return Rows(np.array(credit_of, dtype=np.int64), place, np.array(held, dtype=float).reshape(-1, len(names)), np.array(to_come, dtype=float))


def design(places, held, known):
    """One column per known place, then the resources as they are."""
    at = {p: i for i, p in enumerate(known)}
    x = np.zeros((len(places), len(known) + held.shape[1]))
    for i, p in enumerate(places):
        if p in at:
            x[i, at[p]] = 1.0
    x[:, len(known) :] = held
    return x


def fit(x, y):
    """Ridge with an unpenalised intercept."""
    mx, my = x.mean(0), y.mean()
    z = x - mx
    w = np.linalg.solve(z.T @ z + RIDGE * np.eye(x.shape[1]), z.T @ (y - my))
    return lambda new: my + (new - mx) @ w


def misses(rows, train, test, drop):
    """Each test row's prediction less its true value, without the resource columns ``drop``."""
    keep = [i for i in range(rows.held.shape[1]) if i not in drop]
    known = sorted({rows.place[i] for i in train})
    x = lambda at: design([rows.place[i] for i in at], rows.held[at][:, keep], known)  # noqa: E731
    return fit(x(train), rows.to_come[train])(x(test)) - rows.to_come[test]


def predictable(rows, splits):
    """The splits without the test rows at a place that no fitted credit reached: the model has no
    position for them, so they'd measure only how far the average is from there."""
    out = []
    for train, test in splits:
        known = {rows.place[i] for i in train}
        test = np.array([i for i in test if rows.place[i] in known], dtype=np.int64)
        if len(test):
            out.append((train, test))
    return out


def folds(rows):
    """Leave one credit out."""
    for c in np.unique(rows.credit):
        yield np.flatnonzero(rows.credit != c), np.flatnonzero(rows.credit == c)


def unknown(rows, splits):
    """The test rows that `predictable` leaves out, in splits of their own."""
    out = []
    for train, test in splits:
        known = {rows.place[i] for i in train}
        test = np.array([i for i in test if rows.place[i] not in known], dtype=np.int64)
        if len(test):
            out.append((train, test))
    return out


def errors(rows, splits, rng, n=rank.DRAWS):
    """How far the whole model's predictions are off, in frames, over the splits' test rows:
    {"rows", "credits", "typical" (root mean square), "mean" (prediction less truth)}, the last two as {"value", "ci", "n"} with intervals over
    credits; or None without rows."""
    splits = list(splits)
    if not splits:
        return None
    e = np.concatenate([misses(rows, tr, te, ()) for tr, te in splits])
    ids, credit = np.unique(rows.credit[np.concatenate([te for _, te in splits])], return_inverse=True)
    total = lambda v: np.bincount(credit, weights=v, minlength=len(ids))  # noqa: E731
    w = np.concatenate([np.ones((1, len(ids))), rank.draws(np.zeros(len(ids)), rng, n)])
    count = w @ total(np.ones(len(e)))
    mean, typical = (w @ total(e)) / count, np.sqrt((w @ total(e * e)) / count)
    said = lambda v: {"value": float(v[0]), "ci": rank.interval(v[1:]), "n": len(ids)}  # noqa: E731
    return {"rows": len(e), "credits": len(ids), "typical": said(typical), "mean": said(mean)}


def added(rows, splits, game, rng, n=rank.DRAWS, *, known_only=False):
    """{resource: {"value", "ci", "n"}}: the share of the held-out variance explained by adding
    the resource to the place and the other resources. Intervals draw the test credits again; the
    fits stay. ``splits``: [(train rows, test rows)], no credit in both. The model takes a place
    that no fitted credit reached for an average one; ``known_only`` leaves those rows out
    (`predictable`), and gives None when no other is left. "rows": how many rows were tested and
    how many were left out."""
    every = list(splits)
    splits = predictable(rows, every) if known_only else every
    if not splits:
        return None
    for train, test in every:
        if set(rows.credit[train]) & set(rows.credit[test]):
            raise ValueError("a credit is in both the fit and the test")
    names = [r for r, _ in game.resources]
    tested = np.concatenate([test for _, test in splits])
    full = np.concatenate([misses(rows, tr, te, ()) ** 2 for tr, te in splits])
    ids, credit = np.unique(rows.credit[tested], return_inverse=True)
    y = rows.to_come[tested]
    total = lambda v: np.bincount(credit, weights=v, minlength=len(ids))  # noqa: E731
    ones, sy, syy = total(np.ones(len(y))), total(y), total(y * y)
    w = np.concatenate([np.ones((1, len(ids))), rank.draws(np.zeros(len(ids)), rng, n)])
    spread = w @ syy - (w @ sy) ** 2 / (w @ ones)
    out = {}
    for i, name in enumerate(names):
        less = np.concatenate([misses(rows, tr, te, (i,)) ** 2 for tr, te in splits])
        v = (w @ total(less - full)) / spread
        out[name] = {"value": float(v[0]), "ci": rank.interval(v[1:]), "n": len(ids)}
    whole = 1 - (w @ total(full)) / spread
    out["rows"] = {"tested": len(tested), "left_out": sum(len(te) for _, te in every) - len(tested)}
    out["everything"] = {"value": float(whole[0]), "ci": rank.interval(whole[1:]), "n": len(ids)}
    return out


def effect(high, low, start, rng, n=rank.DRAWS):
    """The mean difference of paired games, {"value", "ci", "n"}; intervals draw the starts."""
    d = np.asarray(high, dtype=float) - np.asarray(low, dtype=float)
    ids, at = np.unique(np.asarray(start), return_inverse=True)
    sums, counts = np.bincount(at, weights=d), np.bincount(at).astype(float)
    w = rank.draws(np.zeros(len(ids)), rng, n)
    return {"value": float(d.mean()), "ci": rank.interval((w @ sums) / (w @ counts)), "n": len(d)}
