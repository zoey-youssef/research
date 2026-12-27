"""The power-ups of the stored test games, counted anew: `powerups.py <recordings> <games-4 folder> <out.json>`.

The games' own item tables (`games/<set>/<seed>.npz`) hold only the low byte of each place, so an item that crossed x = 255 or left below began again as a new one, and "appeared" was about twice too high.
The recordings are the same games played again from their stored decisions (every score and place as stored): the console's memory at the addresses of `IX`, every 2 frames. They come from the game's data
and stay outside the repo. For every game the old table is rebuilt from the recording first and must equal the stored one row for row; only then is it read with both bytes (`scoring.game`)."""

import dataclasses
import io
import json
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.dont_write_bytecode = True
from boss import strength  # noqa: E402
from powerups import analyze  # noqa: E402
from powerups.layout import COLUMNS  # noqa: E402
from scoring import game  # noqa: E402

IX = np.r_[0x360:0x390, 0x90, 0xB6, 0x1310, 0x1400, 0x1100:0x1130, 0x1160:0x1190, 0x11F0:0x1220, 0x1250:0x1280, 0x1190:0x11C0, 0x1220:0x1250]
HIGH = [*range(0x1190, 0x11C0), *range(0x1220, 0x1250)]
ABOUT = game.GUNHED
OLD = dataclasses.replace(ABOUT, items=dataclasses.replace(ABOUT.items, table=lambda m: [(k, kind, m[0x11F0 + k], m[0x1160 + k]) for k, kind, _, _ in ABOUT.items.table(m)]))


def read(path):
    raw = subprocess.run(["zstd", "-dcq", path], capture_output=True, check=True).stdout if path.endswith(".zst") else open(path, "rb").read()
    return np.load(io.BytesIO(raw))[2::2]  # as `boss.trace`: a row per 4 frames, from the first decision's end


def again(steps, memory):
    """(the item table with low bytes only, the one with both, the rows with the ship's place in both bytes)."""
    playing, x, y = steps[:, COLUMNS.index("playing")], COLUMNS.index("x"), COLUMNS.index("y")
    rows, old, new = steps.copy(), [], []
    m = np.zeros(0x2000, np.uint8)
    for t, r in enumerate(memory):
        m[IX] = r
        m[0xC7] = 2 if playing[t] else 0  # not in the recordings; `playing` is read from it
        now = [int(v) for v in m]
        assert (now[0x11F0], now[0x1160]) == (steps[t, x], steps[t, y]), "the ship's place at row %d" % t
        old += [(t, *it) for it in OLD.items.table(now)]
        new += [(t, *it) for it in ABOUT.items.table(now)]
        rows[t, x], rows[t, y] = ABOUT.items.ship(now)
    return np.array(old, np.int64).reshape(-1, 5), np.array(new, np.int64).reshape(-1, 5), rows


def count(games):
    s = strength.summary(games)
    return {"ps": s["ps"], "share_taken": s["share_taken"]}


def main(recordings, folder, out):
    found = {}
    for name in sorted(f[:-5] for f in os.listdir(os.path.join(folder, "measured")) if f.endswith(".json")):
        was, now = {}, {}
        for f in sorted(os.listdir(os.path.join(folder, "games", name))):
            if not f.endswith(".npz"):
                continue
            seed = f[:-4]
            with np.load(os.path.join(folder, "games", name, f)) as z:
                steps, items = z["steps"], z["items"]
            path = os.path.join(recordings, name, seed + ".npy")
            memory = read(path if os.path.exists(path) else path + ".zst")
            assert len(memory) == len(steps), (name, seed, len(memory), len(steps))
            old, new, rows = again(steps, memory)
            assert np.array_equal(old, items), "%s %s: the stored items aren't those of the recording" % (name, seed)
            was[seed], now[seed] = analyze.Game(ABOUT, steps, items), analyze.Game(ABOUT, rows, new)
        with open(os.path.join(folder, "measured", name + ".json"), encoding="utf-8") as f:
            stored = json.load(f)["strength"]
        got = count(was)
        assert got["ps"] == stored["ps"] and got["share_taken"] == stored["share_taken"], (name, got, stored["ps"])
        a, b = strength.summary(was), strength.summary(now)
        others = [k for k in a if k not in ("ps", "share_taken") and a[k] != b[k]]
        found[name] = {"games": len(now), "stored": got, "corrected": count(now), "other_numbers_that_change": others}
        print(name, len(now), "before the mini-boss: stored", got["ps"]["before"], "corrected", found[name]["corrected"]["ps"]["before"], others, flush=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(json.dumps(found, indent=1) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:4])
