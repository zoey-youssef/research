"""Where the runs go on from (plan.md, "Method"): the stored whole states of the same two agents, each copied into its run's folder as its first checkpoint, with its logs, so that the curves go on without a gap.
The old folder is only read. Torch-free. The trainer then compares what it has loaded with the hash that was saved with the state, as at every start (`trainer.Run.go`). From 2026-12-29-two-games-let-go."""

from __future__ import annotations

import os
import shutil
import time

from . import progress, settings, tail

STATES = {
    "four-seed1": {"sha256": "436649c18dd134fc748ea55c97b99ac2f1aab7fc4dc377bd5793ca55d055f31b", "state": "fb88f136d0b854f5776ffd3216a291588335202745f57c791696b94a62f4a7e9"},
    "four-seed2": {"sha256": "ceb3ba2d2212ac756bf1e0b677ee93899d9fc5b4e1d3bc51a60d35c60abc4073", "state": "421f8acae60ad30917d1ef90fc262a08418c9d0057aec8f994ef6fc5cbcb6df4"},
}
"""{a run of 2026-12-28-batsugun-alone: the SHA-256 of the checkpoint that it ended with, at 40M frames, and the hash of what is in it: network, optimizer and random state}."""
LOGS = (("curve", "iteration"), ("feed", "iteration"), ("episodes", "global_step"))
"""The logs that go on, and what their rows are in the order of."""
FILES = ("checkpoint.pt", "checkpoint.json", *(log + ".jsonl" for log, _ in LOGS))
NOTE = "begun.json"
"""In a run's folder once all of it is there."""


class Refused(Exception):
    pass


def need(ok, what):
    if not ok:
        raise Refused(what)


def one(state, run, want, start, per):
    """Looks at the stored checkpoint of ``run`` in the state folder ``state`` of its training. Raises `Refused` unless its file is the one of ``want``, its note says the same state at frame ``start``, and its logs come to it without a gap."""
    at = lambda f: os.path.join(state, "runs", run, f)  # noqa: E731
    for f in FILES:
        need(os.path.exists(at(f)), "%s: %s isn't there" % (run, f))
    need(not os.path.exists(at("halted.json")), "%s had stopped by a fault" % run)
    got, side = progress.sha256(at("checkpoint.pt")), progress.read_json(at("checkpoint.json"))
    need(got == want["sha256"], "%s: the stored state's file is another one, or damaged: %s, not %s" % (run, got[:12], want["sha256"][:12]))
    need((side["state"], side["frames"], side["iteration"] * per) == (want["state"], start, start), "%s: the stored state's note is of another state: %s" % (run, side))
    its = [r["iteration"] for r in progress.read_jsonl(at("curve.jsonl"))]
    need(its == list(range(1, side["iteration"] + 1)), "%s: the stored curve has a gap, or doesn't end at the state: %d rows, the last of iteration %s" % (run, len(its), its and its[-1]))
    fed = [r["iteration"] for r in progress.read_jsonl(at("feed.jsonl"))]
    need(fed and fed[0] > 0 and fed == list(range(fed[0], side["iteration"] + 1, fed[0])), "%s: the stored feed has a gap, or doesn't end at the state" % run)


def look(state, scale, states=None):
    """`one` on every run of ``scale``."""
    for arm, seed in scale.runs:
        run = settings.run_name(arm, seed)
        one(state, run, (states or STATES)[run], scale.start, scale.frames(settings.ARMS[arm]))


def hashes(state, scale):
    """What `stage.machine` keeps of them: {name: hash}, of the files as they are now."""
    return {"state of %s, %s" % (run, f): progress.sha256(os.path.join(state, "runs", run, f)) for run in scale.names for f in FILES}


def begin(ctx):
    """Gives every run of a scale that has a start its first checkpoint, when it has none yet. One that was cut off in the middle of it is begun again; one that has trained isn't touched. ``ctx.d["began"]``: {"state", "states"}."""
    names = [n for n in ctx.runs if ctx.scale.start and not os.path.exists(os.path.join(ctx.run_dir(n), NOTE))]
    if not names:
        return
    d = ctx.d.get("began")
    need(d, "%s go on from stored states, and none are given" % ", ".join(names))
    look(d["state"], ctx.scale, d["states"])
    for name in names:
        rd, was = ctx.run_dir(name), os.path.join(d["state"], "runs", name)
        need(not os.path.exists(os.path.join(rd, "resumes.jsonl")), "%s has trained already, and not from a stored state" % name)
        shutil.rmtree(rd, ignore_errors=True)
        os.makedirs(rd)
        for f in FILES:
            shutil.copyfile(os.path.join(was, f), os.path.join(rd, f))
        side = progress.read_json(os.path.join(rd, "checkpoint.json"))
        for log, key in LOGS:
            tail.cut(os.path.join(rd, log + ".jsonl"), key, side["iteration"] if key == "iteration" else side["frames"] // settings.ARMS[ctx.runs[name][0]].every)
        need(progress.sha256(os.path.join(rd, "checkpoint.pt")) == d["states"][name]["sha256"], "%s: the copy isn't the stored file" % name)
        progress.write_json(os.path.join(rd, NOTE), {"t": time.time(), "iteration": side["iteration"], "frames": side["frames"]})
        ctx.log("%s goes on from its stored state: iteration %d, frame %d" % (name, side["iteration"], side["frames"]))
