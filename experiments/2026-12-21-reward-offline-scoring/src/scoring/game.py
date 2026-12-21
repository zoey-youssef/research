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
    ``scroll``: offsets of the 2-byte words that move when the stage does.
    ``health``: boss-health slot: a function of {field: array} to the share of health left per row
    (NaN where it says nothing), or None, and then ``out+boss`` is "not scored".
    ``places``: clocks at which games are compared from the same place. ``seen_stages``: how many
    stages the stored agent games show; later ones are new to a bonus trained on them."""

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

    def __post_init__(self):
        names = [n for n, _ in self.fields]
        missing = [n for n in REQUIRED + (self.ready[0],) + tuple(r for r, _ in self.resources) if n not in names]
        if missing or len(set(names)) != len(names):
            raise ValueError("%s: fields missing or named twice: %s" % (self.name, missing))
        if not self.scroll:
            raise ValueError("%s needs a scroll position" % self.name)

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
)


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
)

GAMES = {g.name: g for g in (GUNBIRD, TOY)}
