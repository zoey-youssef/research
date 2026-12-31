"""Strikers 1945 for the training code: what its memory says that the harness's config can't hold,
and the game's entry for an experiment's `scoring.game`.

The harness's games/s1945/README.md, "The stage's script and the bosses", is the source of every
address here: no single byte says that a boss is on screen, and the background goes on scrolling
in a fight and where the stage waits for large enemies. So `boss` reads the stage's script as
that README does, and `scroll` is 0 wherever the stage stands, as the `scroll` of Batsugun's
entry is in a fight. Memory is read for the reward and the measurements only, never by a policy.
README.md, "Strikers 1945". Numpy only: environment processes import it.
"""

from __future__ import annotations

import numpy as np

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
OBJECTS, SLOTS, SIZE, SCRIPT = 0x18000, 128, 0x100, 0x5C
"""The game's objects: so many slots of so many bytes, with the address of each one's script."""
LIVES, BOMBS, SCORE, STAGE, DOWN, MODE, STATE = 0x1154, 0x1158, 0x1134, 0x2220, 0x2222, 0x2226, 0x2228
X, Y, FRONT, BACK = 0x1118, 0x111C, 0x69C8, 0x69A4
"""Offsets in the work RAM. The ship's x is from the left and its y from the bottom of the upright
picture of 224 by 320, as Gunbird's are."""
FPS = 59.29
"""The Psikyo board's, as Gunbird's entry has it."""


def word(memory, offset):
    return memory[offset] | memory[offset + 1] << 8


def running(memory):
    """The address of the script in each of the object slots."""
    slots = np.frombuffer(memory, dtype="<u2", count=SLOTS * SIZE // 2, offset=OBJECTS).reshape(SLOTS, SIZE // 2)
    return slots[:, SCRIPT // 2].astype(np.int64) << 16 | slots[:, SCRIPT // 2 + 1]


def stage_scripts(at):
    """[(the row in `SCRIPTS`, the address)] of each object that runs a stage's script. ``at``: `running`'s."""
    return [(row, int(a)) for a in at[(at >= 0x3F194) & (at <= 0x40D48)] for row, (first, _, last) in enumerate(SCRIPTS) if first <= a <= last]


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
    if ((at >= SIXTH_BOSS[0]) & (at <= SIXTH_BOSS[1])).any():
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
    return word(memory, FRONT) << 16 | word(memory, BACK)


def ship(memory):
    """(x, y) of the ship: y is -16 from the hit until the next ship flies in."""
    return tuple(int.from_bytes(memory[o : o + 2], "little", signed=True) for o in (X, Y))


MAPPED = ("lives", "stage", "playing", "score", "bombs")
"""The entry's fields that the harness's [ram] has under the same names and with the same values."""


def game(G):
    """The game's entry. ``G``: the experiment's `scoring.game` module, whose `Game` this is.

    Not known of this game, and so as in Batsugun's entry: the shot's level (``power`` reads 0, one
    level), the points that only a boss's end pays (no clear counts as a kill), and the items on
    screen. ``over_lag`` and ``bomb_rest`` are the defaults, unmeasured; only `powerups.analyze` reads them."""
    return G.Game(
        name=GAME,
        backend="harness",
        fields=(
            ("lives", G.Field(LIVES)),
            ("stage", G.Field(STAGE)),
            ("playing", G.Field(MODE, equals=1)),
            ("boss", G.Worked(boss)),
            ("score", G.Field(SCORE, size=4, words_high_first=True)),
            ("bombs", G.Field(BOMBS)),
            ("scroll", G.Worked(scroll)),
            ("power", G.Worked(lambda m: 0)),
        ),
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
        rom="s1945.zip",
        levels=1,
        refills=True,
        items=G.Items(lambda m: [], ship, strong=()),
    )


def add(G):
    """Puts the entry among ``G``'s games, in this process, and returns it. An environment process has to do the same before it makes the game."""
    G.GAMES[GAME] = game(G)
    return G.GAMES[GAME]
