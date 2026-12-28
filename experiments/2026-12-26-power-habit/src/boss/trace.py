"""What the test games keep beside their totals: a row per 4 frames, at both frame rates, of the ship, its shot and the items on screen, as 2026-12-12-gunbird-2x2's power-up tools read it
(`powerups.analyze`), and the numbers of the boss's parts. Memory is read for measuring only."""

from __future__ import annotations

import os

import numpy as np

from powerups.layout import COLUMNS, P
from scoring import game as G

ITEMS, WORDS, SLOTS = 0x37EC // 2, 0x2C // 2, 32
"""Gunbird's item table."""
PARTS = (0x2D2, 0x1E5C0, 0x1E8C0, 0x1F320, 0x1F322, 0x1F3C0, 0x1F3CE, 0x1FE20, 0x1FE22, 0x1FFC0)
"""The words that 2026-12-21-gunbird-boss-health found to count a boss's part down. None is the boss's health, and most stand for something else in other fights: kept to be read later."""


def gunbird(memory):
    """(the columns, the items, the parts) of the work RAM."""
    a = np.frombuffer(memory, dtype="<i2")
    low = lambda o: int(a[o // 2]) & 255  # noqa: E731
    ram = {
        "boss": int(int(a[0x27C // 2]) >> 8 & 255 != 0), "lives": low(0x328), "stage": low(0x26C), "score": (int(a[0x2F4 // 2]) & 0xFFFF) << 16 | int(a[0x2F6 // 2]) & 0xFFFF, "power": low(0x32E), "timer": int(a[0x31C // 2]),
        "bombs": low(0x32C), "x": int(a[0x2D8 // 2]), "y": int(a[0x2DC // 2]), "state": low(0x326), "safe": int(a[0x346 // 2]), "playing": int(low(0x274) == 1), "character": low(0x3E50),
    }
    table = a[ITEMS : ITEMS + WORDS * SLOTS].reshape(SLOTS, WORDS) if ram["playing"] else a[:0].reshape(0, WORDS)
    return ram, [(slot, int(w[16]) << 16 | int(w[17]) & 0xFFFF, int(w[0]), int(w[2])) for slot, w in enumerate(table) if w[18] != -1], [int(a[o // 2]) for o in PARTS]


def toy(memory):
    """The made-up game's: its power rises by itself every 90 frames of the way, and a P lies there before. Every third one flies past at the edge."""
    now = dict(zip(G.TOY.columns, G.TOY.read(memory)))
    at = now["scroll0"]
    there = now["playing"] and not now["boss"] and 25 <= at % 90 < 45
    ram = {**{k: int(now[k]) for k in ("boss", "lives", "stage", "score", "power", "bombs", "state", "playing")}, "timer": int(now["power_time"]), "x": 100, "y": 100, "safe": 0, "character": 0}
    return ram, [(0, P, *((100, 100) if at // 90 % 3 else (2, 200)))] if there else [], [int(now["boss_health"])] * len(PARTS)


READ = {"gunbird": gunbird, "toy": toy}


class Trace:
    def __init__(self, game):
        self.read, self.rows, self.items, self.parts = READ[game], [], [], []

    def add(self, memory, **more):
        ram, items, parts = self.read(memory)
        row = {**ram, **more}
        self.items.extend((len(self.rows), *it) for it in items)
        self.rows.append([row[c] for c in COLUMNS])
        self.parts.append(parts)

    def save(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + ".tmp", "wb") as f:
            np.savez_compressed(f, steps=np.array(self.rows, dtype=np.float64).reshape(-1, len(COLUMNS)), items=np.array(self.items, dtype=np.int64).reshape(-1, 5), parts=np.array(self.parts, dtype=np.int16).reshape(-1, len(PARTS)))
        os.replace(path + ".tmp", path)
