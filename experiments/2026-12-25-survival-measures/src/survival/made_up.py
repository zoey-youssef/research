"""Made-up boss fights with a known answer, for the checks and the smoke: balls fly straight at where the ship is when they are fired, and the ship flies a fixed path, stays about one place,
wanders without looking, or wanders and gives way to balls."""

from __future__ import annotations

import hashlib
import os

import numpy as np

from . import place
from .game import COLUMNS, FPS, HIGH, STEP, WIDE

HOW = ("path", "place", "wanders", "dodges")


def fight(how, seed, seconds=125, every=9, who=0):
    """One fight, as `place.of_game` gives it. ``who``: the snapshot; each has a path of its own."""
    rng = np.random.default_rng([seed, 1])
    n = int(seconds * FPS / STEP)
    xy, v, balls, flying = np.empty((n, 2)), np.zeros(2), [], np.zeros((0, 4))
    at = np.array([rng.uniform(30, 190), rng.uniform(200, 280)]) if how != "path" else np.array([112.0, 250.0])
    home = np.array([112.0, 260.0])
    for t in range(n):
        if how == "path":
            goal = np.array([112 + 80 * np.sin(t / 25 + 1.6 * who), 250 + 25 * np.cos(t / 40 + who)])
            v = np.clip(goal - at, -8, 8) + rng.normal(0, 1, 2)
        elif how == "place":
            v = np.clip(home - at, -8, 8) * 0.3 + rng.normal(0, 4, 2)
        elif rng.random() < 0.15:
            v = rng.integers(-1, 2, 2) * 8.0
        if how == "dodges" and len(flying):
            d = at - flying[:, :2]
            far = np.hypot(*d.T)
            k = int(far.argmin())
            if far[k] < place.NEAR:
                side = np.array([-flying[k, 3], flying[k, 2]])
                side = side / max(np.hypot(*side), 1e-9)
                v = 8.0 * side * (1 if side @ d[k] >= 0 else -1)
        at = np.clip(at + v, (10, 48), (213, 288))
        xy[t] = at
        if t % every == 0:
            begin = np.array([rng.uniform(20, 200), 40.0])
            aim = at + rng.normal(0, 25, 2) - begin
            flying = np.vstack([flying, [*begin, *(aim / np.hypot(*aim) * 9)]])
        flying[:, :2] += flying[:, 2:]
        flying = flying[(flying[:, 0] > 0) & (flying[:, 0] < WIDE) & (flying[:, 1] < HIGH)]
        balls.append(flying[:, :2].copy())
    yes, no = np.ones(n, bool), np.zeros(n, bool)
    return {"who": who, "t": np.arange(n) * STEP / FPS, "xy": np.round(xy), "ok": yes, "quiet": yes.copy(), "hit": no, "across": np.full(n, 112.0), "line": (np.abs(xy[:, 0] - 112) < 40).astype(float), "shots": np.arange(n) % 2, "gain": np.zeros(n, int), "balls": balls}


def fights(how, games, **more):
    return [fight(how, 100 * HOW.index(how) + g, **more) for g in range(games)]


def game(seed, how, *, stage_two, bombs, clean):
    """A whole made-up game as `game.play` gives one: a way, a boss fight flown as ``how``, and a while in the next stage; or, with ``stage_two``, only the last."""
    rng = np.random.default_rng([seed, 2])
    way, after = 60, 150
    f = fight(how, seed, seconds=40)
    n = after if stage_two else way + len(f["t"]) + after
    c = {k: np.zeros(n, int) for k in COLUMNS}
    c["frames"][1:], c["playing"][:], c["state"][:], c["lives"][:], c["bombs"][:], c["x"][:], c["y"][:] = STEP, 1, 17, 3, 2, 100, 200
    balls, boss = [], []
    if stage_two:
        c["stage"][:] = 1
    else:
        s = slice(way, way + len(f["t"]))
        c["boss"][s], c["x"][s], c["y"][s], c["shot"][s], c["stage"][s.stop :] = 1, *f["xy"].T, f["shots"], 1
        balls = [(way + t, *p) for t, some in enumerate(f["balls"]) for p in some]
        boss = [(way + t, x, inside) for t, (x, inside) in enumerate(zip(f["across"], f["line"]))]
        if not clean:
            c["lives"][way + 200 :] -= 1
        if bombs and not clean:
            c["bomb"][way + 99], c["bombs"][way + 100 :] = 1, 1
    c["lives"][n - int(rng.integers(20, 140)) :] -= 1
    return {"rows": np.stack([c[k] for k in COLUMNS], 1).astype(np.int32), "balls": np.array(balls, np.float32).reshape(-1, 3), "boss": np.array(boss, np.float32).reshape(-1, 3), "begin": hashlib.sha1(b"%d" % seed).hexdigest(), "end": 1000 + STEP * n, "truncated": False}


def write(job):
    """`run.work_on` for made-up games: the starting agents wander, the others dodge, and most of their games are clean."""
    start = "start" in os.path.basename(job["snapshot"])
    got = game(job["seed"], "wanders" if start else "dodges", stage_two=job["start"] is not None, bombs=job["bombs"], clean=not start and job["seed"] % 8 != 0)
    os.makedirs(os.path.dirname(job["out"]), exist_ok=True)
    np.savez_compressed(job["out"] + ".tmp.npz", **got, snapshot="made up", seconds=0.0)
    os.replace(job["out"] + ".tmp.npz", job["out"])
    return 0.0
