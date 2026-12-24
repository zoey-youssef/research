"""PPO whose first steps train the critic's last layer alone, whose learning rate and entropy bonus follow `settings.Schedule`s from there on, and whose
pull toward the starting agent applies only to the steps that the environments name (plan.md, "Method")."""

from __future__ import annotations

import dataclasses

import numpy as np
import torch
from gthrl.details import Details
from gthrl.overlap import OverlapTrainer
from gthrl.readouts import VecReadouts
from torch import nn

from . import settings, truth

AROUND = 75
"""The steps up to a clear, about 5 s, over which the critic's error is logged apart."""


class Readouts(VecReadouts):
    """Keeps ``infos["pull"]`` (`env.Training`) of the observations that the last step returned."""

    def reset(self):
        super().reset()
        self.pull = np.zeros(self.n, dtype=bool)  # a (re)start's first observations: not pulled

    def step(self, reward, terminated, truncated, infos):
        self.pull = np.asarray(infos["pull"]) > 0
        return super().step(reward, terminated, truncated, infos)


def sides(logits, bomb):
    """The policy as two choices: (log-probabilities of [no bomb, bomb] [B, 2], each action's log-probability given its side [B, A]).
    ``bomb``: bool per action."""
    logp = torch.log_softmax(logits, -1)
    side = torch.stack([logp.masked_fill(bomb, -torch.inf).logsumexp(-1), logp.masked_fill(~bomb, -torch.inf).logsumexp(-1)], -1)
    return side, logp - side[:, bomb.long()]


def entropy_parts(logits, bomb):
    """(the entropy of "bomb or not", the entropy of move and shot given that choice), each [B]. They add up to the policy's entropy."""
    side, given = sides(logits, bomb)
    each = -(given.exp() * given)
    rest = torch.stack([each.masked_fill(bomb, 0).sum(-1), each.masked_fill(~bomb, 0).sum(-1)], -1)
    return -(side.exp() * side).sum(-1), (side.exp() * rest).sum(-1)


class Learner(OverlapTrainer):
    """``critic_steps``: an iteration that ends at or before this step moves nothing but the critic's heads. ``bomb``: None, or bool per
    action whether it holds the bomb: the two parts of the entropy (`entropy_parts`) are logged. ``rate``, ``entropy``: None (the configuration's, as `Trainer` has them), or a
    `settings.Schedule` over the ``length`` steps that follow the critic's own. ``warm``: None, or (the learning rate, whether the critic's loss is clipped) while only the critic
    trains. ``norms_every``: 0, or every how many iterations the policy's and the critic's share of the gradient is measured on one minibatch, which changes nothing."""

    def __init__(self, *args, critic_steps, bomb=None, rate=None, entropy=None, length=0, warm=None, norms_every=0, late=None, **kw):
        self.critic_steps, self.bomb, self.seen = int(critic_steps), None, []
        if bomb is not None:
            self.bomb = torch.as_tensor(bomb, dtype=torch.bool, device=kw["device"])
        super().__init__(*args, **kw)
        self.rate, self.entropy, self.length, self.warm, self.norms_every = rate, entropy, int(length), warm, int(norms_every)
        if (rate or entropy) and (self.critic_steps % self.batch_size or self.length <= 0):
            raise ValueError("the schedules need whole iterations of the critic alone (%d steps) and a length (%d)" % (self.critic_steps, self.length))
        self.late = [False] * self.n if late is None else late

    @property
    def critic_only(self):
        return self.global_step <= self.critic_steps

    def _reset_envs(self):
        seed = super()._reset_envs()
        self.readouts.parts = [Readouts(self.game_np[sl]) for sl in self.envs.slices]
        self.pulled = np.zeros((self.cfg.num_steps, self.n), dtype=bool)
        self.truth = truth.Truth(self.n, self.cfg.gamma, self.late)
        return seed

    @property
    def begun(self):
        """The steps of the policy's training before the iteration that is on: 0 at its first."""
        return max(0, self.global_step - self.batch_size - self.critic_steps)

    def _act(self, g, step):
        self.pulled[step, self.envs.slices[g]] = self.readouts.parts[g].pull
        super()._act(g, step)

    def _batch(self, advantages, returns):
        b = super()._batch(advantages, returns)
        on = torch.as_tensor(self.pulled.reshape(-1), device=self.device)
        return {**b, "tvalid": [v & on for v in b["tvalid"]]}

    def _loss(self, b, mb, envs):
        """The base class takes the pull's mean over the steps it applies to. Times their share, each such step is pulled as
        hard as when all of them are."""
        weights = self.teacher_weight
        self.teacher_weight = [w and w * b["tvalid"][k][mb].float().mean().clamp(min=1e-12) for k, w in enumerate(weights)]
        try:
            if self.bomb is None:
                return super()._loss(b, mb, envs)
            policy, out = self.policy, []
            act = policy.act
            policy.act = lambda *a: (out.append(act(*a)), out[-1])[1]  # to see its logits
            try:
                return super()._loss(b, mb, envs)
            finally:
                del policy.act
                with torch.no_grad():
                    self.seen += [torch.stack([x.mean() for x in entropy_parts(logits, self.bomb)]) for _, _, _, _, logits, _ in out]
        finally:
            self.teacher_weight = weights

    def _update(self, advantages, returns):
        cfg = self.cfg
        if self.rate:  # `_train` has just set its own
            self.optimizer.param_groups[0]["lr"] = self.warm[0] if self.critic_only and self.warm else self.rate.at(self.begun, self.length)
        if self.critic_only and self.warm:
            self.cfg = dataclasses.replace(cfg, clip_vloss=self.warm[1])
        elif self.entropy:
            self.cfg = dataclasses.replace(cfg, ent_coef=self.entropy.at(self.begun, self.length))
        try:
            return self._measured_update(advantages, returns)
        finally:
            self.cfg = cfg  # what a checkpoint is checked by

    def _measured_update(self, advantages, returns):
        # Before the update: the critic as it was while these steps were played.
        with self.times.span("details"):
            rewards, ret, values, dones = (x.cpu().numpy() for x in (self.rewards, returns, self.values, self.dones))
            seen = {**critic_error(rewards, ret, values, dones), "truth": self.truth.add(rewards, values, dones)}
            if self.norms_every and self.iteration % self.norms_every == 0 and not self.critic_only:
                seen.update(self._shares(advantages, returns))
        self.seen = []
        out = {**super()._update(advantages, returns), **seen, "pull_share": float(self.pulled.mean()), "ent_coef": self.cfg.ent_coef}
        if self.seen:  # after the update's own wait for the device
            out.update(zip(("entropy_bomb", "entropy_move_shot"), torch.stack(self.seen).mean(0).tolist()))
        return out

    def _shares(self, advantages, returns):
        """The length of the gradient of the policy's part of the loss, of the critic's and of both, before the shared limit (`max_grad_norm`), on a
        minibatch spread over the rollout, with the weights as they are before the update."""
        b, cfg, params, grads = self._batch(advantages, returns), self.cfg, [p for p in self.policy.parameters() if p.requires_grad], []
        mb = torch.arange(self.minibatch_size, device=self.device) * (self.batch_size // self.minibatch_size)
        try:
            for vf_coef in (cfg.vf_coef, 0.0):
                self.cfg = dataclasses.replace(cfg, vf_coef=vf_coef)
                self.optimizer.zero_grad()
                self._loss(b, mb, None)[0].backward()
                grads.append([torch.zeros_like(p) if p.grad is None else p.grad.clone() for p in params])
        finally:
            self.cfg = cfg
            self.optimizer.zero_grad()
        both, policy = grads
        length = lambda g: torch.stack(torch._foreach_norm(g)).norm()  # noqa: E731
        return dict(zip(("grad_both", "grad_policy", "grad_critic"), torch.stack([length(both), length(policy), length(torch._foreach_sub(both, policy))]).tolist()))

    def _epochs(self, advantages, returns):
        return self._critic_epochs(advantages, returns) if self.critic_only else super()._epochs(advantages, returns)

    def _critic_epochs(self, advantages, returns):
        """`Trainer._epochs` with the value loss alone, on the features of the frozen encoder. The policy's weights get no
        gradient, so Adam leaves them as they are, bit for bit."""
        cfg, p, b = self.cfg, self.policy, self._batch(advantages, returns)
        details = Details(self, self.before) if self.measure else None
        head, zero = p.critics[0], torch.zeros((), device=self.device)
        with torch.no_grad():
            hidden = torch.cat([p.encoder(x) for x in b["obs"].split(self.minibatch_size)])
            logits = p.actors[0](hidden).masked_fill(~p.masks[b["game"]], -1e9)
            logp = torch.log_softmax(logits, -1)
            entropy = -(logp.exp() * logp).sum(-1).mean()
            if self.bomb is not None:
                self.seen.append(torch.stack([x.mean() for x in entropy_parts(logits, self.bomb)]))
        total, count = zero.clone(), 0
        for _ in range(cfg.update_epochs):
            for mb, _ in self._minibatches():
                value = head(hidden[mb]).squeeze(-1)
                loss = (value - b["ret"][mb]) ** 2
                if cfg.clip_vloss:
                    near = b["values"][mb] + torch.clamp(value - b["values"][mb], -cfg.clip_coef, cfg.clip_coef)
                    loss = torch.max(loss, (near - b["ret"][mb]) ** 2)
                loss = 0.5 * loss.mean()
                self.optimizer.zero_grad(set_to_none=True)
                (cfg.vf_coef * loss).backward()
                norm = nn.utils.clip_grad_norm_(head.parameters(), cfg.max_grad_norm)
                self.optimizer.step()
                if details is not None:
                    details.minibatch(norm, {"approx_kl": zero, "clipfrac": zero})
                total += loss.detach()
                count += 1
            if details is not None:
                details.epoch()
            self.times.lap()
        self.optimizer.zero_grad(set_to_none=True)
        return {"pg_loss": zero, "v_loss": total, "entropy": entropy * count, "approx_kl": zero, "old_approx_kl": zero, "clipfrac": zero}, count, cfg.update_epochs, details


def critic_error(rewards, returns, values, dones):
    """How far the critic was off, over a rollout [T, N]: over all steps and over the `AROUND` up to a stage clear, which only
    the stage bonus can pay so much for; and the largest reward."""
    off, near = np.abs(returns - values), np.zeros(rewards.shape, dtype=bool)
    clears = np.argwhere(rewards >= 0.8 * settings.REWARD_SCALE)
    for t, n in clears:
        for s in range(t, max(-1, t - AROUND), -1):
            near[s, n] = True
            if dones[s, n]:
                break
    return {"value_off": float(off.mean()), "value_off_clear": float(off[near].mean()) if len(clears) else None, "clear_steps": len(clears), "reward_max": float(rewards.max()), "return_max": float(np.abs(returns).max())}


def policy_state(state):
    """A state dict without the critic's heads: all that decides what the policy does."""
    return {k: v for k, v in state.items() if not k.startswith("critics.")}
