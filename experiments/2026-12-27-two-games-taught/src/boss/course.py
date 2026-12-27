"""The course of the runs: the learning rate and the entropy bonus at any frame, the changes that Zoey makes to them at a check-in, and how far each run goes. Standard library only: the
command runs this file by itself, as `control.py` does.

`course.json` in the state folder: {"changes": [{"from": a frame, "over": frames, "lr": the new rate or null, "entropy": the new bonus or null, "t"}, ...], "until": {run: a frame to stop at,
or null for no end}}. Every change counts for every run. A trainer reads it when it starts, and says how far it is when it has saved, so it may only be changed during a pause, once the card is free.

    python course.py change <state folder> --from 160000000 --over 80000000 --entropy 0.003 [--lr 0.00005]
    python course.py go <state folder> <run> [--until 240000000]
    python course.py stop <state folder> <run>
    python course.py show <state folder>"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

FILE, LOG, PAUSE, FREE = "course.json", "course.jsonl", "PAUSE", "CARD-FREE"


def read(state):
    path = os.path.join(state, FILE)
    if not os.path.exists(path):
        return {"changes": [], "until": {}}
    for wait in (0.05, 0.2, 1.0, None):
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except PermissionError:  # Windows, while it is replaced
            if wait is None:
                raise
            time.sleep(wait)


def value(frame, line, changes, key):
    """The value of ``key`` for the iteration that begins at ``frame``. ``line``: (the start's value, the value it gets to on a straight line, the frame it is there), then it stays. A change
    takes over from the value at its own first frame, falling (or rising) by the same factor every frame, and stays at its end; a later one can begin inside it."""
    ours = [c for c in changes if c.get(key) is not None and c["from"] <= frame]
    if not ours:
        start, end, there = line
        return end if frame >= there else start + (end - start) * frame / there
    last = max(range(len(ours)), key=lambda k: (ours[k]["from"], k))
    c = ours[last]
    before = value(c["from"], line, ours[:last] + ours[last + 1 :], key)
    done = min(1.0, (frame - c["from"]) / c["over"]) if c["over"] else 1.0
    return c[key] if done >= 1 else before * (c[key] / before) ** done


def late(changes, known, frames):
    """The changes that began before ``frames`` and that the run hadn't been told of when it got there: ``known`` are those of its checkpoint."""
    return [c for c in changes if c["from"] < frames and c not in known]


def saved(state):
    """{run: what ``checkpoint.json`` says of it}."""
    out, runs = {}, os.path.join(state, "runs")
    for name in sorted(os.listdir(runs)) if os.path.isdir(runs) else []:
        path = os.path.join(runs, name, "checkpoint.json")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                out[name] = json.load(f)
    return out


def reached(state):
    """{run: the frames of its checkpoint}."""
    return {name: x["frames"] for name, x in saved(state).items()}


def standing(state):
    """Raises ValueError unless a pause is on and every run has saved and left."""
    if not os.path.exists(os.path.join(state, PAUSE)):
        raise ValueError("pause the runs first: they read this only when they start")
    if not os.path.exists(os.path.join(state, FREE)):
        raise ValueError("the runs are still saving: try again once the card is free")


def _write(state, course, what):
    tmp = os.path.join(state, FILE + ".tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(course, indent=1) + "\n")
    for wait in (0.05, 0.2, 0.5, 1.0, None):
        try:
            os.replace(tmp, os.path.join(state, FILE))
            break
        except PermissionError:  # Windows, while the scheduler reads it
            if wait is None:
                raise
            time.sleep(wait)
    with open(os.path.join(state, LOG), "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps({"t": time.time(), **what}) + "\n")


def change(state, begins, over, lr=None, entropy=None):
    """Adds a change; raises ValueError when it can't count alike for every run that goes on. One that is stopped, at the frame it was told or by a fault, doesn't stand in the way."""
    standing(state)
    if lr is None and entropy is None or any(x is not None and not 0 < x < 1 for x in (lr, entropy)) or over < 0:
        raise ValueError("a change needs a rate or a bonus between 0 and 1, and frames to get there (0 or more)")
    course = read(state)
    ends = {n: f for n, f in course["until"].items() if f is not None}
    stopped = lambda n, f: f >= ends.get(n, f + 1) or os.path.exists(os.path.join(state, "runs", n, "halted.json"))  # noqa: E731
    past = {n: f for n, f in reached(state).items() if f > begins and not stopped(n, f)}
    if past:
        raise ValueError("frame %d is over for %s: all runs must change at the same frame" % (begins, ", ".join("%s (at %d)" % x for x in past.items())))
    new = {"from": int(begins), "over": int(over), "lr": lr, "entropy": entropy, "t": time.time()}
    course["changes"].append(new)
    _write(state, course, {"what": "change", **new})
    return new


def until(state, run, frames):
    """How far ``run`` goes: a frame, or None for no end. Raises ValueError for one that would go on past a change which it never had."""
    standing(state)
    if not os.path.isdir(os.path.join(state, "runs", run)):
        raise ValueError("there is no run %s" % run)
    course = read(state)
    at = saved(state).get(run, {"frames": 0})
    if (frames is None or frames > at["frames"]) and late(course["changes"], at.get("changes", []), at["frames"]):
        raise ValueError("%s is at %d, past a change that was made while it was stopped: it can't go on like the others" % (run, at["frames"]))
    course["until"][run] = frames
    _write(state, course, {"what": "until", "run": run, "until": frames})


def main(argv):
    p = argparse.ArgumentParser(description="Changes the runs' course during a pause.")
    p.add_argument("what", choices=("change", "go", "stop", "show"))
    p.add_argument("state")
    p.add_argument("run", nargs="?")
    p.add_argument("--from", dest="begins", type=int)
    p.add_argument("--over", type=int, default=0)
    p.add_argument("--lr", type=float)
    p.add_argument("--entropy", type=float)
    p.add_argument("--until", type=int)
    a = p.parse_args(argv)
    if a.what == "change" and a.begins is None or a.what in ("go", "stop") and not a.run:
        p.error("change needs --from; go and stop need a run")
    try:
        if a.what == "change":
            change(a.state, a.begins, a.over, a.lr, a.entropy)
        elif a.what != "show":
            until(a.state, a.run, a.until if a.what == "go" else reached(a.state).get(a.run, 0))
    except ValueError as e:
        print("Nothing was changed: %s." % e)
        return 2
    print(json.dumps({**read(a.state), "reached": reached(a.state)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
