"""The starts of the fights: savestates at the boss's entrance, cut from the recorded wins. They hold the game's memory, so they stay under runs/."""

from __future__ import annotations

import os

import numpy as np

from player import GAME, KILL_POINTS, SIGN
from scoring import cores
from scoring import game as G


def home():
    return os.environ.get("TAP_CEILING_HOME") or os.path.expanduser("~")


def where():
    """The folders outside the repo: the emulator ($TAP_CEILING_DATA, with cores/ and system/), its harness ($TAP_CEILING_HARNESS), the ROM and the recordings under the home folder."""
    data, harness = os.environ["TAP_CEILING_DATA"], os.environ["TAP_CEILING_HARNESS"]
    return {
        "core": os.path.join(data, "cores", "fbneo_libretro.dylib"), "system": os.path.join(data, "system"), "rom": os.path.join(home(), "roms", "gunbird.zip"), "games": os.path.join(harness, "games"),
        "recordings": os.path.join(home(), "gth-recordings", "gunbird-marion"),
    }


def harness():
    return cores.Harness(GAME, {k: v for k, v in where().items() if k != "recordings"})


def cut(h, path):
    """None if the recording doesn't kill the first boss, else {"state" at the row on which it enters, "masks": every frame's buttons from there on, "kill": frames from there to the row of the kill,
    "ships": lives at the start and the kill, "level": the shot's}."""
    if len(cores.unzstd(os.path.join(path, "inputs.bin"))) <= 8:
        return None
    rec, core, rows, words, begin, state = cores.Recording(path, GAME.frameskip), h.core(), [], [], 0, None
    ends = rec.ends.tolist()
    at = {c: i for i, c in enumerate(GAME.columns)}
    try:
        core.unserialize(rec.start)
        for t, end in enumerate(ends):
            if end > begin:
                core.run_inputs([(int(b), 1) for b in rec.masks[begin:end]])
            begin, m = end, core.memory(G.SYSTEM_RAM)
            rows.append(GAME.read(m))
            words.append(bytes(m[SIGN : SIGN + 2]))
            if t and state is None and rows[-1][at["boss"]] and not rows[-2][at["boss"]] and rows[-1][at["stage"]] == 0 and rows[-1][at["lives"]]:
                state, first = bytes(core.serialize()), t
            if rows[-1][at["stage"]] > 0 or t and rows[-1][at["lives"]] == 0 and rows[-2][at["lives"]] > 0:
                break
    finally:
        core.close()
    if state is None:
        return None
    r = np.array(rows)
    gain = np.diff(r[:, at["score"]], prepend=r[0, at["score"]])
    kill = next((t for t in range(first + 1, len(r) - 1) if gain[t] >= KILL_POINTS and (words[t] != words[t - 1] or words[t + 1] != words[t])), None)
    if kill is None:
        return None
    return {"state": state, "masks": rec.masks[ends[first] : ends[-1]], "kill": ends[kill] - ends[first], "lives": r[first : kill + 1, at["lives"]].tolist(), "level": int(r[first, at["power"]])}


def cut_all(h, most=None):
    folder, out = where()["recordings"], {}
    for name in sorted(os.listdir(folder)):
        if name.endswith(".gthrec"):
            got = cut(h, os.path.join(folder, name))
            if got is not None:
                out[name[: -len(".gthrec")]] = got
                if len(out) == most:
                    break
    return out
