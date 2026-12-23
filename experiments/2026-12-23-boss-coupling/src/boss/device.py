"""Checks of the learner on the device that trains (`main.py --device-check cuda`), which the shake-down runs before
anything else: the critic-first steps, saving and loading, and that a loaded run goes on as the saved one does."""

from __future__ import annotations

import os
import tempfile

import numpy as np
from gthrl import device as devices
from gthrl.ppo import LinearDecay, Teacher
from gthrun import entry

from . import learner, model, settings

OBS, BOMB = (160, 112, 1), tuple(a & 2 > 0 for a in range(8))
ENVS, STEPS = 4, 16


class _Space:
    def __init__(self, shape=None, dtype=None, n=None):
        self.shape, self.dtype, self.n = shape, dtype, n


class _Game:
    """Frames, rewards and ends from a seed, whatever is played: no emulator is needed to compare two learners."""

    num_envs = ENVS // 2
    single_observation_space, single_action_space = _Space(OBS, np.uint8), _Space(n=8)

    def __init__(self, flip=False):
        self.flip = flip

    def reset(self, *, seed):
        self.rng = np.random.default_rng(seed)
        return self._frames(), {}

    def _frames(self):
        return self.rng.integers(0, 255, (self.num_envs, *OBS), dtype=np.uint8)

    def step_async(self, actions):
        self.actions = actions

    def step_wait(self):
        reward, no = self.rng.normal(size=self.num_envs) + self.actions / 8, np.zeros(self.num_envs, dtype=bool)
        return self._frames(), reward, no, no, {"pull": self.rng.integers(0, 2, self.num_envs) ^ self.flip}

    def close(self):
        pass


def make(device, seed, log, *, pull=settings.PULL, flip=False, bomb=None, learner=learner):
    """``flip``: the pull applies to just the steps that it doesn't apply to without it. ``bomb``: `learner.Learner`'s. ``learner``: another module's (check_as_before)."""
    from gthrl.overlap import EnvGroups

    entry.seed_all(seed)
    policy, teacher = (model.make_policy(OBS, (True,) * 8, "toy").to(device) for _ in range(2))
    teacher.load_state_dict(policy.state_dict())
    batch = ENVS * STEPS
    import dataclasses

    cfg = dataclasses.replace(settings.ppo_config(settings.FULL), num_steps=STEPS, num_minibatches=2)
    return learner.Learner(
        EnvGroups([_Game(flip), _Game(flip)]), policy, cfg, critic_steps=2 * batch, device=device, game_of_env=[0] * ENVS, teachers=[Teacher(teacher, LinearDecay(pull, 2 * batch, 5 * batch), 1.0, {0: 0})],
        total_steps=8 * batch, seed=seed, log=log, conv_tf32=False, encoder_kernels=settings.kernels(device.type), **({} if bomb is None else {"bomb": bomb}),
    )


def run(name):
    """Without the bomb's change and with it. Returns what was found; raises when a check fails."""
    return "; ".join("%s: %s" % (what, one(devices.resolve(name), bomb)) for what, bomb in (("as before", None), ("the bomb left alone", BOMB)))


def one(device, bomb):
    batch, rows = ENVS * STEPS, []
    one = make(device, 1, rows.append, bomb=bomb)
    policy = lambda t: model.digest(learner.policy_state(t.policy.state_dict()))  # noqa: E731
    whole = lambda t: model.digest(t.policy.state_dict())  # noqa: E731
    start, start_whole = policy(one), whole(one)
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "c.pt")
        one.train(until_step=2 * batch)
        assert policy(one) == start and whole(one) != start_whole, "the critic-first steps moved the policy, or not the critic"
        one.train(until_step=3 * batch)
        assert policy(one) != start, "the policy doesn't train after the critic-first steps"
        one.save(path)
        before, saved = len(rows), whole(one)
        one.train(until_step=5 * batch)
        middle = len(rows)
        two = make(device, 2, rows.append, bomb=bomb)
        two.seed = one.seed
        two.load(path)  # with the random state it was saved with
        assert whole(two) == saved, "a loaded learner has other weights"
        two.train(until_step=5 * batch)
        a, b = rows[before:middle], rows[middle:]
        assert [r["iteration"] for r in a] == [r["iteration"] for r in b] == [4, 5]
        gap = max(abs(x[k] - y[k]) for x, y in zip(a, b) for k in ("v_loss", "pg_loss", "entropy", "distill_kl_0", *(("bomb_entropy", "bomb_kl") if bomb else ())))
        far = max(float((p - q).detach().abs().max()) for p, q in zip(one.policy.parameters(), two.policy.parameters()))
        assert gap <= 1e-4 and far <= 1e-4, "after a load the losses differ by %g and the weights by %g" % (gap, far)
        assert all(0 < r["pull_share"] < 1 and r["distill_kl_0"] >= 0 for r in a), "the pull reached all steps, or none"
        assert all(r["lr"] == settings.LEARNING_RATE * (1 - (r["iteration"] - 1) / 8) for r in rows), [r["lr"] for r in rows]
    return "on %s: 2 critic-first iterations left the policy as it was, bit for bit; a saved and loaded learner went on within %.2g (losses) and %.2g (weights)" % (device.type, gap, far)
