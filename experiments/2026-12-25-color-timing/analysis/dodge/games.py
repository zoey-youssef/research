"""A traced game (tracing.py): a row every 2 frames, and what is needed of the ship."""

import numpy as np

PLAYS, SAFE_ROWS, LATER = 17, 60, 90
"""The ship's state while it can be steered; rows (2 s) after a bomb and after a new ship that don't count, as in survival-measures; rows within which a lost ship leaves the count of lives."""


class Game:
    def __init__(self, path):
        z = np.load(path)
        self.c = {str(k): i for i, k in enumerate(z["columns"])}
        self.ram, self.b, self.e = z["ram"], z["bullets"], z["enemies"]
        get = lambda k: self.ram[:, self.c[k]]  # noqa: E731
        self.n, self.x, self.y, self.lives, self.stage = len(self.ram), get("x"), get("y"), get("lives"), get("stage")
        self.boss, self.playing = get("boss") > 0, get("playing") == 1
        self.steer = (get("state") == PLAYS) & self.playing & (self.lives > 0)
        before = np.r_[False, self.steer[:-1]]
        self.bombed, fresh = np.zeros(self.n, bool), np.zeros(self.n, bool)
        for i in np.flatnonzero(np.r_[False, np.diff(get("bombs")) < 0] & self.steer & before):
            self.bombed[max(0, i - 1) : i + SAFE_ROWS] = True
        for i in np.flatnonzero(self.steer & ~before):
            fresh[i : i + SAFE_ROWS] = True
        self.open = self.steer & ~self.bombed & ~fresh & (get("safe") <= 0)
        """The ship can be steered and hit."""
        ends = np.flatnonzero(self.steer[:-1] & ~self.steer[1:]) + 1  # scenes end the steering too, without a lost ship
        self.lost = [int(i) for i in ends if self.playing[i] and self.lives[min(self.n - 1, i + LATER)] < self.lives[i - 1] and self.stage[i] == self.stage[i - 1]]
        scroll = np.stack([get("scroll%d" % k) for k in range(3)], 1)
        self.moves = np.r_[False, (np.diff(scroll, axis=0) != 0).any(1)]
        self.at, self.eat = (np.searchsorted(a[:, 0], np.arange(self.n + 1)) for a in (self.b, self.e))

    def bullets(self, i):
        """[k, (row, slot, x, y, across, down)] of row i."""
        return self.b[self.at[i] : self.at[i + 1]] if 0 <= i < self.n else self.b[:0]

    def enemies(self, i):
        """[k, (row, slot, x, y, health at the start, health now)] of row i."""
        return self.e[self.eat[i] : self.eat[i + 1]] if 0 <= i < self.n else self.e[:0]
