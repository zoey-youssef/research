"""Where things are in the network's picture (160x112, grey), the action list, and the changes made to the pictures.
Numpy only."""

from __future__ import annotations

import numpy as np

H, W = 160, 112
STACK = 4
ICONS = (slice(150, 158), slice(3, 25))
"""The box of the bomb icons: three of 8 pixels each, seen when the count was set and the game drawn again (plan.md)."""
SHIPS = (slice(10, 17), slice(2, 17))
CORNER = (slice(150, 158), slice(87, 109))
"""The same box, mirrored: the same-size control."""
COUNTS = (0, 1, 2, 3)
SHIP_COUNTS = (1, 2, 3)
FULL = 3

N_ACTIONS = 144
SHOT_BIT, BOMB_BIT = 1, 2
"""Action a is direction a // 16 with the button slots a % 16; the game uses the first two slots."""
MASK = np.array([a % 16 < 4 for a in range(N_ACTIONS)])
BOMB = np.array([a % 16 < 4 and bool(a % 16 & BOMB_BIT) for a in range(N_ACTIONS)])


def with_icons(stack, box):
    """``stack`` [4, H, W] with the icons' box [4, 8, 22] as the game drew it at another count."""
    out = stack.copy()
    out[(slice(None), *ICONS)] = box
    return out


def with_ships(stack, box):
    out = stack.copy()
    out[(slice(None), *SHIPS)] = box
    return out


def corner_icons(stack, none, full):
    """The pixels by which 3 icons differ from none, painted into the opposite corner."""
    out = stack.copy()
    part = out[(slice(None), *CORNER)]
    drawn = none != full
    part[drawn] = full[drawn]
    return out


def bullet(stack, x, y):
    """A bullet coming down at the ship: 5 pixels wide, 8 pixels above its middle in the last picture and 4 more in each one before.
    ``x``, ``y``: the ship in the game's pixels, y from the bottom."""
    out = stack.copy()
    shape = np.array([[0, 1, 1, 1, 0], [1, 1, 1, 1, 1], [1, 1, 1, 1, 1], [1, 1, 1, 1, 1], [0, 1, 1, 1, 0]], bool)
    for k in range(STACK):
        r, c = (320 - y) // 2 - 8 - 4 * (STACK - 1 - k), x // 2
        for i, j in zip(*np.nonzero(shape)):
            if 0 <= r + i - 2 < H and 0 <= c + j - 2 < W:
                out[k, r + i - 2, c + j - 2] = 240
    return out
