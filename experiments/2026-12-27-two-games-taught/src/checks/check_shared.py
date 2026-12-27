"""One network on two games: what may share one (`boss.env.alike`), which environment plays what, this experiment's marks and the price in frames (`boss.shared`), by hand. The shared step itself is in
check_learner, the runs in the smoke."""


import json
import os
import subprocess
import sys
import tempfile
import types

KIND = "hand-worked, planted fault"
WHAT = "a reading waits for a whole training log; each game's gradient apart in the time log, on a made-up card; the measuring takes every practice game, in two halves that share none, where the old choice left out half; the marks of both games on both sides; the price in frames on made-up curves, with the luck between agents in its range; the stored agents' logs give the numbers of their own games; games whose buttons differ are refused; the groups of environments play the games in turn; the policy has one head and no input for the game"

M = 1_000_000


def curve(*ships):
    return [{"to": 4 * M * (k + 1), "ships": s} for k, s in enumerate(ships)]


def refused(f):
    try:
        f()
    except ValueError:
        return True
    return False


class Card:
    """Events on a card that does one thing after another: a launch takes as long as `busy` was told."""

    def __init__(self):
        self.t = 0.0

    def busy(self, ms):
        self.t += ms

    def event(self):
        card = self

        class Event:
            def record(self):
                self.at = card.t

            def elapsed_time(self, other):
                return other.at - self.at

            def query(self):
                return True

            def synchronize(self):
                pass

        return Event()


def timed():
    """Each game's gradient in the time log, on a made-up card: 10 and 30 ms and 5 for the step, of 16 minibatches; the update's own phase and epochs stay whole."""
    from boss import phases, stage

    card, rows = Card(), []
    times = phases.Parted("cpu", new_event=card.event)
    times.write = rows.append
    for it in range(1, 6):
        times.begin(iteration=it)
        with times.gpu("measuring"):
            card.busy(8 if it % 2 else 0)
        with times.span("update"), times.gpu("update"):
            for k in range(16):
                times.minibatch(k, 16)
                for name, ms in (("game 0", 10), ("game 1", 30), ("step", 5)):
                    card.busy(ms)
                    times.split(name)
                if k % 4 == 3:
                    times.lap()
    times.finish(cut=False)
    want = {"game 0": 0.16, "game 1": 0.48, "step": 0.08}
    assert len(rows) == 5 and all(abs(r["update_parts"][k] - v) < 1e-9 for r in rows for k, v in want.items()), rows[0]
    assert all(abs(r["gpu"]["update"] - 0.72) < 1e-9 and len(r["gpu"]["epochs"]) == 4 and abs(r["gpu"]["idle"]) < 1e-9 for r in rows), rows[0]
    got = stage.update_ms(rows)
    assert (got["update"], got["game 0"], got["game 1"], got["step"], got["measuring"]) == (720, 160, 480, 80, 4.8) and stage.update_ms([{"wall_s": 1}]) == {}, got
    off = phases.Parted("cpu")  # no card: nothing is timed, nothing breaks
    off.begin(iteration=1)
    off.minibatch(0, 16)
    off.split("step")
    off.finish(cut=False)
    assert "update_parts" not in off.last


def measured():
    """At the training's size, 8 environments a game and 128 steps: the measuring takes all of them, in two halves that share none. The places taken before, every second decision, left out half."""
    import torch
    from boss import learner

    for of in (torch.arange(128 * 16).reshape(128, 16)[:, on].reshape(-1) for on in (slice(0, 8), slice(8, 16))):
        envs = lambda at: set((at % 16).tolist())  # noqa: E731
        halves, whole = [learner.spread(of, 8, 256, k) for k in (0, 1)], learner.spread(of, 8, 512)
        assert [len(x) for x in (*halves, whole)] == [256, 256, 512] and all(len(set(x.tolist())) == len(x) for x in (*halves, whole))
        assert envs(whole) == envs(of) == envs(halves[0]) | envs(halves[1]) and not envs(halves[0]) & envs(halves[1]) and all(len(envs(x)) == 4 for x in halves)
        assert all(len(set((x // 16).tolist())) == 64 for x in (*halves, whole)) and max((whole // 16).tolist()) >= 126, "not spread over the rollout"
        assert len(envs(of[torch.arange(512) * 2])) == 4, "the old choice would pass"
    assert len(learner.spread(torch.arange(16), 1, 8, 1)) == 8


def waits():
    """The reading at 40M frames of a game waits for a log that ends early, and is written once it is whole: else its price would be that of 36M."""
    from boss import games, progress, settings
    from boss import shared as s

    row = lambda k: {"frames": 2 * k * M, "by_game": {g: {"frames": k * M, "counted": {"frames_before": s.FPS[g] * 60, "ships_before": 1 if k > 36 else 2}, "games": {"games": 1, "return": 5.0}} for g in s.MARKS}}  # noqa: E731
    with tempfile.TemporaryDirectory() as folder:
        at = lambda *p: os.path.join(folder, *p)  # noqa: E731
        ctx = types.SimpleNamespace(path=at, scale=settings.SCALES["full-4"], spec=types.SimpleNamespace(game="gunhed"), along=list(s.MARKS))
        of, runs = types.SimpleNamespace(run_dir=lambda n: at("trained", n)), ["four-seed1", "four-seed2"]
        found = {(r, "80M"): {"run": r, "snapshot_id": r, "ships_per_min": 1.3, "stage1_ships_per_min": 1.3} for r in runs}
        for r in runs:
            os.makedirs(at("trained", r))
            progress.append(at("trained", r, "feed.jsonl"), *map(row, range(1, 39 if r == runs[1] else 41)))
        assert s.settle(ctx, of, found, games.fresh) == ["80M"] and not os.path.exists(at("read")), "a reading from a log that isn't whole"
        progress.append(at("trained", runs[1], "feed.jsonl"), row(39), row(40))
        assert s.settle(ctx, of, found, games.fresh) == []
        got = progress.read_json(at("read", "four-80M.json"))
        assert [round(p["level"], 6) for p in got["price"]] == [1, 1] and got["reading"] == s.read("gunhed", [1.3, 1.3]), got


def run(smoke):
    from boss import env, model, progress, settings, stored
    from boss import shared as s
    from scoring import game as G

    cases = [
        ("gunbird", (1.77, 1.5), s.NONE), ("gunbird", (1.78, 1.5), s.UNCLEAR), ("gunbird", (1.96, 2.4), s.HEAVY), ("gunbird", (1.95, 2.4), s.UNCLEAR), ("gunbird", (1.36, 1.2), s.GAIN), ("gunbird", (1.37, 1.2), s.NONE),
        ("gunhed", (1.32, 1.32), s.NONE), ("gunhed", (1.33, 1.0), s.UNCLEAR), ("gunhed", (1.45, 1.45), s.HEAVY), ("gunhed", (1.44, 1.6), s.UNCLEAR), ("gunhed", (1.02, 1.02), s.GAIN), ("gunhed", (1.03, 1.02), s.NONE),
    ]
    for game, values, want in cases:
        assert s.read(game, values) == want, (game, values, s.read(game, values))
    assert refused(lambda: s.read("gunbird", (1.0,))) and refused(lambda: s.read("gunbird", (1.0, None)))
    for game, m in s.MARKS.items():  # the marks are the plan's: 10% over, 15% under the mean at 40M, and the mean at 20M
        half, whole = (sum(m["alone"][k]) / 2 for k in (20, 40))
        assert abs(m["none"] - 1.1 * whole) < 0.006 and abs(m["gain"] - 0.85 * whole) < 0.006 and abs(m["heavy"] - half) < 0.006, (game, half, whole)
        assert s.read(game, m["alone"][40]) == s.NONE, "the stored agents aren't as good as themselves"

    # The range holds what 5.5% of luck between agents can do: at 2.0, all from 1.89 to 2.11.
    falling, flat = curve(3.0, 2.5, 2.0, 1.5), curve(3.0, 2.1, 2.2, 1.9, 1.5)
    price = lambda level, *a: [v and v // M for v in (s.price(level, a)["from"], s.price(level, a)["to"])]  # noqa: E731
    assert price(2.0, falling, falling) == [12, 12] and price(2.0, flat, flat) == [8, 16] and price(2.0, falling, flat) == [8, 16], (price(2.0, falling), price(2.0, flat))
    assert price(2.4, falling) == [8, 8] and price(2.38, falling) == [8, 8] and price(2.36, falling) == [12, 8], price(2.36, falling)  # 2.5 is within 5.5% of the first two, and not of the last
    assert s.words(s.price(2.0, [flat])) == "8M to 16M frames alone" and s.factor(s.price(2.0, [flat]), 40 * M) == {"from": 2.5, "to": 5.0}
    assert s.words(s.price(1.55, [falling])) == "16M to over 16M frames alone" and s.factor(s.price(1.55, [falling]), 16 * M) == {"from": None, "to": 1.0}
    assert price(1.0, falling, flat)[0] is None and s.words(s.price(1.0, [falling, flat])) == "more than 16M frames alone"
    assert price(3.5, falling, flat)[1] is None and s.words(s.price(3.5, [falling, flat])) == "less than 4M frames alone"
    alone = s.stored()
    assert s.FPS == {g: G.GAMES[g].fps for g in s.MARKS}
    assert {g: [a[-1]["to"] // M for a in x] for g, x in alone.items()} == {"gunbird": [80, 80], "gunhed": [40, 40]}
    # From 32M to 40M as read before from the same logs (plan.md of 2026-12-27-gunhed-longer): 1.240 and 1.243.
    assert all(abs(sum(x["ships"] for x in a if x["to"] in (36 * M, 40 * M)) / 2 - w) < 0.01 for a, w in zip(alone["gunhed"], (1.240, 1.243))), "Gunhed's stored curve"

    # The table is made from the logs by the repo's own script.
    with tempfile.TemporaryDirectory() as folder:
        logs, out = {}, os.path.join(folder, "table.json")
        for game, n in (("gunbird", 2), ("gunhed", 3)):
            logs[game] = [os.path.join(folder, "%s%d.jsonl" % (game, k)) for k in (1, 2)]
            for k, f in enumerate(logs[game]):
                progress.append(f, *({"frames": m * M, "counted": {"frames_before": s.FPS[game] * 60, "ships_before": n + k}, "games": {"games": 1, "return": 5.0}} for m in range(1, 9)))
        subprocess.run([sys.executable, "-I", "-B", stored.__file__, "--gunbird", *logs["gunbird"], "--gunhed", *logs["gunhed"], "--out", out], check=True)
        with open(out, encoding="utf-8") as f:
            assert {g: [[(x["to"] // M, x["ships"], x["games"]) for x in a] for a in v] for g, v in json.load(f).items()} == {g: [[(4, n + k, 4), (8, n + k, 4)] for k in (0, 1)] for g, n in (("gunbird", 2), ("gunhed", 3))}
    timed()
    measured()
    waits()

    # A feed of two games: each one's stretches are its own.
    line = lambda k, ships: {"frames": k * M, "counted": {"frames_before": 59.82 * 60, "ships_before": ships}, "games": {"games": 1, "return": 5.0}}  # noqa: E731
    feed = [{**line(2 * k, 9), "by_game": {"a": line(k, 1), "b": line(k, 3)}} for k in range(1, 9)]
    assert [(x["to"] // M, round(x["ships"], 6)) for x in s.stretches(progress.of_game(feed, "b"), 59.82)] == [(4, 3), (8, 3)] and s.stretches(progress.of_game(feed, "a"), 59.82)[0]["ships"] < 1.001
    assert progress.of_game([line(1, 1)], "a") == [line(1, 1)]

    toys = [env.Spec.of(g, settings.TOY_PROTOCOL) for g in ("toy", "toy-back")]
    env.alike(toys)
    was = env.allowed
    env.allowed = lambda spec: was(spec)[:-1] + (spec.game == "toy",)
    try:
        assert refused(lambda: env.alike(toys)), "games with other buttons share a network"
    finally:
        env.allowed = was
    assert refused(lambda: env.alike([toys[0], env.Spec.of("toy-back", {**settings.TOY_PROTOCOL, "obs_size": (40, 36)})])), "pictures of two shapes"
    assert env.plays(2, settings.FULL) == [0] * 8 + [1] * 8 and env.plays(1, settings.FULL) == [0] * 16
    policy = model.make_policy((48, 36, 3), (True,) * 8, "toy+toy-back")
    assert len(policy.actors) == len(policy.critics) == 1 and next(policy.parameters()).shape[1] == 3 * settings.PICTURES, "the network has more than pictures, or a head per game"
    assert settings.FULL.early == tuple(k * 10 * M for k in range(1, 8))
    return "%d cases of the marks, 9 prices" % len(cases)
