"""The rule for a game that sets a ship back (plan.md, "The reward"): distance and scoring pay only at or past the furthest place reached in this game, and a stop of the stage pays a scoring step only once
this try at it has scored more often than the best one before. `Ground` takes one step after another, as training does; `paid` works the same out from a whole stored game, in another way, and
check_ground compares the two. A game without a place (`scoring.game.PLACE`) is paid as before. Numpy only: environment processes import it."""

from __future__ import annotations

import numpy as np

from hold import reward as H
from hold import versions
from scoring import game as G


class Ground:
    """``best``: the furthest place reached, None in a game that never sets a ship back. ``tried``: the scoring steps of this try at the stop that is on, paid or not. ``covered``: whether the last
    row was on ground already covered."""

    def __init__(self, row):
        self.best, self.tried, self.covered = row.get(G.PLACE), 0, False
        if self.best is not None and not row["playing"]:
            self.best = 0

    def look(self, row, moving):
        """(whether the stage moved onto new ground, whether this is ground already covered) of a step that ended on ``row``. ``moving``: whether the stage moved at all, for a game without a place."""
        if self.best is None:
            return moving, False
        if not row["playing"]:
            self.covered = False
            return False, False
        new, self.covered = row[G.PLACE] > self.best, row[G.PLACE] < self.best
        self.best = max(self.best, row[G.PLACE])
        return new, self.covered

    def counts(self, rose, stop, used):
        """Whether a step in which the score ``rose`` may be paid. ``stop``: whether it belongs to a stop, which has paid for ``used`` steps so far. In a game that never sets a ship back a stop has one
        try, and everything it scored was paid up to its limit, so this never says no before the limit does."""
        if not (rose and stop):
            return rose
        self.tried += 1
        return self.tried > used


def paid(table, fps):
    """(the frames of new ground, the scoring steps paid, whether it is ground already covered) of every step of a stored game with a place: `scoring.steps.Table`, one credit from its first row on."""
    play, place = table["playing"] > 0, table[G.PLACE]
    frames, lives, boss = table.frames, table["lives"], table["boss"]
    seen = np.where(play, place, 0)
    before = np.concatenate([[0], np.maximum.accumulate(seen)[:-1]])
    cleared = np.concatenate([[False], np.diff(table["stage"]) > 0])
    new, covered = play & (place > before) & (boss == 0), play & (place < before)
    new[0] = covered[0] = False
    skipped = covered & (lives > 0) & ~cleared
    rose = np.concatenate([[False], np.diff(table["score"]) > 0]) & play & (lives > 0)
    # The stops, over the steps that aren't set back.
    hold, stop, n = versions.make("hold", fps), np.full(len(table), -1), -1
    for t in np.flatnonzero(~skipped).tolist()[1:]:
        was = hold.held
        hold.step(int(frames[t]), moved=bool(new[t]), playing=bool(play[t]), lives=int(lives[t]), cleared=bool(cleared[t]))
        n += was is None and hold.held is not None
        if hold.held is not None or hold.ended is not None:
            stop[t] = n
    pays, tries = np.where(skipped, False, rose), np.cumsum(skipped)
    for s in range(n + 1):
        most = 0  # the scoring steps of the best try so far
        for k in np.unique(tries[stop == s]):
            at = np.flatnonzero((stop == s) & (tries == k) & rose)
            pays[at] = [most < i + 1 <= H.SCORED_MOST for i in range(len(at))]
            most = max(most, len(at))
    return np.where(new, frames, 0)[1:], pays[1:].astype(int), skipped[1:]
