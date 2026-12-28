"""A stored game: the action chosen at every decision, every frame's buttons after the sticky rule, and the counters after every decision. And its playback."""

from __future__ import annotations

import dataclasses
import json
import os

import numpy as np

from . import setup
from .emulator import FRAMES


class PlaybackDiffers(RuntimeError):
    pass


@dataclasses.dataclass
class Game:
    game: str
    kind: str
    seed: int
    acts: np.ndarray
    masks: np.ndarray
    rows: np.ndarray
    columns: tuple
    says: dict
    """The game's stored numbers: score, frames, ships and so on."""

    def __len__(self):
        return len(self.acts)

    @property
    def name(self):
        return "%s-%d" % (self.kind, self.seed)

    def of(self, k):
        """Decision ``k``'s frames."""
        return self.masks[k * FRAMES : (k + 1) * FRAMES]


def load(path, game, kind, seed):
    with np.load(path + ".npz") as z:
        a = {k: z[k] for k in z.files}
    with open(path + ".json", encoding="utf-8") as f:
        says = json.load(f)
    g = Game(game, kind, seed, a["acts"], a["masks"], a["rows"], tuple(str(c) for c in a["columns"]), says)
    n = len(g)
    if len(g.rows) != n + 1 or not (n - 1) * FRAMES < len(g.masks) <= n * FRAMES or says["decisions"] != n or says["frames"] != len(g.masks) or says["seed"] != seed or says["snapshot_id"] != setup.GAMES[game].snapshot:
        raise ValueError("%s doesn't fit together" % path)
    return g


def retries(game, places, kinds=setup.KINDS, seeds=setup.RETRY_SEEDS):
    folder = os.path.join(places.stored, setup.RETRIES)
    return [load(os.path.join(folder, "%s-%s-%s-%d" % (game, setup.RUN, kind, s)), game, kind, s) for kind in kinds for s in seeds]


def differs(g, k, row):
    """The counters that aren't the stored ones after ``k`` decisions."""
    return ["%s %s, stored %s" % (c, a, b) for c, a, b in zip(g.columns, row, g.rows[k].tolist()) if a != b]


class Playback:
    """``g`` once more, by its stored buttons. Every counter is compared after every decision, so a playback that leaves the stored game stops at once. `x` is the picture before decision `k`."""

    def __init__(self, emulator, g):
        self.e, self.g, self.k, self.saved = emulator, g, 0, None
        if tuple(emulator.about.columns) != g.columns:
            raise ValueError("other counters")
        emulator.start(g.seed)
        self.compare()

    def compare(self):
        bad = differs(self.g, self.k, self.e.row)
        end = self.k == len(self.g)
        if self.e.ended != end:
            bad.append("the game %s" % ("goes on" if end else "is over"))
        if end and self.e.cut != bool(self.g.says["truncated"]):
            bad.append("cut by the limit: %s" % self.e.cut)
        if bad:
            raise PlaybackDiffers("%s %s after decision %d of %d: %s" % (self.g.game, self.g.name, self.k, len(self.g), "; ".join(bad)))

    @property
    def done(self):
        return self.k == len(self.g)

    def step(self):
        masks = self.g.of(self.k)
        if len(masks) != self.e.left:
            raise PlaybackDiffers("%s %s: decision %d has %d frames, %d are due" % (self.g.game, self.g.name, self.k, len(masks), self.e.left))
        self.e.step(masks)
        self.k += 1
        self.compare()

    def leave(self):
        """Another game may use the emulator until `back`."""
        self.saved = self.e.save()

    def back(self):
        self.e.load(self.saved)
