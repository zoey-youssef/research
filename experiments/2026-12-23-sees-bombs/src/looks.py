"""The numbers of plan.md: effects with intervals over groups, the outcome per agent, the linear read-outs and the shares of
the gradient. Numpy only."""

from __future__ import annotations

import numpy as np

FACTOR = 1.25
SMALLEST = float(np.log(FACTOR))
SMALLEST_VALUE = 0.1
RESAMPLES = 10_000
STILL_THERE, GONE = 0.50, 0.35


class Groups:
    """Resamples of whole groups, the same ones for every number."""

    def __init__(self, group, seed=0, n=RESAMPLES):
        self.names, self.of = np.unique(group, return_inverse=True)
        g = len(self.names)
        self.times = np.random.default_rng(seed).multinomial(g, np.full(g, 1 / g), size=n).astype(float)

    def sums(self, x):
        return np.bincount(self.of, weights=np.asarray(x, float), minlength=len(self.names))

    def ratio(self, top, bottom, level=0.95):
        """(sum of top / sum of bottom, low, high)."""
        a, b = self.sums(top), self.sums(bottom)
        with np.errstate(invalid="ignore", divide="ignore"):
            r = (self.times @ a) / (self.times @ b)
        r = r[np.isfinite(r)]
        tail = (1 - level) / 2
        return (float(a.sum() / b.sum()), *(float(q) for q in np.quantile(r, (tail, 1 - tail))))

    def mean(self, x, where=None, level=0.95):
        w = np.ones(len(x)) if where is None else np.asarray(where, float)
        return self.ratio(np.asarray(x, float) * w, w, level)


def inside(ci, low, high):
    return low < ci[1] and ci[2] < high


def outside(ci, low, high):
    return ci[2] < low or ci[1] > high


def effect(g, p, z, p3, z3, where=None, level=0.95):
    """The bomb action's chance ``p`` and log-odds ``z`` after a change, against ``p3`` and ``z3`` without it."""
    w = np.ones(len(p)) if where is None else np.asarray(where, float)
    return {"ratio": g.ratio(p * w, p3 * w, level), "size": g.mean(np.abs(z - z3), w, level)}


def small(e):
    return inside(e["ratio"], 1 / FACTOR, FACTOR) and e["size"][2] < SMALLEST


def large(e):
    return outside(e["ratio"], 1 / FACTOR, FACTOR) or e["size"][1] > SMALLEST


def outcome(effects, control):
    """``effects``: [`effect` at 0, 1 and 2 bombs against 3]; ``control``: of moving the ship."""
    if not control["size"][1] > SMALLEST:
        return "can't tell"
    return without_gate(effects)


def without_gate(effects):
    """`outcome` had the positive control passed."""
    return "link" if any(map(large, effects)) else "no link" if all(map(small, effects)) else "unclear"


def direction(at_none):
    r = at_none["ratio"]
    return "more sparing with fewer bombs" if r[2] < 1 else "less sparing with fewer bombs" if r[1] > 1 else "mixed"


def value_effect(g, v, v3, sd, where=None, level=0.95):
    return {"shift": g.mean((v - v3) / sd, where, level), "size": g.mean(np.abs(v - v3) / sd, where, level)}


def value_outcome(effects, control):
    if not control["size"][1] > SMALLEST_VALUE:
        return "can't tell"
    if any(e["size"][1] > SMALLEST_VALUE for e in effects):
        return "link"
    return "no link" if all(e["size"][2] < SMALLEST_VALUE for e in effects) else "unclear"


# The read-outs.

PENALTIES = 10.0 ** np.arange(-7, 3)


def folds(group, n, seed=0):
    names = np.unique(group)
    order = np.random.default_rng(seed).permutation(len(names))
    fold = dict(zip(names[order], np.arange(len(names)) % n))
    return np.array([fold[x] for x in group])


def _fit(K, Y, fit, penalties):
    """[scores of every row, per penalty], of a ridge fitted on ``fit``, from the inner products alone."""
    m = K[:, fit].mean(1, keepdims=True)
    A = K[np.ix_(fit, fit)]
    a = A.mean(0, keepdims=True)
    cross = K[:, fit] - m - a + A.mean()
    inner = A - a - a.T + A.mean()
    mean = Y[fit].mean(0)
    w, U = np.linalg.eigh(inner)
    w = np.maximum(w, 0)
    B, C = U.T @ (Y[fit] - mean), cross @ U
    scale = w.mean() or 1.0
    return [C @ (B / (w + p * scale)[:, None]) + mean for p in penalties]


def read_out(K, label, group, n_folds=5):
    """Whether each row's label is read right, by a ridge fitted on other groups. ``K``: the rows' inner products."""
    classes = np.unique(label)
    Y = (label[:, None] == classes).astype(float)
    fold, right = folds(group, n_folds), np.zeros(len(label), bool)
    for f in range(n_folds):
        fit, test = np.flatnonzero(fold != f), np.flatnonzero(fold == f)
        inner = folds(group[fit], 4, seed=1)
        a, b = fit[inner != 0], fit[inner == 0]
        tried = [(classes[s[b].argmax(1)] == label[b]).mean() for s in _fit(K, Y, a, PENALTIES)]
        best = PENALTIES[int(np.flatnonzero(np.array(tried) == max(tried))[-1])]  # the strongest penalty among equals
        right[test] = classes[_fit(K, Y, fit, [best])[0][test].argmax(1)] == label[test]
    return right


def there(ci):
    return "still there" if ci[1] > STILL_THERE else "lost" if ci[2] < GONE else "partly"


def reading(picture, features, found):
    """plan.md, "Where it is lost"."""
    if picture == "lost":
        return "the input picture"
    if picture == "still there" and features == "lost" and found == "no link":
        return "the encoder"
    if picture == "still there" and features == "still there" and found in ("no link", "link"):
        return "training or reward" if found == "no link" else "it sees and uses them"
    return "unclear"


# The gradient.


def box_shares(maps, box):
    """``maps`` [n, H, W], not negative. The share in ``box``, per map, and in every box of its size that doesn't touch it, [n, boxes]."""
    n, h, w = maps.shape
    bh, bw = box[0].stop - box[0].start, box[1].stop - box[1].start
    total = np.zeros((n, h + 1, w + 1))
    total[:, 1:, 1:] = maps.astype(float).cumsum(1).cumsum(2)
    s = total[:, bh:, bw:] - total[:, :-bh, bw:] - total[:, bh:, :-bw] + total[:, :-bh, :-bw]
    s /= np.maximum(total[:, -1, -1], 1e-30)[:, None, None]
    r, c = np.mgrid[: s.shape[1], : s.shape[2]]
    apart = (abs(r - box[0].start) >= bh) | (abs(c - box[1].start) >= bw)
    return s[:, box[0].start, box[1].start], s[:, apart]
