"""The scoring terms of plan.md's table: over a whole game at once (`streams`), and one step after another as training would count them (`Counter`)."""

from __future__ import annotations

import numpy as np

from hold import reward as H
from hold import versions
from scoring import steps

PER_UNIT, MOST_UNITS, STOP = 0.1, 5.0, 10.0
"""What a typical scoring step pays; the most typical steps' worth one step pays; what one stop of the stage pays at most."""
WINDOW, EVERY, WARM = 10_000, 1_000, 100
"""The running scale: the median of so many scoring steps, renewed so often, after so many."""
TODAY, LOG, TAPER, RUNNING = "today", "log", "log, tapered", "log, tapered, running"
NAMES = (TODAY, LOG, TAPER, RUNNING)


def units(points, m):
    """How many typical scoring steps a step of ``points`` is paid as."""
    d = np.maximum(np.asarray(points, float), 0.0)
    return np.minimum(MOST_UNITS, np.log2(1.0 + d / m))


def gains(score):
    """Points per step; a score that falls was reset, and pays nothing (`boss.reward` counts the rest as points, but a credit's score never falls)."""
    return np.maximum(np.diff(np.asarray(score, np.int64)), 0)


def stops_of(table, credit, fps):
    """The number of the stop that each step of the credit belongs to, -1 outside: `hold.reward.Scored`'s, the step that ends a stop included."""
    a, b = credit.first, credit.last
    moved, cleared = np.diff(steps.clock(table)) > 0, np.diff(table["stage"]) > 0
    hold, out, n = versions.make("hold", fps), np.full(b - a, -1), -1
    for t in range(a + 1, b + 1):
        was = hold.held
        hold.step(int(table.frames[t]), moved=bool(moved[t - 1]), playing=bool(table["playing"][t]), lives=int(table["lives"][t]), cleared=bool(cleared[t - 1]))
        if was is None and hold.held is not None:
            n += 1
        if hold.held is not None or hold.ended is not None:
            out[t - a - 1] = n
    return out


def limited(pay, stop, tapered):
    """``pay`` per step under the rule for a stop: cut off at `STOP`, or tapering towards it."""
    out = np.array(pay, float)
    for s in np.unique(stop[stop >= 0]):
        at = stop == s
        after = np.cumsum(out[at])
        before = after - out[at]
        out[at] = STOP * (np.exp(-before / STOP) - np.exp(-after / STOP)) if tapered else np.minimum(after, STOP) - np.minimum(before, STOP)
    return out


def paid_points(table, credit):
    """The points of each step that can be paid: in play, with a ship left."""
    a, b = credit.first, credit.last
    return np.where((table["playing"][a + 1 : b + 1] > 0) & (table["lives"][a + 1 : b + 1] > 0), gains(table["score"][a : b + 1]), 0)


def streams(points, stop, m, running):
    """{candidate: its pay per step}. ``running``: the running scale at each step (or one number)."""
    return {TODAY: limited(PER_UNIT * (points > 0), stop, False), LOG: limited(PER_UNIT * units(points, m), stop, False), TAPER: limited(PER_UNIT * units(points, m), stop, True), RUNNING: limited(PER_UNIT * units(points, running), stop, True)}


class Scale:
    """The running m. ``at(points)`` gives the scale that pays a step of so many points, and then takes the step in; the scale in use never knows the step it pays, except that before `WARM`
    scoring steps a step counts as typical, whatever it scored."""

    def __init__(self):
        self.seen, self.n, self.m = [], 0, None

    def at(self, points):
        if points <= 0:
            return self.m or 1.0
        now = self.m or float(points)
        self.seen.append(float(points))
        self.n += 1
        if self.n == WARM or self.n % EVERY == 0:
            self.seen = self.seen[-WINDOW:]
            self.m = float(np.median(self.seen))
        return now


class Counter:
    """One candidate, one step after another. ``step`` takes the points of the step, what holds after it, and the `hold.reward.Hold` that has just taken the same step."""

    def __init__(self, name, scale):
        self.name, self.scale, self.used = name, scale, 0.0

    def step(self, points, *, playing, lives, hold):
        points = points if points > 0 and playing and lives else 0
        m = self.scale.at(points) if isinstance(self.scale, Scale) else self.scale
        pay = PER_UNIT * (float(points > 0) if self.name == TODAY else float(min(MOST_UNITS, np.log2(1.0 + points / m))))
        on = hold.held is not None
        if on or hold.ended is not None:
            before, after = self.used, self.used + pay
            pay = STOP * (np.exp(-before / STOP) - np.exp(-after / STOP)) if self.name in (TAPER, RUNNING) else min(after, STOP) - min(before, STOP)
            self.used = after if on else 0.0
        else:
            self.used = 0.0
        return float(pay)


def fed(name, scale, table, credit, fps, *, every=1):
    """The `Counter`'s pay per decision over a table; ``every``: how many rows make one 4-frame window (2 for a decision every 2 frames, whose first decision then pays 0)."""
    c, hold, out = Counter(name, scale), versions.make("hold", fps), []
    idx = {k: i for i, k in enumerate(table.columns)}
    scroll = [i for k, i in idx.items() if k.startswith("scroll")]
    was = table.rows[credit.first].tolist()
    frames = 0
    for t in range(credit.first + 1, credit.last + 1):
        frames += int(table.frames[t])
        if (t - credit.first) % every:
            out.append(0.0)
            continue
        now = table.rows[t].tolist()
        in_play, lives = now[idx["playing"]] > 0, now[idx["lives"]]
        moved = in_play and not now[idx["boss"]] and any(now[i] != was[i] for i in scroll)
        hold.step(frames, moved=moved, playing=in_play, lives=lives, cleared=now[idx["stage"]] > was[idx["stage"]])
        out.append(c.step(now[idx["score"]] - was[idx["score"]], playing=in_play, lives=lives, hold=hold))
        was, frames = now, 0
    return np.array(out)


assert abs(PER_UNIT - 10 * H.SCORED) < 1e-12 and abs(STOP - 10 * H.SCORED * H.SCORED_MOST) < 1e-12  # today's, as `pays` scales it
