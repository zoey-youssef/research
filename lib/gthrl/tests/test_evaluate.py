"""The evaluator (`gthrl.evaluate`) on the test core with lives and a [reward] table: a seed
plays the same game in this process and in a spawned one, from a checkpoint any device wrote,
recordings, one credit, the summary."""

import functools
from pathlib import Path

import numpy as np
import pytest
import torch
from gtharness.record import Record
from gthrun import resume

import rl_support
from gthrl.encoders import make_encoder
from gthrl.evaluate import EvalProcess, evaluate, summarize
from gthrl.policy import ActorCritic, Head

OBS = (36, 36)
STACK = 2


def policy(recurrent=None):
    mask = np.zeros(144, bool)
    mask[[0, rl_support.SHOT, rl_support.BOMB]] = True
    return ActorCritic(make_encoder("nature", in_channels=STACK, obs_hw=OBS), recurrent_hidden=recurrent, heads=[Head.of("other", mask), Head.of("g", mask)])


def make_env(testcore, record):
    # Sticky actions and no-op starts, so the environment's seed matters too.
    return rl_support.rewarded_env(testcore, max_episode_frames=300, obs_size=OBS, sticky_prob=0.25, noop_max=8, record=record)


def save(path, device):
    """A checkpoint as a trainer on ``device`` writes it: the policy's tensors on that device."""
    torch.manual_seed(0)
    net = policy(recurrent=16).to(device)
    resume.save_ckpt(str(path), {"policy": net.state_dict()})
    return str(path)


@pytest.fixture
def checkpoint(tmp_path):
    return save(tmp_path / "ckpt.pt", "cpu")


def options(testcore, seeds, record=None, **kw):
    return dict(make_policy=functools.partial(policy, recurrent=16), make_env=functools.partial(make_env, testcore), game=1, frame_stack=STACK, life_loss_ends_episode=True, greedy=False, seeds=seeds, record=record) | kw


def run(testcore, checkpoint, seeds, record=None, **kw):
    return evaluate(checkpoint, **options(testcore, seeds, record, **kw))


def key(g):
    return (g["length"], g["score"], g["frames"], g["return"])


def test_a_seed_plays_the_same_game(testcore, checkpoint):
    first = run(testcore, checkpoint, [1000, 1001, 1002, 1003])
    again = run(testcore, checkpoint, [1003, 1000])
    assert first["games"][3] == again["games"][0] and first["games"][0] == again["games"][1]
    # Different seeds play different games (sampled actions, sticky actions, no-op starts).
    assert len({key(g) for g in first["games"]}) > 1
    for g in first["games"]:
        assert g["terminated"] and g["lives_lost"] == rl_support.LIVES and g["cleared"] is False
    assert first["summary"]["games"] == 4 and first["summary"]["clear_rate"] == 0.0


def test_greedy_ignores_the_sampler(testcore, checkpoint):
    a = run(testcore, checkpoint, [5], greedy=True, make_env=functools.partial(rl_support.rewarded_env, testcore, max_episode_frames=60, obs_size=OBS))["games"][0]
    b = run(testcore, checkpoint, [6], greedy=True, make_env=functools.partial(rl_support.rewarded_env, testcore, max_episode_frames=60, obs_size=OBS))["games"][0]
    # Without sticky actions or no-op starts the seed only seeds the sampler, which greedy skips.
    assert key(a) == key(b)


def test_spawned_process_matches_and_records(testcore, checkpoint, tmp_path):
    record = Record(directory=tmp_path / "rec", recorder="policy", player="gthrl test", license="CC0-1.0", checks_every=30)
    here = run(testcore, checkpoint, [7, 8])
    with EvalProcess(threads=1) as proc:
        there = proc.submit(checkpoint, **options(testcore, [7, 8], record)).result(timeout=120)
    recordings = [g.pop("recording") for g in there["games"]]
    assert there == here
    assert len(set(recordings)) == 2 and all(Path(r).is_dir() and Path(r).name.endswith(".gthrec") for r in recordings)


def device_types(ckpt):
    return {t.device.type for t in ckpt["policy"].values()}


def test_a_device_checkpoint_plays_on_the_cpu(testcore, device, tmp_path):
    """A checkpoint a trainer on ``device`` (CUDA, MPS) wrote loads in the spawned CPU
    evaluator and plays the games the same weights written from the CPU play."""
    on_device = save(tmp_path / "device.pt", device)
    # Written on the device, read back onto the CPU (without map_location, MPS tensors would
    # come back on MPS and still play the same games).
    assert device_types(torch.load(on_device, map_location=None, weights_only=True)) == {torch.device(device).type}
    assert device_types(resume.load_ckpt(on_device)) == {"cpu"}
    on_cpu = save(tmp_path / "cpu.pt", "cpu")
    with EvalProcess(threads=1) as proc:
        there = proc.submit(on_device, **options(testcore, [3, 4])).result(timeout=120)
    assert there == run(testcore, on_cpu, [3, 4])


def test_with_runs_every_submitted_evaluation(testcore, checkpoint):
    short = functools.partial(rl_support.rewarded_env, testcore, max_episode_frames=60, obs_size=OBS)
    with EvalProcess(threads=1) as proc:
        futures = [proc.submit(checkpoint, **options(testcore, [s], make_env=short)) for s in (1, 2, 3)]
    assert all(f.done() and not f.cancelled() and f.result()["summary"]["games"] == 1 for f in futures)


@pytest.mark.parametrize("credits", [2, None])
def test_more_than_one_credit_is_refused(testcore, checkpoint, credits):
    env = functools.partial(rl_support.rewarded_env, testcore, max_episode_frames=60, obs_size=OBS, credits=credits)
    with pytest.raises(ValueError, match="one credit"):
        run(testcore, checkpoint, [1], make_env=env)


def test_summarize():
    g = dict(cleared=False, stage=0, score=10, frames=100, lives_lost=3, truncated=False)
    games = [g, {**g, "cleared": True, "stage": 2, "score": 30, "frames": 300, "truncated": True}]
    assert summarize(games) == {"games": 2, "clear_rate": 0.5, "stage_mean": 1.0, "score_mean": 20.0, "frames_mean": 200.0, "past_stage1_rate": 0.5, "lives_lost_mean": 3.0, "truncated_rate": 0.5}
    s = summarize([{**g, "stage": None, "cleared": None}])
    assert s["stage_mean"] is None and s["past_stage1_rate"] is None and s["clear_rate"] is None and s["score_mean"] == 10.0
