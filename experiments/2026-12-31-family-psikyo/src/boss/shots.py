"""How long ships live by their shot's level: logged of every game, never paid. Torch-free: environment processes import it."""

from __future__ import annotations


class Ships:
    """How long ships live by their shot's level and by the part of the game: ``ship_frames:own:<level>:<part>`` while one plays, and ``ship_lost:...`` with the last level and part in which it did; the
    names are the earlier runs', which also had ships that were given a level. In a game with several weapons also ``weapon_frames:<weapon>:<level>``. Lives by the level of the moment are no fair
    comparison: a ship that does well earns the level. Only what isn't 0 is returned."""

    def __init__(self, about):
        self.names, self.plays = about.columns, about.plays

    def begin(self, row):
        self.was, self.last = dict(zip(self.names, row)), None

    def step(self, row, frames, part):
        was, self.was, out = self.was, dict(zip(self.names, row)), {}
        if self.plays(was) and was["playing"] and was["lives"]:
            self.last = "own:%d:%s" % (was["power"], part)
            out["ship_frames:" + self.last] = frames
            if "weapon" in was:
                out["weapon_frames:%d:%d" % (was["weapon"], was["power"])] = frames
        if self.was["lives"] < was["lives"] and self.last:
            out["ship_lost:" + self.last] = 1
            self.last = None
        return out
