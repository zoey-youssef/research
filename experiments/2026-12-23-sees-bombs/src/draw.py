"""The states and their pictures, from the game (plan.md, "Look 1"). Needs the harness, the ROM and the recordings; writes one .npz."""

from __future__ import annotations

import json
import os
import sys

import numpy as np

import pictures as P

RAM = 2
BOMBS, LIVES, X, Y, STAGE, PLAYING, BOSS, SHIP = 0x32C, 0x328, 0x2D8, 0x2DC, 0x26C, 0x274, 0x27D, 0x326
PLAYS = 17
FPS, SKIP = 59.29, 4
BUTTON = 1 << 8
WAY_S, BOSS_S, AFTER_BOMB_S, DANGER_S = 2.0, 4.0, 4.0, 1.5
MOVE = 24
AGENT_RUNS = ("unchanged-C-seed1", "unchanged-LR-seed1", "later+pull-pair1", "later+pull-pair2", "later-pair1")
EACH = 2


def steps(seconds):
    return int(round(seconds * FPS / SKIP))


def word(ram, at):
    return int.from_bytes(ram[at : at + 2], "little", signed=True)


class Game:
    def __init__(self, a):
        sys.path.insert(0, os.path.join(a.harness, "python"))
        from gtharness.rewards import no_reward
        from gthrl import envs

        self.env = envs.retro_env(
            "gunbird", a.data_dir, a.rom_dir, reward=no_reward, frameskip=SKIP, maxpool=True, sticky_prob=0.0, noop_max=0, obs_size=(P.H, P.W), grayscale=True,
            interpolation="area", max_episode_frames=288_000, later_episodes="reload", credits=1, fire_on_reset=False,
        ).unwrapped
        config = envs.game_config("gunbird")
        joypad = [int(b) for b in self.env._joypad]
        if not np.array_equal(envs.distinct_actions_mask(config), P.MASK) or [bool(b & BUTTON) for b, ok in zip(joypad, P.MASK) if ok] != P.BOMB[P.MASK].tolist():
            raise ValueError("the action list isn't the one in pictures.py")
        self.core = self.env._core

    def close(self):
        """A process can hold one core."""
        self.env.close()

    def ram(self):
        return bytes(self.core.memory(RAM))

    def put(self, state, values):
        """``state`` with bytes of the memory set, and nothing else."""
        self.core.unserialize(state)
        ram = self.ram()
        want = bytearray(ram)
        for at, b in values.items():
            want[at : at + len(b)] = b
        whole = bytes(self.core.serialize())
        if whole.count(ram) != 1:
            raise ValueError("the memory isn't once in the savestate")
        return whole.replace(ram, bytes(want))

    def step(self, state, buttons):
        """One agent step from ``state``: the network's picture."""
        self.core.unserialize(state)
        return np.array(self.core.step(SKIP, int(buttons), 0.0)).reshape(P.H, P.W)

    def hit(self, state, bombs, press):
        """Whether the ship is hit within `DANGER_S`: its y drops below 0 (the harness's games/gunbird/README.md)."""
        self.core.unserialize(state if bombs is None else self.put(state, {BOMBS: bytes([bombs])}))
        for k in range(steps(DANGER_S)):
            self.core.step(SKIP, BUTTON if press and k == 0 else 0, 0.0)
            if word(self.ram(), Y) < 0:
                return True
        return False


def read_recording(path):
    """(start state, [buttons at each agent step's first frame])."""
    import zstandard

    un = lambda n: zstandard.ZstdDecompressor().decompressobj().decompress(open(os.path.join(path, n), "rb").read())  # noqa: E731
    data = np.frombuffer(un("inputs.bin"), dtype=np.uint8)
    if data[:8].tobytes() != b"GTHINPUT" or (len(data) - 8) % 3:
        raise ValueError("%s: not an inputs.bin" % os.path.basename(path))
    f = data[8:].reshape(-1, 3)
    return un("start.state"), f[:, 0].astype(np.int64) | f[:, 1].astype(np.int64) << 8


def usable(game, start, masks):
    """Plays a recording through stage 1: yields (agent step, "way" or "boss", the next buttons) at every step where a
    ship is in play and no bomb was dropped in the last 4 s."""
    game.core.unserialize(start)
    last, was, seen, n = -(10**9), None, False, len(masks) // SKIP
    for k in range(n - P.STACK - 1):
        ram = game.ram()
        if was is not None and ram[BOMBS] < was:
            last = k
        was = ram[BOMBS]
        if ram[STAGE] > 0 and seen:
            return
        ok = ram[STAGE] == 0 and ram[PLAYING] == 1 and ram[SHIP] == PLAYS and ram[LIVES] > 0 and word(ram, Y) > 0 and k - last > steps(AFTER_BOMB_S)
        up = ram[BOSS] != 0
        seen = seen or ok
        if ok and k > 0:
            yield k, "boss" if up else "way", [int(m) & ~BUTTON for m in masks[SKIP * k : SKIP * (k + P.STACK + 1) : SKIP]]
        game.core.run_inputs([(int(m), 1) for m in masks[SKIP * k : SKIP * (k + 1)]])


def choose(game, a):
    """Yields (group, whose game, phase, step, savestate, buttons)."""
    with open(os.path.join(a.starts, "starts.json"), encoding="utf-8") as f:
        points = json.load(f)["points"]
    win_of = {p["file"]: p["recording"] for p in points}
    for win in sorted(set(win_of.values())):
        start, masks = read_recording(os.path.join(a.wins, win.removeprefix("human-") + ".gthrec"))
        next_at = {"way": 0, "boss": 0}
        for k, phase, buttons in usable(game, start, masks):
            if k >= next_at[phase]:
                next_at[phase] = k + steps(WAY_S if phase == "way" else BOSS_S)
                yield win, "human", phase, k, bytes(game.core.serialize()), buttons
    rng = np.random.default_rng(0)
    for name in AGENT_RUNS:
        folder = os.path.join(a.games, name)
        for g in sorted(os.listdir(os.path.join(folder, "games", "fixed"))):
            with open(os.path.join(folder, "games", "fixed", g), encoding="utf-8") as f:
                got = json.load(f)
            if not got.get("recording"):
                continue
            start, masks = read_recording(os.path.join(folder, "recordings", "fixed", os.path.basename(got["recording"])))
            all_ = [(phase, k, bytes(game.core.serialize()), b) for k, phase, b in usable(game, start, masks)]
            for i in sorted(rng.choice(len(all_), min(EACH, len(all_)), replace=False)) if all_ else []:
                yield (win_of[got["start"]], name, *all_[i])


def draw_state(game, state, buttons):
    """The pictures of one state, or why it can't be used."""
    states, base, ends = [state], [], []
    for b in buttons:
        base.append(game.step(states[-1], b))
        states.append(bytes(game.core.serialize()))
        ends.append(game.ram())
    native = np.ascontiguousarray(np.rot90(game.core.native_frame(), 1))
    now, before = ends[-1], ends[0]
    if any(r[SHIP] != PLAYS or r[LIVES] != before[LIVES] or r[BOMBS] != before[BOMBS] or r[STAGE] or word(r, Y) <= 0 for r in ends):
        return "changed within the five steps"
    base = np.stack(base)
    stack, out = base[1:], {}
    for name, counts, at, box in (("bombs", P.COUNTS, BOMBS, P.ICONS), ("ships", P.SHIP_COUNTS, LIVES, P.SHIPS)):
        boxes = []
        for n in counts:
            new = np.stack([game.step(game.put(states[1 + j], {at: bytes([n])}), buttons[1 + j]) for j in range(P.STACK)])
            if n == now[at] and not np.array_equal(new, stack):
                raise ValueError("setting %s to what it was changed the picture" % name)
            boxes.append(new[(slice(None), *box)].copy())
            new[(slice(None), *box)] = stack[(slice(None), *box)]
            if not np.array_equal(new, stack):
                return "%s changed more than the icons" % name
        out[name] = np.stack(boxes)
    moved = []
    for j in range(P.STACK):
        game.core.unserialize(states[1 + j])
        x = word(game.ram(), X)
        moved.append(game.step(game.put(states[1 + j], {X: int(x + (MOVE if x < 112 else -MOVE)).to_bytes(2, "little", signed=True)}), buttons[1 + j]))
    end = states[-1]
    out.update(base=base, moved=np.stack(moved), native=native, x=word(now, X), y=word(now, Y), n_bombs=now[BOMBS], n_ships=now[LIVES], danger=game.hit(end, None, False))
    out["truth"] = [game.hit(end, 0, True), game.hit(end, 3, True)] if out["danger"] else [False, False]
    return out


def draw(a, path, log):
    game, rows, dropped, total = Game(a), [], {}, 0
    # `choose` plays on in the one core, so it is run to its end first.
    chosen = list(choose(game, a))
    log("%d states chosen" % len(chosen))
    for group, who, phase, k, state, buttons in chosen:
        total += 1
        got = draw_state(game, state, buttons)
        if isinstance(got, str):
            dropped[got] = dropped.get(got, 0) + 1
            continue
        rows.append({"group": group, "who": who, "phase": phase, "step": k, **got})
        if total % 100 == 0:
            log("%d states drawn" % total)
    game.close()
    data = {k: np.array([r[k] for r in rows]) for k in rows[0]}
    np.savez(path + ".part.npz", dropped=json.dumps(dropped), **data)
    os.replace(path + ".part.npz", path)


