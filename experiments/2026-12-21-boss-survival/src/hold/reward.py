"""The reward for staying alive while the stage stands still (plan.md, "The reward"). `Hold` takes
one agent step after another, so that training and the scoring of stored games run the same code.
Everything is in frames; `UNIT` of them pay 1, as frames of scroll do."""

from __future__ import annotations

import dataclasses
from typing import Optional

from scoring import candidates

UNIT = candidates.SCROLL_UNIT
MOVED_ON = 120
"""Frames the clock must run, without a still step between them, for a stop to end."""
SHORT_S = 10.0
"""A stop shorter than this gets no rest."""
LIMIT_S = 120.0

CLEARED, MOVED, OVER, CUT = "stage clear", "the stage moved on", "game over", "the recording ends"


@dataclasses.dataclass
class Hold:
    """``limit``: the most frames one stop pays, None for no limit. ``rest``: whether what is left of
    it is paid when the stop ends. ``short``: the frames a stop must have held for that.

    ``held``: the frames in play with the stage still in the stop that is on, None between stops. A
    late start carries on a recorded stop by setting it. ``ended``: how the step before ended a stop,
    or None."""

    limit: Optional[int]
    rest: bool
    short: float
    held: Optional[int] = None
    moving: int = 0
    ended: Optional[str] = None

    @staticmethod
    def of(fps, *, limit_s=LIMIT_S, rest=True):
        if rest and limit_s is None:
            raise ValueError("without a limit there is no rest")
        return Hold(None if limit_s is None else int(round(limit_s * fps)), rest, SHORT_S * fps)

    def step(self, frames, *, moved, playing, lives, cleared):
        """(frames paid for this step, frames paid as the rest). ``frames``: how many the step took;
        ``moved``: whether the progress clock ran on it; ``playing`` and ``lives``: after it;
        ``cleared``: whether the stage count rose on it, or the game was cleared."""
        self.ended = None
        if not lives:
            if self.held is not None:
                self._end(OVER)  # what is left is lost
            return 0, 0
        if cleared:
            return 0, self._end(CLEARED) if self.held is not None else 0
        if not playing:
            return 0, 0
        if moved:
            if self.held is not None:
                self.moving += frames
                if self.moving >= MOVED_ON:
                    return 0, self._end(MOVED)
            return 0, 0
        self.moving = 0
        before = self.held or 0
        self.held = before + frames
        return (frames if self.limit is None else max(0, min(frames, self.limit - before))), 0

    def _end(self, how):
        held, self.held, self.moving, self.ended = self.held, None, 0, how
        return max(0, self.limit - held) if self.rest and held >= self.short else 0
