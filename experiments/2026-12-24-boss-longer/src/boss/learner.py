"""PPO whose first steps train the critic's last layer alone, whose pull toward the starting agent applies only to the steps that the
environments name, and, with ``bomb``, whose entropy bonus and pull leave the choice "bomb or not" alone (plan.md, "Method")."""

from __future__ import annotations

import numpy as np
import torch
from gthrl.details import Details
from gthrl.overlap import OverlapTrainer
from gthrl.readouts import VecReadouts
from torch import nn

from . import settings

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


def bomb_parts(logits, teacher, bomb):
    """What the learner takes the bomb out with, each [B]: the entropy of "bomb or not"; the entropy of the rest, each side's weighted by its
    probability, through which no gradient flows; and the pull's KL on "bomb or not" (None without a ``teacher``'s logits). The whole
    entropy is the sum of the first two, and the whole KL is the third plus the KL of the rest."""
    side, given = sides(logits, bomb)
    each = -(given.exp() * given)
    rest = torch.stack([each.masked_fill(bomb, 0).sum(-1), each.masked_fill(~bomb, 0).sum(-1)], -1)
    kl = None
    if teacher is not None:
        want, _ = sides(teacher, bomb)
        kl = (want.exp() * (want - side)).sum(-1)
    return -(side.exp() * side).sum(-1), (side.exp().detach() * rest).sum(-1), kl


def held_rate(hold_from, batch, iterations, rate):
    """The learning rate of the iteration that ends at step ``hold_from``, by `Trainer._train`'s own formula, so that it is that one to the bit."""
    return (1.0 - (hold_from // batch - 1.0) / iterations) * rate


class Learner(OverlapTrainer):
    """``critic_steps``: an iteration that ends at or before this step moves nothing but the critic's heads. ``bomb``: None, or bool per
    action: the entropy bonus and the pull don't act on whether one of these is chosen. ``hold_from``: a step at an iteration's end, from which on the
    learning rate stays at that iteration's; 0: it falls to the end."""

    def __init__(self, *args, critic_steps, bomb=None, hold_from=0, **kw):
        self.critic_steps, self.bomb, self.seen = int(critic_steps), None, []
        if bomb is not None:
            self.bomb = torch.as_tensor(bomb, dtype=torch.bool, device=kw["device"])
        super().__init__(*args, **kw)
        self.hold_from = int(hold_from)
        if self.hold_from % self.batch_size:
            raise ValueError("the learning rate can't be held from inside an iteration: step %d" % self.hold_from)
        self.held = held_rate(self.hold_from, self.batch_size, self.num_iterations, self.cfg.learning_rate)

    @property
    def critic_only(self):
        return self.global_step <= self.critic_steps

    def _reset_envs(self):
        seed = super()._reset_envs()
        self.readouts.parts = [Readouts(self.game_np[sl]) for sl in self.envs.slices]
        self.pulled = np.zeros((self.cfg.num_steps, self.n), dtype=bool)
        return seed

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
            return super()._loss(b, mb, envs) if self.bomb is None else self._loss_without_bomb(b, mb, envs)
        finally:
            self.teacher_weight = weights

    def _loss_without_bomb(self, b, mb, envs):
        """The base class's loss, which has the whole entropy and the whole pull in it, less their parts on "bomb or not"."""
        policy, act, out = self.policy, self.policy.act, []
        policy.act = lambda *a: (out.append(act(*a)), out[-1])[1]
        try:
            loss, parts, ratio = super()._loss(b, mb, envs)
        finally:
            del policy.act
        (_, _, entropy, _, logits, _), = out
        pulled = [k for k, w in enumerate(self.teacher_weight) if not isinstance(w, (int, float)) or w]
        of_bomb, rest, _ = bomb_parts(logits, None, self.bomb)
        loss = loss + self.cfg.ent_coef * (entropy - rest).mean()
        kls = torch.zeros((), device=self.device)
        for k in pulled:
            valid = b["tvalid"][k][mb].float()
            kl = bomb_parts(logits, b["tlogits"][k][mb], self.bomb)[2]
            kl = (kl * valid).sum() / valid.sum().clamp(min=1.0)
            loss, kls = loss - self.teacher_weight[k] * kl, kls + kl.detach()
        self.seen.append(torch.stack([of_bomb.mean().detach(), rest.mean().detach(), *([kls] if pulled else [])]))  # nothing pulled: nothing measured
        return loss, parts, ratio

    def _update(self, advantages, returns):
        if self.hold_from and self.global_step > self.hold_from:  # `_train` has just set the falling one
            self.optimizer.param_groups[0]["lr"] = self.held
        # Before the update: the critic as it was while these steps were played.
        with self.times.span("details"):
            seen = critic_error(*(x.cpu().numpy() for x in (self.rewards, returns, self.values, self.dones)))
        self.seen = []
        out = {**super()._update(advantages, returns), **seen, "pull_share": float(self.pulled.mean())}
        if self.seen:  # after the update's own wait for the device
            out.update(zip(("bomb_entropy", "rest_entropy", "bomb_kl"), torch.stack(self.seen).mean(0).tolist()))
        return out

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
            logp = torch.log_softmax(p.actors[0](hidden).masked_fill(~p.masks[b["game"]], -1e9), -1)
            entropy = -(logp.exp() * logp).sum(-1).mean()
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
