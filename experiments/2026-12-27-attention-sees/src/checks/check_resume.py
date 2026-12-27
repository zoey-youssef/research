"""A run stopped and resumed, memory-derived labels at test time, and the guards. `on(device)` is also run on the Mac's GPU before the full run (main.py --stage check-device)."""

import os
import sys
import tempfile

import data
import numpy as np
import settings as S
import store
import torch
import train
from gthrun import memguard, resume

KIND = "end to end"
WHAT = "a run that was stopped and resumed gives the same predictions as one that wasn't; scrambled ship places, bullets and labels leave the predictions as they are; the disk and memory guards stop a run"


class Free:
    def check(self):
        pass


class Killed(Free):
    """Ends the run at an update, as a kill would."""

    def __init__(self, at):
        self.left = at

    def check(self):
        self.left -= sys._getframe(1).f_code.co_name == "run"
        if self.left == 0:
            raise KeyboardInterrupt


def on(device):
    say, free = (lambda s: None), Free()
    with tempfile.TemporaryDirectory() as d:
        table = data.build(data.Toys(S.SMOKE), S.SMOKE, d, free, say)
        m = train.Moments(table, store.Reader(d + "/pictures.zst", table["ends"]))
        which, gap = m.train(data.split()["train"]), 0.0
        for k in ("a", "c"):
            go = lambda name, **kw: train.whole(d + "/" + name, k, 5, 3e-4, 8, m, which, ("val",), 8, device, free, say, lambda p: float(p.mean()), every=2, **kw)  # noqa: B023, E731
            one = go(k + "-one.npz")
            assert go(k + "-two.npz", stop_at=3) is None and os.path.exists(d + "/" + k + "-two.npz.ckpt")
            two = go(k + "-two.npz")
            stop = Killed(7)  # killed inside a run, at update 7: goes on from the save at 6
            try:
                train.whole(d + "/" + k + "-three.npz", k, 5, 3e-4, 8, m, which, ("val",), 8, device, stop, say, lambda p: float(p.mean()), every=2)
                raise AssertionError("the run wasn't killed")
            except KeyboardInterrupt:
                assert resume.load_ckpt(d + "/" + k + "-three.npz.ckpt")["at"] == 6
            three = go(k + "-three.npz")
            gap = max(gap, *(float(np.abs(one["p_val"] - x["p_val"]).max()) for x in (two, three)))
        for _ in range(2):  # an absurd rate ends the run, not the experiment, and a resume takes it as it is
            assert int(train.whole(d + "/wild.npz", "a", 5, 1e18, 8, m, which, ("val",), 8, device, free, say, lambda p: float(p.mean()))["diverged"]) > 0
        assert gap <= (0 if device == "cpu" else 1e-3), gap
        net, i = train.nets.make("c", 1).to(device), m.part("val")
        before, _ = train.predict(net, m, i, device, free)
        rng = np.random.default_rng(0)
        for name in ("x", "y", "hit", "course", "exact", "stratum", "weight"):
            table[name][:] = rng.permutation(table[name])
        other = train.Moments(table, m.reader)
        assert np.array_equal(before, train.predict(net, other, i, device, free)[0])
        cpu, _ = train.predict(net.to("cpu"), m, i, "cpu", free)
        far = float(np.abs(before - cpu).max())
        assert far < 1e-3, far
    return "largest gap after a resume %.1g, against the CPU %.1g" % (gap, far)


def run(smoke):
    out = on("cpu")
    for bad in (dict(written=2e9), dict(written=0, free=lambda d: 3.4e9)):
        try:
            store.disk_check(".", **bad)
        except store.DiskStop:
            continue
        raise AssertionError("the disk guard let %s pass" % bad)
    try:
        store.room(".", 28000, free=lambda d: 4.6e9)
        raise AssertionError("pictures that don't fit were let through")
    except store.DiskStop:
        assert 1.4 < store.room(".", 28000, free=lambda d: 5.1e9) < 1.5
    g = memguard.MemoryGuard(1e9, lambda s: None, mem_fn=lambda: (2e9, 2e9))
    g.sample()
    try:
        g.check()
    except memguard.MemoryCapExceeded:
        return out + "; both guards stop"
    raise AssertionError("the memory guard let 2 GB pass a cap of 1")
