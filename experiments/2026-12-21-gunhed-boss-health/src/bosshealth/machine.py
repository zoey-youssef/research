"""The emulator: load a state, run a frame, read RAM, and change RAM by editing a savestate. `toy.ToyMachine` has the
same methods."""

import hashlib
import os

import numpy as np


class EmulatorMachine:
    """A libretro core through the harness's `_native.Core`, one at a time in a process."""

    def __init__(self, native, core_path, rom_path, system_dir, game_toml, memory_id):
        config = native.GameConfig.parse(game_toml, "the recording's game.toml")
        self._core = native.Core(core_path, rom_path, system_dir, config.core_options, config.settle_frames, 32, 32, None, 0, "area", False, True)
        self._id = memory_id
        self._at = None

    def load(self, state):
        self._core.unserialize(state)

    def save(self):
        return self._core.serialize()

    def run(self, mask):
        self._core.run_inputs([(int(mask), 1)])

    def ram(self):
        return np.frombuffer(self._core.memory(self._id), np.uint8)

    def picture(self):
        return self._core.native_frame()

    def poke(self, state, writes):
        """``state`` with each (offset, bytes) of ``writes`` written to RAM, loaded and read back."""
        if not writes:
            self.load(state)
            return state
        if self._at is None:
            self.load(state)
            mem = self._core.memory(self._id)
            at = state.find(mem)
            if at < 0 or state.find(mem, at + 1) >= 0:
                raise RuntimeError("the savestate doesn't hold the work RAM exactly once: this core needs another way to change it")
            self._at = at
        out = bytearray(state)
        for offset, data in writes:
            out[self._at + offset : self._at + offset + len(data)] = data
        out = bytes(out)
        self.load(out)
        mem = self._core.memory(self._id)
        if any(mem[o : o + len(d)] != d for o, d in writes):
            raise RuntimeError("a value written to a savestate didn't read back")
        return out

    def close(self):
        self._core.close()


def sha(path, kind):
    with open(os.path.expanduser(path), "rb") as f:
        return hashlib.file_digest(f, kind).hexdigest()
