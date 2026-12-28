"""The shots of every arm (plan.md, "The firing"), worked out before the fight: one 0 or 1 a frame."""

from __future__ import annotations

import json
import os

import numpy as np

from player import CAP, STEP

STICKY = 0.25
AGENTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "agents.json")
"""What the agents chose at the boss (record_agents.py): {agent: [{"seed", "shots" ("0101..."), "path" ([[x, y], ...])}]}, one entry a decision from the boss's entrance on."""

FLIP48, TURNS15 = "flip48", "turns15"
ARMS = {
    FLIP48: ("flip", 0.48, STEP, True), "flip37": ("flip", 0.37, STEP, True),
    "C-start": ("agent", "C-start", STEP, True), "GLR-start": ("agent", "GLR-start", STEP, True), "C-60M": ("agent", "C-60M", STEP, True), "GLR-60M": ("agent", "GLR-60M", STEP, True),
    TURNS15: ("turns", 1, STEP, True), "turns15-clean": ("turns", 1, STEP, False), "three": ("turns", 3, 1, False),
    "flip60": ("flip", 0.48, 1, True), "turns60": ("turns", 1, 1, True), "places": ("flip", 0.48, STEP, True), "never": ("never", 0, STEP, False),
}
"""{arm: (kind, its number or agent, frames a decision, sticky)}. A "turns" arm is so many decisions on, then as many off."""
PATHS = ("C-60M", "GLR-60M")


def agents():
    with open(AGENTS, encoding="utf-8") as f:
        return json.load(f)


def follow(games, first, n, key):
    """``n`` decisions of ``key``: game ``first``'s, and where it ends, those of the next one that lasted so long, from the same moment. If none did, the next one's from its start."""
    out, g, t = [], first % len(games), 0
    while len(out) < n:
        out.extend(games[g][key][t:])
        order, t = [(g + i) % len(games) for i in range(1, len(games) + 1)], len(out)
        longer = [k for k in order if len(games[k][key]) > t]
        g, t = (longer[0], t) if longer else (order[0], 0)
    return out[:n]


def stick(wanted, rng):
    """The harness's stickiness: on every frame, with `STICKY`, the button of the frame before."""
    out, held, again = np.empty(len(wanted), dtype=np.int8), 0, rng.random(len(wanted)) < STICKY
    for i, w in enumerate(wanted):
        held = held if again[i] else int(w)
        out[i] = held
    return out


def rises(bits):
    b = np.asarray(bits).astype(np.int8)
    return int((np.diff(b, prepend=0) > 0).sum())


def make(arm, win, seed, played):
    """{"shots": one a frame, "chosen": one a decision, "every": frames a decision, "path"} for a fight. ``played``: `agents`."""
    kind, what, every, sticky = ARMS[arm]
    n, number = CAP // every, 100 * win + seed
    coins, stuck = np.random.default_rng([number, 1]), np.random.default_rng([number, 2])
    if kind == "flip":
        chosen = (coins.random(n) < what).astype(np.int8)
    elif kind == "turns":
        chosen = (np.arange(n) // what % 2 == 0).astype(np.int8)
    elif kind == "agent":
        chosen = np.array([int(c) for c in follow(played[what], win + 5 * seed, n, "shots")], dtype=np.int8)
    else:
        chosen = np.zeros(n, dtype=np.int8)
    wanted, path = np.repeat(chosen, every), None
    if arm == "places":
        path = follow(played[PATHS[(win + seed) % 2]], win + 5 * seed, CAP // STEP, "path")
    return {"shots": stick(wanted, stuck) if sticky else wanted, "chosen": chosen, "every": every, "path": path}


def wait(win, seed):
    """The frames with nothing held at the start: 1 to 30, the same in every arm."""
    return int(np.random.default_rng([100 * win + seed, 3]).integers(1, 31))
