"""How this run's boss measure relates to the 25M write-up's "agent steps a ship lasts at the boss".

    <the experiment's venv python> -I -B analysis/bridge.py <traces> <evals> <bossfight.json> analysis/bridge.json

src/measures.py counts ``boss_steps``, the steps a ship plays at the first boss, without the wait for a new ship. The 2x2's
extend/bossfight.py counted each lost ship from the boss's entrance or the loss before, the wait included. This script
takes the same 100 games (the 2x2's lstm-kick seed 3 at 10M: <traces> holds their replayed per-step memory, <evals>
their stored game records, <bossfight.json> bossfight.py's output), measures each with src/measures.py, and writes per
game the ships lost at the boss, ``boss_steps`` and bossfight.py's sum. The traces are the game's own memory, so they
stay outside the repo; bridge.json holds only those three counts a game. Mac CPU, about a minute."""

import glob
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "src"), os.path.join(HERE, "..", "..", "2026-12-12-gunbird-2x2", "powerups")]
import measures as M  # noqa: E402
from layout import COLUMNS  # noqa: E402


def main(traces, evals, bossfight, out):
    fights = json.load(open(bossfight))["games"]["10000000"]
    rows = []
    for k, p in enumerate(sorted(glob.glob(os.path.join(traces, "*.npz")))):
        d = np.load(p)
        steps = d["steps"][:, [COLUMNS.index(c) for c in M.COLUMNS]].astype(np.int64)
        g = json.load(open(os.path.join(evals, os.path.basename(p)[:-4] + ".json")))
        assert fights[k]["seed"] == int(os.path.basename(p)[:-4]), "games out of step"
        m = M.of_game(steps, d["items"], g["ships"])
        lost = fights[k]["ships_at_boss"]
        if m["ships_at_boss"]:
            assert len(lost) == m["ships_at_boss"], "a ship that wasn't lost at the boss"
            rows.append([len(lost), m["boss_steps"], sum(lost)])
    assert len(rows) == 100
    json.dump({"games": "2x2 lstm-kick-seed3, 10M, final", "columns": ["ships", "boss_steps", "bossfight_steps"], "rows": rows}, open(out, "w"))
    print(len(rows), "games")


if __name__ == "__main__":
    main(*sys.argv[1:])
