"""Change the health and see whether the boss dies sooner (plan.md, step 3)."""

import numpy as np

from .memory import View


class Script:
    """The inputs from frame ``start`` of a fight on: the recorded ones, then the shot tapped with the fight's directions
    from its entrance, over and over."""

    def __init__(self, game, rec, fight, start, shots=True):
        self.recorded = rec.masks[start : fight["end"]]
        moves = rec.masks[fight["entrance"] : fight["end"]] & np.uint16(game.dpad)
        self.moves = moves if len(moves) else np.zeros(1, np.uint16)
        self.game, self.shots = game, shots

    def __getitem__(self, i):
        g = self.game
        if i < len(self.recorded):
            m = int(self.recorded[i])
        else:
            i -= len(self.recorded)
            on, off = g.tap
            m = int(self.moves[i % len(self.moves)]) | (g.shot if i % (on + off) < on else 0)
        return m if self.shots else m & ~g.fires()


def drive(machine, game, state, script, cap, writes=(), each=None):
    """Plays ``script`` from ``state``, with ``writes`` (offset, bytes) made in RAM, until the stage is cleared; returns the
    frames it took, or ``cap`` if it wasn't by then. Lost ships are given back at once, from the start on. ``each(mem)`` sees
    RAM after every frame and may return more writes."""
    lives = [(game.lives.offset, View(game.lives.width, game.lives.order, 1).encode(game.full_lives))]
    machine.poke(state, list(writes) + lives)
    stage = game.stage.read(machine.ram())
    for i in range(cap):
        machine.run(script[i])
        mem = machine.ram()
        if game.stage.read(mem) == stage + 1:
            return i + 1
        more = list(each(mem) or ()) if each else []
        if game.lives.read(mem) < game.full_lives:
            more += lives
        if more:
            machine.poke(machine.save(), more)
    return cap
