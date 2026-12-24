"""A run that stops early is the beginning of the long one."""

import numpy as np

KIND = "identity"
WHAT = "a learner that stops after 3 of 8 iterations has the losses, learning rates and pull of one that trains all 8, bit for bit, and the same weights there; continued, it keeps the long run's learning rates and pull, with new games as after any resume; the full runs' learning rate and pull at their marks"

STOP = 3
KEYS = ("global_step", "lr", "distill_weight_0", "pg_loss", "v_loss", "entropy", "distill_kl_0")


def run(smoke):
    import torch
    from boss import device, model, settings
    from gthrl.ppo import LinearDecay

    batch, rows, at_stop = device.ENVS * device.STEPS, {}, {}
    for name, stops in (("long", (8,)), ("short", (STOP, 8))):
        rows[name] = []

        def log(row, name=name):
            rows[name].append(row)
            if row["iteration"] == STOP:
                at_stop[name] = model.digest(tr.policy.state_dict())

        tr = device.make(torch.device("cpu"), 4, log)
        for n in stops:
            tr.train(until_step=n * batch)
            assert len(rows[name]) == n and tr.global_step == n * batch
    same = lambda keys, a, b: [[r.get(k) for k in keys] for r in rows["long"][a:b]] == [[r.get(k) for k in keys] for r in rows["short"][a:b]]  # noqa: E731
    assert same(KEYS, 0, STOP) and at_stop["long"] == at_stop["short"]
    assert same(KEYS[:3], STOP, 8) and not same(KEYS, STOP, 8)  # it goes on with new games, as after any resume
    f = settings.FULL
    rate = lambda step: settings.LEARNING_RATE * (1 - step / f.schedule_steps)  # noqa: E731
    assert np.isclose(rate(f.hold_from - f.batch), 1.0002e-4, rtol=1e-3), rate(f.hold_from)
    pull = LinearDecay(settings.PULL, f.critic_steps, f.pull_end)
    assert [pull.at(s) for s in (0, f.critic_steps, 1_000_000, f.pull_end, f.hold_from)] == [0.5, 0.5, 0.25, 0.0, 0.0]
    return "8 iterations; the last falling learning rate of a full run is %.4g" % rate(f.hold_from - f.batch)
