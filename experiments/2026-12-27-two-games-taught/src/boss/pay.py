"""What this experiment pays for the bosses (plan.md, "The reward"): which step says that a boss was killed, and what is still paid once one was outlasted.
`Rules` is used step by step in training (`boss.reward.Counter`). Numpy only: environment processes import it."""

from __future__ import annotations

import dataclasses
from typing import Optional

from hold import stops, versions

from . import settings


def ended_word(game, memory):
    """The word of `scoring.game.Game.ended`: it changes when a boss is finished, killed or gone at its time limit. 0 in a game for which none is known. The reward and the measures read it, never the policy."""
    return 0 if game.ended is None else int.from_bytes(memory[game.ended : game.ended + 2], "little")


@dataclasses.dataclass(frozen=True)
class Rules:
    """``sign``: a step of a kill's points is a kill only if the word of `ended_word` changes on it or on the next step. ``within_s``: how long before the clear a kill's
    step may be; None: at any time with the boss up. ``stages``: the stages (from 0) whose boss must be killed for the clear to pay; any other clear pays the stage bonus.
    ``shut``: after a boss of ``stages`` was outlasted, that clear's own step included, nothing but lost ships and the game over counts until the game ends."""

    sign: bool
    within_s: Optional[float]
    stages: tuple
    shut: bool


BEFORE = Rules(sign=False, within_s=stops.KILL_S, stages=(), shut=False)
"""2026-12-24-boss-longer's."""
NOW = Rules(sign=True, within_s=None, stages=settings.KILL_STAGES, shut=True)

SHUT = ("scroll", "stage", versions.SCORED)
"""The counts that stop once a boss was outlasted."""
