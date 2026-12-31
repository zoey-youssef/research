"""Beside measure 1, without a mark: the same index for the 32 channels of the third stage. A channel is switched off by setting each of its places to that place's mean over the measured game's pictures; the
layers after it are worked out again."""

from __future__ import annotations

import numpy as np
import torch

from . import data, measure, plan
from .instrument import name


@torch.no_grad()
def stage(policy, pictures, batch):
    """The third stage's output [n, C, h, w] on ``pictures`` ([n, H, W, C], uint8)."""
    seen = []
    hook = policy.encoder.trunk[2].register_forward_hook(lambda _m, _i, out: seen.append(out))
    try:
        for i in range(0, len(pictures), batch):
            policy.encoder(torch.from_numpy(np.ascontiguousarray(np.asarray(pictures[i : i + batch]).transpose(0, 3, 1, 2))))
    finally:
        hook.remove()
    return torch.cat(seen)


@torch.no_grad()
def after(policy, x, can):
    """The allowed actions' logits from the third stage's output ``x``."""
    return policy.actors[0](policy.encoder.head(policy.encoder.trunk[3:](x)))[:, can].double().numpy()


def damage(policy, x, can, off):
    """How far the odds move when the channels ``off`` are switched off on ``x``."""
    if not len(off):
        return 0.0
    y = x.clone()
    y[:, list(off)] = x[:, list(off)].mean(0, keepdim=True)
    return measure.distance(after(policy, x, can), after(policy, y, can))


def index(policy, stored, network, mask, batch, share=plan.FIFTH):
    """{pair: the index from a to b over the third stage's channels, ranked by their mean output on a's pictures to choose on; None when b's own do no damage}."""
    can = np.flatnonzero(mask)
    ranks = {g: measure.used(s.of(network)["channels"][s.even].astype(np.float64).mean(0)) for g, s in stored.items()}
    out, k = {}, None
    for b, s in stored.items():
        x = stage(policy, s.pictures(), batch)
        k = measure.count(x.shape[1], share)
        own = damage(policy, x, can, ranks[b][:k])
        for a in stored:
            if a != b:
                out[name(a, b)] = damage(policy, x, can, ranks[a][:k]) / own if own > 0 else None
    return out


def same(policy, stored, network, batch):
    """The largest difference between the last layer that step 2 stored for the kept pictures and the one worked out here from the third stage: the pictures and the outputs belong together, and the split is right."""
    worst = 0.0
    for s in stored.values():
        x = stage(policy, s.pictures(), batch)
        with torch.no_grad():
            last = policy.encoder.head(policy.encoder.trunk[3:](x)).numpy()
        worst = max(worst, float(np.abs(last - s.of(network)["last"][s.kept]).max()) if len(last) else 0.0)
    return worst
