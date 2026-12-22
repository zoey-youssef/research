import os
import tempfile

import numpy as np

from bosshealth.store import LimitReached, Limits, Store

KIND = "table"
WHAT = "finished items are kept and not made again, and the memory, disk and time limits stop a run after the item that crossed them"


def run(smoke):
    with tempfile.TemporaryDirectory() as d:
        ok = {"ram_gb": 64, "min_free_gb": 0, "start_free_gb": 0, "minutes": 60, "peak_bytes": lambda: 50e6}
        cases = {"memory": {"ram_gb": 0.049}, "disk": {"min_free_gb": 1e6}, "time": {"minutes": 1, "spent_s": 61}}
        for name, change in cases.items():
            s = Store(d, Limits(d, **{**ok, **change}))
            try:
                s.json(name, lambda: 1)
            except LimitReached:
                pass
            else:
                raise AssertionError("the %s limit didn't stop the run" % name)
            if Store(d).json(name, lambda: 2) != 1:
                raise AssertionError("the item finished before the %s limit was lost" % name)
        try:
            Limits(d, **{**ok, "start_free_gb": 1e6})
        except LimitReached:
            pass
        else:
            raise AssertionError("started on a full disk")
        s = Store(d, Limits(d, **ok), stop_after=2)
        s.arrays("a/b", lambda: {"x": np.arange(3)})
        s.state("s", lambda: b"state")
        if s.state("s") != b"state" or s.arrays("a/b", None)["x"].tolist() != [0, 1, 2]:
            raise AssertionError("an item changed on disk")
        try:
            s.json("more", lambda: 1)
        except InterruptedError:
            pass
        else:
            raise AssertionError("stop_after didn't stop")
        if os.path.exists(os.path.join(d, "more.json")):
            raise AssertionError("an unmade item was written")
    return "5 stops, 5 items kept"
