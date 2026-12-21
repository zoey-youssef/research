"""A game as a table with one row per agent step, the scroll clock on it, and its credits.

Row 0 is the first observation; row t is the state after step t. ``frames[t]`` is how many frames
passed to reach it (row 0: since the start state), ``buttons[t]`` every button held on them.
"""

from __future__ import annotations

import dataclasses

import numpy as np


class Table:
    def __init__(self, columns, rows, frames, buttons, start):
        self.columns = list(columns)
        self.rows = np.asarray(rows, dtype=np.int64).reshape(-1, len(self.columns))
        self.frames = np.asarray(frames, dtype=np.int64)
        self.buttons = np.asarray(buttons, dtype=np.int64)
        self.start = np.asarray(start, dtype=np.int64)
        if not (len(self.rows) == len(self.frames) == len(self.buttons) > 0) or self.start.shape != (len(self.columns),):
            raise ValueError("a table's parts have different lengths")

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, name):
        return self.rows[:, self.columns.index(name)]

    def fields(self):
        return {c: self.rows[:, i] for i, c in enumerate(self.columns)}

    def save(self, path):
        with open(path, "wb") as f:
            np.savez_compressed(f, columns=np.array(self.columns), rows=self.rows, frames=self.frames, buttons=self.buttons, start=self.start)

    @staticmethod
    def load(path):
        with np.load(path, allow_pickle=False) as z:
            return Table([str(c) for c in z["columns"]], z["rows"], z["frames"], z["buttons"], z["start"])


def clock(table, *, scroll=True):
    """The clock after each row: frames in play with no boss up, and with ``scroll`` only those of
    steps on which the stage moved (`gthrl.distance.ScrollClock`; without: its `StageClock`)."""
    counts = (table["playing"] > 0) & (table["boss"] == 0)
    if scroll:
        s = table.rows[:, [i for i, c in enumerate(table.columns) if c.startswith("scroll")]]
        moved = np.ones(len(table), dtype=bool)
        moved[1:] = (s[1:] != s[:-1]).any(1)
        counts = counts & moved
    return np.cumsum(np.where(counts, table.frames, 0))


@dataclasses.dataclass
class Credit:
    """Rows ``first`` to ``last`` of a table: from having ships to losing the last one.
    ``whole``: it starts at a new game's first observation and ends at game over."""

    first: int
    last: int
    ended: bool
    whole: bool


def is_new_game(row, columns, ships):
    at = dict(zip(columns, row.tolist()))
    return at["playing"] == 1 and at["lives"] == ships and at["score"] == 0 and at["stage"] == 0


def credits(table, ships):
    """Every credit of the table, the cut-off ones included."""
    lives = table["lives"]
    out, first = [], None
    fresh = is_new_game(table.start, table.columns, ships)
    for t in range(len(table)):
        if first is None:
            if lives[t] > 0:
                first = t
        elif lives[t] == 0:
            out.append(Credit(first, t, True, fresh and first == 0))
            first = None
    if first is not None and first < len(table) - 1:
        out.append(Credit(first, len(table) - 1, False, False))
    return out


def ship_clocks(table, credit, clocks, start=None):
    """The clock at which each ship held at row ``start`` (default: the credit's first), or gained
    after it, was lost, in order; ships still there at the end get the last clock."""
    lives = table["lives"][(credit.first if start is None else start) : credit.last + 1]
    at = clocks[(credit.first if start is None else start) : credit.last + 1]
    lost = []
    change = np.diff(lives)
    for t in np.flatnonzero(change < 0):
        lost += [int(at[t + 1])] * int(-change[t])
    total = int(lives[0] + change[change > 0].sum())
    return lost + [int(at[-1])] * (total - len(lost))


def progress(table, credit, clocks, start=None):
    """{"distance": the mean of `ship_clocks`, "reach": the clock at the credit's end}, from row
    ``start`` on: the progress still to come there."""
    ships = ship_clocks(table, credit, clocks, start)
    zero = 0 if start is None else int(clocks[start])
    return {"distance": sum(ships) / len(ships) - zero, "reach": int(clocks[credit.last]) - zero}


def place(clocks, credit, at):
    """The credit's first row with the clock at ``at`` or past it, or None."""
    t = credit.first + int(np.searchsorted(clocks[credit.first : credit.last + 1], at))
    return t if t < credit.last else None


def first_boss(table, credit):
    """The row on which the credit's first boss enters, or None."""
    boss = table["boss"][credit.first : credit.last + 1]
    up = np.flatnonzero((boss[1:] > 0) & (boss[:-1] == 0))
    return credit.first + 1 + int(up[0]) if len(up) else None


def stage_position(table, clocks, ships):
    """Per row, the clock since its stage began, or -1 where the table doesn't show that start."""
    stage = table["stage"]
    out = np.full(len(table), -1, dtype=np.int64)
    base = 0 if is_new_game(table.start, table.columns, ships) else None
    for t in range(len(table)):
        if t and stage[t] != stage[t - 1]:
            base = int(clocks[t]) if stage[t] == stage[t - 1] + 1 else None
        if base is not None:
            out[t] = clocks[t] - base
    return out


def join(tables):
    """Joins recordings that follow one another (each starts with the state the one before it
    ended in) into one table each. ``tables`` in the order they were made."""
    out = []
    for t in tables:
        if out and np.array_equal(out[-1].rows[-1], t.start) and not np.array_equal(out[-1].rows[-1], out[-1].start):
            p = out.pop()
            t = Table(p.columns, np.concatenate([p.rows, t.rows]), np.concatenate([p.frames, t.frames]), np.concatenate([p.buttons, t.buttons]), p.start)
        out.append(t)
    return out
