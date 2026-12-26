"""Made-up games with known answers. A ship at (100, 200) and bullets by hand; the rows are 2 frames apart."""

import os
import tempfile
import types

import measure as M
import numpy as np
from games import Game
from survival import count


def game(n, ship, bullets=(), enemies=(), lost=(), bombed=(), boss=False):
    """bullets: (first row, row after the last, x, y, across, down); enemies: (first row, row after the last, x, y, health)."""
    g = types.SimpleNamespace(n=n, x=np.array([ship(i)[0] for i in range(n)], float), y=np.array([ship(i)[1] for i in range(n)], float), lost=list(lost))
    g.steer, g.open, g.playing, g.moves = (np.ones(n, bool) for _ in range(4))
    g.boss, g.stage, g.bombed = np.full(n, boss), np.zeros(n, int), np.isin(np.arange(n), list(bombed))
    for i in lost:
        g.steer[i:] = g.open[i:] = False
    flat = lambda rows: np.array(sorted(rows), float).reshape(-1, 6)  # noqa: E731
    g.b = flat([(r, s, x + 2 * u * (r - a), y + 2 * v * (r - a), u, v) for s, (a, z, x, y, u, v) in enumerate(bullets) for r in range(a, z)])
    g.e = flat([(r, s, x, y, h, h) for s, (a, z, x, y, h) in enumerate(enemies) for r in range(a, z)])
    return g


def check(name, got, want):
    if got != want:
        raise SystemExit("%s: %s, not %s" % (name, got, want))
    print("ok", name)


still, down = lambda i: (100, 200), (0, 50, 100, 100, 0, 3)  # the bullet comes straight down on the ship
threats = lambda g: [t[:2] for t in M.dodging(g)[0]]  # noqa: E731
causes = lambda g: [x[0] for x in M.dodging(g)[1]]  # noqa: E731

g = game(60, still, [(0, 16, 100, 100, 0, 3)], lost=[16])
check("hit", (threats(g), causes(g)), ([(1, 0)], ["threat"]))
check("dodged by far", threats(game(60, lambda i: (100 + min(3 * i, 40), 200), [down])), [(0, 0)])
check("dodged closely", threats(game(60, lambda i: (100 + min(i, 9), 200), [down])), [(0, 1)])
check("never a threat", threats(game(60, still, [(0, 50, 120, 100, 0, 3)])), [])
check("a bomb", threats(game(60, still, [(0, 12, 100, 100, 0, 3)], bombed=range(8, 24))), [(-1, 0)])
check("lost to another", sorted(threats(game(60, still, [(0, 16, 100, 100, 0, 3), (4, 40, 100, 140, 0, 1.8)], lost=[16]))), [(-1, 0), (1, 0)])
g = game(60, lambda i: (100 if i < 14 else 112, 200), [(0, 16, 112, 108, 0, 3)], lost=[16])
g.open[14:] = False  # in the last rows it would be a threat after all
check("flown into", (threats(g), causes(g)), ([], ["flown into"]))
check("at the edge", causes(game(60, still, [(0, 16, 107, 100, 0, 3)], lost=[16])), ["at the edge"])
check("unclear", causes(game(60, still, lost=[16])), ["unclear"])

g = game(60, still, enemies=[(0, 20, 50, 100, 10), (0, 59, 60, 100, 10), (5, 15, 70, 400, 10), (0, 30, 80, 100, 10), (0, 20, 80, -12, 10)], bombed=[29])
check("shot down, there at the end, never seen, bombed, shot at the edge", M.enemies(g), {"down": 2, "left": 0, "bomb": 1})
e = game(60, still)
e.e = np.array([(r, 0, 50, 300 + 3 * r, 10, 10) for r in range(25)], float)
check("left", M.enemies(e), {"down": 0, "left": 1, "bomb": 0})
check("on the picture", M.screen(g)["way"][0].tolist(), [2.0, 3.0, 0.0])

w = count.draws(4)
check("a range over games", M.ranged([1, 1, 1, 1], [2, 2, 2, 2], w), [0.5, 0.5, 0.5])
low, high = M.ranged([0, 10, 0, 10], [10, 10, 10, 10], w)[1:]
check("games that differ make it wide", low < 0.2 and high > 0.8, True)
check("nothing to share", M.ranged([0] * 4, [0] * 4, w), [None] * 3)

g = game(1000, lambda i: (100 + min(3 * i, 40), 200), [down], boss=True)
check("seconds since the boss came", [t[4] for t in M.dodging(g)[0]], [0.0])
two = [[(0, 0, 0, 1, 20.0), (0, 0, 0, 1, 20.0), (1, 0, 0, 1, 25.0), (-1, 0, 0, 1, 25.0)]] * 4
got = M.dodged(two, lambda t: True, [1.0] * 4, w)
check("bounds", [got[k][0] for k in ("dodged", "if_all_hit", "if_none_hit")], [0.6667, 0.5, 0.75])


# A made-up trace, read as a real one is.
COLUMNS = ("lives", "power", "power_time", "safe", "state", "boss", "stage", "bombs", "playing", "score", "x", "y", "action", "scroll0", "scroll1", "scroll2")
n = 900
rows = {k: np.zeros(n) for k in COLUMNS}
rows.update(lives=np.full(n, 3.0), state=np.full(n, 17.0), bombs=np.full(n, 2.0), playing=np.ones(n), scroll1=np.r_[np.arange(500.0), np.full(n - 500, 499.0)])
rows["state"][200:240], rows["lives"][230:] = 1, 2  # a ship is lost at row 200, and leaves the count of lives at 230
rows["bombs"][400:] = 1  # a bomb is dropped at row 400
rows["state"][600:620] = 1  # a scene: no ship is lost
rows["safe"][700:710] = 5  # nothing can hit it
rows["playing"][850:] = 0
with tempfile.TemporaryDirectory() as d:
    path = os.path.join(d, "1.npz")
    np.savez(path, ram=np.stack([rows[k] for k in COLUMNS], 1), columns=COLUMNS, bullets=np.array([(5, 0, 1, 2, 0, 3), (5, 1, 3, 4, 0, 3), (7, 0, 1, 8, 0, 3)], np.float32), enemies=np.zeros((0, 6), np.float32))
    g = Game(path)
runs = lambda x: [(int(a[0]), int(a[-1]) + 1) for a in np.split(np.flatnonzero(x), np.flatnonzero(np.diff(np.flatnonzero(x)) > 1) + 1)]  # noqa: E731
check("lost ships, not scenes", g.lost, [200])
check("can be steered", runs(g.steer), [(0, 200), (240, 600), (620, 850)])
check("a bomb closes 2 s", runs(g.bombed), [(399, 460)])
check("can be hit", runs(g.open), [(60, 200), (300, 399), (460, 600), (680, 700), (710, 850)])
check("the picture scrolls", runs(g.moves), [(1, 500)])
check("bullets of a row", [len(g.bullets(i)) for i in (4, 5, 6, 7)], [0, 2, 0, 1])
print("all ok")
