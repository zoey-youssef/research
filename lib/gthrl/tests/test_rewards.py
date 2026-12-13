"""`gthrl.rewards.ScoreRiseReward`: every combination of a score rise, a lost life and a stage
clear, and a played game on the test core."""

import functools
import itertools

import numpy as np
import pytest
from gtharness import _native
from gtharness.env import RetroEnv
from gtharness.rewards import GameReward

import rl_support
from gthrl.rewards import ScoreRiseReward

WEIGHTS = dict(score_rise=1.0, life_loss=-1.0, stage_bonus=1.0)

TABLE = {
    # (points, lost a life, stages cleared): reward
    (0, False, 0): 0.0,
    (200, False, 0): 1.0,
    (10_000, False, 0): 1.0,
    (0, True, 0): -1.0,
    (200, True, 0): -1.0,
    (0, False, 1): 1.0,
    (200, False, 1): 2.0,
    (0, True, 1): -1.0,
    (200, True, 1): -1.0,
}


def ram(points=0, lost=False, stages=0):
    return {"score": 500 + points, "lives": 3 - int(lost), "stage": 2 + stages, "cleared": 0}


def wrong(reward, table=TABLE):
    """The table's rows ``reward`` gets wrong."""
    return [k for k, want in table.items() if reward(ram(), ram(*k)) != want]


@pytest.fixture
def config():
    return rl_support.rewarded_config()


def test_every_combination(config):
    assert {(p > 0, lost, s > 0) for p, lost, s in TABLE} == set(itertools.product([False, True], repeat=3))
    assert wrong(ScoreRiseReward(config, **WEIGHTS)) == []


class Summed(ScoreRiseReward):
    """Mutant: a lost life doesn't cancel the rest of its step."""

    def terms(self, previous, current):
        t = super().terms(previous, current)
        return {**t, "score_rise": int(t["score"] > 0), "stage_bonus": t["stage_clear"]}


class StageAnyway(ScoreRiseReward):
    """Mutant: a lost life cancels the score rise, not the stage."""

    def terms(self, previous, current):
        t = super().terms(previous, current)
        return {**t, "stage_bonus": t["stage_clear"]}


class BySize(ScoreRiseReward):
    """Mutant: pays by the points."""

    def terms(self, previous, current):
        t = super().terms(previous, current)
        return {**t, "score_rise": t["score_rise"] * t["score"] // 200}


class Clipped(ScoreRiseReward):
    """Mutant: the sign of the step's sum, as a trainer's reward clipping would give."""

    def total(self, terms):
        return float(np.sign(super().total(terms)))


@pytest.mark.parametrize(
    "mutant, rows",
    [
        (Summed, [(200, True, 0), (0, True, 1), (200, True, 1)]),
        (StageAnyway, [(0, True, 1), (200, True, 1)]),
        (BySize, [(10_000, False, 0)]),
        (Clipped, [(200, False, 1)]),
    ],
)
def test_the_table_catches_a_wrong_reward(config, mutant, rows):
    assert wrong(mutant(config, **WEIGHTS)) == rows


def test_the_table_catches_no_penalty_and_no_reward(config):
    assert (0, True, 0) in wrong(ScoreRiseReward(config, **{**WEIGHTS, "life_loss": 0.0}))
    assert (200, False, 0) in wrong(ScoreRiseReward(config, **{**WEIGHTS, "score_rise": 0.0}))
    assert (0, False, 1) in wrong(ScoreRiseReward(config, **{**WEIGHTS, "stage_bonus": 0.0}))


def test_the_weights_are_required(config):
    for k in WEIGHTS:
        with pytest.raises(TypeError):
            ScoreRiseReward(config, **{w: v for w, v in WEIGHTS.items() if w != k})


def test_a_game_that_cannot_count_a_term_is_refused():
    text = rl_support.rewarded_toml(dict(rl_support.WEIGHTS, stage_clear=0.0))
    text = "\n".join(line for line in text.splitlines() if not line.startswith("stage ="))
    with pytest.raises(ValueError, match="stage_clear"):
        ScoreRiseReward(_native.GameConfig.parse(text, "no stage"), **WEIGHTS)


def test_a_played_game(testcore, monkeypatch):
    """Through `RetroEnv`: the harness's counts are still reported, each step's reward is its
    weighted terms, and a step that scores and loses a life gives -1."""
    monkeypatch.setattr(rl_support, "GameReward", functools.partial(ScoreRiseReward, **WEIGHTS))
    env = rl_support.rewarded_env(testcore, max_episode_frames=300)
    assert isinstance(env, RetroEnv)
    seen = set()
    try:
        env.reset(seed=0)
        for action, want in ((rl_support.SHOT, 1.0), (0, 0.0), (rl_support.BOMB, -1.0), (rl_support.SHOT | rl_support.BOMB, -1.0)):
            _, reward, _, _, info = env.step(action)
            t = info["reward_terms"]
            assert reward == want, (action, reward, t)
            assert set(t) == {"stage_clear", "life_loss", "score", "score_rise", "stage_bonus"}
            assert reward == t["score_rise"] + t["stage_bonus"] - t["life_loss"]
            seen.add((t["score"] > 0, t["life_loss"]))
    finally:
        env.close()
    assert seen == {(True, 0), (False, 0), (False, 1), (True, 1)}


def test_it_is_a_game_reward(config):
    """`RetroEnv` reports terms, and checks the RAM variables, only for a `GameReward`."""
    r = ScoreRiseReward(config, **WEIGHTS)
    assert isinstance(r, GameReward) and r.required_ram == GameReward(config).required_ram
