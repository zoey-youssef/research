"""Environments for training: the harness's `RetroEnv` made in each `ProcessVecEnv` process,
and the action masks a policy's heads take.

Every factory here is a module-level function, so ``functools.partial(retro_env, ...)``
pickles into a spawned process (`gtharness.vecenv.ProcessVecEnv`). Every protocol choice is a
required argument: CleanRL's Atari protocol is spelled out once, in `CLEANRL_ATARI`.

What the harness does itself (frameskip, max over the last two frames, no-op starts, sticky
actions, grey, resizing, the episode cap) stays in the harness; this module adds only fire on
reset. Frame stacking, life loss as an episode end and reward clipping happen in the trainer
(`gthrl.ppo`), so the environments keep their raw rewards and episodes for the statistics.
"""

from __future__ import annotations

from pathlib import Path

import gymnasium as gym
import numpy as np
from gtharness import _native, cores
from gtharness.env import GAMES_DIR, RetroEnv

ATARI_FIRE = 1
"""ALE's action number for FIRE (the harness's docs/actions.md, "Atari")."""

CLEANRL_ATARI = dict(
    frameskip=4,
    maxpool=True,
    sticky_prob=0.0,
    noop_max=30,
    obs_size=(84, 84),
    grayscale=True,
    interpolation="area",
    # NoFrameskip-v4's cap in gym 0.2x's registration (max_episode_steps=400,000, which
    # CleanRL's pinned gym used); ale-py 0.12's own registration caps v4 at 108,000 frames.
    max_episode_frames=400_000,
    # v4's reset() is ALE's reset_game() from wherever the last episode ended: chain.
    later_episodes="chain",
    credits=1,
)
"""CleanRL's ppo_atari.py environment (gym ``<Game>NoFrameskip-v4`` and its wrappers) as
`retro_env` arguments, less ``fire_on_reset``, which depends on the game
(`cleanrl_fire_on_reset`). The trainer's side of it: 4 stacked frames, life loss as an episode
end, rewards clipped to their sign (`gthrl.ppo.PPOConfig`)."""


def cleanrl_fire_on_reset(config):
    """Whether CleanRL wraps the game in FireResetEnv: when its minimal action set's action 1
    is FIRE (and it has at least 3 actions). Pong: yes; Ms. Pac-Man: no."""
    minimal = list(config.atari_minimal_actions)
    return len(minimal) >= 3 and minimal[1] == ATARI_FIRE


def fire_reset_actions(config):
    """The flat actions FireResetEnv presses: the minimal set's actions 1 (FIRE) and 2 (Pong's
    RIGHT, not UP: gym's env takes minimal-set indices)."""
    if not cleanrl_fire_on_reset(config):
        raise ValueError("the game's minimal action set doesn't start NOOP, FIRE (fire on reset doesn't apply)")
    minimal = list(config.atari_minimal_actions)
    return config.from_atari(minimal[1]), config.from_atari(minimal[2])


class FireOnReset(gym.Wrapper):
    """baselines' and CleanRL's FireResetEnv: after each reset, press FIRE for a step, then the
    minimal set's action 2 for a step (games that wait for fire to serve or launch). Rewards in those steps are
    dropped, as there; an episode that ends in them is reset again."""

    def __init__(self, env, fire_action, second_action):
        super().__init__(env)
        self._fire = int(fire_action)
        self._second = int(second_action)

    def reset(self, **kwargs):
        obs, info = self.env.reset(**kwargs)
        for action in (self._fire, self._second):
            obs, _, terminated, truncated, info = self.env.step(action)
            if terminated or truncated:
                obs, info = self.env.reset()
        return obs, info


def game_config(game_id, games_dir=GAMES_DIR):
    """The harness's `GameConfig` for ``game_id``, for masks in the parent process."""
    return _native.GameConfig.load(Path(games_dir) / game_id / "game.toml")


def distinct_actions_mask(config):
    """bool [n_actions]: the actions that hold only button slots the game maps. The others
    repeat one of these (an unmapped slot presses nothing), so masking them leaves every
    distinct action once."""
    mapped = {config.slots.index(s) for s in config.mapped_slots}
    mask = np.zeros(config.n_actions, dtype=bool)
    for action in range(config.n_actions):
        _, buttons = config.decode(action)
        mask[action] = all(i in mapped for i in range(len(config.slots)) if buttons >> i & 1)
    return mask


def atari_minimal_mask(config):
    """bool [n_actions]: an Atari game's minimal action set (ALE's getMinimalActionSet, which
    CleanRL's agents play) as flat harness actions."""
    minimal = config.atari_minimal_actions
    if not minimal:
        raise ValueError("the game has no atari_minimal_actions (not an Atari game)")
    mask = np.zeros(config.n_actions, dtype=bool)
    mask[[config.from_atari(a) for a in minimal]] = True
    return mask


def hides_frames(game_id, games_dir=GAMES_DIR):
    """Whether the harness lists ``game_id`` as looking and playing the same when its core doesn't draw
    the frames of a step that nobody sees (the harness's docs/libretro.md, "Hidden frames")."""
    return game_id in cores.HIDES_FRAMES.get(game_config(game_id, games_dir).core, ())


def retro_env(
    game_id,
    data_dir,
    rom_dir,
    *,
    reward,
    frameskip,
    maxpool,
    sticky_prob,
    noop_max,
    obs_size,
    grayscale,
    interpolation,
    max_episode_frames,
    later_episodes,
    credits,
    fire_on_reset,
    games_dir=GAMES_DIR,
    core_path=None,
    record=None,
    hide_unseen_frames=None,
):
    """One `RetroEnv` with flat actions, wrapped in `FireOnReset` when ``fire_on_reset`` (an
    Atari game whose minimal set starts NOOP, FIRE: `fire_reset_actions`; CleanRL applies it
    where `cleanrl_fire_on_reset`).
    Game RAM reaches only the reward, the episode end and ``info["ram"]``, never the
    observation. ``record``: a `gtharness.record.Record` to record each episode as a
    ``.gthrec`` (`gthrl.evaluate`, `gthrl.clips`), or None.
    ``hide_unseen_frames``: whether the core skips drawing the frames a step drops. None: wherever that
    is known to change nothing (`hides_frames`), except in a recorded episode, which needs every frame."""
    if hide_unseen_frames is None:
        hide_unseen_frames = record is None and hides_frames(game_id, games_dir)
    env = RetroEnv.from_game(
        game_id,
        data_dir,
        frameskip=frameskip,
        obs_size=tuple(obs_size),
        action_format="flat",
        reward=reward,
        sticky_prob=sticky_prob,
        max_episode_frames=max_episode_frames,
        noop_max=noop_max,
        later_episodes=later_episodes,
        maxpool=maxpool,
        grayscale=grayscale,
        credits=credits,
        rom_dir=rom_dir,
        core_path=core_path,
        games_dir=games_dir,
        interpolation=interpolation,
        record=record,
        hide_unseen_frames=hide_unseen_frames,
    )
    if fire_on_reset:
        env = FireOnReset(env, *fire_reset_actions(env.config))
    return env
