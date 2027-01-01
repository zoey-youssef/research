"""gthrl.acting against ActorCritic.act, bit for bit; on CUDA that is a replayed recording against a pass launched kernel by kernel."""

import functools
import os
import subprocess
import sys

import numpy as np
import pytest
import rl_support
import torch

from gthrl import acting, overlap
from gthrl.encoders import make_encoder
from gthrl.policy import ActorCritic, Head
from gthrl.ppo import CLEANRL_ATARI_PPO, PPOConfig, Teacher

OBS = (160, 112)
KINDS = {"stack": dict(recurrent_hidden=None), "lstm": dict(recurrent_hidden=256), "lstm-norm": dict(recurrent_hidden=256, core_norm=True)}


def make(kind, device, obs=OBS, heads=1, seed=0):
    """``heads`` games: a head each, or "squares-one-head", told apart by `gthrl.squares.Squares` alone."""
    if kind.startswith("squares"):
        return rl_support.squares(4, obs, games=heads, heads=1 if kind == "squares-one-head" else None, square=8 if obs == OBS else 12, recurrent_hidden=256 if kind == "squares-lstm" else None, seed=seed).to(device)
    torch.manual_seed(seed)
    masks = [np.arange(144) % (k + 4) == 0 for k in range(heads)]
    return ActorCritic(make_encoder("impala", in_channels=4, obs_hw=obs), heads=[Head.of(str(k), m) for k, m in enumerate(masks)], **KINDS[kind]).to(device)


def same(a, b):
    return a.dtype == b.dtype and a.shape == b.shape and torch.equal(a.reshape(-1).view(torch.uint8) if a.is_floating_point() else a, b.reshape(-1).view(torch.uint8) if b.is_floating_point() else b)


def batches(n, batch, device, heads=1):
    g = torch.Generator().manual_seed(5)
    for _ in range(n):
        yield (torch.randint(0, 256, (batch, 4, *OBS), dtype=torch.uint8, generator=g).to(device), (torch.rand(batch, generator=g) < 0.3).float().to(device), torch.randint(0, heads, (batch,), generator=g).to(device))


@pytest.mark.parametrize("heads", [1, 2])
@pytest.mark.parametrize("kind", [*KINDS, "squares", "squares-one-head", "squares-lstm"])
def test_samples_are_acts_to_the_bit(kind, heads, device):
    policy = make(kind, device, heads=heads)
    fast = acting.Acting(policy, device)
    for size in (8, 3, 8):  # two batch sizes, and back to the first
        want_state = got_state = policy.initial_state(size, device)
        for i, (obs, done, game) in enumerate(batches(6, size, device, heads)):
            if i == 3:  # as the optimizer does
                with torch.no_grad():
                    for p in policy.parameters():
                        p.add_(torch.randn_like(p), alpha=0.01)
            torch.manual_seed(i)
            with torch.no_grad():
                action, logprob, _, value, logits, want_state = policy.act(obs, want_state, done, game)
            after = torch.rand(4, device=device)
            torch.manual_seed(i)
            got = fast.sample(obs, got_state, done, game)
            assert same(torch.rand(4, device=device), after)  # the generator has moved as far
            assert same(got[0], action) and same(got[1], logprob) and same(got[2], value)
            # A last bit in the probabilities hardly ever changes a draw, so they are compared too.
            _, logp, probs, *_ = fast._run("logits", obs, got_state, done, game)
            dist = torch.distributions.Categorical(logits=logits)
            assert same(probs, dist.probs) and same(logp, dist.logits)
            got_state = None if got[3] is None else tuple(x.clone() for x in got[3])
            assert (want_state is None) == (got_state is None) and all(same(x, y) for x, y in zip(want_state or (), got_state or ()))
            assert same(fast.logits(obs, want_state, done, game)[0], policy(obs, want_state, done, game)[0].detach())
    if torch.device(device).type == "cuda":
        assert len(fast.recordings) == 4  # sample and logits, two batch sizes


def test_weights_that_moved_are_read_where_they_are(device):
    policy = make("stack", device)
    fast = acting.Acting(policy, device)
    (obs, done, game), = batches(1, 8, device)
    before = fast.logits(obs, None, done, game)[0].clone()
    other = make("stack", device, seed=1)
    for p, q in zip(policy.parameters(), other.parameters()):
        p.data = q.data
    after = fast.logits(obs, None, done, game)[0]
    assert same(after, policy(obs, None, done, game)[0].detach()) and not torch.equal(before, after)


def gone_bad(device, bad):
    """Samples from a policy whose weights are ``bad``, reads the action as a rollout does, and returns the error."""
    policy = make("stack", device)
    fast = acting.Acting(policy, device)
    (obs, done, game), = batches(1, 8, device)
    fast.sample(obs, None, done, game)[0].cpu()
    with torch.no_grad():
        for p in policy.parameters():  # in place, as an update would
            p.fill_(bad)
    try:
        fast.sample(obs, None, done, game)[0].cpu()
    except RuntimeError as e:
        return e


@pytest.mark.parametrize("bad", ["nan", "inf"])
def test_a_policy_gone_bad_ends_the_rollout(bad, device):
    if torch.device(device).type != "cuda":
        assert gone_bad(device, float(bad)) is not None
        return
    # In a process of its own: CUDA's assertion leaves the process without the GPU.
    code = "import sys; sys.path[:0] = sys.argv[1:3]; import test_acting; print('ended by', type(test_acting.gone_bad(sys.argv[3], float(sys.argv[4]))).__name__)"
    tests = os.path.dirname(os.path.abspath(__file__))
    done = subprocess.run([sys.executable, "-c", code, tests, os.path.dirname(os.path.dirname(tests)), str(device), bad], capture_output=True, text=True, timeout=300)
    assert "ended by" in done.stdout and "NoneType" not in done.stdout, done.stdout + done.stderr


@pytest.mark.parametrize("kind", ["stack", "lstm-norm", "squares-one-head"])
def test_a_rollout_is_the_same_to_the_bit(kind, device, testcore):
    """Two iterations' buffers with the weights held still (CUDA's backward doesn't repeat to the bit), a teacher at work."""

    def rollouts(record):
        factory = functools.partial(rl_support.testcore_env, testcore, max_episode_frames=11, obs_size=(36, 36))
        envs = overlap.make_groups(factory, 4, 2, 0.0)
        try:
            games = [0, 2, 1, 0] if kind.startswith("squares") else [0] * 4
            policy, teacher = (make(kind, device, (36, 36), heads=max(games) + 1, seed=s) for s in (0, 1))
            cfg = PPOConfig(**{**CLEANRL_ATARI_PPO, "num_steps": 12, "num_minibatches": 2, "life_loss_ends_episode": False, "reward_clip": None, "frame_stack": 4})
            tr = overlap.OverlapTrainer(envs, policy, cfg, device=device, game_of_env=games, teachers=[Teacher(teacher, 1.0, 1.0, {g: g for g in games})], total_steps=96, seed=3, log=lambda row: None)
            for x in (tr.acting, *tr.teaching):
                x.record = x.record and record
            out = []
            tr._update = lambda adv, ret: out.extend(x.clone() for x in (tr.obs, tr.actions, tr.logprobs, tr.values, tr.dones, tr.rewards, tr.teacher_logits[0], *(tr.state or ()), adv, ret, torch.rand(4, device=device))) or {}
            tr.game_np = tr.game.cpu().numpy()
            tr._reset_envs()
            torch.manual_seed(7)
            for _ in range(2):
                tr._update(*tr._rollout()[:2])
            assert bool(tr.recordings) == (record and torch.device(device).type == "cuda")
            return out
        finally:
            envs.close()

    want, got = rollouts(False), rollouts(True)
    assert len(want) == 2 * (12 if kind == "lstm-norm" else 10) and all(same(a, b) for a, b in zip(want, got))
