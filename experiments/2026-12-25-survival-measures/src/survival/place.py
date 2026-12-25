"""Where the ship sits during a boss fight, whether games share a path, and whether it moves out of the way of balls (plan.md, "The ship's place"). Numpy only.

A fight is a dict of arrays, one entry per step: ``t`` (seconds since the boss came, in play), ``xy`` [n, 2], ``ok`` (a ship that can be steered), ``quiet`` (`ok`, with no bomb going off and not
just after a new ship), ``hit`` (the step on which the ship was hit), ``shots`` (1 on a new press), ``gain`` (points), ``across`` (the boss's middle), ``line`` (whether a shot straight up would meet
the boss), and ``balls``: a list of [k, 2]. ``who``: the number of the snapshot that played it."""

from __future__ import annotations

import numpy as np

from . import count
from .game import COLUMNS, FPS, HIGH, PLAYS, WIDE

CELL, SQUARE, FINE = 16, 48, 4
SECONDS = 120
NEAR, CLOSE, AHEAD = 48.0, 12.0, 8
BOMB_STEPS = SHIP_STEPS = 32
"""So many steps after a bomb, and after a new ship can be steered, don't count: nothing can hit it."""
DONORS = 8
"""At most so many borrowed paths per moment."""
PATH_MARK, PLACE_MARK, CLOSE_MARK = 24.0, 0.5, 0.8


def of_game(rows, balls, boss, who=0):
    """The fight of a full game as `game.play` kept it, played by the snapshot number ``who``; None without one."""
    c = count.columns(rows)
    f = count.fight(c)
    if f is None:
        return None
    a, b = f
    n = b - a + 1
    s = slice(a, b + 1)
    ok = count.steerable(c) & (c["boss"] > 0) & (c["stage"] == 0)
    quiet = ok.copy()
    for t in count.drops(c)[0]:
        quiet[max(0, t - count.BOMB_LAG) : t + BOMB_STEPS] = False
    for t in np.flatnonzero((c["state"][1:] == PLAYS) & (c["state"][:-1] != PLAYS)) + 1:
        if t > a:
            quiet[t : t + SHIP_STEPS] = False
    hit = np.concatenate([[False], (c["state"][:-1] == PLAYS) & (c["state"][1:] != PLAYS) & (c["lives"][:-1] > 0)])
    for t in np.flatnonzero(hit):  # the scenes change the state too, without a lost ship
        hit[t] = (c["lives"][t : t + 25] < c["lives"][t - 1]).any()
    at = [[] for _ in range(n)]
    for t, x, y in balls:
        if a <= t <= b:
            at[int(t) - a].append((x, y))
    across, line = np.full(n, np.nan), np.zeros(n)
    for t, x, inside in boss:
        if a <= t <= b:
            across[int(t) - a], line[int(t) - a] = x, inside
    passed = np.where(c["playing"][s] > 0, c["frames"][s], 0)
    passed[0] = 0
    return {
        "who": who, "t": np.cumsum(passed) / FPS, "xy": np.stack([c["x"][s], c["y"][s]], 1).astype(float), "ok": ok[s], "quiet": quiet[s], "hit": hit[s], "across": across, "line": line,
        "shots": np.concatenate([[0], np.diff(c["shot"]) > 0])[s].astype(int), "gain": np.concatenate([[0], np.diff(c["score"])])[s], "balls": [np.array(x, float).reshape(-1, 2) for x in at],
    }


# How spread out.


def heat(fights, fine=FINE):
    """[games, down, across]: steps in squares of ``fine`` pixels."""
    out = np.zeros((len(fights), HIGH // fine, WIDE // fine))
    for g, f in enumerate(fights):
        x, y = np.clip(f["xy"][f["ok"]], 0, (WIDE - 1, HIGH - 1)).astype(int).T // fine
        np.add.at(out[g], (y, x), 1)
    return out


def best_square(h, side=SQUARE // FINE):
    """(the largest share of the time in one square, its corner (across, down) in pixels) of heats [..., down, across]."""
    s = np.pad(h, [(0, 0)] * (h.ndim - 2) + [(1, 0), (1, 0)]).cumsum(-1).cumsum(-2)
    sums = s[..., side:, side:] - s[..., :-side, side:] - s[..., side:, :-side] + s[..., :-side, :-side]
    flat = sums.reshape(*sums.shape[:-2], -1)
    k = flat.argmax(-1)
    return flat.max(-1) / np.maximum(h.sum((-1, -2)), 1), np.stack(np.unravel_index(k, sums.shape[-2:])[::-1], -1) * FINE


def spread(fights, w):
    """{"square": [draws], "square_each": the same with a square of its own for every snapshot, "corner", "five": the five commonest squares' share [draws], "used": squares that would be used if all were used alike}."""
    h = heat(fights)
    k = CELL // FINE
    coarse = h.reshape(len(h), HIGH // CELL, k, WIDE // CELL, k).sum((2, 4)).reshape(len(h), -1)
    square, five = np.empty(len(w)), np.empty(len(w))
    for i in range(0, len(w), 100):
        some = np.tensordot(w[i : i + 100], h, 1)
        square[i : i + 100], corner = best_square(some)
        if i == 0:
            first = corner[0]
        cells = np.sort(w[i : i + 100] @ coarse, 1)
        five[i : i + 100] = cells[:, -5:].sum(1) / np.maximum(cells.sum(1), 1)
    each = np.zeros(len(w))
    for k in sorted({f["who"] for f in fights}):  # the best square of every snapshot by itself
        mine = [g for g, f in enumerate(fights) if f["who"] == k]
        for i in range(0, len(w), 100):
            some = np.tensordot(w[i : i + 100, mine], h[mine], 1)
            each[i : i + 100] += best_square(some)[0] * some.sum((1, 2))
    each /= np.maximum(w @ h.sum((1, 2)), 1)
    p = coarse.sum(0) / max(coarse.sum(), 1)
    return {"square": square, "square_each": each, "corner": [int(v) for v in first], "five": five, "used": float(np.exp(-(p[p > 0] * np.log(p[p > 0])).sum()))}


# One path?


def by_second(fights):
    """[games, SECONDS, 2]: the ship's place at each second of the fight; nan without a ship to steer."""
    out = np.full((len(fights), SECONDS, 2), np.nan)
    for g, f in enumerate(fights):
        for s in range(SECONDS):
            k = int(np.searchsorted(f["t"], s + 1))
            if k < len(f["t"]) and f["ok"][k]:
                out[g, s] = f["xy"][k]
    return out


def paths(fights, w, seed=0):
    """{"same": the median distance between two games' ships at the same second [draws], "each": the same for two games of one snapshot, "other": for all at unrelated seconds}."""
    p, n = by_second(fights), len(fights)
    rng = np.random.default_rng(seed)
    mixed = p.copy()
    for g in range(n):  # each game's seconds in another order, among those with a ship
        there = np.flatnonzero(np.isfinite(p[g, :, 0]))
        mixed[g, there] = p[g, rng.permutation(there)]
    out = {}
    who = np.array([f["who"] for f in fights])
    for name, q in (("same", p), ("each", p), ("other", mixed)):
        bins = np.zeros((n, n, 420))
        for g in range(n):
            d = np.hypot(*np.moveaxis(p[g] - q, -1, 0))
            a, s = np.nonzero(np.isfinite(d))
            keep = (a != g) & ((who[a] == who[g]) | (name != "each"))
            np.add.at(bins[g], (a[keep], np.minimum(d[a, s][keep], 419).astype(int)), 1)
        got = np.stack([np.einsum("i,ijk,j->k", v, bins, v, optimize=True) for v in w])
        total = np.cumsum(got, 1)
        out[name] = np.where(total[:, -1] > 0, (total >= total[:, -1:] / 2).argmax(1) + 0.5, np.nan)
    return out


# Out of the way?


def ahead(f):
    """[n, AHEAD + 1, 2]: where the ship is in each of the next steps; nan from the step on which it can't be steered any more."""
    n = len(f["t"])
    out = np.full((n, AHEAD + 1, 2), np.nan)
    alive = np.ones(n, bool)
    for k in range(AHEAD + 1):
        i = np.arange(n - k)
        there = np.zeros(n, bool)
        there[i] = f["ok"][i + k]
        alive &= there
        out[alive, k] = f["xy"][np.flatnonzero(alive) + k]
    return out


def closest(path, balls):
    """The least distance from a path [steps, 2] to the balls of its steps (a list); inf without any. A step that is nan doesn't count."""
    best = np.inf
    for p, b in zip(path, balls):
        if len(b) and np.isfinite(p[0]):
            best = min(best, float(np.hypot(*(b - p).T).min()))
    return best


def out_of_the_way(fights, seed=0):
    """Per game [n, 6]: (moments with a ball near that could be matched, those in which one came close, the same share if the ship had moved as from the same place without one, pixels moved
    in the next steps, the same without a ball near, moments with a ball near at all)."""
    rng = np.random.default_rng(seed)
    donors, near, after = {}, [], [ahead(f) for f in fights]
    for g, f in enumerate(fights):
        xy = f["xy"]
        move = np.sign(np.diff(xy, axis=0, prepend=xy[:1])).astype(int)
        far = np.array([np.hypot(*(b - p).T).min() if len(b) else np.inf for b, p in zip(f["balls"], xy)])
        known = np.concatenate([[False], f["quiet"][:-1]]) & f["quiet"]
        for i in np.flatnonzero(known[: len(xy) - AHEAD]):
            key = (*(xy[i] // CELL).astype(int), *move[i])
            if far[i] <= NEAR:
                near.append((g, i, key))
            elif np.isfinite(after[g][i, -1, 0]):
                donors.setdefault(key, []).append((g, i))
    donors = {k: np.array(v) for k, v in donors.items()}
    length = lambda p: float(np.nansum(np.hypot(*np.moveaxis(np.diff(p, axis=0), -1, 0))))  # noqa: E731
    out = np.zeros((len(fights), 6))
    for g, i, key in near:
        out[g, 5] += 1
        have = donors.get(key, np.zeros((0, 2), int))
        have = have[have[:, 0] != g]
        if not len(have):
            continue
        pick = have[rng.permutation(len(have))[:DONORS]]
        f, here = fights[g], after[g][i]
        balls = f["balls"][i + 1 : i + 1 + AHEAD]
        close = closest(here[1:], balls) <= CLOSE or f["hit"][i + 1 : i + 1 + AHEAD].any()  # a hit counts as close, whatever hit it
        borrowed = [here[0] + after[a][b] - after[a][b, 0] for a, b in pick]
        borrowed = [np.clip(p, (10, 48), (213, 288)) for p in borrowed]  # where the ship can fly
        out[g, :5] += (1, close, np.mean([closest(p[1:], balls) <= CLOSE for p in borrowed]), length(here), np.mean([length(p) for p in borrowed]))
    return out


# All of it.


def facts(fights, w):
    """Every number of the ship's place over the ``fights`` of some games, as [draws] where it has a range. ``w``: `count.draws` of as many."""
    way, s, p = out_of_the_way(fights), spread(fights, w), paths(fights, w)
    total = lambda get: np.array([float(np.sum(get(f))) for f in fights])  # noqa: E731
    steps = total(lambda f: f["ok"])
    div = lambda a, b: count.ratio(w @ a, w @ b)  # noqa: E731
    there = lambda f: f["ok"] & np.isfinite(f["across"])  # noqa: E731
    line = lambda f: there(f) & (f["line"] > 0)  # noqa: E731
    return {
        "games": len(fights), "square": s["square"], "corner": s["corner"], "five": s["five"], "used": s["used"], "square_each": s["square_each"], "same": p["same"], "each": p["each"], "other": p["other"],
        "across": div(total(lambda f: np.abs(f["xy"][:, 0] - f["across"])[there(f)]), total(there)), "line": div(total(line), total(there)), "low": div(total(lambda f: f["xy"][:, 1] * f["ok"]), steps),
        "shot_line": div(total(lambda f: f["shots"] * line(f)), total(lambda f: f["shots"] * there(f))), "points_line": div(total(lambda f: f["gain"] * line(f)), total(lambda f: f["shots"] * line(f))),
        "points_off": div(total(lambda f: f["gain"] * (there(f) & ~line(f))), total(lambda f: f["shots"] * (there(f) & ~line(f)))),
        "near": div(way[:, 5], total(lambda f: f["quiet"])), "matched": div(way[:, 0], way[:, 5]), "moments": int(way[:, 0].sum()), "close": div(way[:, 1], way[:, 0]), "close_borrowed": div(way[:, 2], way[:, 0]),
        "closer": count.ratio(w @ way[:, 1], w @ way[:, 2]), "moved": div(way[:, 3], way[:, 0]), "moved_free": div(way[:, 4], way[:, 0]),
    }


def reading(f):
    """{"path", "place", "moves": bool, "reading"} of `facts`."""
    path, place = bool(min(f["same"][0], f["each"][0]) <= PATH_MARK), bool(max(f["square"][0], f["square_each"][0]) >= PLACE_MARK)
    moves = bool(f["closer"][0] <= CLOSE_MARK and count.bounds(f["closer"])[1] < 1)
    held = path or place
    return {"path": path, "place": place, "moves": moves, "reading": ("Both" if moves else "A safe place or route") if held else "Dodging" if moves else "Neither shown"}


assert COLUMNS[0] == "frames"
