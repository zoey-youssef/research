"""One learning rate line over phase 1 and PPO, the same for every arm (plan.md, "Settings")."""

import os

KIND = "assertion"
WHAT = "the rate is 2.5e-4 at step 0, half of it at 10M and 0 at 20M; phase 1's steps and the rates that real trainers of every arm log are on that one line, and all arms end on the same step; the pull's weight is 0.5 to 500,000 and 0 from 2.5M; the line of the 2x2 fails"


def run(smoke):
    from gthrl.ppo import LinearDecay

    import settings

    full = settings.FULL
    line = lambda step: 2.5e-4 * (1 - step / full.schedule_steps)  # noqa: E731
    for a in settings.ARMS:
        ppo, batch = settings.ppo_config(full, a), full.batch(a)
        n = full.schedule_steps // batch
        rate = lambda step: ppo.learning_rate * (1 - (step // batch) / n)  # noqa: E731, B023  gthrl.ppo.Trainer's, at the rollout that ``step`` is in
        assert rate(0) == 2.5e-4 and abs(rate(10_000_000) - 1.25e-4) < 2e-3 * 1.25e-4 and rate(full.schedule_steps) == 0, a
        assert all(0 <= rate(s) - line(s) < 2.5e-4 * batch / full.schedule_steps + 1e-12 for s in range(0, full.schedule_steps, 499_712)), a
    phase1 = [settings.learning_rate(full, 2.5e-4, s) for s in range(0, 499_712, 256)]
    assert phase1[0] == 2.5e-4 and all(0 <= r - line(s) < 1e-7 for r, s in zip(phase1, range(0, 499_712, 256))) and abs(phase1[-1] / 2.5e-4 - 0.975) < 1e-3, phase1[-1]
    pull = LinearDecay(settings.KICK["weight"], full.pretrain_steps, full.fade_end)
    assert {s: pull.at(s) for s in (499_712, 500_000, 1_500_000, 2_500_000, 20_000_000)} == {499_712: 0.5, 500_000: 0.5, 1_500_000: 0.25, 2_500_000: 0.0, 20_000_000: 0.0}
    old = lambda step: 2.5e-4 * (1 - step / 25_000_000)  # noqa: E731
    assert abs(old(10_000_000) - 1.25e-4) > 1e-5 and old(20_000_000) > 1e-5, "the 2x2's line wasn't told apart"
    return "%d updates of phase 1 and %d arms on one line; %s" % (len(phase1), len(settings.ARMS), logged(settings))


def logged(settings):
    """The rates and last steps of short real trainers of a short and a long rollout."""
    import games
    from gthrl.overlap import OverlapTrainer

    from checks.check_overlap import trainer

    core, sc = os.environ.get("GUNBIRD_GAMMA_TESTCORE"), settings.SMOKE
    assert core, "GUNBIRD_GAMMA_TESTCORE is unset (run.sh sets it)"
    spec = games.EnvSpec.of(games.TESTCORE, games.SMOKE_PROTOCOL, core_path=core)
    for a in ("C", "LR"):
        rows = []
        tr, envs = trainer(spec, a, "cpu", OverlapTrainer)
        tr.log = rows.append
        try:
            tr.count_pretraining(sc.pretraining(sc.pretrain_steps)[0])
            tr.train(until_step=sc.schedule_steps)
        finally:
            envs.close()
        assert rows[-1]["global_step"] == sc.schedule_steps, (a, rows[-1]["global_step"])
        for r in rows:
            assert abs(r["lr"] - 2.5e-4 * (1 - (r["global_step"] - sc.batch(a)) / sc.schedule_steps)) < 1e-12, (a, r["global_step"], r["lr"])
    return "trainers of C and LR log it and end at the same step"
