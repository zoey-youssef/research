"""Ships lost, time and distance of single games, sums over games, and ranges by drawing whole games. Numpy only."""

from __future__ import annotations

import numpy as np

from .game import COLUMNS, FPS, HIGH, PLAYS

DRAWS = 2000
C = {c: i for i, c in enumerate(COLUMNS)}
BOMB_LAG = 2
"""A bomb that falls out of the count belongs to a press on that step or so many before it (the long run's `boss.measures.bombs`)."""


def columns(rows):
    return {c: rows[:, i].astype(np.int64) for c, i in C.items()}


def fight(c):
    """(first, last) row of the first stage's boss fight: from the boss's entrance with a ship left to the first row of the next stage, or to the last row. None without one."""
    enters = np.flatnonzero((c["boss"][1:] > 0) & (c["boss"][:-1] == 0) & (c["stage"][1:] == 0) & (c["lives"][1:] > 0)) + 1
    if not len(enters):
        return None
    later = np.flatnonzero(c["stage"] > 0)
    return int(enters[0]), int(later[0]) if len(later) else len(c["stage"]) - 1


def drops(c):
    """The rows on which a bomb was dropped, and those on which one went without a lost ship or a press: touching an enemy takes one."""
    fell = np.flatnonzero((np.diff(c["bombs"]) < 0) & (np.diff(c["lives"]) == 0) & (c["lives"][1:] > 0)) + 1
    pressed = np.array([c["bomb"][max(1, t - BOMB_LAG) : t + 1].any() for t in fell], bool)
    return fell[pressed], fell[~pressed]


def part(c, inside):
    """{"lost", "minutes"} over the rows ``inside``: ships lost on them, and their time in play."""
    lost = np.concatenate([[0], np.maximum(0, -np.diff(c["lives"]))])
    return {"lost": int(lost[inside].sum()), "minutes": float(c["frames"][inside & (c["playing"] > 0)].sum()) / FPS / 60}


def full_game(rows):
    """What one full game shows: the way to the first boss, its fight, and the second stage alone, each as `part`, and more."""
    c, n = columns(rows), len(rows)
    f, t = fight(c), np.arange(n)
    begin, end = f if f else (n, n)
    dropped, touched = drops(c)
    past = bool(f and c["stage"][-1] > 0)
    in_fight = (t > begin) & (t <= end)
    in_play_there = (c["stage"] == 0) & (c["boss"] > 0) & (c["playing"] > 0)  # the long run counts a bomb on the very step on which the boss comes
    return {
        "way": part(c, t <= begin), "boss": part(c, in_fight), "two": part(c, (t > end) & (c["stage"] == 1)), "at_boss": f is not None, "past": past, "stage": int(c["stage"].max()), "score": int(c["score"][-1]), "length": n - 1,
        "dropped": len(dropped), "dropped_at_boss": int(((t >= begin) & in_play_there)[dropped].sum()), "touched": len(touched), "touched_with_power": int((c["power"][touched - 1] > 0).sum()), "bomb_steps": int(c["bomb"].sum()),
        "ships_left": int(c["lives"][end]) if past else None, "bombs_left": int(c["bombs"][end]) if past else None, "first_lost": first_lost(c, 0),
        "clean": past and not part(c, in_fight)["lost"] and not ((t >= begin) & in_play_there)[dropped].any(), "bombs_at_boss": int(c["bombs"][begin]) if f else None, "touched_at_boss": int(in_fight[touched].sum()),
    }


def first_lost(c, begin):
    """Seconds in play from row ``begin`` until the first ship is lost; None if none is."""
    lost = np.flatnonzero(np.diff(c["lives"][begin:]) < 0)
    now = c["frames"] * (c["playing"] > 0)
    return float(now[begin + 1 : begin + 2 + lost[0]].sum() / FPS) if len(lost) else None


def stage_two(rows):
    """What one game from the beginning of stage 2 shows."""
    c = columns(rows)
    dropped, touched = drops(c)
    boss = np.flatnonzero(c["boss"] * (c["stage"] == c["stage"][0]))
    everything = np.ones(len(rows), bool)
    return {
        "two": part(c, everything), "two_way": part(c, np.arange(len(rows)) <= (boss[0] if len(boss) else len(rows))), "boss": bool(len(boss)), "over": bool(c["lives"][-1] == 0), "dropped": len(dropped), "touched": len(touched),
        "touched_with_power": int((c["power"][touched - 1] > 0).sum()), "bomb_steps": int(c["bomb"].sum()), "first_lost": first_lost(c, 0), "score": int(c["score"][-1] - c["score"][0]), "length": len(rows) - 1, "start": {k: int(c[k][0]) for k in ("lives", "bombs", "power")},
    }


def steerable(c):
    """bool per row: a ship that can be steered is on the picture."""
    return (c["playing"] > 0) & (c["lives"] > 0) & (c["state"] == PLAYS) & (c["y"] >= 0) & (c["y"] <= HIGH)


# Ranges.


def draws(n, seed=0, times=DRAWS):
    """[1 + times, n]: how often each game counts: once in the first row, then as drawn with replacement."""
    rng = np.random.default_rng(seed)
    return np.concatenate([np.ones((1, n)), rng.multinomial(n, np.full(n, 1 / n), size=times)])


def rate(parts, w):
    """Ships lost per minute [draws] over games' `part`s."""
    lost, minutes = (np.array([p[k] for p in parts], float) for k in ("lost", "minutes"))
    with np.errstate(divide="ignore", invalid="ignore"):
        return (w @ lost) / (w @ minutes)


def share(flags, w):
    return (w @ np.array(flags, float)) / w.sum(1)


def bounds(x):
    """The middle 95% of the draws."""
    x = np.asarray(x)[1:]
    x = x[~np.isnan(x)]
    with np.errstate(invalid="ignore"):  # a draw without a lost ship to divide by is infinite
        return tuple(float(v) for v in np.percentile(x, [2.5, 97.5])) if len(x) else (float("nan"),) * 2


def ratio(a, b):
    with np.errstate(divide="ignore", invalid="ignore"):
        return a / b


SHARE_MARK, RATE_MARK = 0.15, 1.5


def more(a, b):
    """Whether the rate ``a`` is counted as higher than ``b``: at least `RATE_MARK` times, and the range stays above 1."""
    r = ratio(a, b)
    return bool(r[0] >= RATE_MARK and bounds(r)[0] > 1)


def without_bombs(past_with, past_without, rate_without, start_without):
    """The reading of measurement 1, from [draws]."""
    if past_with[0] - past_without[0] < SHARE_MARK and rate_without[0] <= start_without[0] / 2:
        return "Doesn't need bombs"
    return "Carried by bombs" if past_without[0] < past_with[0] / 2 else "Partly"


def why_two(two_without, way_without, two_natural, two_with):
    """The reading of measurement 3, from rates [draws]."""
    if more(two_without, way_without):
        return "Stage 2 itself"
    return "What it arrives with" if more(two_natural, two_with) else "Neither shown"


def median(values, most):
    """The median of values of which None means longer than was seen; None if that is the median. ``most``: only to say so."""
    x = sorted(most if v is None else v for v in values)
    m = x[(len(x) - 1) // 2] if x else None
    return None if m == most else m
