"""`hold` on a stored game's table, the stops in it, and its boss fights."""

from __future__ import annotations

import dataclasses

import numpy as np

from scoring import candidates, steps

from . import reward

NEAR_S = 3.0
"""A stop that begins this soon after a bomb or a lost ship may come from it (plan.md, A3)."""
KILL_POINTS, KILL_S = 10_000, 12.0
"""plan.md, A5: a step of so many points, so soon before the clear, says the boss was killed."""

BOSS, BOMB, SHIP, STAGE = "boss", "bomb", "lost ship", "the stage itself"
NO_BOSS_BYTE = {"gunbird": 6}
"""{game: the stage in which its boss byte never rises} (lib/gthrl/README.md). A stop there never counts
as a boss's, and its boss isn't among `fights`."""


@dataclasses.dataclass
class Stop:
    """Rows ``begin`` to ``end`` of a table. ``held``, ``paid``, ``rest``: frames. ``how``: what
    ended it (`hold.reward`). ``boss``: whether one was up in it. ``after``: "bomb" or "lost ship"
    if one came within `NEAR_S` before it began, in the same credit (the later of the two), else None."""

    stage: int
    begin: int
    end: int
    held: int
    paid: int
    rest: int
    how: str
    boss: bool
    after: str

    @property
    def cause(self):
        return BOSS if self.boss else self.after or STAGE


def _events(table):
    """{row: "bomb" or "lost ship"}. A lost ship changes the bombs too, so it is the ship's."""
    lives, bombs = np.diff(table["lives"]), np.diff(table["bombs"])
    out = {int(t) + 1: BOMB for t in np.flatnonzero(bombs < 0)}
    out.update({int(t) + 1: SHIP for t in np.flatnonzero(lives < 0)})
    return out


def pay(table, credit, clocks, hold, fps):
    """(frames paid per step, frames paid as the rest per step, scoring steps paid (`reward.Scored`), [Stop])
    of a credit. Step k takes row first+k to the next, as in `candidates.counts`."""
    a, b = credit.first, credit.last
    moved, cleared = np.diff(clocks) > 0, np.diff(table["stage"]) > 0
    frames, playing, lives = table.frames, table["playing"], table["lives"]
    at, events = np.cumsum(frames), _events(table)
    paid, rest, scored, stops, begin = np.zeros(b - a), np.zeros(b - a), np.zeros(b - a), [], None
    pays, rose = reward.Scored(), np.diff(table["score"]) > 0

    def close(end, how, held):
        near = [t for t in events if a < t <= begin and at[begin] - at[t] <= NEAR_S * fps]
        inside = slice(begin - a - 1, end - a)
        stops.append(Stop(int(table["stage"][begin]), begin, end, int(held), int(paid[inside].sum()), int(rest[inside].sum()), how, bool(table["boss"][begin : end + 1].any()), events[max(near)] if near else None))

    for t in range(a + 1, b + 1):
        held = hold.held
        paid[t - a - 1], rest[t - a - 1] = hold.step(int(frames[t]), moved=bool(moved[t - 1]), playing=bool(playing[t]), lives=int(lives[t]), cleared=bool(cleared[t - 1]))
        scored[t - a - 1] = pays.step(bool(rose[t - 1]), playing=bool(playing[t]), lives=int(lives[t]), hold=hold)
        if held is None and hold.held is not None:
            begin = t
        if hold.ended:
            close(t, hold.ended, held)
            begin = None
    if begin is not None:
        close(b, reward.CUT, hold.held)
    return paid, rest, scored, stops


@dataclasses.dataclass
class Fight:
    """From the row on which a boss enters (its byte rises) to the stage clear or the game over."""

    stage: int
    begin: int
    end: int
    won: bool
    ships: int


def fights(table, credit):
    """The first fight of every stage of a credit that is seen to its end. A boss that enters on the
    step that takes the last ship isn't fought."""
    stage, boss = table["stage"], table["boss"]
    out = []
    enters = np.flatnonzero((boss[1:] > 0) & (boss[:-1] == 0)) + 1
    for s in np.unique(stage[credit.first : credit.last + 1]):
        mine = [int(t) for t in enters if credit.first < t <= credit.last and stage[t] == s and table["lives"][t] > 0]
        if not mine:
            continue
        t = mine[0]
        later = np.flatnonzero(stage[t : credit.last + 1] > s)
        if len(later):
            out.append(Fight(int(s), t, t + int(later[0]), True, int(table["lives"][t])))
        elif credit.ended:
            out.append(Fight(int(s), t, credit.last, False, int(table["lives"][t])))
    return out


def first_fight(table, credit):
    """The fight at the first boss, or None. A late start can begin inside it."""
    stage = int(table["stage"][credit.first])
    if table["boss"][credit.first] and stage == 0:
        later = np.flatnonzero(table["stage"][credit.first : credit.last + 1] > 0)
        end = credit.first + int(later[0]) if len(later) else credit.last
        return Fight(0, credit.first, end, bool(len(later)), int(table["lives"][credit.first]))
    return next((f for f in fights(table, credit) if f.stage == 0), None)


def seconds(table, fight, fps):
    """The fight's length in play."""
    now = slice(fight.begin + 1, fight.end + 1)
    return float(table.frames[now][table["playing"][now] > 0].sum() / fps)


def marked(table, fight, fps, points=KILL_POINTS):
    """Whether a step of the kill's points is where it should be: in the `KILL_S` before the clear
    of a fight that was won, anywhere in one that was lost."""
    credit = steps.Credit(fight.begin, fight.end, True, False)
    gained = candidates.counts(table, credit, steps.clock(table))["points"]
    at = np.cumsum(table.frames)[fight.begin + 1 : fight.end + 1]
    near = at[-1] - at <= KILL_S * fps if fight.won else np.ones(len(at), dtype=bool)
    return bool((gained[near] >= points).any())


def stretched(table, credit, fight, seconds_long, fps, frameskip, points=0):
    """(table, credit, fight) with a lost fight made longer by waiting: the row before its last is
    repeated, in play, with nothing moving or lost, until the fight lasts ``seconds_long``. ``points``: what
    each of the added steps scores."""
    if fight.won:
        raise ValueError("only a lost fight is made longer")
    p = fight.end - 1
    if p < fight.begin or not table["playing"][p] or not table["lives"][p]:
        raise ValueError("no row to wait on before the end of the fight")
    more = max(0, int(np.ceil((seconds_long - seconds(table, fight, fps)) * fps / frameskip - 1e-9)))
    put = lambda x, new: np.concatenate([x[: p + 1], new, x[p + 1 :]])  # noqa: E731
    score, rows = table.columns.index("score"), put(table.rows, np.repeat(table.rows[p : p + 1], more, 0))
    rows[p + 1 : p + 1 + more, score] += points * np.arange(1, more + 1)
    rows[p + 1 + more :, score] += points * more
    longer = steps.Table(table.columns, rows, put(table.frames, np.full(more, frameskip)), put(table.buttons, np.zeros(more, np.int64)), table.start)
    return longer, dataclasses.replace(credit, last=credit.last + more), dataclasses.replace(fight, end=fight.end + more)
