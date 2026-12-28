"""A traced game and its moments' labels. A trace has a row every 2 frames (2026-12-25-color-timing, analysis/dodge/tracing.py): ``ram`` [n, columns], ``bullets`` [k, (row, slot, x, y, across, down)],
speeds in pixels a frame. Read from the game's memory: for labels, targets and the reference model only, never for a network's input."""

import numpy as np
from settings import BOX, PICTURES, SECOND

PLAYS, SAFE_ROWS, LATER = 17, 60, 90
"""The ship's state while it can be steered; rows (2 s) after a bomb and after a new ship that don't count; rows within which a lost ship leaves the count of lives."""
NEAREST = 16
"""Bullets that the reference model is given."""


class Game:
    """The ship, the lost ships and when it can be hit, by analysis/dodge/games.py's rules."""

    def __init__(self, z):
        self.columns = [str(k) for k in z["columns"]]
        self.ram, self.b = np.asarray(z["ram"]), np.asarray(z["bullets"])
        get = self.get
        self.n, self.x, self.y, self.lives, self.stage = len(self.ram), get("x"), get("y"), get("lives"), get("stage")
        self.playing = get("playing") == 1
        self.steer = (get("state") == PLAYS) & self.playing & (self.lives > 0)
        before = np.r_[False, self.steer[:-1]]
        self.fell = np.flatnonzero(np.r_[False, np.diff(get("bombs")) < 0] & self.steer & before)
        off = np.zeros(self.n, bool)
        for i in self.fell:
            off[max(0, i - 1) : i + SAFE_ROWS] = True
        for i in np.flatnonzero(self.steer & ~before):
            off[i : i + SAFE_ROWS] = True
        self.open = self.steer & ~off & (get("safe") <= 0)
        ends = np.flatnonzero(self.steer[:-1] & ~self.steer[1:]) + 1  # scenes end the steering too, without a lost ship
        self.lost = [int(i) for i in ends if self.playing[i] and self.lives[min(self.n - 1, i + LATER)] < self.lives[i - 1] and self.stage[i] == self.stage[i - 1]]
        self.moved = np.r_[False, np.diff(get("scroll0")) != 0] | np.r_[False, np.diff(get("scroll1")) != 0] | np.r_[False, np.diff(get("scroll2")) != 0]
        self.at = np.searchsorted(self.b[:, 0], np.arange(self.n + 1))

    def get(self, name):
        return self.ram[:, self.columns.index(name)]

    def bullets(self, i):
        return self.b[self.at[i] : self.at[i + 1]]


def on_course(d, v):
    """bool per bullet: whether, flying straight on, it passes through the hit box within a second if the ship stays. d: its place from the ship's, v: pixels a frame, [k, 2]."""
    t = np.arange(2 * SECOND + 1)[None, :]
    x, y = d[:, :1] + v[:, :1] * t, d[:, 1:2] + v[:, 1:2] * t
    return ((x >= BOX[0]) & (x <= BOX[1]) & (y >= BOX[2]) & (y <= BOX[3])).any(1)


def place(g):
    """Per row, where in the game it is, as one number: the stage, and there each 200 frames of scrolling, or each 5 s of a boss."""
    out, run, since = np.zeros(g.n, np.int64), 0, 0
    boss = g.get("boss") > 0
    for i in range(g.n):
        if i and g.stage[i] != g.stage[i - 1]:
            run = 0
        run, since = run + 2 * int(g.moved[i]), since + 1 if boss[i] else 0
        out[i] = int(g.stage[i]) * 1000 + (500 + min(since // 150, 400) if boss[i] else min(run // 200, 499))
    return out


def moments(g):
    """Every moment that counts, as arrays by name: ``row``, ``hit`` (within a second), ``course`` (a bullet on course), ``bomb`` (one falls within the second), and what the lookup tables read: ``near``
    (bullets within 48 pixels, 3 for more), ``place`` and ``lives``. A moment counts if the ship can be hit, its 4 pictures exist, and its next second is in the record or holds the ship's loss, which on
    the last ship ends the record."""
    hit = np.zeros(g.n, bool)
    for j in g.lost:
        hit[max(0, j - SECOND) : j] = True
    rows = np.flatnonzero(g.open & (np.arange(g.n) >= PICTURES - 1) & (hit | (np.arange(g.n) + SECOND < g.n)))
    course, near = np.zeros(len(rows), bool), np.zeros(len(rows), np.int64)
    for k, i in enumerate(rows):
        q = g.bullets(i)
        if len(q):
            d = q[:, 2:4] - (g.x[i], g.y[i])
            course[k], near[k] = on_course(d, q[:, 4:6]).any(), min(3, (np.hypot(*d.T) < 48).sum())
    bomb = np.array([bool(((g.fell > i) & (g.fell <= i + SECOND)).any()) for i in rows], bool) if len(rows) else np.zeros(0, bool)
    return {"row": rows, "hit": hit[rows], "course": course, "bomb": bomb, "near": near, "place": place(g)[rows], "lives": g.lives[rows].astype(np.int64)}


def exact(g, i):
    """The reference model's input, from memory: the ship's place, whether the boss is there, and the bullets that come nearest within a second: (place from the ship, speed, how near, there)."""
    q, out = g.bullets(i), np.zeros((NEAREST, 6), np.float32)
    if len(q):
        d, v = q[:, 2:4] - (g.x[i], g.y[i]), q[:, 4:6]
        t = np.clip(-(d * v).sum(1) / np.maximum((v * v).sum(1), 1e-6), 0, 2 * SECOND)
        near = np.hypot(*(d + v * t[:, None]).T)
        k = np.argsort(near, kind="stable")[:NEAREST]
        out[: len(k)] = np.c_[d[k] / 100, v[k] / 4, near[k] / 100, np.ones(len(k))]
    return np.r_[np.float32([g.x[i] / 224, g.y[i] / 320, g.get("boss")[i] > 0, len(q) / 50]), out.ravel()].astype(np.float32)
