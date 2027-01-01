"""What the tests of Psikyo's games (`strikers`, `samurai`) share: made-up work RAM and an experiment's training code with a game's entry added."""

import contextlib
import sys
from pathlib import Path

from gthrl import psikyo, strikers_look

SRC = Path(strikers_look.SRC)


def put(memory, at, value, size=2, signed=False):
    memory[at : at + size] = value.to_bytes(size, "little", signed=signed)


def put_long(memory, at, value):
    """A 68k long: the high word first."""
    put(memory, at, value >> 16)
    put(memory, at + 2, value & 0xFFFF)


def blank(script, addresses):
    """Work RAM of 0 but for the scripts that the objects in the slots from 5 on run. ``script``: where a slot has the address."""
    memory = bytearray(0x20000)
    for k, address in enumerate(addresses):
        put_long(memory, psikyo.OBJECTS + (5 + k) * psikyo.SIZE + script, address)
    return memory


@contextlib.contextmanager
def code_with(module):
    """three-games' training code with ``module``'s entry added to its games, in this process only: (scoring.game, boss.reward, boss.pay, boss.settings)."""
    before = set(sys.modules)
    sys.path.insert(0, str(SRC))
    try:
        from boss import pay, reward, settings

        from scoring import game as G

        module.add(G)
        yield G, reward, pay, settings
    finally:
        sys.path.remove(str(SRC))
        for name in set(sys.modules) - before:
            if name.split(".")[0] in ("boss", "scoring", "hold", "powerups"):
                del sys.modules[name]


def counted(code, module, start, plan):
    """What the training counts of ``plan``, memories 4 frames apart after ``start``: a list of counts, under the experiment's rules."""
    G, reward, pay, settings = code
    g = G.GAMES[module.GAME]
    c = reward.Counter(g, getattr(pay, settings.RULES))
    c.begin(g.read(start), 0)
    return [c.step(g.read(m), 0, 4) for m in plan]


def total(counts, name, a=0, b=None):
    return sum(x[name] for x in counts[a:b])
