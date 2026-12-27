"""The share of play that an agent spends in the bottom right corner of the picture (x from 224, y from 240, of the ship's own coordinates), over a snapshot's test games: `corner.py <games folder> <out.json>`.
Snapshots whose games are there are counted anew; what else the file holds stays. "<run>-60M+80M", which the plan's mark reads (under 50% for Agent 1), is all play of both sets together."""

import glob
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.dont_write_bytecode = True
from powerups.layout import COLUMNS  # noqa: E402

X, Y = 224, 240


def count(folder):
    """(rows of play in the corner, rows of play). Over all games of the folder together. The stored places are one byte: under 32 they are past 256."""
    there = play = 0
    for path in glob.glob(os.path.join(folder, "*.npz")):
        with np.load(path) as z:
            c = dict(zip(COLUMNS, z["steps"].T))
        x, y = (np.where(c[k] < 32, c[k] + 256, c[k]) for k in "xy")
        on = c["plays"] > 0
        play += int(on.sum())
        there += int((on & (x >= X) & (y >= Y)).sum())
    return there, play


def pooled(*counts):
    play = sum(n for _, n in counts)
    return round(sum(k for k, _ in counts) / play, 4) if play else None


def main(games, out):
    found = {}
    if os.path.exists(out):
        with open(out, encoding="utf-8") as f:
            found = json.load(f)
    measured = os.path.join(os.path.dirname(os.path.normpath(games)), "measured")
    whole = [n for n in sorted(os.listdir(games)) if os.path.exists(os.path.join(measured, n + ".json"))]
    counts = {n: count(os.path.join(games, n)) for n in whole}
    found.update({n: pooled(c) for n, c in counts.items()})
    for n in whole:
        if n.endswith("-60M") and n[:-3] + "80M" in counts:
            found[n + "+80M"] = pooled(counts[n], counts[n[:-3] + "80M"])
    with open(out + ".part", "w", encoding="utf-8") as f:
        json.dump(found, f, indent=1, sort_keys=True)
    os.replace(out + ".part", out)
    print(json.dumps(found))


if __name__ == "__main__":
    main(*sys.argv[1:3])
