"""PPO, adapted from CleanRL's ppo_atari.py (and ppo_atari_lstm.py for the recurrent core).

The loop is CleanRL's: a rollout of ``num_steps`` steps in each of the vector env's
environments, GAE, then ``update_epochs`` passes of clipped-surrogate minibatch updates. What
differs, each for a reason in README.md ("What differs from CleanRL"):

- The environments are the harness's (`gtharness.vecenv.ProcessVecEnv`, same-step autoreset),
  and frame stacking, life loss as an episode end and reward clipping happen here, on the
  trainer's side, so the environments report raw rewards and whole games.
- One policy can play several games (`gthrl.policy.ActorCritic` heads); ``game_of_env`` says
  which head each environment uses.
- Distillation: each `Teacher` adds ``weight * KL(teacher || student)`` on the environments
  of the games it knows, from logits recorded during the rollout (the student acts).
- Checkpoints through `gthrun.resume` (atomic writes, RNG states), with the MPS generator too.
- Per-minibatch statistics stay on the device: one synchronisation per iteration, not one
  per minibatch.

Every hyperparameter is a required field of `PPOConfig`; `CLEANRL_ATARI_PPO` holds
CleanRL's values for its Atari runs.
"""

from __future__ import annotations

import dataclasses
import math
import os
import time
import warnings
from dataclasses import dataclass

import numpy as np
import torch
from gthrun import resume
from gthrun.memguard import MemoryCapExceeded
from torch import nn

from . import device as devices
from . import fused
from .acting import Acting
from .details import Details
from .readouts import VecReadouts
from .timing import SCHEMA, Lines, Times, machine
from .unroll import Recorded

REWARD_CLIPS = (None, "sign")


@dataclass(frozen=True)
class PPOConfig:
    num_steps: int
    """Steps per environment in a rollout."""
    num_minibatches: int
    update_epochs: int
    learning_rate: float
    anneal_lr: bool
    """Linearly to 0 over the run's total steps, as CleanRL."""
    gamma: float
    gae_lambda: float
    clip_coef: float
    clip_vloss: bool
    ent_coef: float
    vf_coef: float
    max_grad_norm: float
    norm_adv: bool
    target_kl: float | None
    """Stops an update's epochs once the approximate KL passes it; None: never."""
    adam_eps: float
    frame_stack: int
    """Observations stacked along channels (1: none; CleanRL's LSTM agent uses 1)."""
    life_loss_ends_episode: bool
    """Whether a lost life (the game's ``lives`` RAM variable going down) ends an episode for
    the returns and the recurrent state (CleanRL's EpisodicLifeEnv), without resetting the
    game. Needs ``lives`` in every game's RAM. For the Atari correctness check only: the
    shmup experiments treat a life lost as a penalty, not an end (plan D13)."""
    reward_clip: str | None
    """None, or "sign" (CleanRL's ClipRewardEnv)."""

    def __post_init__(self):
        if self.reward_clip not in REWARD_CLIPS:
            raise ValueError("reward_clip must be one of %s, not %r" % (REWARD_CLIPS, self.reward_clip))
        if self.frame_stack < 1 or self.num_steps < 1 or self.num_minibatches < 1 or self.update_epochs < 1:
            raise ValueError("frame_stack, num_steps, num_minibatches and update_epochs must be >= 1")


CLEANRL_ATARI_PPO = dict(
    num_steps=128,
    num_minibatches=4,
    update_epochs=4,
    learning_rate=2.5e-4,
    anneal_lr=True,
    gamma=0.99,
    gae_lambda=0.95,
    clip_coef=0.1,
    clip_vloss=True,
    ent_coef=0.01,
    vf_coef=0.5,
    max_grad_norm=0.5,
    norm_adv=True,
    target_kl=None,
    adam_eps=1e-5,
    frame_stack=4,
    life_loss_ends_episode=True,
    reward_clip="sign",
)
"""ppo_atari.py's defaults (CleanRL, total 10M steps, 8 environments) as `PPOConfig` fields."""


@dataclass(frozen=True)
class LinearDecay:
    """A teacher's weight that falls in a line from ``start`` at ``start_step`` to exactly 0 from
    ``end_step`` on (agent steps of the whole run, `Trainer.global_step`); ``start`` before
    ``start_step``."""

    start: float
    start_step: int
    end_step: int

    def __post_init__(self):
        if not (self.start >= 0 and 0 <= self.start_step < self.end_step):
            raise ValueError("LinearDecay needs start >= 0 and 0 <= start_step < end_step, not %r" % (self,))

    def at(self, step):
        if step >= self.end_step:
            return 0.0
        return self.start * min(1.0, (self.end_step - step) / (self.end_step - self.start_step))


@dataclass
class Teacher:
    """A frozen policy to distil from. ``weight`` is a number, or a `LinearDecay` read at the
    start of each iteration; while it is 0 the teacher isn't run and adds nothing to the loss.
    ``heads`` maps a student game index (the values of ``game_of_env``) to the teacher's game index, and so its head, for
    that game; environments of other games get no KL term from this teacher. ``temperature`` divides the teacher's logits before its softmax
    (Rusu et al. 2016 sharpen with < 1). The teacher sees the same stacked observations as the
    student."""

    policy: nn.Module
    weight: float | LinearDecay
    temperature: float
    heads: dict

    def weight_at(self, step):
        return self.weight.at(step) if isinstance(self.weight, LinearDecay) else self.weight


def games_of(policy):
    """How many games ``policy`` may be given: `ActorCritic.n_games`, and a head each for a stand-in."""
    return getattr(policy, "n_games", len(policy.head_names))


def gae(rewards, values, dones, next_value, next_done, gamma, lam):
    """CleanRL's GAE: ``dones[t]`` says observation t starts an episode, ``next_done`` the same
    for the observation after the rollout. Returns (advantages, returns), [T, N]."""
    steps = rewards.shape[0]
    advantages = torch.zeros_like(rewards)
    last = torch.zeros_like(next_value)
    for t in reversed(range(steps)):
        if t == steps - 1:
            nonterminal = 1.0 - next_done
            next_values = next_value
        else:
            nonterminal = 1.0 - dones[t + 1]
            next_values = values[t + 1]
        delta = rewards[t] + gamma * next_values * nonterminal - values[t]
        advantages[t] = last = delta + gamma * lam * nonterminal * last
    return advantages, advantages + values


def distill_kl(teacher_logits, student_logits, temperature):
    """Per-sample KL(softmax(teacher / temperature) || softmax(student)), [B]. Actions the
    teacher gives no probability add nothing; actions the student masks but the teacher
    doesn't make it huge (masks must agree)."""
    log_pt = torch.log_softmax(teacher_logits / temperature, dim=-1)
    pt = log_pt.exp()
    log_ps = torch.log_softmax(student_logits, dim=-1)
    return torch.where(pt > 0, pt * (log_pt - log_ps), torch.zeros_like(pt)).sum(-1)


def life_lost(previous, lives, ended):
    """CleanRL's EpisodicLifeEnv: bool [N], a life lost with lives left (``0 < lives <
    previous``) where the game didn't end. After a reset (``ended``) ``lives`` is the new
    game's and isn't compared."""
    return (lives < previous) & (lives > 0) & ~ended


class FrameStack:
    """The last ``k`` observations of each environment along channels, on the device: [N,
    k*C, H, W] uint8. An environment whose episode starts is filled with its first observation
    k times (gym's FrameStack on reset)."""

    def __init__(self, num_envs, k, shape_hwc, device):
        h, w, c = shape_hwc
        self.k = k
        self.buf = torch.zeros(num_envs, k, c, h, w, dtype=torch.uint8, device=device)

    def push(self, obs_nchw, reset):
        """``obs_nchw`` [N, C, H, W] uint8 on the device; ``reset`` bool [N] on the device. In place: the stack
        stays where it is, so a recording can read and write it (`gthrl.overlap`)."""
        if self.k > 1:
            self.buf[:, :-1] = self.buf[:, 1:].clone()
        self.buf[:, -1] = obs_nchw
        if self.k > 1:
            fill = obs_nchw.unsqueeze(1).expand_as(self.buf)
            torch.where(reset.view(-1, 1, 1, 1, 1), fill, self.buf, out=self.buf)
        return self.view()

    def view(self):
        n, k, c, h, w = self.buf.shape
        return self.buf.reshape(n, k * c, h, w)


class Trainer:
    """PPO on a vector env.

    Args:
        envs: a `ProcessVecEnv` made with ``autoreset_mode="SameStep"`` (an ended episode's
            step returns the next one's first observation) and uint8 ``[H, W, C]``
            observations. ``copy=False`` is fine: observations are copied to the device at
            once.
        policy: a `gthrl.policy.ActorCritic`, already on ``device``, whose encoder takes
            ``frame_stack * C`` channels.
        config: `PPOConfig`.
        device: the torch.device the policy is on (`gthrl.device.resolve`).
        game_of_env: each environment's game index in ``policy``: its head (or `ActorCritic`'s ``head_of_game``
            entry), and the game an encoder like `gthrl.squares.Squares` is told.
        teachers: `Teacher`s to distil from (empty: plain PPO).
        total_steps: the run's length in agent steps (all environments), for the learning
            rate's annealing and the iteration count.
        seed: the run's seed: torch's, numpy's and the environments' resets derive from it.
        log: called with one dict per iteration (`Trainer.train`): the update's statistics,
            ``episodes`` (each game that ended in the rollout: its environment, its head
            and its `gthrl.readouts.readout`) and ``reward_terms`` (per head, each reward
            term's unweighted count summed over the rollout: ``{head: {term: count}}``,
            empty without a `GameReward`).
        turns: a `gthrl.turns.Turns` that the runs sharing this GPU update under, one at a time, or
            None. It changes when an update runs, not what it computes; ``log`` then also gets
            ``turn_wait_s``.
        conv_tf32: whether convolutions may use TF32 on CUDA (README.md, "TF32"). The checkpoint and
            each iteration's log keep it, and `load` goes on with the checkpoint's.
        encoder_kernels: what computes the encoder in the update, "torch" or "fused" (README.md,
            "The encoder's kernels", "The attention block's kernels"); kept as ``conv_tf32`` is.
        pass_size: the most decisions that go through the network at once in the update, or None: a minibatch whole.
            A larger minibatch is learned in parts whose gradients add up to its own (`_gradient_in_parts`; README.md,
            "Learning in parts"). A recurrent policy's parts are whole environments. Each iteration's log has it;
            a resumed run may have another.
        about: what the run is (its id, experiment, arm, core build, ...), a dict for the header of ``times.jsonl``
            and ``details.jsonl``, or None.
        measure: whether to measure where the time goes and what the update did (README.md, "Where the time
            goes"). False is for finding out what that costs; it changes nothing that is learned.
    """

    def __init__(self, envs, policy, config, *, device, game_of_env, teachers, total_steps, seed, log, turns=None, conv_tf32=False, encoder_kernels="torch", pass_size=None, about=None, measure=True):
        self.envs = envs
        self.about, self.measure = dict(about or {}), bool(measure)
        self.conv_tf32 = bool(conv_tf32)
        self.turns, self.turn_wait_s = turns, 0.0
        self.policy = policy
        self.cfg = config
        self.device = torch.device(device)
        self.times = Times(self.device, on=self.measure)
        self.n = envs.num_envs
        if len(game_of_env) != self.n:
            raise ValueError("game_of_env has %d entries for %d environments" % (len(game_of_env), self.n))
        n_games = games_of(policy)
        if not all(0 <= g < n_games for g in game_of_env):
            raise ValueError("game_of_env %s names a game or head the policy lacks (%d games)" % (list(game_of_env), n_games))
        if len(envs.single_observation_space.shape) != 3 or envs.single_observation_space.dtype != np.uint8:
            raise ValueError("observations must be uint8 [H, W, C], not %s" % envs.single_observation_space)
        if envs.single_action_space.n != policy.n_actions:
            raise ValueError("the env has %d actions and the policy %d" % (envs.single_action_space.n, policy.n_actions))
        self.game = torch.as_tensor(list(game_of_env), dtype=torch.long, device=self.device)
        self.teachers = list(teachers)
        h, w, c = envs.single_observation_space.shape
        for k, t in enumerate(self.teachers):
            self._check_teacher(k, t, n_games, (config.frame_stack * c, h, w))
        for t in self.teachers:
            t.policy.eval()
            for p in t.policy.parameters():
                p.requires_grad_(False)
        self.acting = Acting(policy, self.device)
        self.teaching = [Acting(t.policy, self.device) for t in self.teachers]
        self.core = Recorded(policy, self.device)
        self._use_kernels(encoder_kernels)
        self.batch_size = self.n * config.num_steps
        if self.batch_size % config.num_minibatches:
            raise ValueError("num_envs * num_steps (%d) must divide into %d minibatches" % (self.batch_size, config.num_minibatches))
        if policy.recurrent and self.n % config.num_minibatches:
            raise ValueError("a recurrent policy's minibatches are whole environments: num_envs (%d) must divide into %d" % (self.n, config.num_minibatches))
        self.minibatch_size = self.batch_size // config.num_minibatches
        least = config.num_steps if policy.recurrent else 1
        if pass_size is not None and pass_size < least:
            raise ValueError("pass_size must be at least %d%s, not %r" % (least, ", one environment's steps" if policy.recurrent else "", pass_size))
        if pass_size is not None and type(self)._epochs is not Trainer._epochs:
            raise ValueError("%s learns its minibatches itself (`_epochs`), so pass_size would be logged and do nothing" % type(self).__name__)
        self.pass_size = pass_size
        self.total_steps = int(total_steps)
        self.num_iterations = self.total_steps // self.batch_size
        if self.num_iterations < 1:
            raise ValueError("total_steps %d is under one rollout (%d steps)" % (total_steps, self.batch_size))
        self.seed = int(seed)
        self.log = log
        self.optimizer = torch.optim.Adam(policy.parameters(), lr=config.learning_rate, eps=config.adam_eps)
        self.iteration = 0
        self.global_step = 0
        self.invocations = []
        self.teacher_weight = [t.weight_at(0) for t in self.teachers]
        self.obs_hwc = (h, w, c)
        t, n, d = config.num_steps, self.n, self.device
        self.taken = np.zeros((t, n), dtype=np.int64)
        """The rollout's actions, on the CPU."""
        self.game_steps = np.zeros((t, n), dtype=np.int64)
        """How many steps into its game each of the rollout's observations is."""
        self.before = [torch.empty_like(p) for p in policy.parameters() if p.requires_grad] if self.measure else None
        self.details, self.write_details = None, None
        self.obs = torch.zeros((t, n, config.frame_stack * c, h, w), dtype=torch.uint8, device=d)
        self.actions = torch.zeros((t, n), dtype=torch.long, device=d)
        self.logprobs = torch.zeros((t, n), device=d)
        self.rewards = torch.zeros((t, n), device=d)
        self.dones = torch.zeros((t, n), device=d)
        self.values = torch.zeros((t, n), device=d)
        self.teacher_logits = [torch.zeros((t, n, policy.n_actions), device=d) for _ in self.teachers]
        self.teacher_valid = [torch.tensor([g in tch.heads for g in game_of_env], device=d) for tch in self.teachers]
        self.teacher_game = [torch.tensor([tch.heads.get(g, 0) for g in game_of_env], dtype=torch.long, device=d) for tch in self.teachers]

    def _check_teacher(self, k, t, n_games, obs_chw):
        """A teacher must share the student's action space and take its observations, and map
        student games to games (heads) it has: errors here, not inside the first rollout."""
        if t.policy.n_actions != self.policy.n_actions:
            raise ValueError("teacher %d has %d actions and the student %d" % (k, t.policy.n_actions, self.policy.n_actions))
        if not (t.weight_at(0) >= 0 and t.temperature > 0):
            raise ValueError("teacher %d: weight must be >= 0 and temperature > 0 (got %r, %r)" % (k, t.weight, t.temperature))
        for game, head in t.heads.items():
            if not 0 <= game < n_games:
                raise ValueError("teacher %d maps game %r, which the student lacks (%d games)" % (k, game, n_games))
            if not 0 <= head < games_of(t.policy):
                raise ValueError("teacher %d maps game %d to head %r, which it lacks (%d games)" % (k, game, head, games_of(t.policy)))
        obs = torch.zeros((1, *obs_chw), dtype=torch.uint8, device=self.device)
        try:
            with torch.no_grad():
                t.policy(obs, t.policy.initial_state(1, self.device), torch.zeros(1, device=self.device), torch.zeros(1, dtype=torch.long, device=self.device))
        except RuntimeError as e:
            raise ValueError("teacher %d can't take the student's observations %s (frame_stack * channels, H, W) on %s (is it on that device?): %s" % (k, list(obs_chw), self.device, e)) from e

    def _forget_recordings(self):
        """Drops the rollout's recordings, which hold the kernels of a setting that changed."""
        for acting in (self.acting, *self.teaching):
            acting.recordings = {}

    def _use_kernels(self, kernels):
        h, w, c = self.envs.single_observation_space.shape
        self.fused = fused.made(kernels, self.policy, (self.cfg.frame_stack * c, h, w), self.device)
        self.encoder_kernels = kernels

    # Environments.

    def _to_device(self, obs):
        """[N, H, W, C] numpy (possibly a view of shared memory) -> [N, C, H, W] on the device,
        copied (on the CPU too, where .to would otherwise alias the buffer the next step
        overwrites)."""
        return torch.from_numpy(obs).to(self.device, copy=True).permute(0, 3, 1, 2)

    def _reset_envs(self):
        """Fresh episodes in every environment, seeded from the run's seed and the iteration
        (a resumed run starts new episodes: emulator states aren't checkpointed)."""
        env_seed = self.seed * 1_000_003 + self.iteration * self.n
        obs, infos = self.envs.reset(seed=env_seed)
        self.stack = FrameStack(self.n, self.cfg.frame_stack, self.obs_hwc, self.device)
        self.next_obs = self.stack.push(self._to_device(obs), torch.ones(self.n, dtype=torch.bool, device=self.device))
        self.next_done = torch.zeros(self.n, device=self.device)
        self.lives = self._lives(infos) if self.cfg.life_loss_ends_episode else None
        self.state = self.policy.initial_state(self.n, self.device)
        self.teacher_state = [t.policy.initial_state(self.n, self.device) for t in self.teachers]
        self.readouts = VecReadouts(self.game_np)
        return env_seed

    def _lives(self, infos):
        ram = infos.get("ram", {})
        if "lives" not in ram or not np.all(ram["_lives"]):
            raise ValueError("life_loss_ends_episode needs every game's lives RAM variable")
        return np.asarray(ram["lives"], dtype=np.int64).copy()

    def _results(self, obs, reward, terminated, truncated, infos):
        ended = np.logical_or(terminated, truncated)
        finished = [{"env": int(i), "game": int(self.game_np[i]), **r} for i, r in self.readouts.step(reward, terminated, truncated, infos)]
        done = ended
        if self.lives is not None:
            lives = self._lives(infos)
            done = ended | life_lost(self.lives, lives, ended)
            self.lives = lives
        if self.cfg.reward_clip == "sign":
            reward = np.sign(reward)
        return obs, reward.astype(np.float32), ended, done, finished

    # The loop.

    def _teach(self, step):
        for k, t in enumerate(self.teachers):
            if self.teacher_weight[k] == 0:
                continue
            logits, state = self.teaching[k].logits(self.next_obs, self.teacher_state[k], self.next_done, self.teacher_game[k])
            self.teacher_state[k] = None if state is None else tuple(x.clone() for x in state)
            self.teacher_logits[k][step] = logits / t.temperature

    @torch.no_grad()
    def _rollout(self):
        cfg, finished = self.cfg, []
        if self.policy.recurrent:
            self.initial_state = (self.state[0].clone(), self.state[1].clone())
        span, gpu = self.times.span, self.times.gpu
        for step in range(cfg.num_steps):
            self.global_step += self.n
            with span("act"):
                with gpu("act", cfg.num_steps):
                    self.obs[step] = self.next_obs
                    self.dones[step] = self.next_done
                    action, logprob, value, state = self.acting.sample(self.next_obs, self.state, self.next_done, self.game)
                    self.state = None if state is None else tuple(x.clone() for x in state)
                    self.values[step] = value
                    self.actions[step] = action
                    self.logprobs[step] = logprob
                if any(self.teacher_weight):
                    with gpu("teach", cfg.num_steps):
                        self._teach(step)
            with span("act_wait"):
                action = action.cpu().numpy()
            self.taken[step], self.game_steps[step] = action, self.readouts.length
            with span("games"):
                results = self.envs.step(action)
            with span("store"):
                obs, reward, _, done, fin = self._results(*results)
                finished += fin
                with gpu("store", cfg.num_steps):
                    self.rewards[step] = torch.from_numpy(reward).to(self.device)
                    self.next_done = torch.from_numpy(done.astype(np.float32)).to(self.device)
                    # The stack restarts where an episode ends for learning, as CleanRL's FrameStack
                    # (outermost) does on EpisodicLifeEnv's done.
                    self.next_obs = self.stack.push(self._to_device(obs), torch.from_numpy(done).to(self.device))
        with span("returns"), gpu("returns"):
            _, next_value, _ = self.policy(self.next_obs, self.state, self.next_done, self.game)
            adv, ret = gae(self.rewards, self.values, self.dones, next_value, self.next_done, cfg.gamma, cfg.gae_lambda)
        return adv, ret, finished

    def _minibatches(self):
        """Index sets into the flattened [T*N] rollout. Recurrent: whole environments, in time-major
        order, with their environment indices (CleanRL's ppo_atari_lstm.py)."""
        if not self.policy.recurrent:
            perm = torch.randperm(self.batch_size, device=self.device)
            for start in range(0, self.batch_size, self.minibatch_size):
                yield perm[start : start + self.minibatch_size], None
            return
        flat = torch.arange(self.batch_size, device=self.device).reshape(self.cfg.num_steps, self.n)
        envs_per = self.n // self.cfg.num_minibatches
        perm = torch.randperm(self.n, device=self.device)
        for start in range(0, self.n, envs_per):
            envs = perm[start : start + envs_per]
            yield flat[:, envs].reshape(-1), envs

    def _minibatch_state(self, envs):
        """The core's state at the rollout's start for a minibatch's environments (None without
        a core)."""
        if envs is None:
            return None
        return (self.initial_state[0][:, envs], self.initial_state[1][:, envs])

    def _batch(self, advantages, returns):
        """The rollout flattened to [T*N], as the update reads it."""
        cfg, p = self.cfg, self.policy
        return {
            "obs": self.obs.reshape(-1, *self.obs.shape[2:]),
            "actions": self.actions.reshape(-1),
            "logprobs": self.logprobs.reshape(-1),
            "adv": advantages.reshape(-1),
            "ret": returns.reshape(-1),
            "values": self.values.reshape(-1),
            "dones": self.dones.reshape(-1),
            "game": self.game.repeat(cfg.num_steps),
            "tlogits": [t.reshape(-1, p.n_actions) for t in self.teacher_logits],
            "tvalid": [v.repeat(cfg.num_steps) for v in self.teacher_valid],
        }

    def _loss(self, b, mb, envs):
        """The update's loss on the minibatch ``mb`` (with ``envs``, as `_minibatches` gives them) of `_batch`'s ``b``,
        its parts for the log, and each sample's ratio of new to old probability; the last two detached."""
        cfg, p = self.cfg, self.policy
        parts = {}
        b_obs, b_actions, b_logprobs, b_adv, b_ret, b_values, b_dones, b_game, b_tlogits, b_tvalid = (b[k] for k in ("obs", "actions", "logprobs", "adv", "ret", "values", "dones", "game", "tlogits", "tvalid"))
        state = self._minibatch_state(envs)
        with self.core.used(), fused.used(self.fused):
            _, newlogprob, entropy, newvalue, logits, _ = p.act(b_obs[mb], state, b_dones[mb], b_game[mb], b_actions[mb])
        logratio = newlogprob - b_logprobs[mb]
        ratio = logratio.exp()
        with torch.no_grad():
            old_approx_kl = (-logratio).mean()
            approx_kl = ((ratio - 1) - logratio).mean()
            clipfrac = ((ratio - 1.0).abs() > cfg.clip_coef).float().mean()
        mb_adv = b_adv[mb]
        if cfg.norm_adv:
            mb_adv = (mb_adv - mb_adv.mean()) / (mb_adv.std() + 1e-8)
        pg_loss = torch.max(-mb_adv * ratio, -mb_adv * torch.clamp(ratio, 1 - cfg.clip_coef, 1 + cfg.clip_coef)).mean()
        if cfg.clip_vloss:
            unclipped = (newvalue - b_ret[mb]) ** 2
            clipped = b_values[mb] + torch.clamp(newvalue - b_values[mb], -cfg.clip_coef, cfg.clip_coef)
            v_loss = 0.5 * torch.max(unclipped, (clipped - b_ret[mb]) ** 2).mean()
        else:
            v_loss = 0.5 * ((newvalue - b_ret[mb]) ** 2).mean()
        entropy_loss = entropy.mean()
        loss = pg_loss - cfg.ent_coef * entropy_loss + cfg.vf_coef * v_loss
        for k, weight in enumerate(self.teacher_weight):
            if weight == 0:
                continue
            valid = b_tvalid[k][mb].float()
            # The recorded logits are already divided by the temperature.
            kl = distill_kl(b_tlogits[k][mb], logits, 1.0)
            # A part of a minibatch is given what its sum is divided by (`_gradient_in_parts`).
            kl = (kl * valid).sum() / (b["tcount"][k] if "tcount" in b else valid.sum().clamp(min=1.0))
            loss = loss + weight * kl
            parts["distill_kl_%d" % k] = kl.detach()
        for k, v in (("pg_loss", pg_loss), ("v_loss", v_loss), ("entropy", entropy_loss), ("approx_kl", approx_kl), ("old_approx_kl", old_approx_kl), ("clipfrac", clipfrac)):
            parts[k] = v.detach()
        return loss, parts, ratio.detach()

    def _parts(self, mb, envs):
        """The minibatch ``mb`` (with ``envs``, as `_minibatches` gives them) in parts of `pass_size` decisions at most."""
        if self.pass_size is None or len(mb) <= self.pass_size:
            return [(mb, envs)]
        if envs is None:
            return [(part, None) for part in mb.split(self.pass_size)]
        per, steps = self.pass_size // self.cfg.num_steps, mb.reshape(self.cfg.num_steps, -1)
        return [(at.reshape(-1), some) for at, some in zip(steps.split(per, 1), envs.split(per), strict=True)]

    def _gradient_in_parts(self, b, mb, envs):
        """Adds the gradient of `_loss` on the minibatch ``mb`` to the weights' ``grad``; returns the loss's parts for the log.

        In `_parts` it is the whole minibatch's gradient but for rounding: the advantages are normalised over all of it
        beforehand, each part's means count by its share of the decisions, and a teacher's term is divided by the
        whole's count of the decisions that it knows."""
        pieces = self._parts(mb, envs)
        if len(pieces) == 1:
            loss, parts, _ = self._loss(b, mb, envs)
            loss.backward()
            return parts
        cfg, sums = self.cfg, {}
        if cfg.norm_adv:
            of = b["adv"][mb]
            b = {**b, "adv": (b["adv"] - of.mean()) / (of.std() + 1e-8)}
        known = [v[mb].float().sum().clamp(min=1.0) for v in b["tvalid"]]
        self.cfg = dataclasses.replace(cfg, norm_adv=False)
        try:
            for at, some in pieces:
                share = len(at) / len(mb)
                loss, parts, _ = self._loss({**b, "tcount": [n * share for n in known]}, at, some)
                (loss * share).backward()
                for k, v in parts.items():
                    sums[k] = sums.get(k, 0) + v * share
        finally:
            self.cfg = cfg
        return sums

    def _update(self, advantages, returns):
        with self.times.span("update"), self.times.gpu("update"):
            sums, count, epochs, details = self._epochs(advantages, returns)
        with self.times.span("details"), self.times.gpu("details"):
            ret = returns.reshape(-1)
            var_y = torch.var(ret)
            explained = 1 - torch.var(ret - self.values.reshape(-1)) / var_y
            values = torch.stack([*sums.values(), var_y, explained])
            if details is not None:
                values = torch.cat([values, *details.tensors(advantages, returns)])
        # One synchronisation for every statistic of the update.
        with self.times.span("update_wait"):
            values = values.cpu()
        n = len(sums)
        ours = values[: n + 2].tolist()
        stats = {k: v / count for k, v in zip(sums.keys(), ours)}
        stats["explained_variance"] = float("nan") if ours[n] == 0 else ours[n + 1]
        stats["epochs"] = epochs
        self.details = details and (details, values[n + 2 :].numpy())
        return stats

    def _epochs(self, advantages, returns):
        """The update's passes: (each statistic's sum over the minibatches, their number, the epochs, `Details` or
        None)."""
        cfg, p = self.cfg, self.policy
        b = self._batch(advantages, returns)
        details = Details(self, self.before) if self.measure else None
        sums = {k: torch.zeros((), device=self.device) for k in ("pg_loss", "v_loss", "entropy", "approx_kl", "old_approx_kl", "clipfrac")}
        sums.update({"distill_kl_%d" % k: torch.zeros((), device=self.device) for k, w in enumerate(self.teacher_weight) if w})
        count, epochs = 0, 0
        for _ in range(cfg.update_epochs):
            epochs += 1
            for mb, envs in self._minibatches():
                self.optimizer.zero_grad()
                parts = self._gradient_in_parts(b, mb, envs)
                approx_kl = parts["approx_kl"]
                for k, v in parts.items():
                    sums[k] += v
                norm = nn.utils.clip_grad_norm_(p.parameters(), cfg.max_grad_norm)
                self.optimizer.step()
                if details is not None:
                    details.minibatch(norm, parts)
                count += 1
            if details is not None:
                details.epoch()
            self.times.lap()
            # CleanRL checks the last minibatch's approximate KL after each epoch.
            if cfg.target_kl is not None and approx_kl.item() > cfg.target_kl:
                break
        return sums, count, epochs, details

    def train(self, *, until_step=None, checkpoint_path=None, checkpoint_every=None, guard=None):
        """Runs iterations until the run's total steps (or ``until_step``, rounded up to whole
        iterations). Writes a checkpoint to ``checkpoint_path`` every ``checkpoint_every``
        iterations and at the end; with a `gthrun.memguard.MemoryGuard`, checks it every
        iteration and, when it trips, writes a checkpoint and raises its MemoryCapExceeded.

        Beside the checkpoint go ``times.jsonl`` and ``details.jsonl`` (README.md, "Where the time goes"), a line per
        iteration each; without a ``checkpoint_path``, ``times.last`` and ``details`` have the last one's."""
        if (checkpoint_path is None) != (checkpoint_every is None):
            raise ValueError("checkpoint_path and checkpoint_every go together")
        if checkpoint_every is not None and checkpoint_every < 1:
            raise ValueError("checkpoint_every is a number of iterations >= 1, not %r" % checkpoint_every)
        files = []
        if self.measure and checkpoint_path is not None:
            files = [Lines(os.path.join(os.path.dirname(os.path.abspath(checkpoint_path)), name)) for name in ("times.jsonl", "details.jsonl")]
        cut = True
        try:
            if files:
                header = self._header(checkpoint_path)
                for f in files:
                    f.write(header)
                self.times.write, self.write_details = (f.write for f in files)
            with devices.conv_tf32(self.conv_tf32):
                out = self._train(until_step, checkpoint_path, checkpoint_every, guard)
            cut = False
            return out
        finally:
            try:
                self.times.finish(cut=cut)
            except Exception as e:
                if not cut:
                    raise
                warnings.warn("the last iterations' times are lost: %s" % e, stacklevel=2)  # not in place of what ended the training
            finally:
                self.times.write = self.write_details = None
                for f in files:
                    f.close()

    def _header(self, checkpoint_path):
        """What the lines after it belong to."""
        return {
            "kind": "header", "schema": SCHEMA, "t": int(time.time()), "about": self.about, "folder": os.path.basename(os.path.dirname(os.path.abspath(checkpoint_path))),
            "start_iteration": self.iteration, "seed": self.seed, "total_steps": self.total_steps, **machine(self.device.type),
            "settings": {
                "num_envs": self.n, "groups": len(getattr(self.envs, "groups", (0,))), "obs": list(self.obs.shape[2:]), "ppo": dataclasses.asdict(self.cfg),
                "parameters": sum(p.numel() for p in self.policy.parameters()), "recurrent": self.policy.recurrent, "teachers": len(self.teachers),
                "conv_tf32": self.conv_tf32, "encoder_kernels": self.encoder_kernels, "pass_size": self.pass_size, "take_turns": self.turns is not None, "threads": torch.get_num_threads(),
            },
        }

    def _train(self, until_step, checkpoint_path, checkpoint_every, guard):
        self.game_np = self.game.cpu().numpy()
        env_seed = self._reset_envs()
        self.invocations.append({"start_iteration": self.iteration, "env_seed": env_seed})
        limit = self.num_iterations if until_step is None else min(self.num_iterations, math.ceil(until_step / self.batch_size))
        t0, step0 = time.time(), self.global_step
        span = self.times.span
        while self.iteration < limit:
            self.times.begin(iteration=self.iteration + 1)
            if guard is not None:
                try:
                    guard.check()
                except MemoryCapExceeded:
                    if checkpoint_path is not None:
                        self.save(checkpoint_path)
                    raise
            self.iteration += 1
            if self.cfg.anneal_lr:
                frac = 1.0 - (self.iteration - 1.0) / self.num_iterations
                self.optimizer.param_groups[0]["lr"] = frac * self.cfg.learning_rate
            self.teacher_weight = [t.weight_at(self.global_step) for t in self.teachers]
            self.times.note(step=self.global_step + self.batch_size, teachers=sum(w != 0 for w in self.teacher_weight))
            t_roll = time.time()
            self.policy.eval()
            adv, ret, finished = self._rollout()
            t_upd = time.time()
            self.policy.train()
            if self.turns is None:
                stats = self._update(adv, ret)
            else:
                self.times.enter("turn")
                with self.turns.turn() as self.turn_wait_s:
                    self.times.leave()
                    stats = self._update(adv, ret)
                    if self.device.type == "cuda":
                        with span("update_wait"):
                            torch.cuda.synchronize()  # the next run's turn starts with the GPU free
            now = time.time()
            if self.details is not None:  # out of this run's turn: the card is another's now
                with span("details"):
                    details, numbers = self.details
                    logged, self.details = details.rows(numbers)
                    stats.update(logged)
                    if self.write_details is not None:
                        self.write_details({"kind": "iteration", "iteration": self.iteration, "step": self.global_step, **self.details})
            with span("log"):
                self.log(self._row(now, t0, step0, t_roll, t_upd, finished, stats))
            if checkpoint_path is not None and (self.iteration % checkpoint_every == 0 or self.iteration == limit):
                with span("save"):
                    self.save(checkpoint_path)
        return self.global_step

    def _row(self, now, t0, step0, t_roll, t_upd, finished, stats):
        return dict(
            iteration=self.iteration,
            global_step=self.global_step,
            lr=self.optimizer.param_groups[0]["lr"],
            conv_tf32=self.conv_tf32,
            encoder_kernels=self.encoder_kernels,
            pass_size=self.pass_size,
            sps=(self.global_step - step0) / (now - t0),
            rollout_s=t_upd - t_roll,
            update_s=now - t_upd - self.turn_wait_s,
            episodes=finished,
            reward_terms=self.readouts.take_term_sums(),
            **({} if self.turns is None else {"turn_wait_s": self.turn_wait_s}),
            **{"distill_weight_%d" % k: w for k, w in enumerate(self.teacher_weight)},
            **stats,
        )

    def count_pretraining(self, steps):
        """Starts a new run as if its first ``steps`` agent steps (whole rollouts) were done: the
        policy was pretrained on something else, and those steps count in ``total_steps``, the
        learning rate's fall and the teachers' weights."""
        if self.iteration:
            raise ValueError("count_pretraining is for a run that hasn't started, not one at iteration %d" % self.iteration)
        if steps % self.batch_size or not 0 <= steps < self.num_iterations * self.batch_size:
            raise ValueError("%d steps aren't a number of whole rollouts (%d steps) inside the run" % (steps, self.batch_size))
        self.global_step, self.iteration = steps, steps // self.batch_size

    # Checkpoints.

    def save(self, path):
        return resume.save_ckpt(
            path,
            {
                "policy": self.policy.state_dict(),
                "optimizer": self.optimizer.state_dict(),
                "iteration": self.iteration,
                "global_step": self.global_step,
                "seed": self.seed,
                "total_steps": self.total_steps,
                "config": dataclasses.asdict(self.cfg),
                "conv_tf32": self.conv_tf32,
                "encoder_kernels": self.encoder_kernels,
                "invocations": self.invocations,
                "rng": resume.rng_state(),
                "device_rng": devices.rng_state(self.device),
            },
        )

    def load(self, path):
        """Restores a checkpoint written by `save` for the same run (config, seed and total
        steps must match), and goes on with its ``conv_tf32`` and ``encoder_kernels``.
        The next `train` starts new episodes (README.md, "Resuming")."""
        ck = resume.load_ckpt(path)
        for key, mine in (("config", dataclasses.asdict(self.cfg)), ("seed", self.seed), ("total_steps", self.total_steps)):
            if ck[key] != mine:
                raise ValueError("checkpoint %s: %s %r isn't this run's %r" % (path, key, ck[key], mine))
        self.policy.load_state_dict(ck["policy"])
        self.optimizer.load_state_dict(ck["optimizer"])
        self.iteration = ck["iteration"]
        self.global_step = ck["global_step"]
        self.invocations = list(ck["invocations"])
        had = ck.get("conv_tf32", True)  # before it was recorded every run had torch's default
        if had != self.conv_tf32:  # recordings hold the kernels of the other setting
            self.conv_tf32 = had
            self._forget_recordings()
        had = ck.get("encoder_kernels", "torch")
        if had != self.encoder_kernels:
            self._use_kernels(had)
        resume.set_rng_state(ck["rng"])
        devices.set_rng_state(self.device, ck["device_rng"])
