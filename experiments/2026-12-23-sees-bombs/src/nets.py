"""The agents: their outputs, the encoder's stages and the gradients, on the CPU."""

from __future__ import annotations

import hashlib
import os

import numpy as np
import torch

import pictures as P

BATCH = 64
STAGES = ("picture", "stage 1", "stage 2", "stage 3", "256 features")
UNTRAINED_SEED = 2
UNTRAINED_DIGEST = "11fd7ba18f71c67449da512fb3ce188b40ba959b3a0da6c6fbb1f5b90548b3d1"
"""2026-12-22-boss-practice's untrained-2."""
FILES = {
    "C-seed1": ("agents", "C-seed1/checkpoint.pt"), "LR-seed1": ("agents", "LR-seed1/checkpoint.pt"),
    "later+pull-pair1": ("trained", "later+pull-pair1/snapshots"), "later+pull-pair2": ("trained", "later+pull-pair2/snapshots"), "later-pair1": ("trained", "later-pair1/snapshots"),
}
UNTRAINED = "untrained-2"


def make():
    from gthrl.encoders import make_encoder
    from gthrl.policy import ActorCritic, Head

    return ActorCritic(make_encoder("impala", in_channels=P.STACK, obs_hw=(P.H, P.W)), recurrent_hidden=None, heads=[Head.of("gunbird", P.MASK)], core_norm=False).eval()


def untrained(seed=UNTRAINED_SEED):
    torch.manual_seed(seed)
    return make()


def digest(state):
    h = hashlib.sha256()
    for name in sorted(state):
        h.update(name.encode())
        h.update(state[name].detach().cpu().contiguous().numpy().tobytes())
    return h.hexdigest()


def load(folders):
    """({name: policy}, {name: what it is}). ``folders``: {"agents", "trained"}."""
    from gthrun import resume

    out, about = {}, {}
    for name, (where, rel) in FILES.items():
        path = os.path.join(folders[where], rel)
        if os.path.isdir(path):
            (one,) = [f for f in os.listdir(path) if f.endswith(".pt")]
            path = os.path.join(path, one)
        out[name] = make()
        out[name].load_state_dict(resume.load_ckpt(path)["policy"])
        with open(path, "rb") as f:
            about[name] = "SHA-256 " + hashlib.sha256(f.read()).hexdigest()
    out[UNTRAINED] = untrained()
    if digest(out[UNTRAINED].state_dict()) != UNTRAINED_DIGEST:
        raise ValueError("%s doesn't have the recorded weights" % UNTRAINED)
    about[UNTRAINED] = "torch seed %d, weights %s" % (UNTRAINED_SEED, UNTRAINED_DIGEST)
    return out, about


def odds(logits):
    """The bomb action's log-odds."""
    bomb, ok = torch.from_numpy(P.BOMB), torch.from_numpy(P.MASK)
    return torch.logsumexp(logits[:, bomb], 1) - torch.logsumexp(logits[:, ok & ~bomb], 1)


def run(policy, x):
    logits, value, _ = policy(x, None, torch.zeros(len(x)), torch.zeros(len(x), dtype=torch.long))
    return logits, value


@torch.no_grad()
def outputs(policy, stacks):
    """{"p": the bomb action's chance, "z": its log-odds, "v": the value, "all": every action's chance} of uint8 [n, 4, H, W]."""
    parts = []
    for i in range(0, len(stacks), BATCH):
        logits, v = run(policy, torch.from_numpy(stacks[i : i + BATCH]))
        z = odds(logits.double())
        parts.append((torch.sigmoid(z).numpy(), z.numpy(), v.double().numpy(), torch.softmax(logits.double(), 1).numpy()))
    return dict(zip(("p", "z", "v", "all"), (np.concatenate(x) for x in zip(*parts))))


@torch.no_grad()
def activations(policy, stacks, stage):
    """float32 [n, d] at one of `STAGES`."""
    out = []
    for i in range(0, len(stacks), BATCH):
        x = torch.from_numpy(stacks[i : i + BATCH]).float() / 255
        k = STAGES.index(stage)
        for layer in list(policy.encoder.trunk)[: min(k, 3)]:
            x = layer(x)
        if k == 4:
            x = policy.encoder.head(policy.encoder.trunk[3:](x))
        out.append(x.flatten(1).numpy())
    return np.concatenate(out)


def products(x, chunk=8192):
    """The rows' inner products in float64."""
    K = np.zeros((len(x), len(x)))
    for i in range(0, x.shape[1], chunk):
        part = x[:, i : i + chunk].astype(np.float64)
        K += part @ part.T
    return K


def gradients(policy, stacks):
    """{"bomb", "value"}: |d output / d input| summed over the four pictures, float32 [n, H, W]."""
    out = {"bomb": [], "value": []}
    for i in range(0, len(stacks), BATCH):
        x = torch.from_numpy(stacks[i : i + BATCH]).float().requires_grad_(True)
        logits, v = run(policy, x)
        for name, y in (("bomb", odds(logits)), ("value", v)):
            (g,) = torch.autograd.grad(y.sum(), x, retain_graph=name == "bomb")
            out[name].append(g.abs().sum(1).numpy())
    return {k: np.concatenate(v) for k, v in out.items()}
