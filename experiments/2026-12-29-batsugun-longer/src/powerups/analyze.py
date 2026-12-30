"""The reader of the test games' traces: from 2026-12-12-gunbird-2x2 (powerups/analyze.py), cut down to what this experiment reads, and with the game's own numbers (`scoring.game.Game`) in place of
Gunbird's. A step is 4 frames. In a game that sets a ship back, "the boss" is the first fight that stops the stage, a mini-boss: "at" it is from its entrance until it is behind the ship, the way back
to it after a lost ship included, as `boss.meters` counts."""

from __future__ import annotations

import glob
import os

import numpy as np

from .layout import COLUMNS


class Game:
    """One game: the rows of a trace. ``about``: the `scoring.game.Game`."""

    def __init__(self, about, steps, rows):
        self.about, self.second = about, about.fps / 4
        for i, c in enumerate(COLUMNS):
            setattr(self, c, steps[:, i] if c in ("reward", "value") else steps[:, i].astype(int))
        self.n = len(steps)
        self.ship = (self.plays == 1) & (self.playing == 1) & (self.lives > 0)
        self.losses = [i for i in range(1, self.n) if self.playing[i - 1] and (self.playing[i] and self.lives[i] == self.lives[i - 1] - 1 or self.lives[i - 1] and not self.lives[i])]
        up = np.flatnonzero((self.boss > 0) & (self.stage == 0) & (self.playing > 0))
        self.entrance = int(up[0]) if len(up) and up[0] > 0 else None
        past = np.zeros(self.n, bool)
        if self.entrance is not None:
            past = (np.arange(self.n) > self.entrance) & ((self.stage > 0) | about.set_back & (self.playing > 0) & (self.place > self.place[self.entrance]))
        self.end = int(np.flatnonzero(past)[0]) if past.any() else self.n
        self.at = (np.arange(self.n) >= self.entrance) & (np.arange(self.n) < self.end) if self.entrance is not None else np.zeros(self.n, bool)
        self.hits = [self.hit(i) for i in self.losses]
        self.items = items(rows, self)

    def hit(self, loss):
        """The first step on which the ship lost at step ``loss`` no longer plays."""
        i = loss
        while i > 0 and i > loss - self.about.over_lag and not self.plays[i - 1]:
            i -= 1
        return i


class Item:
    """One item's time on screen. ``end`` is its last step there; ``how``: picked, left (the screen) or cut (the play ended)."""


def items(rows, g):
    out, open_, by_step = [], {}, {}
    for step, slot, kind, x, y in rows.tolist():
        by_step.setdefault(step, {})[slot] = (kind, x, y)
    for step in range(g.n):
        now = by_step.get(step, {})
        for slot, (kind, x, y) in now.items():
            it = open_.get(slot)
            if it is None or it.kind != kind or max(abs(x - it.path[-1][1]), abs(y - it.path[-1][2])) > g.about.items.jump:  # another one in the same slot
                if it is not None:
                    close(it, g, out)
                it = Item()
                it.kind, it.path = kind, []
                open_[slot] = it
            it.path.append((step, x, y))
        for slot in [s for s in open_ if s not in now]:
            close(open_.pop(slot), g, out)
    for it in open_.values():
        close(it, g, out)
    return sorted(out, key=lambda i: i.start)


def close(it, g, out):
    it.start, it.end = it.path[0][0], it.path[-1][0]
    _, x, y = it.path[-1]
    nxt, near = it.end + 1, g.about.items.near
    if nxt >= g.n or not g.playing[nxt] or not g.lives[nxt]:
        it.how = "cut"
    else:
        it.how = "picked" if any(g.ship[i] and abs(x - g.x[i]) <= near and abs(y - g.y[i]) <= near for i in (it.end, nxt)) else "left"
    out.append(it)


def load(folder, about):
    """{a trace's name: its game}."""
    games = {}
    for p in sorted(glob.glob(os.path.join(folder, "*.npz"))):
        with np.load(p) as d:
            games[os.path.basename(p)[:-4]] = Game(about, d["steps"], d["items"])
    return games
