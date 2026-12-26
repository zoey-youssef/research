"""PPO whose learning rate and entropy bonus follow the course (`boss.course`), counted in the game's frames, and whose minibatches may be larger than what goes through the network at once
(plan.md, "Method"). From 2026-12-24-long-run, without its teacher and the critic's own steps."""

from __future__ import annotations

import dataclasses

import numpy as np
import torch
from gthrl.details import Details
from gthrl.overlap import OverlapTrainer
from torch import nn

from . import settings, truth

AROUND = 300
"""The frames up to a clear, about 5 s, over which the critic's error is logged apart."""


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
    """``every``: frames per decision. ``rates``: a frame -> (the learning rate, the entropy bonus) of the iteration that begins there. ``bomb``: None, or bool per action whether it holds the
    bomb: the two parts of the entropy are logged. ``at_once``: a minibatch of more decisions is worked out in parts of so many. ``norms_every``: 0, or every how many iterations the policy's
    and the critic's share of the gradient is measured on so many decisions, which changes nothing."""

    def __init__(self, *args, every, rates, bomb=None, at_once, norms_every=0, **kw):
        self.every, self.rates, self.at_once, self.norms_every, self.seen = int(every), rates, int(at_once), int(norms_every), []
        self.bomb = None if bomb is None else torch.as_tensor(bomb, dtype=torch.bool, device=kw["device"])
        super().__init__(*args, teachers=[], **kw)
        if self.minibatch_size > self.at_once and self.minibatch_size % self.at_once:
            raise ValueError("a minibatch of %d isn't whole parts of %d" % (self.minibatch_size, self.at_once))

    @property
    def frames(self):
        return self.global_step * self.every

    def _reset_envs(self):
        seed = super()._reset_envs()
        self.truth = truth.Truth(self.n, self.cfg.gamma)
        self.covered, self.now_covered = np.zeros((self.cfg.num_steps, self.n), dtype=bool), np.zeros(self.n, dtype=bool)
        return seed

    def _store(self, g, step, obs, reward, terminated, truncated, infos):
        """Also keeps whether each step's observation was of ground already covered, where nothing pays (`boss.ground`): only to log the critic's error there apart."""
        sl = self.envs.slices[g]
        self.covered[step, sl] = self.now_covered[sl]
        self.now_covered[sl] = infos.get("covered", 0)
        return super()._store(g, step, obs, reward, terminated, truncated, infos)

    def _loss(self, b, mb, envs):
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

    def _update(self, advantages, returns):
        cfg = self.cfg
        rate, entropy = self.rates(self.frames - self.batch_size * self.every)  # `_train` has counted this rollout already, and has just set a rate of its own
        self.optimizer.param_groups[0]["lr"] = rate
        self.cfg = dataclasses.replace(cfg, ent_coef=entropy)
        try:
            return self._measured_update(advantages, returns)
        finally:
            self.cfg = cfg  # what a checkpoint is checked by

    def _measured_update(self, advantages, returns):
        # Before the update: the critic as it was while these steps were played.
        with self.times.span("details"):
            rewards, ret, values, dones = (x.cpu().numpy() for x in (self.rewards, returns, self.values, self.dones))
            seen = {**critic_error(rewards, ret, values, dones, AROUND // self.every), **self.truth.add(rewards, values, dones, self.covered)}
            if self.norms_every and self.iteration % self.norms_every == 0:
                seen.update(self._shares(advantages, returns))
        self.seen = []
        out = {**super()._update(advantages, returns), **seen, "ent_coef": self.cfg.ent_coef}
        if self.seen:  # after the update's own wait for the device
            out.update(zip(("entropy_bomb", "entropy_move_shot"), torch.stack(self.seen).mean(0).tolist()))
        return out

    def _gradient(self, b, mb):
        """Adds up the gradient of the loss on the minibatch ``mb`` in `at_once`s: its parts for the log. The advantages are normalised over the whole minibatch and the losses are means, so this is the
        gradient of the minibatch in one piece, apart from rounding."""
        parts = mb.split(self.at_once)
        if len(parts) == 1:
            loss, out, _ = self._loss(b, mb, None)
            loss.backward()
            return out
        cfg, out = self.cfg, {}
        if cfg.norm_adv:
            of = b["adv"][mb]
            b = {**b, "adv": (b["adv"] - of.mean()) / (of.std() + 1e-8)}
            self.cfg = dataclasses.replace(cfg, norm_adv=False)
        try:
            for part in parts:
                loss, now, _ = self._loss(b, part, None)
                (loss / len(parts)).backward()
                for k, v in now.items():
                    out[k] = out.get(k, 0) + v / len(parts)
        finally:
            self.cfg = cfg
        return out

    def _epochs(self, advantages, returns):
        """`Trainer._epochs` with `_gradient`."""
        cfg, p, b = self.cfg, self.policy, self._batch(advantages, returns)
        details, sums, count = Details(self, self.before) if self.measure else None, {}, 0
        for _ in range(cfg.update_epochs):
            for mb, _ in self._minibatches():
                self.optimizer.zero_grad()
                parts = self._gradient(b, mb)
                norm = nn.utils.clip_grad_norm_(p.parameters(), cfg.max_grad_norm)
                self.optimizer.step()
                for k, v in parts.items():
                    sums[k] = sums.get(k, 0) + v
                if details is not None:
                    details.minibatch(norm, parts)
                count += 1
            if details is not None:
                details.epoch()
            self.times.lap()
        return sums, count, cfg.update_epochs, details

    def _shares(self, advantages, returns):
        """The length of the gradient of the policy's part of the loss, of the critic's and of both, before the shared limit (`max_grad_norm`), on
        decisions spread over the rollout, with the weights as they are before the update."""
        b, cfg, params, grads = self._batch(advantages, returns), self.cfg, [p for p in self.policy.parameters() if p.requires_grad], []
        n = min(self.minibatch_size, self.at_once)
        mb = torch.arange(n, device=self.device) * (self.batch_size // n)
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


def critic_error(rewards, returns, values, dones, around):
    """How far the critic was off, over a rollout [T, N]: over all steps and over the ``around`` up to a stage clear, which only
    the stage bonus can pay so much for; and the largest reward."""
    off, near = np.abs(returns - values), np.zeros(rewards.shape, dtype=bool)
    clears = np.argwhere(rewards >= 0.8 * settings.REWARD_SCALE)
    for t, n in clears:
        for s in range(t, max(-1, t - around), -1):
            near[s, n] = True
            if dones[s, n]:
                break
    return {"value_off": float(off.mean()), "value_off_clear": float(off[near].mean()) if len(clears) else None, "clear_steps": len(clears), "reward_max": float(rewards.max()), "return_max": float(np.abs(returns).max())}
