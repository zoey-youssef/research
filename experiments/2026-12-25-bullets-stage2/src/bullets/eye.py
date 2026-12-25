"""200 pictures around the ship to label by eye, and what comes of comparing (plan.md, "Labels")."""

from __future__ import annotations

import json
import os

import numpy as np

from . import game as G

PICTURES = 200
FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "eye.json")
"""{"game-step": 1 (a bullet's middle is in the circle), 0, or 2 (on its edge)}, written down before the labels were looked at."""


def chosen(games):
    """[(game, frame)] of stage 2, half with a bullet near, in an order that doesn't tell. ``games``: {number: `play.frames`' arrays}."""
    rng, out = np.random.default_rng(5), []
    every = [(g, i, a[5] < G.NEAR) for g, z in sorted(games.items()) for i, a in enumerate(z["about"]) if a[0] == 1]
    for near in (True, False):
        some = [q[:2] for q in every if q[2] == near]
        out += [some[i] for i in rng.permutation(len(some))[: PICTURES // 2]]
    return [out[i] for i in rng.permutation(len(out))]


def compare(games):
    """{"n", "agree", "edge", "wrong": [...]}: how often the sprite list says what the eye saw; pictures with a bullet on the circle's edge are left out."""
    with open(FILE, encoding="utf-8") as f:
        saw = json.load(f)
    out = {"n": 0, "agree": 0, "edge": 0, "wrong": []}
    for g, i in chosen(games):
        key = "%d-%d" % (g, games[g]["steps"][i])
        eye = saw[key]
        if eye == 2:
            out["edge"] += 1
            continue
        out["n"] += 1
        same = bool(eye) == bool(games[g]["about"][i][5] < G.NEAR)
        out["agree"] += same
        if not same:
            out["wrong"].append([key, eye, round(float(games[g]["about"][i][5]), 1)])
    return out
