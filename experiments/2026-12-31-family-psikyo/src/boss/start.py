"""A run that begins from a stored network (plan.md, "What comes along, and what doesn't"): which files, what of them is carried, and what must hold before the first frame. The network of a run from nothing with
the run's seed is built first; then the carried part is replaced by the file's. So what isn't carried is exactly a fresh agent's. Nothing else comes along: the optimizer begins empty, frames, iterations and the
learning rate at the beginning, and the random numbers are the seed's. A file holds weights, and the answers on some pictures by which its load is checked; there are no running means. Torch is imported by the
functions that need it. From 2026-12-31-far-rung's boss/start.py, which carried the encoder alone; here every weight comes along (`settings.ALL`), and `load` still takes what is carried as a required argument."""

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


GUNBIRD = "gunbird"
"""The one sort of file here: an agent trained on Gunbird alone, from nothing, by reward alone."""
_PROBE = "20c6d54d9d2e42ef720d9be51cec7620fad69675682fa55fd35e9356d22904ec"
_A, _B = "2026-12-25-color-timing", "2026-12-26-power-habit"
SOURCES = {
    "A1": Net(_A, "four-seed1", GUNBIRD, "20M-1cee0bcf.pt", "1cee0bcfcec14cae85235d8df8e0dffa", "bc391bad3c989078fbd28ea020c3b4649d5adf2ae0463867fb9d7dc9bb768b7c", _PROBE),
    "A2": Net(_A, "four-seed2", GUNBIRD, "20M-a1ac326e.pt", "a1ac326e41924cd599cdc4ce2bf3b15e", "121c928545b030c7097f7b30166c8373aa27d6aae786068f10f586077ba865b2", _PROBE),
    "B1": Net(_B, "free4-seed1", GUNBIRD, "20M-46a90da3.pt", "46a90da3a1654c69ab01017487d96b33", "6134e579f7da6a6e68881b8f274bd05fd5fbc21625f657a9a32f00a79101f6a6", _PROBE),
    "B2": Net(_B, "free4-seed2", GUNBIRD, "20M-19276743.pt", "1927674327ac4c0483124c7947e89c68", "14e55f03bebc0799527c3ee0fb19034169a413fa24301e41f03183fc00dc8a26", _PROBE),
    "C1": Net(_B, "levels4-seed1", GUNBIRD, "20M-473a38ee.pt", "473a38ee73d7494cb86555900c3e2532", "6b4275f9b446c9a99f8d013d0af3f9b3184f451e647965e958cdde2d478d5eed", _PROBE),
    "C2": Net(_B, "levels4-seed2", GUNBIRD, "20M-6e588c5a.pt", "6e588c5a505f48f196c438375920e1f4", "db4afda72415bd305f09a5350a60912145627a5658fe2405786f22c32757a781", _PROBE),
    "D1": Net(_B, "points4-seed1", GUNBIRD, "20M-08b3599d.pt", "08b3599d8f5949ef9faa88003231d8e3", "c331d816611ddf8df9b75f9213e5a8f53b1e8a31bc9c05b101e12aee8b76b24f", _PROBE),
    "D2": Net(_B, "points4-seed2", GUNBIRD, "20M-48c66d53.pt", "48c66d53cf9a40569ebeb31205b92e20", "89a63aaed38b893557d22200cb42c9fdd8249a362c4da61086ff112678b09a06", _PROBE),
}
"""The eight sources (plan.md, "Method"): the snapshot at 20M frames of eight Gunbird runs, each trained from nothing with a seed of its own. All were stored with the same pictures."""
KINDS = {"A": "no rule changed", "B": "the critic's limit off", "C": "the stronger shot half the time", "D": "paid by points"}
"""{the first letter of a source's name: how its Gunbird training differed}. Two sources a kind; the second range of the reading is over the kinds' means (`boss.marks`)."""
OTHERS = {}
"""Files of another sort that the checks on the real files would load too: none here, every source is of one sort."""
DRIFT_ON = "A1"
"""The source whose stored pictures, of Gunbird, every agent's drift is measured on (`boss.drift`)."""


def kind(key):
    return key[0]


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
