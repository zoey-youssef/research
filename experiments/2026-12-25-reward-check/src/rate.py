"""The same pay for the same play at another decision rate (plan.md, question 5)."""

from __future__ import annotations

from boss import reward

WINDOW = 4
"""Frames in which the reward counts, whatever the decision rate: the step of every run so far."""


class Windows:
    """`boss.reward.Counter` fed every `WINDOW` frames, counted from the game's first observation, while the agent decides more often. A decision inside a window pays nothing, the one that
    ends it pays the window's counts. ``over`` ends a window early, which then counts as a whole one: the rule as first written, which misses what moves in a game's last 2 frames. Without
    it (the rule that is proposed), the environment plays a window to its end even when the last ship is lost inside it, as a 4-frame step does."""

    def __init__(self, game, rules):
        self.counter = reward.Counter(game, rules)

    def begin(self, row, word):
        self.counter.begin(row, word)
        self.passed = 0

    def step(self, row, word, frames, over=False):
        """{count: number} or None inside a window."""
        self.passed += frames
        if self.passed > WINDOW:
            raise ValueError("a decision of %d frames doesn't fit a window of %d" % (frames, WINDOW))
        if self.passed < WINDOW and not over:
            return None
        self.passed = 0
        return self.counter.step(row, word, WINDOW)


def discount(per_window, frames):
    """The discount of a decision of ``frames`` frames that is ``per_window`` over a window."""
    return per_window ** (frames / WINDOW)
