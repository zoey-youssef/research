"""One network on two games: what may share one (`boss.env.alike`), which environment plays what, this experiment's marks and the price in frames (`boss.shared`), by hand. The shared step itself is in
check_learner, the runs in the smoke."""


import os
import tempfile

KIND = "hand-worked, planted fault"
WHAT = "the taught pair against the untaught one on both sides of the marks, from made-up folders, and a price that waits for a whole training log; each game's gradient apart in the time log, on a made-up card; the measuring takes every practice game, in two halves that share none, where the old choice left out half; the price in frames on made-up curves, with the luck between agents in its range; games whose buttons differ are refused; the groups of environments play the games in turn; the policy has one head and no input for the game"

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
        with times.gpu("teachers"):
            card.busy(20)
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
    assert (got["update"], got["game 0"], got["game 1"], got["step"], got["measuring"], got["teachers"]) == (720, 160, 480, 80, 4.8, 20) and stage.update_ms([{"wall_s": 1}]) == {}, got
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


def pairs():
    """`--stage compare` on made-up folders: each mark reads the frames of its own, the 20M games of the untaught pair come from another folder than its 40M ones, and what isn't there is said."""
    from boss import progress
    from boss import shared as s

    row = lambda k, ships: {"frames": 2 * k * M, "by_game": {g: {"frames": k * M, "counted": {"frames_before": s.FPS[g] * 60, "ships_before": ships(k)}, "games": {"games": 1, "return": 5.0}} for g in s.OF}}  # noqa: E731
    with tempfile.TemporaryDirectory() as folder:
        at = lambda *p: os.path.join(folder, *p)  # noqa: E731

        def put(where, mark, bird, hed, games=100):
            for k, run in enumerate(s.RUNS):
                for game, v in (("gunbird", bird[k]), ("gunhed", hed[k])):
                    progress.write_json(at(where, game, "measured", "%s-%s.json" % (run, mark)), {"run": run, "mark": mark, "game": game, "games": games, "snapshot_id": where + run, "ships_per_min": v if game == "gunhed" else 9.0, "stage1_ships_per_min": v if game == "gunbird" else 9.0})

        def taught_by(mark):
            for run in s.RUNS:
                progress.write_json(at("with", "runs", run, "job.json"), {"ctx": {"teach": {"files": {run: {"gunhed": {"mark": mark}}}}}})

        taught_by("80M")
        for run in s.RUNS:  # untaught: 4 a minute up to 10M of a game, 3 up to 20M, 2 up to 40M; taught: 3 up to 10M, then 2
            os.makedirs(at("plain", "runs", run))
            progress.append(at("plain", "runs", run, "feed.jsonl"), *(row(k, lambda k: 4 if k <= 10 else 3 if k <= 20 else 2) for k in range(1, 41)))
            progress.append(at("with", "runs", run, "feed.jsonl"), *(row(k, lambda k: 3 if k <= 10 else 2) for k in range(1, 19)))
        put("taught", "20M", (2.0, 2.0), (2.0, 2.0))
        put("taught", "40M", (1.0, 1.0), (1.4, 1.0))
        put("extra", "20M", (3.0, 3.0), (2.0, 2.0))
        look = lambda: s.compare([at("taught")], [at("extra"), at("own")], at("with"), at("plain"))  # noqa: E731
        got = look()
        assert set(got["marks"]) == {"20M"} and got["proposal"] is None and got["missing"] == ["%s at 40M: the untaught pair's test games" % g for g in s.OF], got
        put("own", "40M", (2.0, 2.0), (1.5, 1.45))
        got = look()
        reads = {m: {g: (x["reading"], x["own_frames"] // M, x["decides"]) for g, x in v.items()} for m, v in got["marks"].items()}
        assert reads == {"20M": {"gunbird": (s.GAIN, 10, False), "gunhed": (s.UNREADABLE, 10, False)}, "40M": {"gunbird": (s.GAIN, 20, True), "gunhed": (s.GAIN, 20, True)}}, reads
        price = lambda m: [p and (p["level"], p["from"] // M, p["to"] // M) for p in got["marks"][m]["gunbird"]["price"]]  # noqa: E731
        assert [(round(a, 6), b, c) for a, b, c in price("20M")] == [(3, 12, 20)] * 2 and price("40M") == [None, None] and len(got["missing"]) == 2, (price("20M"), got["missing"])  # the taught log ends at 18M; a last line that is missing is let pass
        for run in s.RUNS:
            progress.append(at("with", "runs", run, "feed.jsonl"), row(19, lambda k: 2), row(20, lambda k: 2))
        got = look()
        assert [(round(a, 6), b, c) for a, b, c in price("40M")] == [(2, 22, 40)] * 2 and not got["missing"] and "go on to 40M" in got["proposal"], (price("40M"), got["missing"])
        assert [p["saved"] for p in got["marks"]["20M"]["gunbird"]["price"]] == [{"from": 2 * M, "to": 10 * M}] * 2 and got["marks"]["40M"]["gunbird"]["price"][0]["saved"] == {"from": 2 * M, "to": None}, got["marks"]  # untaught ends at 40M, no better
        assert len(s.told(got)) == 5 and "agent 1 2M to 10M" in s.told(got)[0] and "agent 1 2M or more" in s.told(got)[2], s.told(got)
        taught_by("40M")
        got = look()
        assert got["gunhed_teachers"] == "40M" and "go on to 40M" in got["proposal"] and any("Gunbird decides" in x for x in s.told(got)), got["proposal"]
        put("own", "40M", (2.0, 2.0), (1.5, 1.45), games=2)
        assert refused(look), "a set of 2 games was read"


def run(smoke):
    from boss import env, model, progress, settings
    from boss import shared as s
    from scoring import game as G

    pair, luck = (2.0, 2.0), 1e-6
    cases = [
        ((1.7, 1.7), pair, s.GAIN), ((1.7 + luck, 1.7), pair, s.UNREADABLE), ((1.0, 1.99), pair, s.GAIN), ((1.0, 2.0), pair, s.UNREADABLE), ((1.0, 2.1), pair, s.UNREADABLE), (pair, pair, s.UNREADABLE),
        (pair, (1.7, 1.7), s.WORSE), (pair, (1.7 + luck, 1.7), s.UNREADABLE), ((2.0, 1.99), (1.0, 1.99), s.UNREADABLE), ((2.5, 2.4), (1.9, 2.1), s.WORSE), ((1.5, 1.6), (1.9, 2.1), s.GAIN),
    ]
    for ours, theirs, want in cases:
        assert s.read(ours, theirs) == want, (ours, theirs, s.read(ours, theirs))
    assert refused(lambda: s.read((1.0,), pair)) and refused(lambda: s.read(pair, (1.0, None)))
    assert (s.LOWER, s.AT, s.DECIDES, s.OF) == (0.85, {"20M": 10 * M, "40M": 20 * M}, "40M", {"gunbird": "stage1_ships_per_min", "gunhed": "ships_per_min"}), "not the plan's"
    said = lambda first, last, by=("gunbird", "gunhed"): s.proposal(dict(zip(s.OF, first)), dict(zip(s.OF, last)), by)[:14]  # noqa: E731
    g, w, u, bird = s.GAIN, s.WORSE, s.UNREADABLE, s.deciding("40M")
    rows = [((g, g), (g, w), "stop, and look"), ((u, u), (u, g), "go on to 40M f"), ((g, u), (u, u), "a head start, "), ((u, g), (u, u), "a head start, "), ((w, u), (u, u), "two agents can"), ((u, u), (u, u), "two agents can")]
    assert [said(*r[:2]) for r in rows] == [r[2] for r in rows], [said(*r[:2]) for r in rows]
    assert [said((u, u), (u, g), bird), said((u, g), (u, u), bird), said((u, u), (g, u), bird), said((u, u), (u, w), bird)] == ["two agents can", "two agents can", "go on to 40M f", "stop, and look"] and s.deciding("80M") == tuple(s.OF)
    assert s.saved({"from": 8 * M, "to": 16 * M, "open": False}, 10 * M) == {"from": -2 * M, "to": 6 * M} and s.saved({"from": None, "to": 38 * M, "open": True, "log_ends": [40 * M, 38 * M]}, 10 * M) == {"from": 28 * M, "to": None}
    assert s.saved({"from": s.STEP, "to": None, "open": False}, 10 * M) == {"from": -10 * M, "to": s.STEP - 10 * M}, "teachers that cost frames"

    # The range holds what 5.5% of luck between agents can do: at 2.0, all from 1.89 to 2.11.
    falling, flat = curve(3.0, 2.5, 2.0, 1.5), curve(3.0, 2.1, 2.2, 1.9, 1.5)
    price = lambda level, *a: [v and v // M for v in (s.price(level, a)["from"], s.price(level, a)["to"])]  # noqa: E731
    assert price(2.0, falling, falling) == [12, 12] and price(2.0, flat, flat) == [8, 16] and price(2.0, falling, flat) == [8, 16], (price(2.0, falling), price(2.0, flat))
    assert price(2.4, falling) == [8, 8] and price(2.38, falling) == [8, 8] and price(2.36, falling) == [12, 8], price(2.36, falling)  # 2.5 is within 5.5% of the first two, and not of the last
    assert s.words(s.price(2.0, [flat])) == "8M to 16M frames untaught" and s.words(s.price(1.55, [falling])) == "16M to over 16M frames untaught"
    assert price(1.0, falling, flat)[0] is None and s.words(s.price(1.0, [falling, flat])) == "more than 16M frames untaught"
    assert price(3.5, falling, flat)[1] is None and s.words(s.price(3.5, [falling, flat])) == "less than 2M frames untaught"
    assert s.FPS == {g: G.GAMES[g].fps for g in s.OF}
    timed()
    measured()
    pairs()

    # A feed of two games: each one's stretches are its own.
    line = lambda k, ships: {"frames": k * M, "counted": {"frames_before": 59.82 * 60, "ships_before": ships}, "games": {"games": 1, "return": 5.0}}  # noqa: E731
    feed = [{**line(2 * k, 9), "by_game": {"a": line(k, 1), "b": line(k, 3)}} for k in range(1, 9)]
    assert [(x["to"] // M, round(x["ships"], 6)) for x in s.stretches(progress.of_game(feed, "b"), 59.82)] == [(2, 3), (4, 3), (6, 3), (8, 3)] and s.stretches(progress.of_game(feed, "a"), 59.82)[0]["ships"] < 1.001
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
