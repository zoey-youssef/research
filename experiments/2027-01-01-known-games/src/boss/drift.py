"""How far a network's encoder has moved from where it began (plan.md, "The encoder's drift"): on a fixed set of stored pictures of the sources' games, 1 minus the cosine between the large layer's features now
and at the run's start, as the mean over the pictures. For a run that begins from a stored network the start is the file's encoder; for one from nothing it is its own first network, which is the yardstick. It is
measured on a spare network on the CPU, so that the kernels of the device that trains have no part in it, and it takes no random number from the training."""

from __future__ import annotations

import os

import numpy as np
import torch

from . import model, progress

START = "drift-start.npy"
"""In a run's folder: the features that its first network gives on the pictures."""
LOG = "drift.jsonl"


class Refused(RuntimeError):
    pass


def pictures(given, n):
    """The batch of ``n`` inputs from the pictures that ``given`` names: {"path", "sha256"}. Raises `Refused` unless the file is the one named."""
    if not os.path.exists(given["path"]) or progress.sha256(given["path"]) != given["sha256"]:
        raise Refused("%s isn't there, or isn't the set of pictures that the drift is measured on" % given["path"])
    return model.probe_batch(np.load(given["path"]), n)


@torch.no_grad()
def features(policy, make, batch):
    """The large layer's features of ``policy``'s weights on ``batch``, worked out on the CPU by a network that ``make`` gives, of the same shape: float64, [n, features]. Making that network takes random
    numbers of the CPU's, which are put back: the training's are as they were."""
    dice = torch.get_rng_state()
    spare = make()
    torch.set_rng_state(dice)
    spare.load_state_dict(model.cpu_state(policy))
    spare.eval()
    return spare.encoder(batch).detach().to(torch.float64)


def distance(now, then):
    """{"drift": the mean over the pictures of 1 minus the cosine of their features now and then, "length": the mean length of the features now over then}."""
    cos = torch.nn.functional.cosine_similarity(now, then, dim=1, eps=1e-12)
    return {"drift": float((1.0 - cos).mean()), "length": float(now.norm(dim=1).mean() / then.norm(dim=1).mean())}


def due(marks, since, now):
    """The marks (frames) that lie in (since, now]: each is measured at the first iteration that ends at or after it."""
    return [m for m in marks if since < m <= now]
