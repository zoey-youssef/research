"""An agent that plays without looking (plan.md, "Kept as a tool"; only when it is asked for): the buttons it pressed in its own normal test games, but not in answer to the picture. No network runs. How far it gets like
this is what its habits are worth, and what it gets further with the pictures is what it does by what it sees."""

from __future__ import annotations

import os

import numpy as np

SHUFFLED, DISPLACED = "shuffled", "displaced"
"""Every decision drawn by chance, as often as the agent chose it; or its buttons from another of its games, in their order, from a random moment on, and from another one again once that is over."""
FURTHER = 500
"""Frames of new ground that an agent must get further with the pictures than in both ways without them, to count as one that looks."""
_read = {"key": None}


def decisions(folder, seeds, key):
    """{seed: the decisions of that normal game}, kept for the next game of the same snapshot (``key``)."""
    if _read["key"] != key:
        found = {}
        for s in seeds:
            with np.load(os.path.join(folder, "%d.npz" % s)) as d:
                found[s] = d["decisions"]
        _read.update(key=key, found=found)
    return _read["found"]


def sees(x, others):
    """``x``: the summary of an agent's normal games, ``others``: those of its two versions that don't look."""
    if len(others) != 2:
        raise ValueError("two versions that don't look are needed")
    return x["distance"] >= FURTHER + max(o["distance"] for o in others)


def player(how, own, seed):
    """An endless generator of decisions. ``own``: `decisions`' result. A game never gets its own buttons back, which were an answer to nearly the same pictures."""
    rng = np.random.default_rng([seed, 1 + (SHUFFLED, DISPLACED).index(how)])
    if how == SHUFFLED:
        every = np.concatenate([own[s] for s in sorted(own)])
        while True:
            yield from every[rng.integers(len(every), size=4096)].tolist()
    others = [s for s in sorted(own) if s != seed and len(own[s])]
    if not others:
        raise ValueError("no other game to take the buttons from")
    size = np.array([len(own[s]) for s in others], float)
    while True:  # a moment of all the time it played, so a long game comes up more often
        of = own[others[int(rng.choice(len(others), p=size / size.sum()))]]
        yield from of[int(rng.integers(len(of))) :].tolist()
