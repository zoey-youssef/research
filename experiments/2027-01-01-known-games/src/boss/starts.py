"""Checks of the start from a stored network (`boss.start`) on the device that trains, which the device checks run (`boss.device.run`), and the same on the real stored files (`real`). Each begins a learner as
`boss.trainer` does: the network of a run from nothing on the CPU, the carried part replaced there, then to the device, then the seed again."""

from __future__ import annotations

import os
import tempfile

import numpy as np
import torch
from gthrl import device as devices
from gthrun import entry, resume

from . import device as D
from . import drift, model, progress, settings, start

ARM = settings.FOUR


def refused(f, words, kind=start.Refused):
    try:
        f()
    except kind as e:
        assert words in str(e), "refused for another reason: %s" % e
        return
    raise AssertionError("not refused: %s" % words)


def fresh(hw):
    return model.make_policy((*hw, 3), (True,) * 8, "toy")


def stored(device, tmp, seed=3, iterations=2):
    """A made-up stored network: a learner of another seed that trained a little, saved as a snapshot is, with the pictures that its answers are on. Returns (its learner, `start.given`'s dict of its file,
    its weights, its answers, a function that saves a file like it with something changed)."""
    hw = D.picture(device)
    old = D.make(device, seed, lambda row: None, arm=ARM, games=[D._Game(hw, ARM), D._Game(hw, ARM)], measure=False)
    old.train(until_step=iterations * old.batch_size)
    pictures = np.random.default_rng(1).integers(0, 255, (settings.PICTURES + 3, *hw, 3), dtype=np.uint8)
    probe = os.path.join(tmp, "probe.npy")
    if not os.path.exists(probe):
        np.save(probe, pictures)
    state, answers, _ = model.reference(old.policy, lambda: fresh(hw), model.probe_batch(pictures, 4), device)

    def file(name, weights=state, said=answers, holds="a"):
        path = os.path.join(tmp, name)
        resume.save_ckpt(path, {"policy": weights, "ref_logits": said, "snapshot_id": holds})
        return {"key": name, "path": path, "sha256": progress.sha256(path), "snapshot_id": "a", "probe": probe, "probe_sha256": progress.sha256(probe), "sort": "made up"}

    return old, file("good-%d.pt" % seed), state, answers, file


def begun(device, seed, net, carry, log=None, **more):
    """(a learner that begins from ``net`` with ``carry``, `start.load`'s)."""
    hw, got = D.picture(device), []
    tr = D.make(device, seed, log or (lambda row: None), arm=ARM, games=[D._Game(hw, ARM), D._Game(hw, ARM)], begin=lambda policy: got.append(start.load(policy, net, carry)), measure=False, **more)
    return tr, got[0]


def begins(device):
    """With either choice of what is carried: the carried weights are the file's bit for bit on the device that trains, the rest is that of a run from nothing with the same seed, bit for bit, nothing else of the
    file comes along, the random numbers are those of a run from nothing, and every other start is refused. What is carried has no default."""
    hw = D.picture(device)
    random = lambda: model.digest_all([resume.rng_state(), devices.rng_state(device)])  # noqa: E731
    with tempfile.TemporaryDirectory() as tmp:
        old, net, state, _, file = stored(device, tmp)
        plain = D.make(device, 7, lambda row: None, arm=ARM, games=[D._Game(hw, ARM), D._Game(hw, ARM)], begin=lambda policy: None, measure=False)
        dice, new = random(), plain.policy.state_dict()
        heads = sorted(k for k in state if not k.startswith(start.PREFIX))
        assert heads == ["actors.0.bias", "actors.0.weight", "critics.0.bias", "critics.0.weight"] and len(state) - len(heads) == len(start.carried(state, start.ENCODER)) > 4, heads
        for carry in start.CARRY:
            rows = []
            tr, got = begun(device, 7, net, carry, rows.append)
            assert random() == dice, "the start with %s took random numbers" % carry
            mine, names = tr.policy.state_dict(), start.carried(state, carry)
            assert got["tensors"] == len(names) == (len(state) if carry == start.ALL else len(state) - 4)
            assert start.differences(tr.policy, net, carry) == 0 and all(torch.equal(mine[k].cpu(), state[k]) for k in names), "the carried weights aren't the file's"
            assert all(torch.equal(mine[k], new[k]) for k in state if k not in names), "what isn't carried isn't a run from nothing's"
            if carry == start.ENCODER:
                assert all(not torch.equal(mine[k].cpu(), state[k]) for k in heads if k.endswith("weight")), "the file's action or value layer came along"
                assert got["new"] == start.parts(plain.policy, carry)[1] != got["left"] and D.whole(tr) not in (D.whole(old), D.whole(plain))
            else:
                assert D.whole(tr) == D.whole(old) == got["carried"] != D.whole(plain)
            assert start.wrong(tr, got) == [] and start.wrong(plain, got)[0] == "its carried weights aren't the file's", start.wrong(tr, got)
            start.begin(tr, got)
            # Faults, each noticed by itself: one bit of each tensor, an optimizer with a past, counters that aren't 0, an optimizer over other weights.
            for name, p in tr.policy.named_parameters():
                D.flip(p)
                assert start.wrong(tr, got) == ["its carried weights aren't the file's" if name in names else "its new layers aren't those of a run from nothing"], "a changed bit of %s isn't noticed" % name
                assert start.differences(tr.policy, net, carry) == (name in names)
                D.flip(p)
            tr.global_step = 4
            assert len(start.wrong(tr, got)) == 1
            tr.global_step, groups = 0, tr.optimizer.param_groups[0]["params"]
            tr.optimizer.param_groups[0]["params"] = groups[:-1]
            assert start.wrong(tr, got) == ["its optimizer steps other weights"]
            tr.optimizer.param_groups[0]["params"] = groups
            assert start.wrong(tr, got) == []
            if carry == start.ENCODER:  # the file's own layers where new ones belong
                with torch.no_grad():
                    for k in heads:
                        mine[k].copy_(state[k])
                assert start.wrong(tr, got) == ["its new layers aren't those of a run from nothing", "its new layers are the file's"], start.wrong(tr, got)
                with torch.no_grad():
                    for k in heads:
                        mine[k].copy_(new[k])
                assert start.wrong(tr, got) == []
            warm, _ = begun(device, 7, net, carry)
            warm.train(until_step=warm.batch_size)
            warm.policy.load_state_dict({**warm.policy.state_dict(), **{k: state[k].to(device) for k in names}})
            warm.iteration = warm.global_step = 0
            refused(lambda warm=warm, got=got: start.begin(warm, got), "its optimizer isn't empty")
            # It learns from there, at the first rate of the line, and every layer moves: nothing is frozen.
            was = {k: v.clone() for k, v in mine.items()}
            tr.train(until_step=2 * tr.batch_size)
            assert rows[0]["lr"] == settings.RATE and rows[0]["iteration"] == 1 and all(np.isfinite(r["entropy"]) for r in rows)
            assert all(not torch.equal(v, was[k]) for k, v in tr.policy.state_dict().items()), "a layer didn't learn"
        # Files that aren't the one, and a choice that isn't made.
        load = lambda n, carry=start.ENCODER: (lambda: start.load(fresh(hw), n, carry))  # noqa: E731
        name = "actors.0.weight"
        refused(load(net, None), "what is carried must be one of")
        refused(load(net, "head"), "what is carried must be one of")
        try:
            start.load(fresh(hw), net)
            raise AssertionError("what is carried has a default")
        except TypeError:
            pass
        refused(load({**net, "sha256": "0" * 64}), "isn't the file that the plan names")
        refused(load({**net, "probe_sha256": "0" * 64}), "isn't the pictures that the plan names")
        refused(load({**net, "path": net["path"] + "x"}), "isn't there")
        refused(load(file("other.pt", holds="b")), "holds snapshot b")
        refused(load(file("less.pt", {k: v for k, v in state.items() if k != name})), "doesn't fit")
        refused(load(file("more.pt", {**state, "mean_return": torch.zeros(1)})), "doesn't fit")
        refused(load(file("shape.pt", {**state, name: state[name][:-1]})), "doesn't fit")
        refused(load(file("heads.pt", {k: v for k, v in state.items() if not k.startswith(start.PREFIX)})), "has no encoder")
        # A file whose whole network doesn't give its stored answers is refused even when only its encoder is asked for, whichever part is spoilt.
        refused(load(file("answers.pt", {**state, name: state[name] + 1.0})), "logits differ", model.LoadCheckFailed)
        first = start.carried(state, start.ENCODER)[0]
        refused(load(file("encoder.pt", {**state, first: state[first] + 1.0})), "logits differ", model.LoadCheckFailed)
        odd = fresh(hw)
        odd.register_buffer("mean_return", torch.zeros(1), persistent=False)
        refused(lambda: start.load(odd, net, start.ENCODER), "more state than its weights")
    return "a start with the file's encoder and new action and value layers, and one with every weight: the carried part bit for bit, the rest a run from nothing's, 13 other starts refused"


def goes_on(device):
    """A run that began from a stored network is saved, loaded into a new learner that begins as a run from nothing does, and goes on as the one that stayed: past its first checkpoint the checkpoint has
    everything, and the file isn't read again (`boss.trainer`)."""
    hw = D.picture(device)
    with tempfile.TemporaryDirectory() as tmp:
        _, net, _, _, _ = stored(device, tmp)
        stays, loaded, path = [], [], os.path.join(tmp, "ckpt.pt")
        a, _ = begun(device, 7, net, start.ALL, stays.append)  # as this plan's source runs begin: with every weight
        a.train(until_step=2 * a.batch_size)
        a.save(path)
        was = D.whole(a)
        a.train(until_step=5 * a.batch_size)
        b = D.make(device, 7, loaded.append, arm=ARM, games=[D._Game(hw, ARM), D._Game(hw, ARM)], measure=False)
        b.load(path)
        assert D.whole(b) == was, "a loaded learner has other weights"
        b.train(until_step=5 * b.batch_size)
        x, y = ([[r.get(k) for k in D.KEYS] for r in rows] for rows in (stays[2:], loaded))
        same, far = x == y and D.whole(a) == D.whole(b), D.farthest(a, b)
        assert len(x) == len(y) == 3 and (same or device.type != "cpu"), "the loaded run isn't the one that went on: %s, %s" % (x, y)
        assert far <= 1e-4 and all(p[:4] == q[:4] for p, q in zip(x, y)), "after a load the weights differ by %g" % far
    return "a run from a stored network goes on from its checkpoint as the one that stayed: %s" % ("bit for bit" if same else "within %.2g" % far)


def passes(device):
    """A run in passes against one that stays (plan.md, "New games at every 5M mark"): both leave and enter the training loop at every mark, here after 2, 4 and 6 iterations; the one in passes is also saved
    at each mark and loaded into a new learner, as a later pass's process does. The same rows and the same whole state: to the bit on the processor, and on a card within the line of `goes_on`."""
    hw = D.picture(device)
    with tempfile.TemporaryDirectory() as tmp:
        _, net, _, _, _ = stored(device, tmp)
        stays, parts, path = [], [], os.path.join(tmp, "pass.pt")
        a, _ = begun(device, 7, net, start.ALL, stays.append)  # the one that stays, to its end, before the other begins: a learner is made with the seed's random numbers
        for mark in (2, 4, 6):
            a.train(until_step=mark * a.batch_size)
        whole = D.whole(a)
        b, _ = begun(device, 7, net, start.ALL, parts.append)
        for mark in (2, 4, 6):
            b.train(until_step=mark * b.batch_size)
            b.save(path)
            was, last = D.whole(b), b
            b = D.make(device, 7, parts.append, arm=ARM, games=[D._Game(hw, ARM), D._Game(hw, ARM)], measure=False)
            b.load(path)
            assert D.whole(b) == was, "a pass begins with other weights than the last one ended with"
        x, y = ([[r.get(k) for k in D.KEYS] for r in rows] for rows in (stays, parts))
        same, far = x == y and whole == D.whole(b), D.farthest(a, b)
        del last
        assert len(x) == len(y) == 6 and (same or device.type != "cpu"), "the run in passes isn't the one that stayed: %s" % [(i, D.KEYS[j], p[j], q[j]) for i, (p, q) in enumerate(zip(x, y)) for j in range(len(p)) if p[j] != q[j]][:6]
        assert far <= 1e-4 and all(p[:4] == q[:4] for p, q in zip(x, y)), "after two passes' ends the weights differ by %g" % far
    return "a run in three passes is the one that stayed and began new games at the same marks: %s" % ("bit for bit" if same else "within %.2g" % far)


def drifts(device):
    """The drift's measure: 0 at the start, more after training, the same whether the network is on the device or not, and measuring it changes neither the training nor its random numbers."""
    hw = D.picture(device)
    random = lambda: model.digest_all([resume.rng_state(), devices.rng_state(device)])  # noqa: E731
    with tempfile.TemporaryDirectory() as tmp:
        _, net, state, _, _ = stored(device, tmp)
        given = {"path": net["probe"], "sha256": net["probe_sha256"]}
        batch = drift.pictures(given, 4)
        refused(lambda: drift.pictures({**given, "sha256": "0" * 64}, 4), "isn't the set of pictures", drift.Refused)
        runs, make = [], lambda: fresh(hw)  # noqa: E731
        for measured in (True, False):
            rows, found = [], []
            tr, _ = begun(device, 7, net, start.ENCODER, rows.append)
            if measured:
                dice = random()
                then = drift.features(tr.policy, make, batch)
                assert random() == dice, "measuring the drift took the training's random numbers"
                same = drift.distance(then, then)
                assert abs(same["drift"]) < 1e-12 and same["length"] == 1.0, same
                whole = fresh(hw)
                whole.load_state_dict(state)
                whole.eval()
                with torch.no_grad():
                    assert torch.equal(then, whole.encoder(batch).double()), "the features at the start aren't the file's encoder's"
                entry.seed_all(7)  # `fresh` above took some; as `begun` left them
            for k in (1, 2, 3):
                tr.train(until_step=k * tr.batch_size)
                if measured:
                    dice = random()
                    found.append(drift.distance(drift.features(tr.policy, make, batch), then))
                    assert random() == dice, "measuring the drift took the training's random numbers"
            runs.append((rows, D.whole(tr), found))
        (a, wa, found), (b, wb, _) = runs
        assert [[r.get(k) for k in D.KEYS] for r in a] == [[r.get(k) for k in D.KEYS] for r in b] and wa == wb, "measuring the drift changed the training"
        assert all(0 < f["drift"] < 1 and f["length"] > 0 for f in found), found
        assert drift.due((100, 500, 1000), 64, 128) == [100] and drift.due((100, 500, 1000), 0, 64) == [] and drift.due((100, 128), 64, 128) == [100, 128] and drift.due((100,), 128, 192) == []
    return "the encoder's drift: 0 at the start, %.2g after 3 iterations, and measuring it changes nothing" % found[-1]["drift"]


def real(name, folder):
    """`_real`, as the training computes: without TF32 in the card's convolutions (`boss.trainer`). With PyTorch's default, which allows it, a real network's answers on the card were 8e-4 from its stored ones."""
    with devices.conv_tf32(False):
        return _real(name, folder)


def _real(name, folder):
    """The real stored files in ``folder`` (`start.given`: the eight sources), each with both choices, on the device ``name``: every one loads into a network of its own shape,
    gives its stored answers on the CPU and, moved to the device, within `model.LOAD_TOL` of them; the carried weights are the file's bit for bit on the device, and with the encoder alone the action and value
    layers are those of a new network with the same seed, and none of the file's. Raises `start.Refused` when a file is missing: all eight are asked for."""
    device, found = devices.resolve(name), []
    for key in (*start.SOURCES, *start.OTHERS):
        net = start.given(folder, key)
        kept = resume.load_ckpt(net["path"])
        pictures = np.load(net["probe"])
        ref, n = kept["ref_logits"], len(kept["ref_logits"])
        mask, hwc = tuple(bool(x) for x in (ref[0] > -1e8)), pictures.shape[1:]
        assert all(torch.equal(r > -1e8, ref[0] > -1e8) for r in ref) and sum(mask) < len(mask), "%s: its answers don't show which buttons are allowed" % key
        batch, heads = model.probe_batch(pictures, n), [k for k in kept["policy"] if not k.startswith(start.PREFIX)]
        assert sorted(heads) == ["actors.0.bias", "actors.0.weight", "critics.0.bias", "critics.0.weight"], "%s holds other layers than one action and one value layer: %s" % (key, heads)
        gaps = {}
        for carry in (start.ALL, start.ENCODER):
            entry.seed_all(11)
            new = model.make_policy(hwc, mask, "new")
            plain = {k: v.clone() for k, v in new.state_dict().items()}
            got = start.load(new, net, carry)
            new = new.to(device)
            names, mine = start.carried(plain, carry), new.state_dict()
            assert start.differences(new, net, carry) == 0 and start.parts(new, carry) == (got["carried"], got["new"]), "%s: the carried weights aren't the file's on %s" % (key, device)
            assert all(torch.equal(mine[k].cpu(), plain[k]) for k in plain if k not in names), "%s: what isn't carried isn't a new network's" % key
            new.eval()
            if carry == start.ALL:
                gaps[carry] = float((model.logits(new, batch, device) - ref)[ref > -1e8].abs().max())
                assert gaps[carry] <= model.LOAD_TOL, "%s: on %s its answers are %.3g from the stored ones" % (key, device, gaps[carry])
                whole = new
            else:
                assert all(not torch.equal(mine[k].cpu(), kept["policy"][k]) for k in heads if k.endswith("weight")), "%s: its action or value layer came along" % key
                with torch.no_grad():
                    a, b = new.encoder(batch.to(device)), whole.encoder(batch.to(device))
                gaps[carry] = float((a - b).abs().max())
                assert gaps[carry] == 0, "%s: with the encoder alone its features differ from the whole network's by %.3g" % (key, gaps[carry])
        found.append("%s (%s, %d tensors of %d): answers within %.2g" % (key, net["sort"], len(start.carried(plain, start.ENCODER)), len(plain), gaps[start.ALL]))
    return "on %s, %d files, each with the encoder alone and with every weight: %s" % (device.type, len(found), "; ".join(found))
