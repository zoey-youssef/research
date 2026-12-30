"""The recipe: the learning rate, the split of the games, the step in parts and on several games, the order of the pictures, what tells a network its game."""

import os
import math

KIND = "hand-worked, comparison"
WHAT = "the learning rate's rise and fall; the marks' games, the trial's and the others apart; a step in parts and over games against the whole; both networks of a start on the same weights again; the pictures' order the same at any speed, for any network, and after a stop; each game told by its own number"


def rates(plan):
    r = [plan.rate(u, 4000, 3e-4, 200) for u in range(4000)]
    cos = lambda u: 3e-4 * (0.05 + 0.95 * 0.5 * (1 + math.cos(math.pi * u / 4000)))  # noqa: E731
    assert abs(r[0] - cos(0) / 200) < 1e-12 and abs(r[99] - cos(99) / 2) < 1e-12 and abs(r[199] - cos(199)) < 1e-12 and abs(r[2000] - 1.575e-4) < 1e-12 and abs(r[3999] - 1.5e-5) < 1e-9
    assert all(a < b for a, b in zip(r[:199], r[1:200])) and all(a > b for a, b in zip(r[200:], r[201:]))


def splits(plan):
    marks, own, rest = plan.split(range(1000, 1100), 10)
    assert [len(x) for x in (marks, own, rest)] == [10, 10, 80] and len({*marks, *own, *rest}) == 100
    import random

    order = list(range(1000, 1100))
    random.Random(0).shuffle(order)
    assert marks == sorted(order[:10])  # the stored copy test's rule
    seeds = range(1000, 1100)
    assert set(plan.learned(seeds, 10, True)) == set(rest) and set(plan.learned(seeds, 10, False)) == set(own + rest)


def steps(plan):
    (s,), pairs = plan.start_steps(plan.FULL, 1), plan.start_steps(plan.FULL, 1, together=False)
    assert s.learners == (("T-0.0003", "T", 3e-4), ("T1-0.0003", "T1", 3e-4), ("T-0.001", "T", 1e-3), ("T1-0.001", "T1", 1e-3)) and s.games == plan.GAMES and s.start == 1 and not s.trial and s.updates == 4000 and plan.FULL.starts == 3
    with open(os.path.join(os.path.dirname(__file__), "..", "..", "plan.md"), encoding="utf-8") as f:
        assert "\nbudget_wall_min: %d\n" % (plan.LIMIT_H * 60) in f.read()  # the limit is the plan's
    assert pairs[0].learners + pairs[1].learners == s.learners and {(p.start, p.updates, p.look, p.games) for p in pairs} == {(s.start, s.updates, s.look, s.games)} and len({p.name for p in (s, *pairs)}) == 3
    m, half = plan.memory_step(plan.FULL), plan.memory_step(plan.FULL, together=False)
    assert m.learners == s.learners and half.learners == pairs[1].learners and m.anew and half.anew and m.name != half.name and m.start == half.start == 101
    assert plan.FULL.updates % plan.FULL.segment == 0 and plan.FULL.slots * 8 // 10 > plan.FULL.batch
    assert abs(s.seconds() - 60 - 4000 * 1.04 * 1.72) < 1e-6 and abs(pairs[0].seconds() - 60 - 4000 * 1.04 * 1.1) < 1e-6  # for a pair the emulators set the pace


def data_of(plan):
    import types

    import torch

    return types.SimpleNamespace(hwc=(48, 36, 3), mask=(True,) * 8, scale=plan.SMOKE, device=torch.device("cpu"), columns=torch.arange(8))


def parts(plan):
    """For every network: its step on several games is the mean of what each gives alone, and in parts what it is at once."""
    import torch
    from copying import train

    torch.manual_seed(3)
    batches = [(k, torch.randint(0, 255, (16, 12, 48, 36), dtype=torch.uint8), torch.softmax(torch.randn(16, 8) * 3, -1)) for k in range(3)]

    def grads(name, some, part):
        n = train.Learner(name, 1e-3, data_of(plan), 1)
        n.part = part
        with torch.no_grad():  # the scales start at zero, and would hide the game's second way
            for w in n.net.parameters():
                w.add_(0.01 * torch.randn(w.shape, generator=torch.Generator().manual_seed(w.numel())))
        clip, torch.nn.utils.clip_grad_norm_ = torch.nn.utils.clip_grad_norm_, lambda *a, **k: None
        try:
            errors = n.learn(some, 0.0)
        finally:
            torch.nn.utils.clip_grad_norm_ = clip
        return torch.cat([(torch.zeros_like(w) if w.grad is None else w.grad).flatten() for w in n.net.parameters()]), errors

    worst = {}
    for name, limit in ((plan.T, 1e-3), (plan.C, 1e-5), (plan.B, 1e-5)):  # the CPU takes another convolution for 16 pictures and more, which rounds otherwise; only the transformers learn in parts
        whole, e = grads(name, batches, 16)
        apart, f = grads(name, batches, 6)
        alone = [grads(name, [b], 16)[0] for b in batches]
        worst[name] = max(float((whole - other).abs().max() / whole.abs().max()) for other in (apart, sum(alone) / 3))
        assert worst[name] < limit, (name, worst)
        assert float((e - f).abs().max()) < 1e-5 and float((whole - alone[0]).abs().max() / whole.abs().max()) > 0.1  # it can tell them apart
    return ", ".join("%s %.1e" % x for x in worst.items())


def told(plan):
    """Today's network isn't told the game, B is told nothing, and C's two ways each change what it says. The first weights follow from the start's number."""
    import torch
    from boss import model
    from copying import nets

    d = data_of(plan)
    x = torch.randint(0, 255, (2, 12, 48, 36), dtype=torch.uint8)
    game = lambda k: torch.full((2,), k, dtype=torch.long)  # noqa: E731
    with torch.no_grad():
        for name in (plan.T, plan.C, plan.B):
            net = nets.make(name, d.hwc, d.mask, d.scale, 5)
            assert model.digest(net.state_dict()) == model.digest(nets.make(name, d.hwc, d.mask, d.scale, 5).state_dict()) != model.digest(nets.make(name, d.hwc, d.mask, d.scale, 6).state_dict())
            for w in net.parameters():
                w.add_(0.05 * torch.randn_like(w))
            right = net(x, game(0))
            differs = [not torch.equal(right, net(x, *a)) for a in ((game(1),), (game(1), game(0)), (game(0), game(1)))]
            assert differs == [name == plan.C] * 3, (name, differs)
    assert [plan.number(g) for g in plan.GAMES] == [0, 1, 2]
    try:
        plan.number("toy")
    except ValueError:
        return
    raise AssertionError("an unknown game has a number")


def order(plan):
    """`stream.Pictures` with a playing process that is replaced by one that answers at once, late or in lumps."""
    import collections
    import itertools
    import queue

    import numpy as np
    from copying import stream

    scale, seen = plan.SMOKE, collections.Counter()

    class Pool(stream.Pool):
        lump = 1

        def __init__(self, ctx, spec, folder, seeds, scale, seed):
            self.scale, self.have, self.uses, self.silent, self.rng = scale, [], {}, 0, np.random.default_rng([*seed, 1])
            self.fresh, self.places, self.late = ((seed[0], 1000 * seed[2] + k) for k in itertools.count()), list(range(scale.slots)), 0
            self.free, self.ready = self, self
            self.process = self

        def put(self, slot):
            self.places.append(slot)

        def is_alive(self):
            return True

        def get(self, timeout):
            self.late = (self.late + 1) % self.lump
            if self.late:
                raise queue.Empty
            return (self.places.pop(0), *next(self.fresh))

        def close(self):
            pass

    real, stream.Pool = stream.Pool, Pool
    try:

        def rows(updates, start, games, lump, stop=()):
            Pool.lump = lump
            p, out = stream.Pictures(dict.fromkeys(games), dict.fromkeys(games), [], scale, start), []
            for u in range(updates):
                if u in stop:
                    where, done = p.where, p.at
                    p = stream.Pictures(dict.fromkeys(games), dict.fromkeys(games), [], scale, start)
                    p.seek(done, where)
                drawn = p.draw()
                out.append({g: r for g, (r, _) in drawn.items()})
                p.give_back(drawn)
            return out, dict(p.order)

        plain, end = rows(20, 1, plan.GAMES, 1)
        assert rows(20, 1, plan.GAMES, 3) == (plain, end)
        assert rows(20, 1, plan.GAMES, 2, stop=(3, 8, 9, 15, 16)) == (plain, end)  # inside a segment, at its end and just after
        alone, e = rows(20, 1, ("gunhed",), 1)
        assert [r["gunhed"] for r in alone] == [r["gunhed"] for r in plain] and e["gunhed"] == end["gunhed"]
        assert rows(20, 2, plan.GAMES, 1)[1] != end and plain[0]["gunhed"] != [(1, k) for k in range(16)]
        for r in plain[:8]:
            assert len(set(r["gunbird"])) == scale.batch
            seen.update(r["gunbird"])
        assert max(seen.values()) == scale.uses
        broken = stream.Pictures(dict.fromkeys(plan.GAMES), dict.fromkeys(plan.GAMES), [], scale, 1)
        try:
            broken.seek(3, {"now": end, "segment": dict.fromkeys(plan.GAMES, "")})
        except stream.Broken:
            return
        raise AssertionError("other pictures than before the stop went unnoticed")
    finally:
        stream.Pool = real


def run(smoke):
    from copying import plan

    rates(plan)
    splits(plan)
    steps(plan)
    order(plan)
    told(plan)
    return "a step in parts, and over games, against the whole: %s" % parts(plan)
