"""A run that begins from another game's trained network (plan.md, "The start"): which files, how they are loaded, and what must hold before the first frame. All weights come along, the critic's too. Nothing
else does: the optimizer begins empty, frames, iterations and the learning rate at the beginning, and the random numbers are the seed's, as in a run from scratch. The files hold nothing else to take: weights, and
the answers on some pictures by which a load is checked. There are no running means: the reward is divided by a fixed number, and advantages are scaled within a minibatch. Torch is imported by the trainers only."""

from __future__ import annotations

import dataclasses
import os

from . import progress, settings


@dataclasses.dataclass(frozen=True)
class Net:
    file: str
    snapshot_id: str
    sha256: str


@dataclasses.dataclass(frozen=True)
class Pair:
    """Agents that learn one game. ``fire``: `env.Spec`'s. ``nets``: {the run: the network it begins from}; here none, all begin from new weights (what follows is second-game's, and only its checks use it)."""

    learns: str
    fire: str
    nets: dict


HELD = "held"
PAIRS = {HELD: Pair("gunhed", settings.HELD, {})}
"""By name, which is in the names of the folders and files: here one group of `settings.AGENTS` agents."""
BUFFERS = {"masks"}
"""What the network holds besides its weights: which buttons are allowed. It is the new game's own, and no file has it."""


class Refused(RuntimeError):
    pass


def same_file(net):
    if not os.path.exists(net["path"]):
        raise Refused("%s isn't there" % net["path"])
    if progress.sha256(net["path"]) != net["sha256"]:
        raise Refused("%s isn't the file that the plan names" % net["path"])


def load(policy, net):
    """Gives ``policy``, on the CPU, the weights of the file: their digest. The file must be the one named, fit in every name and shape, and give the answers that are stored with it on its own game's pictures."""
    import numpy as np
    from gthrun import resume

    from . import model

    same_file(net)
    kept = resume.load_ckpt(net["path"])
    if kept["snapshot_id"] != net["snapshot_id"]:
        raise Refused("%s holds snapshot %s, not %s" % (net["path"], kept["snapshot_id"], net["snapshot_id"]))
    others = {n for n, _ in policy.named_buffers()} - BUFFERS
    if others:
        raise Refused("the network has more state than its weights: %s" % sorted(others))
    try:
        policy.load_state_dict(kept["policy"], strict=True)
    except RuntimeError as e:
        raise Refused("%s doesn't fit: %s" % (net["path"], e)) from e
    was = policy.training
    policy.eval()
    model.load_check(policy, model.probe_batch(np.load(net["probe"]), len(kept["ref_logits"])), kept["ref_logits"])
    policy.train(was)
    return model.digest(kept["policy"])


def wrong(tr, digest):
    """[what isn't as it must be] of a learner that is about to begin, on the device that trains. ``digest``: the file's weights."""
    from . import model

    adam = tr.optimizer.state_dict()["state"]
    ours, held = {id(p) for p in tr.policy.parameters()}, {id(p) for g in tr.optimizer.param_groups for p in g["params"]}
    return [w for w, bad in (
        ("its weights aren't the file's", model.digest(tr.policy.state_dict()) != digest), ("its optimizer isn't empty: %d weights have a past" % len(adam), bool(adam)),
        ("its optimizer steps other weights", ours != held), ("it begins at iteration %d, decision %d" % (tr.iteration, tr.global_step), bool(tr.iteration or tr.global_step)),
    ) if bad]


def begin(tr, digest):
    """Raises `Refused` unless all is as it must be."""
    found = wrong(tr, digest)
    if found:
        raise Refused("the start isn't clean: %s" % "; ".join(found))
