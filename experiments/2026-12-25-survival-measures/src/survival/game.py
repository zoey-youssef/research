"""Gunbird as the long run plays it (2026-12-24-long-run, `boss.settings.PROTOCOL`), what is read from its memory and sprite list for the measurements, the players, and the starts at the
beginning of stage 2. The policy sees frames only."""

from __future__ import annotations

import hashlib
import json
import os

import numpy as np

PROTOCOL = dict(frameskip=4, maxpool=True, sticky_prob=0.25, noop_max=30, obs_size=(160, 112), grayscale=True, interpolation="area", max_episode_frames=288_000, later_episodes="reload", credits=1)
OBS, STACK, STEP, FPS = PROTOCOL["obs_size"], 4, PROTOCOL["frameskip"], 59.29
WIDE, HIGH = 224, 320
"""The upright picture. Places are (across from the left, down from the top)."""
NEW_GAME = {"lives": 3, "bombs": 2, "power": 0, "power_time": 0}

# The work RAM, from the harness's games/gunbird/README.md.
FIELDS = {"lives": 0x328, "stage": 0x26C, "mode": 0x274, "boss": 0x27D, "power": 0x32E, "bombs": 0x32C, "state": 0x326}
SCORE, POWER_TIME, SHIP_X, SHIP_Y = 0x2F4, 0x31C, 0x2D8, 0x2DC
LOAD_TOL = 1e-4
PLAYS = 17
"""The ship's state while it can be steered."""
COLUMNS = ("frames", "lives", "stage", "playing", "boss", "power", "bombs", "state", "score", "x", "y", "shot", "bomb")
"""Per step: the frames that passed to it, then what is there after it, and whether its action held the shot or the bomb."""

# Sprites, as 2026-12-24-long-run's probes tell them apart.
SPRITE = np.dtype([("flip", "i1"), ("prio", "i1"), ("palette", "<i2"), ("x", "<i4"), ("y", "<i4"), ("cols", "<i4"), ("rows", "<i4"), ("xzoom", "<i4"), ("yzoom", "<i4"), ("code", "<i4")])
BALLS, BALL_PALETTE, BOSS_PALETTES = range(3597, 3618), 32, (384, 400, 416)


def make_env(data_dir, rom_dir):
    from gtharness.rewards import no_reward
    from gthrl import envs

    return envs.retro_env("gunbird", data_dir, rom_dir, reward=no_reward, fire_on_reset=False, **PROTOCOL)


def buttons():
    """(bool per action: whether the policy may take it, holds the shot, holds the bomb)."""
    from gthrl import envs

    config = envs.game_config("gunbird")
    held = lambda slot: np.array([bool(config.decode(a)[1] >> config.slots.index(slot) & 1) for a in range(config.n_actions)])  # noqa: E731
    return np.array(envs.distinct_actions_mask(config), bool), held("shot"), held("bomb")


def read(memory):
    """{column: value} of the memory's part of `COLUMNS`."""
    out = {k: memory[a] for k, a in FIELDS.items()}
    x, y = (int.from_bytes(memory[a : a + 2], "little", signed=True) for a in (SHIP_X, SHIP_Y))
    out["score"] = int.from_bytes(memory[SCORE : SCORE + 2], "little") << 16 | int.from_bytes(memory[SCORE + 2 : SCORE + 4], "little")
    return {**out, "playing": int(out.pop("mode") == 1), "boss": int(out["boss"] != 0), "x": x, "y": HIGH - y}


def sprites(e):
    """The list that the next picture is drawn from."""
    lists = np.frombuffer(e.area("Psikyo sprite lists"), dtype=SPRITE).reshape(2, -1)
    index, ends = (np.frombuffer(e.area("Psikyo sprite list " + n), dtype="<i4") for n in ("index", "ends"))
    k = (int(index[0]) & 1) ^ 1
    return lists[k][: int(ends.reshape(2, -1)[k].max()) + 1]


def around(s, ship):
    """(the balls' middles [n, 2], [the boss's middle across, whether a part of it that is on the picture is straight above ``ship``]; nan and 0 without a boss) of the sprites ``s``."""
    left, top, wide, high = s["y"], HIGH - s["x"] - 16 * s["cols"], 16 * s["rows"], 16 * s["cols"]
    a, b, c, d = np.clip(left, 0, WIDE), np.clip(left + wide, 0, WIDE), np.clip(top, 0, HIGH), np.clip(top + high, 0, HIGH)
    area = (b - a) * (d - c)
    ball = np.isin(s["code"], BALLS) & (s["palette"] == BALL_PALETTE) & (area > 0)
    boss = np.isin(s["palette"], BOSS_PALETTES) & (area > 0)
    at = np.stack([(a + b) / 2, (c + d) / 2], 1)
    if not boss.any():
        return at[ball], [np.nan, 0.0]
    return at[ball], [float(np.average(at[boss, 0], weights=area[boss])), float((boss & (a <= ship[0]) & (ship[0] < b) & (c < ship[1])).any())]


def unzstd(path):
    import zstandard

    with open(path, "rb") as f:
        return zstandard.ZstdDecompressor().decompressobj().decompress(f.read())


# The players.


def policy_of(path, mask, probe):
    """(the long run's network with a snapshot's weights, the snapshot's id). On the frames ``probe`` it must give the outputs that were stored with it (the long run's `boss.model.load_check`)."""
    import torch
    from gthrl.encoders import make_encoder
    from gthrl.policy import ActorCritic, Head
    from gthrun import resume

    policy = ActorCritic(make_encoder("impala", in_channels=STACK, obs_hw=OBS), recurrent_hidden=None, heads=[Head.of("gunbird", mask)], core_norm=False)
    kept = resume.load_ckpt(path)
    policy.load_state_dict(kept["policy"])
    torch.set_num_threads(1)
    policy.eval()
    want, frames = kept["ref_logits"], np.load(probe)
    n = len(want)
    x = np.stack([frames[i : i + STACK, ..., 0] for i in range(n)])
    with torch.inference_mode():
        got = policy(torch.from_numpy(x), policy.initial_state(n, torch.device("cpu")), torch.zeros(n), torch.zeros(n, dtype=torch.long))[0]
    gap = float((got.double() - want).abs().max())
    if not gap <= LOAD_TOL:
        raise ValueError("%s doesn't give its stored outputs here: %.3g off" % (path, gap))
    return policy, kept["snapshot_id"]


def choices(logits, bomb, bombs):
    """The chances that a game's action is drawn with: as in training, or without ever a ``bomb`` (the long run's `boss.jobs.Manner`)."""
    import torch

    if bombs:
        return torch.softmax(logits, -1)
    return torch.softmax(torch.log_softmax(logits, -1).masked_fill(torch.as_tensor(bomb), -torch.inf), -1)


def play(policy, env, seed, *, bombs, state=None):
    """Plays one game as `gthrl.evaluate.play_game` does. ``bombs``: whether the bomb may be pressed. ``state``: a savestate to start from; the game then also ends with the stage.

    Returns {"rows" [steps + 1, COLUMNS], "balls" [n, 3] (step, across, down) and "boss" [n, 3] (step, `around`'s two) of the first stage's boss fight, "begin" (the SHA-1 of the memory at
    the first step), "end" (the frame it ended on), "truncated", "level" (the upright picture a second into stage 2, or nothing: to see which level it is)}."""
    import torch

    _, shot, bomb = buttons()
    e = env.unwrapped
    obs, info = env.reset(seed=seed, options=None if state is None else {"state": state, "credit": 1})
    gen, stack = torch.Generator().manual_seed(seed), np.repeat(np.asarray(obs).reshape(1, *OBS), STACK, 0)
    memory = e.memory(2)
    begin, frame, first = hashlib.sha1(bytes(memory)).hexdigest(), int(info["episode_frame"]), read(memory)
    level, there = np.zeros((0, 0, 3), np.uint8), 0
    rows, balls, boss = [{**first, "frames": 0, "shot": 0, "bomb": 0}], [], []
    while True:
        with torch.inference_mode():
            logits, _, _ = policy(torch.from_numpy(stack[None]), policy.initial_state(1, torch.device("cpu")), torch.zeros(1), torch.zeros(1, dtype=torch.long))
            action = int(torch.multinomial(choices(logits, bomb, bombs), 1, generator=gen))
        obs, _, over, cut, info = env.step(action)
        stack = np.concatenate([stack[1:], np.asarray(obs).reshape(1, *OBS)])
        now = read(e.memory(2))
        rows.append({**now, "frames": int(info["episode_frame"]) - frame, "shot": int(shot[action]), "bomb": int(bomb[action])})
        frame = int(info["episode_frame"])
        if now["boss"] and now["playing"] and now["stage"] == 0:
            at, b = around(sprites(e), (now["x"], now["y"]))
            t = len(rows) - 1
            balls += [(t, *p) for p in at]
            boss.append((t, *b))
        there += now["stage"] == 1 and now["playing"]
        if there == 15 and not len(level):
            level = np.rot90(np.asarray(e._core.native_frame()), 1).copy()
        if over or cut or state is not None and now["stage"] > first["stage"]:
            return {"rows": np.array([[r[c] for c in COLUMNS] for r in rows], np.int32), "balls": np.array(balls, np.float32).reshape(-1, 3), "boss": np.array(boss, np.float32).reshape(-1, 3), "begin": begin, "end": frame, "truncated": bool(cut and not over), "level": level}


# The starts at the beginning of stage 2.


class Recording:
    """A person's recording: a button mask a frame, and the state it begins with (from the long run's `scoring.cores`)."""

    def __init__(self, path):
        data = np.frombuffer(unzstd(os.path.join(path, "inputs.bin")), dtype=np.uint8)
        if data[:8].tobytes() != b"GTHINPUT" or (len(data) - 8) % 3:
            raise ValueError("%s: not an inputs.bin" % path)
        f = data[8:].reshape(-1, 3)
        self.masks, self.start = f[:, 0].astype(int) | f[:, 1].astype(int) << 8, unzstd(os.path.join(path, "start.state"))


def with_values(state, ram, values):
    """The savestate ``state`` with other ships, bombs and power in its memory ``ram``, and that memory."""
    want = bytearray(ram)
    for name, v in values.items():
        at, size = (POWER_TIME, 2) if name == "power_time" else (FIELDS[name], 1)
        want[at : at + size] = int(v).to_bytes(size, "little")
    if state.count(ram) != 1:
        raise ValueError("the memory isn't once in the savestate")
    return state.replace(ram, bytes(want)), bytes(want)


def cut(core, recording):
    """(the state at the first moment of stage 2 in which the ship can be steered, with a new game's ships, bombs and power; {"frame", "had": what was there, "after": a step later}).
    None if the recording doesn't get there."""
    core.unserialize(recording.start)
    for i, mask in enumerate(recording.masks.tolist()):
        core.run_inputs([(mask, 1)])
        now = read(core.memory(2))
        if now["stage"] == 1 and now["playing"] and now["state"] == PLAYS and now["lives"]:
            break
    else:
        return None
    state, ram = with_values(bytes(core.serialize()), bytes(core.memory(2)), NEW_GAME)
    core.unserialize(state)
    if bytes(core.memory(2)) != ram:
        raise ValueError("the change didn't take, or changed something else")
    core.run_inputs([(0, PROTOCOL["noop_max"] + STEP)])
    after = read(core.memory(2))
    if any(after[k] != v for k, v in NEW_GAME.items() if k in after):
        raise ValueError("the longest wait changes the ships, bombs or power: %s" % after)
    return state, {"frame": i, "had": {k: now[k] for k in ("lives", "bombs", "power", "score")}}


def cut_all(data_dir, rom_dir, games_dir, recordings, wins, out):
    """Writes ``out``/<k>.state and starts.json, one per recorded win, in the wins' order."""
    from pathlib import Path

    from gtharness import _native

    c = _native.GameConfig.load(Path(games_dir) / "gunbird" / "game.toml")
    core = _native.Core(os.path.join(data_dir, "cores", "fbneo_libretro.dylib"), os.path.join(rom_dir, "gunbird.zip"), os.path.join(data_dir, "system"), c.core_options, c.settle_frames, 1, 1, None, 0, "area", False, False)
    os.makedirs(out, exist_ok=True)
    found = []
    try:
        for win in wins:
            got = cut(core, Recording(os.path.join(recordings, win.removeprefix("human-") + ".gthrec")))
            if got is None:
                continue
            with open(os.path.join(out, "%02d.state" % len(found)), "wb") as f:
                f.write(got[0])
            found.append({"file": "%02d.state" % len(found), "win": win, "sha256": hashlib.sha256(got[0]).hexdigest(), **got[1]})
    finally:
        core.close()
    with open(os.path.join(out, "starts.json"), "w", encoding="utf-8") as f:
        json.dump(found, f, indent=1)
    return found
