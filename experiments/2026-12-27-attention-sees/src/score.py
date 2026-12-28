"""Weighted average precision, and the ratio of two networks with its interval."""

import numpy as np


class Ranked:
    """One run's scores, sorted once, so that average precision can be taken under many weights."""

    def __init__(self, score, label):
        self.order = np.argsort(-score, kind="stable")
        s = score[self.order]
        self.label, self.last = label[self.order].astype(float), np.r_[s[1:] != s[:-1], True]
        """``last``: the last of each group of equal scores, where precision and recall are read."""

    def ap(self, weight):
        w = weight[self.order]
        hit, all_ = np.cumsum(w * self.label)[self.last], np.cumsum(w)[self.last]
        if hit[-1] <= 0:
            return np.nan
        return float((np.diff(np.r_[0.0, hit]) * hit / np.maximum(all_, 1e-300)).sum() / hit[-1])


def average_precision(score, label, weight):
    return Ranked(np.asarray(score), np.asarray(label)).ap(np.asarray(weight, float))


class Mean:
    """The mean of the average precisions within each set of games, so that telling the players apart earns nothing."""

    def __init__(self, score, label, sets):
        self.each = [(i, Ranked(score[i], label[i])) for i in (np.flatnonzero(sets == s) for s in np.unique(sets))]

    def ap(self, weight):
        x = [r.ap(weight[i]) for i, r in self.each]
        return float(np.nanmean(x)) if np.isfinite(x).any() else np.nan


def games_drawn(numbers, rng):
    """Per moment, how often its game number is drawn when as many numbers as there are are drawn again."""
    names, at = np.unique(numbers, return_inverse=True)
    return np.bincount(rng.integers(len(names), size=len(names)), minlength=len(names))[at]


def compare(runs, label, weight, numbers, sets, pairs, boots, seed):
    """runs: {network: [a run's scores]}. Returns ({network: (mean, low, high, spread between seeds)}, {(x, y): (ratio, low, high)}): 95% intervals over game numbers, the same ones for all networks, and
    seeds, drawn apart for each network. A network without runs gives nan, which neither gains nor falls short. Drawing n seeds again gives (n - 1) / n of their variance, so what a draw of seeds moves is stretched by sqrt(n / (n - 1))."""
    missing, runs = [k for k, v in runs.items() if not v], {k: v for k, v in runs.items() if v}
    ranked = {k: [Mean(np.asarray(s), label, sets) for s in v] for k, v in runs.items()}
    point = {k: np.array([r.ap(weight) for r in v]) for k, v in ranked.items()}
    rng, drawn = np.random.default_rng(seed), {k: [] for k in runs}
    for _ in range(boots):
        w = weight * games_drawn(numbers, rng)
        for k, v in ranked.items():
            each, n = np.array([r.ap(w) for r in v]), len(v)
            drawn[k].append(each.mean() + (each[rng.integers(n, size=n)].mean() - each.mean()) * (np.sqrt(n / (n - 1)) if n > 1 else 0))
    drawn = {k: np.array(v) for k, v in drawn.items()}
    ends = lambda x: tuple(float(q) for q in np.nanpercentile(x, (2.5, 97.5)))  # noqa: E731
    one = {k: (float(p.mean()), *ends(drawn[k]), float(p.std(ddof=1)) if len(p) > 1 else 0.0) for k, p in point.items()}
    ratio = {(x, y): (np.nan,) * 3 if x in missing or y in missing else (float(point[x].mean() / point[y].mean()), *ends(drawn[x] / drawn[y])) for x, y in pairs}
    return {**one, **{k: (np.nan,) * 4 for k in missing}}, ratio


AGAINST = {"b": ("a", "a+"), "c": ("a", "a+", "a+place")}
"""What each attention network must gain over: every version of today's network that was given no less than it."""


def gains(r, gain):
    return r[0] >= gain and r[1] > 1.0


def beats(ratios, x, gain):
    return all(gains(ratios[x, y], gain) for y in AGAINST[x])


def falls_short(ratios, x, gain):
    return any(ratios[x, y][2] < gain for y in AGAINST[x])


def gate(ratios, course, lookups, learnt):
    """What stops the comparison: [reason]. ratios: a's and b's on Hit over each lookup; course: their average precision on On course."""
    out = ["%s doesn't clearly beat the %s lookup" % (k, y) for k in ("a", "b") for y in lookups if not ratios[k, y][1] > 1.0]
    return out + ["%s reaches %.2f on On course, under %.2f" % (k, course[k], learnt) for k in ("a", "b") if not course[k] >= learnt]


def rises(steps):
    """Whether b's ratio to a grows at every step of the learning curve; None if a step has no value."""
    return None if not np.isfinite(steps).all() else all(x < y for x, y in zip(steps, steps[1:]))


def reading(ratios, stops, rising, gain):
    """plan.md's table of outcomes on Hit. ratios: {(x, y): (ratio, low, high)}; stops: `gate`'s; rising: `rises`'."""
    if stops:
        return "can't say: " + "; ".join(stops)
    out = []
    if beats(ratios, "b", gain):
        out.append("attention sees danger better here")
    if beats(ratios, "c", gain):
        out.append("attention with ship-relative positions sees danger better here")
        if gains(ratios["c", "b+place"], gain):
            out.append("and the relative positions are why")
    if not out and falls_short(ratios, "b", gain) and falls_short(ratios, "c", gain):
        out.append("can't say: b's ratio to a still rises with the data" if rising else "can't say: the learning curve lacks a run" if rising is None else "no useful gain from attention at this size and with this much data")
    if gains(ratios["a+place", "a+"], gain):
        out.append("the ship-place target helps today's kind of network")
    return "; ".join(out) or "unclear"
