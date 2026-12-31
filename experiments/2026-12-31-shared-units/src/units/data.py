"""What step 2 stored, as the measures take it: a network's `measure.Side` of a game or of half of one, the made-up networks of the teachers side by side, and the rows to fit and test a read-out on."""

from __future__ import annotations

import os

import numpy as np

from . import measure, plan


class Stored:
    """A game's rows. ``even``: the rows to choose units and to fit on; the others test; ``kept``: the rows that damage is measured on, among the odd starts."""

    def __init__(self, folder):
        self.folder = folder
        self.rows, self.labels, self.kept = (np.load(os.path.join(folder, name + ".npy")) for name in ("rows", "labels", "kept"))
        self.starts = self.rows[:, 0]
        self.even = self.starts % 2 == 0
        self._nets = {}

    def of(self, network):
        """{"last", "value", "channels"} of the network's outputs on every row."""
        if network not in self._nets:
            with np.load(os.path.join(self.folder, network + ".npz")) as z:
                self._nets[network] = {k: z[k] for k in z.files}
        return self._nets[network]

    def half(self, which):
        """bool per row: the lower half of the starts (0) or the upper (1). Each has even and odd starts."""
        starts = np.unique(self.starts)
        cut = starts[len(starts) // 2]
        return self.starts < cut if which == 0 else self.starts >= cut

    def pictures(self):
        return np.load(os.path.join(self.folder, "pictures.npy"), mmap_mode="r")


def side(last, head, stored, rows=None):
    """A `measure.Side` from a layer's outputs ``last`` on every row of ``stored``; ``rows``: bool, only these (a half)."""
    rows = np.ones(len(stored.rows), bool) if rows is None else rows
    kept = stored.kept[rows[stored.kept]]
    return measure.Side(last[stored.even & rows], last[kept], head[0], head[1], (last[rows] > 0).any(0))


def sides(network, head, stored):
    """{game: its side} of a network with one head for all its games."""
    return {g: side(s.of(network)["last"], head, s) for g, s in stored.items()}


def halves(network, head, stored):
    """{game: (the side of its lower half, of its upper half)}."""
    return {g: tuple(side(s.of(network)["last"], head, s, s.half(k)) for k in (0, 1)) for g, s in stored.items()}


def teacher_name(game):
    return "teacher-" + game


def made_up(stored, heads, silenced=False):
    """The teachers side by side: ({game: all their last layers on its rows, [n, 3 U]}, {game: (weights, shifts) that read only its own teacher}). ``heads``: {game: its teacher's `passes.head`}.
    ``silenced``: on a game's pictures the other teachers' units are 0."""
    games = list(stored)
    width = heads[games[0]][0].shape[1]
    last, read = {}, {}
    for i, g in enumerate(games):
        blocks = [stored[g].of(teacher_name(t))["last"].astype(np.float64) for t in games]
        if silenced:
            blocks = [b if t == g else np.zeros_like(b) for t, b in zip(games, blocks)]
        last[g] = np.concatenate(blocks, 1)
        weight = np.zeros((heads[g][0].shape[0], width * len(games)))
        weight[:, i * width : (i + 1) * width] = heads[g][0]
        read[g] = (weight, heads[g][1].copy())
    return last, read


def mixed(read, a, b, share):
    """Game b's head when its odds are read from a mix: ``share`` of game a's teacher, the rest its own."""
    return (share * read[a][0] + (1 - share) * read[b][0], share * read[a][1] + (1 - share) * read[b][1])


def pairs(games):
    return [(a, b) for a in games for b in games if a != b]
