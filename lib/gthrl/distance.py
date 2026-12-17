"""How far each ship gets in a scrolling shooter: frames in which the stage advances.

Frames survived isn't distance, because a boss fight stops the stage. `ShipClock` counts only
the frames outside boss fights and outside the scenes between stages, and gives each ship the
count at which it was lost. `StageClock` runs one on an evaluation environment; what it reads
from RAM goes to the results only, never to a policy. README.md, "Distance". Torch-free.
"""

from __future__ import annotations

import gymnasium as gym

SYSTEM_RAM = 2
"""libretro's id of the memory `gthrl.demos.DemoGame`'s offsets are into."""


class ShipClock:
    """Fed one observation after another: ``advance(frames, playing, boss, lives, stage)``.

    ``frames`` is how many passed since the last observation; they count when this one shows
    play and no boss, so the clock is exact to an observation's frames. A ship lost on an
    observation scores the clock including that observation's frames.
    """

    def __init__(self, ships, *, playing, boss, lives, stage, frames):
        self.ships = int(ships)
        self.clock = int(frames) if playing and not boss else 0
        self.lost, self.gained, self.bosses = [], 0, []
        self.lives, self.stage, self.boss = int(lives), int(stage), bool(boss)
        if boss:
            raise ValueError("a game starts with a boss up: the boss byte is wrong")

    def advance(self, frames, *, playing, boss, lives, stage):
        if playing and not boss:
            self.clock += int(frames)
        if boss and not self.boss:
            self.bosses.append({"stage": int(stage), "clock": self.clock, "ships_left": self.ships + self.gained - len(self.lost)})
        change = int(lives) - self.lives
        if change < 0:
            self.lost += [self.clock] * -change
        self.gained += max(0, change)
        self.lives, self.stage, self.boss = int(lives), int(stage), bool(boss)

    def summary(self):
        """``distance``, the mean over the ships (the extra ones a game gave included) of the
        clock when each was lost, or at the end; ``ships``, those numbers in order; ``clock``, its
        last value; ``bosses``, the stage, clock and ships left at each boss's entrance."""
        total = self.ships + self.gained
        if len(self.lost) > total:
            raise ValueError("%d ships lost of %d" % (len(self.lost), total))
        ships = self.lost + [self.clock] * (total - len(self.lost))
        return {"distance": sum(ships) / total, "ships": ships, "clock": self.clock, "bosses": list(self.bosses)}


class StageClock(gym.Wrapper):
    """A `ShipClock` on a ``RetroEnv`` (flat or dict actions, one credit), restarted by `reset`.

    Args:
        boss: the offset in system RAM of a byte that is non-zero while a boss is up
            (`gthrl.demos.GAMES`).
        ships: how many a game gives.

    The game's RAM map must have ``playing``, ``lives`` and ``stage``. The clock starts where
    the reset script ends, so the random no-op frames count and every game's clock shows the same
    point of the stage.
    """

    kind = "no_boss"

    def __init__(self, env, *, boss, ships):
        super().__init__(env)
        self._offset, self._ships = int(boss), int(ships)
        self._clock = None
        base = env.unwrapped
        if base.credits != 1:
            raise ValueError("StageClock is for games of one credit, not credits=%r" % (base.credits,))
        missing = {"playing", "lives", "stage"} - set(base.config.ram_names)
        if missing:
            raise ValueError("StageClock needs the RAM variables %s" % sorted(missing))
        self._script = sum(frames for _, frames in base.config.reset_inputs or [])

    def _read(self, info):
        ram = info["ram"]
        return {"playing": bool(ram["playing"]), "boss": self.unwrapped.memory(SYSTEM_RAM)[self._offset] != 0, "lives": ram["lives"], "stage": ram["stage"]}

    def reset(self, **kwargs):
        obs, info = self.env.reset(**kwargs)
        self._frame = int(info["episode_frame"])
        self._clock = ShipClock(self._ships, frames=self._frame - self._script, **self._read(info))
        return obs, info

    def step(self, action):
        obs, reward, terminated, truncated, info = self.env.step(action)
        frame = int(info["episode_frame"])
        self._clock.advance(frame - self._frame, **self._read(info))
        self._frame = frame
        return obs, reward, terminated, truncated, info

    def summary(self):
        """The game's so far (`ShipClock.summary`), and ``clock_kind``, the clock it was measured
        with: "no_boss"."""
        if self._clock is None:
            raise ValueError("no game has been played")
        return {**self._clock.summary(), "clock_kind": self.kind}
