"""Strikers 1945 for the training code: what its memory says that the harness's config can't hold,
and the game's entry for an experiment's `scoring.game`.

The harness's games/s1945/README.md, "The stage's script and the bosses", is the source of every
address here: no single byte says that a boss is on screen, and the background goes on scrolling
in a fight and where the stage waits for large enemies. So `boss` reads the stage's script as
that README does, and `scroll` is 0 wherever the stage stands, as the `scroll` of Batsugun's
entry is in a fight. Memory is read for the reward and the measurements only, never by a policy.
README.md, "Psikyo's games"; what Samurai Aces shares is in `psikyo`. Numpy only: environment processes
import it.
"""

from __future__ import annotations

from gthrl import psikyo
from gthrl.psikyo import FPS, MAPPED, word  # noqa: F401, the experiments read FPS here

GAME = "s1945"
"""The harness's id of the game."""

SCRIPTS = (
    (0x3FA7C, 0x3FCFA, 0x3FD3E),
    (0x40B02, 0x40D48, 0x40D48),
    (0x40638, 0x408FC, 0x408FC),
    (0x3F5CC, 0x3F9D0, 0x3F9F8),
    (0x3F194, 0x3F3EC, 0x3F5CA),
    (0x403F6, 0x4057E, 0x405B2),
    (0x400D4, 0x402C2, 0x402EE),
    (0x3FDB8, 0x40038, 0x40044),
)
"""A stage's script: (its first address, the one at which its boss comes, its last). The first
four stages come in another order from game to game, so a row is found by the address."""
SIXTH_BOSS = (0x302B6, 0x31A08)
"""The scripts that only the sixth row's boss runs: it may come before its step."""
WAITS = (0x4050A, 0x401DA, 0x3FFC2)
"""Where a stage's script waits for large enemies while a layer of the background runs on over
the same rows, for 1,300 to 3,200 frames: no boss is up, and the stage doesn't move."""
SCRIPT = 0x5C
"""Where an object's slot has the address of its script."""
LOOK = 8
"""The stages that `strikers_look`'s ``alive`` plays: a loop."""
BACKWARDS = None
"""`strikers_look.backwards` only measures here: the entry pays for a layer that goes back before a fight, mostly in one stage where the other layer goes on meanwhile."""
LIVES, BOMBS, SCORE, STAGE, DOWN, MODE, STATE = 0x1154, 0x1158, 0x1134, 0x2220, 0x2222, 0x2226, 0x2228
X, Y, FRONT, BACK = 0x1118, 0x111C, 0x69C8, 0x69A4
"""Offsets in the work RAM. The ship's x is from the left and its y from the bottom of the upright
picture of 224 by 320, as Gunbird's are."""


def running(memory):
    """The address of the script in each of the object slots."""
    return psikyo.running(memory, SCRIPT)


def stage_scripts(at):
    """[(the row in `SCRIPTS`, the address)] of each object that runs a stage's script. ``at``: `running`'s."""
    return psikyo.rows(at, SCRIPTS)


def playing(memory):
    """In play: through every lost ship, CONTINUE? and a continue; not in the attract demo, which sets ships too."""
    return memory[MODE] == 1


def boss(memory, at=None):
    """Whether a boss is on screen, from this memory alone. It comes on up to 200 frames before the
    boss's tune and goes off as the boss falls; the large enemies of the last three stages don't count.
    ``at``: `running`'s, when the caller has it."""
    if not playing(memory) or word(memory, STATE) != 1 or word(memory, DOWN):
        return False
    at = running(memory) if at is None else at
    if psikyo.within(at, *SIXTH_BOSS):
        return True
    return all(a >= SCRIPTS[row][1] for row, a in stage_scripts(at))  # with no script at all, a fight has outlived its object


def waits(memory, at=None):
    """Whether the stage's script stands at one of `WAITS`."""
    return playing(memory) and any(a in WAITS for _, a in stage_scripts(running(memory) if at is None else at))


def scroll(memory):
    """The two layers' positions as one number, which changes when either moves; 0 outside play, in
    a fight, while its boss falls and at `WAITS`, where their movement is no progress."""
    if not playing(memory) or word(memory, DOWN):
        return 0
    at = running(memory)
    if boss(memory, at) or waits(memory, at):
        return 0
    return psikyo.layers(memory, FRONT, BACK)


def ship(memory):
    """(x, y) of the ship: y is -16 from the hit until the next ship flies in."""
    return psikyo.spot(memory, X, Y)


def game(G):
    """The game's entry (`psikyo.entry`). The shot's level isn't mapped: ``power`` reads 0, one level."""
    fields = {
        "lives": G.Field(LIVES),
        "stage": G.Field(STAGE),
        "playing": G.Field(MODE, equals=1),
        "boss": G.Worked(boss),
        "score": G.Field(SCORE, size=4, words_high_first=True),
        "bombs": G.Field(BOMBS),
        "scroll": G.Worked(scroll),
        "power": G.Worked(lambda m: 0),
    }
    return psikyo.entry(G, GAME, "s1945.zip", fields, ship, levels=1)


def add(G):
    """Puts the entry among ``G``'s games, in this process, and returns it. An environment process has to do the same before it makes the game."""
    return psikyo.add(G, game(G))
