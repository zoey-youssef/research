"""What differs between games (`Game`) and what plan.md fixes (`Protocol`, `Bars`)."""

from dataclasses import dataclass

from .memory import Var


@dataclass(frozen=True)
class Game:
    name: str
    fps: float
    memory_id: int
    """The libretro memory that holds the work RAM (2: system RAM)."""
    views: tuple
    """The numbers to search, the narrowest first: of readings that behave alike, the first is kept, and a
    wider one would take in a neighbour's bytes."""
    boss: Var
    """Non-zero while a boss is up. A fight runs from there to the stage clear."""
    stage: Var
    """Goes up by exactly 1 when a boss is beaten. Any other change isn't a clear."""
    lives: Var
    """The ships left, the one in play included: 0 is game over."""
    full_lives: int
    ship: Var
    ship_plays: int
    """`ship`'s value while the player's ship is in play; another one when it is hit and in scenes."""
    score: Var
    shot: int
    bomb: int
    """Joypad masks."""
    dpad: int
    tap: tuple
    """Frames the shot is held and released once the recorded inputs run out."""
    turn: int = 0
    """Quarter turns counterclockwise that put the core's picture upright."""
    hidden: tuple = ()
    """(top, bottom, left, right) of the upright picture's panels with score and lives, left out of the picture test."""

    def fires(self):
        return self.shot | self.bomb


@dataclass(frozen=True)
class Protocol:
    """plan.md, "Steps". Names ending in _s are seconds of game time; ``sooner`` and ``cap`` are frames."""

    every_s: float = 3.0
    """`window_s` less `skip_s`, so that no stretch of a fight goes unwatched."""
    window_s: float = 4.0
    skip_s: float = 1.0
    min_windows: int = 3
    min_fights: int = 3
    max_without: float = 0.02
    max_refills: int = 3
    wide_window_s: float = 8.0
    wide_max_without: float = 0.10
    turret_tests: int = 600
    """High, because short-lived turrets fall in few windows and so come last."""
    core_tests: int = 40
    """How many of the addresses that fail the turret test get the core test."""
    marker_window_s: float = 8
    marker_bytes: int = 5
    turret_frames: int = 1_000_000
    turret_frames_later: int = 500_000
    core_frames: int = 4_500_000
    core_frames_later: int = 1_500_000
    test_states: int = 3
    test_passes: int = 2
    near: int = 64
    """How many bytes on either side of a counter are searched for its marker."""
    follow_falls: int = 5
    """The fewest falls with which the readout can be said to follow a fight."""
    sooner: int = 300
    cap: int = 8000
    at: tuple = (1 / 3, 2 / 3)


@dataclass(frozen=True)
class Bars:
    """plan.md, "Success criteria". The counts fit the number of held-out fights, so nothing has a default."""

    kills_sooner: int
    falls_without_shots: float
    falls_with_shots: float
    empty: float
    wins_emptied: int
    losses_not_emptied: int
    leaving_counted: int
    pixel_rate_without_shots: float
    pixel_losses_below: int
    pixel_longest_flat_s: float
