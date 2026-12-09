"""Environment factories for the tests: `ProcessVecEnv` spawns its processes, so factories must
be importable by name there (this module, on conftest's sys.path)."""

from pathlib import Path

from gtharness import _native
from gtharness.env import RetroEnv
from gtharness.rewards import score_delta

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


def testcore_env(core_path, *, terminate_at=1000, max_episode_frames=None, obs_size=(24, 32), grayscale=True):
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
        reward=score_delta,
        reset_state=None,
        sticky_prob=0.0,
        max_episode_frames=max_episode_frames,
        credits=1,
        noop_max=0,
        later_episodes="reload",
        maxpool=False,
        grayscale=grayscale,
    )
