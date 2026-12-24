"""Checks of the learner on the device that trains (`main.py --device-check cuda`), which the shake-down runs before
anything else: the critic-first steps, saving and loading, and that a loaded run goes on as the saved one does."""

from __future__ import annotations

import dataclasses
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


CRITIC, RUN = 2, 6
"""Iterations of the critic alone, and of the policy's training after them."""
KEYS = ("iteration", "global_step", "lr", "ent_coef", "distill_weight_0", "pg_loss", "v_loss", "entropy", "entropy_bomb", "entropy_move_shot", "approx_kl", "clipfrac", "grad_norm", "grad_policy", "grad_critic", "value_off", "truth", "reward_max")


def make(device, seed, log, *, pull=settings.PULL, flip=False, learner=learner, cfg=None, plain=False, **more):
    """``flip``: the pull applies to just the steps that it doesn't apply to without it. ``cfg``: the configuration, `settings.ppo_config`'s without one. ``plain``: without
    this experiment's schedules, as boss-longer's ``learner`` (check_as_before gives it). ``more``: `learner.Learner`'s."""
    from gthrl.overlap import EnvGroups

    entry.seed_all(seed)
    policy, teacher = (model.make_policy(OBS, (True,) * 8, "toy").to(device) for _ in range(2))
    teacher.load_state_dict(policy.state_dict())
    batch = ENVS * STEPS
    cfg = dataclasses.replace(cfg or settings.ppo_config(settings.FULL), num_steps=STEPS, num_minibatches=2)
    ours = {} if plain else {"rate": settings.RATE, "entropy": settings.ENTROPY, "length": RUN * batch, "warm": settings.WARM, "norms_every": 2, "bomb": BOMB, "late": [True, False] * (ENVS // 2)}
    return learner.Learner(
        EnvGroups([_Game(flip), _Game(flip)]), policy, cfg, critic_steps=CRITIC * batch, device=device, game_of_env=[0] * ENVS, teachers=[Teacher(teacher, LinearDecay(pull, CRITIC * batch, 5 * batch), 1.0, {0: 0})],
        total_steps=(CRITIC + RUN) * batch * (1 if plain else settings.CEILING), seed=seed, log=log, conv_tf32=False, encoder_kernels=settings.kernels(device.type), **{**ours, **more},
    )


def run(name):
    """Returns what was found; raises when a check fails."""
    device = devices.resolve(name)
    return "; ".join([critic_first(device), goes_on(device), watched(device)])


def whole(tr):
    return model.digest(tr.policy.state_dict())


def policy_of(tr):
    return model.digest(learner.policy_state(tr.policy.state_dict()))


def farthest(a, b):
    return max(float((p - q).detach().abs().max()) for p, q in zip(a.policy.parameters(), b.policy.parameters()))


def scheduled(row):
    """(the learning rate, the entropy bonus) an iteration must have had, from the plan's own words and not from `settings.Schedule`'s caller."""
    began = row["iteration"] - 1 - CRITIC
    return (settings.WARM[0], settings.ENTROPY.start) if began < 0 else (settings.RATE.at(began, RUN), settings.ENTROPY.at(began, RUN))


def critic_first(device):
    batch, rows = ENVS * STEPS, []
    tr = make(device, 1, rows.append)
    start, start_whole = policy_of(tr), whole(tr)
    tr.train(until_step=CRITIC * batch)
    assert policy_of(tr) == start and whole(tr) != start_whole, "the critic-first steps moved the policy, or not the critic"
    tr.train(until_step=(CRITIC + 1) * batch)
    assert policy_of(tr) != start, "the policy doesn't train after the critic-first steps"
    assert 0 < rows[-1]["pull_share"] < 1 and rows[-1]["distill_kl_0"] >= 0, "the pull reached all steps, or none"
    return "on %s: %d critic-first iterations left the policy as it was, bit for bit" % (device.type, CRITIC)


def goes_on(device):
    """A run is saved, loaded in a new learner and goes on, against the same run going on where it is: from inside the critic's own steps, from the last of them, from the
    policy's, and from the run's end into the time after it.

    On the CPU to the bit. The card's kernels may round otherwise from one learner to the next, so there within 1e-4."""
    batch, found = ENVS * STEPS, []
    with tempfile.TemporaryDirectory() as tmp:
        for at in (1, CRITIC, CRITIC + 2, CRITIC + RUN):
            path, stays, loaded = os.path.join(tmp, "%d.pt" % at), [], []
            a = make(device, 7, stays.append)
            a.train(until_step=at * batch)
            a.save(path)
            was = whole(a)
            a.train(until_step=(at + 3) * batch)
            b = make(device, 7, loaded.append)
            b.load(path)
            assert whole(b) == was, "a loaded learner has other weights"
            b.train(until_step=(at + 3) * batch)
            x, y = ([[r.get(k) for k in KEYS] for r in rows] for rows in (stays[at:], loaded))
            assert len(x) == len(y) == 3 and whole(b) != was
            same, far = x == y and whole(a) == whole(b), farthest(a, b)
            assert same or device.type != "cpu", "the loaded run isn't the one that went on (from iteration %d): %s, %s" % (at, x, y)
            assert far <= 1e-4 and all(p[:5] == q[:5] for p, q in zip(x, y)), "after a load the weights differ by %g" % far
            assert all((r["lr"], r["ent_coef"]) == scheduled(r) for r in stays + loaded), [(r["iteration"], r["lr"], r["ent_coef"], scheduled(r)) for r in stays + loaded]
            found.append("bit for bit" if same else "within %.2g" % far)
        assert (stays[-1]["lr"], stays[-1]["ent_coef"]) == (settings.RATE.end, settings.ENTROPY.end), "past its end the run doesn't stay at the last rates"
    return "a run loaded at iterations 1, %d, %d and %d goes on as the one that stayed: %s" % (CRITIC, CRITIC + 2, CRITIC + RUN, ", ".join(found))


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
    assert [r["iteration"] for r in norms] == [4, 6] and all(abs(r["grad_policy"] - r["grad_critic"]) <= r["grad_both"] * (1 + 1e-5) <= (r["grad_policy"] + r["grad_critic"]) * (1 + 1e-4) for r in norms), norms
    return "measuring the entropy's and the gradient's parts left the weights %s" % ("as they were, bit for bit" if far == 0 else "within %.2g" % far)
