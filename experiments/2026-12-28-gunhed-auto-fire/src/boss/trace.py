"""What the test games keep beside their totals: a row per 4 frames, at both frame rates, of the ship, its shot and the items on screen (`powerups.analyze` reads it), and every decision, which
`boss.blind` plays again without the pictures. Memory is read for measuring only."""

from __future__ import annotations

import os

import numpy as np

from powerups.layout import COLUMNS


class Trace:
    """``about``: the `scoring.game.Game`. ``decisions``: the buttons that went to the game; ``chosen``: what the policy had picked, only of a game in which the shot was held for it; ``odds``: per decision
    how likely the policy was to pick each button combination, float32, of those it may pick. In the file ``odds`` has a row a decision, and ``odds_of`` names the combination of each column."""

    def __init__(self, about):
        self.about, self.rows, self.items, self.decisions, self.chosen, self.odds = about, [], [], [], [], []

    def add(self, memory, **more):
        now = dict(zip(self.about.columns, self.about.read(memory)))
        x, y = self.about.items.ship(memory)
        row = {"weapon": 0, "place": 0, "power": 0, **now, "x": x, "y": y, "plays": int(self.about.plays(now)), **more}
        self.items.extend((len(self.rows), *it) for it in self.about.items.table(memory))
        self.rows.append([row[c] for c in COLUMNS])

    def save(self, path, allowed=None):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + ".tmp", "wb") as f:
            np.savez_compressed(
                f, steps=np.array(self.rows, dtype=np.float64).reshape(-1, len(COLUMNS)), items=np.array(self.items, dtype=np.int64).reshape(-1, 5), decisions=np.array(self.decisions, dtype=np.int16), **({"chosen": np.array(self.chosen, dtype=np.int16)} if self.chosen else {}),
                **({"odds": np.array(self.odds, dtype=np.float32), "odds_of": np.flatnonzero(allowed).astype(np.int16)} if self.odds else {}),
            )
        os.replace(path + ".tmp", path)
