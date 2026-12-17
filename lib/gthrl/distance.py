"""How far each ship gets in a scrolling shooter: frames in which the stage advances.

Frames survived isn't distance, because a boss fight stops the stage. `ShipClock` counts only
the frames outside boss fights and outside the scenes between stages, and gives each ship the
count at which it was lost. Two wrappers run one on an evaluation environment: `ScrollClock`, for
a game whose scroll position is known, leaves out every frame in which the stage stands still;
`StageClock`, for the others, takes "no boss" to mean that it moves. What they read from RAM goes
to the results only, never to a policy. README.md, "Distance". Torch-free.
"""

from __future__ import annotations

from dataclasses import dataclass

import gymnasium as gym

SYSTEM_RAM = 2
"""libretro's id of the memory `gthrl.demos.DemoGame`'s offsets are into."""


@dataclass(frozen=True)
class Scroll:
    """Where a game keeps its stage's position.

    Args:
        words: the offsets in system RAM of 2-byte words, the background layers' positions. The
            stage moved when any of them differs from the last observation, in either direction.
        every: the frames between observations must be a multiple of this: enough for a moving
            stage to change a word, and whole periods of a shake of the screen, which then
            cancels out.
    """

    words: tuple
    every: int


SCROLLS = {
    # One layer's y, the other's y and its x. Stage 4 moves only the first, most of stages 5 and 6
    # only the others. Found in recordings of all 7 stages of loop 1 (README.md, "Distance").
    "gunbird": Scroll(words=(0x218, 0x21C, 0x21E), every=4),
}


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

    It counts every frame of play without a boss, also those in which the stage has stopped and
    the boss is still to come. Use `ScrollClock` for a game in `SCROLLS`.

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

    def _moved(self):
        """Whether the stage moved since the last call, as far as this clock can tell."""
        return True

    def reset(self, **kwargs):
        obs, info = self.env.reset(**kwargs)
        self._frame = int(info["episode_frame"])
        self._moved()  # from here on
        self._clock = ShipClock(self._ships, frames=self._frame - self._script, **self._read(info))
        return obs, info

    def step(self, action):
        obs, reward, terminated, truncated, info = self.env.step(action)
        frame = int(info["episode_frame"])
        self._clock.advance(frame - self._frame if self._moved() else 0, **self._read(info))
        self._frame = frame
        return obs, reward, terminated, truncated, info

    def summary(self):
        """The game's so far (`ShipClock.summary`), and ``clock_kind``, the clock it was measured
        with: "no_boss" or "scroll"."""
        if self._clock is None:
            raise ValueError("no game has been played")
        return {**self._clock.summary(), "clock_kind": self.kind}


class ScrollClock(StageClock):
    """A `StageClock` that also leaves out the frames in which the stage stands still.

    An observation's frames count when it shows play, no boss and a stage that moved since the
    last one. The boss byte is still needed: a boss fight can scroll the background too.

    Args:
        scroll: the game's `Scroll` (`SCROLLS`).

    The no-op frames after the reset script count without a check, as no observation shows them.
    A game's last observation can be cut short by the frame cap, and may then miss a slow stage's
    move: at most ``scroll.every`` - 1 frames.
    """

    kind = "scroll"

    def __init__(self, env, *, boss, ships, scroll):
        super().__init__(env, boss=boss, ships=ships)
        if not scroll.words:
            raise ValueError("a Scroll needs at least one word")
        self._scroll, self._position = scroll, None
        self._check_frameskip()

    def _check_frameskip(self):
        if self.unwrapped.frameskip % self._scroll.every:
            raise ValueError("this game's clock needs observations of a multiple of %d frames, not %d" % (self._scroll.every, self.unwrapped.frameskip))

    def _moved(self):
        self._check_frameskip()  # it can be set between steps
        memory = self.unwrapped.memory(SYSTEM_RAM)
        position = [bytes(memory[w : w + 2]) for w in self._scroll.words]
        if any(len(p) != 2 for p in position):
            raise ValueError("a scroll word of %s is outside the %d bytes of system RAM" % (self._scroll.words, len(memory)))
        before, self._position = self._position, position
        return position != before
