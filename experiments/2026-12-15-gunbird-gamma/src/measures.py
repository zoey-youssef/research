"""plan.md, "The measures, fixed now": what an evaluation game shows of the boss fight and of the
power-ups, read from the game's RAM after every agent step. For the results only: the policy sees frames
alone. The definitions of a hit, of an item and of how it went are the power-up report's
(2026-12-12-gunbird-2x2/powerups/analyze.py), so its numbers are the check's (check_measures). Torch-free."""

from __future__ import annotations

import os

import gymnasium as gym
import numpy as np

SYSTEM_RAM = 2
COLUMNS = ("boss", "lives", "stage", "score", "power", "bombs", "x", "y", "state", "playing")
P, B = 0x3551C, 0x35534
"""The kinds of a power-up and of a bomb on screen."""
ITEMS, WORDS, SLOTS = 0x37EC // 2, 0x2C // 2, 32
PLAYS = 17
"""The ship's state while it plays; 1 from a hit, and in scenes."""
HIT = 15
"""Agent steps from a hit to `lives` falling (60 frames) for a ship that leaves others. The last ship's falls on
the hit."""
JUMP = 16
"""Pixels an item moves in a step at the most: a longer way, or another kind, is another item in the slot."""
NEAR = 24
"""Pixels between a ship and an item it picks up, along x and along y, at the most."""
HARD = (1200, 1600)
"""The hard stretch of stage 1 on the clock: 1,200 to 1,599 frames (plan.md's `p_after_loss`)."""
PLACES = ("early", "hard", "late", "boss")
"""Where a ship was lost: before the hard stretch, in it, after it, at the boss."""


def read_gunbird(memory):
    """(`COLUMNS`' values, the items on screen as (slot, kind, x, y)) of Gunbird's system RAM. The addresses are
    in the harness's games/gunbird/README.md."""
    a = np.frombuffer(memory, dtype="<i2")
    low = lambda o: int(a[o // 2]) & 255  # noqa: E731
    playing = int(low(0x274) == 1)
    row = (
        int(int(a[0x27C // 2]) >> 8 & 255 != 0), low(0x328), low(0x26C), (int(a[0x2F4 // 2]) & 0xFFFF) << 16 | int(a[0x2F6 // 2]) & 0xFFFF,
        low(0x32E), low(0x32C), int(a[0x2D8 // 2]), int(a[0x2DC // 2]), low(0x326), playing,
    )
    table = a[ITEMS : ITEMS + WORDS * SLOTS].reshape(SLOTS, WORDS) if playing else ()
    return row, [(slot, int(w[16]) << 16 | int(w[17]) & 0xFFFF, int(w[0]), int(w[2])) for slot, w in enumerate(table) if w[18] != -1]


def read_testcore(memory):
    """The same of the test core's game, which has lives and a score and nothing else (`games.testcore_toml`)."""
    score = int(bytes(memory[:4]).hex())
    return (int(memory[3] != 0), memory[8], memory[12], score, 0, 2, 0, 0, PLAYS, int(memory[12] == 0)), []


class Watch(gym.Wrapper):
    """Notes `COLUMNS` and the items after every step of ``env``, a `gthrl.distance` clock, with ``read``."""

    def __init__(self, env, read):
        super().__init__(env)
        self._read = read

    def reset(self, **kwargs):
        out = self.env.reset(**kwargs)
        self.rows, self.items = [], []
        self._frame, self._met = int(out[1]["episode_frame"]), False
        self._unstopped = self._frame - sum(frames for _, frames in self.unwrapped.config.reset_inputs or [])
        return out

    def step(self, action):
        out = self.env.step(action)
        row, on_screen = self._read(self.unwrapped.memory(SYSTEM_RAM))
        self.items.extend((len(self.rows), *it) for it in on_screen)
        self.rows.append(row)
        frame = int(out[4]["episode_frame"])
        self._met = self._met or bool(row[0])
        if row[COLUMNS.index("playing")] and not self._met:
            self._unstopped += frame - self._frame
        self._frame = frame
        return out

    def summary(self):
        """The clock's summary, ``boss_wait`` and, under ``measures``, the game's `of_game`. ``boss_wait``: the frames
        the stage stood still before the first boss came, which the 2x2's clock counted as distance (P16); 0 if none came."""
        clock = self.env.summary()
        wait = self._unstopped - clock["bosses"][0]["clock"] if clock["bosses"] else 0
        return {**clock, "boss_wait": int(wait), "measures": of_game(*self.arrays(), clock["ships"])}

    def arrays(self):
        return np.array(self.rows, np.int64).reshape(-1, len(COLUMNS)), np.array(self.items, np.int64).reshape(-1, 5)

    def save(self, path):
        """The game's rows and items, so that a measure can be looked at again without playing (20 KB a game)."""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        rows, items = self.arrays()
        tmp = path + ".tmp.npz"
        np.savez_compressed(tmp, rows=rows.astype(np.int32), items=items.astype(np.int32))
        os.replace(tmp, path)


class Game:
    """One game's rows as columns, with its ships: ``losses`` (the steps on which `lives` fell), ``hits`` (the
    first step on which each lost ship no longer played), ``entrance`` (the first boss's, or None) and ``end`` (the step on
    which stage 1 was cleared, or the number of steps)."""

    def __init__(self, rows, items):
        for i, c in enumerate(COLUMNS):
            setattr(self, c, rows[:, i])
        self.n = n = len(rows)
        self.losses = [i for i in range(1, n) if self.playing[i] and self.playing[i - 1] and self.lives[i] == self.lives[i - 1] - 1]
        self.entrance = next((i for i in range(n) if self.boss[i] and self.stage[i] == 0 and self.playing[i]), None)
        self.end = next((i for i in range(n) if self.entrance is not None and i > self.entrance and self.stage[i] > 0), n)
        self.hits = [self._hit(i) for i in self.losses]
        self.last = [h for h, i in zip(self.hits, self.losses) if self.lives[i] == 0]
        self.items = _items(items, self)

    def _hit(self, loss):
        i = loss
        while i > 0 and i > loss - HIT - 2 and self.state[i - 1] != PLAYS:
            i -= 1
        return i

    def control(self, k):
        """The first step on which the ship after loss ``k`` plays, or None."""
        return next((i for i in range(self.losses[k], self.n) if self.state[i] == PLAYS), None) if self.lives[self.losses[k]] else None


class _Item:
    """One item's time on screen, from step ``start`` to ``end``. ``how``: picked, left (the screen) or cut (play
    ended). ``by``: the index in `Game.hits` of the ship whose loss dropped it, or None. ``knocked``: out of a ship that
    plays on."""


def _items(rows, g):
    out, open_, by_step = [], {}, {}
    for step, slot, kind, x, y in rows.tolist():
        by_step.setdefault(step, {})[slot] = (kind, x, y)
    for step in range(g.n):
        now = by_step.get(step, {})
        for slot, (kind, x, y) in now.items():
            it = open_.get(slot)
            if it is None or it.kind != kind or max(abs(x - it.path[-1][1]), abs(y - it.path[-1][2])) > JUMP:
                if it is not None:
                    out.append(_close(it, g))
                it = open_[slot] = _Item()
                it.kind, it.path = kind, []
            it.path.append((step, x, y))
        for slot in [s for s in open_ if s not in now]:
            out.append(_close(open_.pop(slot), g))
    return sorted(out + [_close(it, g) for it in open_.values()], key=lambda i: i.start)


def _close(it, g):
    it.start, x0, y0 = it.path[0]
    it.end, x, y = it.path[-1]
    nxt, s = it.end + 1, it.start
    if nxt >= g.n or not g.playing[nxt]:
        it.how = "cut"
    elif x <= 4 or x >= 220 or y <= 4 or y >= 316:
        near = abs(x - g.x[nxt]) <= NEAR + 12 and abs(y - g.y[nxt]) <= NEAR + 12
        it.how = "picked" if near and _gained(it, g, nxt) else "left"
    else:
        it.how = "picked"
    # A lost ship's Ps appear 11 and 21 frames after the hit, so 2 to 6 steps.
    it.by = next((k for k, h in enumerate(g.hits) if 2 <= s - h <= 6 and h not in g.last), None) if it.kind == P else None
    fell = s > 0 and (g.power[s] < g.power[s - 1] if it.kind == P else g.bombs[s] < g.bombs[s - 1])
    it.knocked = bool(it.kind in (P, B) and fell and g.state[s] == PLAYS and max(abs(x0 - g.x[s]), abs(y0 - g.y[s])) <= 40)
    return it


def _gained(it, g, i):
    return (g.power[i] > g.power[i - 1] or g.score[i] - g.score[i - 1] >= 2000) if it.kind == P else g.bombs[i] > g.bombs[i - 1]


def of_game(rows, items, clocks):
    """One game's numbers, JSON-able; ``clocks``: each ship's clock at its loss (`ShipClock.summary`'s ``ships``).

    - ``boss_points``: from the first boss's entrance until stage 1 is cleared or the game ends; 0 if no boss came.
    - ``ships_at_boss``: ships left as it enters, or None; ``first_ship_at_boss``: whether none was lost before (an extra ship
      a game gives can bring the number back to 3).
    - ``dropped``: per loss in stage 1 that leaves ships, {"where", "ps" (power-ups it dropped), "taken" (of those, by the next
      ship)}.
    - ``later``: per ship that starts in stage 1 after one lost at the boss, {"ship": 2 or 3, "steps" (from control to its
      hit, None if it wasn't hit in stage 1), "took" (whether it took a P, any one)}.
    - ``power_at_boss``: the shot's level of the ship in play as the boss enters, or None; ``boss_steps`` and
      ``boss_steps_at_0``: the steps a ship plays there, and those at level 0.
    - ``bomb_delays``: per ship that starts after a loss, the steps from control to its first bomb, None without one.
    - ``cleared_stage1``.
    """
    g = Game(rows, items)
    at_boss = lambda i: g.entrance is not None and i >= g.entrance  # noqa: E731
    out = {"boss_points": 0, "ships_at_boss": None, "first_ship_at_boss": False, "power_at_boss": None, "boss_steps": 0, "boss_steps_at_0": 0, "cleared_stage1": bool(g.n and g.stage.max() > 0), "dropped": [], "later": [], "bomb_delays": []}
    if g.entrance is not None:
        there = (np.arange(g.n) >= g.entrance) & (np.arange(g.n) < g.end) & (g.state == PLAYS) & (g.playing == 1)
        out.update(
            boss_points=int(g.score[min(g.end, g.n - 1)] - g.score[g.entrance]), ships_at_boss=int(g.lives[g.entrance]), first_ship_at_boss=not (np.diff(g.lives[: g.entrance + 1]) < 0).any(), power_at_boss=int(g.power[g.entrance]),
            boss_steps=int(there.sum()), boss_steps_at_0=int((there & (g.power == 0)).sum()),
        )
    for k, h in enumerate(g.hits):
        start = g.control(k)
        if h in g.last or g.stage[h] > 0:
            continue
        stop = g.hits[k + 1] if k + 1 < len(g.hits) else g.n
        mine = [it for it in g.items if it.by == k]
        took = [it for it in g.items if it.kind == P and it.how == "picked" and start is not None and start <= it.end < stop]
        out["dropped"].append({"where": "boss" if at_boss(h) else where(clocks[k]), "ps": len(mine), "taken": sum(it in took for it in mine)})
        if start is None:
            continue
        if at_boss(h):
            hit = k + 1 < len(g.hits) and g.stage[stop] == 0
            out["later"].append({"ship": k + 2, "steps": int(stop - start) if hit else None, "took": bool(took)})
        knocked = {it.start for it in g.items if it.kind == B and it.knocked}
        bomb = next((i for i in range(start + 1, stop) if g.bombs[i] == g.bombs[i - 1] - 1 and g.state[i] == g.state[i - 1] == PLAYS and i not in knocked), None)
        out["bomb_delays"].append(None if bomb is None else int(bomb - start))
    return out


def where(clock):
    return "early" if clock < HARD[0] else "hard" if clock < HARD[1] else "late"


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def share(a, b):
    return a / b if b else None


def of_run(games):
    """A run's numbers over its ``games`` at one checkpoint. A share or mean of nothing is None."""
    games = list(games)
    m = [g["measures"] for g in games]
    ships = [x["ships_at_boss"] for x in m]
    dropped = [d for x in m for d in x["dropped"]]
    later = [s for x in m for s in x["later"]]
    out = {
        "distance_mean": mean([g["distance"] for g in games]), "boss_points": mean([x["boss_points"] for x in m]), "score_mean": mean([g["score"] for g in games]),
        "ships_at_boss": mean(ships), "first_ship_at_boss": sum(x["first_ship_at_boss"] for x in m), "clears": sum(x["cleared_stage1"] for x in m),
        "boss_steps_later": mean([s["steps"] for s in later]), "second_takes_p": mean([float(s["took"]) for s in later if s["ship"] == 2]),
        "power_at_boss": mean([x["power_at_boss"] for x in m]), "boss_share_at_0": share(sum(x["boss_steps_at_0"] for x in m), sum(x["boss_steps"] for x in m)),
        "bomb_delay": mean([b for x in m for b in x["bomb_delays"]]), "late_bosses": sum(g["boss_wait"] > 0 for g in games),
        "p_after_loss": share(sum(d["taken"] for d in dropped), sum(d["ps"] for d in dropped)),
    }
    out.update({"games_with_%d_at_boss" % n: ships.count(n) for n in (1, 2, 3)})
    for p in PLACES:
        mine = [d for d in dropped if d["where"] == p]
        out["p_after_loss_" + p] = share(sum(d["taken"] for d in mine), sum(d["ps"] for d in mine))
    out["counts"] = {p: [sum(d["taken"] for d in dropped if d["where"] == p), sum(d["ps"] for d in dropped if d["where"] == p)] for p in PLACES}
    return out

