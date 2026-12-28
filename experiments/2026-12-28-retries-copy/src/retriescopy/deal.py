"""Which games and decisions each side learns from (plan.md, "The training"). Pure: the trainer and its playback processes work it out alike."""

from __future__ import annotations

import dataclasses

import numpy as np

SIDES = ("retry", "plain")
NOOPS = 30
"""The harness waits 1 to so many frames before a game's first decision: the only difference between starts."""
MOST_OVERLAP = 0.005
"""Of the decisions kept aside, so many at most may also be learned from: games whose starts wait equally long share their first picture or two."""
ASIDE = 10
"""One start in so many is kept aside, with all its games: an own and a pushed game of one start are the same game until a pushed try is kept."""


@dataclasses.dataclass
class Side:
    aside: list
    """Indices into the side's games."""
    learn: list
    chosen: dict
    """{index of a learning game: bool per decision, whether it is learned from}."""

    @property
    def decisions(self):
        return int(sum(c.sum() for c in self.chosen.values()))


def deal(games, seed):
    """``games``: {side: [(start, decisions)]}; ``seed``: the round. Both sides get the same number of decisions: the larger one's are thinned at random, over all of its learning games."""
    out = {}
    for i, side in enumerate(SIDES):
        starts = sorted({s for s, _ in games[side]})
        away = set(np.random.default_rng([seed, i]).permutation(starts)[: max(1, len(starts) // ASIDE)].tolist())
        aside = [j for j, (s, _) in enumerate(games[side]) if s in away]
        out[side] = Side(aside, [j for j in range(len(games[side])) if j not in aside], {})
    total = {s: sum(games[s][j][1] for j in out[s].learn) for s in SIDES}
    n = min(total.values())
    for i, side in enumerate(SIDES):
        keep = np.zeros(total[side], bool)
        keep[np.random.default_rng([seed, i, 1]).choice(total[side], n, replace=False)] = True
        at = 0
        for j in out[side].learn:
            m = games[side][j][1]
            out[side].chosen[j] = keep[at : at + m]
            at += m
    return out


def shares(games, side, actions):
    """How often each action was chosen among the decisions that ``side`` learns from: the blind player's draws. ``games``: the side's games, with ``acts``."""
    picked = np.concatenate([games[j].acts[c] for j, c in side.chosen.items()])
    n = np.array([(picked == a).sum() for a in actions], float)
    if n.sum() != len(picked):
        raise ValueError("a stored action that no network can choose")
    return n / n.sum()


def histories(games):
    """For each game its decisions' names: two decisions have one name if their games had the same start and the same buttons in every frame before, and so the same pictures. A name is a running hash."""
    import hashlib

    from .emulator import FRAMES, Split

    out = []
    for g in games:
        h, names = hashlib.blake2b(b"%d" % Split(g.seed).below(NOOPS), digest_size=12), []
        raw = np.asarray(g.masks, np.uint16)
        for k in range(len(g)):
            names.append(h.digest())
            h.update(raw[k * FRAMES : (k + 1) * FRAMES].tobytes())
        out.append(names)
    return out


def overlap(names, side):
    """The share of the decisions kept aside that also stand in a game that the side learns from."""
    learned = {n for j in side.learn for n in names[j]}
    aside = [n for j in side.aside for n in names[j]]
    return sum(n in learned for n in aside) / len(aside)
