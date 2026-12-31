"""A run that begins from a stored network (plan.md, "What comes along, and what doesn't"): which files, what of them is carried, and what must hold before the first frame. The network of a run from nothing with
the run's seed is built first; then the carried part is replaced by the file's. So what isn't carried is exactly a fresh agent's. Nothing else comes along: the optimizer begins empty, frames, iterations and the
learning rate at the beginning, and the random numbers are the seed's. A file holds weights, and the answers on some pictures by which its load is checked; there are no running means. Torch is imported by the
functions that need it. From 2026-12-28-second-game's boss/start.py, which carried every weight."""

from __future__ import annotations

import dataclasses
import os

from . import progress

ENCODER, ALL = "encoder", "all"
CARRY = (ENCODER, ALL)
"""What of a file is carried: the encoder alone (picture layers and the large layer; the action layer and the value layer are new, as a run from nothing makes them), or every weight. There is no default:
whoever begins a run says which."""
PREFIX = "encoder."
"""The names of the encoder's weights in a network's state."""


@dataclasses.dataclass(frozen=True)
class Net:
    """A stored network: the experiment that trained it and its run there, what its games were, its file with the snapshot it holds and the file's SHA-256, and the SHA-256 of the pictures its answers are stored on."""

    trained_by: str
    run: str
    sort: str
    file: str
    snapshot_id: str
    sha256: str
    probe_sha256: str


TWO_GAMES, ONE_GAME, TEACHER = "two games", "one game", "teacher"
"""The sorts of file: a network of two games, an agent trained on one game alone, and a teacher, trained on one game by older code."""
_PROBE = "5901f3f2f93d8f75cf30b501b8b5322a65fe64812fb84cc1aff072a17ada827e"
SOURCES = {
    "taught-1": Net("2026-12-28-two-games-pull-stays", "four-seed1", TWO_GAMES, "40M-3384701d.pt", "3384701d71524e4496b9ac3e04b0e2e2", "8d80377ed37ceade1f912f9227d8019d9615aa23971216d0edbcef92465dc71d", _PROBE),
    "taught-2": Net("2026-12-28-two-games-pull-stays", "four-seed2", TWO_GAMES, "40M-c6bfd893.pt", "c6bfd893e16d43558fb4bc46ae9853b4", "e82c6b4a860c2c6731d436d05e566f7bf26f7750a1a2ffdb101ec7e7e7381be7", _PROBE),
    "untaught-1": Net("2026-12-27-two-games", "four-seed1", TWO_GAMES, "40M-41fb9d3c.pt", "41fb9d3ce9f04befb621f5acab831a6b", "f2a0ceda8b238fe290f509c1e44a7251cb70eb4a54314052c55857575a4cb41f", _PROBE),
    "untaught-2": Net("2026-12-27-two-games", "four-seed2", TWO_GAMES, "40M-ddea7115.pt", "ddea711508dd4c2c965bee2bee301ac0", "94f03bda9f74ae2f3ab46bd1e3a9d0674795b457343a7a576a924396b02fe063", _PROBE),
}
"""The four sources (plan.md, "The sides"): snapshot 40M of each run, which is 20M frames of each of its two games."""
OTHERS = {
    "alone": Net("2026-12-28-batsugun-alone", "four-seed1", ONE_GAME, "10M-09c8194f.pt", "09c8194fd7f54e1b8e800a7b30f4b238", "bf94a60feaa371cda3bf10e66ad79a54e398523ba2dbe8f54d659b4001a27d60", "5e7a96262b869b27ef0b3dfc52a2744cf025e73ff2df882693283fc321e948ef"),
    "teacher": Net("2026-12-25-color-timing", "four-seed1", TEACHER, "80M-325d6b27.pt", "325d6b27251f46598728ff0d259c936b", "287034dd4b9be4ba86038beed1e794faa6c3645b11a8be2eface4ccceac3d04c", "20c6d54d9d2e42ef720d9be51cec7620fad69675682fa55fd35e9356d22904ec"),
}
"""One real file of each other sort, which nothing here trains from: the family test's sources are of these sorts, and the checks on the real files load one of each (plan.md, "Checks before the training")."""
DRIFT_ON = "taught-1"
"""The source whose stored pictures, of Gunbird and Gunhed, every agent's drift is measured on (`boss.drift`). All four sources were stored with the same pictures."""


class Refused(RuntimeError):
    pass


def given(folder, key, nets=None):
    """{"key", "path", "sha256", "snapshot_id", "probe", "probe_sha256", "sort"} of the stored network ``key``, whose file and pictures lie in ``folder``/``key``. Only read. Raises `Refused` unless both are there and are the ones named."""
    net = (nets or {**SOURCES, **OTHERS})[key]
    at = os.path.join(folder, key)
    out = {"key": key, "path": os.path.join(at, net.file), "sha256": net.sha256, "snapshot_id": net.snapshot_id, "probe": os.path.join(at, "probe.npy"), "probe_sha256": net.probe_sha256, "sort": net.sort}
    same_file(out)
    return out


def same_file(net):
    for path, want, what in ((net["path"], net["sha256"], "file"), (net["probe"], net["probe_sha256"], "pictures")):
        if not os.path.exists(path):
            raise Refused("%s isn't there" % path)
        if progress.sha256(path) != want:
            raise Refused("%s isn't the %s that the plan names" % (path, what))


def carried(names, carry):
    """The names of ``names`` that come along with ``carry``."""
    if carry not in CARRY:
        raise Refused("what is carried must be one of %s, not %r" % (", ".join(CARRY), carry))
    return sorted(n for n in names if carry == ALL or n.startswith(PREFIX))


def load(policy, net, carry):
    """Gives ``policy``, a new network on the CPU, the part ``carry`` of the file's weights. Returns {"key", "carry", "carried": the digest of that part, "new": the digest of the rest of ``policy``, which stays as it
    was, "left": the digest of the file's part that isn't carried, "tensors": how many came along}. The file must be the one named, fit a network like ``policy`` in every name and shape, and give the answers that
    are stored with it on its own pictures, as a whole: only then is a part of it taken."""
    import copy

    import numpy as np
    from gthrun import resume

    from . import model

    names = carried(policy.state_dict(), carry)
    same_file(net)
    kept = resume.load_ckpt(net["path"])
    if kept.get("snapshot_id") != net["snapshot_id"]:
        raise Refused("%s holds snapshot %s, not %s" % (net["path"], kept.get("snapshot_id"), net["snapshot_id"]))
    others = {n for n, _ in policy.named_buffers()} - BUFFERS
    if others:
        raise Refused("the network has more state than its weights: %s" % sorted(others))
    if not any(n.startswith(PREFIX) for n in kept["policy"]):
        raise Refused("%s has no encoder" % net["path"])
    whole = copy.deepcopy(policy)
    try:
        whole.load_state_dict(kept["policy"], strict=True)
    except RuntimeError as e:
        raise Refused("%s doesn't fit: %s" % (net["path"], e)) from e
    whole.eval()
    model.load_check(whole, model.probe_batch(np.load(net["probe"]), len(kept["ref_logits"])), kept["ref_logits"])
    state = policy.state_dict()
    rest = sorted(set(state) - set(names))
    new = model.digest({n: state[n] for n in rest})
    policy.load_state_dict({**state, **{n: kept["policy"][n] for n in names}}, strict=True)
    return {"key": net.get("key"), "carry": carry, "carried": model.digest({n: kept["policy"][n] for n in names}), "new": new, "left": model.digest({n: kept["policy"][n] for n in rest}), "tensors": len(names)}


BUFFERS = {"masks"}
"""What the network holds besides its weights: which buttons are allowed. It is the new game's own, and no file has it."""


def parts(policy, carry):
    """(the digest of the part of ``policy`` that ``carry`` names, the digest of the rest), wherever the network is."""
    from . import model

    state = policy.state_dict()
    names = carried(state, carry)
    return model.digest({n: state[n] for n in names}), model.digest({n: state[n] for n in set(state) - set(names)})


def differences(policy, net, carry):
    """How many numbers of the carried part of ``policy``, wherever it is, differ from the file's: `carried_differences` in plan.md."""
    from gthrun import resume

    kept, state = resume.load_ckpt(net["path"])["policy"], policy.state_dict()
    return sum(int((state[n].detach().cpu() != kept[n]).sum()) for n in carried(state, carry))


def wrong(tr, got):
    """[what isn't as it must be] of a learner that is about to begin, on the device that trains. ``got``: `load`'s."""
    there, rest = parts(tr.policy, got["carry"])
    adam = tr.optimizer.state_dict()["state"]
    ours, held = {id(p) for p in tr.policy.parameters()}, {id(p) for g in tr.optimizer.param_groups for p in g["params"]}
    return [w for w, bad in (
        ("its carried weights aren't the file's", there != got["carried"]), ("its new layers aren't those of a run from nothing", rest != got["new"]),
        ("its new layers are the file's", got["carry"] != ALL and rest == got["left"]), ("its optimizer isn't empty: %d weights have a past" % len(adam), bool(adam)),
        ("its optimizer steps other weights", ours != held), ("it begins at iteration %d, decision %d" % (tr.iteration, tr.global_step), bool(tr.iteration or tr.global_step)),
    ) if bad]


def begin(tr, got):
    """Raises `Refused` unless all is as it must be."""
    found = wrong(tr, got)
    if found:
        raise Refused("the start isn't clean: %s" % "; ".join(found))
