"""Checks of the learner on the device that trains (`main.py --device-check cuda`), which the speed test runs before anything else: a minibatch in parts, saving and loading, the schedules, and
the encoder's kernels at 12 channels. From 2026-12-24-long-run."""

from __future__ import annotations

import dataclasses
import os
import tempfile

import numpy as np
import torch
from gthrl import device as devices
from gthrun import entry

from . import course, learner, model, settings

BOMB = tuple(a & 2 > 0 for a in range(8))
ENVS, STEPS, PART = 4, 16, 16


def picture(device):
    """[H, W] of the pictures: the training's on the card, the made-up game's on the CPU, where they would take minutes."""
    return (settings.PROTOCOL if device.type == "cuda" else settings.TOY_PROTOCOL)["obs_size"]


class _Space:
    def __init__(self, shape=None, dtype=None, n=None):
        self.shape, self.dtype, self.n = shape, dtype, n

    def __eq__(self, other):
        return vars(self) == vars(other)


class _Game:
    """Frames, rewards and ends from a seed, whatever is played: no emulator is needed to compare two learners."""

    num_envs = ENVS // 2
    single_action_space = _Space(n=8)

    def __init__(self, hw, arm):
        self.single_observation_space = _Space((*hw, 3 * arm.held), np.uint8)

    def reset(self, *, seed):
        self.rng = np.random.default_rng(seed)
        return self._frames(), {}

    def _frames(self):
        return self.rng.integers(0, 255, (self.num_envs, *self.single_observation_space.shape), dtype=np.uint8)

    def step_async(self, actions):
        self.actions = actions

    def step_wait(self):
        reward, no = self.rng.normal(size=self.num_envs) + self.actions / 8, np.zeros(self.num_envs, dtype=bool)
        return self._frames(), reward, no, no, {}

    def close(self):
        pass


KEYS = ("iteration", "global_step", "lr", "ent_coef", "pg_loss", "v_loss", "entropy", "entropy_bomb", "entropy_move_shot", "approx_kl", "clipfrac", "grad_norm", "grad_policy", "grad_critic", "value_off", "truth", "reward_max")
FALL = 5
"""Iterations until the learning rate has fallen."""


def make(device, seed, log, *, arm=settings.TWO, changes=(), kernels=None, **more):
    from gthrl.overlap import EnvGroups

    entry.seed_all(seed)
    hw = picture(device)
    policy = model.make_policy((*hw, 3), (True,) * 8, "toy").to(device)
    per = ENVS * STEPS * arm.every
    rates = lambda f: (course.value(f, (settings.RATE, settings.RATE_THEN, FALL * per), changes, "lr"), course.value(f, (settings.ENTROPY, settings.ENTROPY, per), changes, "entropy"))  # noqa: E731
    cfg = dataclasses.replace(settings.ppo_config(settings.FULL, arm), num_steps=STEPS, num_minibatches=2)
    how = {"at_once": PART, "norms_every": 2, "bomb": BOMB, **more}
    return learner.Learner(
        EnvGroups([_Game(hw, arm), _Game(hw, arm)]), policy, cfg, every=arm.every, rates=rates, device=device, game_of_env=[0] * ENVS, total_steps=settings.CEILING, seed=seed, log=log, conv_tf32=False,
        encoder_kernels=kernels or settings.kernels(device.type), **how,
    )


def run(name, quick=False):
    """``quick``: one load per arm instead of two. Returns what was found; raises when a check fails."""
    device = devices.resolve(name)
    found = [in_parts(device), goes_on(device, quick), watched(device)]
    if device.type == "cuda":
        found.append(same_kernels(device))
    return "on %s: %s" % (device.type, "; ".join(found))


def whole(tr):
    return model.digest(tr.policy.state_dict())


def farthest(a, b):
    return max(float((p - q).detach().abs().max()) for p, q in zip(a.policy.parameters(), b.policy.parameters()))


def rollout(tr):
    """One iteration of play as the update reads it, nothing learned from it."""
    got = {}
    tr._update = lambda adv, ret: got.update(b=tr._batch(adv.clone(), ret.clone())) or {}
    try:
        tr.train(until_step=tr.batch_size)
    finally:
        del tr._update
    return got["b"]


def gradient(tr, b, mb):
    """Under the trainer's own TF32 setting, which it applies in `train` only: outside it torch allows TF32, and PyTorch's kernels then round to about 3 digits."""
    tr.policy.train()
    tr.optimizer.zero_grad()
    with devices.conv_tf32(tr.conv_tf32):
        parts = tr._gradient(b, mb)
    return torch.cat([p.grad.reshape(-1).double() for p in tr.policy.parameters()]), {k: float(v) for k, v in parts.items()}


def off(a, b):
    """The length of the difference as a share of ``b``'s."""
    return float((a - b).norm() / b.norm())


def in_parts(device):
    """A minibatch in two parts and in one piece: the same gradient and the same numbers in the log. Halves whose advantages were each normalised by themselves would be another step."""
    tr = make(device, 3, lambda row: None, measure=False)
    b = rollout(tr)
    mb = torch.randperm(tr.batch_size, device=device)[: 2 * PART]
    halves, said = gradient(tr, b, mb)
    tr.at_once = 2 * PART
    one, says = gradient(tr, b, mb)
    each = sum(gradient(tr, b, part)[0] for part in mb.split(PART)) / 2
    far = off(halves, one)
    assert far < 1e-4 < off(each, one) / 10, "two halves give another gradient: off by %g (each normalised by itself: %g)" % (far, off(each, one))
    assert said.keys() == says.keys() and all(abs(said[k] - says[k]) < 1e-4 * max(1, abs(says[k])) for k in says), (said, says)
    return "a minibatch in two halves has the gradient of one piece within %.1g of its length" % far


def same_kernels(device):
    """The fused kernels against PyTorch's own at 12 channels, on one batch. Both are within 3e-6 of float64 in every layer once float64 takes their ReLU and pooling decisions; what is left here are single
    near-ties that fall the other way (about 4e-4 at most on nine batches of an RTX 3080)."""
    ours, theirs = (make(device, 5, lambda row: None, kernels=k, measure=False) for k in ("fused", "torch"))
    b = rollout(ours)
    mb = torch.arange(2 * PART, device=device)
    far = off(gradient(ours, b, mb)[0], gradient(theirs, b, mb)[0])
    assert far < 1e-3, "the fused kernels' gradient is off by %g" % far
    return "the fused kernels' gradient at 12 channels is PyTorch's within %.1g of its length" % far


def goes_on(device, quick):
    """A run is saved, loaded in a new learner and goes on, against the same run going on where it is, in both arms: while the learning rate falls, after it, and with a change of course that
    only the loaded one is told of, which must differ from its first frame on and not before.

    On the CPU to the bit. The card's kernels may round otherwise from one learner to the next, so there within 1e-4."""
    found = []
    with tempfile.TemporaryDirectory() as tmp:
        for arm in (settings.FOUR, settings.TWO, settings.ARMS["free2"]):
            batch, per = ENVS * STEPS, ENVS * STEPS * arm.every
            for at in ((1,) if arm is settings.FOUR else (FALL + 1,)) if quick else (1, FALL + 1):
                path, stays, loaded = os.path.join(tmp, "%s-%d.pt" % (arm.name, at)), [], []
                a = make(device, 7, stays.append, arm=arm)
                a.train(until_step=at * batch)
                a.save(path)
                was = whole(a)
                a.train(until_step=(at + 3) * batch)
                b = make(device, 7, loaded.append, arm=arm)
                b.load(path)
                assert whole(b) == was, "a loaded learner has other weights"
                b.train(until_step=(at + 3) * batch)
                x, y = ([[r.get(k) for k in KEYS] for r in rows] for rows in (stays[at:], loaded))
                assert len(x) == len(y) == 3 and whole(b) != was
                same, far = x == y and whole(a) == whole(b), farthest(a, b)
                assert same or device.type != "cpu", "the loaded run isn't the one that went on (from iteration %d): %s, %s" % (at, x, y)
                assert far <= 1e-4 and all(p[:4] == q[:4] for p, q in zip(x, y)), "after a load the weights differ by %g" % far
                for r in stays + loaded:
                    want = 2.5e-4 - 1.5e-4 * min(1, (r["iteration"] - 1) / FALL)
                    assert abs(r["lr"] - want) < 1e-12 and r["ent_coef"] == 0.01, (r["iteration"], r["lr"], r["ent_coef"])
                found.append("bit for bit" if same else "within %.2g" % far)
            told = []
            c = make(device, 7, told.append, arm=arm, changes=[{"from": (at + 1) * per, "over": per, "lr": None, "entropy": 0.0025}])
            c.load(path)
            c.train(until_step=(at + 3) * batch)
            assert [r["ent_coef"] for r in told] == [0.01, 0.01, 0.0025] and [r["lr"] for r in told] == [r["lr"] for r in loaded], told
    return "a loaded run goes on as the one that stayed: %s; a change of course begins at its frame" % ", ".join(found)


def watched(device):
    """What is only measured changes nothing, and adds up."""
    batch, rows, ends = ENVS * STEPS, [], []
    for more in ({}, {"norms_every": 0, "bomb": None}):
        rows.append([])
        tr = make(device, 9, rows[-1].append, **more)
        tr.train(until_step=6 * batch)
        ends.append(tr)
    far = farthest(*ends)
    assert far <= (0 if device.type == "cpu" else 1e-4), "measuring changed the weights by %g" % far
    assert all(abs(r["entropy_bomb"] + r["entropy_move_shot"] - r["entropy"]) < 1e-5 for r in rows[0]), "the parts of the entropy don't add up"
    norms = [r for r in rows[0] if "grad_both" in r]
    assert [r["iteration"] for r in norms] == [2, 4, 6] and all(abs(r["grad_policy"] - r["grad_critic"]) <= r["grad_both"] * (1 + 1e-5) <= (r["grad_policy"] + r["grad_critic"]) * (1 + 1e-4) for r in norms), norms
    return "measuring the entropy's and the gradient's parts left the weights %s" % ("as they were, bit for bit" if far == 0 else "within %.2g" % far)
