"""Made-up games in the traces' format: a ship that wanders, bullets that fly straight, and ships lost to those that meet it."""

import numpy as np
from settings import BOX, H, SCALE, W

COLUMNS = ("lives", "state", "stage", "bombs", "playing", "safe", "boss", "x", "y", "action", "scroll0", "scroll1", "scroll2")


def trace(seed, n=900):
    rng = np.random.default_rng(seed)
    x, y, lives, wait, bombs = 112.0, 240.0, 3, 0, 2
    ram, bullets, flying = [], [], []
    for i in range(n):
        state = 17
        if wait:
            wait -= 1
            state = 5 if wait > 0 else 17
        else:
            x, y = np.clip(x + rng.normal(0, 3), 8, 215), np.clip(y + rng.normal(0, 2), 100, 310)
        if rng.random() < 0.12:
            at = np.array([rng.uniform(0, 224), 0.0])
            to = np.array([x, y]) + rng.normal(0, 25, 2) - at
            flying.append([int(rng.integers(120)), *at, *(to / np.hypot(*to) * 2.5)])
        flying = [[s, a + 2 * u, b + 2 * v, u, v] for s, a, b, u, v in flying if -8 < a < 232 and -8 < b < 328]
        if state == 17 and not wait and any(BOX[0] <= f[1] - round(x) <= BOX[1] and BOX[2] <= f[2] - round(y) <= BOX[3] for f in flying):
            lives, wait, state, flying = lives - 1, 20, 5, []
        if i == 400:
            bombs -= 1
        ram.append((lives, state, 0, bombs, 1, 0, i > n // 2, round(x), round(y), 0, i, 0, 0))
        bullets += [(i, *f) for f in flying]
        if lives == 0:
            ram += [ram[-1]] * 3
            break
    return {"ram": np.array(ram, float), "bullets": np.array(bullets, np.float32).reshape(-1, 6), "columns": np.array(COLUMNS)}


def picture(g, i):
    """The ship white, bullets orange, [H, W, 3]."""
    p = np.full((H, W, 3), 30, np.uint8)

    def spot(x, y, r, colour):
        x, y = int(x) // SCALE, int(y) // SCALE
        p[max(0, y - r) : max(0, y + r + 1), max(0, x - r) : max(0, x + r + 1)] = colour

    for b in g.bullets(i):
        spot(b[2], b[3], 1, (255, 140, 0))
    spot(g.x[i], g.y[i], 4, (255, 255, 255))
    return p
