"""Pretraining counts inside the 10M steps, and every run ends at the same step."""

KIND = "assertion"
WHAT = "phase 1's whole rollouts and updates, the last step of every cell, the learning rate across the join of the two phases and the pull's weight are plan.md's, from the settings the trainers use"


def run(smoke):
    from gthrl.ppo import LinearDecay

    import settings

    for name, sc in settings.SCALES.items():
        rollouts, steps, updates = sc.pretraining()
        assert steps == rollouts * sc.batch == updates * sc.imitation_batch and sc.pretrain_steps - sc.batch < steps <= sc.pretrain_steps, name
        # What PPO adds after phase 1 ends where PPO alone does.
        assert steps + (sc.last_iteration - rollouts) * sc.batch == sc.total >= sc.stop_steps > sc.total - sc.batch, name
        ppo = settings.ppo_config(sc, "stack")
        iterations = sc.schedule_steps // sc.batch
        trainer_rate = lambda i: ppo.learning_rate * (1.0 - (i - 1.0) / iterations)  # noqa: E731, B023  gthrl.ppo.Trainer.train's
        assert settings.learning_rate(sc, ppo, 0) == ppo.learning_rate and all(abs(settings.learning_rate(sc, ppo, i * sc.batch) - trainer_rate(i + 1)) < 1e-15 for i in range(rollouts + 1)), name
        last = [max(settings.snapshots(sc, c)) for c in settings.CELLS]
        assert last == [sc.stop_steps] * 4, last
    full = settings.FULL
    assert (full.pretraining(), full.last_iteration, full.total) == ((244, 499_712, 1952), 4883, 10_000_384), (full.pretraining(), full.last_iteration, full.total)
    ppo = settings.ppo_config(full, "stack")
    assert abs(settings.learning_rate(full, ppo, 10_000_000) - 1.5e-4) < 1e-7  # plan.md: 1.5e-4 at 10M
    pull = LinearDecay(settings.KICK["weight"], full.pretrain_steps, full.fade_end)
    assert [pull.at(s) for s in (499_712, 500_000, 1_500_000, 2_500_000, 10_000_000)] == [0.5, 0.5, 0.25, 0.0, 0.0]
    return "phase 1 is 244 rollouts' worth, 499,712 steps in 1,952 updates; every run ends at step 10,000,384"
