import hashlib

import gymnasium as gym
import numpy as np
import pytest
from gtharness import cores

import rl_support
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


def test_training_sees_the_same_with_unseen_frames_hidden(testcore, tmp_path, monkeypatch):
    """Through `retro_env` with the runs' frame skip and max-pool: the same observations, rewards, ends and
    RAM, with fewer frames drawn. The harness's tests say the same of each listed game."""
    (tmp_path / "shooter").mkdir()
    (tmp_path / "none.gthc").touch()  # `retro_env` looks for the game by its hash
    toml = rl_support.rewarded_toml().replace("0" * 40, hashlib.sha1(b"").hexdigest())
    (tmp_path / "shooter" / "game.toml").write_text(toml, encoding="utf-8")
    kw = {**envs.CLEANRL_ATARI, "sticky_prob": 0.25, "max_episode_frames": 99, "later_episodes": "reload"}

    def made(**more):
        return envs.retro_env("shooter", tmp_path, tmp_path, reward=rl_support.score_delta, fire_on_reset=False, games_dir=tmp_path, core_path=testcore, **kw, **more)

    def play(env):
        rng, seen = np.random.default_rng(5), [env.reset(seed=3)[0].tobytes()]
        before = env.unwrapped.control("frames drawn")
        for _ in range(100):
            obs, *rest, info = env.step(int(rng.integers(144)))
            seen.append((obs.tobytes(), rest, info["ram"]))
            if rest[1] or rest[2]:
                seen.append(env.reset()[0].tobytes())
        return seen, env.unwrapped.control("frames drawn") - before

    env = made()
    assert not env.unwrapped.hide_unseen_frames  # a game nobody has checked
    shown, drew = play(env)
    env.close()
    monkeypatch.setitem(cores.HIDES_FRAMES, "gth_testcore", frozenset({"shooter"}))
    env = made()
    assert env.unwrapped.hide_unseen_frames
    hidden, drew_less = play(env)
    env.close()
    assert hidden == shown
    assert drew - drew_less > 150  # about 2 of 4 in each of the 100 steps
    env = made(hide_unseen_frames=False)
    assert not env.unwrapped.hide_unseen_frames
    env.close()


def test_gunbird_hides_its_unseen_frames_and_atari_doesnt():
    assert envs.hides_frames("gunbird") and not envs.hides_frames("atari-pong")
