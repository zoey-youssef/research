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
from gthrl import acting as actings
from gthrl import device as devices
from gthrl.ppo import FrameStack, Trainer, gae
from gthrl.readouts import VecReadouts
from gthrl.workclock import ROWS, WorkClock


class EnvGroups:
    """``groups`` vector envs, consecutive slices of ``num_envs`` environments, with the
    attributes `Trainer.__init__` reads. Environment i of the whole is environment i - start
    of its group. ``clock``: the `WorkClock` around their environments, closed with them, or None."""

    def __init__(self, groups, clock=None):
        if not groups:
            raise ValueError("EnvGroups needs at least one group")
        self.groups, self.clock = list(groups), clock
        self.stepped = [0] * len(self.groups)
        """Steps each group has been sent since it was made, which is how ``clock`` counts them."""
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
        try:
            for g in self.groups:
                g.close()
        finally:
            if self.clock is not None:
                self.clock.close()


def make_groups(factory, num_envs, n_groups, spin_wait):
    """``n_groups`` `ProcessVecEnv`s of ``num_envs / n_groups`` environments each
    (same-step autoreset, no copy), as `Trainer` needs them, each step timed (`gthrl.workclock`)."""
    if n_groups < 1 or num_envs % n_groups:
        raise ValueError("%d environments don't split into %d equal groups" % (num_envs, n_groups))
    per, made, clock = num_envs // n_groups, [], WorkClock(num_envs)
    try:
        for k in range(n_groups):
            made.append(ProcessVecEnv([clock.around(factory, i) for i in range(k * per, (k + 1) * per)], autoreset_mode="SameStep", copy=False, spin_wait=spin_wait))
        return EnvGroups(made, clock)
    except BaseException:
        for g in made:
            g.close()
        clock.close()
        raise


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


def _put(buf, row, sl, x):
    """``buf[row, sl] = x``; ``row`` an int, or a long tensor [1] on the device (in a recording)."""
    if isinstance(row, int):
        buf[row, sl] = x
    else:
        buf[:, sl].index_copy_(0, row, x.unsqueeze(0))


class OverlapTrainer(Trainer):
    """`gthrl.ppo.Trainer` with the overlapped rollout (module docstring). ``envs`` is an
    `EnvGroups`; everything else, the update, checkpoints and logging included, is
    `Trainer`'s. ``wait_s`` adds up the time the rollout spent blocked on environments (the
    trainer profile reads it).

    On CUDA a group's two halves of a step, what follows the environments' answer (`_finished_on_device`) and
    what leads to its next action (`_act_on_device`), are each recorded as a CUDA graph and replayed, the
    rollout's buffers, the frame stack and the states read and written in place (README.md, "Acting"). The row
    of the buffers they write is a counter on the GPU, ``g_row``, which the first moves on. The rollout's
    bootstrap value and GAE are a third recording (`_returns_on_device`)."""

    def __init__(self, envs, policy, config, **kw):
        if not isinstance(envs, EnvGroups):
            raise TypeError("OverlapTrainer steps an EnvGroups, not %s" % type(envs).__name__)
        super().__init__(envs, policy, config, **kw)
        if config.life_loss_ends_episode:
            raise ValueError("OverlapTrainer doesn't support life_loss_ends_episode")
        self.wait_s = 0.0
        self.uploads = [devices.Upload(self.device) for _ in envs.groups]
        self.launches = self.cfg.num_steps * len(envs.groups)
        """How often a rollout acts, and stores."""
        self.recordings, self.where, self.pool = {}, None, None

    def _forget_recordings(self):
        super()._forget_recordings()
        self.recordings, self.where = {}, None

    def _reset_envs(self):
        """As `Trainer._reset_envs`, per group: environment i still gets ``env_seed + i``."""
        env_seed = self.seed * 1_000_003 + self.iteration * self.n
        self.g_obs, self.g_done, self.g_stack, self.g_row, parts = [], [], [], [], []
        for g, sl in zip(self.envs.groups, self.envs.slices):
            obs, _ = g.reset(seed=env_seed + sl.start)
            stack = FrameStack(g.num_envs, self.cfg.frame_stack, self.obs_hwc, self.device)
            self.g_stack.append(stack)
            self.g_obs.append(stack.push(self._to_device(obs), torch.ones(g.num_envs, dtype=torch.bool, device=self.device)))
            self.g_done.append(torch.zeros(g.num_envs, device=self.device))
            self.g_row.append(torch.zeros(1, dtype=torch.long, device=self.device))
            parts.append(VecReadouts(self.game_np[sl]))
        self.lives = None
        self.state = self.policy.initial_state(self.n, self.device)
        self.teacher_state = [t.policy.initial_state(self.n, self.device) for t in self.teachers]
        self.readouts = _GroupReadouts(parts)
        self.pending = [False] * len(self.envs.groups)
        self.where = None  # new stacks, flags and rows: recorded again, whatever addresses the allocator hands back
        return env_seed

    def _upload(self, g, *arrays):
        """Where group g's ``arrays`` will be on the device after `_send`."""
        return self.uploads[g].fill(*arrays)

    def _send(self, g):
        self.uploads[g].send()

    # A group's step on the device: the same work, recorded or not.

    def _teachers_on(self):
        return tuple(k for k in range(len(self.teachers)) if self.teacher_weight[k] != 0)

    def _act_on_device(self, g, row, teachers):
        """Group g's observation and its start flags go into the buffers at ``row``, its action is sampled, the
        teachers' logits and every state written. Returns the action."""
        sl = self.envs.slices[g]
        obs, done = self.g_obs[g], self.g_done[g]
        _put(self.obs, row, sl, obs)
        _put(self.dones, row, sl, done)
        state = None if self.state is None else (self.state[0][:, sl], self.state[1][:, sl])
        action, logprob, value, state = self.acting.draw(obs, state, done, self.game[sl])
        if state is not None:
            self.state[0][:, sl] = state[0]
            self.state[1][:, sl] = state[1]
        for k in teachers:
            ts = self.teacher_state[k]
            out = self.teaching[k].forward(obs, done, self.teacher_game[k][sl], *(() if ts is None else (ts[0][:, sl], ts[1][:, sl])))
            if ts is not None:
                ts[0][:, sl], ts[1][:, sl] = out[4:]
            _put(self.teacher_logits[k], row, sl, out[0] / self.teachers[k].temperature)
        _put(self.values, row, sl, value)
        _put(self.actions, row, sl, action)
        _put(self.logprobs, row, sl, logprob)
        return action

    def _warm_act(self, g, teachers):
        """`_act_on_device`'s passes, with no effects: before it is recorded."""
        sl = self.envs.slices[g]
        state = () if self.state is None else (self.state[0][:, sl], self.state[1][:, sl])
        self.acting.forward(self.g_obs[g], self.g_done[g], self.game[sl], *state)
        for k in teachers:
            ts = self.teacher_state[k]
            self.teaching[k].forward(self.g_obs[g], self.g_done[g], self.teacher_game[k][sl], *(() if ts is None else (ts[0][:, sl], ts[1][:, sl])))

    def _finished_on_device(self, g, row, uploaded):
        """Group g's step from ``row``, as uploaded: its rewards into the buffers, its start flags and frame
        stack for the next."""
        sl = self.envs.slices[g]
        obs, reward, done, ended = uploaded
        _put(self.rewards, row, sl, reward)
        self.g_done[g].copy_(done)
        self.g_stack[g].push(obs.permute(0, 3, 1, 2), ended)
        if not isinstance(row, int):
            row.add_(1).remainder_(self.cfg.num_steps)

    def _recorded(self):
        return self.acting.record and all(t.record for t in self.teaching)

    def _where(self):
        """Where everything a recording reads or writes is, but the uploads' memory (in the finishing half's keys)."""
        tensors = [self.obs, self.dones, self.values, self.actions, self.logprobs, self.rewards, self.game, *self.teacher_logits, *self.teacher_game, *self.g_done, *self.g_row]
        for state in (self.state, *self.teacher_state):
            tensors += list(state or ())
        tensors += [s.buf for s in self.g_stack]
        return [x.data_ptr() for x in tensors] + [p for a in (self.acting, *self.teaching) for p in a.weights()]

    def _recording(self, key, fn, warm):
        """The recording ``key`` of ``fn``, made the first time."""
        if key not in self.recordings:
            with self.times.span("record"), self.times.gpu("record"):
                self.recordings[key] = actings.record(fn, warm, self.pool)
        return self.recordings[key]

    def _replay(self, recording):
        graph, out = recording
        graph.replay()
        return out

    def _act(self, g, step):
        """Group g's observation goes into the buffers at ``step``, its action is sampled and
        its step started."""
        teachers, span = self._teachers_on(), self.times.span
        # A GPU phase begins right before its launch: whatever the CPU does inside it counts while the GPU is idle.
        with span("act"):
            if self.recording:
                if self.g_at[g] != step:
                    raise RuntimeError("group %d's row on the GPU is %d, not step %d" % (g, self.g_at[g], step))
                recording = self._recording(("act", g, teachers), lambda: self._act_on_device(g, self.g_row[g], teachers), lambda: self._warm_act(g, teachers))
                with self.times.gpu("act", self.launches):  # the teachers' passes too: a recording is one launch
                    action = self._replay(recording)
            else:
                with self.times.gpu("act", self.launches):
                    action = self._act_on_device(g, step, teachers)
        with span("act_wait"):
            action = action.cpu().numpy()
        sl = self.envs.slices[g]
        self.taken[step, sl], self.game_steps[step, sl] = action, self.readouts.parts[g].length
        with span("send"):
            self.envs.groups[g].step_async(action)
        self.envs.stepped[g] += 1
        self.pending[g] = True

    def _finish(self, g, step):
        """Waits for group g's step started at ``step`` and records its results; returns the
        games that ended on it, with whole-env indices."""
        t0 = time.perf_counter()
        with self.times.span("games"):
            results = self.envs.groups[g].step_wait()
        self.wait_s += time.perf_counter() - t0
        self.pending[g] = False
        with self.times.span("store"):
            return self._store(g, step, *results)

    def _store(self, g, step, obs, reward, terminated, truncated, infos):
        sl = self.envs.slices[g]
        ended = np.logical_or(terminated, truncated)
        finished = [{"env": sl.start + int(i), "game": int(self.game_np[sl.start + i]), **r} for i, r in self.readouts.parts[g].step(reward, terminated, truncated, infos)]
        if self.cfg.reward_clip == "sign":
            reward = np.sign(reward)
        uploaded = self._upload(g, obs, reward.astype(np.float32), ended.astype(np.float32), ended)
        if self.recording:
            recording = self._recording(("finish", g, *((x.data_ptr(), x.shape) for x in uploaded)), lambda: self._finished_on_device(g, self.g_row[g], uploaded), lambda: None)
            with self.times.gpu("store", self.launches):
                self._send(g)
                self._replay(recording)
            self.g_at[g] = (step + 1) % self.cfg.num_steps
        else:
            with self.times.gpu("store", self.launches):
                self._send(g)
                self._finished_on_device(g, step, uploaded)
        return finished

    @torch.no_grad()
    def _rollout(self):
        cfg, finished, groups, began = self.cfg, [], range(len(self.envs.groups)), time.perf_counter()
        self.recording = self._recorded()
        if self.recording:
            where = self._where()
            if where != self.where:  # anything moved: everything is recorded again
                self.recordings, self.where, self.pool = {}, where, torch.cuda.graph_pool_handle()
                for row in self.g_row:
                    row.zero_()
                self.g_at = [0] * len(self.g_row)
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
        self._read_workers(began)
        with self.times.span("returns"):
            if not self.recording:
                with self.times.gpu("returns"):
                    return (*self._returns_on_device(), finished)
            recording = self._recording(("returns",), self._returns_on_device, self._warm_returns)
            with self.times.gpu("returns"):
                adv, ret = self._replay(recording)
                return adv.clone(), ret.clone(), finished  # the next replay overwrites them

    def _read_workers(self, began):
        ended, clock, steps = time.perf_counter(), self.envs.clock, self.cfg.num_steps
        if self.measure and clock is not None and steps <= ROWS:
            with self.times.span("timing"):
                self.times.set_workers([clock.read(sl, n - steps, n) for sl, n in zip(self.envs.slices, self.envs.stepped)], began, ended)

    def _returns_on_device(self):
        """The bootstrap value of the observation after the rollout, and GAE's (advantages, returns): GAE alone is
        about 800 small kernels."""
        next_obs, next_done = torch.cat(self.g_obs), torch.cat(self.g_done)
        _, next_value, _ = self.policy(next_obs, self.state, next_done, self.game)
        return gae(self.rewards, self.values, self.dones, next_value, next_done, self.cfg.gamma, self.cfg.gae_lambda)

    def _warm_returns(self):
        self.policy(torch.cat(self.g_obs), self.state, torch.cat(self.g_done), self.game)
