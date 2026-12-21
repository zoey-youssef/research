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
    """Non-zero while a boss is up."""
    stage: Var
    """Goes up when a boss is beaten."""
    lives: Var
    full_lives: int
    ship: Var
    ship_plays: int
    """`ship`'s value while the player's ship is in play; another one when it is hit and in scenes."""
    score: Var
    shot: int
    bomb: int
    """Joypad masks."""
    dpad: int = 0xF0
    tap: tuple = (3, 3)
    """Frames the shot is held and released once the recorded inputs run out."""
    turn: int = 0
    """Quarter turns counterclockwise that put the core's picture upright."""
    hidden: tuple = ()
    """(top, bottom, left, right) of the upright picture's panels with score and lives, left out of the picture test."""

    def fires(self):
        return self.shot | self.bomb


@dataclass(frozen=True)
class Protocol:
    """plan.md, "Steps". Times in seconds of game time."""

    every_s: float = 5.0
    window_s: float = 4.0
    skip_s: float = 1.0
    min_windows: int = 5
    min_fights: int = 3
    max_without: float = 0.02
    max_refills: int = 3
    wide_window_s: float = 8.0
    wide_max_without: float = 0.10
    max_tested: int = 40
    test_states: int = 3
    test_passes: int = 2
    """Of `test_states`, how many must clear sooner for an address to pass (the plan doesn't say; fixed before the run)."""
    max_parts: int = 8
    sooner: int = 300
    cap: int = 8000
    at: tuple = (1 / 3, 2 / 3)


@dataclass(frozen=True)
class Bars:
    """plan.md, "Success criteria"."""

    kills_sooner: int = 13
    falls_without_shots: float = 0.02
    falls_with_shots: float = 0.5
    empty: float = 0.05
    wins_emptied: int = 7
    losses_not_emptied: int = 3
    pixel_rate_without_shots: float = 0.2
    pixel_losses_below: int = 3
    pixel_longest_flat_s: float = 15.0
