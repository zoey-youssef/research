"""The copy test (`copying`): its marks by hand, its learning rate, the step on several games, and all of it on two made-up games with planted faults."""

import math
import tempfile

KIND = "hand-worked, planted fault"
WHAT = "the copy test's marks on both sides of every limit; the learning rate of both rounds; the joint copy's step is the mean of what each game gives alone; pictures handed out as often as said; games that differ, odds that are late, buttons that weren't pressed; a run that is killed leaves nothing behind and goes on; a dead playing process, a full disk, a number that is not finite"


def marks(plan):
    of = lambda joint, single: plan.reading({"a": joint, "b": 0.95}, {"a": single, "b": 0.95})  # noqa: E731
    assert [of(*x) for x in ((0.80, 0.85), (0.90, 0.95), (0.97, 0.90))] == [plan.ENOUGH] * 3
    assert [of(*x) for x in ((0.799, 0.80), (0.85, 0.901), (0.70, 0.799), (0.5, 0.5))] == [plan.BETWEEN] * 4
    assert [of(*x) for x in ((0.80, 0.90), (0.85, 0.96), (0.2, 0.9))] == [plan.NOT] * 3
    assert plan.reading({"a": 0.6, "b": 0.7}, {"a": 0.6, "b": 0.9}) == plan.NOT  # one game decides
    assert set(plan.tight({"a": 0.81, "b": 0.90, "c": 0.90}, {"a": 0.81, "b": 0.94, "c": 0.90})) == {"a", "b"} and plan.tight({"a": 0.7}, {"a": 0.7})["a"] < 0
    for bad in (({"a": math.nan}, {"a": 0.9}), ({"a": 0.9}, {"b": 0.9}), ({}, {})):
        try:
            plan.reading(*bad)
        except ValueError:
            continue
        raise AssertionError("read %s" % (bad,))
    assert plan.closed(0.0, 2.0) == 1 and plan.closed(2.0, 2.0) == 0 and plan.closed(0.5, 2.0) == 0.75


def rates(plan):
    r = [plan.rate(u, 4000) for u in range(8000)]
    assert abs(r[0] - 3e-4) < 1e-12 and abs(r[4000] - 1.5e-4) < 1e-12 and abs(r[2000] - 1.575e-4) < 1e-10
    assert abs(r[3999] - 1.5e-5) < 1e-9 and abs(r[7999] - 1.5e-5) < 1e-9 and all(a > b for k, (a, b) in enumerate(zip(r, r[1:])) if k != 3999)


def split(plan):
    apart, rest = plan.split(range(1000, 1100), 10)
    assert len(apart) == 10 and len(rest) == 90 and not set(apart) & set(rest) and (apart, rest) == plan.split(range(1000, 1100), 10)


def step():
    import numpy as np
    import torch
    from boss import model
    from copying import train

    rng, dev = np.random.default_rng(3), torch.device("cpu")
    make = lambda: (torch.manual_seed(1), train.Net(model.make_policy((48, 36, 3), (True,) * 8, "toy"), np.arange(8), dev))[1]  # noqa: E731
    batches = [(torch.from_numpy(rng.integers(0, 255, (6, 12, 48, 36), dtype=np.uint8)), torch.softmax(torch.from_numpy(rng.normal(size=(6, 8)).astype(np.float32) * 3), -1)) for _ in range(3)]

    def grads(net, some):
        for group in net.opt.param_groups:
            group["lr"] = 0.0
        clip, torch.nn.utils.clip_grad_norm_ = torch.nn.utils.clip_grad_norm_, lambda *a, **k: None
        try:
            net.learn(some, 0.0)
        finally:
            torch.nn.utils.clip_grad_norm_ = clip
        return torch.cat([p.grad.flatten() for p in net.policy.parameters() if p.grad is not None])

    joint, each = grads(make(), batches), [grads(make(), [b]) for b in batches]
    worst = float((joint - sum(each) / 3).abs().max() / joint.abs().max())
    assert worst < 1e-4, worst
    assert float((joint - each[0]).abs().max() / joint.abs().max()) > 0.1  # the check can tell them apart
    return worst


def draws():
    import collections
    import types

    import numpy as np
    from copying import plan, stream

    pool, scale = stream.Pool.__new__(stream.Pool), plan.Scale(slots=12, batch=4, uses=3)
    fresh, seen, freed = iter(range(10**6)), collections.Counter(), []
    pool.scale, pool.rng, pool.pictures = scale, np.random.default_rng(0), np.zeros((12, 1), np.uint8)
    pool.have, pool.uses = [(k, 1000, next(fresh)) for k in range(12)], dict.fromkeys(range(12), 0)
    pool.free, pool.fill = types.SimpleNamespace(put=freed.append), lambda least: None
    for _ in range(300):
        _, who, slots = pool.draw()
        assert len(set(slots)) == 4 and [w for w in who] == [(s, k) for slot in slots for q, s, k in pool.have if q == slot]
        seen.update(who)
        pool.give_back(slots)
        while freed:  # the playing process puts a new picture there
            slot = freed.pop()
            pool.have.append((slot, 1000, next(fresh)))
            pool.uses[slot] = 0
        assert len(pool.have) == 12
    there = {(s, k) for _, s, k in pool.have}
    assert all(n == 3 for w, n in seen.items() if w not in there) and max(seen.values()) == 3 and len(seen) > 350


def run(smoke):
    from copying import plan
    from copying import smoke as whole

    marks(plan)
    rates(plan)
    split(plan)
    draws()
    worst = step()
    with tempfile.TemporaryDirectory() as folder:
        told = whole.run(folder + "/copying", "cpu", log=lambda _: None)
    return "the joint step within %.1e of the mean; on two made-up games %s" % (worst, told)
