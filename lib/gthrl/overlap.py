"""The overlapped rollout: the environments split into groups, each its own `ProcessVecEnv`,
and while the policy acts for one group the others step. `gthrl.ppo.Trainer` steps all
environments in lockstep, so the GPU forward and the main process's work (about 5.5 ms per
vector step at 16 environments on TheaterPC) wait for the slowest environment and the
environments wait for them. Moved here from experiments/2026-12-09-first-loop, with teachers
added.

What stays the same as the lockstep `Trainer` (tests/test_overlap.py):
- every environment's trajectory: environment i is seeded ``env_seed + i`` as in the lockstep
  reset, acts on its own frame stack and (LSTM) core state, and its action at step t is sampled
  from the same, fixed policy given its observation at t, so it stays on-policy;
- the rollout buffers: ``obs``, ``actions``, ``logprobs``, ``rewards``, ``dones``, ``values``
  are [num_steps, num_envs] in the same layout (group g fills its environment columns), the
  bootstrap value is computed over all environments at once, and the update (`Trainer._update`,
  unchanged) uses every transition once per epoch;
- the finished games come out in the same order (step, then environment).

What differs: the policy's forward runs once per group per step, so torch's sampling RNG is
consumed in a different order (one ``multinomial`` per group instead of one for all), and a
batch of num_envs / groups observations may round differently from a batch of num_envs in the
last float bits on the GPU. The sampled actions are therefore not bit-identical to a lockstep
run with the same seed; their distribution is the same. Teachers see each group's observations
with their own core state, as in `Trainer`. Life-loss episode ends are not supported here.
"""

from __future__ import annotations

import time

import numpy as np
import torch
from gtharness.vecenv import ProcessVecEnv
from gthrl import device as devices
from gthrl.ppo import FrameStack, Trainer, gae
from gthrl.readouts import VecReadouts


class EnvGroups:
    """``groups`` vector envs, consecutive slices of ``num_envs`` environments, with the
    attributes `Trainer.__init__` reads. Environment i of the whole is environment i - start
    of its group."""

    def __init__(self, groups):
        if not groups:
            raise ValueError("EnvGroups needs at least one group")
        self.groups = list(groups)
        self.slices, start = [], 0
        for g in self.groups:
            self.slices.append(slice(start, start + g.num_envs))
            start += g.num_envs
        self.num_envs = start
        first = self.groups[0]
        self.single_observation_space = first.single_observation_space
        self.single_action_space = first.single_action_space
        for g in self.groups[1:]:
            if g.single_observation_space != first.single_observation_space or g.single_action_space != first.single_action_space:
                raise ValueError("the groups' spaces differ: %s / %s against %s / %s" % (g.single_observation_space, g.single_action_space, first.single_observation_space, first.single_action_space))

    def close(self):
        for g in self.groups:
            g.close()


def make_groups(factory, num_envs, n_groups, spin_wait):
    """``n_groups`` `ProcessVecEnv`s of ``num_envs / n_groups`` environments each
    (same-step autoreset, no copy), as `Trainer` needs them."""
    if n_groups < 1 or num_envs % n_groups:
        raise ValueError("%d environments don't split into %d equal groups" % (num_envs, n_groups))
    per, made = num_envs // n_groups, []
    try:
        for _ in range(n_groups):
            made.append(ProcessVecEnv([factory] * per, autoreset_mode="SameStep", copy=False, spin_wait=spin_wait))
    except BaseException:
        for g in made:
            g.close()
        raise
    return EnvGroups(made)


class _GroupReadouts:
    """The groups' `VecReadouts`, read by `Trainer.train` as one (``take_term_sums``)."""

    def __init__(self, parts):
        self.parts = parts

    def take_term_sums(self):
        out = {}
        for p in self.parts:
            for game, terms in p.take_term_sums().items():
                acc = out.setdefault(game, {})
                for k, v in terms.items():
                    acc[k] = acc.get(k, 0) + v
        return out


class OverlapTrainer(Trainer):
    """`gthrl.ppo.Trainer` with the overlapped rollout (module docstring). ``envs`` is an
    `EnvGroups`; everything else, the update, checkpoints and logging included, is
    `Trainer`'s. ``wait_s`` adds up the time the rollout spent blocked on environments (the
    trainer profile reads it)."""

    def __init__(self, envs, policy, config, **kw):
        if not isinstance(envs, EnvGroups):
            raise TypeError("OverlapTrainer steps an EnvGroups, not %s" % type(envs).__name__)
        super().__init__(envs, policy, config, **kw)
        if config.life_loss_ends_episode:
            raise ValueError("OverlapTrainer doesn't support life_loss_ends_episode")
        self.wait_s = 0.0
        self.uploads = [devices.Upload(self.device) for _ in envs.groups]

    def _reset_envs(self):
        """As `Trainer._reset_envs`, per group: environment i still gets ``env_seed + i``."""
        env_seed = self.seed * 1_000_003 + self.iteration * self.n
        self.g_obs, self.g_done, self.g_stack, parts = [], [], [], []
        for g, sl in zip(self.envs.groups, self.envs.slices):
            obs, _ = g.reset(seed=env_seed + sl.start)
            stack = FrameStack(g.num_envs, self.cfg.frame_stack, self.obs_hwc, self.device)
            self.g_stack.append(stack)
            self.g_obs.append(stack.push(self._to_device(obs), torch.ones(g.num_envs, dtype=torch.bool, device=self.device)))
            self.g_done.append(torch.zeros(g.num_envs, device=self.device))
            parts.append(VecReadouts(self.game_np[sl]))
        self.lives = None
        self.state = self.policy.initial_state(self.n, self.device)
        self.teacher_state = [t.policy.initial_state(self.n, self.device) for t in self.teachers]
        self.readouts = _GroupReadouts(parts)
        self.pending = [False] * len(self.envs.groups)
        return env_seed

    def _upload(self, g, *arrays):
        return self.uploads[g](*arrays)

    def _act(self, g, step):
        """Group g's observation goes into the buffers at ``step``, its action is sampled and
        its step started."""
        sl = self.envs.slices[g]
        self.obs[step, sl] = self.g_obs[g]
        self.dones[step, sl] = self.g_done[g]
        state = None if self.state is None else (self.state[0][:, sl], self.state[1][:, sl])
        action, logprob, value, state = self.acting.sample(self.g_obs[g], state, self.g_done[g], self.game[sl])
        if state is not None:
            self.state[0][:, sl] = state[0]
            self.state[1][:, sl] = state[1]
        for k, t in enumerate(self.teachers):
            if self.teacher_weight[k] == 0:
                continue
            ts = self.teacher_state[k]
            logits, new = self.teaching[k].logits(self.g_obs[g], None if ts is None else (ts[0][:, sl], ts[1][:, sl]), self.g_done[g], self.teacher_game[k][sl])
            if ts is not None:
                ts[0][:, sl], ts[1][:, sl] = new
            self.teacher_logits[k][step, sl] = logits / t.temperature
        self.values[step, sl] = value
        self.actions[step, sl] = action
        self.logprobs[step, sl] = logprob
        self.envs.groups[g].step_async(action.cpu().numpy())
        self.pending[g] = True

    def _finish(self, g, step):
        """Waits for group g's step started at ``step`` and records its results; returns the
        games that ended on it, with whole-env indices."""
        sl = self.envs.slices[g]
        t0 = time.perf_counter()
        obs, reward, terminated, truncated, infos = self.envs.groups[g].step_wait()
        self.wait_s += time.perf_counter() - t0
        self.pending[g] = False
        ended = np.logical_or(terminated, truncated)
        finished = [{"env": sl.start + int(i), "game": int(self.game_np[sl.start + i]), **r} for i, r in self.readouts.parts[g].step(reward, terminated, truncated, infos)]
        if self.cfg.reward_clip == "sign":
            reward = np.sign(reward)
        obs, self.rewards[step, sl], self.g_done[g], ended = self._upload(g, obs, reward.astype(np.float32), ended.astype(np.float32), ended)
        self.g_obs[g] = self.g_stack[g].push(obs.permute(0, 3, 1, 2), ended)
        return finished

    @torch.no_grad()
    def _rollout(self):
        cfg, finished, groups = self.cfg, [], range(len(self.envs.groups))
        if self.policy.recurrent:
            self.initial_state = (self.state[0].clone(), self.state[1].clone())
        for step in range(cfg.num_steps):
            self.global_step += self.n
            for g in groups:
                # Group g's last step has had the other groups' forwards to finish in.
                if self.pending[g]:
                    finished += self._finish(g, step - 1)
                self._act(g, step)
        for g in groups:
            finished += self._finish(g, cfg.num_steps - 1)
        next_obs, next_done = torch.cat(self.g_obs), torch.cat(self.g_done)
        _, next_value, _ = self.policy(next_obs, self.state, next_done, self.game)
        adv, ret = gae(self.rewards, self.values, self.dones, next_value, next_done, cfg.gamma, cfg.gae_lambda)
        return adv, ret, finished
