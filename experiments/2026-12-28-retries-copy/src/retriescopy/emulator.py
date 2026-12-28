"""A game, a decision (4 frames, two pictures) at a time. The buttons of every frame are given from outside, after the sticky rule: drawn anew (`Sticky`) in a live game, or the
stored ones in a playback. After `rig.py` of the retry search (2026-12-27), whose games came out equal to the harness's own."""

from __future__ import annotations

import numpy as np

from . import setup

setup.use_frozen()

from boss import env, settings  # noqa: E402

PIECE, STICKY = settings.PIECE, settings.PROTOCOL["sticky_prob"]
FRAMES = PIECE * setup.HELD
"""A decision's frames, unless the time limit cuts it."""
M64 = 2**64 - 1


class Split:
    """The harness's random numbers (gth-core/src/rng.rs, SplitMix64)."""

    def __init__(self, seed):
        self.x = seed & M64

    def u64(self):
        self.x = z = (self.x + 0x9E3779B97F4A7C15) & M64
        z = ((z ^ z >> 30) * 0xBF58476D1CE4E5B9) & M64
        z = ((z ^ z >> 27) * 0x94D049BB133111EB) & M64
        return z ^ z >> 31

    def f64(self):
        return (self.u64() >> 11) / 2**53

    def below(self, n):
        t = (2**64 - n) % n
        while True:
            p = self.u64() * n
            if (p & M64) >= t:
                return p >> 64


class Sticky:
    """The test rule: on a random quarter of the frames the buttons of the frame before stay."""

    def __init__(self, split, last=0):
        self.split, self.last = split, last

    def frames(self, want, n):
        out = []
        for _ in range(n):
            if not self.split.f64() < STICKY:
                self.last = want
            out.append(self.last)
        return out


def spec_of(game, places):
    return env.Spec.of(game, dict(settings.PROTOCOL, max_episode_frames=setup.CAP), places.data, places.roms)


class Emulator:
    """``x``: what the network sees before the next decision, [H, W, 12] uint8, the oldest picture first. ``row``: the counters now. ``over``: the last ship is lost. ``cut``: the time limit."""

    def __init__(self, game, places):
        self.spec = spec_of(game, places)
        self.about = self.spec.about
        self.env = env.base(self.spec).unwrapped
        self.core, self.config = self.env._core, self.env.config
        self.buttons = [int(b) for b in self.env._joypad]

    def close(self):
        self.env.close()

    def look(self):
        return self.about.read(self.env.memory(2))

    def start(self, seed):
        """Returns the game's random numbers, used up to its first decision."""
        obs, _ = self.env.reset(seed=int(seed))
        split = Split(int(seed))
        self.capped = 1 + split.below(self.env.noop_max) + PIECE
        if self.env._capped_frames != self.capped:
            raise RuntimeError("the harness waited %d frames at the start, the copied random numbers say %d" % (self.env._capped_frames, self.capped))
        obs = np.array(obs)
        self.x = np.concatenate([obs] * 4, -1)
        self.over = self.cut = False
        self.row = self.look()
        return split

    @property
    def left(self):
        """How many frames the next decision has."""
        return min(FRAMES, setup.CAP - self.capped)

    @property
    def ended(self):
        return self.over or self.cut

    def step(self, masks):
        """One decision. A game that ends inside it is still played to the decision's end, as in the harness's test games."""
        if self.ended or len(masks) != self.left:
            raise ValueError("%d frames given, %d due, ended: %s" % (len(masks), self.left, self.ended))
        pictures = []
        for at in range(0, len(masks), PIECE):
            m = [int(b) for b in masks[at : at + PIECE]]
            if len(m) == 2 and m[0] != m[1]:
                self.core.run_inputs([(m[0], 1)])
                m = m[1:]
            pictures.append(np.array(self.core.step(len(m), m[0], 0.0)))
            self.over = self.over or bool(self.core.read_ram(self.config)[1])
        self.capped += len(masks)
        self.cut = self.capped >= setup.CAP and not self.over
        pictures += pictures[-1:] * (setup.HELD - len(pictures))
        self.x = np.concatenate([self.x[..., 6:], *pictures], -1)
        self.row = self.look()

    def save(self):
        return self.core.serialize(), self.x, self.row, self.capped, self.over, self.cut

    def load(self, saved):
        state, self.x, self.row, self.capped, self.over, self.cut = saved
        self.core.unserialize(state)
