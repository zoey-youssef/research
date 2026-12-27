"""How much of their play the agents spend in the bottom right corner, and where their ships are lost, from the stored test games at 40M frames. Added after the results; no mark reads it.

    <a python with numpy> -B analysis/places.py <test games folder> <out.json>

The corner: the ship's place in memory is x >= 224 and y >= 240, about the last 64 pixels at the right and the last 60 at the bottom of the 256x240 picture. A stored number under 32 lies past 255."""

import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, os.path.join(HERE, "src"))
import numpy as np  # noqa: E402
from powerups.layout import COLUMNS  # noqa: E402

RIGHT, LOW, WRAP = 224, 240, 32


def main(games, out):
    found = {}
    for run in ("four-seed1", "four-seed2"):
        n = dict.fromkeys(("play", "play_corner", "lost_elsewhere", "lost_elsewhere_corner", "fights", "fights_begun_in_corner", "fights_lost_in_corner"), 0)
        files = sorted(glob.glob(os.path.join(games, "games", run + "-40M", "*.npz")))
        assert len(files) == 100
        for path in files:
            with np.load(path) as z:
                c = dict(zip(COLUMNS, z["steps"].T))
            x, y = (np.where(c[k] < WRAP, c[k] + 256, c[k]) for k in "xy")
            play, corner, fight = c["plays"] > 0, (x >= RIGHT) & (y >= LOW), c["boss"] > 0
            n["play"] += int(play.sum())
            n["play_corner"] += int((play & corner).sum())
            for i in np.flatnonzero(np.diff(c["lives"]) < 0):  # the row before the count falls; the ship's last row in play is at or before it
                last = np.flatnonzero(play[: i + 1])[-1]
                if fight[last]:
                    n["fights"] += 1
                    begun = last - np.argmin(fight[: last + 1][::-1]) + 1
                    n["fights_begun_in_corner"] += int(corner[begun])
                    n["fights_lost_in_corner"] += int(corner[last])
                else:
                    n["lost_elsewhere"] += 1
                    n["lost_elsewhere_corner"] += int(corner[last])
        found[run] = n
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(found, indent=1) + "\n")
    print(found)


if __name__ == "__main__":
    main(*sys.argv[1:3])
