"""One network on two games: what may share one (`boss.env.alike`), which environment plays what, and each game's stretches of the training (`boss.shared`), by hand. The shared step itself is in
check_learner, the runs in the smoke."""


KIND = "hand-worked, planted fault"
WHAT = "each game's gradient apart in the time log, on a made-up card; the measuring takes every practice game, in two halves that share none, where the old choice left out half; games whose buttons differ are refused; the groups of environments play the games in turn; the policy has one head and no input for the game"

M = 1_000_000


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


def run(smoke):
    from boss import env, model, progress, settings
    from boss import shared as s
    from scoring import game as G

    assert s.OF == {"gunbird": "stage1_ships_per_min", "gunhed": "ships_per_min", "batsugunsp": "ships_per_min"}, "not the plan's"
    assert s.FPS == {g: G.GAMES[g].fps for g in s.OF}
    timed()
    measured()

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
    assert env.plays(3, settings.FULL) == [0] * 8 + [1] * 8 + [2] * 8 and env.plays(1, settings.FULL) == [0] * 24
    policy = model.make_policy((48, 36, 3), (True,) * 8, "toy+toy-back")
    assert len(policy.actors) == len(policy.critics) == 1 and next(policy.parameters()).shape[1] == 3 * settings.PICTURES, "the network has more than pictures, or a head per game"
    return "the time of each game's gradient, the places measured, and each game's stretches"
