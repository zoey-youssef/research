"""Which files of the training machine belong to a training run, and where the copy keeps them.

A training run is a folder holding one of `LOGS`. Folders of a git checkout (`experiments/`,
`lib/`) and of a venv don't count: git has the first, and the second aren't ours.
"""
import re
from collections import defaultdict

LOGS = {"curve.jsonl", "iterations.jsonl", "imitation.jsonl", "times.jsonl", "details.jsonl"}
# Files beside or above a run that say what it was made with or how it ended.
SHARED = {"run.json", "env.json", "status.json", "done.json", "machine.json", "invocations.jsonl", "results.json"}
NOT_OURS = {".venv", "site-packages", "experiments", "lib"}
# Below a run: recordings and clips are recordings, traces are RAM rows or profiles of 100 MB each.
LEFT_OUT_FOLDERS = {"recordings", "clips", "traces"}
LEFT_OUT_FILES = {"trace.json"}
# Folders of the root that hold copies or old experiments: the experiment is one level below.
SHELVES = {"checkpoints", "archive"}
# Parts of a path that say nothing about the run: `runs`, the experiment's dated id, and the
# `state` in `state/runs`. `state/pilot` keeps it, since a `pilot` can sit beside `state`.
PLUMBING = re.compile(r"^(runs|\d{4}-\d\d-\d\d-.+)$")


class LayoutError(Exception):
    pass


def local_name(parts):
    """(experiment, name) of a folder, from its path's parts below the root."""
    if parts[0] in SHELVES and len(parts) > 1:
        experiment, rest = parts[1], (parts[0],) + parts[2:]
    else:
        experiment, rest = parts[0], parts[1:]
    kept = [p for p, after in zip(rest, rest[1:] + ("",)) if not PLUMBING.match(p) and (p, after) != ("state", "runs")]
    return experiment, "__".join(kept) or "top"


def plan(paths):
    """{"files": {source: local}, "runs": {local folder: {"source", "shared"}}} for the listed
    ``paths``: tuples of parts below the root, the last one the file's name. ``shared`` lists
    the copies of the files above the run, nearest first."""
    folders = defaultdict(list)
    for p in paths:
        if len(p) > 2 and not NOT_OURS.intersection(p[:-1]):
            folders[p[:-1]].append(p[-1])
    runs = {f for f, names in folders.items() if LOGS.intersection(names)}
    # A run inside a run's folder is a run of its own.
    files, out, taken = {}, {}, {}

    def put(source, local):
        other = taken.setdefault(local.lower(), source)
        if other != source:
            raise LayoutError("%s and %s would both be copied to %s" % ("/".join(other), "/".join(source), local))
        files[source] = local

    for folder in sorted(folders):
        run = next((folder[:n] for n in range(len(folder), 1, -1) if folder[:n] in runs), None)
        if run is None:
            continue
        below = folder[len(run):]
        if LEFT_OUT_FOLDERS.intersection(below):
            continue
        for name in folders[folder]:
            if name not in LEFT_OUT_FILES:
                put(folder + (name,), "/".join(local_name(run) + below + (name,)))
    for run in sorted(runs):
        shared = []
        for n in range(len(run) - 1, 0, -1):
            for folder in (run[:n], run[:n] + ("progress",)):
                for name in sorted(SHARED.intersection(folders.get(folder, ()))):
                    if folder in runs:
                        continue
                    experiment, _ = local_name(run)
                    local = "/".join((experiment, "_shared") + folder + (name,))
                    put(folder + (name,), local)
                    shared.append(local)
        local = "/".join(local_name(run))
        if local.lower() in {k.lower() for k in out}:
            raise LayoutError("two runs would both be copied to %s" % local)
        out[local] = {"source": "/".join(run), "shared": shared}
    return {"files": files, "runs": out}
