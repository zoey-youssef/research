"""The one network, the 2x2's `stack` (the IMPALA encoder on stacked pictures, no recurrent core), here on 4 pictures in colour in both arms, and the snapshots with their load check.
Imports torch: only the trainers and the evaluator's policy workers import it. From 2026-12-24-long-run."""

from __future__ import annotations

import hashlib
import os

import numpy as np
import torch
from gthrl.encoders import make_encoder
from gthrl.policy import ActorCritic, Head
from gthrun import resume

from . import settings

LOAD_TOL = 1e-4
"""The evaluator's logits must match the snapshot's CPU reference within this (max abs)."""


def make_policy(picture_hwc, mask, game_name):
    """An untrained policy on the CPU for `settings.PICTURES` pictures of ``picture_hwc`` ([H, W, C]), oldest first along channels."""
    h, w, c = picture_hwc
    encoder = make_encoder("impala", in_channels=settings.PICTURES * c, obs_hw=(h, w))
    return ActorCritic(encoder, recurrent_hidden=None, heads=[Head.of(game_name, mask)], core_norm=False)


def probe_batch(pictures, n):
    """The load check's fixed batch from [T, H, W, C] pictures a piece apart: ``n`` inputs, [n, 4 * C, H, W] uint8."""
    t, h, w, c = pictures.shape
    k = settings.PICTURES
    if t < n + k - 1:
        raise ValueError("the probe has %d pictures, under %d" % (t, n + k - 1))
    x = np.stack([pictures[i : i + k] for i in range(n)])  # [n, k, H, W, C]
    return torch.from_numpy(np.ascontiguousarray(x.transpose(0, 1, 4, 2, 3).reshape(n, k * c, h, w)))


def save_snapshot(path, policy, ctx, *, snapshot_id, arm, frames, nominal, device):
    """The policy's weights with its CPU logits on the fixed probe batch. Returns the training device's largest difference from them."""
    batch = probe_batch(np.load(ctx.path("probe.npy")), ctx.scale.probe_n)
    state, ref, gap = reference(policy, lambda: make_policy(ctx.picture_hwc, ctx.mask, "+".join(ctx.names)), batch, torch.device(device))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    resume.save_ckpt(path, {"policy": state, "ref_logits": ref, "snapshot_id": snapshot_id, "arm": arm, "frames": frames, "nominal": nominal})
    return gap


@torch.no_grad()
def logits(policy, batch, device):
    """The policy's logits on ``batch``, each item one step from the zero core state (as at an
    episode's start), on ``device``; returned on the CPU, float64."""
    n = batch.shape[0]
    x = batch.to(device)
    state = policy.initial_state(n, device)
    done = torch.zeros(n, device=device)
    game = torch.zeros(n, dtype=torch.long, device=device)
    out, _, _ = policy(x, state, done, game)
    return out.detach().cpu().double()  # in this order: MPS has no float64


def cpu_state(policy):
    return {k: v.detach().to("cpu", copy=True) for k, v in policy.state_dict().items()}


def reference(policy, make_cpu_policy, batch, device):
    """The snapshot's CPU reference logits (from a CPU copy of the weights) and, with no
    threshold, the largest difference of the training device's logits from them."""
    cpu = make_cpu_policy()
    state = cpu_state(policy)
    cpu.load_state_dict(state)
    cpu.eval()
    ref = logits(cpu, batch, torch.device("cpu"))
    was_training = policy.training
    policy.eval()
    dev = logits(policy, batch, device)
    policy.train(was_training)
    masked = ref > -1e8  # the masked actions' -1e9 are equal on both
    gap = float((dev - ref)[masked].abs().max())
    return state, ref, gap


def load_check(policy, batch, ref):
    """The evaluator's check: its CPU logits against the snapshot's reference. Returns the
    largest difference; raises past `LOAD_TOL`."""
    got = logits(policy, batch, torch.device("cpu"))
    gap = float((got - ref).abs().max())
    if not gap <= LOAD_TOL:
        raise LoadCheckFailed("the snapshot's logits differ from its CPU reference by %.3g (tolerance %g)" % (gap, LOAD_TOL))
    return gap


class LoadCheckFailed(RuntimeError):
    pass


def digest_all(x):
    """SHA-256 over nested dicts, lists, tensors, arrays and plain values: a learner's whole state."""
    h = hashlib.sha256()

    def walk(x):
        if isinstance(x, dict):
            for k in sorted(x, key=repr):
                h.update(b"k" + repr(k).encode())
                walk(x[k])
        elif isinstance(x, (list, tuple)):
            h.update(b"l%d" % len(x))
            for y in x:
                walk(y)
        elif hasattr(x, "detach") or hasattr(x, "tobytes") and hasattr(x, "shape"):
            a = x.detach().cpu().contiguous().numpy() if hasattr(x, "detach") else x
            h.update(("a%s%s" % (a.dtype, a.shape)).encode() + a.tobytes())
        else:
            h.update(b"v" + repr(x).encode())

    walk(x)
    return h.hexdigest()


def digest(state):
    """SHA-256 over a state dict's names and bits, to say that two networks are the same bit for bit."""
    h = hashlib.sha256()
    for name in sorted(state):
        h.update(name.encode())
        h.update(state[name].detach().cpu().contiguous().numpy().tobytes())
    return h.hexdigest()
