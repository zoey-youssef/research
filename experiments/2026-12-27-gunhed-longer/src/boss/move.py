"""Takes the agents of an ended training into this experiment's state folder, where `--stage train --resume` goes on with them. It reads the old folder and never writes there.

    python move.py <the old state folder> <this checkout's runs/<experiment> folder> --at 40001536

Copied: each run's own folder and ``probe.npy``. Not copied: ``checks.json``, or the new code's checks would be skipped; the speed test's result, which belongs to its code; the course, the pauses and the
old stop. A resume asks for a record of the starts, so a new one is begun."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys

if __name__ == "__main__":
    _SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sys.path[:0] = [_SRC, os.path.normpath(os.path.join(_SRC, "..", "..", "..", "lib"))]

from boss import progress  # noqa: E402

PROBE, LEFT = "probe.npy", "left.json"
"""The second is `trainer.LEFT`, the note of a run that saved and left by itself: these ended, and nothing killed them."""


def files(folder):
    return sorted(os.path.relpath(os.path.join(at, f), folder) for at, _, fs in os.walk(folder) for f in fs)


def move(old, new, runs, at):
    """Copies ``runs`` from the state folder ``old`` to ``new``, which mustn't exist: how many files. ``at``: the frames at which every run's checkpoint must be. Raises ValueError and leaves nothing half done."""
    if os.path.exists(new):
        raise ValueError("%s is there already" % new)
    begun = os.path.join(old, "runs")
    if sorted(os.listdir(begun)) != sorted(runs):
        raise ValueError("the old folder has the runs %s, not %s" % (sorted(os.listdir(begun)), sorted(runs)))
    for name in runs:
        side = progress.read_json(os.path.join(begun, name, "checkpoint.json"))
        if side["frames"] != at or os.path.exists(os.path.join(begun, name, "halted.json")):
            raise ValueError("%s is at frame %s, not %s, or was stopped by a fault" % (name, side["frames"], at))
    part = new + ".part"
    shutil.rmtree(part, ignore_errors=True)
    shutil.copytree(begun, os.path.join(part, "runs"))
    shutil.copy2(os.path.join(old, PROBE), os.path.join(part, PROBE))
    names = [PROBE, *(os.path.join("runs", f) for f in files(begun))]
    if files(part) != sorted(names) or any(progress.sha256(os.path.join(old, f)) != progress.sha256(os.path.join(part, f)) for f in names):
        raise ValueError("the copy differs from the old folder")
    for name in runs:
        rd = os.path.join(part, "runs", name)
        with open(os.path.join(rd, LEFT), "w", encoding="utf-8") as f:
            json.dump({"iteration": progress.read_json(os.path.join(rd, "checkpoint.json"))["iteration"], "why": "it had come to its end"}, f)
    os.replace(part, new)
    return len(names)


def main(argv):
    from boss import settings
    from gthrun import results

    p = argparse.ArgumentParser(description="Copies the agents of an ended training here, to go on with them.")
    p.add_argument("old")
    p.add_argument("runs")
    p.add_argument("--at", type=int, required=True, help="the frames of every run's checkpoint")
    a = p.parse_args(argv)
    exp_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
    state, ledger = os.path.join(a.runs, "state"), os.path.join(a.runs, "invocations.jsonl")
    if os.path.exists(ledger):
        print("Nothing was moved: this has begun already (%s)." % ledger)
        return 2
    try:  # a state folder without a ledger is a whole copy, whose move ended before its last step
        n = len(files(state)) if os.path.exists(state) else move(a.old, state, settings.FULL.names, a.at)
    except (OSError, ValueError) as e:
        print("Nothing was moved: %s." % e)
        return 2
    results.Invocations(ledger, exp_dir, fresh=True, exploratory=True).start().end()
    print("%d files copied and compared; the old folder is as it was" % n)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
