"""The read-outs: ridge regressions over the products of frames, as in 2026-12-24-long-run's `boss.probes`, with games left out in turn, weights and whole-game draws. Numpy only, but for `layers`."""

from __future__ import annotations

import numpy as np

LAYERS = ("picture", "stage 1", "stage 2", "stage 3", "256 units")
"""The network's convolution stages have the long run's names; in tables they are "conv 1" to "conv 3", since the game has stages too."""
STRICT = (1e-4, 1e-3, 1e-2, 1e-1, 1.0, 10.0)
FOLDS = 3
DRAWS = 1000


def layer(policy, stacks, name, batch=64):
    """[frames, numbers] float16 (the picture: uint8) of one layer."""
    import torch

    if name == LAYERS[0]:
        return stacks.reshape(len(stacks), -1)
    parts, k, out = list(policy.encoder.trunk.children())[:3], LAYERS.index(name), None
    with torch.inference_mode():
        for i in range(0, len(stacks), batch):
            x = torch.from_numpy(stacks[i : i + batch]).float() / 255.0
            for stage in parts[: min(k, 3)]:
                x = stage(x)
            x = torch.relu(x).flatten(1)
            if k == 4:
                x = policy.encoder.head(x)
            if out is None:
                out = np.empty((len(stacks), x.shape[1]), np.float16)
            out[i : i + batch] = x.numpy()
    return out


def products(x, block=512):
    """The products of all pairs of frames [n, n] float32."""
    wide = lambda a: a.astype(np.float32) / (255 if x.dtype == np.uint8 else 1)  # noqa: E731
    out = np.empty((len(x), len(x)), np.float32)
    for i in range(0, len(x), block):
        a = wide(x[i : i + block])
        for j in range(0, i + 1, block):
            p = a @ (a if j == i else wide(x[j : j + block])).T
            out[i : i + block, j : j + block], out[j : j + block, i : i + block] = p, p.T
    return out


def predicted(K, y, fit, ask, stricts):
    """What ridge read-outs with an intercept, fitted on the frames ``fit``, say of ``ask``: [strictnesses, ask]."""
    A, B = K[np.ix_(fit, fit)].astype(np.float64), K[np.ix_(ask, fit)].astype(np.float64)
    mean, whole, my = A.mean(0), A.mean(), y[fit].mean()
    A, B = A - mean - mean[:, None] + whole, B - mean - B.mean(1, keepdims=True) + whole
    scale = max(np.trace(A) / len(A), 1e-12)
    return np.array([my + B @ np.linalg.solve(A + s * scale * np.eye(len(A)), y[fit] - my) for s in stricts])


def score(yes, said, weight=None):
    """How often a frame with a yes gets the higher number of a pair; ties count half. ``weight`` [..., frames]: how often each frame counts. nan without both kinds."""
    order = np.argsort(said, kind="stable")
    w = np.ones(len(said)) if weight is None else np.asarray(weight, float)
    w, yes, said = w[..., order], np.asarray(yes, float)[order], said[order]
    first = np.flatnonzero(np.r_[True, said[1:] != said[:-1]])
    a, b = np.add.reduceat(w * yes, first, -1), np.add.reduceat(w * (1 - yes), first, -1)
    with np.errstate(invalid="ignore", divide="ignore"):
        return (a * (np.cumsum(b, -1) - b / 2)).sum(-1) / (a.sum(-1) * b.sum(-1))


def pair_score(near, far, weight=None):
    """How often the picture with the bullet near gets the higher number of its own pair; ties count half."""
    won = (near > far) + 0.5 * (near == far)
    w = np.ones(len(won)) if weight is None else np.asarray(weight, float)
    with np.errstate(invalid="ignore", divide="ignore"):
        return (w * won).sum(-1) / w.sum(-1)


def fold(games):
    return np.asarray(games) % FOLDS


def inside(games):
    """Within fitting games: whether a game is one to choose the strictness on."""
    return np.asarray(games) // FOLDS % FOLDS == 0


def fitted(K, y, games, fit, ask, judge):
    """The numbers for ``ask``, by a read-out fitted on ``fit`` with the strictness that is best inside it. ``judge(y, said, frames)``: the score to choose by."""
    a, b = fit[~inside(games[fit])], fit[inside(games[fit])]
    tried = [judge(y[b], s, b) for s in predicted(K, y, a, b, STRICT)]
    strict = STRICT[int(np.nanargmax(tried))]
    return predicted(K, y, fit, ask, (strict,))[0], strict


def even(frames, n):
    """``n`` of the frames, evenly spread."""
    return frames if len(frames) <= n else frames[np.linspace(0, len(frames) - 1, n).round().astype(int)]


def draws(games, seed=0, n=DRAWS):
    """How often each game counts in each draw of as many whole games, within each fold: {game: [n]}."""
    rng, out = np.random.default_rng(seed), {}
    for f in range(FOLDS):
        ids = np.unique(games[fold(games) == f])
        got = rng.multinomial(len(ids), np.full(len(ids), 1 / len(ids)), size=n)
        out.update({int(g): got[:, i] for i, g in enumerate(ids)})
    return out


def alike(x, there, most=10.0):
    """Weights for the rows where ``there`` is False that spread ``x`` [n, k] as it is where ``there`` is True: the odds of a logistic regression on x and its squares, at most ``most``
    times their mean. 1 elsewhere."""
    z = (x - x.mean(0)) / np.maximum(x.std(0), 1e-9)
    X = np.concatenate([np.ones((len(z), 1)), z, z**2], 1)
    w, y = np.zeros(X.shape[1]), there.astype(float)
    for _ in range(50):
        p = 1 / (1 + np.exp(-np.clip(X @ w, -30, 30)))
        w += np.linalg.solve((X * (p * (1 - p))[:, None]).T @ X + 1e-2 * np.eye(len(w)), X.T @ (y - p) - 1e-2 * w)
    odds = np.exp(np.clip(X @ w, -30, 30))
    odds = np.minimum(odds / odds[~there].mean(), most)
    return np.where(there, 1.0, odds / odds[~there].mean())


class Look:
    """Everything the read-outs are asked, over one set of frames in this order: the games' own frames, then the painted ones, near and far in turn.

    ``games``, ``stage``, ``y`` (1: a bullet is near), ``painted`` [n]; ``match`` [n]: the weights of `alike`
    between the stages; ``balance`` [n]: those between frames without and with a bullet near, within a stage (added after the first results)."""

    def __init__(self, games, stage, y, painted, match, balance):
        self.games, self.stage, self.y, self.painted, self.match, self.balance = (np.asarray(v) for v in (games, stage, y, painted, match, balance))
        if self.painted.any():
            pairs = np.flatnonzero(self.painted)
            if not ((self.y[pairs[::2]] == 1).all() and (self.y[pairs[1::2]] == 0).all() and (self.games[pairs[::2]] == self.games[pairs[1::2]]).all()):
                raise ValueError("the painted frames aren't in pairs, near first")
        self.often = draws(self.games)

    def frames(self, painted, stage, f, fit):
        return np.flatnonzero((self.painted == painted) & (self.stage == stage) & ((fold(self.games) != f) if fit else (fold(self.games) == f)))


    def fits(self, painted, f):
        """{stage: the frames to fit on}, as many in both."""
        got = {s: self.frames(painted, s, f, True) for s in (0, 1)}
        n = min(map(len, got.values()))
        if painted:  # whole pairs
            return {s: np.sort(np.concatenate([even(v[::2], n // 2), even(v[::2], n // 2) + 1])) for s, v in got.items()}
        return {s: even(v, n) for s, v in got.items()}

    def ask(self, K, rng=None):
        """{(kind, "1 to 2", weights): [1 + draws]} (weights: 0 none, 1 `match`, 2 `balance`, for "own" only), the score and that of every draw, the mean of the folds'. Kinds: "own" (the games' frames), "painted", and "own on painted" (fitted on the
        games' frames, asked about the painted pairs). ``rng``: shuffles the labels first, within each stage and kind."""
        y = self.y.astype(float).copy()
        if rng is not None:
            for s in (0, 1):
                own = np.flatnonzero(~self.painted & (self.stage == s))
                y[own] = rng.permutation(y[own])
                near = np.flatnonzero(self.painted & (self.stage == s))[::2]
                swap = near[rng.random(len(near)) < 0.5]
                y[swap], y[swap + 1] = 0, 1
        parts, used = {}, {}
        for f in range(FOLDS):
            for painted in (False, True):
                for a, fit in self.fits(painted, f).items():
                    asked = {(p, b): self.frames(p, b, f, False) for p in ({painted, True}) for b in (0, 1)}
                    said, used[painted, a, f] = fitted(K, y, self.games, fit, np.concatenate(list(asked.values())), self.judge(painted, y))
                    at = 0
                    for (p, b), frames in asked.items():
                        s, at = said[at : at + len(frames)], at + len(frames)
                        kind = "painted" if painted else "own on painted" if p else "own"
                        for weights in (0, 1) if p else (0, 1, 2):
                            w = np.stack([self.often[int(g)] for g in self.games[frames]], 1) if len(frames) else np.zeros((DRAWS, 0))
                            w = np.concatenate([np.ones((1, len(frames))), w]) * (1, self.match[frames], self.balance[frames])[weights]
                            if p:
                                right = np.where(y[frames[::2]] == 1, 1, -1)
                                got = pair_score(right * s[::2], right * s[1::2], w[:, ::2])
                            else:
                                got = score(y[frames], s, w)
                            parts.setdefault((kind, "%d to %d" % (a + 1, b + 1), weights), []).append(got)
        return {k: np.nanmean(v, 0) for k, v in parts.items()}, used

    def judge(self, painted, y):
        if not painted:
            return lambda y_, said, frames: score(y_, said)

        def judge(y_, said, frames):
            right = np.where(y_[::2] == 1, 1, -1)
            return pair_score(right * said[::2], right * said[1::2])

        return judge


def bounds(x):
    """The 95% range of the draws in x [1 + draws]."""
    return tuple(float(v) for v in np.nanpercentile(x[1:], [2.5, 97.5]))


# The marks of plan.md, "Success criteria".
DROP = 0.05
CARRIED, OTHER, POORLY, UNCLEAR = "carried as it is", "carried in another form", "carried poorly", "no clear answer"


def reading(got, untrained):
    """The plan's reading of an agent's {"1 to 1", "1 to 2", "2 to 2": [1 + draws]}, against the untrained network's on the same draws."""
    base = got["1 to 1"]
    for way, name in (("1 to 2", CARRIED), ("2 to 2", OTHER)):
        drop, gain = base - got[way], got[way] - untrained[way]
        low, high = bounds(drop)
        if low <= 0 and high >= 0.10:
            return UNCLEAR
        if drop[0] <= DROP and bounds(gain)[0] > 0:
            return name
    return POORLY if base[0] - got["2 to 2"][0] > DROP else UNCLEAR
