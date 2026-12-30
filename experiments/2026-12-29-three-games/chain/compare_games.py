"""The same test games from two machines: compare_games.py <one folder of games> <the other> [<out.json>]. Each game's result, buttons and stored odds (how likely every action was).

"identical": the same buttons and result. A game that parts: the first decision with another button, and the odds' largest difference up to there, where both still saw the same pictures. If that is of the
size of rounding, and the drawn number lay that close to the edge between two buttons, rounding alone sent it another way. Exit 0 if every game is identical, 3 if all that part do so by rounding, else 1."""

import json
import os
import sys

import numpy as np

ROUNDING = 1e-4
"""The load check of the committed code allows as much between two machines in the network's outputs."""
LEAVE = ("seconds", "load_gap")


def read(folder, seed):
    with open(os.path.join(folder, seed + ".json"), encoding="utf-8") as f:
        told = {k: v for k, v in json.load(f).items() if k not in LEAVE}
    with np.load(os.path.join(folder, seed + ".npz")) as z:
        return told, z["decisions"].astype(int), z["odds"].astype(np.float64), z["odds_of"].astype(int), z["steps"]


def game(a, b):
    (ta, da, oa, of, sa), (tb, db, ob, of_b, sb) = a, b
    n = min(len(da), len(db))
    apart = np.flatnonzero(da[:n] != db[:n])
    k = int(apart[0]) if len(apart) else n
    same = not len(apart) and len(da) == len(db)
    out = {"decisions": [len(da), len(db)], "identical": same and ta == tb, "odds_apart": float(np.abs(oa[: min(k + 1, n)] - ob[: min(k + 1, n)]).max()), "result": {k: [ta[k], tb[k]] for k in ("score", "frames", "return", "distance")}}
    if not np.array_equal(of, of_b):
        return {**out, "odds_apart": float("inf")}
    if same:
        return {**out, "steps_apart": 0.0 if sa.shape != sb.shape else float(np.abs(np.nan_to_num(sa) - np.nan_to_num(sb)).max())}
    if len(apart):  # the draw picks by the odds' running sum: the two buttons are neighbours in it when rounding did it
        i, j = sorted(int(np.flatnonzero(of == d[k])[0]) for d in (da, db))
        out.update(parts_at=k, between=float(oa[k][i + 1 : j].sum()))
    return out


def main(one, other, out=None):
    seeds = sorted(f[:-5] for f in os.listdir(one) if f.endswith(".json"))
    if not seeds or seeds != sorted(f[:-5] for f in os.listdir(other) if f.endswith(".json")):
        raise SystemExit("the folders don't hold the same games")
    found = {s: game(read(one, s), read(other, s)) for s in seeds}
    parts = {s: x for s, x in found.items() if not x["identical"]}
    by_rounding = all("parts_at" in x and x["odds_apart"] <= ROUNDING and x["between"] <= ROUNDING for x in parts.values())
    told = {"games": len(found), "identical": len(found) - len(parts), "odds_apart": max(x["odds_apart"] for x in found.values()), "by_rounding": by_rounding, "parts": parts}
    print(json.dumps(told, indent=1))
    if out:
        with open(out, "w", encoding="utf-8") as f:
            json.dump({**told, "each": found}, f)
    return 0 if not parts else 3 if by_rounding else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
