"""The smoke's game: `scoring.toy` with what a boss of Gunbird does there: a kill pays 10,000 points, and
a boss that nobody kills blows up at its time limit. Also as an environment with the parts of the harness's `RetroEnv` that the training uses."""

from __future__ import annotations

import hashlib
import types

import gymnasium as gym
import numpy as np

from hold import stops
from scoring import cores
from scoring import game as G
from scoring import toy as T

LEAVES_AFTER = 330
"""Frames a boss stays."""
_UP, _ENDED = slice(32, 34), slice(34, 36)
START_SEED = 5


class Core(T.ToyCore):
    """A ship nobody steers isn't hit: a reset's wait would cost one nearly every time."""

    def _chance(self, one_in):
        return super()._chance(one_in) and not self._idle

    def _frame(self, mask):
        self._idle = not mask
        scene = self["scene"]
        super()._frame(mask)
        up = int.from_bytes(self.ram[_UP], "little")
        if self["scene"] and not scene:
            self["score"], up = self["score"] + stops.KILL_POINTS, 0
        elif self["boss"] and not self["scene"] and self["lives"]:
            up += 1
            if up >= LEAVES_AFTER:
                self["playing"], self["scene"], up = 0, T.SCENE, 0
        self.ram[_UP] = up.to_bytes(2, "little")
        if scene == T.SCENE:  # as Gunbird's word (`boss.pay.ENDED`): one frame after a boss is finished, whatever finished it
            self.ram[_ENDED] = (int.from_bytes(self.ram[_ENDED], "little") + 1).to_bytes(2, "little")


class Harness(cores.Harness):
    def __init__(self):
        super().__init__(G.TOY, {"audio": False})

    def core(self):
        return Core(audio=False)

    def check(self, recording):
        core = self.core()
        core.unserialize(recording.start)
        core.run_inputs([(int(m), 1) for m in recording.masks])
        with np.load(recording.path + "/toy.npz", allow_pickle=False) as z:
            if hashlib.sha256(core.ram).hexdigest() != str(z["digest"]):
                raise T.Desync("%s: the game ends in another state" % recording.path)
        return bytes(core.ram)


def play(folder, *, skill, seed, max_steps=900):
    """Records a credit of a player of this skill, as `scoring.toy.play` does. Returns (the stages cleared, whether the first boss was killed)."""
    core = Core(audio=False, seed=seed)
    start, act = core.serialize(), T.player(skill, seed)
    masks, ends, killed = [0] * 8, [4, 8], False
    core.run_inputs([(0, 8)])
    while core["lives"] and len(ends) < max_steps:
        mask, score, first = act(core), core["score"], core["stage"] == 0
        core.run_inputs([(mask, 4)])
        killed |= first and core["score"] - score >= stops.KILL_POINTS
        masks += [mask] * 4
        ends.append(len(masks))
    T.save(folder, core, start, masks, ends)
    return core["stage"], killed


def mask_of(action):
    return (T.FIRE if action & 1 else 0) | (T.BOMB if action & 2 else 0) | (T.LEFT if action & 4 else T.RIGHT)


class Env(gym.Env):
    """Actions: shot (1), bomb (2), left instead of right (4)."""

    n_actions = 8
    config = types.SimpleNamespace(ram_names=["lives", "stage", "score", "playing"], reset_inputs=[])
    credits = 1

    def __init__(self, protocol):
        self.p = protocol
        self.frameskip = protocol["frameskip"]
        self.observation_space = gym.spaces.Box(0, 255, (*protocol["obs_size"], 1 if protocol["grayscale"] else 3), np.uint8)
        self.action_space = gym.spaces.Discrete(self.n_actions)
        self._core = Core(audio=False, seed=START_SEED)
        self._start = self._core.serialize()
        self._rng, self.recordings = np.random.default_rng(0), []

    def memory(self, _id):
        return self._core.memory(_id)

    def _out(self):
        h, w = self.p["obs_size"]
        info = {"episode_frame": self._frame, "credit": 1, "ram": {n: self._core[n] for n in self.config.ram_names}}
        return self._core.native_frame()[:h, :w, : self.observation_space.shape[2]].copy(), info

    def reset(self, *, seed=None, options=None):
        if seed is not None:
            self._rng = np.random.default_rng(seed)
        self._core.unserialize((options or {}).get("state", self._start))
        self._frame, self._held = 1 + int(self._rng.integers(self.p["noop_max"])) + self.frameskip, 0
        self._core.run_inputs([(0, self._frame)])
        return self._out()

    def step(self, action):
        if self._rng.random() >= self.p["sticky_prob"]:
            self._held = mask_of(int(action))
        self._core.run_inputs([(self._held, self.frameskip)])
        self._frame += self.frameskip
        obs, info = self._out()
        return obs, 0.0, not self._core["lives"], self._frame >= self.p["max_episode_frames"], info
