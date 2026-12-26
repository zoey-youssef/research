"""The color agents' game, played to one moment and then on from there as often as needed, each time with one thing changed (plan.md, "The branches"). A process holds one emulator.

The policy sees pictures only. Memory and the sprite list are read for measuring, and written for the changes, through a savestate."""

from __future__ import annotations

import json
import os
import sys

import numpy as np

LIVES, POWER, POWER_TIME, SAFE, STATE, BOSS, STAGE, BOMBS, PLAYING, SCORE, X, Y = 0x328, 0x32E, 0x31C, 0x346, 0x326, 0x27D, 0x26C, 0x32C, 0x274, 0x2F4, 0x2D8, 0x2DC
PLAYS = 17
FULL_TIME = 900
"""Frames of firing that level 3 lasts, as a power-up gives it."""
PIECE, PIECES = 2, 2
"""Frames the emulator runs at a time, and pieces a decision."""
FPS = 59.29
STEP_S = PIECE * PIECES / FPS
BALLS, BALL_PALETTE, WIDE, HIGH = range(3597, 3618), 32, 224, 320
SPRITE = np.dtype([("flip", "i1"), ("prio", "i1"), ("palette", "<i2"), ("x", "<i4"), ("y", "<i4"), ("cols", "<i4"), ("rows", "<i4"), ("xzoom", "<i4"), ("yzoom", "<i4"), ("code", "<i4")])
TABLE, SLOTS, SIZE = 0x1C000, 64, 256
AT_X, AT_Y, MOST, LEFT = 0x5C, 0x60, 0xBE, 0xC0
"""The table of enemies (2026-12-25-tap-ceiling, `player.table`): its records, and where a record keeps its place, its health at the start and its health now."""
COLUMNS = ("lives", "power", "power_time", "safe", "state", "boss", "stage", "bombs", "playing", "score", "x", "y", "action")
SAFE_FRAMES = 60
STICKY = 0.25
FLYING_END, FLYING_SIZE, FLYING_MOST, KIND = 0x1E74, 0x28, 120, (3, 21312)
"""The table of enemy bullets: records of 0x28 bytes that end at 0x1E74 and grow downwards. In 2-byte words: 0 to 7 are x, y, the speed across and the speed up, each 16.16 with the high word first; 8 and 9
the kind; 16 is -1 once the bullet is gone. Found in trials on seeds that aren't scored: every ball that is drawn has such a record."""
FASTER, FASTER_FROM = 0.5, 2
"""Pixels a frame that the game adds to a bullet made while the shot's level is at least `FASTER_FROM`."""


def number(m, at, size=2, signed=True):
    return int.from_bytes(m[at : at + size], "little", signed=signed)


def ram(m, action=-1):
    """`COLUMNS` of one dump of the memory."""
    return (m[LIVES], m[POWER], number(m, POWER_TIME), number(m, SAFE), m[STATE], int(m[BOSS] != 0), m[STAGE], m[BOMBS], int(m[PLAYING] == 1), number(m, SCORE, 2, False) << 16 | number(m, SCORE + 2, 2, False), number(m, X), HIGH - number(m, Y), action)


def enemies(m):
    """[64, 4]: per record x, y (from the top), health at the start, health now."""
    t = np.frombuffer(m, dtype="<i2")[TABLE // 2 : (TABLE + SLOTS * SIZE) // 2].reshape(SLOTS, SIZE // 2)
    return np.stack([t[:, AT_X // 2], HIGH - t[:, AT_Y // 2], t[:, MOST // 2], t[:, LEFT // 2]], 1).astype(np.int32)


def balls(e):
    """The enemy bullets' middles [n, 2] on the upright picture, from the sprite list that the next picture is drawn from (2026-12-25-survival-measures)."""
    lists = np.frombuffer(e.area("Psikyo sprite lists"), dtype=SPRITE).reshape(2, -1)
    index, ends = (np.frombuffer(e.area("Psikyo sprite list " + n), dtype="<i4") for n in ("index", "ends"))
    k = (int(index[0]) & 1) ^ 1
    s = lists[k][: int(ends.reshape(2, -1)[k].max()) + 1]
    at = np.stack([s["y"], HIGH - s["x"] - 16 * s["cols"]], 1) + 8
    return at[np.isin(s["code"], BALLS) & (s["palette"] == BALL_PALETTE) & (at >= 0).all(1) & (at < (WIDE, HIGH)).all(1)].astype(np.int16)


def bullets(m):
    """{offset: (x, y, across, up)} of the enemy bullets in flight; y and up grow upwards."""
    low = FLYING_END - FLYING_SIZE * FLYING_MOST
    w = np.frombuffer(m, dtype="<i2", count=(FLYING_END - low) // 2, offset=low).reshape(FLYING_MOST, -1)
    k = np.flatnonzero((w[:, 8] == KIND[0]) & (w[:, 9] == KIND[1]) & (w[:, 16] != -1))
    v = w[k, 0:8:2] + (w[k, 1:8:2].astype(int) & 0xFFFF) / 65536
    return {low + FLYING_SIZE * int(i): tuple(x) for i, x in zip(k, v.tolist())}


def as_words(at, value):
    """The two changes that write a 16.16 number at ``at``."""
    n = round(value * 65536)
    low = n & 0xFFFF
    return [(at, n >> 16), (at + 2, low - 65536 if low > 32767 else low)]


class Speed:
    """Gives every new enemy bullet the speed it would have with a weak ("slow") or a strong ("fast") shot. ``mine``: the speed each record was left with."""

    def __init__(self, want, m):
        self.want, self.mine, self.changed = want, {a: b[2:] for a, b in bullets(m).items()}, 0

    def changes(self, m):
        out, now = [], bullets(m)
        self.mine = {a: v for a, v in self.mine.items() if a in now}
        by = FASTER * ((self.want == "fast") - (m[POWER] >= FASTER_FROM))
        for a, (_, _, across, up) in now.items():
            if self.mine.get(a) == (across, up):
                continue
            size = float(np.hypot(across, up))
            if by and size > 1:
                across, up = (round(v * (size + by) / size * 65536) / 65536 for v in (across, up))
                out += as_words(a + 8, across) + as_words(a + 12, up)
                self.changed += 1
            self.mine[a] = (across, up)
        return out


class Tough:
    """Gives every enemy ``times`` its health as it appears. ``mine``: the health at the start that each record was left with."""

    def __init__(self, times):
        self.times, self.mine = times, {}

    def changes(self, m):
        out, t = [], enemies(m)
        for s in range(SLOTS):
            most, left = int(t[s, 2]), int(t[s, 3])
            if not 0 < left <= most:
                self.mine.pop(s, None)
            elif self.mine.get(s) != most:
                new = min(30000, round(most * self.times))
                out += [(TABLE + s * SIZE + MOST, new), (TABLE + s * SIZE + LEFT, min(30000, max(1, round(left * self.times))))]
                self.mine[s] = new
        return out


class Rig:
    """One agent (``run``, ``mark``) and one emulator. ``where``: main.py's file of folders."""

    def __init__(self, where, run, mark):
        c = where["color"]
        sys.path[:0] = [os.path.join(c["checkout"], "experiments", "2026-12-25-color-timing", "src"), os.path.join(c["checkout"], "lib")]
        import torch
        from boss import context, env, play, settings
        from gthrl.ppo import FrameStack

        torch.set_num_threads(1)
        self.torch, self.FrameStack = torch, FrameStack
        ctx = context.Context({"scale": "full", "state": os.path.join(where["out"], "none"), "spec": dict(game="gunbird", protocol=settings.PROTOCOL, data_dir=where["data"], rom_dir=where["roms"])})
        snapshots = os.path.join(c["trained"], "runs", run, "snapshots")
        with open(os.path.join(snapshots, mark + ".json"), encoding="utf-8") as f:
            side = json.load(f)
        self.policy = play.policy_of({"spec": ctx.spec, "picture_hwc": ctx.picture_hwc, "mask": ctx.mask, "snapshot": os.path.join(snapshots, side["file"]), "snapshot_id": side["snapshot_id"], "probe": os.path.join(c["trained"], "probe.npy")})[0]
        self.env = env.base(ctx.spec)
        self.e, self.core = self.env.unwrapped, self.env.unwrapped._core
        self.shot, self.bomb = ctx.shot, ctx.bomb
        config, bit = self.e.config, 0
        for i, name in enumerate(config.slots):
            bit |= (name == settings.SHOT_SLOT) << i
        code = {config.decode(a): a for a in range(config.n_actions)}
        self.no_shot = [code[d, b & ~bit] for d, b in map(config.decode, range(config.n_actions))]
        """Per action the same one without the shot."""
        self.speed = self.tough = self.sticks = self.offset = None
        run = self.e._run

        def sticky(buttons, frames, chance):
            """The harness's stickiness (on every frame, with ``chance``, the button of the frame before), worked out here once a branch has begun: loading a savestate makes the emulator forget the
            button held, so the arms that write to the memory would stick less than the others."""
            if self.sticks is None:
                return run(buttons, frames, chance)
            for again in self.sticks.random(frames) < STICKY:
                self.held = self.held if again else buttons
                obs = run(self.held, 1, 0.0)
            return obs

        self.e._run = sticky

    def memory(self):
        return bytes(self.core.memory(2))

    def write(self, changes):
        """Writes [(offset, 2-byte number)] into the memory through a savestate, and reads them back."""
        m = self.memory()
        want = bytearray(m)
        for at, v in changes:
            want[at : at + 2] = int(v).to_bytes(2, "little", signed=True)
        if bytes(want) == m:
            return
        state = bytes(self.core.serialize())
        if self.offset is None:
            if state.count(m) != 1:
                raise ValueError("the memory isn't once in the savestate")
            self.offset = state.find(m)
        a, b = self.offset, self.offset + len(m)
        if state[a:b] != m:
            raise ValueError("the memory isn't where it was in the savestate")
        self.core.unserialize(state[:a] + bytes(want) + state[b:])
        if self.memory() != bytes(want):
            raise ValueError("a change didn't take, or changed something else")

    def push(self, pictures, first=False):
        x = self.torch.from_numpy(np.ascontiguousarray(np.concatenate(pictures, -1))).permute(2, 0, 1).unsqueeze(0)
        self.seen = self.stack.push(x, self.torch.tensor([first])).clone()

    def chances(self):
        torch = self.torch
        with torch.inference_mode():
            logits, _, _ = self.policy(self.seen, self.policy.initial_state(1, torch.device("cpu")), torch.zeros(1), torch.zeros(1, dtype=torch.long))
        return torch.softmax(logits, -1)

    def choose(self):
        return int(self.torch.multinomial(self.chances(), 1, generator=self.gen))

    def act(self, action):
        """One decision; returns whether the game is over."""
        got, over = [], False
        for _ in range(PIECES):
            if over:
                break
            obs, _, ended, cut, _ = self.env.step(int(action))
            got.append(np.array(obs))
            over = ended or cut
            if self.speed is not None:
                self.write(self.speed.changes(self.memory()))
            if self.tough is not None:
                self.write(self.tough.changes(self.memory()))
        self.push(got + got[-1:] * (PIECES - len(got)))
        return over

    def begin(self, seed):
        """A new game, as `gthrl.evaluate.play_game` starts it."""
        self.speed = self.tough = self.sticks = None
        obs, _ = self.env.reset(seed=seed)
        self.gen = self.torch.Generator().manual_seed(seed)
        h, w, c = obs.shape
        self.stack = self.FrameStack(1, 2, (h, w, c * PIECES), self.torch.device("cpu"))
        self.push([obs] * PIECES, True)

    def keep(self, action):
        """This moment, to go on from later. ``action``: the last one."""
        return {"state": bytes(self.core.serialize()), "seen": self.seen.clone(), "action": int(action), "frames": (self.e._episode_frames, self.e._capped_frames)}

    def back(self, kept, seed):
        """Returns to a moment with fresh chances from ``seed``. The first piece repeats the last action without stickiness, so that nothing of the branch before is left in the buttons held."""
        self.speed = self.tough = None
        self.core.unserialize(kept["state"])
        self.e._episode_frames, self.e._capped_frames = kept["frames"]
        self.gen = self.torch.Generator().manual_seed(seed)
        self.stack.push(kept["seen"][:, : kept["seen"].shape[1] // 2], self.torch.tensor([True]))
        self.seen = self.stack.push(kept["seen"][:, kept["seen"].shape[1] // 2 :], self.torch.tensor([False])).clone()
        self.sticks = None
        sticky, self.e._sticky_prob = self.e._sticky_prob, 0.0
        try:
            self.act(kept["action"])
        finally:
            self.e._sticky_prob = sticky
        self.sticks, self.held = np.random.default_rng(seed), self.e._joypad[int(kept["action"])]
