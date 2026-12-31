"""Measure 1, switching off (plan.md): the damage of replacing units by their mean, the two rankings, the index between two games, and the random floor. Everything here works on a layer's stored outputs and the
straight-line layer that reads the odds from them, in numpy; `Side` is one game (or half of one) as one network sees it."""

from __future__ import annotations

import dataclasses

import numpy as np

from . import plan

MEAN, ZERO = "mean", "zero"


@dataclasses.dataclass
class Side:
    """``choose``: the layer's outputs [n, U] on the pictures that units are chosen on; ``measure``: on the pictures that damage is measured on; ``weight`` [A, U], ``bias`` [A]: what reads the game's logits from them.
    ``fires``: bool [U], whether a unit is above 0 on any of the game's pictures."""

    choose: np.ndarray
    measure: np.ndarray
    weight: np.ndarray
    bias: np.ndarray
    fires: np.ndarray = None

    def __post_init__(self):
        self.choose, self.measure, self.weight, self.bias = (np.asarray(x, np.float64) for x in (self.choose, self.measure, self.weight, self.bias))
        if self.fires is None:
            self.fires = (self.choose > 0).any(0) | (self.measure > 0).any(0)


def log_odds(logits):
    z = logits - logits.max(-1, keepdims=True)
    return z - np.log(np.exp(z).sum(-1, keepdims=True))


def distance(before, after):
    """The mean Kullback-Leibler distance from the odds of the logits ``before`` to those of ``after``."""
    p, q = log_odds(before), log_odds(after)
    return float((np.exp(p) * (p - q)).sum(-1).mean())


def damage(outputs, weight, bias, units, how=MEAN):
    """How far the odds move when ``units`` are switched off on ``outputs`` [n, U]: each set to its mean over them, or to 0."""
    units = np.asarray(units, int)
    if not len(units):
        return 0.0
    before = outputs @ weight.T + bias
    to = outputs[:, units].mean(0) if how == MEAN else np.zeros(len(units))
    return distance(before, before + (to - outputs[:, units]) @ weight[:, units].T)


def used(scores):
    """The units with a score above 0, highest first; ties go to the lower number. A unit that is never active, or whose switching off changes nothing, isn't one the game uses, however few the others are: it
    would stand in a game's set by its number alone."""
    order = np.argsort(-scores, kind="stable")
    return order[scores[order] > 0]


def by_activity(side):
    """The units the game uses, most used first: by their mean output on the pictures to choose on."""
    return used(side.choose.mean(0))


def own_damages(side):
    """[U]: the damage to the game's own odds of each unit alone, switched off on the pictures to choose on."""
    x, before = side.choose, side.choose @ side.weight.T + side.bias
    p = log_odds(before)
    out = np.zeros(x.shape[1])
    for u in range(x.shape[1]):
        q = log_odds(before + np.outer(x[:, u].mean() - x[:, u], side.weight[:, u]))
        out[u] = (np.exp(p) * (p - q)).sum(-1).mean()
    return out


def by_own_damage(side):
    """The units the game uses, most used first: by the damage of each alone to the game's own odds."""
    return used(own_damages(side))


RANKINGS = {plan.ACTIVITY: by_activity, plan.OWN: by_own_damage}


def count(units, share):
    """How many units a share of a layer is: a fifth of 256 is 51."""
    return max(1, int(units * share))


def index(a, b, ranking, share=plan.FIFTH, how=MEAN, ranks=None, k=None):
    """From game ``a`` to game ``b``: the damage to b from a's most used units over the damage to b from its own. None when b's own do it no damage at all. ``ranks``: {id(side): its ranking}, to rank once;
    ``k``: so many units in a set, in the place of ``share`` of the layer."""
    rank = lambda s: ranks[id(s)] if ranks is not None and id(s) in ranks else RANKINGS[ranking](s)  # noqa: E731
    k = count(b.measure.shape[1], share) if k is None else k
    own = damage(b.measure, b.weight, b.bias, rank(b)[:k], how)
    return damage(b.measure, b.weight, b.bias, rank(a)[:k], how) / own if own > 0 else None


def random_floor(a, b, ranking, share=plan.FIFTH, draws=plan.DRAWS, seed=plan.SEED, ranks=None):
    """The index with units drawn by chance in the place of a's: {"low", "high": the middle 95% over ``draws`` sets, "mean", "firing": the units that fire in at least one of the two games, "units": all of them}.
    They are drawn from the firing ones; with fewer of those than a set needs, from all."""
    rank = ranks[id(b)] if ranks is not None and id(b) in ranks else RANKINGS[ranking](b)
    k = count(b.measure.shape[1], share)
    own = damage(b.measure, b.weight, b.bias, rank[:k])
    firing = np.flatnonzero(a.fires | b.fires)
    pool = firing if len(firing) >= k else np.arange(b.measure.shape[1])
    rng = np.random.default_rng(seed)
    got = [damage(b.measure, b.weight, b.bias, rng.choice(pool, k, replace=False)) / own if own > 0 else float("nan") for _ in range(draws)]
    low, high = np.quantile(got, [0.025, 0.975])
    return {"low": float(low), "high": float(high), "mean": float(np.mean(got)), "firing": int(len(firing)), "units": int(b.measure.shape[1])}


def mark(value, floor, untrained):
    """A pair's reading (plan.md's table). ``floor``: `random_floor`'s; ``untrained``: the larger index of the two untrained networks, or None when neither has one: then nothing reads "shared"."""
    if value is None:
        return "between"
    if value <= floor["high"]:
        return "side by side"
    if value >= plan.SHARED and untrained is not None and value > untrained:
        return "shared"
    return "between"


def share_like(curve, value, shares=plan.SHARES):
    """The known share at which the made-up network reads the index ``value``, on the straight lines between its numbers ``curve`` at ``shares`` (taken as never falling); 0 at or under its first, 1 at or over its
    largest. None without a value or with a curve that has a gap."""
    if value is None or None in curve:
        return None
    rising = np.maximum.accumulate(np.asarray(curve, np.float64))
    if value <= rising[0]:
        return 0.0
    if value >= rising[-1]:
        return 1.0
    i = int(np.argmax(rising >= value))
    return float(shares[i - 1] + (shares[i] - shares[i - 1]) * (value - rising[i - 1]) / (rising[i] - rising[i - 1]))


def of_most(marks):
    """A network's reading from its pairs': what most of them read, 4 of 6 or both of 2; else "mixed"."""
    need = {6: 4, 2: 2}[len(marks)]
    for word in ("shared", "side by side"):
        if sum(m == word for m in marks) >= need:
            return word
    return "mixed"


def of_kind(readings):
    """A kind's reading from its agents': theirs if they agree."""
    return readings[0] if len(set(readings)) == 1 else "the agents differ"


def together(off, across):
    """plan.md's "Both together"."""
    if off == "shared" and across == "reads across":
        return "The same units, and one read-out of danger for several games."
    if off == "shared" and across in ("a little", "no more than the floors"):
        return "The same units, but no common read-out of danger."
    if off == "side by side":
        return "Side by side."
    return "In between; the numbers are below."
