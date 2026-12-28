"""Recordings and the emulator that plays them, for the harness's games and the toy alike."""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np

from . import game as G
from . import steps

SIDE = 84


class Recording:
    """A recording's buttons (a RetroPad mask a frame), start state and step ends.

    An agent's recording marks its steps: first the reset's frames with nothing held, then the
    first observation's, then ``frameskip`` frames for each action. ``ends`` starts at the first
    observation. A person's marks every frame, so its
    steps are cut here, and the odd frames go before the first observation too."""

    def __init__(self, path, frameskip):
        self.path = str(path)
        if os.path.exists(os.path.join(self.path, "toy.npz")):
            with np.load(os.path.join(self.path, "toy.npz"), allow_pickle=False) as z:
                self.masks, ends, self.start = z["masks"], z["ends"], z["start"].tobytes()
        else:
            data = np.frombuffer(unzstd(os.path.join(self.path, "inputs.bin")), dtype=np.uint8)
            if data[:8].tobytes() != b"GTHINPUT" or (len(data) - 8) % 3:
                raise ValueError("%s: not an inputs.bin" % self.path)
            f = data[8:].reshape(-1, 3)
            self.masks = f[:, 0].astype(np.int64) | f[:, 1].astype(np.int64) << 8
            ends = np.flatnonzero(f[:, 2] & 1) + 1
            self.start = unzstd(os.path.join(self.path, "start.state"))
        n = len(self.masks)
        if n and len(ends) == n and (np.diff(ends) == 1).all():
            ends = np.arange(n % frameskip, n + 1, frameskip)
        elif n:
            if len(ends) < 2 or ends[-1] != n or (np.diff(ends) != frameskip).any():
                raise ValueError("%s: steps that aren't %d frames" % (self.path, frameskip))
            ends = ends[1:]
        self.ends = np.asarray(ends, dtype=np.int64)


def unzstd(path):
    import zstandard

    with open(path, "rb") as f:
        return zstandard.ZstdDecompressor().decompressobj().decompress(f.read())


class Harness:
    """Makes cores. ``where``: {"core", "rom", "system", "games"} for the harness's games (paths),
    {"audio": bool} for the toy."""

    def __init__(self, game, where):
        self.game, self.where, self.config = game, where, None
        if game.backend == "harness":
            from gtharness import _native

            self.config = _native.GameConfig.load(Path(where["games"]) / game.name / "game.toml")

    def core(self):
        if self.game.backend == "toy":
            from . import toy

            return toy.ToyCore(audio=self.where.get("audio", True))
        from gtharness import _native

        w, c = self.where, self.config
        return _native.Core(w["core"], w["rom"], w["system"], c.core_options, c.settle_frames, 1, 1, None, 0, "area", False, False)

    def check(self, recording):
        """Replays a recording against its own checks; raises at the first that differs. Returns
        the RAM it ends with. No other core may be open: a process holds one."""
        if self.game.backend == "toy":
            from . import toy

            return toy.check(recording.path)
        from gtharness import _native

        r = _native.Replayer(recording.path, self.where["core"], self.where["rom"], self.where["system"], 1, 1, None, 0, "area")
        try:
            r.run_to_end()
            return bytes(r.memory(G.SYSTEM_RAM))
        finally:
            r.close()

    def compare_mapped(self, core, row):
        """Raises unless the harness's own RAM map reads what `Game.fields` does."""
        if self.config is None or not self.game.mapped:
            return
        values, _ = core.read_ram(self.config)
        ours = dict(zip(self.game.columns, row))
        for name in self.game.mapped:
            if values[name] != ours[name]:
                raise ValueError("%s is %d here and %d in the harness's map" % (name, ours[name], values[name]))


def small_grey(frame):
    """An RGB frame as SIDE x SIDE grey, each pixel the mean of its block."""
    f = np.asarray(frame)
    g = (f[..., 0].astype(np.uint32) * 77 + f[..., 1].astype(np.uint32) * 150 + f[..., 2].astype(np.uint32) * 29) >> 8
    edges = [np.arange(SIDE + 1) * n // SIDE for n in g.shape]
    if min(g.shape) < SIDE:
        raise ValueError("a frame of %s is smaller than %d" % (g.shape, SIDE))
    s = np.add.reduceat(np.add.reduceat(g, edges[0][:-1], 0), edges[1][:-1], 1)
    return (s // (np.diff(edges[0])[:, None] * np.diff(edges[1])[None])).astype(np.uint8)


def has_audio(core):
    return hasattr(core, "audio_capture") and hasattr(core, "take_audio")


def replay(harness, path, *, frames=False, audio=False, state_when=None):
    """Plays a recording once more, after `Harness.check`, and reads it.

    Returns {"table", "frames" ([rows, 84, 84] or None), "spectra" ([rows, bands], or None without
    ``audio`` or a core that captures it), "state"}. ``state_when(table row dict)``: the savestate
    of the first row it says yes to."""
    game = harness.game
    rec = Recording(path, game.frameskip)
    if not len(rec.masks):
        raise ValueError("%s: an empty recording" % path)
    ended = harness.check(rec)
    core = harness.core()
    try:
        core.unserialize(rec.start)
        captures = audio and has_audio(core)
        if captures:
            from . import bonus  # not copied here: nothing asks for the sound

            core.audio_capture = True
            filters = bonus.mel_filters(core.av_info()["sample_rate"])
        start = game.read(core.memory(G.SYSTEM_RAM))
        harness.compare_mapped(core, start)
        rows, passed, held, pictures, spectra, state = [], [], [], [], [], None
        begin = 0
        for end in rec.ends.tolist():
            masks = rec.masks[begin:end].tolist()
            if masks:
                core.run_inputs([(m, 1) for m in masks])
            row = game.read(core.memory(G.SYSTEM_RAM))
            rows.append(row)
            passed.append(end - begin)
            held.append(int(np.bitwise_or.reduce(rec.masks[begin:end])) if masks else 0)
            if frames:
                pictures.append(small_grey(core.native_frame()))
            if captures:
                spectra.append(bonus.spectrum(core.take_audio(), filters))
            if state_when is not None and state is None and state_when(dict(zip(game.columns, row))):
                state = bytes(core.serialize())
            begin = end
        harness.compare_mapped(core, rows[-1])
        if bytes(core.memory(G.SYSTEM_RAM)) != ended:
            raise ValueError("%s: reading it changed the game" % path)
    finally:
        core.close()
    return {
        "table": steps.Table(game.columns, rows, passed, held, start),
        "frames": np.stack(pictures) if frames else None,
        "spectra": np.stack(spectra) if captures else None,
        "state": state,
    }


def try_pokes(core, game, state, arms):
    """{arm: {"kept": whether its values last a step after being set in ``state``, "after": the
    resources a step later}}."""
    out = {}
    for arm, values in arms.items():
        core.unserialize(state)
        kept = poke(core, game, values)
        core.run_inputs([(0, game.frameskip)])
        now = dict(zip(game.columns, game.read(core.memory(G.SYSTEM_RAM))))
        out[arm] = {"kept": kept, "after": {n: now[n] for n, _ in game.resources}}
    return out


def poke(core, game, values):
    """Sets fields through a savestate and checks that nothing else changed. An empty ``values``
    goes through the same savestate. Returns whether every resource set was still there an agent
    step later (a field set along with it, such as a timer, may run on): a hit or a pick-up in
    that very step can change one, so `scoring.analysis` judges the arm."""
    ram = bytes(core.memory(G.SYSTEM_RAM))
    want = bytearray(ram)
    for name, value in values.items():
        f = game.field(name)
        if f.words_high_first or f.equals is not None or f.nonzero:
            raise ValueError("%s can't be set" % name)
        want[f.offset : f.offset + f.size] = int(value).to_bytes(f.size, "little", signed=f.signed)
    state = bytes(core.serialize())
    if state.count(ram) != 1:
        raise ValueError("the RAM isn't once in the savestate")
    changed = state.replace(ram, bytes(want))
    core.unserialize(changed)
    if bytes(core.memory(G.SYSTEM_RAM)) != bytes(want):
        raise ValueError("a change didn't take, or changed something else")
    core.run_inputs([(0, game.frameskip)])
    now = dict(zip(game.columns, game.read(core.memory(G.SYSTEM_RAM))))
    core.unserialize(changed)
    return all(now[n] == v for n, v in values.items() if n in dict(game.resources))
