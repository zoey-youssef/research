"""What the experiment rests on: the two games and their agents, where the stored games lie, and the frozen code they were made with.

The environment, the counters and the network are those of 2026-12-26-gunhed-color, imported from that finished experiment. Its `src` tree is pinned here, so `inputs.src` of this experiment binds it too."""

from __future__ import annotations

import dataclasses
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
FROZEN = "experiments/2026-12-26-gunhed-color/src"
FROZEN_TREE = "e6553ae2656f20c2c75d8f7e4d8298ec8f945005"

CAP = 36_000
"""Frames: the 10-minute limit of the games with retries, here for every game. No stored plain Gunbird game came near it (the longest lasted 3.7 minutes)."""
HELD = 2
"""Pieces a decision."""
RUN = "four-seed1"
"""Agent 1 of each game."""


@dataclasses.dataclass(frozen=True)
class About:
    name: str
    mark: str
    snapshot: str
    """The agent's id: the one that made the games with retries."""
    trained: str
    """Under the stored folder: the agent's run folder."""
    plain: str
    """Under the stored folder: its 100 stored test games."""
    stretch: str
    """Where points and ships are compared: `counting.STRETCHES`."""


GAMES = {
    "gunbird": About("gunbird", "80M", "325d6b27251f46598728ff0d259c936b", "color-timing/chain/trained", "color-timing/checkout/runs/2026-12-25-color-timing/games/games/four-seed1-80M", "stage 1"),
    "gunhed": About("gunhed", "40M", "d33e49c35afe4aacbd3f753335211f53", "gunhed-color/chain/trained", "gunhed-color/checkout/runs/2026-12-26-gunhed-color/games-4/games/four-seed1-40M", "before the first mini-boss"),
}
RETRIES = "retry-search/games"
KINDS = ("own", "pushed")
RETRY_SEEDS = tuple(range(1000, 1020))
PLAIN_SEEDS = tuple(range(1000, 1100))
TEST_SEEDS = tuple(range(2000, 2100))


@dataclasses.dataclass(frozen=True)
class Places:
    """Folders outside the repo. ``stored``: holds the folders that `GAMES` and `RETRIES` name; ``data``: the harness's data folder (its cores); ``roms``."""

    stored: str
    data: str
    roms: str


def use_frozen():
    """Puts the frozen code on the path, behind this experiment's own."""
    path = os.path.join(REPO, FROZEN)
    if path not in sys.path:
        sys.path.append(path)


def check_frozen():
    """The frozen code is the pinned tree, on disk too."""
    git = lambda *a: subprocess.run(["git", "-C", REPO, *a], check=True, capture_output=True, text=True).stdout.strip()
    tree = git("rev-parse", "HEAD:" + FROZEN)
    if tree != FROZEN_TREE:
        raise RuntimeError("%s is tree %s, not the pinned %s" % (FROZEN, tree, FROZEN_TREE))
    if git("status", "--porcelain", "--", FROZEN):
        raise RuntimeError("%s has changes on disk" % FROZEN)
