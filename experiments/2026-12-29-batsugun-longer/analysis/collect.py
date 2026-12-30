"""Gathers what reading.py and figures.py need out of the runs' folders, which aren't in git: python3 analysis/collect.py <the Mac's games folder of the game> <the copied state folder of the training> <its status.json, hours.json and
measured-batsugun.json, in one folder> <the smoke's results.json>. With the experiment's own Python. Writes games.csv (every test game), curves.json (the training logs) and facts.json. Only its output is needed afterwards."""

import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
SRC = os.path.join(os.path.dirname(HERE), "src")
FIRST = os.path.join(os.path.dirname(os.path.dirname(HERE)), "2026-12-28-batsugun-alone")
sys.path[:0] = [SRC, os.path.join(SRC, "checks"), os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "lib")]
sys.dont_write_bytecode = True
import check_longer  # noqa: E402
from boss import settings, shared  # noqa: E402
from gthrun import results  # noqa: E402

spec = importlib.util.spec_from_file_location("first_collect", os.path.join(FIRST, "analysis", "collect.py"))
first = importlib.util.module_from_spec(spec)
spec.loader.exec_module(first)  # the first 40M frames' own: the same rows and logs
first.HERE = HERE
MARKS = ("79500000", "80M")


def main(games, trained, pc, smoke):
    read, P = first.read, first.P
    found = [first.row(run, mark, read(os.path.join(games, "games", "%s-%s" % (run, mark), "%d.json" % s))) for run in first.RUNS for mark in MARKS for s in range(1000, 1100)]
    first.table(os.path.join(HERE, "games.csv"), found)
    curves = {}
    for run in first.RUNS:
        log = first.rows(os.path.join(trained, "runs", run, "feed.jsonl"))
        total = lambda r, k: sum(r["counted"].get(k + p, 0) for p in P)  # noqa: E731
        curves[run] = {"lines": [{"frames": r["frames"], **{k: r[k] for k in first.KEEP}, "ships": total(r, "ships_"), "played": total(r, "frames_"), "games": r["games"]["games"], "return": r["games"]["return"], "score": r["games"]["score"],
                                  "stages": r["counted"]["stage"], "kills": r["counted"]["kills"], "reached": r["counted"]["bosses_reached"], "bombs": r["counted"]["bombs_used"]} for r in log],
                       "stretches": shared.stretches(shared.progress.of_game(log, "batsugunsp"), shared.FPS["batsugunsp"])}
    ran = read(smoke)
    check_longer.same()  # stops at a changed setting or file
    was = sys.modules["alone_settings"]
    prov = results.provenance(os.path.dirname(SRC))
    assert prov[2] == ran["inputs"], "the smoke was of other code"
    facts = {"status": read(os.path.join(pc, "status.json")), "hours": read(os.path.join(pc, "hours.json")), "speed": read(os.path.join(pc, "measured-batsugun.json"))["arms"]["four"], "read": {m: read(os.path.join(games, "read", "four-%s.json" % m)) for m in MARKS},
             "changed": check_longer.changed(settings, was), "inputs": ran["inputs"], "env": ran["env"], "harness": ran["commits"][1]}
    for name, x in (("curves.json", curves), ("facts.json", facts)):
        with open(os.path.join(HERE, name), "w", encoding="utf-8") as f:
            json.dump(x, f, separators=(",", ":"), sort_keys=True)
            f.write("\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
