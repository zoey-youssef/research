"""What Psikyo's games that the harness can't fully describe have in common, for the training code: `strikers` (Strikers 1945) and `samurai` (Samurai Aces).

In both the game's objects are 128 slots of 0x100 bytes, each with the address of the script it runs; one of them runs the stage's own script. The harness's READMEs of the two games, "The stage's
script and the bosses", are the source. No byte says that a boss is on screen, and the two layers of the background go on moving where the stage doesn't, so both games work that out from the scripts.
Memory is read for the reward and the measurements only, never by a policy. README.md, "Psikyo's games". Numpy only: environment processes import it."""

from __future__ import annotations

import numpy as np

OBJECTS, SLOTS, SIZE = 0x18000, 128, 0x100
"""The game's objects: so many slots of so many bytes."""
FPS = 59.29
"""The Psikyo board's, as Gunbird's entry has it."""


def word(memory, offset):
    return memory[offset] | memory[offset + 1] << 8


def running(memory, script):
    """The address of the script in each of the object slots. ``script``: where a slot has it, a 68k long."""
    slots = np.frombuffer(memory, dtype="<u2", count=SLOTS * SIZE // 2, offset=OBJECTS).reshape(SLOTS, SIZE // 2)
    return slots[:, script // 2].astype(np.int64) << 16 | slots[:, script // 2 + 1]


def rows(at, scripts):
    """[(the row in ``scripts``, the address)] of each object that runs a stage's script. ``at``: `running`'s; ``scripts``: a game's [(first address, the boss's, last)]."""
    low, high = min(first for first, _, _ in scripts), max(last for _, _, last in scripts)
    return [(row, int(a)) for a in at[(at >= low) & (at <= high)] for row, (first, _, last) in enumerate(scripts) if first <= a <= last]


def within(at, first, last):
    """Whether any object runs a script from ``first`` to ``last``."""
    return bool(((at >= first) & (at <= last)).any())


def layers(memory, front, back):
    """The two layers' positions as one number, which changes when either moves."""
    return word(memory, front) << 16 | word(memory, back)


def spot(memory, x, y):
    """(x, y) of the ship, in pixels of the upright picture of 224 by 320: x from the left, y from the bottom, as Gunbird's are."""
    return tuple(int.from_bytes(memory[o : o + 2], "little", signed=True) for o in (x, y))


MAPPED = ("lives", "stage", "playing", "score", "bombs")
"""The entry's fields that the harness's [ram] has under the same names and with the same values."""


def entry(G, name, rom, fields, ship, levels):
    """A game's entry. ``G``: the experiment's `scoring.game` module, whose `Game` this is; ``fields``: {name: field} of `MAPPED` and "boss", "scroll" and "power"; ``ship``: memory -> (x, y).

    Not known of these games, and so as in Batsugun's entry: the points that only a boss's end pays (no clear counts as a kill) and the items on screen. ``over_lag`` and ``bomb_rest`` are the
    defaults, unmeasured; only `powerups.analyze` reads them."""
    return G.Game(
        name=name,
        backend="harness",
        fields=tuple(fields.items()),
        mapped=MAPPED,
        scroll=(),
        ships=3,
        fps=FPS,
        ready=("playing", 1),
        bomb_button=1 << 8,
        places=(400, 1000, 1600),
        change_clock=600,
        seen_stages=0,
        new_stages=(0, 1, 2),
        resources=(("bombs", G.Resource(0, 3)), ("lives", G.Resource(1, 3, one_ship=False))),
        core="fbneo",
        rom=rom,
        levels=levels,
        refills=True,
        items=G.Items(lambda m: [], ship, strong=()),
    )


def add(G, game):
    """Puts ``game`` among ``G``'s games, in this process, and returns it."""
    G.GAMES[game.name] = game
    return game
