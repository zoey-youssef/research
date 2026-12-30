"""The stored single-game agents as teachers (plan.md, "Method"): which ones, how strongly they pull, when that ends, and the early look at whether the network follows them. Torch-free but for `load`."""

from __future__ import annotations

import os
import zipfile

from . import progress, settings

M = 1_000_000
WEIGHT = 1.0
"""The pull's weight at the start. It falls on a straight line that would reach 0 at `Scale.fade` frames, but never below `FLOOR`."""
FLOOR = 0.25
"""Where the line stays, from three quarters of `Scale.fade` on: 6M frames of each game. An arm that lets go falls from it to 0 later, over `Scale.ends`."""
LAST, UNDER = 50, 0.75
"""The early look, at `Scale.judged` frames: over the last `LAST` iterations a game's mean distance to its teacher must be under `UNDER` of what even button probabilities would have on the same pictures. Not of the
distance at the start: that one changes with the pictures, by half within a few iterations."""
MARKS = {"gunbird": ("80M",), "gunhed": ("80M",), "batsugunsp": ("80M", "40M")}
"""{game: its teachers' marks, the preferred ones first}: both runs' agents are of one mark."""
DEVICE_TOL = 1e-3
WHY = "teaching"
"""The reason of the pause that the early look makes. Nothing ends it but a person."""
FOUND, SEEN = "taught.json", "taught.seen"


def weight(start, fade, floor, frame, ends=None):
    """The pull's weight in the iteration that begins at ``frame``. ``ends``: None, or the frames between which it falls from what it is to 0, on a straight line."""
    now = max(floor, start * max(0.0, 1 - frame / fade))
    if ends is None or frame <= ends[0]:
        return now
    return now * max(0.0, (ends[1] - frame) / (ends[1] - ends[0]))


def whole(state, run, mark):
    """The stored agent of ``run`` at ``mark`` in the state folder ``state`` of the training that made it, or None unless all of it is there: {"path", "probe", "mark", "snapshot_id", "sha256", "probe_sha256"}."""
    folder, probe = os.path.join(state, "runs", run, "snapshots"), os.path.join(state, "probe.npy")
    note = os.path.join(folder, mark + ".json")
    if not os.path.exists(note) or not os.path.exists(probe):
        return None
    try:
        side = progress.read_json(note)
        path = os.path.join(folder, side["file"])
        with zipfile.ZipFile(path) as z:  # what torch.save writes; its checksums show a file that is cut off or still being written
            if z.testzip() is not None:
                return None
    except (OSError, ValueError, zipfile.BadZipFile):
        return None
    if side["nominal"] != mark or settings.run_name(side["arm"], side["seed"]) != run:
        raise SystemExit("%s says that it is %s of %s" % (note, side["nominal"], settings.run_name(side["arm"], side["seed"])))
    return {"path": os.path.abspath(path), "probe": os.path.abspath(probe), "mark": mark, "snapshot_id": side["snapshot_id"], "sha256": progress.sha256(path), "probe_sha256": progress.sha256(probe)}


def choose(states, runs, marks=None):
    """{run: {game: `whole`'s, and "of": the stored run}}: the plan's rule. The two ``runs`` get each other's stored agents: an agent and the stored ones of its own seed began as the same random network, which could make copying
    easier than it is. ``states``: {game: {mark: the state folder that has it, or None}}; for each game the first of its marks at which the agents of all ``runs`` are whole, never one of each."""
    if len(runs) != 2:
        raise ValueError("two runs are needed, to cross their teachers: %s" % (runs,))
    out = {run: {} for run in runs}
    for game, wanted in (marks or MARKS).items():
        for mark in wanted:
            state = states[game].get(mark)
            got = [whole(state, run, mark) if state else None for run in runs]
            if all(got):
                for run, of, x in zip(runs, reversed(runs), reversed(got)):
                    out[run][game] = {**x, "of": of}
                break
        else:
            raise SystemExit("%s has no whole pair of teachers at %s" % (game, " or ".join(wanted)))
    return out


def hashes(files):
    """What `stage.machine` keeps of `choose`'s ``files``: {name: hash}, of the files as they are now."""
    return {"teacher %s %s%s" % (run, game, what): progress.sha256(x[key]) for run, games in files.items() for game, x in games.items() for what, key in (("", "path"), (" pictures", "probe"))}


def failed(found):
    """[the games in which every run failed the early look]: any stops the runs. ``found``: each run's `judge`, or None before it has one."""
    if None in found:
        return []
    return [g for g in found[0]["games"] if all(g in x["bad"] for x in found)]


def load(files, names, picture_hwc, mask, device):
    """[the frozen policy of each game of ``names``, on ``device``] from one run's part of `choose`. Each must give its stored outputs again, on the CPU and there; there without TF32, as in the training:
    `Trainer.train` turns it off only for itself, and its rounding alone would move the outputs by more than `DEVICE_TOL`."""
    import numpy as np
    from gthrl import device as devices
    from gthrun import resume

    from . import model

    if sorted(files) != sorted(names):
        raise ValueError("teachers for %s, and the run plays %s" % (sorted(files), sorted(names)))
    out = []
    for game in names:
        x = files[game]
        ck = resume.load_ckpt(x["path"])
        if ck["snapshot_id"] != x["snapshot_id"]:
            raise model.LoadCheckFailed("%s holds snapshot %s, not %s" % (x["path"], ck["snapshot_id"], x["snapshot_id"]))
        policy = model.make_policy(picture_hwc, mask, game)
        policy.load_state_dict(ck["policy"])
        policy.eval().requires_grad_(False)
        pictures = model.probe_batch(np.load(x["probe"]), ck["ref_logits"].shape[0])
        model.load_check(policy, pictures, ck["ref_logits"])
        policy.to(device)
        with devices.conv_tf32(False):
            gap = float((model.logits(policy, pictures, device) - ck["ref_logits"]).abs().max())
        if not gap <= DEVICE_TOL:
            raise model.LoadCheckFailed("%s: its outputs on %s are off by %.3g" % (x["path"], device, gap))
        out.append(policy)
    return out


def judge(rows, names, under=UNDER):
    """The early look, on the rows of a run's curve.jsonl up to there: {"passed", "bad": [the games in which it failed], "games": {game: {"distance", "even", "share"}}, "text"}."""
    games = {}
    for name in names:
        own = [r["by_game"][name] for r in rows[-LAST:]]
        if not own or any(x.get(k) is None for x in own for k in ("pull_distance", "pull_even")):
            raise ValueError("the early look at %s needs iterations that were taught, and has %d, not all of them taught" % (name, len(own)))
        far, even = (sum(x[k] for x in own) / len(own) for k in ("pull_distance", "pull_even"))
        games[name] = {"distance": far, "even": even, "share": far / even if even else 0.0}
    bad = [n for n, x in games.items() if not x["distance"] < under * x["even"]]
    each = ", ".join("%s %.3f (even buttons %.3f)" % (n, x["distance"], x["even"]) for n, x in games.items())
    return {"passed": not bad, "bad": bad, "games": games, "text": "the distance to the teachers is %s%s" % (each, ": the network doesn't follow them in %s" % " and ".join(bad) if bad else "")}
