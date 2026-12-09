import gymnasium as gym
import numpy as np
import pytest

from gthrl import envs


def test_pong_masks():
    config = envs.game_config("atari-pong")
    assert config.n_actions == 144
    minimal = envs.atari_minimal_mask(config)
    # ALE's minimal set [NOOP, FIRE, RIGHT, LEFT, RIGHTFIRE, LEFTFIRE] as flat actions.
    assert sorted(np.flatnonzero(minimal).tolist()) == sorted(config.from_atari(a) for a in [0, 1, 3, 4, 11, 12])
    distinct = envs.distinct_actions_mask(config)
    # Pong maps only the shot slot: 9 directions, shot held or not.
    assert distinct.sum() == 18
    assert distinct[minimal].all()


def test_distinct_actions_of_a_shmup():
    config = envs.game_config("gunbird")
    assert set(config.mapped_slots) == {"shot", "bomb"}
    assert envs.distinct_actions_mask(config).sum() == 9 * 4


class Scripted(gym.Env):
    """Records actions; ends an episode at the steps listed in ``ends``."""

    observation_space = gym.spaces.Discrete(1000)
    action_space = gym.spaces.Discrete(144)

    def __init__(self, ends=()):
        self.log, self.ends, self.t = [], set(ends), 0

    def reset(self, **kwargs):
        self.log.append("reset")
        return 0, {}

    def step(self, action):
        self.t += 1
        self.log.append(action)
        return self.t, 1.0, self.t in self.ends, False, {}


def test_fire_on_reset():
    env = envs.FireOnReset(Scripted(), 7, 9)
    obs, _ = env.reset(seed=1)
    assert env.unwrapped.log == ["reset", 7, 9]
    assert obs == 2


def test_fire_on_reset_resets_again_when_it_ends():
    env = envs.FireOnReset(Scripted(ends=[1]), 7, 9)
    env.reset()
    assert env.unwrapped.log == ["reset", 7, "reset", 9]


def test_cleanrl_protocol_names_every_choice():
    import inspect

    required = {
        n for n, p in inspect.signature(envs.retro_env).parameters.items()
        if p.kind is p.KEYWORD_ONLY and p.default is p.empty
    }
    # fire_on_reset depends on the game: cleanrl_fire_on_reset.
    assert required - {"reward", "fire_on_reset"} == set(envs.CLEANRL_ATARI)


def test_fire_reset_follows_cleanrl():
    pong = envs.game_config("atari-pong")
    assert envs.cleanrl_fire_on_reset(pong)
    # FireResetEnv steps minimal-set indices 1 and 2: Pong's FIRE and RIGHT (ALE 1 and 3).
    assert envs.fire_reset_actions(pong) == (pong.from_atari(1), pong.from_atari(3))
    pacman = envs.game_config("atari-ms-pacman")  # no FIRE in its minimal set
    assert not envs.cleanrl_fire_on_reset(pacman)
    with pytest.raises(ValueError, match="fire on reset"):
        envs.fire_reset_actions(pacman)
    assert not envs.cleanrl_fire_on_reset(envs.game_config("gunbird"))
