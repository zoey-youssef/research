"""Real bullets, cut from the games with their paths, painted into other pictures of the game (plan.md, "Painted bullets"). Numpy only.

A path: [8, 3] int, the bullet's middle (across, down) less its last one, and the number of its picture, in the two frames an agent sees of each of its last 4 steps."""

from __future__ import annotations

import numpy as np

from . import game as G

SHOWN = [i for s in range(G.STACK) for i in (s * G.STEP + G.STEP - 2, s * G.STEP + G.STEP - 1)]
"""Of 16 frames in a row, the ones an agent sees something of."""
JUMP = 8
"""A bullet moves less than this many pixels in a frame."""
CLOSE, FAR, CLEAR, EDGE = (12, 46), (76, 150), 72, 10
"""How far from the ship a painted bullet ends when it is near and when it isn't; how far every real bullet is; how far from the picture's edge the painted ones end."""


def follow(frames):
    """Paths from the bullets of 16 frames in a row: [(their middles [n, 2], their picture numbers [n])]. A bullet that could be mistaken for another is left out."""
    out = []
    for i in range(len(frames[-1][0])):
        at, k = frames[-1][0][i], frames[-1][1][i]
        path = [(at, k)]
        for middles, codes in reversed(frames[:-1]):
            d = np.hypot(*(middles - at).T) if len(middles) else np.zeros(0)
            if (d < JUMP).sum() != 1:
                break
            j = int(np.argmin(d))
            at, k = middles[j], codes[j]
            path.append((at, k))
        if len(path) == len(frames):
            path = path[::-1]
            out.append([[*(path[f][0] - path[-1][0]), path[f][1]] for f in SHOWN])
    return out


def cut(picture, owner, entry, corner):
    """The 16 x 16 pixels of a sprite with its left top ``corner``, and which of them it drew itself; None unless it lies wholly on the picture."""
    x, y = corner
    if not (0 <= x <= G.WIDE - 16 and 0 <= y <= G.HIGH - 16):
        return None
    where = np.s_[y : y + 16, x : x + 16]
    return picture[where].copy(), owner[where] == entry + 1


def paint(pictures, path, end, images):
    """Copies of 8 upright pictures [8, 320, 224, 3] with a bullet on ``path`` that ends with its middle at ``end``. ``images``: {number: (pixels, mask)}."""
    out = pictures.copy()
    for f, (dx, dy, k) in enumerate(path):
        pixels, mine = images[int(k)]
        x, y = int(end[0] + dx) - 8, int(end[1] + dy) - 8
        a, b, c, d = max(x, 0), min(x + 16, G.WIDE), max(y, 0), min(y + 16, G.HIGH)
        if a < b and c < d:
            m = mine[c - y : d - y, a - x : b - x]
            out[f, c:d, a:b][m] = pixels[c - y : d - y, a - x : b - x][m]
    return out


def ends(ship, rng):
    """Where a painted bullet ends near the ship and where away from it, in the same direction; None if no direction has room for both in 50 tries."""
    low, high = np.array([EDGE, EDGE]), np.array([G.WIDE - EDGE, G.HIGH - EDGE])
    for _ in range(50):
        turn, r, s = rng.uniform(0, 2 * np.pi), np.sqrt(rng.uniform(CLOSE[0] ** 2, CLOSE[1] ** 2)), rng.uniform(*FAR)
        way = np.array([np.cos(turn), np.sin(turn)])
        near, far = np.rint(ship + r * way), np.rint(ship + s * way)
        if all(((low <= p) & (p <= high)).all() for p in (near, far)):
            return near.astype(int), far.astype(int)
    return None
