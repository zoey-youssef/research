"""What the experiment fixes (plan.md): the games, the networks, the recipe and its steps. Its marks are in `marks`. Standard library only."""

from __future__ import annotations

import dataclasses
import math
import random

GAMES = ("gunbird", "gunhed", "batsugunsp")
"""In the order of the numbers that tell a network its game."""
JUDGE = "gunhed"
"""The game that the marks are about, and the one that T1 copies."""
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
"""{game: `prepare.fingerprint` of its teacher's stored games}."""
YARDSTICK = {"gunbird": 1.022, "gunhed": 0.505, "batsugunsp": 0.373}
"""The stored untrained distances: every network's distance is measured against them."""
NEAR_YARDSTICK = 0.002
"""An untrained network of today's kind, begun as the stored one was, must stand this near to them on the pictures kept aside."""


@dataclasses.dataclass(frozen=True)
class Network:
    """``kind``: "today" (convolutions and a last layer) or "squares" (`gthrl.squares.Squares`). ``games``: what it copies. ``own``: whether each game has vectors of its own. ``cost``: seconds for an update on
    256 pictures on the Mac (plan.md, P12), for the expected end only."""

    kind: str
    games: tuple
    own: bool
    cost: float


T, C, B, T1, B1 = "T", "C", "B", "T1", "B1"
NETWORKS = {
    T: Network("today", GAMES, False, 0.215),
    C: Network("squares", GAMES, True, 0.83),
    B: Network("squares", GAMES, False, 0.83),
    T1: Network("today", (JUDGE,), False, 0.215),
    B1: Network("squares", (JUDGE,), False, 0.83),
}

LOW, HIGH = 3e-4, 1e-3
"""The learning rates: the stored copies', and the best of the trial of 2026-12-30-game-token."""
STORED_COPIES = {"T": {"gunbird": 0.7821065381593615, "gunhed": 0.7974292491241969, "batsugunsp": 0.9259028817458629}, "T1": {"gunhed": 0.8891672541621758}}
"""What the stored copies closed after 4,000 updates at 0.0003, one start (2026-12-29-three-games)."""
EMULATORS_S = 1.1
"""The least that an update can take on the Mac: it uses up about 512 decisions of each game, and an emulator plays 470 to 740 a second."""
LIMIT_H = 9.0
"""The run ends itself after so many hours in which a step was running: plan.md's budget."""
LAST = 0.05
"""The share of the learning rate that the cosine comes down to."""
TRIAL_START, MEMORY_START, SPEED_START = 100, 101, 102
"""The numbers of the starts that count for nothing else."""


@dataclasses.dataclass(frozen=True)
class Scale:
    """``games``, ``aside``: played by each teacher, and kept away from the networks; the trial keeps as many others. ``updates``, ``trial``, ``memory``: how long a start, a part of the trial and the memory
    check are; ``warm``: over how many the learning rate rises. ``batch``: decisions of each game in an update; ``part``: how many go through a transformer at once. ``slots``: pictures of each game held at once;
    each is used ``uses`` times and is one in ``keep`` of the decisions played back; after ``segment`` updates all are thrown away, and the next ones depend on the start and the segment only. ``look``: updates
    between two measurements, on ``looked`` decisions of each game, and ``memory_look`` in the memory check; ``tell``: between two lines in the log. The rest is the transformer's shape."""

    games: int = 100
    aside: int = 10
    updates: int = 4000
    trial: int = 1500
    memory: int = 500
    starts: int = 3
    warm: int = 200
    batch: int = 256
    part: int = 64
    slots: int = 1024
    uses: int = 3
    keep: int = 6
    segment: int = 500
    look: int = 250
    memory_look: int = 50
    looked: int = 1024
    tell: int = 50
    square: int = 8
    width: int = 128
    blocks: int = 4
    head_width: int = 16


FULL = Scale()
SMOKE = Scale(games=6, aside=1, updates=16, trial=8, memory=8, starts=2, warm=4, batch=16, part=6, slots=48, keep=2, segment=8, look=4, memory_look=2, looked=24, tell=2, square=12, width=16, blocks=1, head_width=8)
SCALES = {"full": FULL, "speed": dataclasses.replace(FULL, updates=60, trial=60, look=30, tell=20), "smoke": SMOKE, "rehearsal": dataclasses.replace(FULL, updates=24, trial=12, memory=10, starts=2, warm=4, segment=16, look=8, memory_look=2, tell=4)}
"""By name. The rehearsal is the whole plan on the real games and the real networks, a few updates long."""


@dataclasses.dataclass(frozen=True)
class Step:
    """A process's work. ``learners``: ((label, network, first learning rate), ...), trained side by side on the same pictures; ``start``: the number that gives the first weights and the order of the pictures.
    ``trial``: it learns from fewer games and is judged on the trial's own, and a learner whose numbers stop being finite drops out instead of ending the run.
    ``anew``: after an interruption it begins again: the memory of two processes says nothing about one."""

    name: str
    learners: tuple
    start: int
    updates: int
    look: int
    trial: bool = False
    anew: bool = False

    @property
    def games(self):
        return tuple(g for g in GAMES if any(g in NETWORKS[n].games for _, n, _ in self.learners))

    def seconds(self):
        """What it should take on the Mac: 4% more for looks and waiting, and a minute for starting."""
        return self.updates * max(EMULATORS_S, sum(NETWORKS[n].cost * len(NETWORKS[n].games) for _, n, _ in self.learners)) * 1.04 + 60


def number(game):
    """What tells a network its game. Always taken from here, where an unknown game raises: on the Mac's graphics card a wrong number doesn't."""
    return GAMES.index(game)


def label(rate):
    return "%g" % rate


def copy(network, rate):
    """The name of ``network`` trained at ``rate``."""
    return "%s-%s" % (network, label(rate))


def _step(name, start, updates, look, rates, **more):
    return Step(name, tuple((copy(n, r), n, r) for r in rates for n in (T, T1)), start, updates, look, **more)


def memory_step(scale, together=True):
    """What a start trains in one process, for the memory it takes."""
    return _step("memory" if together else "memory-pairs", MEMORY_START, scale.memory, scale.memory_look, (LOW, HIGH) if together else (HIGH,), anew=True)


def start_steps(scale, k, together=True, prefix="start"):
    """Start ``k``: all four copies side by side, or a pair for each rate, one after the other. The pictures and the first weights depend on ``k`` alone, so both give the same."""
    name = "%s-%d" % (prefix, k)
    if together:
        return [_step(name, k, scale.updates, scale.look, (LOW, HIGH))]
    return [_step("%s-%s" % (name, label(r)), k, scale.updates, scale.look, (r,)) for r in (LOW, HIGH)]


def split(seeds, aside):
    """(the games kept aside for the marks, the trial's own, the others): the same for every teacher, by chance. The first are the stored copy test's."""
    order = list(seeds)
    random.Random(0).shuffle(order)
    return sorted(order[:aside]), sorted(order[aside : 2 * aside]), sorted(order[2 * aside :])


def learned(seeds, aside, trial):
    """The games to learn from: all but the marks', and in the trial all but its own too."""
    marks, own, rest = split(seeds, aside)
    return rest if trial else sorted(own + rest)


def rate(update, updates, top, warm):
    """The learning rate of update ``update``, counted from 0: a cosine from ``top`` to `LAST` of it, times a line that rises over the first ``warm`` updates."""
    return min(1.0, (update + 1) / warm) * top * (LAST + (1 - LAST) * 0.5 * (1 + math.cos(math.pi * update / updates)))


def closed(distance, untrained):
    """How much of the untrained network's distance to the teacher is closed: 0 is untrained, 1 is the teacher itself."""
    if not untrained > 0:
        raise ValueError("an untrained network at distance %s: nothing to close" % untrained)
    return 1 - distance / untrained
