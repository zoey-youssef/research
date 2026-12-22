"""The correction to results.md's test on the earlier recordings: replays the human and the earlier
recordings of recordings.csv, repeats the test as published, then again with the first stage of the
new games inside the earlier recordings, which `steps.stage_position` leaves out.

    <python of the run's venv> -I -B experiments/<id>/analysis/early_test.py <harness checkout, built>

The published values must come out first, or it stops. About 6 minutes, one process."""

import csv
import hashlib
import json
import os
import sys

import numpy as np

EXP = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path[:0] = [os.path.join(EXP, "src"), os.path.join(os.path.dirname(os.path.dirname(EXP)), "lib"), os.path.join(sys.argv[1], "python")]

from scoring import analysis, cores, predict, sets, steps  # noqa: E402
from scoring.game import GUNBIRD as GAME  # noqa: E402

PUBLISHED = {"early": -1.7936, "early_known_places": -0.6544}
"""results.md, "everything"."""


def digest(folder):
    h = hashlib.sha256()
    for name in sorted(os.listdir(folder)):
        with open(os.path.join(folder, name), "rb") as f:
            h.update(("%s %s\n" % (name, hashlib.sha256(f.read()).hexdigest())).encode())
    return h.hexdigest()


def tables():
    w, out = sets.where(), {"human": [], "early": []}
    harness = cores.Harness(GAME, {**{k: w[k] for k in ("core", "rom", "system")}, "games": os.path.join(sys.argv[1], "games")})
    with open(os.path.join(EXP, "recordings.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["kind"] in out:
                path = os.path.join(w[r["kind"]], r["recording"])
                if digest(path) != r["sha256"]:
                    raise SystemExit("%s isn't the recording the run read" % r["recording"])
                out[r["kind"]].append(cores.replay(harness, path)["table"])
    return out


def position(table, clocks, ships):
    """`steps.stage_position`, read only in play, and a new game's first row in play starts its
    stage's clock. Between two games the stage number jumps to 255 and back."""
    stage, playing = table["stage"], table["playing"] > 0
    out = np.full(len(table), -1, dtype=np.int64)
    base, last = (0 if steps.is_new_game(table.start, table.columns, ships) else None), None
    for t in range(len(table)):
        if playing[t]:
            if steps.is_new_game(table.rows[t], table.columns, ships) and not (t and playing[t - 1]):
                base = int(clocks[t] - table.frames[t])
            elif last is not None and stage[t] != last:
                base = int(clocks[t]) if stage[t] == last + 1 else None
            last = stage[t]
        if base is not None:
            out[t] = clocks[t] - base
    return out


def test(human, early):
    rows = predict.rows_of(human + early, GAME)
    train, held = np.flatnonzero(rows.credit < len(human)), np.flatnonzero(rows.credit >= len(human))
    print("%d rows of %d credits, %d of them in stage 1" % (len(held), len(set(rows.credit[held])), sum(rows.place[i][0] == 0 for i in held)))
    got = analysis._held_out("early", rows, train, held, GAME)
    for name, r in got.items():
        print("  %s (%d rows):" % (name, r["rows"]["tested"]), "; ".join("%s %.4f (%.4f to %.4f)" % (k, v["value"], *v["ci"][:2]) for k, v in r.items() if k != "rows"))
    return got


def main():
    played = tables()
    human = [(t, c[0]) for t in played["human"] for c in [steps.credits(t, GAME.ships)] if c and c[0].whole]
    early = [(t, c) for t in steps.join(played["early"]) for c in steps.credits(t, GAME.ships) if c.ended]
    print("as published:")
    got = test(human, early)
    if any(round(got[k]["everything"]["value"], 4) != v for k, v in PUBLISHED.items()):
        raise SystemExit("not the published values: %s" % json.dumps(PUBLISHED))
    print("with the first stage of the new games:")
    steps.stage_position = position
    test(human, early)


if __name__ == "__main__":
    main()
