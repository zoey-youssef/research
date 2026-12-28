"""Does the corner go with fewer lost ships? Counted on the test games after the results; no mark reads it.

    <a python with numpy> -B analysis/corner_lost.py <out.json> <test games folder>...

Before the first mini-boss only: minutes of play in the bottom right corner (`corner.py`'s) and elsewhere, and the ships whose last row in play was there. "alike" weighs both places by the same mix of stretches
of the area (a sixth each of the ground covered), so that a ship which sits in the corner in the easy stretches only gains nothing by it. The range is for luck in the games: whole games are drawn again. "without": the difference with each
stretch left out in turn, and the minutes and ships of the corner there: whether one stretch makes the result."""

import glob
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.dont_write_bytecode = True
from powerups.layout import COLUMNS  # noqa: E402

X, Y, STEP_S, DRAWS, PARTS = 224, 240, 4 / 59.82, 4000, 6


def one(path, ends):
    """[[(minutes, ships) in the corner, elsewhere] for each stretch] of a game."""
    with np.load(path) as z:
        c = dict(zip(COLUMNS, z["steps"].T))
    x, y = (np.where(c[k] < 32, c[k] + 256, c[k]) for k in "xy")
    play, fight = c["plays"] > 0, c["boss"] > 0
    ok = play & ~np.maximum.accumulate(fight)
    away, part = (~((x >= X) & (y >= Y))).astype(int), np.searchsorted(ends, c["place"], side="right")
    out = np.zeros((PARTS, 2, 2))
    np.add.at(out[..., 0], (part[ok], away[ok]), STEP_S / 60)
    for i in np.flatnonzero(np.diff(c["lives"]) < 0):
        last = np.flatnonzero(play[: i + 1])[-1]
        if ok[last]:
            out[part[last], away[last], 1] += 1
    return out


def rates(n):
    """Ships lost a minute (in the corner, elsewhere) as played, and with the same mix of stretches."""
    plain = n[:, :, 1].sum(0) / n[:, :, 0].sum(0)
    use = (n[:, :, 0] > 0.5).all(1)
    w = n[use, :, 0].sum(1) / n[use, :, 0].sum()
    return plain, (n[use, :, 1] / n[use, :, 0] * w[:, None]).sum(0)


def main(out, *folders):
    found, rng = {}, np.random.default_rng(0)
    for folder in folders:
        for at in sorted(glob.glob(os.path.join(folder, "games", "four-seed*-[468]0M"))):
            files = sorted(glob.glob(os.path.join(at, "*.npz")))
            assert len(files) == 100, at
            places = []
            for p in files:
                with np.load(p) as z:
                    c = dict(zip(COLUMNS, z["steps"].T))
                places.append(c["place"][(c["plays"] > 0) & ~np.maximum.accumulate(c["boss"] > 0)])
            ends = np.quantile(np.concatenate(places), np.arange(1, PARTS) / PARTS)
            games = np.stack([one(p, ends) for p in files])
            plain, alike = rates(games.sum(0))
            drawn = np.array([(lambda r: r[0] - r[1])(rates(games[rng.integers(0, 100, 100)].sum(0))[1]) for _ in range(DRAWS)])
            total, less = games.sum((0, 1)), []
            for part in range(PARTS):
                kept = np.delete(games, part, 1)
                again = [(lambda r: r[0] - r[1])(rates(kept[rng.integers(0, 100, 100)].sum(0))[1]) for _ in range(DRAWS)]
                now = rates(kept.sum(0))[1]
                less.append({"difference": [round(float(v), 3) for v in (now[0] - now[1], *np.quantile(again, (0.025, 0.975)))], "corner_minutes": round(float(games[:, part, 0, 0].sum()), 1), "corner_ships": int(games[:, part, 0, 1].sum())})
            found[os.path.basename(at)] = {"minutes": total[:, 0].round(1).tolist(), "ships": total[:, 1].astype(int).tolist(), "per_min": plain.round(3).tolist(), "alike": alike.round(3).tolist(), "difference": [round(float(v), 3) for v in (alike[0] - alike[1], *np.quantile(drawn, (0.025, 0.975)))], "without": less}
            print(os.path.basename(at), found[os.path.basename(at)])
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(found, indent=1) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
