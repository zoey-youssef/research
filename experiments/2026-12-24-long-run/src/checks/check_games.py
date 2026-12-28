"""Which snapshot plays what, how the actions are chosen, and the lock (`boss.games`, `boss.jobs`, `boss.along`, `boss.report`)."""

import json
import os
import subprocess
import sys
import tempfile
import types

import numpy as np

KIND = "identity, hand-worked, Monte Carlo"
WHAT = "a stage's four snapshots share out every kind's games as plan.md counts them, none twice and none left, the last one has the filmed game and a starting agent plays them all; the likeliest move is taken with bombs exactly as often as sampled, and a game without bombs keeps the other actions' odds; the held-out places use only wins that have the part; a dead process's lock is taken over and a living one's isn't; a trend needs three stages"


def shares():
    from boss import games, settings
    from checks.check_starts import manifest

    sc, four = settings.FULL, settings.SNAPSHOTS
    with tempfile.TemporaryDirectory() as d:
        points = manifest(d, (104, 115, 112, 109, 129, 132, 120, 118, 110, 110))
        for i, p in enumerate(points.points):
            p["file"] = "f%d" % i
        os.makedirs(d + "/held")
        held = manifest(d + "/held", (105, 112, 118))
        for w in held.wins:
            for i, p in enumerate(held.by[w]):
                p["file"] = "%s:%g:%g" % (w, p["before_clear"], p["before_boss"])
        every = {k: games.places(points, sc, k, held) for k in games.KINDS}
    counts = {games.FULL: (100, 25), games.REACH: (300, 300), games.GREEDY: (300, 75), games.NO_BOMB: (300, 75), games.HELD: (100, 25), games.FIXED: (1052, 1052)}
    for kind, (whole, each) in counts.items():
        keys = lambda gs: [(g["place"], g["seed"]) for g in gs]  # noqa: E731
        want, parts = keys(every[kind]), [keys(games.share(sc, kind, every[kind], (k,))) for k in range(four)]
        assert len(want) == len(set(want)) == whole and [len(p) for p in parts] == [each] * four, (kind, len(want), [len(p) for p in parts])
        assert sorted(sum(parts, [])) == sorted(want * (four if each == whole else 1)), kind
        assert keys(games.share(sc, kind, every[kind], tuple(range(four)))) == want
    assert any(g["seed"] == games.FILMED for g in games.share(sc, games.FULL, every[games.FULL], (four - 1,)))
    assert [g["file"] for g in every[games.GREEDY]] == [g["file"] for g in every[games.REACH]]
    used = {}
    for g in every[games.HELD]:
        win, clear, boss = g["file"].split(":")
        used.setdefault(g["place"][:2], set()).add(win)
        far = 10 * (int(g["place"][1]) + 1)
        assert far <= float(clear) < far + 10 and float(boss) < 0, g
    assert used == {"H6": set(held.wins), "H7": set(held.wins), "H8": set(held.wins) - ({"win00"} if not any(90 <= p["before_clear"] < 100 and p["before_boss"] < 0 for p in held.by["win00"]) else set())}, used
    at = games.kinds_at(sc, "100M")
    last, other = (types.SimpleNamespace(shares=(k,)) for k in (3, 0))
    assert games.FIXED in at(last) and games.FIXED not in at(other) and games.FIXED not in games.kinds_at(sc, "80M")(last)


def manners():
    import torch
    from boss import jobs

    torch.manual_seed(0)
    logits = torch.randn(5, 12) * 2
    bomb = np.array([i % 3 == 0 for i in range(12)])
    policy = lambda *a: (logits, torch.zeros(5), None)  # noqa: E731
    p = torch.softmax(logits, -1)
    greedy = torch.softmax(jobs.Manner(policy, bomb, jobs.GREEDY)()[0], -1)
    assert torch.allclose(greedy[:, bomb].sum(-1), p[:, bomb].sum(-1), atol=1e-6) and ((greedy > 0).sum(-1) == 2).all()
    for side in (bomb, ~bomb):
        assert (greedy[:, side].argmax(-1) == p[:, side].argmax(-1)).all()
    none = torch.softmax(jobs.Manner(policy, bomb, jobs.NO_BOMB)()[0], -1)
    assert (none[:, bomb] == 0).all() and torch.allclose(none[:, ~bomb], p[:, ~bomb] / p[:, ~bomb].sum(-1, keepdim=True), atol=1e-6)
    drawn = torch.multinomial(greedy[:1], 20_000, replacement=True)[0]
    assert abs(float(torch.as_tensor(bomb)[drawn].float().mean()) - float(p[0, bomb].sum())) < 0.02


def lock():
    from boss import alone, along

    with tempfile.TemporaryDirectory() as d:
        ctx = types.SimpleNamespace(path=lambda *p: os.path.join(d, *p))
        p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
        try:
            import psutil

            with open(ctx.path(along.LOCK), "w") as f:
                json.dump({"pid": p.pid, "created": psutil.Process(p.pid).create_time()}, f)
            for _ in range(2):
                try:
                    with alone.Alone(ctx.path(along.LOCK)):
                        raise AssertionError("a living process's lock was taken")
                except alone.Busy:
                    pass
        finally:
            p.kill()
            p.wait()
        with alone.Alone(ctx.path(along.LOCK)):
            assert os.path.exists(ctx.path(along.LOCK))
        assert not os.path.exists(ctx.path(along.LOCK))
        open(ctx.path(along.LOCK), "w").close()
        try:
            with alone.Alone(ctx.path(along.LOCK)):
                raise AssertionError("a lock that is being written was taken")
        except alone.Busy:
            pass
        os.utime(ctx.path(along.LOCK), (0, 0))
        with alone.Alone(ctx.path(along.LOCK)):
            pass


def trends():
    from boss import games, report

    s = lambda k, n=1200: {"games": {games.REACH: {"all": {"last_form": k, "games": n}}}}  # noqa: E731
    told = lambda *ks: report.trend({"start": s(ks[0]), **{str(i): s(k) for i, k in enumerate(ks[1:])}}, games.REACH)  # noqa: E731
    assert told(200, 260, 260, 260) == "more" and told(200, 260, 200, 260) == told(200, 240, 240, 240) == "no change that lasts" and told(200, 150, 150, 150) == "fewer" and told(200, 260, 260) == "too few stages"
    low, high = report.interval(62, 300)
    assert abs(low - 0.1649) < 1e-3 and abs(high - 0.2560) < 1e-3, (low, high)


def run(smoke):
    shares()
    manners()
    lock()
    trends()
    return "6 kinds shared out over 4 snapshots"
