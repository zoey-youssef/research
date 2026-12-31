"""What the scorer has to know about a game: where its RAM keeps things, and the few numbers
plan.md fixes per game. RAM is read by the rewards and the measurements only, never by a policy.
Numpy only: worker processes import it under either harness."""

from __future__ import annotations

import dataclasses
from typing import Callable, Optional

import numpy as np

SYSTEM_RAM = 2
"""libretro's id of the memory the offsets are into."""

REQUIRED = ("lives", "stage", "playing", "boss", "score", "bombs")
PLACE = "place"
"""The field of a game that says where in it the ship is: one number that grows along the way, and falls when the game sets the ship back. Outside play it means nothing. A game
without this field never sets a ship back, and its scroll words say when the stage moves."""


@dataclasses.dataclass(frozen=True)
class Field:
    """``size`` bytes at ``offset``, little-endian. ``words_high_first``: a 4-byte value kept as
    two little-endian words with the high one first (a 68000 long as FBNeo stores it).
    ``equals``: the field is 1 where the value is this one, else 0; ``nonzero``: 1 where it isn't 0."""

    offset: int
    size: int = 1
    signed: bool = False
    words_high_first: bool = False
    equals: Optional[int] = None
    nonzero: bool = False

    def read(self, memory):
        raw = memory[self.offset : self.offset + self.size]
        if len(raw) != self.size:
            raise ValueError("offset %#x is outside the RAM" % self.offset)
        if self.words_high_first:
            value = int.from_bytes(raw[:2], "little") << 16 | int.from_bytes(raw[2:4], "little")
        else:
            value = int.from_bytes(raw, "little", signed=self.signed)
        if self.equals is not None:
            return int(value == self.equals)
        return int(value != 0) if self.nonzero else value


@dataclasses.dataclass(frozen=True)
class Worked:
    """A field that is worked out from several places of the memory. ``how``: memory -> a whole number."""

    how: Callable

    def read(self, memory):
        return int(self.how(memory))


@dataclasses.dataclass(frozen=True)
class Items:
    """How the items on screen are read, for measuring only. ``table``: memory -> [(slot, kind, x, y)] of them. ``strong``: the kinds that make the shot stronger; ``bomb``: those that give a bomb;
    ``near``: pixels between the ship and an item, along x and along y, at the most when it is picked up: one that goes while the ship isn't so near has left the screen. ``jump``: pixels one moves in 4
    frames at the most. ``ship``: memory -> (x, y) of the ship."""

    table: Callable
    ship: Callable
    strong: tuple
    bomb: tuple = ()
    near: int = 24
    jump: int = 16


@dataclasses.dataclass(frozen=True)
class Resource:
    """One thing a player holds, and the two values question C sets it to. ``also_low`` and
    ``also_high``: other fields set with it, for a value the game wouldn't keep otherwise.
    ``one_ship``: the arms play on with one ship, so that spare ships don't hide the effect."""

    low: int
    high: int
    also_low: tuple = ()
    also_high: tuple = ()
    one_ship: bool = True

    def pokes(self, name, side):
        value, also = (self.low, self.also_low) if side == "low" else (self.high, self.also_high)
        return {name: value, **dict(also), **({"lives": 1} if self.one_ship else {})}


@dataclasses.dataclass(frozen=True)
class Game:
    """``backend``: "harness" (a libretro core) or "toy" (scoring.toy, the smoke's).
    ``fields``: (name, Field) pairs; `REQUIRED` must be among them, and every resource.
    ``mapped``: the fields the harness maps under the same names, compared with it on every replay.
    ``scroll``: offsets of the 2-byte words that move when the stage does; empty in a game with a field of that name, or with a place.
    ``health``: boss-health slot: a function of {field: array} to the share of health left per row
    (NaN where it says nothing), or None, and then ``out+boss`` is "not scored".
    ``places``: clocks at which games are compared from the same place. ``seen_stages``: how many
    stages the stored agent games show; later ones are new to a bonus trained on them.

    ``ended``: where the word is that changes when a boss is finished, killed or gone at its time limit, or None. ``kill_points``: the points that only a boss's end pays at once, or None: then no clear counts as a
    kill. ``kill_s``: how many seconds before the clear they may come, None for the rules' own (`boss.pay`). ``levels``: how many levels the shot has, from 0. ``minis``: the places of the fights that stop the stage and aren't an area's last (`PLACE`'s numbers). ``bomb_bit``: the bit of the bomb button in
    an action's number. ``over_lag``: units of 4 frames from the hit on the last ship to the game over, at the most, as
    `powerups.analyze` looks back for it. ``bomb_rest``: such units after a bomb went off in which the button does nothing: two bombs of one ship are never closer (Gunbird's: 2026-12-23-boss-coupling;
    Gunhed's: 881 pairs in 200 games of random play and of the still ship). ``core``, ``rom``: a part of the emulator core's file name, and the game's file, for the record of what a run stood on. ``fires``: the harness's button that the agent's shot button presses. ``refills``: whether a new ship brings its bombs along, which are no items."""

    name: str
    backend: str
    fields: tuple
    scroll: tuple
    ships: int
    fps: float
    ready: tuple
    bomb_button: int
    places: tuple
    change_clock: int
    seen_stages: int
    new_stages: tuple
    resources: tuple
    mapped: tuple = ()
    frameskip: int = 4
    tie: int = 10
    row_every: int = 100
    health: Optional[Callable] = None
    ended: Optional[int] = None
    kill_points: Optional[int] = None
    kill_s: Optional[float] = None
    levels: int = 4
    minis: tuple = ()
    bomb_bit: int = 2
    over_lag: int = 17
    bomb_rest: int = 32
    core: str = ""
    rom: str = ""
    items: Optional[Items] = None
    fires: str = "shot"
    refills: bool = False

    def __post_init__(self):
        names = [n for n, _ in self.fields]
        missing = [n for n in REQUIRED + (self.ready[0],) + tuple(r for r, _ in self.resources) if n not in names]
        if missing or len(set(names)) != len(names):
            raise ValueError("%s: fields missing or named twice: %s" % (self.name, missing))
        if not self.scroll and not self.set_back and "scroll" not in names:
            raise ValueError("%s needs a scroll position or a place" % self.name)

    @property
    def set_back(self):
        """Whether the game says where the ship is (`PLACE`)."""
        return PLACE in dict(self.fields)

    def mini(self, place):
        """Whether a fight that stops the stage at ``place`` is a mini-boss's."""
        return any(abs(place - m) <= 200 for m in self.minis)

    def plays(self, row):
        """Whether a ship plays that answers the stick. ``row``: {field: value}."""
        return row[self.ready[0]] == self.ready[1]

    @property
    def columns(self):
        return [n for n, _ in self.fields] + ["scroll%d" % i for i in range(len(self.scroll))]

    def read(self, memory):
        """One row: every field, then the scroll words."""
        return [f.read(memory) for _, f in self.fields] + [int.from_bytes(memory[o : o + 2], "little") for o in self.scroll]

    def field(self, name):
        return dict(self.fields)[name]

    def steps(self, seconds):
        """Agent steps in so many seconds of play."""
        return int(round(seconds * self.fps / self.frameskip))


def _gunbird_items(memory):
    """games/gunbird/README.md in the harness: 32 slots of 22 words."""
    if memory[0x274] != 1:
        return []
    table = np.frombuffer(memory, dtype="<i2")[0x37EC // 2 :][: 22 * 32].reshape(32, 22)
    return [(slot, int(w[16]) << 16 | int(w[17]) & 0xFFFF, int(w[0]), int(w[2])) for slot, w in enumerate(table) if w[18] != -1]


GUNBIRD = Game(
    name="gunbird",
    backend="harness",
    # games/gunbird/README.md in the harness, "RAM variables"; 0x27d is gthrl.demos' boss byte,
    # 0x31c the time left at power 3 and 0x326 the ship's state (17: it plays).
    fields=(
        ("lives", Field(0x328)),
        ("stage", Field(0x26C)),
        ("playing", Field(0x274, equals=1)),
        ("boss", Field(0x27D, nonzero=True)),
        ("score", Field(0x2F4, size=4, words_high_first=True)),
        ("power", Field(0x32E)),
        ("power_time", Field(0x31C, size=2, signed=True)),
        ("bombs", Field(0x32C)),
        ("state", Field(0x326)),
    ),
    mapped=("lives", "stage", "playing", "score"),
    scroll=(0x218, 0x21C, 0x21E),  # gthrl.distance.SCROLLS["gunbird"]
    ships=3,
    fps=59.29,
    ready=("state", 17),
    bomb_button=1 << 8,
    places=(400, 1000, 1600),
    change_clock=600,
    seen_stages=1,
    new_stages=(1, 2),
    resources=(
        ("power", Resource(0, 3, also_low=(("power_time", 0),), also_high=(("power_time", 900),))),
        ("bombs", Resource(0, 3)),
        ("lives", Resource(1, 3, one_ship=False)),
    ),
    # It changes one frame after a kill's points: right on 306 stage-1 fights that ended in a clear (219 kills) and 141 lost ones. What it is for the game isn't known.
    core="fbneo",
    rom="gunbird.zip",
    ended=0x7908,
    kill_points=10_000,
    items=Items(_gunbird_items, lambda m: tuple(int.from_bytes(m[o : o + 2], "little", signed=True) for o in (0x2D8, 0x2DC)), strong=(0x3551C,), bomb=(0x35534,)),
)


# Gunhed: games/gunhed/README.md in the harness, "RAM variables", "The stage's position" and "Items". Its [ram] names the same things; `boss.look` compares the two on real games.
_OVER = 0x40


def _gunhed_plays(m):
    return m[0xC7] == 2 and m[0x375] == 0


def _gunhed_place(m):
    """1,000,000 an area, 100,000 a section and the pixels scrolled in it. The next section scrolls in before the section's number says so: from row 30 of its last rows back to 0."""
    if not _gunhed_plays(m):
        return 0
    row = m[0xA4] | m[0xA5] << 8
    return m[0x90] * 1_000_000 + m[0x91] * 100_000 + 100_000 * (m[0x1400] == 3 and m[0x90] < 9 and row < 30) + row * 8 + m[0x98]


def _gunhed_fight(m):
    """Whether a fight stops the stage, a mini-boss's too. The byte stays up for about 19 units after a ship lost in one has gone back to its section's start; no fight is that near to a start."""
    return m[0xB6] >= 5 and _gunhed_place(m) % 100_000 >= 200


def _gunhed_spot(m, k):
    """(x, y) of the object in slot ``k``, slot 0 being the ship. Each has a high byte: without it an item that crosses x = 255, or leaves below, starts again as a new one."""
    return tuple(int.from_bytes((m[low + k], m[high + k]), "little", signed=True) for low, high in ((0x11F0, 0x1220), (0x1160, 0x1190)))


def _gunhed_items(memory):
    """48 slots, an array of bytes for every value: 0x1250 says that one is a free item, and its kind that this isn't left over from another object."""
    if not _gunhed_plays(memory):
        return []
    kinds = (0x08, 0x19, 0x1A, 0x1B, 0x1C)
    return [(k, memory[0x1100 + k], *_gunhed_spot(memory, k)) for k in range(1, 48) if memory[0x1250 + k] == 0x2B and memory[0x1100 + k] in kinds]


GUNHED = Game(
    name="gunhed",
    backend="harness",
    fields=(
        ("lives", Worked(lambda m: 0 if m[0x375] == _OVER else m[0x37D] + 1)),  # the ship that flies counts too, as in Gunbird; the memory has the spare ones
        ("stage", Worked(lambda m: m[0x90] - 1)),
        ("playing", Worked(_gunhed_plays)),
        ("boss", Worked(_gunhed_fight)),
        ("score", Worked(lambda m: int(bytes(m[0x36A:0x36E]).hex()))),  # 8 decimal digits, two a byte
        ("bombs", Field(0x381)),
        (PLACE, Worked(_gunhed_place)),
        ("state", Field(0x1400, equals=3)),
        ("weapon", Field(0x37E)),
        ("power", Field(0x37F)),
        ("respawns", Field(0x389)),
    ),
    mapped=("score", "bombs"),
    scroll=(),
    ships=3,
    fps=59.82,
    ready=("state", 1),
    bomb_button=1 << 8,
    places=(400, 1000, 1600),
    change_clock=600,
    seen_stages=0,
    new_stages=(0, 1, 2),
    resources=(("bombs", Resource(0, 3)), ("lives", Resource(1, 3, one_ship=False))),
    core="mednafen_pce_fast",
    rom="Gunhed (Japan) (En).pce",
    levels=7,
    minis=(1_102_408, 2_105_880, 4_114_632, 7_000_888, 7_200_800),
    over_lag=22,
    bomb_rest=17,
    items=Items(_gunhed_items, lambda m: _gunhed_spot(m, 0), strong=(0x1A, 0x1B, 0x19)),
)

# Batsugun Special Version: games/batsugunsp/README.md in the harness, "RAM variables" and "The scroll and the bosses". Its [ram] names the same things; `boss.look` compares the two on real games.
_ROUNDS = (0, 4, 7, 9)
"""The stages passed before each of the four rounds."""


def _batsugun_in_game(m):
    """In play, at CONTINUE? or at GAME OVER; not in a demo, which scores and moves too."""
    return m[0x11FC] in (7, 8)


def _batsugun_scroll(m):
    """The place in the stage's own script. The background runs on in the fights with the bosses of stages 1 to 4, so this is 0 in a fight."""
    return int.from_bytes(m[0x13A0:0x13A2], "little") << 16 | int.from_bytes(m[0x13A2:0x13A4], "little") if m[0x5286] == 0 and m[0x11FC] == 7 else 0


def _batsugun_score(m):
    """8 decimal digits, two a byte."""
    return int("%02x%02x%02x%02x" % (m[0x1097], m[0x1096], m[0x1099], m[0x1098])) if _batsugun_in_game(m) else 0


BATSUGUN = Game(
    name="batsugunsp",
    backend="harness",
    fields=(
        ("lives", Field(0x139A)),
        ("stage", Worked(lambda m: m[0x13AA] + _ROUNDS[m[0x13A8]] if _batsugun_in_game(m) else 0)),  # stages passed, over all rounds, whether or not the boss was beaten
        ("playing", Worked(_batsugun_in_game)),
        ("boss", Worked(lambda m: m[0x5286] == 1 and _batsugun_in_game(m))),
        ("score", Worked(_batsugun_score)),
        ("bombs", Field(0x1414)),
        ("scroll", Worked(_batsugun_scroll)),
        ("power", Worked(lambda m: 0)),  # the shot's level isn't mapped
    ),
    mapped=("lives", "stage", "playing", "boss", "score", "bombs", "scroll"),
    scroll=(),
    ships=3,
    fps=59.63,
    ready=("playing", 1),
    bomb_button=1 << 8,
    places=(400, 1000, 1600),
    change_clock=600,
    seen_stages=0,
    new_stages=(0, 1, 2),
    resources=(("bombs", Resource(0, 3)), ("lives", Resource(1, 3, one_ship=False))),
    core="fbneo",
    rom="batsugun.zip",
    # In 5 whole games with a protected ship every beaten boss (29) paid 20,010 to 100,820 points in one step, 480 to 1,000 frames before the clear; none of 24 that left paid over 4,440 at once.
    kill_points=20_000,
    kill_s=20.0,
    levels=1,
    fires="aux1",
    refills=True,
    items=Items(lambda m: [], lambda m: tuple(int.from_bytes(m[o : o + 2], "little") // 128 for o in (0x13FA, 0x13F8)), strong=()),
)


def _toy_items(memory):
    """Its power rises by itself every 90 frames of the way, and a P lies there before. Every third one flies past at the edge."""
    at = memory[8] | memory[9] << 8
    there = memory[3] == 1 and not memory[2] and 25 <= at % 90 < 45
    return [(0, 0x3551C, *((100, 100) if at // 90 % 3 else (2, 200)))] if there else []


def _toy_health(columns):
    return np.where(columns["boss"] > 0, columns["boss_health"] / 800.0, np.nan)


TOY = Game(
    name="toy",
    backend="toy",
    fields=(
        ("lives", Field(0)), ("stage", Field(1)), ("boss", Field(2, nonzero=True)), ("playing", Field(3, equals=1)),
        ("score", Field(4, size=4)), ("power", Field(10)), ("bombs", Field(11)), ("state", Field(12)),
        ("boss_health", Field(14, size=2)), ("power_time", Field(26, size=2)),
    ),
    mapped=(),
    scroll=(8,),
    ships=3,
    fps=20.0,
    ready=("state", 17),
    bomb_button=1 << 8,
    places=(40, 100, 160),
    change_clock=60,
    seen_stages=1,
    new_stages=(1, 2),
    resources=(("power", Resource(0, 3, also_high=(("power_time", 900),))), ("bombs", Resource(0, 3)), ("lives", Resource(1, 3, one_ship=False))),
    tie=4,
    row_every=20,
    health=_toy_health,
    ended=34,
    kill_points=10_000,
    items=Items(_toy_items, lambda m: (100, 100), strong=(0x3551C,)),
)
TOY_BACK = dataclasses.replace(
    TOY, name="toy-back", fields=(*TOY.fields, (PLACE, Worked(lambda m: 1_000_000 * (m[1] + 1) + 4 * (m[20] | m[21] << 8))), ("weapon", Worked(lambda m: m[10] // 2))), scroll=(), ended=None, kill_points=None,
    minis=tuple(1_000_000 * k + 480 for k in range(1, 5)),
)
"""The made-up game with what Gunhed does (`boss.toy`): a mini-boss half-way, and a lost ship that goes back to the stage's start."""

GAMES = {g.name: g for g in (GUNBIRD, GUNHED, BATSUGUN, TOY, TOY_BACK)}

# Strikers 1945, the game that the runs here learn (lib/gthrl/README.md, "Strikers 1945"): its entry is lib/gthrl's, checked there on the real game.
import sys as _sys  # noqa: E402

from gthrl import strikers as _strikers  # noqa: E402

STRIKERS = _strikers.add(_sys.modules[__name__])
