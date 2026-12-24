"""Made-up states in `draw.draw`'s format, and made-up agents whose use of the icons is known, for the smoke and the checks."""

from __future__ import annotations

import numpy as np

import pictures as P


def icons(n, box):
    """The boxes of 0..3 or 1..3 icons on what is under them."""
    out = box.copy()
    for i in range(n):
        out[:, 1:7, 1 + 8 * i : 6 + 8 * i] = 250
    return out


def ship(stack, x, y):
    out = stack.copy()
    r, c = (320 - y) // 2, x // 2
    out[:, r - 3 : r + 4, c - 3 : c + 4] = 255
    return out


def states(n, seed=0, groups=8):
    rng, rows = np.random.default_rng(seed), []
    for i in range(n):
        ground = rng.integers(0, 120, (P.STACK + 1, P.H, P.W), dtype=np.uint8)
        x, y = int(rng.integers(40, 184)), int(rng.integers(60, 260))
        nb, ns = int(rng.integers(0, 4)), int(rng.integers(1, 4))
        base, moved = ship(ground, x, y), ship(ground, x + (24 if x < 112 else -24), y)
        bombs = np.stack([icons(k, ground[1:][(slice(None), *P.ICONS)]) for k in P.COUNTS])
        ships = np.stack([icons(k, ground[1:][(slice(None), *P.SHIPS)])[..., : P.SHIPS[1].stop - P.SHIPS[1].start] for k in (0, 1, 2)])
        for s in (base, moved):
            for t in range(P.STACK + 1):
                s[t][P.ICONS] = icons(nb, ground[t : t + 1][(slice(None), *P.ICONS)])[0]
                s[t][P.SHIPS] = icons(ns - 1, ground[t : t + 1][(slice(None), *P.SHIPS)])[0][:, : P.SHIPS[1].stop - P.SHIPS[1].start]
        rows.append({
            "group": "win-%d" % (i % groups), "who": "human", "phase": "way" if i % 3 == 0 else "boss", "step": i, "base": base, "moved": moved[1:], "bombs": bombs, "ships": ships,
            "native": np.repeat(base[-1].repeat(2, 0).repeat(2, 1)[..., None], 3, 2), "x": x, "y": y, "n_bombs": nb, "n_ships": ns, "danger": i % 2 == 0, "truth": [i % 2 == 0, i % 4 == 0],
        })
    return {**{k: np.array([r[k] for r in rows]) for k in rows[0]}, "dropped": "{}"}


def reader(per_bomb, per_ship_pixel=0.02):
    """An agent that finds the ship and counts the icons itself: ``per_bomb`` log-odds for each bomb left."""

    def outputs(stacks):
        last = stacks[:, -1].astype(float)
        col = np.array([np.median(np.nonzero(a[20:140] == 255)[1]) for a in last])
        box = last[(slice(None), *P.ICONS)]
        count = sum((box[:, 1:7, 1 + 8 * i : 6 + 8 * i].min((1, 2)) >= 250).astype(float) for i in range(3))
        z = -2 + per_ship_pixel * (col - 56) + per_bomb * (count - 3)
        return {"p": 1 / (1 + np.exp(-z)), "z": z, "v": 0.02 * (col - 56) + per_bomb * (count - 3), "all": np.stack([1 / (1 + np.exp(-z)), 1 / (1 + np.exp(z))], 1)}

    return outputs
