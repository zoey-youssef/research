"""Plays a side's learning games back again and again and puts pictures into shared memory for the trainer. No pictures are stored on disk. One process a side."""

from __future__ import annotations

import os
from queue import Empty

import numpy as np

from . import data, setup, stored
from .deal import deal
from .emulator import Emulator

SHAPE = (160, 112, 12)
OPEN, TURN = 16, 32
"""So many games are open at once, each for so many decisions in turn: a pool of pictures holds many games on both sides, though a game with retries is longer."""


def load_games(places, work, game, seeds):
    """{side: its stored games}. ``seeds``: {side: the starts}."""
    return {"retry": stored.retries(game, places, setup.KINDS, seeds["retry"]), "plain": data.plain(work, game, seeds["plain"])}


def dealt(games, round_):
    return deal({s: [(g.seed, len(g)) for g in v] for s, v in games.items()}, round_)


def pictures(emulator, games, chosen, rng):
    """Yields (game's index, decision, picture) without end: `chosen` decisions of the learning games, ``OPEN`` games in turn. The first ones start at random places."""
    learn, queue, going = sorted(chosen), [], []
    first = True
    while True:
        while len(going) < min(OPEN, len(learn)):
            if not queue:
                queue = rng.permutation(learn).tolist()
            j = queue.pop()
            p = stored.Playback(emulator, games[j])
            if first:
                for _ in range(int(rng.integers(0, len(games[j])))):
                    p.step()
            p.leave()
            going.append((j, p))
        first = False
        for i in rng.permutation(len(going)).tolist():
            j, p = going[i]
            p.back()
            for _ in range(TURN):
                if chosen[j][p.k]:
                    yield j, p.k, emulator.x
                p.step()
                if p.done:
                    break
            p.leave()
        going = [(j, p) for j, p in going if not p.done]


def worker(places, work, game, side, round_, seeds, slots, memory, free, ready, stop, seed, keep):
    """Writes a random share ``keep`` of the pictures into free slots of the shared ``memory``."""
    from multiprocessing import shared_memory

    parent = os.getppid()
    games = load_games(places, work, game, seeds)
    chosen = dealt(games, round_)[side].chosen
    m = shared_memory.SharedMemory(name=memory)
    try:
        buf = np.ndarray((slots, *SHAPE), np.uint8, m.buf)
        rng = np.random.default_rng([seed, 7])
        for j, k, x in pictures(Emulator(game, places), games[side], chosen, rng):
            if rng.random() >= keep:
                continue
            while True:
                if stop.is_set() or os.getppid() != parent:
                    return
                try:
                    slot = free.get(timeout=1)
                    break
                except Empty:
                    pass
            buf[slot] = x
            ready.put((slot, j, k))
    finally:
        del buf
        m.close()
