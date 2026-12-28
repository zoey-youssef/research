"""Pictures around the ship in stage 2 that were labelled by eye, and what comes of comparing (plan.md, "Labels").

Two sets, drawn from the games of this run, half of each labelled near by the sprite list, in an order that doesn't tell; what was seen was written down before the labels were looked at.
"first" (200) led to one change: a bullet counts only while its middle is on the picture. "second" (80, other frames) was drawn and labelled after it, so it is the one that counts."""

from __future__ import annotations

import json
import os

import numpy as np

from . import game as G

FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "eye.json")
"""{set: {"<game>-<step>": 1 (a bullet is in the circle of 48 pixels), 0, or 2 (one on its edge)}}."""


def chosen(games, n, seed, without=()):
    """The keys of ``n`` pictures. ``games``: {number: `play.frames`' arrays}; ``without``: keys not to take."""
    rng, out = np.random.default_rng(seed), []
    every = [("%d-%d" % (g, z["steps"][i]), a[5] < G.NEAR) for g, z in sorted(games.items()) for i, a in enumerate(z["about"]) if a[0] == 1]
    for near in (True, False):
        some = [k for k, there in every if there == near and k not in without]
        out += [some[i] for i in rng.permutation(len(some))[: n // 2]]
    return [out[i] for i in rng.permutation(len(out))]


def compare(games):
    """{set: {"n", "agree", "edge", "wrong"}}: how often the sprite list says what the eye saw; pictures with a bullet on the circle's edge are left out."""
    with open(FILE, encoding="utf-8") as f:
        sets = json.load(f)
    far = {"%d-%d" % (g, s): float(a[5]) for g, z in games.items() for s, a in zip(z["steps"], z["about"])}
    out = {}
    for name, saw in sets.items():
        clear = {k: v for k, v in saw.items() if v != 2}
        wrong = [[k, v, round(far[k], 1)] for k, v in clear.items() if bool(v) != (far[k] < G.NEAR)]
        out[name] = {"n": len(clear), "agree": len(clear) - len(wrong), "edge": len(saw) - len(clear), "wrong": wrong}
    return out
