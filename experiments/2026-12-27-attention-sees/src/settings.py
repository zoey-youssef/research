"""What plan.md fixes, in one place, and the smoke's small version of it."""

import dataclasses

H, W, PICTURES = 160, 112, 4
SCALE = 2
"""Game pixels (224 across, 320 down) per picture pixel."""
CELL = 16
"""Game pixels per cell of the convolutions' last grid."""
ROWS, COLS = 20, 14
SECOND = 30
"""Trace rows (2 frames each) in the second that both labels look at (59.29 frames a second)."""
BOX = (-6, 8, -6, 10)
"""A bullet's place against the ship's that hits: first and last pixel across, then down. 2026-12-25-color-timing's analysis/dodge/box.json (-4, 6, -4, 8), which holds 33 of 47 hits, made 2 pixels wider
all round, which holds 46."""

PROTOCOL = dict(
    frameskip=2, maxpool=False, sticky_prob=0.25, noop_max=30, obs_size=(H, W), grayscale=False, interpolation="area",
    max_episode_frames=288_000, later_episodes="reload", credits=1,
)
"""The color agents' environment, 2 frames a step (2026-12-25-color-timing, src/boss/settings.py)."""

TRAINING = ("four-seed1-20M", "four-seed1-40M", "four-seed1-80M", "levels4-seed1-20M", "levels4-seed1-40M", "points4-seed1-20M", "free4-seed1-20M", "two-seed1-20M", "two-seed1-40M", "two-seed1-80M")
UNSEEN = ("four-seed2-20M", "four-seed2-40M", "four-seed2-80M", "two-seed2-20M", "two-seed2-40M", "two-seed2-80M", "random")
HUMAN = "human"
NUMBERS = tuple(range(1000, 1100))
HIDDEN = ((0, 10, 0, 112), (10, 19, 0, 28), (148, 160, 0, 36))
"""Rows and columns of the picture that every network gets black: the score line, the life icons and the bomb count, which tell how the game stands and not what is dangerous. Room for 3 life icons and `MOST` bombs."""
MOST = 4
SPLIT = {"train": 60, "val": 10, "test": 30}
STRATA = ("hit", "course", "clear")

NETS = ("a", "a+", "a+place", "b", "b+place", "c")
CURVE_NETS = ("a", "b")
RATES = (1e-4, 3e-4, 1e-3)
RATE_SEED = 100
PLACE_WEIGHT = 0.1
"""Weight of the ship-place loss beside the two labels'."""
GAIN = 1.15
LEARNT = 0.5
"""The average precision on On course that a and b must each reach before anything is compared."""
LOOKUPS = ("bullets", "place")
"""The simple tables that a and b must beat on Hit; a third, with the ships left, is only reported."""
MARKS = (0.01, 0.02, 0.04, 0.08, 0.16, 0.32, 0.64, 1.0)
"""A run is judged on the validation games after these shares of its updates, and the best is kept."""
LOST = 1
"""Runs of a network that may diverge; with more, every comparison with it is left out."""
KB_A_MOMENT = 52
"""Measured at 50.4; what the disk must have room for before the first game is played again."""
DISK_CAP_GB, DISK_FREE_GB, RAM_CAP_GB = 1.6, 3.5, 6.0


@dataclasses.dataclass(frozen=True)
class Scale:
    draws: dict
    """Moments drawn per part and stratum: (hit, course, clear), the same number from every set of games."""
    seeds: tuple
    curve_seeds: tuple
    curve: tuple
    """Shares of the training's game numbers in the learning curve, besides all."""
    batch: int
    train_s: float
    """Seconds for all runs, their looks at the validation games included."""
    updates: int
    """Updates a run, or 0: set by the timing step."""
    boots: int
    toy_games: int
    """Made-up games per set (the smoke without --places)."""
    real_games: int
    """Games per set and split part at most, 0 for all."""
    workers: int
    """Processes that play the agents' games again, beside one for the recordings."""


FULL = Scale(
    draws={"train": (5000, 4500, 7500), "val": (600, 300, 900), "unseen": (1505, 1204, 4501), "seen": (400, 300, 900), "human": (100, 100, 200)},
    seeds=(0, 1, 2, 3), curve_seeds=(0, 1), curve=(0.25, 0.5), batch=64, train_s=8400.0, updates=0, boots=2000, toy_games=0, real_games=0, workers=2,
)
SMOKE = Scale(
    draws={"train": (30, 30, 30), "val": (20, 10, 10), "unseen": (21, 14, 21), "seen": (20, 10, 10), "human": (8, 8, 8)},
    seeds=(0, 1), curve_seeds=(0,), curve=(0.25, 0.5), batch=8, train_s=0.0, updates=4, boots=50, toy_games=6, real_games=4, workers=1,
)
