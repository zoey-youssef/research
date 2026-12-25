"""Painted bullets and the picture an agent sees (`bullets.paint`, `bullets.game`)."""

import numpy as np

KIND = "hand-worked, property"
WHAT = "a painted bullet changes its own pixels only, wherever it is, and lands where it should; a path is followed over 16 frames and dropped when two bullets come close; a bullet's middle on the upright picture by hand; the picture an agent sees is halved and rounded as the harness does it (the games compare it with the real one too)"


def run(smoke):
    from bullets import game as G
    from bullets import paint as P

    rng = np.random.default_rng(0)
    pictures = rng.integers(0, 200, (8, G.HIGH, G.WIDE, 3), dtype=np.uint8)
    mine = np.zeros((16, 16), bool)
    mine[6:10, 5:11] = True
    images = {3600: (np.full((16, 16, 3), 255, np.uint8), mine)}
    for _ in range(50):
        end = rng.integers((10, 10), (G.WIDE - 10, G.HIGH - 10))
        path = np.stack([rng.integers(-40, 40, 8), rng.integers(-40, 40, 8), np.full(8, 3600)], 1)
        path[-1, :2] = 0
        out = P.paint(pictures, path, end, images)
        for f in range(8):
            want = {(int(end[1] + path[f, 1]) - 8 + r, int(end[0] + path[f, 0]) - 8 + c) for r, c in np.argwhere(mine)}
            assert {tuple(int(v) for v in q) for q in np.argwhere((out[f] != pictures[f]).any(-1))} == {q for q in want if 0 <= q[0] < G.HIGH and 0 <= q[1] < G.WIDE}
        ship = rng.integers((10, 40), (214, 300))
        ends = P.ends(ship, rng)
        if ends is not None:
            near, far = (np.hypot(*(e - ship)) for e in ends)
            assert 10 < near < G.NEAR and far > P.CLEAR
    rows = [(np.array([[100 + 2 * t, 50 + 3 * t], [20, 300 - t]]), np.array([3597 + t, 3600])) for t in range(16)]
    paths = P.follow(rows)
    assert len(paths) == 2 and paths[0][-1] == [0, 0, 3612] and paths[0][0] == [2 * (2 - 15), 3 * (2 - 15), 3599], paths
    rows[5] = (np.concatenate([rows[5][0], [[111, 64]]]), np.array([3602, 3600, 3601]))
    assert len(P.follow(rows)) == 1

    s = np.zeros(5, G.SPRITE)
    s[0] = (0, 0, 32, 244, 100, 1, 1, 0, 0, 3600)
    s[1] = (0, 0, 80, 244, 100, 1, 1, 0, 0, 3600)
    s[2] = (0, 0, 32, 400, 100, 1, 1, 0, 0, 3600)
    s[3] = (0, 0, 32, 244, 100, 1, 1, 0, 0, 3618)
    s[4] = (0, 0, 32, 244, -9, 1, 1, 0, 0, 3600)  # its middle is a pixel off the picture
    i, at = G.balls(s)
    assert i.tolist() == [0] and at.tolist() == [[108, 68]]
    a = np.zeros((G.HIGH, G.WIDE, 3), np.uint8)
    b = a.copy()
    a[0, 0], b[0, 1], b[1, 0] = 10, 20, 31
    assert G.seen(a, b)[0, 0] == ((((10 + 31 + 1) >> 1) + ((20 + 0 + 1) >> 1) + 1) >> 1) and G.seen(a, b).sum() == G.seen(a, b)[0, 0]
    return "50 painted bullets, 16 frames followed"
