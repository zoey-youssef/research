"""The precision audit's arithmetic, and a small audit on the CPU with PyTorch's kernels (no candidate there differs)."""

import functools
import io
import json

import numpy as np
import pytest
import rl_support
import torch

from gthrl import overlap
from gthrl.encoders import make_encoder
from gthrl.policy import ActorCritic, Head
from gthrl.ppo import CLEANRL_ATARI_PPO, PPOConfig
from gthrl.speed import precision


def test_compare_measures_against_the_minibatch_difference():
    ref = {"a": torch.tensor([1.0, 2.0, 0.5]), "b": torch.tensor([0.0, 4.0])}
    other = {"a": torch.tensor([1.0, 2.0, 1.5]), "b": torch.tensor([0.0, 1.0])}  # 1 and 3 apart
    cand = {"a": torch.tensor([1.0, 2.0, 0.6]), "b": torch.tensor([0.0, 0.0])}  # 0.1 and 4 off; b's 4 became 0
    ratio_ref = torch.ones(2000)
    ratio = ratio_ref.clone()
    ratio[:3] += 0.002  # over 1% of a clip range of 0.1
    out = precision.compare(cand, ref, other, ratio, ratio_ref, 0.1)
    assert out["finite"]
    assert out["tensors"]["a"]["share"] == pytest.approx(0.1)
    assert out["tensors"]["b"]["share"] == pytest.approx(4 / 3) and out["tensors"]["b"]["zeros"] == 0.5
    assert out["whole"]["share"] == pytest.approx((0.1**2 + 16) ** 0.5 / 10**0.5)
    assert out["ratio"] == {"max": pytest.approx(0.002, rel=1e-3), "over": 3, "samples": 2000}
    assert precision.worst(out) == ("b", pytest.approx(4 / 3))
    cand["a"][0] = float("nan")
    assert not precision.compare(cand, ref, other, ratio, ratio_ref, 0.1)["finite"]


def test_the_rules_are_the_plans():
    assert precision.RULES == {"time_saved": 0.05, "memory_saved": 0.10, "zeros": 0.01, "gradient_error": 0.05, "ratio_error": 0.01, "ratio_samples": 1e-3}


@pytest.mark.parametrize("recurrent", [None, 16])
def test_an_audit_on_the_cpu(testcore, tmp_path, recurrent):
    """Two candidates that are the same on the CPU (TF32 is CUDA's) give no error, fp64 a small one, and the summary
    reads it all and rules nothing out."""
    torch.manual_seed(0)
    policy = ActorCritic(make_encoder("impala", in_channels=4, obs_hw=(48, 36)), recurrent_hidden=recurrent, heads=[Head.of("x", np.ones(144, bool))])
    envs = overlap.make_groups(functools.partial(rl_support.testcore_env, testcore, max_episode_frames=23, obs_size=(48, 36)), 4, 2, 0.0)
    cfg = PPOConfig(**{**CLEANRL_ATARI_PPO, "num_steps": 16, "num_minibatches": 2, "life_loss_ends_episode": False, "reward_clip": None, "frame_stack": 4})
    try:
        tr = overlap.OverlapTrainer(envs, policy, cfg, device="cpu", game_of_env=[0] * 4, teachers=[], total_steps=10**6, seed=3, log=None)
        tr.game_np = tr.game.cpu().numpy()
        tr._reset_envs()
        before = [p.detach().clone() for p in policy.parameters()]
        audit = precision.Audit(tr, ["torch", "torch-tf32"])
        out, lines = io.StringIO(), []
        precision.errors(audit, 2, out, "test", log=lines.append, baseline="torch")
        assert all(torch.equal(a, b) for a, b in zip(before, policy.parameters(), strict=True))
    finally:
        envs.close()
    rows = [json.loads(line) for line in out.getvalue().splitlines()]
    assert len(rows) == 4 and len(lines) == 4
    c = rows[0]["candidates"]["torch-tf32"]
    assert c["finite"] and c["whole"]["share"] == 0 and c["ratio"]["over"] == 0 and c["whole"]["apart"] > 0
    assert 0 < rows[0]["fp64"]["torch"]["whole"] < 1e-4 and rows[0]["fp64_ratio_max"] < 1e-5
    (tmp_path / "e").mkdir()
    (tmp_path / "e" / "test.jsonl").write_text(out.getvalue())
    table, verdicts = precision.summary(None, str(tmp_path / "e"))
    assert verdicts == {"torch-tf32": "not ruled out"} and "torch-tf32" in table
