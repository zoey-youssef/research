"""The scripted player (plan.md, "Method"): one fight at the first boss with a list of shots given beforehand, one a frame, and the boss's parts read from the game's memory."""

from __future__ import annotations

import numpy as np

from scoring import game as G

GAME, STEP = G.GUNBIRD, G.GUNBIRD.frameskip
SHOT = 1 << 0
X, Y = G.Field(0x2D8, size=2, signed=True), G.Field(0x2DC, size=2, signed=True)
"""The ship's place on the upright screen: x from the left, y from the bottom."""
LIVES, POWER, POWER_TIME, SIGN = 0x328, 0x32E, 0x31C, 0x7908
FULL, FRESH = "full", "fresh"
STARTS = {FULL: (3, 900), FRESH: (0, 0)}
"""{start: (the shot's level, the frames that level 3 still lasts)}."""
CAP = round(175 * GAME.fps)
"""Frames after which a fight is given up. The boss leaves long before."""
KILL_POINTS, LAST_FORM, BIG = 10_000, 2_500, 150
"""A kill's points; the last form starts with at least so much health; a part worth aiming at with so much."""
BELOW_Y, MIDDLE, NEAR_PX = 64, 112, 5
HIT = (1, 69)
"""The ship's state from a hit on; 69 for the last one."""


def table(memory):
    """(slot, x, y, health at the start, health now) of the 64 records of enemies, as rows."""
    t = np.frombuffer(memory, dtype="<i2")[0x1C000 // 2 : 0x20000 // 2].reshape(64, 128)
    return np.stack([np.arange(64), t[:, 0x5C // 2], t[:, 0x60 // 2], t[:, 0xBE // 2], t[:, 0xC0 // 2]], 1).astype(int)


def aim(rows):
    """The living part that started with the most health, of equals the one with the least left; None without one."""
    alive = [r for r in rows.tolist() if r[4] > 0 and r[3] >= BIG and r[4] <= r[3] and 0 <= r[1] < 224 and 0 <= r[2] <= 340]
    return max(alive, key=lambda r: (r[3], -r[4])) if alive else None


def patch(core, values):
    """Writes {offset: bytes} into the game's memory through a savestate."""
    ram = bytes(core.memory(G.SYSTEM_RAM))
    want = bytearray(ram)
    for at, value in values.items():
        want[at : at + len(value)] = value
    if bytes(want) == ram:
        return
    state = bytes(core.serialize())
    if state.count(ram) != 1:
        raise ValueError("the RAM isn't once in the savestate")
    core.unserialize(state.replace(ram, bytes(want)))
    if bytes(core.memory(G.SYSTEM_RAM)) != bytes(want):
        raise ValueError("a change didn't take")


def learn_keys(core, state):
    """{(axis, whether it grows): button}, by pressing each direction from ``state`` on, once the ship answers: the screen is turned."""
    keys, moved, ship = {}, {}, GAME.field("state")
    core.unserialize(state)
    for _ in range(1200):
        if ship.read(core.memory(G.SYSTEM_RAM)) == GAME.ready[1]:
            break
        core.run_inputs([(0, 1)])
    core.run_inputs([(0, 5)])
    state = bytes(core.serialize())
    for bit in (None, 4, 5, 6, 7):
        core.unserialize(state)
        core.run_inputs([(0 if bit is None else 1 << bit, 20)])
        m = core.memory(G.SYSTEM_RAM)
        moved[bit] = X.read(m), Y.read(m)
    for bit in (4, 5, 6, 7):
        d = [moved[bit][i] - moved[None][i] for i in (0, 1)]
        axis = int(abs(d[1]) > abs(d[0]))
        if abs(d[axis]) >= 5 and not d[1 - axis]:
            keys[axis, d[axis] > 0] = 1 << bit
    if len(keys) != 4:
        raise ValueError("the four directions weren't found: %s" % keys)
    return keys


def toward(keys, at, target):
    mask = 0
    for axis in (0, 1):
        d = target[axis] - at[axis]
        if abs(d) > NEAR_PX:
            mask |= keys[axis, d > 0]
    return mask


def fight(core, state, shots, *, keys=None, path=None, start=None, wait=0, give_back=True, own=None):
    """Plays from ``state``, the boss's entrance, until it is killed or the stage clears. ``shots``: 0 or 1 a frame. ``path``: None (under the boss) or the ship's (x, y) every 4 frames.
    ``start``: one of `STARTS`, or None for the state as it is. ``wait``: frames with nothing held first. ``own``: a recording's buttons a frame, played as they are instead of all this."""
    core.unserialize(state)
    if start is not None:
        level, lasts = STARTS[start]
        patch(core, {POWER: bytes([level]), POWER_TIME: int(lasts).to_bytes(2, "little")})
    if wait:
        core.run_inputs([(0, wait)])
    out = {"how": "cap", "killed_at": None, "ships_lost": 0, "parts": 0, "points": 0, "last_form_at": None, "last_form_left": None, "by_lost_ships": 0.0, "by_shots": 0.0}
    m = bytes(core.memory(G.SYSTEM_RAM))
    was, sign, last, pending = dict(zip(GAME.columns, GAME.read(m))), m[SIGN : SIGN + 2], None, None
    stage, near, seen, f = was["stage"], 0, 0, 0
    while f + STEP <= min(CAP, len(shots) if own is None else len(own)):
        if own is not None:
            core.run_inputs([(int(b), 1) for b in own[f : f + STEP]])
        else:
            at, part = (X.read(m), Y.read(m)), aim(table(m))
            target = (part[1] if part else MIDDLE, BELOW_Y) if path is None else path[min(f // STEP, len(path) - 1)]
            if part and at[1] >= 0:
                seen, near = seen + 1, near + (abs(at[0] - part[1]) <= 16)
            move = toward(keys, at, target) if at[1] >= 0 else 0
            core.run_inputs([(move | (SHOT if s else 0), 1) for s in shots[f : f + STEP]])
        f += STEP
        m = bytes(core.memory(G.SYSTEM_RAM))
        now = dict(zip(GAME.columns, GAME.read(m)))
        changed, sign = m[SIGN : SIGN + 2] != sign, m[SIGN : SIGN + 2]
        gain, lost = now["score"] - was["score"], max(0, was["lives"] - now["lives"])
        hit = was["state"] == GAME.ready[1] and now["state"] in HIT
        # The last form's health, and which of it went with a ship: 1/8 of what was left, on the frame of the hit (`lives` falls 60 frames later).
        forms = [r for r in table(m).tolist() if r[3] >= LAST_FORM and r[4] <= r[3]]
        if last is None:
            new = [r for r in forms if r[4] > 0]
            if new:
                last = (new[0][0], new[0][3], new[0][3])
                out["last_form_at"] = f + wait
        if last is not None:
            slot, whole, left = last
            r = next((r for r in forms if r[0] == slot and r[3] == whole), None)
            if r is not None and r[4] < left:
                fell = left - max(0, r[4])
                ship = min(fell, -(-left // 8)) if hit else 0
                out["by_lost_ships"] += ship / whole
                out["by_shots"] += (fell - ship) / whole
                last = (slot, whole, max(0, r[4]))
        if pending is not None or gain >= KILL_POINTS:
            if changed:
                out["how"], out["killed_at"] = "killed", pending or f + wait
                out["points"] += gain
                break
            pending = f + wait if gain >= KILL_POINTS else None
        out["points"] += gain
        out["parts"] += 6_000 <= gain % KILL_POINTS < KILL_POINTS
        out["ships_lost"] += lost
        was = now
        if now["stage"] > stage:
            out["how"] = "left"
            break
        if not now["lives"]:
            out["how"] = "lost"
            break
        if give_back and lost:
            patch(core, {LIVES: bytes([3])})
            m, was = bytes(core.memory(G.SYSTEM_RAM)), {**now, "lives": 3}
    if last is not None:
        out["last_form_left"] = 0.0 if out["how"] == "killed" else last[2] / last[1]
    return {**out, "frames": f + wait, "under": near / seen if seen else None}
