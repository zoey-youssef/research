"""Samurai Aces for the training code: what its memory says that the harness's config can't hold, and the game's entry for an experiment's `scoring.game`, as `strikers` has them for Strikers 1945.

The harness's games/samuraia/README.md, "The stage's script and the bosses", is the source of every address here, all of the World set. `psikyo` has what the two games share; README.md, "Psikyo's
games". Memory is read for the reward and the measurements only, never by a policy. Numpy only: environment processes import it."""

from __future__ import annotations

from gthrl import psikyo

GAME = "samuraia"
"""The harness's id of the game."""

SCRIPTS = (
    (0x2825E, 0x28760, 0x28788),
    (0x28AE8, 0x28D70, 0x28D78),
    (0x27ED8, 0x28222, 0x28222),
    (0x287D2, 0x28A6A, 0x28A6A),
    (0x28DC0, 0x29140, 0x29140),
    (0x29182, 0x29378, 0x29378),
    (0x293DE, 0x29574, 0x29592),
    (0x295CE, 0x2978A, 0x2978A),
)
"""A stage's script: (its first address, the one at which its boss comes, its last). A loop is three of the first four, in an order that changes from game to game, and then the others."""
BOSSES = ((0x48F42, 0x532AE), (0x54588, 0x5824C))
"""The scripts that only bosses run."""
WAITS = (0x2956A, 0x29378, 0x29138)
"""Where a stage's script waits while a layer of the background runs on over the same rows: for the middle boss of the seventh row (1,372 to 2,710 frames), the ninjas before the sixth row's boss
(about 2,350), who come at the boss's own step, and the fifth row's boss: 388 frames, in which the front layer goes on for 197 and then back by 190 pixels. The 197 are left unpaid with the others."""
BACKWARDS = {"jumps": 3, "before": 40, "stages": 8}
"""What `strikers_look.backwards` must at least find in `LOOK` stages: the front layer jumps to 0 in the fights of the third, fourth and eighth row, goes back for 190 frames before the fifth row's boss, and both hold a stage's end for a frame or two after the next has begun."""
SCRIPT = 0x60
"""Where an object's slot has the address of its script."""
LOOK = 8
"""The stages that `strikers_look`'s ``alive`` plays: loop 1's seven and the second loop's first. Started as training starts it, the game had the first, second and third row in loop 1, and the fourth then."""
LIVES, POWER, SCORE, BOMBS = 0x1B04, 0x1B06, 0x1B08, 0x1BDE
ATTRACT, AREA, MODE, DOWN = 0x268, 0x280, 0x286, 0x7B70
X, Y, FRONT, BACK = 0x1B14, 0x1B18, 0x220, 0x21C
"""Offsets in the work RAM."""


def running(memory):
    """The address of the script in each of the object slots."""
    return psikyo.running(memory, SCRIPT)


def playing(memory):
    """In play: from the launch through the scenes between stages, every lost ship, GAME OVER and the ending; not in the attract demo, in which bosses' scripts run too."""
    return psikyo.word(memory, ATTRACT) == 0 and memory[AREA] > 0 and memory[MODE] < 4


def stage(memory):
    """Stages cleared. The area goes from 1 to 7, and from 9 to 16 in the second loop."""
    return memory[AREA] - 1 - (memory[AREA] > 8) if playing(memory) else 0


def boss(memory, at=None):
    """Whether a boss is on screen, from this memory alone: any object runs a script that only bosses run. It comes on up to 400 frames before the boss is in the picture and goes off as it falls.
    The middle boss of the seventh row and the ninjas of the sixth don't count. ``at``: `running`'s, when the caller has it."""
    if not playing(memory) or memory[DOWN]:
        return False
    at = running(memory) if at is None else at
    return any(psikyo.within(at, *bounds) for bounds in BOSSES)


def waits(memory, at=None):
    """Whether the stage's script stands at one of `WAITS` with no boss there. The sixth row's does so again while its boss falls, which is no wait."""
    if not playing(memory) or memory[DOWN]:
        return False
    at = running(memory) if at is None else at
    return any(a in WAITS for _, a in psikyo.rows(at, SCRIPTS)) and not boss(memory, at)


def scroll(memory):
    """The two layers' positions as one number, which changes when either moves. 0 unless a stage's script is on its way to its boss: so in a fight, while the boss falls, between two stages and at
    `WAITS`, where their movement is no progress."""
    if not playing(memory) or memory[DOWN]:
        return 0
    at = running(memory)
    way = any(a < SCRIPTS[row][1] and a not in WAITS for row, a in psikyo.rows(at, SCRIPTS))
    return psikyo.layers(memory, FRONT, BACK) if way and not boss(memory, at) else 0


def ship(memory):
    """(x, y) of the ship: both are -208 from the hit until the next ship flies in."""
    return psikyo.spot(memory, X, Y)


def game(G):
    """The game's entry (`psikyo.entry`)."""
    points = G.Field(SCORE, size=4, words_high_first=True)
    fields = {
        "lives": G.Field(LIVES),
        "stage": G.Worked(stage),
        "playing": G.Worked(playing),
        "boss": G.Worked(boss),
        "score": G.Worked(lambda m: points.read(m) if playing(m) else 0),
        "bombs": G.Field(BOMBS),
        "scroll": G.Worked(scroll),
        "power": G.Field(POWER),
    }
    return psikyo.entry(G, GAME, "samuraia.zip", fields, ship, levels=4)


def add(G):
    """Puts the entry among ``G``'s games, in this process, and returns it. An environment process has to do the same before it makes the game."""
    return psikyo.add(G, game(G))
