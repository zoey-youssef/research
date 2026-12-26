"""The two rewards that are compared (plan.md, the table at the top) as counts and weights on a game's table, through the copied code of the runs that trained on them."""

from __future__ import annotations

import os

import numpy as np

from boss import pay
from hold import versions
from scoring import game as G
from scoring import steps

SCALE = 10.0
"""Training pays the scorer's weights times this."""
WEIGHT = {k: SCALE * w for k, w in versions.weights()[versions.OTHER_ARM].items()}
"""{count: what one pays}: a frame of scroll, a stage, a scoring step, a lost ship, the game over."""
RULES = {"simple": pay.BEFORE, "now": pay.NOW}
GAMMA = 0.999
"""Per 4 frames."""


def counts(table, words, credit, rule):
    """{term: what it pays at each step of the credit}."""
    c = pay.counts(table, words, credit, steps.clock(table), G.GUNBIRD.fps, RULES[rule])
    return {k: w * c[k] for k, w in WEIGHT.items()}


def stream(parts):
    return sum(parts.values())


def total(parts):
    return float(stream(parts).sum())


def discounted(reward, gamma=GAMMA):
    r = np.asarray(reward, float)
    return float(np.dot(r, gamma ** np.arange(len(r))))


def save(path, table, words):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".part", "wb") as f:
        np.savez_compressed(f, columns=np.array(table.columns), rows=table.rows, frames=table.frames, buttons=table.buttons, start=table.start, words=words)
    os.replace(path + ".part", path)


def load(path):
    """(table, the word at `boss.pay.ENDED` per row)."""
    with np.load(path, allow_pickle=False) as z:
        return steps.Table([str(c) for c in z["columns"]], z["rows"], z["frames"], z["buttons"], z["start"]), z["words"]
