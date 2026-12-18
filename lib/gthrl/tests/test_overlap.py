"""gthrl.overlap against the lockstep `Trainer`, on the test core; a teacher's falling weight."""

import functools

import numpy as np
import pytest
import rl_support
import torch
from gtharness.vecenv import ProcessVecEnv
from torch import nn

from gthrl.device import Upload
from gthrl.encoders import make_encoder
from gthrl.overlap import OverlapTrainer, make_groups
from gthrl.policy import ActorCritic, Head
from gthrl.ppo import CLEANRL_ATARI_PPO, LinearDecay, PPOConfig, Teacher, Trainer

OBS = (36, 36)
ENVS, STEPS, FRAMES = 4, 16, 11  # games end inside every rollout


class Stub(nn.Module):
    """A deterministic policy in exact integer arithmetic, sample by sample: it acts greedily on
    a weighted sum of the observation's bytes and, if recurrent, of a counter its state carries and
    a done resets. The real policies draw from torch's generator in another order per group."""

    n_actions = 144
    head_names = ["stub"]

    def __init__(self, recurrent, shift=0):
        super().__init__()
        self.w = nn.Parameter(torch.zeros(1))
        self.recurrent, self.shift = recurrent, shift

    def initial_state(self, n, device):
        z = torch.zeros(1, n, 1, device=device)
        return (z, z.clone()) if self.recurrent else None

    def forward(self, obs, state, done, game):
        x = obs.reshape(obs.shape[0], -1).to(torch.int64)
        f = (x * (torch.arange(x.shape[1], device=x.device) % 7 + 1)).sum(1) + self.shift
        if state is not None:
            h = state[0][0, :, 0] * (1.0 - done) + 1.0
            state = (h.view(1, -1, 1), state[1] + 1.0)
            f = f + 13 * h.to(torch.int64)
        logits = ((f.unsqueeze(1) + 31 * torch.arange(self.n_actions, device=x.device)) % 97).float()
        return logits, (f % 1000).float(), state

    def act(self, obs, state, done, game, action=None):
        logits, values, state = self(obs, state, done, game)
        action = logits.argmax(-1) if action is None else action
        logp = torch.log_softmax(logits, -1).gather(1, action.unsqueeze(1)).squeeze(1)
        return action, logp, torch.zeros_like(values), values, logits, state


def config(**kw):
    return PPOConfig(**{**CLEANRL_ATARI_PPO, "num_steps": STEPS, "num_minibatches": 2, "life_loss_ends_episode": False, "reward_clip": None, "frame_stack": 2, **kw})


def factory(testcore):
    return functools.partial(rl_support.testcore_env, testcore, max_episode_frames=FRAMES, obs_size=OBS)


def lockstep(testcore):
    return ProcessVecEnv([factory(testcore)] * ENVS, autoreset_mode="SameStep", copy=False, spin_wait=0.0)


def rollouts(cls, envs, device, recurrent, n=3):
    """What ``n`` rollouts fill, with a recurrent teacher beside the stub."""
    try:
        teacher = Teacher(Stub(True, shift=5).to(device), weight=1.0, temperature=0.5, heads={0: 0})
        tr = cls(envs, Stub(recurrent).to(device), config(), device=device, game_of_env=[0] * ENVS, teachers=[teacher], total_steps=n * ENVS * STEPS, seed=3, log=None)
        tr.game_np = tr.game.cpu().numpy()
        tr._reset_envs()
        out = []
        for _ in range(n):
            adv, ret, finished = tr._rollout()
            tensors = [adv, ret, tr.obs, tr.actions, tr.logprobs, tr.values, tr.rewards, tr.dones, tr.teacher_logits[0], *tr.teacher_state[0], *(tr.state or ())]
            out.append(([t.clone() for t in tensors], finished, tr.global_step))
        return out
    finally:
        envs.close()


def same(a, b):
    return all(x[1:] == y[1:] and all(torch.equal(u, v) for u, v in zip(x[0], y[0])) for x, y in zip(a, b))


class StaleTeacher(OverlapTrainer):
    """A mutant: the teacher's core state isn't written back."""

    def _act(self, g, step):
        keep = [s.clone() for s in self.teacher_state[0]]
        super()._act(g, step)
        for s, k in zip(self.teacher_state[0], keep):
            s.copy_(k)


@pytest.mark.parametrize("recurrent", [False, True], ids=["stack", "recurrent"])
def test_fills_the_same_buffers_as_the_lockstep_trainer(testcore, device, recurrent):
    want = rollouts(Trainer, lockstep(testcore), device, recurrent)
    assert sum(len(r[1]) for r in want) > 0
    for groups in (1, 2):
        assert same(want, rollouts(OverlapTrainer, make_groups(factory(testcore), ENVS, groups, 0.0), device, recurrent)), groups
    assert not same(want, rollouts(StaleTeacher, make_groups(factory(testcore), ENVS, 2, 0.0), device, recurrent))


def test_uploads_go_together_and_without_a_wait(device):
    """On CUDA the sync-debug mode raises at a blocking copy, so the copy itself is checked not to wait; the wait for
    the previous copy before its buffer is written again (an event's) is outside what that mode sees."""
    upload, rng = Upload(device), np.random.default_rng(0)
    sent, got = [], []
    for n in (3, 8, 5):  # the memory they pass through grows, and is used again
        arrays = [rng.integers(0, 256, (n, 7, 5, 1), dtype=np.uint8), rng.random(n, dtype=np.float32), rng.random(n) < 0.5]
        arrays[0].flags.writeable = False  # as the environments' may be
        if device == "cuda":
            torch.cuda.set_sync_debug_mode("error")
        try:
            tensors = upload(*arrays)
        finally:
            if device == "cuda":
                torch.cuda.set_sync_debug_mode("default")
        if device == "cuda" and n == 5:
            assert tensors[0].data_ptr() == got[-1][0]  # where the last call's landed, as it fits: a recording can read it
        assert all(t.device.type == device for t in tensors)
        got.append((tensors[0].data_ptr(), [t.cpu() for t in tensors]))  # before the next call overwrites them
        sent.append([a.copy() for a in arrays])
    for arrays, (_, tensors) in zip(sent, got, strict=True):
        for a, t in zip(arrays, tensors, strict=True):
            assert t.numpy().dtype == a.dtype and np.array_equal(t.numpy(), a)


def test_groups_and_life_loss_are_validated(testcore):
    with pytest.raises(ValueError, match="equal groups"):
        make_groups(factory(testcore), 4, 3, 0.0)
    envs = make_groups(factory(testcore), 2, 2, 0.0)
    kw = dict(device="cpu", game_of_env=[0, 0], teachers=[], total_steps=64, seed=0, log=None)
    try:
        with pytest.raises(ValueError, match="life_loss"):
            OverlapTrainer(envs, Stub(False), config(life_loss_ends_episode=True), **kw)
        with pytest.raises(TypeError, match="EnvGroups"):
            OverlapTrainer(envs.groups[0], Stub(False), config(), **kw)
    finally:
        envs.close()


# --- The falling weight


def test_linear_decay():
    w = LinearDecay(0.5, 500_000, 2_500_000)
    assert [w.at(s) for s in (0, 500_000, 1_500_000, 2_500_000, 9_000_000)] == [0.5, 0.5, 0.25, 0.0, 0.0]
    assert 0 < w.at(2_499_999) < 1e-6
    for bad in ((-1.0, 0, 1), (1.0, 2, 2), (1.0, -1, 2)):
        with pytest.raises(ValueError):
            LinearDecay(*bad)


def policy(device, recurrent=None):
    mask = [a in (0, rl_support.SHOT) for a in range(144)]
    return ActorCritic(make_encoder("nature", in_channels=2, obs_hw=OBS), recurrent_hidden=recurrent, heads=[Head.of("g", mask)]).to(device)


def train(testcore, device, teachers, *, start=0, iterations=4, ckpt=None, load=None, until=None):
    rows = []
    envs = make_groups(factory(testcore), ENVS, 2, 0.0)
    try:
        torch.manual_seed(0)
        student = policy(device)
        tr = OverlapTrainer(envs, student, config(), device=device, game_of_env=[0] * ENVS, teachers=teachers, total_steps=iterations * ENVS * STEPS, seed=1, log=rows.append)
        if load:
            tr.load(load)
        elif start:
            tr.count_pretraining(start)
        torch.manual_seed(7)
        tr.train(until_step=until, checkpoint_path=ckpt, checkpoint_every=1 if ckpt else None)
        return rows, [p.detach().cpu().clone() for p in student.parameters()]
    finally:
        envs.close()


class Counting(nn.Module):
    """A teacher that counts its forward passes."""

    def __init__(self, inner):
        super().__init__()
        self.inner, self.calls = inner, 0
        self.n_actions, self.head_names, self.recurrent = inner.n_actions, inner.head_names, inner.recurrent

    def initial_state(self, n, device):
        return self.inner.initial_state(n, device)

    def forward(self, *a):
        self.calls += 1
        return self.inner(*a)


def test_the_weight_falls_by_the_global_step_and_at_zero_the_teacher_is_gone(testcore):
    it = ENVS * STEPS
    torch.manual_seed(9)
    net = Counting(policy("cpu"))
    teacher = Teacher(net, LinearDecay(0.5, it, 3 * it), 1.0, {0: 0})
    rows, _ = train(testcore, "cpu", [teacher], start=it, iterations=5)
    assert [r["global_step"] for r in rows] == [2 * it, 3 * it, 4 * it, 5 * it]
    assert [r["distill_weight_0"] for r in rows] == [0.5, 0.25, 0.0, 0.0]
    assert ["distill_kl_0" in r for r in rows] == [True, True, False, False]
    assert net.calls == 1 + 2 * 2 * STEPS  # the check in the constructor, then two rollouts of two groups

    plain, want = train(testcore, "cpu", [], iterations=3)
    zero, got = train(testcore, "cpu", [Teacher(net, 0.0, 1.0, {0: 0})], iterations=3)
    assert all(torch.equal(a, b) for a, b in zip(want, got))
    _, pulled = train(testcore, "cpu", [Teacher(net, 0.5, 1.0, {0: 0})], iterations=3)
    assert not all(torch.equal(a, b) for a, b in zip(want, pulled))


def test_the_weight_is_the_same_after_a_resume(testcore, device, tmp_path):
    it = ENVS * STEPS
    ck = str(tmp_path / "ck.pt")
    make = lambda: [Teacher(policy(device), LinearDecay(0.5, 0, 4 * it), 1.0, {0: 0})]  # noqa: E731
    first, _ = train(testcore, device, make(), ckpt=ck, until=2 * it)
    rest, _ = train(testcore, device, make(), load=ck)
    assert [r["distill_weight_0"] for r in first + rest] == [0.5, 0.375, 0.25, 0.125]


def test_count_pretraining(testcore):
    envs = make_groups(factory(testcore), ENVS, 2, 0.0)
    it = ENVS * STEPS
    try:
        tr = OverlapTrainer(envs, policy("cpu"), config(), device="cpu", game_of_env=[0] * ENVS, teachers=[], total_steps=4 * it, seed=1, log=None)
        for bad in (it + 1, 4 * it, -it):
            with pytest.raises(ValueError, match="whole rollouts"):
                tr.count_pretraining(bad)
        tr.count_pretraining(it)
        assert (tr.iteration, tr.global_step) == (1, it)
        with pytest.raises(ValueError, match="hasn't started"):
            tr.count_pretraining(it)
    finally:
        envs.close()
