"""How an agent plays Gunhed, from the rows and decisions of its stored test games: asked after the results were read, and no mark reads it. collect.py calls `one`."""

import glob
import os

import numpy as np

from boss import settings
from gthrl import envs
from powerups.layout import COLUMNS

FPS, AT = 59.82, (2000, 4000, 5000, 100_000)
"""``AT``: places in the first area, in pixels scrolled; its second section begins at 100,000."""
RIGHT, LOW, WRAP = 224, 240, 32
"""The bottom right corner: about the last 64 pixels at the right and the last 60 at the bottom. A stored number under 32 lies past 255."""


def one(folder):
    """What 100 stored games of Gunhed in ``folder`` show. Shares are of the decisions while a ship plays."""
    config = envs.game_config("gunhed")
    decoded = [config.decode(a) for a in range(config.n_actions)]
    slot = config.slots.index(settings.SHOT_SLOT)
    holds, way = np.array([bool(b >> slot & 1) for _, b in decoded]), np.array([d for d, _ in decoded])
    files = sorted(glob.glob(os.path.join(folder, "*.npz")))
    assert len(files) == 100, (folder, len(files))
    n, reach, lost = dict.fromkeys(("play", "shot", "presses", "still", "corner", "corner_lost", "first_section"), 0), [], []
    for f in files:
        with np.load(f) as z:
            assert z["steps"].shape[1] == len(COLUMNS)
            c = dict(zip(COLUMNS, z["steps"].T))
        a, on = c["action"].astype(int), c["plays"] > 0
        x, y = (np.where(c[k] < WRAP, c[k] + 256, c[k]) for k in "xy")
        shot, corner = holds[a], (x >= RIGHT) & (y >= LOW)
        n["play"] += int(on.sum())
        n["shot"] += int((shot & on).sum())
        n["presses"] += int((shot[1:] & ~shot[:-1] & on[1:]).sum())
        n["still"] += int(((way[a] == 0) & on).sum())
        n["corner"] += int((corner & on).sum())
        for i in np.flatnonzero(np.diff(c["lives"]) < 0):  # the row before the count falls; the ship's last row in play is at or before it
            last = np.flatnonzero(on[: i + 1])[-1]
            lost.append(int(c["place"][last]) - 1_000_000)
            n["corner_lost"] += int(corner[last])
            n["first_section"] += int(lost[-1] < 100_000)
        far = np.maximum.accumulate(np.where(c["place"] > 0, c["place"] - 1e6, 0))
        reach.append([float(c["score"][np.argmax(far >= q)]) if (far >= q).any() else None for q in AT])
    there = [[r[i] for r in reach if r[i] is not None] for i in range(len(AT))]
    return {
        "shot_held": n["shot"] / n["play"], "shot_presses_per_s": n["presses"] / (4 * n["play"] / FPS), "no_direction": n["still"] / n["play"], "in_the_corner": n["corner"] / n["play"], "ships_lost": len(lost), "lost_in_first_section": n["first_section"] / len(lost), "lost_in_the_corner": n["corner_lost"] / len(lost),
        "median_place_of_a_lost_ship": float(np.median(lost)), "reached": {str(q): {"games": len(v), "score_there": sum(v) / len(v) if v else None} for q, v in zip(AT, there)},
    }
