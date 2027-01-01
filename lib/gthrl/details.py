"""What the update did, in more detail than its losses (README.md, "What the update did"): one line per iteration
in ``details.jsonl``. Everything here only reads the training, and draws nothing at random; the GPU's numbers join
the update's one synchronisation."""

from __future__ import annotations

import numpy as np
import torch
from torch import nn

from .encoders import _Residual

PHASES = (0, 250, 500, 1000, 2000, 4000)
"""Where the parts of a game begin, in agent steps since its start, for the value's error."""
DEAD_EVERY = 16
"""Iterations between two looks for dead units, which take a forward pass of their own."""
DEAD_OBS, DEAD_CHUNK = 256, 64


def relu_inputs(encoder):
    """[(name, module, whether its input (or its output) goes into a ReLU)] of an encoder's ReLUs."""
    out = []
    for name, m in encoder.named_modules():
        if isinstance(m, nn.ReLU):
            out.append((name, m, True))
        elif isinstance(m, _Residual):
            out += [(name + ".in", m, True), (name + ".conv0", m.conv0, False)]
    return out


@torch.no_grad()
def dead_units(encoder, obs, game=None):
    """({ReLU: units}, the number of dead ones as a tensor [ReLUs]): a unit, a channel of a feature map or a feature,
    is dead if its ReLU gives 0 everywhere for all of ``obs``. ``game``: each observation's, for an encoder that is told it."""
    sites, alive, hooks = relu_inputs(encoder), {}, []

    def see(name, x):
        on = (x > 0).transpose(0, 1).flatten(1).any(1)
        alive[name] = on if name not in alive else alive[name] | on

    try:
        for name, m, takes in sites:
            if takes:
                hooks.append(m.register_forward_pre_hook(lambda _, args, name=name: see(name, args[0])))
            else:
                hooks.append(m.register_forward_hook(lambda _, args, out, name=name: see(name, out)))
        for i in range(0, len(obs), DEAD_CHUNK):
            encoder(*(x[i : i + DEAD_CHUNK] for x in (obs, game) if x is not None))
    finally:
        for h in hooks:
            h.remove()
    return {k: len(v) for k, v in alive.items()}, torch.stack([(~v).sum() for v in alive.values()]).float()


class Details:
    """One update's: made before it, told of each minibatch, then `tensors` go with the update's own numbers to the CPU
    and `rows` reads them there."""

    def __init__(self, trainer, before):
        self.tr, self.before = trainer, before
        self.named = [(k, p) for k, p in trainer.policy.named_parameters() if p.requires_grad]
        with torch.no_grad():
            torch._foreach_copy_(before, [p for _, p in self.named])
        self.minibatches, self.per_epoch = [], []

    def minibatch(self, norm, parts):
        self.minibatches.append(torch.stack([norm.detach().to(self.tr.device), parts["approx_kl"], parts["clipfrac"]]))

    def epoch(self):
        self.per_epoch.append(len(self.minibatches) - sum(self.per_epoch))

    @torch.no_grad()
    def tensors(self, advantages, returns):
        """Flat float32 tensors, in the order `rows` takes them apart."""
        tr, params = self.tr, [p for _, p in self.named]
        out = [
            torch.stack(self.minibatches).flatten(), torch.stack(torch._foreach_norm(params)),
            torch.stack(torch._foreach_norm(torch._foreach_sub(params, self.before))),
            advantages.flatten(), returns.flatten(), tr.values.flatten(),
        ]
        self.units = {}
        encoder = getattr(tr.policy, "encoder", None)
        if tr.iteration % DEAD_EVERY == 0 and encoder is not None and relu_inputs(encoder):
            n, total = min(DEAD_OBS, tr.batch_size), tr.batch_size
            i = torch.arange(n, device=tr.device)
            # Spread over the rollout's steps and, by the second part, over its environments.
            at = i * total // n + i * 7919 % (total // n)
            self.units, dead = dead_units(encoder, tr.obs[at // tr.n, at % tr.n], tr.game[at % tr.n] if getattr(encoder, "takes_game", False) else None)
            out.append(dead)
        self.sizes = [len(x) for x in out]
        return out

    def rows(self, flat):
        """(numbers for the iteration's log, the line's fields) from `tensors` on the CPU, one after another."""
        tr = self.tr
        parts = np.split(np.asarray(flat, np.float64), np.cumsum(self.sizes)[:-1])
        (norm, kl, clip), weights, updates, adv, ret, values = parts[0].reshape(-1, 3).T, *parts[1:6]
        starts = np.cumsum([0, *self.per_epoch[:-1]])
        epochs = lambda x: (np.add.reduceat(x, starts) / self.per_epoch).tolist()  # noqa: E731
        names = [k for k, _ in self.named]
        logged = {
            "grad_norm": float(norm.mean()), "grad_norm_max": float(norm.max()), "grad_clipped": float((norm > tr.cfg.max_grad_norm).mean()),
            "adv_mean": float(adv.mean()), "adv_std": float(adv.std()),
        }
        lines = {
            "epochs": {"approx_kl": epochs(kl), "clipfrac": epochs(clip), "grad_norm": epochs(norm)},
            "advantage": dict(zip(("min", "p5", "p50", "p95", "max"), np.percentile(adv, (0, 5, 50, 95, 100)).tolist())) if np.isfinite(adv).all() else None,
            "actions": action_counts(tr.taken, tr.game_np), "value_error": value_errors(tr.game_steps, tr.game_np, values.reshape(-1, tr.n), ret.reshape(-1, tr.n)),
            "weight_norm": dict(zip(names, weights.tolist())), "update_norm": dict(zip(names, updates.tolist())),
        }
        if self.units:
            lines["dead_units"] = {k: {"dead": int(d), "of": n} for (k, n), d in zip(self.units.items(), parts[6])}
        return logged, lines


def action_counts(taken, game_of_env):
    """{head: {action: times chosen}} of a rollout's actions [T, N], those never chosen left out."""
    out = {}
    for g in np.unique(game_of_env):
        counts = np.bincount(taken[:, game_of_env == g].ravel())
        out[int(g)] = {int(a): int(counts[a]) for a in np.flatnonzero(counts)}
    return out


def value_errors(game_steps, game_of_env, values, returns):
    """{head: [{"from", "steps", "mse", "return_var"}]}: the rollout's value error by how far into its game each step is
    (``game_steps`` [T, N]), a part per entry of `PHASES` that has steps. 1 - mse / return_var compares it with
    a constant guess for that part."""
    out, part = {}, np.searchsorted(PHASES, game_steps, side="right") - 1
    for g in np.unique(game_of_env):
        out[int(g)] = rows = []
        for k, start in enumerate(PHASES):
            here = (part == k) & (game_of_env == g)
            if here.any():
                rows.append({"from": start, "steps": int(here.sum()), "mse": float(((values - returns)[here] ** 2).mean()), "return_var": float(returns[here].var())})
    return out
