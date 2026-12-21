"""The harness's recordings (docs/recording-format.md there): a start state, one joypad mask a frame, and checks."""

import hashlib
import os
import struct
import tomllib
from dataclasses import dataclass

import numpy as np
import zstandard


@dataclass(frozen=True)
class Recording:
    id: str
    start: bytes
    masks: np.ndarray
    """uint16, a mask a frame."""
    checks: dict
    """RAM's hash after so many frames: the first 8 bytes of its SHA-1."""
    game_toml: str = ""
    rom_sha1: str = ""
    core_sha256: str = ""

    @property
    def key(self):
        return hashlib.sha1(self.start + self.masks.tobytes()).hexdigest()


def ram_hash(mem):
    return hashlib.sha1(mem).digest()[:8]


def _unpack(path):
    with open(path, "rb") as f:
        return zstandard.ZstdDecompressor().decompressobj().decompress(f.read())


def read(path, name=None):
    def text(f):
        with open(os.path.join(path, f), encoding="utf-8") as h:
            return h.read()

    meta = tomllib.loads(text("meta.toml"))
    start = _unpack(os.path.join(path, "start.state"))
    if hashlib.sha1(start).hexdigest() != meta["start"]["sha1"]:
        raise ValueError("%s: start.state isn't the one meta.toml names" % path)
    raw = _unpack(os.path.join(path, "inputs.bin"))
    if raw[:8] != b"GTHINPUT" or len(raw) != 8 + 3 * meta["frames"]:
        raise ValueError("%s: inputs.bin doesn't hold %d frames" % (path, meta["frames"]))
    rows = np.frombuffer(raw, np.uint8, offset=8).reshape(-1, 3)
    masks = rows[:, 0].astype(np.uint16) | rows[:, 1].astype(np.uint16) << 8
    raw = _unpack(os.path.join(path, "checks.bin"))
    (variables,) = struct.unpack_from("<I", raw, 8)
    size = 24 + 9 * variables
    if raw[:8] != b"GTHCHECK" or (len(raw) - 12) % size:
        raise ValueError("%s: checks.bin isn't whole" % path)
    checks = {struct.unpack_from("<Q", raw, at)[0]: raw[at + 16 : at + 24] for at in range(12, len(raw), size)}
    artifacts = meta["core"].get("lock", {}).get("artifacts", {})
    return Recording(name or os.path.basename(path), start, masks, checks, text("game.toml"), meta["content"]["sha1"], artifacts.get("aarch64-apple-darwin", ""))


def find(folder):
    """Every whole recording under ``folder``, by path."""
    out = []
    for d, dirs, files in os.walk(os.path.expanduser(folder)):
        dirs.sort()
        if d.endswith(".gthrec"):
            dirs.clear()
            if "meta.toml" in files:
                out.append(d)
    return sorted(out)


def number(path):
    """The number that names a recording in plan.md: gunbird-<time>-<number>-0000.gthrec."""
    return os.path.basename(path).split("-")[2]
