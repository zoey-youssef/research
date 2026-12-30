#!/usr/bin/env python3
"""The plan's rule for Batsugun's teachers: `batsugun_teachers.py <the test games' "measured" folder of the 80M agents> <the training's copied "runs" folder> <out.json>`. Both 80M agents teach if their mean
over 100 test games each is under the 40M pair's 2.11 ships lost a minute; else both 40M agents do. It prints the choice and writes it, with the SHA-256 of the 80M networks, which `boss.shared.TEACHERS` must hold
before they may teach. `pc/submit.sh` takes no other choice. Standard library only, Python 3.9."""

import hashlib
import json
import os
import sys

UNDER, GAMES, RUNS = 2.11, 100, ("four-seed1", "four-seed2")


def choose(sets, notes):
    """{"teachers": 80 or 40, "ships": each agent's, "mean", "sha256"}. ``sets``, ``notes``: {run: its summary of the test games, its network's note with the file's "sha256"}. Raises ValueError unless they are the 80M pair's, whole."""
    for run in RUNS:
        s, note = sets[run], notes[run]
        if (s["run"], s["game"], s["mark"], s["games"], s["kind"]) != (run, "batsugunsp", "80M", GAMES, "measured") or s["snapshot_id"] != note["snapshot_id"]:
            raise ValueError("not %d test games of %s's network at 80M" % (GAMES, run))
    ships = [sets[r]["ships_per_min"] for r in RUNS]
    mean = sum(ships) / len(ships)
    return {"teachers": 80 if mean < UNDER else 40, "ships": ships, "mean": mean, "under": UNDER, "sha256": {r: notes[r]["sha256"] for r in RUNS}}


def main(measured, runs, out):
    def read(*path):
        with open(os.path.join(*path), encoding="utf-8") as f:
            return json.load(f)

    def noted(run):
        note = read(runs, run, "snapshots", "80M.json")
        with open(os.path.join(runs, run, "snapshots", note["file"]), "rb") as f:
            return {**note, "sha256": hashlib.sha256(f.read()).hexdigest()}

    found = choose({r: read(measured, "%s-80M.json" % r) for r in RUNS}, {r: noted(r) for r in RUNS})
    with open(out, "w", encoding="utf-8") as f:
        json.dump(found, f, indent=1)
    print("Batsugun's 80M agents lose %s ships a minute, %.3f in the mean; under %.2f they teach. The teachers: the %dM pair" % (" and ".join("%.3f" % x for x in found["ships"]), found["mean"], UNDER, found["teachers"]))
    if found["teachers"] == 80:
        print("for boss.shared.TEACHERS, crossed: four-seed1 learns from %(four-seed2)s, four-seed2 from %(four-seed1)s" % found["sha256"])


if __name__ == "__main__":
    main(*sys.argv[1:])
