"""PNG files from arrays, and the two pictures of the report. Standard library and numpy."""

from __future__ import annotations

import struct
import zlib

import numpy as np

import pictures as P

GAP = 6
LEVELS = 12
"""Steps of a map's colour, and the picture's 16 greys under it: more would take a file past the repo's 500 KB."""


def write_png(path, rgb):
    h, w, _ = rgb.shape
    chunk = lambda t, b: struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b))  # noqa: E731
    raw = np.concatenate([np.zeros((h, 1), np.uint8), rgb.reshape(h, -1)], 1).tobytes()
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def grey(a):
    return np.repeat(np.asarray(a, np.uint8)[..., None], 3, 2)


def big(a, k):
    return a.repeat(k, 0).repeat(k, 1)


def beside(parts, axis=1):
    side = 1 - axis
    most, out = max(p.shape[side] for p in parts), []
    for i, p in enumerate(parts):
        pad = [(0, 0)] * 3
        pad[side] = (0, most - p.shape[side])
        if i:
            pad[axis] = (GAP, 0)
        out.append(np.pad(p, pad, constant_values=255))
    return np.concatenate(out, axis)


def outline(rgb, box, k):
    out = rgb.copy()
    r0, r1, c0, c1 = box[0].start * k - 1, box[0].stop * k, box[1].start * k - 1, box[1].stop * k
    for r in (r0, min(r1, out.shape[0] - 1)):
        out[r, c0 : c1 + 1] = (0, 255, 255)
    for c in (c0, c1):
        out[r0 : r1 + 1, c] = (0, 255, 255)
    return out


def heat(picture, m):
    """The picture, darkened, with the map in yellow to red; full colour at the map's 99.5th percentile."""
    a = np.round(np.clip(m / max(np.quantile(m, 0.995), 1e-30), 0, 1) * LEVELS)[..., None] / LEVELS
    colour = np.concatenate([np.full_like(a, 255), 230 * a, 0 * a], -1)
    return (grey(picture // 16 * 16) * 0.6 * (1 - a) + colour * a).astype(np.uint8)


def saliency(path, d, rows, maps):
    """A row per moment: the picture, then one map per (agent, output) of ``maps``."""
    lines = []
    for i in rows:
        pic = d["base"][i, -1]
        lines.append(beside([outline(big(grey(pic), 2), P.ICONS, 2)] + [outline(big(heat(pic, m[i]), 2), P.ICONS, 2) for m in maps]))
    write_png(path, beside(lines, 0))


def as_seen(path, d, i, boxes):
    """The game's picture and the network's of the same moment, both six network pixels wide per pixel; under them the icons' corner at 0 to 3 bombs."""
    game, net = big(d["native"][i], 3), big(grey(d["base"][i, -1]), 6)
    rows, cols = slice(140, 160), slice(0, 28)
    corners = []
    for k in P.COUNTS:
        pic = d["base"][i, -1].copy()
        pic[P.ICONS] = boxes[i, k, -1]
        corners.append(big(grey(pic[rows, cols]), 11))
    write_png(path, beside([beside([game, net]), beside(corners)], 0))
