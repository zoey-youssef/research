"""What plan.md fixes: the copies and their order, the clock, the marks. Standard library only."""

from __future__ import annotations

import dataclasses

GAME = "gunhed"
TEACHER = ("four-seed2", "80M", "db366b2819cf9ceac7c0757643a062e36d35e58ff4e4d2e47cb7b310f3934119")
"""(the stored run, its mark, the SHA-256 of its file)."""
STORED = "8e8c863ece74a4c1d94c87c93f719f27cbbfd2a1670ffd1428dd060e343c9d85"
"""`copying.prepare.fingerprint` of the teacher's 100 stored games."""
TEACHER_SHIPS, TEACHER_FRAMES = 392, 1_399_668
"""What the stored games must count to (plan.md, "The games")."""
YARDSTICK = 0.505
"""The untrained distance that every copy number is measured against."""
LOAD_TOL = 0.002
"""A copy must give its stored number again this near."""
TRIAL, MARKS = "trial", "marks"
"""The pictures a stored number was judged on: the trial's 10 games, or the 10 kept aside for the marks (`copying.prepare`)."""
TODAY, SQUARES = "today", "squares"
GAME_TOKEN, COPY_RATE = "game-token", "copy-rate"
"""The runs' folders that hold the files (`--game-token-run`, `--copy-rate-run`)."""


@dataclasses.dataclass(frozen=True)
class Copy:
    """``name``: the set's folder and the table's row. ``kind``: `TODAY` or `SQUARES`. ``stored``: its stored copy number, judged on ``judged``. ``run``, ``path``: its file in that run's folder."""

    name: str
    kind: str
    stored: float
    judged: str
    run: str
    path: str
    sha256: str
    words: str


COPIES = (
    Copy("transformer-0.66", SQUARES, 0.6582498866142613, TRIAL, GAME_TOKEN, "full/steps/trial-squares/net-0.001.pt", "28584dd37ef777dfd6000c39d66620f1ce0da81bad21451572f5b90434d4ff28", "the transformer at 0.66"),
    Copy("today-0.69", TODAY, 0.6935230301748407, TRIAL, GAME_TOKEN, "full/steps/trial-today/net-0.0003.pt", "b96fda4cbd6c4d1756704427196314e97976e82d7fc01fa34466c52aad139852", "today's network at 0.69"),
    Copy("today-0.86", TODAY, 0.86413341421302, TRIAL, GAME_TOKEN, "full/steps/trial-today/net-0.001.pt", "3cbc8532323cbc802d3d4bded07f96dec344776a1d3bcfca06f6952a4214ef3a", "today's network at 0.86"),
    Copy("today-0.93-start2", TODAY, 0.9299060350449959, MARKS, COPY_RATE, "full/steps/start-2/net-T1-0.001.pt", "cb508fb4fcdda1b6a88693e02c07dbeeca91a1aa9ace88e2718e6dd987ba839b", "today's network at 0.93, start 2"),
    Copy("today-0.93-start3", TODAY, 0.9300434558403374, MARKS, COPY_RATE, "full/steps/start-3/net-T1-0.001.pt", "c3b5e28d112d272ce28462fade81ee8665b609f2b1fd88ea0d591d78e3baa4f1", "today's network at 0.93, start 3"),
)
"""In plan.md's order."""
LANES = ((0,), (1, 2))
"""Which of the first three each of the two processes plays, in its order (plan.md, "Time")."""
EXTRAS = (3, 4)
"""Copies 4 and 5: taken by a free process, only if the set would end in time."""
PAIR, GAP, STOP, SPREAD = (0, 1), (1, 2), (0, 2), (3, 4)
"""The differences, first less second: reading 1, reading 2, the comparison the stop made, and the two copies trained alike."""

MARK = 0.15
"""Ships a minute: a difference of this size counts, and a range within it either way is "alike"."""
STILL, SQUARE = 0.25, 0.60
"""A copy parks at this share of decisions without a direction, or at this share of its play in its most used square."""
NOTE = 0.075
"""Half the mark: copies trained alike that differ by this much put a note beside both readings."""
PARKED = {"ships_per_min": 1.00, "reached_mini": 74, "return": 79.9, "still": 1.0, "places": 0.0, "most_used": 1.0}
"""The ship that never moves and only shoots (plan.md, P6); its movement is none by definition."""
RANDOM_SHIPS = 1.85
"""Random play that holds the shot (P6)."""


@dataclasses.dataclass(frozen=True)
class Scale:
    """``games``: a set's; ``limit_s``: the play's clock; ``draws``: of the starts, for a range; ``tries``: a game whose process dies is played again so often."""

    games: int = 100
    limit_s: float = 7200.0
    draws: int = 10_000
    tries: int = 3
    tick_s: float = 1.0


FULL = Scale()
