"""Environment factories for the tests: `ProcessVecEnv` spawns its processes, so factories must
be importable by name there (this module, on conftest's sys.path)."""

from pathlib import Path

from gtharness import _native
from gtharness.env import RetroEnv
from gtharness.rewards import GameReward, score_delta

SHOT = 1
"""The flat action holding the shot slot (A); the test core scores on every frame it's held."""


def config_toml(terminate_at):
    return f"""
core = "gth_testcore"
settle_frames = 0
orientation = 0
content = {{ file = "none.gthc", size = 0, sha1 = "{"0" * 40}", crc32 = "00000000" }}
buttons = {{ a = "shot", b = "bomb" }}
reset = {{ script = [{{ press = [], frames = 1 }}] }}
episode = {{ terminate = "score >= {terminate_at}" }}
[ram]
score = {{ memory = "system_ram", offset = 0, size = 4, encoding = "bcd" }}
"""


def config(terminate_at=1000):
    return _native.GameConfig.parse(config_toml(terminate_at), "gthrl test")


def testcore_env(core_path, *, terminate_at=1000, max_episode_frames=None, obs_size=(24, 32), grayscale=True, reward=score_delta):
    """The test core: one point a frame while shot is held, an episode ends at ``terminate_at``
    points or ``max_episode_frames`` frames."""
    return RetroEnv(
        config(terminate_at),
        core_path=core_path,
        content_path=None,
        system_dir=Path(core_path).parent,
        frameskip=1,
        obs_size=obs_size,
        action_format="flat",
        reward=reward,
        reset_state=None,
        sticky_prob=0.0,
        max_episode_frames=max_episode_frames,
        credits=1,
        noop_max=0,
        later_episodes="reload",
        maxpool=False,
        grayscale=grayscale,
    )


BOMB = 2
"""The flat action holding the bomb slot (L): the test core takes a life on every frame it's
held."""

LIVES = 3

WEIGHTS = {"stage_clear": 1.0, "life_loss": -1.0, "score": 0.25}


def rewarded_toml(weights=WEIGHTS):
    """The test core with lives (``LIVES`` at reset, a game ends at 0) and a ``[reward]``
    table; ``stage`` and ``cleared`` read RAM bytes the core never writes (always 0). A
    continue (``credits`` > 1) gives the lives back."""
    table = ", ".join("%s = %r" % kv for kv in weights.items())
    return f"""
core = "gth_testcore"
settle_frames = 0
orientation = 0
content = {{ file = "none.gthc", size = 0, sha1 = "{"0" * 40}", crc32 = "00000000" }}
buttons = {{ a = "shot", l = "bomb" }}
reset = {{ script = [{{ press = ["select"], frames = {LIVES} }}, {{ press = [], frames = 1 }}] }}
episode = {{ terminate = "lives == 0 || cleared", continue = [{{ press = ["select"], frames = {LIVES} }}, {{ press = [], frames = 1 }}] }}
reward = {{ {table} }}
[ram]
score = {{ memory = "system_ram", offset = 0, size = 4, encoding = "bcd" }}
lives = {{ memory = "system_ram", offset = 8, size = 1, encoding = "le" }}
stage = {{ memory = "system_ram", offset = 12, size = 1, encoding = "le" }}
cleared = {{ memory = "system_ram", offset = 13, size = 1, encoding = "le" }}
"""


def rewarded_config():
    return _native.GameConfig.parse(rewarded_toml(), "gthrl rewarded test")


def rewarded_env(core_path, *, max_episode_frames, obs_size=(24, 32), frameskip=1, sticky_prob=0.0, noop_max=0, record=None, credits=1):
    """`rewarded_toml`'s game with its `GameReward`: a point a frame with shot held, a life a
    frame with bomb held."""
    config = rewarded_config()
    return RetroEnv(
        config,
        core_path=core_path,
        content_path=None,
        system_dir=Path(core_path).parent,
        frameskip=frameskip,
        obs_size=obs_size,
        action_format="flat",
        reward=GameReward(config),
        reset_state=None,
        sticky_prob=sticky_prob,
        max_episode_frames=max_episode_frames,
        credits=credits,
        noop_max=noop_max,
        later_episodes="reload",
        maxpool=False,
        grayscale=True,
        record=record,
        game_id="gthrl-test",
    )


def off(a, b):
    """How far tensor ``a`` is from ``b``, against ``b``'s size."""
    return float((a.double() - b.double()).norm() / b.double().norm().clamp(min=1e-30))


def same(a, b):
    """Whether two lists of tensors hold the same bits."""
    import torch

    return all(torch.equal(x, y) for x, y in zip(a, b, strict=True))


def small_trainer(core_path, device, policy, *, hw, log, **kw):
    """A short PPO training of ``policy`` on the test core's frames of size ``hw``: 4 environments in 2 groups,
    3 updates of 64 steps."""
    import functools

    from gthrl import overlap
    from gthrl.ppo import CLEANRL_ATARI_PPO, PPOConfig

    envs = overlap.make_groups(functools.partial(testcore_env, core_path, max_episode_frames=23, obs_size=hw), 4, 2, 0.0)
    cfg = PPOConfig(**{**CLEANRL_ATARI_PPO, "num_steps": 16, "num_minibatches": 2, "life_loss_ends_episode": False, "reward_clip": None, "frame_stack": 4})
    return overlap.OverlapTrainer(envs, policy.to(device), cfg, device=device, game_of_env=[0] * 4, teachers=[], total_steps=3 * 64, seed=3, log=log, **kw)


def score_drop(*args):
    """`score_delta`'s opposite: a point lost a frame with shot held."""
    return -score_delta(*args)


def squares(channels, hw, *, games, heads, square=12, width=32, recurrent_hidden=None, mask=None, seed=0):
    """A small policy told its game by `gthrl.squares.Squares`: ``heads`` is a head each (None), or one for all (1).
    Its weights are moved away from where they start, since the scales start at zero and hide the game's second path."""
    import numpy as np
    import torch

    from gthrl.policy import ActorCritic, Head
    from gthrl.squares import Squares

    torch.manual_seed(seed)
    encoder = Squares(channels, hw, square=square, width=width, blocks=2, head_width=8, games=games, game_vector=6, own_vectors=True)
    with torch.no_grad():
        for p in encoder.parameters():
            p.add_(0.05 * torch.randn_like(p))
    mask = np.ones(144, bool) if mask is None else mask
    return ActorCritic(encoder, recurrent_hidden=recurrent_hidden, heads=[Head.of(str(k), mask) for k in range(heads or games)], head_of_game=None if heads is None else (0,) * games)
