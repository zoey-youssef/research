"""Bomb presses, counted from a recording (plan.md, "Bombs"). The harness doesn't map Gunbird's
bomb stock, so this is an upper bound on bombs used: a press with none left, or while one goes
off, does nothing. Torch-free: the random baseline's processes import it."""

from __future__ import annotations

import os

import numpy as np
import zstandard

MAGIC = b"GTHINPUT"
MAX_BYTES = 256 * 1024 * 1024
"""The harness's own limit on a recording's inputs (its docs/recording-format.md)."""


def masks(recording):
    """The RetroPad mask the game received on each emulated frame, sticky actions included
    (``inputs.bin``: 3 bytes a frame, the mask and a flags byte)."""
    with open(os.path.join(recording, "inputs.bin"), "rb") as f:
        raw = zstandard.ZstdDecompressor().stream_reader(f).read(MAX_BYTES + 1)
    if raw[:8] != MAGIC or (len(raw) - 8) % 3 or len(raw) > MAX_BYTES:
        raise ValueError("%s: inputs.bin isn't in the harness's format" % recording)
    b = np.frombuffer(raw, np.uint8, offset=8).reshape(-1, 3)
    return b[:, 0].astype(np.uint16) | (b[:, 1].astype(np.uint16) << 8)


def button(config, slot="bomb"):
    """The RetroPad bit that ``config``'s game gives ``slot``, from the harness's own table of
    each action's mask (action 0 presses nothing)."""
    neutral = config.decode(0)[0]
    mask = config.joypad_table()[config.encode(neutral, 1 << config.slots.index(slot))]
    if mask == 0 or mask & (mask - 1):
        raise ValueError("the %s slot presses %#x, not one button" % (slot, mask))
    return mask


def presses(held):
    """How often a button goes down, from whether it is held on each frame."""
    held = np.asarray(held, bool)
    return int(held[:1].sum() + (held[1:] & ~held[:-1]).sum())


def add(played, config):
    """Puts ``bomb_presses`` in each of ``played``'s recorded games."""
    bit = button(config)
    for g in played:
        g["bomb_presses"] = presses(masks(g["recording"]) & bit)
