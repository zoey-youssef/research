"""A made-up shooter for the smoke: a stage that scrolls, a boss, ships, bombs, power, a picture
and sound, with the same interface as the harness's `Core`, and players of a chosen skill. It
holds nothing of any real game, so CI can run every stage of the experiment on it."""

from __future__ import annotations

import hashlib
import os

import numpy as np

from . import game as G

RATE = 48_000
PER_FRAME = RATE // 60
RAM = 64
BOSS_AT, BOSS_HEALTH, SCENE = 240, 800, 12
FIRE, BOMB, LEFT, RIGHT = 1, 1 << 8, 1 << 6, 1 << 7
_AREA = {n: (f.offset, f.size) for n, f in G.TOY.fields}
_AREA.update(scroll=(8, 2), rng=(16, 4), at=(20, 2), held=(22, 1), flash=(23, 1), scene=(24, 1), dead=(25, 1), clock=(28, 4))


class Desync(ValueError):
    """A recording didn't play as it was made."""


class ToyCore:
    """``audio``: whether it can capture sound, as a harness with the binding can."""

    def __init__(self, *, audio=True, seed=0):
        self.ram = bytearray(RAM)
        self._sound = []
        if audio:
            self.audio_capture = False
            self.take_audio = self._take_audio
        for k, v in {"lives": 3, "playing": 1, "bombs": 2, "state": 17, "rng": seed * 2654435761 % 2**32 or 1}.items():
            self[k] = v

    def __getitem__(self, name):
        o, n = _AREA[name]
        return int.from_bytes(self.ram[o : o + n], "little")

    def __setitem__(self, name, value):
        o, n = _AREA[name]
        self.ram[o : o + n] = int(value).to_bytes(n, "little")

    def _chance(self, one_in):
        self["rng"] = (self["rng"] * 1664525 + 1013904223) % 2**32
        return (self["rng"] >> 8) % one_in == 0

    def run_inputs(self, inputs):
        for mask, frames in inputs:
            for _ in range(frames):
                self._frame(mask)

    def _frame(self, mask):
        self["clock"] = self["clock"] + 1
        bomb, self["held"] = mask & BOMB and not self["held"], int(bool(mask & BOMB))
        if getattr(self, "audio_capture", False):
            t = np.arange(PER_FRAME) + self["clock"] * PER_FRAME
            tone = 6000 * np.sin(2 * np.pi * (300 + 200 * self["stage"] + 500 * self["boss"]) * t / RATE)
            noise = 12000 * np.sin(2 * np.pi * 5000 * t / RATE) if self["flash"] else 0
            self._sound.append(np.repeat((tone + noise).astype(np.int16)[:, None], 2, 1))
        if self["scene"]:
            self["scene"] = self["scene"] - 1
            if not self["scene"]:
                self["stage"], self["at"], self["playing"], self["boss"] = self["stage"] + 1, 0, 1, 0
            return
        if not self["lives"]:
            return
        if self["dead"]:
            self["dead"] = self["dead"] - 1
            if not self["dead"]:
                self["state"] = 17
        if self["flash"]:
            self["flash"] = self["flash"] - 1
        if not self["boss"]:
            self["at"] = self["at"] + 1
            self["scroll"] = self["at"]
            if self["at"] % 90 == 45:
                self["power"] = min(3, self["power"] + 1)
            if self["at"] == BOSS_AT:
                self["boss"], self["boss_health"] = 1, BOSS_HEALTH
        if bomb and self["bombs"] and self["state"] == 17:
            self["bombs"], self["flash"], self["score"] = self["bombs"] - 1, 20, self["score"] + 500
        if mask & FIRE and self["clock"] % 4 == 0 and self["state"] == 17:
            self["score"] = self["score"] + (100 if self["clock"] % 3 else 1000)
            if self["boss"]:
                self["boss_health"] = max(0, self["boss_health"] - 8 - 2 * self["power"])
                if not self["boss_health"]:
                    self["playing"], self["scene"] = 0, SCENE
                    return
        safe = LEFT if self["clock"] // 16 % 2 else RIGHT
        if self["state"] == 17 and not self["flash"] and self._chance(1 + ((60 if not mask & safe else 1200) + 40 * self["power"]) // (1 + 2 * self["boss"] + 3 * self["stage"])):
            self["lives"], self["state"], self["dead"] = self["lives"] - 1, 1, 10
            self["power"], self["bombs"] = 0, 2

    def native_frame(self):
        y, x = np.mgrid[:84, :84]
        g = (x * (3 + self["stage"]) + (y + self["scroll"]) * 2 + 90 * self["stage"]) % 160
        if self["flash"]:
            g = g // 4 + 200
        return np.repeat(g.astype(np.uint8)[:, :, None], 3, 2)

    def _take_audio(self):
        out = np.concatenate(self._sound) if self._sound else np.zeros((0, 2), np.int16)
        self._sound = []
        return out

    def memory(self, _id):
        return bytes(self.ram)

    def serialize(self):
        return b"TOYSTATE" + bytes(self.ram) + b"END"

    def unserialize(self, state):
        if state[:8] != b"TOYSTATE" or len(state) != 8 + RAM + 3:
            raise ValueError("not a toy state")
        self.ram[:] = state[8 : 8 + RAM]

    def av_info(self):
        return {"sample_rate": float(RATE)}

    def close(self):
        pass


def player(skill, seed):
    """Holds the fire button, steps to the safe side with chance ``skill``, bombs now and then."""
    rng = np.random.default_rng(seed)

    def act(core):
        safe = LEFT if core["clock"] // 16 % 2 else RIGHT
        side = safe if rng.random() < skill else (LEFT | RIGHT) - safe
        return side | (FIRE if rng.random() < 0.3 + 0.7 * skill else 0) | (BOMB if rng.random() < 0.03 else 0)

    return act


def play(folder, *, skill, seed, frameskip, max_steps, quit_at=None):
    """Plays one credit and records it in ``folder`` (as `scoring.cores.Recording` reads it).
    Returns its totals. ``quit_at``: stop after so many steps, ships left or not."""
    core = ToyCore(seed=seed)
    start, act = core.serialize(), player(skill, seed)
    idle = seed % 5 + 1
    masks, ends = [0] * (idle + frameskip), [idle, idle + frameskip]
    core.run_inputs([(0, idle + frameskip)])
    steps = 0
    while core["lives"] and steps < (quit_at or max_steps):
        mask = act(core)
        core.run_inputs([(mask, frameskip)])
        masks += [mask] * frameskip
        ends.append(len(masks))
        steps += 1
    save(folder, core, start, masks, ends)
    return {"score": core["score"], "stage": core["stage"], "lives": core["lives"], "length": steps, "frames": len(masks)}


def save(folder, core, start, masks, ends):
    """Writes the recording of a game that ``core`` has just played from the state ``start``."""
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "toy.npz"), "wb") as f:
        np.savez(f, masks=np.array(masks), ends=np.array(ends), start=np.frombuffer(start, np.uint8), digest=np.array(hashlib.sha256(core.ram).hexdigest()))


def check(folder):
    """Replays a toy recording on a core of its own: raises `Desync` when it ends elsewhere."""
    with np.load(os.path.join(folder, "toy.npz"), allow_pickle=False) as z:
        core = ToyCore()
        core.unserialize(z["start"].tobytes())
        core.run_inputs([(int(m), 1) for m in z["masks"]])
        if hashlib.sha256(core.ram).hexdigest() != str(z["digest"]):
            raise Desync("%s: the game ends in another state" % folder)
        return bytes(core.ram)
