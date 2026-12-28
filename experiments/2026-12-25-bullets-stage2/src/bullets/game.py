"""Gunbird as the long run plays it (2026-12-24-long-run, `boss.settings.PROTOCOL`), one emulated frame at a time where it matters: which sprites a frame was drawn from, where
the bullets are, and the picture an agent sees, made from the game's own pictures. Agents see frames only; the memory and the sprite list give the labels."""

from __future__ import annotations

import hashlib
import json
import os

import numpy as np

PROTOCOL = dict(frameskip=4, maxpool=True, sticky_prob=0.25, noop_max=30, obs_size=(160, 112), grayscale=True, interpolation="area", max_episode_frames=288_000, later_episodes="reload", credits=1)
OBS, STACK, STEP = PROTOCOL["obs_size"], 4, PROTOCOL["frameskip"]
WIDE, HIGH, NEAR = 224, 320, 48
"""The upright picture, and how many of its pixels may lie between the middles of the ship and of a bullet that is near (the long run's)."""
BULLETS, BULLET_PALETTE = range(3597, 3618), 32
LIVES, PLAYING, STAGE, BOSS, SHIP_X, SHIP_Y = 0x328, 0x274, 0x26C, 0x27D, 0x2D8, 0x2DC
SPRITE = np.dtype([("flip", "i1"), ("prio", "i1"), ("palette", "<i2"), ("x", "<i4"), ("y", "<i4"), ("cols", "<i4"), ("rows", "<i4"), ("xzoom", "<i4"), ("yzoom", "<i4"), ("code", "<i4")])


def make_env(data_dir, rom_dir, hide=False):
    from gtharness.rewards import no_reward
    from gthrl import envs

    return envs.retro_env("gunbird", data_dir, rom_dir, reward=no_reward, fire_on_reset=False, hide_unseen_frames=hide, **PROTOCOL)


def mask():
    """bool per action: whether the policy may take it."""
    from gthrl import envs

    return envs.distinct_actions_mask(envs.game_config("gunbird"))


def sprites(e):
    """The list that the next frame is drawn from."""
    lists = np.frombuffer(e.area("Psikyo sprite lists"), dtype=SPRITE).reshape(2, -1)
    index, ends = (np.frombuffer(e.area("Psikyo sprite list " + n), dtype="<i4") for n in ("index", "ends"))
    k = (int(index[0]) & 1) ^ 1
    return lists[k][: int(ends.reshape(2, -1)[k].max()) + 1].copy()


def boxes(s):
    """(left, top) of sprites on the upright picture. The board's picture lies on its side."""
    return np.stack([s["y"], HIGH - s["x"] - 16 * s["cols"]], 1)


def balls(s):
    """The bullets among the sprites whose middle is on the picture: (their entries' numbers, their middles [n, 2])."""
    at = boxes(s) + 8
    ok = np.isin(s["code"], BULLETS) & (s["palette"] == BULLET_PALETTE) & (at >= 0).all(1) & (at < (WIDE, HIGH)).all(1)
    return np.flatnonzero(ok), at[ok]


def memory(e):
    m = e.memory(2)
    x, y = (int.from_bytes(m[a : a + 2], "little", signed=True) for a in (SHIP_X, SHIP_Y))
    return {"lives": m[LIVES], "playing": m[PLAYING] == 1, "stage": m[STAGE], "boss": m[BOSS] != 0, "ship": (x, HIGH - y)}


def native(core):
    """The upright picture last drawn [320, 224, 3]."""
    return np.rot90(np.asarray(core.native_frame()), 1).copy()


def seen(a, b):
    """What an agent sees of a step whose last two frames are ``a`` and ``b`` [..., 320, 224, 3]: the brighter of the two in every colour, grey, half the size. [..., 160, 112]."""
    x = np.maximum(a, b).astype(np.uint32)
    grey = (19595 * x[..., 0] + 38470 * x[..., 1] + 7471 * x[..., 2] + 0x8000) >> 16
    tall = (grey[..., ::2, :] + grey[..., 1::2, :] + 1) >> 1  # the harness's resizer goes down first, and rounds after each direction
    return ((tall[..., ::2] + tall[..., 1::2] + 1) >> 1).astype(np.uint8)


class Split:
    """Makes ``env``'s steps run frame by frame at their end, so that both frames an agent sees are kept with the sprites they were drawn from. The game stays the same."""

    def __init__(self, env, every=False):
        self.e, self.core, self.every, self.frames = env.unwrapped, env.unwrapped._core, every, []
        run = self.e._run

        def split(buttons, frames, sticky):
            if frames != STEP:
                return run(buttons, frames, sticky)
            self.frames = []
            if not every:
                run(buttons, STEP - 2, sticky)
            for _ in range(STEP if every else 2):
                s = sprites(self.e)
                obs = run(buttons, 1, sticky)
                self.frames.append((native(self.core), s))
            return obs

        self.e._run = split


def starts(folder):
    """The last stored moment of each recorded win: [{"file", "sha256", ...}], in the order of the wins' names."""
    with open(os.path.join(folder, "starts.json"), encoding="utf-8") as f:
        points = [p for p in json.load(f)["points"] if p["place"] is None]
    last = {}
    for p in points:
        if p["recording"] not in last or p["before_clear"] < last[p["recording"]]["before_clear"]:
            last[p["recording"]] = p
    return [last[k] for k in sorted(last)]


def state(folder, point):
    import zstandard

    with open(os.path.join(folder, point["file"]), "rb") as f:
        got = zstandard.ZstdDecompressor().decompress(f.read())
    if hashlib.sha256(got).hexdigest() != point["sha256"]:
        raise ValueError("%s isn't the stored state" % point["file"])
    return got


def policy_of(path, action_mask):
    """The long run's network with a snapshot's weights; ``path``: a file, or a seed for an untrained one."""
    import torch
    from gthrl.encoders import make_encoder
    from gthrl.policy import ActorCritic, Head
    from gthrun import resume

    torch.manual_seed(path if isinstance(path, int) else 0)
    policy = ActorCritic(make_encoder("impala", in_channels=STACK, obs_hw=OBS), recurrent_hidden=None, heads=[Head.of("gunbird", action_mask)], core_norm=False)
    if not isinstance(path, int):
        policy.load_state_dict(resume.load_ckpt(path)["policy"])
    return policy.eval()


class Player:
    """Plays a game with a snapshot, sampling as in training."""

    def __init__(self, policy, env, seed, options=None):
        import torch

        self.torch, self.policy, self.env = torch, policy, env
        self.gen = torch.Generator().manual_seed(seed)
        obs, _ = env.reset(seed=seed, options=options)
        self.stack = np.repeat(np.asarray(obs).reshape(1, *OBS), STACK, 0)
        self.over = False

    def step(self):
        torch = self.torch
        with torch.inference_mode():
            logits, _, _ = self.policy(torch.from_numpy(self.stack[None]), self.policy.initial_state(1, torch.device("cpu")), torch.zeros(1), torch.zeros(1, dtype=torch.long))
            action = int(torch.multinomial(torch.softmax(logits, -1), 1, generator=self.gen))
        obs, _, over, cut, _ = self.env.step(action)
        self.stack = np.concatenate([self.stack[1:], np.asarray(obs).reshape(1, *OBS)])
        self.over = over or cut
