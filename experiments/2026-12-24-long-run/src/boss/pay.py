"""What this experiment pays for the bosses (plan.md, "The reward"): which step says that a boss was killed, and what is still paid once one was outlasted.
`Rules` is used step by step in training (`boss.reward.Counter`) and over a whole table in the measures (`counts`); check_pay compares the two. `hold` and
`scoring` are copies that this doesn't change. Numpy only: environment processes import it."""

from __future__ import annotations

import dataclasses
from typing import Optional

import numpy as np

from hold import stops, versions
from scoring import candidates, steps

from . import settings

ENDED = {"gunbird": 0x7908, "toy": 34}
"""{game: where its work RAM has the word that changes when a boss is finished, killed or gone at its time limit}. Gunbird's changes one frame after a kill's
points, was right on 306 stage-1 fights that ended in a clear (219 kills) and 141 lost ones, and stays as it is when two parts of the boss pay 12,000 together
(plan.md, "The kill's sign"). What it is for the game isn't known. The reward and the measures read it, never the policy."""


def ended_word(game, memory):
    at = ENDED[game.name]
    return int.from_bytes(memory[at : at + 2], "little")


@dataclasses.dataclass(frozen=True)
class Rules:
    """``sign``: a step of a kill's points is a kill only if the word at `ENDED` changes on it or on the next step. ``within_s``: how long before the clear a kill's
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


def fights(table, credit):
    """The bosses' fights of a credit in order, that of a late start, which begins inside it, included."""
    first = stops.first_fight(table, credit)
    return ([] if first is None else [first]) + [f for f in stops.fights(table, credit) if first is None or f.stage != first.stage]


def kill_steps(table, words, fight, fps, rules=NOW):
    """The rows of a fight whose step says that its boss was killed. ``words``: `ended_word` per row (unused without ``rules.sign``). A fight that was lost can have one too: the last ship can go after it."""
    gained = candidates.counts(table, steps.Credit(fight.begin, fight.end, True, False), steps.clock(table))["points"]
    at, out = np.cumsum(table.frames), []
    for t in range(fight.begin + 1, fight.end + 1):
        signed = not rules.sign or any(words[k] != words[k - 1] for k in (t, t + 1) if k <= fight.end)
        near = rules.within_s is None or at[fight.end] - at[t] <= rules.within_s * fps
        if gained[t - fight.begin - 1] >= stops.KILL_POINTS and signed and near:
            out.append(t)
    return out


def counts(table, words, credit, clocks, fps, rules=NOW):
    """`hold.versions.counts` with ``rules``: `versions.UNKILLED` by them, and what is no longer paid 0 in `SHUT` and counted under "shut:<name>"."""
    out = versions.counts(table, credit, clocks, fps)
    from_, out[versions.UNKILLED] = len(out["scroll"]), np.zeros(len(out["scroll"]))
    for f in fights(table, credit):
        if f.won and not kill_steps(table, words, f, fps, rules):
            at = f.end - credit.first - 1
            if f.stage == 0:
                out[versions.UNKILLED][at] = 1
            if rules.shut and f.stage in rules.stages:
                from_ = min(from_, at)
    for name in SHUT:
        whole, out[name] = out[name], out[name].copy()
        out[name][from_:] = 0
        out["shut:" + name] = whole - out[name]
    return out
