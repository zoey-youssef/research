"""Pretraining counts inside the 10M steps, and every run ends at the same step."""

KIND = "assertion"
WHAT = "phase 1's whole rollouts and updates, the last step of every cell, the learning rate across the join of the two phases and the pull's weight are plan.md's, from the settings the trainers use"


def run(smoke):
    from gthrl.ppo import LinearDecay

    import settings

    for name, sc in settings.SCALES.items():
        ppo = settings.ppo_config(sc, "stack")
        iterations = sc.schedule_steps // sc.batch
        for cell in ("stack-kick", "lstm-kick"):
            nominal, rate = settings.phase1_steps(sc, cell), settings.phase1_rate(ppo, cell)
            rollouts, steps, updates = sc.pretraining(nominal)
            assert steps == rollouts * sc.batch == updates * sc.imitation_batch and nominal - sc.batch < steps <= nominal, (name, cell)
            # What PPO adds after phase 1 ends where PPO alone does.
            assert steps + (sc.last_iteration - rollouts) * sc.batch == sc.total >= sc.stop_steps > sc.total - sc.batch, (name, cell)
            trainer_rate = lambda i: rate * (1.0 - (i - 1.0) / iterations)  # noqa: E731, B023  gthrl.ppo.Trainer.train's
            assert settings.learning_rate(sc, rate, 0) == rate and all(abs(settings.learning_rate(sc, rate, i * sc.batch) - trainer_rate(i + 1)) < 1e-15 for i in range(rollouts + 1)), (name, cell)
        last = [max(settings.snapshots(sc, c)) for c in settings.CELLS]
        assert last == [sc.stop_steps] * 4, last
    full = settings.FULL
    ppo = settings.ppo_config(full, "stack")
    lengths = {c: (*full.pretraining(settings.phase1_steps(full, c)), settings.phase1_rate(ppo, c)) for c in ("stack-kick", "lstm-kick")}
    assert (lengths, full.last_iteration, full.total) == ({"stack-kick": (244, 499_712, 1952, 2.5e-4), "lstm-kick": (732, 1_499_136, 5856, 1.25e-4)}, 4883, 10_000_384), (lengths, full.last_iteration, full.total)
    assert abs(settings.learning_rate(full, ppo.learning_rate, 10_000_000) - 1.5e-4) < 1e-7  # plan.md: 1.5e-4 at 10M
    for cell, at in (("stack-kick", {499_712: 0.5, 500_000: 0.5, 1_500_000: 0.25, 2_500_000: 0.0, 10_000_000: 0.0}), ("lstm-kick", {1_499_136: 0.5, 1_500_000: 0.5, 2_000_000: 0.25, 2_500_000: 0.0, 10_000_000: 0.0})):
        pull = LinearDecay(settings.KICK["weight"], settings.phase1_steps(full, cell), full.fade_end)
        assert {s: pull.at(s) for s in at} == at, cell
    return "phase 1 is 499,712 steps in 1,952 updates for stack-kick and 1,499,136 in 5,856 for lstm-kick; every run ends at step 10,000,384"
