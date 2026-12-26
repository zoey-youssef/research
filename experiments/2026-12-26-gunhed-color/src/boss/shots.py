"""The shot's level: how it is set in training (plan.md, "The arms"), and what is logged of it per ship. Torch-free: environment processes import it."""

from __future__ import annotations

import numpy as np

from scoring import game as G

from . import settings

PLAYS = 17
"""The ship's state while it answers the stick. A lost one leaves it at once, and the next one gets there about 80 frames after `lives` falls."""
TOP, TOP_FRAMES = 3, 900
"""The highest level, and the frames of firing it lasts, as a P gives it."""
STREAM = 0x5107
"""Keeps the draws apart from every other use of an environment's seed."""
NEW, GIVEN = "new_ships", "given_level%d"
"""Counted of every training game: the ships that began to play, and those of them that were given each level."""


def fields(level):
    return {"power": level, "power_time": TOP_FRAMES if level == TOP else 0}


def write(core, about, level):
    """Sets the shot's level in the running game, through a savestate: the harness has no other way to write memory. Nothing else in the memory changes; ``level`` None: nothing at all. Loading a
    savestate makes the emulator forget the button of the frame before, which its stickiness may repeat in the next one."""
    ram, state = bytes(core.memory(G.SYSTEM_RAM)), bytearray(core.serialize())
    at = state.find(ram)
    if at < 0 or state.find(ram, at + 1) >= 0:
        raise ValueError("the work RAM isn't once in the savestate")
    want = bytearray(ram)
    for name, value in ({} if level is None else fields(level)).items():
        f = about.field(name)
        want[f.offset : f.offset + f.size] = value.to_bytes(f.size, "little")
    state[at : at + len(ram)] = want
    core.unserialize(bytes(state))
    if bytes(core.memory(G.SYSTEM_RAM)) != bytes(want):
        raise ValueError("the level didn't take, or something else changed with it")


class Giver:
    """Gives ``share`` of the new ships a level of `settings.GIVEN`, each as likely, on the first unit of 4 frames after which the ship plays. The others go through the same savestate unchanged, so
    that ships differ by their level alone. A resumed run seeds its environments anew (`gthrl.overlap`), so it
    draws other ones."""

    def __init__(self, about, share):
        self.names, self.about, self.share, self.rng = about.columns, about, share, np.random.default_rng(STREAM)

    def seeded(self, seed):
        self.rng = np.random.default_rng([STREAM, int(seed)])

    def begin(self, row):
        self.waits, self.lives = True, row[self.names.index("lives")]

    def step(self, row, core):
        """The level given now (0: a new ship that keeps its own), or None when no ship begins."""
        now = dict(zip(self.names, row))
        self.waits, self.lives = self.waits or now["lives"] < self.lives, now["lives"]
        if not (self.waits and now["state"] == PLAYS and now["playing"] and now["lives"]):
            return None
        self.waits = False
        if self.rng.random() >= self.share:
            write(core, self.about, None)
            return 0
        level = int(self.rng.choice(settings.GIVEN))
        write(core, self.about, level)
        return level


class Ships:
    """How long ships live by their shot's level, by the part of the game, and by whether a level was given to them: ``ship_frames:<own or given>:<level>:<part>`` while one plays, and
    ``ship_lost:...`` with the last level and part in which it did. Where ships are given levels, also by the level a ship began with, 0 for those given none: ``life_frames:<level>:<part>`` and
    ``life_lost:...``. Lives by the level of the moment are no fair comparison: a ship that does well earns the level. Only what isn't 0 is returned."""

    def __init__(self, about):
        self.names = about.columns

    def begin(self, row):
        self.was, self.given, self.last, self.first = dict(zip(self.names, row)), "own", None, None

    def new(self, level):
        self.given, self.first = "given" if level else "own", level
        self.was.update(fields(level) if level else {})

    def step(self, row, frames, part):
        was, self.was, out = self.was, dict(zip(self.names, row)), {}
        if was["state"] == PLAYS and was["playing"] and was["lives"]:
            self.last = "%s:%d:%s" % (self.given, was["power"], part)
            out["ship_frames:" + self.last] = frames
            if self.first is not None:
                out["life_frames:%d:%s" % (self.first, part)] = frames
        if self.was["lives"] < was["lives"] and self.last:
            out["ship_lost:" + self.last] = 1
            if self.first is not None:
                out["life_lost:%d:%s" % (self.first, self.last.rsplit(":", 1)[1])] = 1
            self.last, self.given, self.first = None, "own", None
        return out
