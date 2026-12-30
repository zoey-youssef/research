"""Where the runs go on from (plan.md, "Where it starts"): the stored whole states of the same two agents, each copied into its run's folder as its first checkpoint, with its logs, so that the curves go on without a gap.
Torch-free. The trainer then compares what it has loaded with the hash that was saved with the state, as at every start (`trainer.Run.go`)."""

from __future__ import annotations

import os
import shutil
import time

from . import progress, settings, tail

MARK = "40M"
STATES = {
    "four-seed1": {"sha256": "394e7b68540295e4804da83dfb14b4595029db5479dbb5613e97a33544f655bd", "state": "2815a0f65074227f9b8cbcc8d06d7ebebcebf31a3dca84917eff75e3d770b0ca"},
    "four-seed2": {"sha256": "f753ab312f93a766d632e0caa6d11a36afc1eaa708b2ba7ec33464a9398a7404", "state": "2afd120c0b26395f5bec2c2e9122ea66f131c949bd7773a6aedba36cba136235"},
}
"""{a stored run of 2026-12-28-two-games-pull-stays: the SHA-256 of its whole state's file at `MARK`, and the hash of what is in it: network, optimizer and random state}."""
LOGS = (("curve", "iteration"), ("feed", "iteration"), ("episodes", "global_step"))
"""The logs that go on, and what their rows are in the order of."""
NOTE = "begun.json"
"""In a run's folder once all of it is there."""


class Refused(Exception):
    pass


def need(ok, what):
    if not ok:
        raise Refused(what)


def one(state, run, mark, want, start, per):
    """Looks at the stored state of ``run`` in the state folder ``state`` of its training. Raises `Refused` unless its file is the one of ``want``, its note says the same state at frame ``start``, and its logs come to it without a gap.
    The feed's rows are as far apart as the stored training wrote them, which the speed test does otherwise."""
    at = lambda *p: os.path.join(state, "runs", run, *p)  # noqa: E731
    for p in (at("kept", mark + ".pt"), at("kept", mark + ".json"), *(at(log + ".jsonl") for log, _ in LOGS)):
        need(os.path.exists(p), "%s: %s isn't there" % (run, os.path.basename(p)))
    got, side = progress.sha256(at("kept", mark + ".pt")), progress.read_json(at("kept", mark + ".json"))
    need(got == want["sha256"], "%s: the stored state's file is another one, or damaged: %s, not %s" % (run, got[:12], want["sha256"][:12]))
    need((side["state"], side["frames"], side["iteration"] * per) == (want["state"], start, start), "%s: the stored state's note is of another state: %s" % (run, side))
    its = [r["iteration"] for r in progress.read_jsonl(at("curve.jsonl"))]
    need(its == list(range(1, side["iteration"] + 1)), "%s: the stored curve has a gap, or doesn't end at the state: %d rows, the last of iteration %s" % (run, len(its), its and its[-1]))
    fed = [r["iteration"] for r in progress.read_jsonl(at("feed.jsonl"))]
    need(fed and fed[0] > 0 and fed == list(range(fed[0], side["iteration"] + 1, fed[0])), "%s: the stored feed has a gap, or doesn't end at the state" % run)


def look(state, scale, states=None, mark=MARK):
    """`one` on every stored run that a run of ``scale`` goes on from."""
    for run in stored(scale):
        a = settings.ARMS[run.rsplit("-seed", 1)[0]]
        one(state, run, mark, (states or STATES)[run], scale.start, scale.frames(a))


def stored(scale):
    """The stored runs that the runs of ``scale`` go on from."""
    return sorted({settings.stored_name(n) for n in scale.names if settings.stored_name(n) != n})


def hashes(state, scale, mark=MARK):
    """What `stage.machine` keeps of them: {name: hash}, of the files as they are now."""
    return {"state of %s, %s" % (run, f): progress.sha256(os.path.join(state, "runs", run, *f.split("/"))) for run in stored(scale) for f in ("kept/%s.pt" % mark, *(log + ".jsonl" for log, _ in LOGS))}


def begin(ctx):
    """Gives every run of the context that has none yet its first checkpoint. One that was cut off in the middle of it is begun again; one that has trained isn't touched. ``ctx.d["began"]``: {"state", "mark", "states"}."""
    d = ctx.d.get("began")
    names = [n for n in ctx.runs if settings.stored_name(n) != n and not os.path.exists(os.path.join(ctx.run_dir(n), NOTE))]
    if not names:
        return
    need(d, "%s go on from stored states, and none are given" % ", ".join(names))
    look(d["state"], ctx.scale, d["states"], d["mark"])
    for name in names:
        rd, was = ctx.run_dir(name), os.path.join(d["state"], "runs", settings.stored_name(name))
        need(not os.path.exists(os.path.join(rd, "resumes.jsonl")), "%s has trained already, and not from a stored state" % name)
        shutil.rmtree(rd, ignore_errors=True)
        os.makedirs(rd)
        side = progress.read_json(os.path.join(was, "kept", d["mark"] + ".json"))
        for log, key in LOGS:
            shutil.copyfile(os.path.join(was, log + ".jsonl"), os.path.join(rd, log + ".jsonl"))
            tail.cut(os.path.join(rd, log + ".jsonl"), key, side["iteration"] if key == "iteration" else side["frames"] // settings.ARMS[ctx.runs[name][0]].every)
        for x in ("pt", "json"):
            shutil.copyfile(os.path.join(was, "kept", "%s.%s" % (d["mark"], x)), os.path.join(rd, "checkpoint." + x))
        need(progress.sha256(os.path.join(rd, "checkpoint.pt")) == d["states"][settings.stored_name(name)]["sha256"], "%s: the copy isn't the stored file" % name)
        progress.write_json(os.path.join(rd, NOTE), {"t": time.time(), "from": settings.stored_name(name), "mark": d["mark"], "iteration": side["iteration"], "frames": side["frames"]})
        ctx.log("%s goes on from %s at %s: iteration %d, frame %d" % (name, settings.stored_name(name), d["mark"], side["iteration"], side["frames"]))
