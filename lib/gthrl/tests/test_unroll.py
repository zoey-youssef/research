"""gthrl.unroll against the LSTM stepped from Python, bit for bit, forward and backward, and a whole training
with gthrl.acting's and gthrl.unroll's recordings against one without; on CPU and MPS nothing is recorded."""

import functools

import numpy as np
import pytest
import rl_support
import torch
from torch import nn

from gthrl import overlap
from gthrl.encoders import NatureCNN
from gthrl.policy import ActorCritic, Head
from gthrl.ppo import CLEANRL_ATARI_PPO, LinearDecay, PPOConfig, Teacher
from gthrl.unroll import Recorded

SIZES = {"small": (32, 24, 16), "real": (128, 256, 256)}
"""Steps, features, hidden size."""


class Encoder(nn.Module):
    """Its backward repeats to the bit on every device, as the convolutions' max-pool's doesn't on CUDA."""

    def __init__(self, features):
        super().__init__()
        self.out_dim = features
        self.scale = nn.Parameter(torch.ones(features))

    def forward(self, obs):
        self.features = obs.float() / 255.0 * self.scale
        self.features.retain_grad()
        return self.features


def same(a, b):
    return a.dtype == b.dtype and a.shape == b.shape and torch.equal(a.reshape(-1).view(torch.uint8), b.reshape(-1).view(torch.uint8))


def make(device, steps, features, hidden, norm=False, seed=0):
    torch.manual_seed(seed)
    return ActorCritic(Encoder(features), recurrent_hidden=hidden, heads=[Head.of("x", np.ones(144, bool))], core_norm=norm).to(device)


def minibatch(g, device, envs, steps, features, hidden):
    x = [torch.randint(0, 256, (steps * envs, features), dtype=torch.uint8, generator=g), (torch.rand(steps * envs, generator=g) < 0.2).float(), torch.randn(1, envs, hidden, generator=g),
         torch.randn(1, envs, hidden, generator=g), torch.randint(0, 144, (steps * envs,), generator=g), torch.randn(steps * envs, generator=g)]
    return [t.to(device) for t in x]


@pytest.mark.parametrize("norm", [False, True])
@pytest.mark.parametrize("size", SIZES)
def test_the_update_is_the_same_to_the_bit(size, norm, device):
    STEPS, FEATURES, HIDDEN = SIZES[size]
    policy = make(device, STEPS, FEATURES, HIDDEN, norm)
    recorded = Recorded(policy, device)
    g = torch.Generator().manual_seed(1)

    def one(envs, replay, inputs):
        obs, done, h, c, action, weight = inputs
        for p in policy.parameters():
            p.grad = None
        game = torch.zeros(STEPS * envs, dtype=torch.long, device=device)
        if replay:
            with recorded.used():
                out = policy.act(obs, (h, c), done, game, action)
        else:
            out = policy.act(obs, (h, c), done, game, action)
        _, logprob, entropy, value, logits, _ = out
        (logprob * weight + 0.01 * entropy + (value - weight) ** 2).mean().backward()
        return [logprob.detach(), entropy.detach(), value.detach(), logits.detach(), policy.encoder.features.grad, *(p.grad.clone() for p in policy.parameters())]

    for round_, envs in enumerate((4, 4, 2, 4, 4)):  # another shape, and back
        inputs = minibatch(g, device, envs, STEPS, FEATURES, HIDDEN)
        want, got = one(envs, False, inputs), one(envs, True, inputs)
        assert all(same(a, b) for a, b in zip(want, got)), round_
        assert any(float(p.grad.abs().max()) > 0 for p in policy.lstm.parameters())
        with torch.no_grad():  # in place, as the optimizer does
            for p in policy.parameters():
                p.sub_(p.grad, alpha=0.1)
    assert policy.core_in_update is None
    if torch.device(device).type == "cuda":
        assert len(recorded.recordings) == 2


def core_gradients(policy, recorded, batches, between):
    """The LSTM's gradients after a backward for each of ``batches``, with ``between`` before each."""
    for p in policy.parameters():
        p.grad = None
    for obs, done, h, c, action, weight in batches:
        between(policy)
        with recorded.used():
            _, logprob, _, value, _, _ = policy.act(obs, (h, c), done, torch.zeros_like(action), action)
        (logprob * weight + value**2).mean().backward()
    return [p.grad.clone() for p in policy.lstm.parameters()]


@pytest.mark.parametrize("between", ["nothing", "zeroed in place", "None"])
def test_gradients_add_up_as_without_the_recording(between, device):
    size = SIZES["small"]
    policy = make(device, *size)
    g = torch.Generator().manual_seed(2)
    batches = [minibatch(g, device, 4, *size) for _ in range(3)]
    how = {"nothing": lambda p: None, "zeroed in place": lambda p: p.zero_grad(set_to_none=False), "None": lambda p: p.zero_grad()}[between]
    want, got = (core_gradients(policy, Recorded(policy, device, record=r), batches, how) for r in (False, True))
    assert all(same(a, b) for a, b in zip(want, got)) and float(want[0].abs().max()) > 0


def test_weights_that_moved_are_read_where_they_are(device):
    size = SIZES["small"]
    policy, other = make(device, *size), make(device, *size, seed=1)
    recorded, plain = Recorded(policy, device), Recorded(policy, device, record=False)
    batch = [minibatch(torch.Generator().manual_seed(3), device, 4, *size)]
    before = core_gradients(policy, recorded, batch, lambda p: None)
    for p, q in zip(policy.parameters(), other.parameters()):
        p.data = q.data
    want, got = (core_gradients(policy, r, batch, lambda p: None) for r in (plain, recorded))
    assert all(same(a, b) for a, b in zip(want, got)) and not torch.equal(before[0], got[0])


def whole_training(testcore, device, path, kind, record):
    """Five iterations of PPO with a teacher that fades out in the fourth, going back after the third to the
    checkpoint of the second with the recordings live. Everything that was learned or drawn, as tensors, the
    log, and the trainer. At the runs' size on CUDA; its encoder has no max-pool, whose backward there
    doesn't repeat to the bit."""
    cuda = torch.device(device).type == "cuda"
    envs, steps, hw, hidden, features = (16, 128, (160, 112), 256, 256) if cuda else (4, 12, (36, 36), 32, 32)
    groups = overlap.make_groups(functools.partial(rl_support.testcore_env, testcore, max_episode_frames=23, obs_size=hw), envs, 2, 0.0)
    try:
        def make_policy(seed):
            torch.manual_seed(seed)
            core = {"stack": dict(recurrent_hidden=None), "lstm": dict(recurrent_hidden=hidden), "lstm-norm": dict(recurrent_hidden=hidden, core_norm=True)}[kind]
            return ActorCritic(NatureCNN(4, hw, out_dim=features), heads=[Head.of("x", np.ones(144, bool))], **core).to(device)

        policy, teacher, rows, batch = make_policy(0), make_policy(1), [], envs * steps
        cfg = PPOConfig(**{**CLEANRL_ATARI_PPO, "num_steps": steps, "num_minibatches": 4, "life_loss_ends_episode": False, "reward_clip": None, "frame_stack": 4})
        tr = overlap.OverlapTrainer(groups, policy, cfg, device=device, game_of_env=[0] * envs, teachers=[Teacher(teacher, LinearDecay(1.0, 0, int(3.5 * batch)), 1.0, {0: 0})], total_steps=5 * batch, seed=3, log=rows.append)
        for x in (tr.acting, *tr.teaching, tr.core):
            x.record = x.record and record
        tr.train(until_step=2 * batch, checkpoint_path=path, checkpoint_every=2)
        tr.train(until_step=3 * batch)
        live = [dict(x.recordings) for x in (tr.acting, *tr.teaching, tr.core)]
        tr.load(path)
        tr.train()
        for before, x in zip(live, (tr.acting, *tr.teaching, tr.core)):
            assert all(x.recordings[k] is v for k, v in before.items())  # the load left them as they were
            assert bool(before) == (cuda and record and (x is not tr.core or kind != "stack"))
        state = [v for s in tr.optimizer.state_dict()["state"].values() for v in s.values()]
        tensors = [*policy.state_dict().values(), *state, torch.rand(4, device=device), torch.rand(4)]
        assert [r["distill_weight_0"] > 0 for r in rows] == [True, True, True, True, True, False]
        return [t.detach().cpu().clone() for t in tensors], [{k: v for k, v in r.items() if k not in ("sps", "rollout_s", "update_s")} for r in rows]
    finally:
        groups.close()


@pytest.mark.parametrize("kind", ["stack", "lstm", "lstm-norm"])
def test_a_whole_training_is_the_same_to_the_bit(kind, device, testcore, tmp_path, monkeypatch):
    monkeypatch.setattr(torch.backends.cudnn, "deterministic", True)
    run = lambda name, record: whole_training(testcore, device, str(tmp_path / (name + ".pt")), kind, record)  # noqa: E731
    (want, rows), (again, rows_again), (got, got_rows) = run("plain", False), run("again", False), run("recorded", True)
    assert all(torch.equal(a, b) for a, b in zip(want, again)) and rows == rows_again  # else this test can't tell
    assert len(rows) == 6 and any(r["episodes"] for r in rows)
    assert all(torch.equal(a, b) for a, b in zip(want, got)) and rows == got_rows
