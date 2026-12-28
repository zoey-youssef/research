"""Whether a game reached the boss's last form, found by a picture while the game is played (plan.md, "Success criteria"). From
2026-12-22-boss-practice's analysis/aim.py. The policy doesn't see any of it."""

from __future__ import annotations

import numpy as np

from . import progress, settings

FIGHT, EVERY, AFTER_STEPS, ALIKE, NEED = 17, 5, 110, 0.55, 2
"""The state byte from a few seconds into the fight to its end; one step in so many is looked at; the explosion and the scene after a won fight,
which aren't the fight; how alike the picture and the template must be; on how many looks it must be there."""
TOY_AFTER = 100
"""The made-up game has no last form: its boss counts as in it once it has been up for so many frames."""


def template(path):
    """The last form's trunk, 80 x 120 pixels, grey, as every fourth pixel. Raises ValueError for another picture."""
    got = progress.sha256(path)
    if got != settings.FORM_SHA256:
        raise ValueError("%s has SHA-256 %s, not the recorded %s" % (path, got, settings.FORM_SHA256))
    t = np.load(path)[::4, ::4].astype(float)
    return (t - t.mean()) / t.std()


def alike(frame, t):
    """The best match of the template ``t`` near the middle of an upright picture, -1 to 1."""
    f, best = np.rot90(frame, 1).astype(float).mean(2), -1.0
    for down in range(-30, 41, 2):
        for right in range(-58, 86, 2):
            q = f[30 + down : 150 + down : 4, 58 + right : 138 + right : 4]
            if q.shape == t.shape and q.std() > 1:
                best = max(best, float((q * t).mean() / q.std()))
    return best


class Finder:
    """``path``: the template's file; None for the made-up game."""

    def __init__(self, path):
        self.t = None if path is None else template(path)
        self.found, self.up = [], 0

    def look(self, step, row, core):
        """After every step, 0 the first observation. It stops looking once the form is found."""
        self.up = self.up + 1 if row["boss"] else 0
        if len(self.found) >= NEED or step % EVERY or not (row["playing"] and row["boss"]):
            return
        if self.t is None:
            if self.up * 4 >= TOY_AFTER:
                self.found.append(step)
        elif row["state"] == FIGHT and alike(core.native_frame(), self.t) > ALIKE:
            self.found.append(step)

    def reached(self, steps, cleared):
        """Over a finished game of ``steps`` steps."""
        last = steps + 1 - (AFTER_STEPS if cleared and self.t is not None else 0)
        return sum(s < last for s in self.found) >= NEED
