"""The learning rate and the entropy bonus over a run, and that a run that stops early is the beginning of the long one."""

import math

import numpy as np

KIND = "hand-worked, identity"
WHAT = "the learning rate and the entropy bonus at the start, the middle, the end and past the end, by hand, in each shape; the full run's; a learner that stops after 3 of 8 iterations has the losses and rates of one that trains on, bit for bit, and continued it keeps the long run's rates, with new games as after any resume; the run's lengths and snapshots are whole rollouts in order"

STOP = 3


def shapes():
    from boss.settings import Schedule

    line, held, both = Schedule(1.0, 0.1, 0.0, 1.0, "linear"), Schedule(1.0, 0.1, 0.5, 1.0, "linear"), Schedule(1.0, 0.1, 0.25, 0.75, "linear")
    assert [round(line.at(s, 200), 12) for s in (0, 50, 100, 200, 201, 10**9)] == [1.0, 0.775, 0.55, 0.1, 0.1, 0.1]
    assert [round(held.at(s, 200), 12) for s in (0, 99, 100, 150, 199, 200, 500)] == [1.0, 1.0, 1.0, 0.55, 0.109, 0.1, 0.1]
    assert [round(both.at(s, 200), 12) for s in (0, 50, 75, 100, 150, 151, 200, 500)] == [1.0, 1.0, 0.775, 0.55, 0.1, 0.1, 0.1, 0.1]
    cosine, factor = Schedule(1.0, 0.0, 0.0, 1.0, "cosine"), Schedule(1.0, 0.01, 0.0, 1.0, "exponential")
    assert np.allclose([cosine.at(s, 4) for s in range(5)], [1, 0.5 + math.sqrt(0.5) / 2, 0.5, 0.5 - math.sqrt(0.5) / 2, 0]) and np.allclose([factor.at(s, 4) for s in range(5)], [1, 10**-0.5, 0.1, 10**-1.5, 0.01])
    for wrong in ((1, 0, 0, 1, "steps"), (1, 0, 0.5, 0.5, "linear"), (1, 0, 0.6, 0.5, "linear"), (1, 0, -0.1, 1, "linear"), (1, 0, 0, 1.1, "linear"), (1, 0, 0, 1, "exponential")):
        try:
            Schedule(*wrong)
        except ValueError:
            continue
        raise AssertionError("%r was taken for a schedule" % (wrong,))


def run(smoke):
    import torch
    from boss import device, model, settings

    shapes()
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
    assert same(device.KEYS, 0, STOP) and at_stop["long"] == at_stop["short"]
    assert same(device.KEYS[:5], STOP, 8) and not same(device.KEYS, STOP, 8)  # it goes on with new games, as after any resume
    for scale in settings.SCALES.values():
        steps = [at for _, at in scale.marks]
        assert scale.critic_steps % scale.batch == scale.length % scale.batch == 0 and steps == sorted(set(steps)) and min(b - a for a, b in zip([0, *steps], steps)) >= scale.batch and steps[-1] <= scale.length
        assert all(len(scale.snapshots(s)) == settings.SNAPSHOTS and scale.snapshots(s)[-1] == dict((at, n) for n, at in scale.marks)[at] for s, at in scale.stages) and scale.pull_end <= scale.length
    f = settings.FULL
    ends = {name: [s.at(at, f.length) for at in (0, 40_000_000, 60_000_000, 90_000_000, 120_000_000, 150_000_000, 180_100_000, f.length, 2 * f.length)] for name, s in (("the learning rate", settings.RATE), ("the entropy bonus", settings.ENTROPY))}
    assert all(list(e) == sorted(e, reverse=True) and e[0] > e[-1] == e[-3] for e in ends.values()), ends
    return "; ".join("%s at 0, 40, 60, 90, 120, 150, 180M, the end and past it: %s" % (k, ", ".join("%.3g" % x for x in v)) for k, v in ends.items())
