"""plan.md, step 7: a running total of hit flashes and lasting changes, from the core's frames alone."""

import numpy as np

from .fights import play, quiet, replay, spaced
from .measures import cut
from .search import frames

LEVELS = (24, 48, 96)
"""Grey levels a pixel must jump by."""
FILLED = (0.5, 0.75, 1.0)
"""The share of an 8x8 patch's pixels that must jump."""
WEIGHTS = (0.0, 0.25, 1.0, 4.0, None)
"""How much a lasting change counts beside a flash; None: only lasting changes count."""
BACK = 3
"""Frames within which a flash is over."""
CELL = 8


def grey(game, picture):
    p = np.rot90(picture, game.turn).astype(np.int16)
    g = (p[..., 0] * 2 + p[..., 1] * 5 + p[..., 2]) >> 3
    for top, bottom, left, right in game.hidden:
        g[top:bottom, left:right] = 0
    return g


def patches(mask):
    h, w = (s // CELL * CELL for s in mask.shape)
    return mask[:h, :w].reshape(h // CELL, CELL, w // CELL, CELL).mean((1, 3))


class Signal:
    """Feed it every frame; `out` has a row a frame: the flash patches for each (level, filled), then the lasting-change
    patches for each. ``block``: the frames in half a second."""

    def __init__(self, block):
        self.block, self.last, self.out = block, [], []
        self.sums, self.n, self.means = None, 0, []

    def add(self, g):
        k = len(LEVELS) * len(FILLED)
        row = np.zeros(2 * k, np.int32)
        self.last = [*self.last[-(BACK + 1) :], g]
        if len(self.last) == BACK + 2:
            # The frame before, the one that jumped, and those by which the pixel must be back.
            before, jumped, after = self.last[0], self.last[1], self.last[2:]
            rise = np.abs(jumped - before)
            back = np.min([np.abs(a - before) for a in after], axis=0)
            row[:k] = [n for level in LEVELS for n in self._count((rise > level) & (back <= level // 2))]
        self.sums = g.astype(np.int32) if self.sums is None else self.sums + g
        self.n += 1
        if self.n == self.block:
            self.means = [*self.means[-3:], self.sums / self.n]
            self.sums, self.n = None, 0
            if len(self.means) == 4:
                # Alike for the two half seconds before, alike for the two after, and different between.
                a, b, c, d = self.means
                row[k:] = [n for level in LEVELS for n in self._count((np.abs(a - b) <= level // 4) & (np.abs(c - d) <= level // 4) & (np.abs(c - b) > level // 2))]
        self.out.append(row)

    @staticmethod
    def _count(mask):
        p = patches(mask)
        return [int((p >= f).sum()) for f in FILLED]


def total(rows, choice):
    """The signal's rise a frame for a ``choice`` {"level", "filled", "weight"}."""
    i = LEVELS.index(choice["level"]) * len(FILLED) + FILLED.index(choice["filled"])
    k = len(LEVELS) * len(FILLED)
    w = choice["weight"]
    return rows[:, k + i].astype(float) if w is None else rows[:, i] + w * rows[:, k + i]


def of_fight(store, machine, game, rec, fight):
    def make():
        s = Signal(frames(game, 0.5))
        for f, _ in replay(machine, rec, fight["last"]):
            if f >= fight["entrance"]:
                s.add(grey(game, machine.picture()))
        return {"rows": np.array(s.out, np.int32).reshape(-1, 2 * len(LEVELS) * len(FILLED))}

    return store.arrays("picture/fight-%s-%d" % (rec.key, fight["stage"]), make)["rows"]


def of_windows(store, machine, game, proto, rec, fight):
    """Per window that ends without a hit: (rows with shots, rows without), from the end of the first second on."""
    length, skip = frames(game, proto.window_s), frames(game, proto.skip_s)
    at = [f for f in spaced(fight, frames(game, proto.every_s)) if f + length <= len(rec.masks)]
    cut(store, machine, game, rec, at)

    def make():
        out = []
        for f in at:
            pair = []
            for m in (rec.masks[f : f + length], quiet(game, rec.masks[f : f + length])):
                s = Signal(frames(game, 0.5))
                hit = False
                for mem in play(machine, game, store.state("%s-%d" % (rec.key, f)), m):
                    if mem is None:
                        hit = True
                        break
                    s.add(grey(game, machine.picture()))
                if hit:
                    break
                pair.append(np.array(s.out, np.int32)[skip:].sum(0))
            if len(pair) == 2:
                out.append(pair)
        return {"sums": np.array(out, np.int64).reshape(-1, 2, 2 * len(LEVELS) * len(FILLED))}

    return store.arrays("picture/windows-%s-%d" % (rec.key, fight["stage"]), make)["sums"]


def rate(sums, choice):
    """The rise without shots over the rise with them, or None when it doesn't rise with them."""
    with_, without = (float(total(sums[:, arm], choice).sum()) for arm in (0, 1))
    return without / with_ if with_ else None


def longest_flat(rows, choice, fps):
    up = np.flatnonzero(total(rows, choice) > 0)
    return float(np.diff([0, *up, len(rows)]).max()) / fps


def choose(windows, fights, fps):
    """The settings with the lowest rate on the search set, among those whose median longest flat stretch is at most 15 s (or
    among all, if none is). A tie goes to the shorter stretch."""
    tried = []
    sums = np.concatenate(windows)
    for level in LEVELS:
        for filled in FILLED:
            for weight in WEIGHTS:
                c = {"level": level, "filled": filled, "weight": weight}
                r = rate(sums, c)
                if r is not None:
                    tried.append({**c, "rate": r, "flat": float(np.median([longest_flat(f, c, fps) for f in fights]))})
    if not tried:
        return None
    steady = [t for t in tried if t["flat"] <= 15] or tried
    return min(steady, key=lambda t: (t["rate"], t["flat"]))


def measure(windows, wins, losses, choice, fps):
    """The three measures on held-out fights."""
    ends = [float(total(f, choice).sum()) for f in wins]
    return {
        "pixel_rate_without_shots": rate(np.concatenate(windows), choice),
        "pixel_losses_below": sum(float(total(f, choice).sum()) < min(ends) for f in losses),
        "pixel_longest_flat_s": float(np.median([longest_flat(f, choice, fps) for f in wins])),
    }


