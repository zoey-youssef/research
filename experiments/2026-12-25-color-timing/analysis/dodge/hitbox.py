"""Where a bullet must be to hit the ship (box.json).

    hitbox.py frames    the recordings, frame by frame: the bullets that vanished as a ship was lost, and all that did no harm -> OUT/frames.npz, and how many of each lie in the box
    hitbox.py try       the box on the traced games of all players, whose places are known every 2 frames only"""

import glob
import os
import sys

import measure as M
import numpy as np
from games import SAFE_ROWS, Game
from places import BOX, OUT, P

NEAR = 24


def inside(w, grow=0):
    """bool per path [k, steps, 2]: whether one of its places lies in the box."""
    (a, b, c, d), x, y = BOX, w[..., 0], w[..., 1]
    return ((x >= a - grow) & (x <= b + grow) & (y >= c - grow) & (y <= d + grow)).any(1)


def frames():
    import tracing as T

    R, e = T.R, T.env.base(T.make_context().spec)
    e.reset(seed=0)
    core, hits, harmless, none = e.unwrapped._core, [], [], 0
    for x in T.read_json(P["recordings"]):
        last, since, bombs = None, 0, 0
        for m in T.load(core, x["folder"]):
            core.run_inputs([(m, 1)])
            memory = bytes(core.memory(2))
            r, b = dict(zip(R.COLUMNS, R.ram(memory))), R.bullets(memory)
            plays = r["state"] == 17 and r["playing"] and r["lives"] > 0
            if last and last[0]["state"] == 17 and last[0]["playing"] and last[0]["lives"] > 0 and r["stage"] == last[0]["stage"]:
                was, there = last
                ship = np.array([r["x"] - was["x"], r["y"] - was["y"]])
                place = {a: np.array([v[0] - was["x"], R.HIGH - v[1] - was["y"]]) for a, v in there.items()}
                to = {a: place[a] + (there[a][2], -there[a][3]) - ship for a in there}  # a frame on, for both
                stays = {a for a in there if a in b and np.hypot(b[a][0] - there[a][0], b[a][1] - there[a][1]) <= 12}
                if plays and since > 2 * SAFE_ROWS and was["safe"] <= 0:
                    harmless += [to[a] for a in stays if np.abs(place[a]).max() < NEAR]
                elif not plays and r["playing"]:
                    went = [a for a in there if a not in stays and np.abs(place[a]).max() < NEAR + 1]
                    if went:
                        hits.append(to[min(went, key=lambda a: np.abs(place[a]).max())])
                    else:
                        none += 1
            since = since + 1 if plays and r["bombs"] >= bombs else 0
            bombs, last = r["bombs"], (r, b)
    np.savez(OUT + "/frames.npz", hits=np.array(hits), harmless=np.array(harmless))
    h, q = (np.array(v)[:, None] for v in (hits, harmless))
    print("%d hits, %d times the steering ended without a bullet that went (scenes)" % (len(h), none))
    for grow in (-2, 0, 2):
        print("box grown by %d: %d of %d hits, %d of %d harmless" % (grow, inside(h, grow).sum(), len(h), inside(q, grow).sum(), len(q)))


def attempt():
    for s in sorted(os.listdir(OUT + "/traces")):
        hits, harmless, lost = [], [], 0
        for p in sorted(glob.glob("%s/traces/%s/*.npz" % (OUT, s))):
            g = Game(p)
            bullets = M.tracks(g.b, None, 24)
            killer = set(M.killers(g, bullets).values())
            lost += len(g.lost)
            for n, t in enumerate(bullets):
                r = t[:, 0].astype(int)
                d = t[:, 2:4] - np.stack([g.x[r], g.y[r]], 1)
                if n in killer:
                    hits.append(d[-1] + t[-1, 4:6] * np.arange(3)[:, None])
                k = np.flatnonzero(g.open[r[:-1]] & g.steer[r[1:]] & (np.abs(d[:-1]).max(1) < 40))
                harmless += list(d[k, None] + (d[k + 1] - d[k])[:, None] * np.array([0, 0.5, 1])[:, None])
        h, q = np.array(hits), np.array(harmless)
        print("%-15s %3d lost, %3d to a bullet; of these in the box %d, grown by 2 %d | harmless near by %d, in the box %d, shrunk by 2 %d" % (s, lost, len(h), inside(h).sum(), inside(h, 2).sum(), len(q), inside(q).sum(), inside(q, -2).sum()))


if __name__ == "__main__":
    {"frames": frames, "try": attempt}[sys.argv[1]]()
