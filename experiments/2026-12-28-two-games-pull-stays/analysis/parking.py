"""Whether the agents park in Gunhed, from the steps of the stored test games: counted after the results were read, and no mark reads it. Writes parking.json, beside this file. Run once, on the Mac:

    <the run's venv>/bin/python -B parking.py where.json

where.json names the folder of 100 stored games (*.npz) of each agent: {"teachers": [agent 1, agent 2], "stays 10M": [...], "stays 20M": [...], "stored 10M": [...], "stored 20M": [...]}. The teachers are numbered as in
their own run, so agent 1's teacher is the second."""

import glob
import json
import os
import sys
from collections import deque

import numpy as np

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
from powerups.layout import COLUMNS  # noqa: E402

STEP_S = 4 / 59.82
"""A step: 4 frames."""
NEAR, LONG_S = 16, 5
"""A stay: consecutive steps in which the ship keeps within so many pixels each way. One of `LONG_S` seconds or more counts as parked."""
RIGHT, LOW, WRAP = 232, 256, 32
"""The bottom right corner, about 24 by 44 pixels. A stored number under 32 lies past 255. ``unmoved`` below: steps after which the ship is where it was, also when it pushes against an edge."""


def stays(x, y):
    """For every step, the length in steps of the longest stay that it is part of."""
    n, start, best = len(x), 0, np.zeros(len(x), int)
    queues = [(deque(), v, s) for v in (x, y) for s in (1, -1)]  # sliding maximum of v and of -v
    ends = np.zeros(n, int)  # the last step of the stay that begins at each step
    for i in range(n):
        for q, v, s in queues:
            while q and s * v[q[-1]] <= s * v[i]:
                q.pop()
            q.append(i)
        while any(queues[k][1][queues[k][0][0]] - queues[k + 1][1][queues[k + 1][0][0]] > NEAR for k in (0, 2)):
            for q, _, _ in queues:
                if q[0] == start:
                    q.popleft()
            start += 1
        ends[start] = i
    for a in np.flatnonzero(ends >= np.arange(n)):
        best[a : ends[a] + 1] = np.maximum(best[a : ends[a] + 1], ends[a] + 1 - a)
    return best


def one(folder):
    files = sorted(glob.glob(os.path.join(folder, "*.npz")))
    if len(files) != 100:
        raise SystemExit("%s: %d games" % (folder, len(files)))
    play = pairs = unmoved = corner = parked = longest = 0
    for f in files:
        with np.load(f) as z:
            c = dict(zip(COLUMNS, z["steps"].T))
        on = c["plays"] > 0
        x, y = (np.where(c[k] < WRAP, c[k] + 256, c[k]).astype(int) for k in "xy")
        play, corner = play + int(on.sum()), corner + int(((x >= RIGHT) & (y >= LOW) & on).sum())
        both = on[1:] & on[:-1]
        pairs, unmoved = pairs + int(both.sum()), unmoved + int(((np.diff(x) == 0) & (np.diff(y) == 0) & both).sum())
        cut = np.flatnonzero(np.diff(np.concatenate(([0], on.astype(int), [0]))))
        for a, b in zip(cut[::2], cut[1::2]):  # a ship's own steps
            s = stays(x[a:b], y[a:b]) * STEP_S
            parked, longest = parked + int((s >= LONG_S).sum()), max(longest, float(s.max()))
    return {"unmoved": round(unmoved / pairs, 4), "parked": round(parked / play, 4), "longest_stay_s": round(longest, 1), "in_the_corner": round(corner / play, 4)}


def check():
    x = np.array([0, 3, 16, 17, 40, 41, 42, 90])
    assert stays(x, np.zeros(8, int)).tolist() == [3, 3, 3, 3, 3, 3, 3, 1] and stays(np.zeros(8, int), x).tolist() == [3, 3, 3, 3, 3, 3, 3, 1]
    rng = np.random.default_rng(1)
    for _ in range(200):
        x, y = rng.integers(0, 40, 30), rng.integers(0, 40, 30)
        by_hand = [max(b - a for a in range(i + 1) for b in range(i + 1, 31) if np.ptp(x[a:b]) <= NEAR and np.ptp(y[a:b]) <= NEAR) for i in range(30)]
        assert stays(x, y).tolist() == by_hand


def main(where):
    check()
    with open(where, encoding="utf-8") as f:
        out = {who: [one(folder) for folder in folders] for who, folders in json.load(f).items()}
    with open(os.path.join(HERE, "parking.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out))


if __name__ == "__main__":
    main(*sys.argv[1:2])
