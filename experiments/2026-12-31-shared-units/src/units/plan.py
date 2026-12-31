"""What plan.md fixes: the networks, the games, the marks. Standard library only."""

from __future__ import annotations

import dataclasses

GAMES = ("gunbird", "gunhed", "batsugunsp")
WORDS = {"gunbird": "Gunbird", "gunhed": "Gunhed", "batsugunsp": "Batsugun"}
TEACHERS = {
    "gunbird": ("four-seed2", "80M", "4c02ed137af00cff8f3fa8a105fa58edc26589e0ee2bb6c32412ca6b0da38f18"),
    "gunhed": ("four-seed2", "80M", "db366b2819cf9ceac7c0757643a062e36d35e58ff4e4d2e47cb7b310f3934119"),
    "batsugunsp": ("four-seed2", "40M", "71b13ac06bc93554f25c215c043c2898038b96b941e3aa1956e44b370591441f"),
}
"""{game: (the stored run, its mark, the SHA-256 of its file)}."""
STORED = {
    "gunbird": "45307bc7ba6390197e757d927b683a78dbd801292657405cb72b430e9f98e715",
    "gunhed": "8e8c863ece74a4c1d94c87c93f719f27cbbfd2a1670ffd1428dd060e343c9d85",
    "batsugunsp": "4efb41f3a9d44b67064fbe25f5b1b9703ad2084c6f00ca0c42204d06c254c31f",
}
"""{game: the fingerprint of its teacher's 100 stored games}."""
THREE, KEPT, UNTAUGHT = "three-games", "two-games-pull-stays", "two-games"
KIND_WORDS = {THREE: "three games, teachers pulling at a quarter", KEPT: "two games, the pull kept", UNTAUGHT: "two games, untaught"}


@dataclasses.dataclass(frozen=True)
class Network:
    """A stored network. ``kind``: its training; ``state``: the argument that names its training's state folder; ``games``: what it was trained on."""

    name: str
    kind: str
    run: str
    mark: str
    sha256: str
    games: tuple


NETWORKS = (
    Network("three-games-1", THREE, "four-seed1", "60M", "b9ba02880af9617adcab30b2a867fe59cf76b7b451428d734b391f6eae5ac82e", GAMES),
    Network("three-games-2", THREE, "four-seed2", "60M", "3280a998423bb977dbf31237460fa8ccd611080962925258b3ccd96f82ad4e83", GAMES),
    Network("pull-kept-1", KEPT, "four-seed1", "40M", "8d80377ed37ceade1f912f9227d8019d9615aa23971216d0edbcef92465dc71d", GAMES[:2]),
    Network("pull-kept-2", KEPT, "four-seed2", "40M", "e82c6b4a860c2c6731d436d05e566f7bf26f7750a1a2ffdb101ec7e7e7381be7", GAMES[:2]),
    Network("untaught-1", UNTAUGHT, "four-seed1", "40M", "f2a0ceda8b238fe290f509c1e44a7251cb70eb4a54314052c55857575a4cb41f", GAMES[:2]),
    Network("untaught-2", UNTAUGHT, "four-seed2", "40M", "94f03bda9f74ae2f3ab46bd1e3a9d0674795b457343a7a576a924396b02fe063", GAMES[:2]),
)
UNTRAINED = (1, 2)
"""The first weights of the two untrained networks."""

# Measure 1.
FIFTH, BESIDE = 0.2, (0.1, 0.4)
"""The share of a layer's units that a game "uses most", and the shares that stand beside without a mark."""
SHARED, NOTHING, SURELY = 0.5, 0.2, 0.8
"""An index of at least `SHARED` can read "shared"; the made-up network must stay at or under `NOTHING`; a game's two halves must reach `SURELY`."""
SHARES = (0.0, 0.25, 0.5, 0.75, 1.0)
"""The known shares of the made-up network's mix."""
FALL = 0.05
"""From one known share to the next the index may fall by this much and no more (plan.md, changed on 2026-12-31: near 1 it levels off)."""
READ_WITH = "own damage"
"""The ranking that carries the reading (plan.md, changed on 2026-12-31); the other stands beside without marks."""
ACTIVITY, OWN = "activity", "own damage"
"""The two rankings, in the order in which the rule tries them."""
DRAWS = 200
"""Sets of units drawn by chance for the random floor."""

# Measure 2.
AHEAD = 30
"""Decisions: a ship lost within so many is the label, 2 seconds."""
READABLE = 0.6
"""A read-out fitted in the game itself must reach this area, or the pair can't be read."""
ACROSS = 0.5
"""A carried share of at least this, above the floors, "reads across"."""
PENALTY = 0.01
"""On the read-out's squared weights, beside the mean loss."""
LEAST_GAIN = 0.01
"""A read-out's own gain over chance counts as at least this when a carried share is divided by it."""


@dataclasses.dataclass(frozen=True)
class Scale:
    """``games``: stored games of each game, from start 1000, even ones to choose and fit, odd ones to measure and test; ``stored``: how many the fingerprint is over; ``one_in``: decisions kept; ``kept``: pictures
    of each game that damage is measured on; ``draws``: of the test games, for a range; ``batch``: pictures through a network at once."""

    games: int = 60
    stored: int = 100
    one_in: int = 8
    kept: int = 1000
    draws: int = 2000
    batch: int = 64
    fit_steps: int = 500


FULL = Scale()
SMOKE = Scale(games=6, stored=6, one_in=2, kept=60, draws=50, batch=16, fit_steps=60)
SEED = 1
"""The fixed number for the pictures drawn, the units drawn and the games drawn."""
START = 1000
