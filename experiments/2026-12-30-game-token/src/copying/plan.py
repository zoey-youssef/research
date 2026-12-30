"""What the copy test fixes, and its marks (plan.md, "The copy test, before the night"). Standard library only."""

from __future__ import annotations

import dataclasses
import math
import random

GAMES = ("gunbird", "gunhed", "batsugunsp")
TEACHERS = {
    "gunbird": ("four-seed2", "80M", "4c02ed137af00cff8f3fa8a105fa58edc26589e0ee2bb6c32412ca6b0da38f18"),
    "gunhed": ("four-seed2", "80M", "db366b2819cf9ceac7c0757643a062e36d35e58ff4e4d2e47cb7b310f3934119"),
    "batsugunsp": ("four-seed2", "40M", "71b13ac06bc93554f25c215c043c2898038b96b941e3aa1956e44b370591441f"),
}
"""{game: (the stored run, its mark, the SHA-256 of its file)}: the teachers of agent 1 in the training."""
JOINT = "joint"
"""The name of the copy of all the games; a single copy has its game's."""
RATE, LAST = 3e-4, 0.05
"""The first learning rate, and the share of it that a cosine comes down to."""
AGAIN = 0.5
"""The second round begins at this share of `RATE`, and ends where the first did."""
ROOM, NEAR, FAR = 0.80, 0.05, 0.10
"""Room enough: the joint copy closes at least `ROOM` in every game, and at most `NEAR` less than the single one. Not enough: at least `FAR` less in some game."""
CLOSE = 0.02
"""A game that meets a mark by less than this is named: for Batsugun a repeat with the 80M teacher is then the supervisor's to decide."""
ENOUGH, NOT, BETWEEN = "room enough", "not enough", "between"
SLACK = 1e-9


@dataclasses.dataclass(frozen=True)
class Scale:
    """``games``, ``aside``: played by each teacher, and kept away from the copies. ``updates``: of a round; ``batch``: decisions of each game in one. ``slots``: pictures of each game held at once; each is
    used ``uses`` times and is one in ``keep`` of the decisions played back. ``look``: updates between two measurements on ``looked`` decisions of each game's games aside."""

    games: int = 100
    aside: int = 10
    updates: int = 4000
    batch: int = 256
    slots: int = 1536
    uses: int = 3
    keep: int = 6
    look: int = 250
    looked: int = 1024


SCALES = {"full": Scale(), "speed": Scale(updates=60, look=30), "smoke": Scale(games=6, aside=2, updates=60, batch=32, slots=128, keep=2, look=20, looked=96)}


def split(seeds, aside):
    """(the games kept aside, the others): the same for every teacher, by chance."""
    order = list(seeds)
    random.Random(0).shuffle(order)
    return sorted(order[:aside]), sorted(order[aside:])


def rate(update, updates):
    """The learning rate of update ``update``, counted from 0 over all rounds of ``updates`` each."""
    turn, k = divmod(update, updates)
    top, end = RATE * (AGAIN if turn else 1), RATE * LAST
    return end + (top - end) * 0.5 * (1 + math.cos(math.pi * k / updates))


def closed(distance, untrained):
    """How much of the untrained network's distance to the teacher is closed: 0 is untrained, 1 is the teacher itself."""
    if not untrained > 0:
        raise ValueError("an untrained network at distance %s: nothing to close" % untrained)
    return 1 - distance / untrained


def reading(joint, single):
    """The plan's word for {game: distance closed} of the joint copy and of the single ones."""
    if set(joint) != set(single) or not joint:
        raise ValueError("other games in the joint copy than alone: %s, %s" % (sorted(joint), sorted(single)))
    if not all(math.isfinite(x) for x in (*joint.values(), *single.values())):
        raise ValueError("a number that isn't finite")
    if any(single[g] - joint[g] >= FAR - SLACK for g in joint):
        return NOT
    return ENOUGH if all(joint[g] >= ROOM - SLACK and single[g] - joint[g] <= NEAR + SLACK for g in joint) else BETWEEN


def tight(joint, single):
    """{game: how far it is inside "room enough", below 0 for a miss}, of the games that miss it or meet it by less than `CLOSE`."""
    room = {g: min(joint[g] - ROOM, NEAR - (single[g] - joint[g])) for g in joint}
    return {g: x for g, x in room.items() if x < CLOSE}
