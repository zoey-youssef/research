"""PPO whose learning rate and entropy bonus follow the course (`boss.course`), counted in the game's frames, and whose minibatches may be larger than what goes through the network at once
(plan.md, "Method"). From 2026-12-24-long-run, without its teacher and the critic's own steps. With environments of several games, each game's half of a minibatch has a gradient of its own, cut to the
limit by itself, and the step takes their mean; with one game every number is what it was before."""

from __future__ import annotations

import contextlib
import dataclasses
import math

import numpy as np
import torch
from gthrl.details import Details
from gthrl.overlap import OverlapTrainer
from torch import nn

from . import phases, settings, teaching, truth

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
    and the critic's share of the gradient is measured on so many decisions, which changes nothing. ``plays``: None, or the number of each environment's game, 0 and up, as many environments of each. It
    goes into the log and the step only: the network has one head for all (`game_of_env`), and never gets it. The row of an iteration then has "each": [a game's own numbers].
    ``teach``: None, or {"policies": [the frozen teacher of each game], "weight", "fade", "floor", "ends"}: each game's loss also has the distance of the network's probabilities from that game's teacher's, KL(teacher || network), times a weight
    that falls towards 0 at ``fade`` frames and stays at ``floor``, until it falls to 0 over ``ends`` (`boss.teaching.weight`). The teachers see the rollout's pictures once, after it was played. At weight 0 they are run only every ``norms_every`` iterations, to log how
    far the network is from them ("teacher_distance", before the update, at every weight alike), and every number of the training is as without them."""

    def __init__(self, *args, every, rates, bomb=None, at_once, norms_every=0, plays=None, teach=None, **kw):
        plays = np.zeros(len(kw["game_of_env"]), dtype=np.int64) if plays is None else np.asarray(plays, dtype=np.int64)
        self.plays, self.games = plays, int(plays.max()) + 1
        if len(plays) != len(kw["game_of_env"]) or len(set(np.bincount(plays).tolist())) != 1:
            raise ValueError("every game needs as many environments: %s" % plays.tolist())
        self.every, self.rates, self.at_once, self.norms_every, self.seen, self.now = int(every), rates, int(at_once), int(norms_every), [], 0
        self.bomb = None if bomb is None else torch.as_tensor(bomb, dtype=torch.bool, device=kw["device"])
        super().__init__(*args, teachers=[], **kw)
        if self.games == 1 and self.minibatch_size > self.at_once and self.minibatch_size % self.at_once:  # with several, each game's share goes through by itself
            raise ValueError("a minibatch of %d isn't whole parts of %d" % (self.minibatch_size, self.at_once))
        if self.games > 1 and (self.minibatch_size % self.games or self.policy.recurrent or self.minibatch_size // self.games > self.at_once and self.minibatch_size // self.games % self.at_once):
            raise ValueError("a minibatch of %d has no equal parts for %d games" % (self.minibatch_size, self.games))
        if teach is not None and (self.games < 2 or len(teach["policies"]) != self.games):
            raise ValueError("%d teachers for %d games: every game of several needs its own" % (len(teach["policies"]), self.games))
        self.teach, self.tlogits, self.pull = teach, None, 0.0
        self.of_game = [torch.as_tensor(np.flatnonzero(np.tile(plays, self.cfg.num_steps) == g), device=self.device) for g in range(self.games)]
        """The places of each game's decisions in the flattened rollout."""
        if self.games > 1:
            self.times = phases.Parted(self.device, on=self.measure)

    @property
    def frames(self):
        return self.global_step * self.every

    def _reset_envs(self):
        self.game_np = self.plays  # which game the log's counts belong to; the head is `self.game`'s
        seed = super()._reset_envs()
        self.truth = [truth.Truth(int((self.plays == g).sum()), self.cfg.gamma) for g in range(self.games)]
        self.covered, self.now_covered = np.zeros((self.cfg.num_steps, self.n), dtype=bool), np.zeros(self.n, dtype=bool)
        return seed

    def _store(self, g, step, obs, reward, terminated, truncated, infos):
        """Also keeps whether each step's observation was of ground already covered, where nothing pays (`boss.ground`): only to log the critic's error there apart."""
        sl = self.envs.slices[g]
        self.covered[step, sl] = self.now_covered[sl]
        self.now_covered[sl] = infos.get("covered", 0)
        return super()._store(g, step, obs, reward, terminated, truncated, infos)

    def _taught(self, obs):
        """([T*N, actions]: for every picture of the rollout the outputs of its own game's teacher; [games]: how far even button probabilities are from them, a mean, the measure of a network that has learned
        nothing)."""
        out = torch.zeros((self.batch_size, self.policy.n_actions), device=self.device)
        with torch.no_grad():
            for policy, of in zip(self.teach["policies"], self.of_game):
                for at in of.split(self.at_once):
                    zeros = torch.zeros(len(at), device=self.device)
                    out[at] = policy(obs[at], policy.initial_state(len(at), self.device), zeros, zeros.long())[0]
            logp = torch.log_softmax(out, -1)
            far = math.log(int(self.policy.masks[0].sum())) + (logp.exp() * logp).sum(-1)
        return out, torch.stack([far[of].mean() for of in self.of_game])

    def _from_teachers(self, logits=None, even=None):
        """([each game's mean distance of the network, as it played, from its teacher on the rollout's pictures], [that of even buttons]). ``logits``, ``even``: `_taught`'s, if the teachers have been asked already. It draws nothing at
        random and changes no weight."""
        obs, policy, far = self.obs.reshape(-1, *self.obs.shape[2:]), self.policy, torch.zeros(self.batch_size, device=self.device)
        with self.times.span("distance"), self.times.gpu("distance"), torch.no_grad():
            if logits is None:
                logits, even = self._taught(obs)
            for at in torch.arange(self.batch_size, device=self.device).split(self.at_once):
                zeros = torch.zeros(len(at), device=self.device)
                ours, theirs = torch.log_softmax(policy(obs[at], policy.initial_state(len(at), self.device), zeros, zeros.long())[0], -1), torch.log_softmax(logits[at], -1)
                far[at] = (theirs.exp() * (theirs - ours)).sum(-1)
            return torch.stack([far[of].mean() for of in self.of_game]).tolist(), even.tolist()

    def _batch(self, advantages, returns):
        b = super()._batch(advantages, returns)
        if self.tlogits is not None:
            b.update(tlogits=[self.tlogits], tvalid=[torch.ones(self.batch_size, dtype=torch.bool, device=self.device)])
        return b

    @contextlib.contextmanager
    def _pulled(self):
        """Inside it the loss has the teachers' part; outside, so in everything that is measured of the reward's and the critic's, it doesn't."""
        self.teacher_weight = [] if self.tlogits is None else [self.pull]
        try:
            yield
        finally:
            self.teacher_weight = []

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
                self.seen += [(self.now, torch.stack([x.mean() for x in entropy_parts(logits, self.bomb)])) for _, _, _, _, logits, _ in out]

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
        self.pull = teaching.weight(self.teach["weight"], self.teach["fade"], self.teach["floor"], self.frames - self.batch_size * self.every, self.teach.get("ends")) if self.teach else 0.0
        self.tlogits, looks = None, self.teach and self.norms_every and self.iteration % self.norms_every == 0
        apart = self._from_teachers() if looks and not self.pull else None
        if self.pull:
            with self.times.span("teachers"), self.times.gpu("teachers"):
                self.tlogits, even = self._taught(self.obs.reshape(-1, *self.obs.shape[2:]))
            apart = self._from_teachers(self.tlogits, even) if looks else None
        # Before the update: the critic as it was while these steps were played.
        with self.times.span("details"):
            rewards, ret, values, dones = (x.cpu().numpy() for x in (self.rewards, returns, self.values, self.dones))
            seen = critic_error(rewards, ret, values, dones, AROUND // self.every)
            own = [self.truth[g].add(rewards[:, on], values[:, on], dones[:, on], self.covered[:, on]) for g, on in enumerate(self._columns())]
            seen.update({k: np.sum([x[k] for x in own], 0).tolist() if self.games > 1 else own[0][k] for k in own[0]})
            each = [{} for _ in own]
            if self.games > 1:
                adv = advantages.cpu().numpy()
                for out, x, on in zip(each, own, self._columns()):
                    out.update(critic_error(rewards[:, on], ret[:, on], values[:, on], dones[:, on], AROUND // self.every), **x)
                    out.update(adv_mean=float(adv[:, on].mean()), adv_std=float(adv[:, on].std()), explained_variance=explained(ret[:, on], values[:, on]))
            if self.norms_every and self.iteration % self.norms_every == 0:
                with self.times.gpu("measuring") if self.games > 1 else contextlib.nullcontext():
                    shares = [self._shares(advantages, returns, at) for at in (self.of_game if self.games > 1 else (None,))]
                    if self.games > 1:
                        seen["angles"] = self._angles(advantages, returns)
                seen.update({k: sum(x[k] for x in shares) / len(shares) for k in shares[0]})
                for out, x in zip(each, shares):
                    out.update(x)
        self.seen = []
        out = {**super()._update(advantages, returns), **seen, "ent_coef": self.cfg.ent_coef}
        if self.seen:  # after the update's own wait for the device
            names = ("entropy_bomb", "entropy_move_shot")
            out.update(zip(names, torch.stack([x for _, x in self.seen]).mean(0).tolist()))
            if self.games > 1:
                for g, mine in enumerate(each):
                    mine.update(zip(names, torch.stack([x for k, x in self.seen if k == g]).mean(0).tolist()))
        if self.games > 1:
            for k in [k for k in out if isinstance(k, tuple)]:  # `_each_game`'s
                each[k[1]][k[0]] = out.pop(k)
            if self.teach:
                for mine, far in zip(each, even.tolist() if self.pull else [None] * self.games):
                    mine.update(pull_weight=self.pull, pull_distance=mine.pop("distill_kl_0", None), pull_even=far)
                if apart is not None:
                    for mine, now, far in zip(each, *apart):
                        mine.update(teacher_distance=now, teacher_even=far)
            out["each"] = [{**x, "ent_coef": self.cfg.ent_coef} for x in each]
        return out

    def _columns(self):
        """[each game's environments, bool]; a slice of all for one game."""
        return [self.plays == g for g in range(self.games)] if self.games > 1 else [slice(None)]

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

    def _minibatches(self):
        """With several games as many decisions of each, those of the first game first, so that the parts have one size; every decision still comes once an epoch."""
        if self.games == 1:
            yield from super()._minibatches()
            return
        per = self.minibatch_size // self.games
        order = [at[torch.randperm(len(at), device=self.device)].split(per) for at in self.of_game]
        for parts in zip(*order):
            yield torch.cat(parts), None

    def _each_game(self, b, mb):
        """The gradient of a minibatch of several games: each game's part gives the whole loss's gradient, its advantages normalised among themselves, cut to `max_grad_norm` as if it were alone; what is
        left in ``grad`` is their mean. Returns (the parts for the log, the mean length before the cut)."""
        params, parts, norms, grads = [p for p in self.policy.parameters() if p.requires_grad], {}, [], []
        try:
            for g, of in enumerate(mb.chunk(self.games)):
                self.now = g
                self.optimizer.zero_grad()
                with self._pulled():
                    own = self._gradient(b, of)
                for k, v in own.items():
                    parts[k], parts[k, g] = parts.get(k, 0) + v / self.games, v
                norm = nn.utils.clip_grad_norm_(params, self.cfg.max_grad_norm)
                norms.append(norm)
                parts["grad_norm", g], parts["grad_clipped", g] = norm, (norm > self.cfg.max_grad_norm).float()
                grads.append([p.grad.clone() for p in params])
                self.times.split("game %d" % g)
        finally:
            self.now = 0
        lengths = [torch.stack(torch._foreach_norm(g)).norm() for g in grads]
        for i, j in pairs(self.games):  # the cosine of the angle between two games' gradients: below 0 they pull against each other
            dot = torch.stack([(x * y).sum() for x, y in zip(grads[i], grads[j])]).sum()
            parts["grad_cos" if self.games == 2 else "grad_cos_%d-%d" % (i, j)] = dot / (lengths[i] * lengths[j]).clamp(min=1e-20)
        if self.games > 2:
            parts["grad_cos"] = torch.stack([parts["grad_cos_%d-%d" % x] for x in pairs(self.games)]).mean()
        for p, *own in zip(params, *grads):
            p.grad = torch.stack(own).mean(0)
        return parts, torch.stack(norms).mean()

    def _epochs(self, advantages, returns):
        """`Trainer._epochs` with `_gradient`."""
        cfg, p, b = self.cfg, self.policy, self._batch(advantages, returns)
        details, sums, count = Details(self, self.before) if self.measure else None, {}, 0
        for _ in range(cfg.update_epochs):
            for mb, _ in self._minibatches():
                if self.games > 1:
                    self.times.minibatch(count, cfg.update_epochs * cfg.num_minibatches)
                    parts, norm = self._each_game(b, mb)
                else:
                    self.optimizer.zero_grad()
                    parts = self._gradient(b, mb)
                    norm = nn.utils.clip_grad_norm_(p.parameters(), cfg.max_grad_norm)
                self.optimizer.step()
                if self.games > 1:
                    self.times.split("step")
                for k, v in parts.items():
                    sums[k] = sums.get(k, 0) + v
                if details is not None:
                    details.minibatch(norm, parts)
                count += 1
            if details is not None:
                details.epoch()
            self.times.lap()
        return sums, count, cfg.update_epochs, details

    def _shares(self, advantages, returns, of=None):
        """The length of the gradient of the policy's part of the loss, of the critic's and of both, before the shared limit (`max_grad_norm`), on
        decisions spread over the rollout, or over a game's at ``of``, all its environments among them, with the weights as they are before the update. While the teachers pull also "grad_pull", their part's with its weight; the other three are without it."""
        b, cfg, params, grads = self._batch(advantages, returns), self.cfg, [p for p in self.policy.parameters() if p.requires_grad], []
        whole = self.batch_size if of is None else len(of)
        n = min(self.minibatch_size, self.at_once, whole)
        mb = torch.arange(n, device=self.device) * (whole // n) if of is None else spread(of, self.n // self.games, n)
        try:
            for vf_coef in (cfg.vf_coef, 0.0):
                self.cfg = dataclasses.replace(cfg, vf_coef=vf_coef)
                self.optimizer.zero_grad()
                self._loss(b, mb, None)[0].backward()
                grads.append([torch.zeros_like(p) if p.grad is None else p.grad.clone() for p in params])
            if self.tlogits is not None:  # the policy's part again, with the teachers'
                self.optimizer.zero_grad()
                with self._pulled():
                    self._loss(b, mb, None)[0].backward()
                grads.append([torch.zeros_like(p) if p.grad is None else p.grad.clone() for p in params])
        finally:
            self.cfg = cfg
            self.optimizer.zero_grad()
        both, policy, *pulled = grads
        length = lambda g: torch.stack(torch._foreach_norm(g)).norm()  # noqa: E731
        lengths = [length(both), length(policy), length(torch._foreach_sub(both, policy)), *(length(torch._foreach_sub(x, policy)) for x in pulled)]
        return dict(zip(("grad_both", "grad_policy", "grad_critic", "grad_pull"), torch.stack(lengths).tolist()))


    def _angles(self, advantages, returns):
        """Cosines between gradients, before any cut, as {"<part>/<whose>": cosine}. Whose: "cross" for two games' (the mean of four pairs of pieces, and with more than two games of all pairs of games, which then also stand by themselves as "0-1", "0-2", ...); "0", "1", ... for two separate pieces of one game's own decisions,
        from every second of its environments and from the others, since pieces that share an environment would agree more than two games can: the reference, since noisy gradients of so many weights are nearly at right angles whatever the games are. All pieces are of one size, a game's share of a minibatch, however many games there are. Part: "all";
        "policy" (with the bonus) and "critic", each with its like; "critic-policy", one piece's critic with the other's policy; and "all" by `layers`. Draws nothing at random, changes no weight."""
        b, cfg, named = self._batch(advantages, returns), self.cfg, [(k, p) for k, p in self.policy.named_parameters() if p.requires_grad]
        params, n = [p for _, p in named], min(self.minibatch_size // self.games, self.at_once, len(self.of_game[0]) // 2)
        groups = {name: [i for i, (k, _) in enumerate(named) if layer(k) == name] for name in LAYERS}
        pieces = []
        try:
            for of in self.of_game:
                for at in (spread(of, self.n // self.games, n, k) for k in (0, 1)):
                    got = []
                    for vf_coef in (cfg.vf_coef, 0.0):
                        self.cfg = dataclasses.replace(cfg, vf_coef=vf_coef)
                        self.optimizer.zero_grad()
                        self._loss(b, at, None)[0].backward()
                        got.append([torch.zeros_like(p) if p.grad is None else p.grad.clone() for p in params])
                    both, policy = got
                    pieces.append({"all": both, "policy": policy, "critic": torch._foreach_sub(both, policy)})
        finally:
            self.cfg = cfg
            self.optimizer.zero_grad()

        def cos(x, y, only=None):
            x, y = (z if only is None else [z[i] for i in only] for z in (x, y))
            dot = lambda u, v: torch.stack([(p * q).sum() for p, q in zip(u, v)]).sum()  # noqa: E731
            return dot(x, y) / (dot(x, x) * dot(y, y)).sqrt().clamp(min=1e-20)

        between = {"%d-%d" % (i, j): [(2 * i + a, 2 * j + b) for a in (0, 1) for b in (0, 1)] for i, j in pairs(self.games)}
        groups_of = {"cross": [x for of in between.values() for x in of], **{str(g): [(2 * g, 2 * g + 1)] for g in range(self.games)}, **(between if self.games > 2 else {})}
        out = {}
        for whose, of in groups_of.items():
            mean = lambda f, of=of: torch.stack([f(pieces[i], pieces[j]) for i, j in of]).mean()  # noqa: E731
            for part in ("all", "policy", "critic"):
                out["%s/%s" % (part, whose)] = mean(lambda x, y, part=part: cos(x[part], y[part]))
            out["critic-policy/" + whose] = mean(lambda x, y: (cos(x["critic"], y["policy"]) + cos(x["policy"], y["critic"])) / 2)
            for name, only in groups.items():
                out["%s/%s" % (name, whose)] = mean(lambda x, y, only=only: cos(x["all"], y["all"], only))
        return dict(zip(out, torch.stack(list(out.values())).tolist()))


def pairs(games):
    """[(0, 1), (0, 2), ...]: every two of so many games."""
    return [(i, j) for i in range(games) for j in range(i + 1, games)]


LAYERS = ("pictures", "large", "outputs")
"""The network's parts: the layers on the pictures, the one large layer behind them, and the outputs of policy and critic."""


def spread(of, envs, n, half=None):
    """``n`` of a game's decisions ``of``, which lie step by step, ``envs`` environments wide: whole steps, evenly over the rollout. ``half``: 0 or 1, only from every second environment, or from the
    others; a game with one environment has its steps halved instead."""
    rows = of.reshape(-1, envs)
    if half is not None:
        rows = rows[:, half::2] if envs > 1 else rows[half::2]
    return rows[:: max(1, rows.numel() // n)].reshape(-1)[:n]


def layer(name):
    """The part (`LAYERS`) that a weight belongs to."""
    return "outputs" if not name.startswith("encoder.") else "large" if name.startswith("encoder.head.") else "pictures"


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


def explained(returns, values):
    """`gthrl.ppo.Trainer._update`'s explained variance, of a part of the rollout; nan where the returns don't differ."""
    var = float(returns.var())
    return 1 - float((returns - values).var()) / var if var else float("nan")
