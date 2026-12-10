"""Per-game readouts (`gthrl.readouts`) on the test core with lives and a [reward] table, alone
through a same-step-autoreset vector env and through the Trainer's log."""

import functools

import numpy as np
import pytest
import torch
from gtharness.vecenv import ProcessVecEnv

import rl_support
from gthrl.encoders import make_encoder
from gthrl.policy import ActorCritic, Head
from gthrl.ppo import PPOConfig, Trainer
from gthrl.readouts import VecReadouts, readout, unbatch
from test_ppo import SMALL

OBS = (36, 36)
ACTIONS = [0, rl_support.SHOT, rl_support.BOMB, rl_support.SHOT | rl_support.BOMB]


def make_envs(testcore, n, frames):
    factory = functools.partial(rl_support.rewarded_env, testcore, max_episode_frames=frames, obs_size=OBS)
    return ProcessVecEnv([factory] * n, autoreset_mode="SameStep", copy=False, spin_wait=0.0)


def weighted(terms):
    return sum(rl_support.WEIGHTS[k] * v for k, v in terms.items())


def test_unbatch_keeps_only_present_keys():
    infos = {
        "episode_frame": np.array([4, 9]),
        "_episode_frame": np.array([True, True]),
        "ram": {"score": np.array([0, 7]), "_score": np.array([False, True])},
        "_ram": np.array([True, True]),
        "final_obs": np.array([None, None], dtype=object),
        "_final_obs": np.array([False, False]),
    }
    assert unbatch(infos, 1) == {"episode_frame": 9, "ram": {"score": 7}}
    assert unbatch(infos, 0) == {"episode_frame": 4, "ram": {}}


def test_readout_of_a_game_without_the_conventions():
    r = readout(ret=3.0, length=5, terms={}, final={"episode_frame": 21, "ram": {}}, terminated=False, truncated=True)
    assert r == {"return": 3.0, "length": 5, "frames": 21, "terminated": False, "truncated": True, "score": None, "stage": None, "cleared": None, "lives_lost": None, "terms": {}}


def test_term_sums_equal_the_returned_reward(testcore):
    """Each game's weighted term sums are its return, and the step-level sums per game the
    rewards' total over that game's environments, across same-step resets (a game's last
    step's terms come from final_info)."""
    n, rng = 3, np.random.default_rng(0)
    envs = make_envs(testcore, n, frames=40)
    try:
        envs.reset(seed=11)
        game_of_env = [0, 1, 0]
        tracker = VecReadouts(game_of_env)
        total, games = {0: 0.0, 1: 0.0}, []
        for _ in range(200):
            # Mostly shoot, sometimes bomb: games end by lives (terminated) or the frame cap.
            action = rng.choice(ACTIONS, size=n, p=[0.3, 0.6, 0.05, 0.05])
            _, reward, terminated, truncated, infos = envs.step(action)
            for i, g in enumerate(game_of_env):
                total[g] += float(reward[i])
            games += [g for _, g in tracker.step(reward, terminated, truncated, infos)]
        sums = tracker.take_term_sums()
        assert set(sums) == {0, 1}
        for g in sums:
            assert weighted(sums[g]) == pytest.approx(total[g])
        assert tracker.take_term_sums() == {}
        assert {g["terminated"] for g in games} == {True, False}
        for g in games:
            assert weighted(g["terms"]) == pytest.approx(g["return"])
            assert set(g["terms"]) == {"stage_clear", "life_loss", "score"}
            assert g["score"] == g["terms"]["score"]  # the reset sets the score to 0
            assert g["lives_lost"] == g["terms"]["life_loss"]
            assert g["stage"] == 0 and g["cleared"] is False
            if g["terminated"]:
                assert g["lives_lost"] == rl_support.LIVES
            else:
                assert g["truncated"] and g["lives_lost"] < rl_support.LIVES
        # The reset's frames count toward frames, not length: the same number in every game.
        assert len({g["frames"] - g["length"] for g in games}) == 1
    finally:
        envs.close()


def test_trainer_logs_readouts_and_term_sums(testcore, device):
    torch.manual_seed(0)
    rows = []
    envs = make_envs(testcore, 2, frames=30)
    try:
        mask = np.zeros(144, bool)
        mask[ACTIONS] = True
        policy = ActorCritic(make_encoder("nature", in_channels=2, obs_hw=OBS), recurrent_hidden=None, heads=[Head.of("g", mask)]).to(device)
        trainer = Trainer(envs, policy, PPOConfig(**SMALL), device=device, game_of_env=[0, 0], teachers=[], total_steps=2 * 32 * 3, seed=5, log=rows.append)
        trainer.train()
        games = [e for r in rows for e in r["episodes"]]
        assert games and all(set(e) >= {"env", "game", "return", "length", "frames", "score", "stage", "cleared", "lives_lost", "terms"} for e in games)
        for e in games:
            assert weighted(e["terms"]) == pytest.approx(e["return"])
        assert all(set(r["reward_terms"]) == {0} and set(r["reward_terms"][0]) == {"stage_clear", "life_loss", "score"} for r in rows)
    finally:
        envs.close()
