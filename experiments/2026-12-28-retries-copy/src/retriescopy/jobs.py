"""Runs jobs in processes of their own, at most `AT_ONCE` side by side. The first that fails stops the rest, and the run."""

from __future__ import annotations

import multiprocessing as mp
import os
import time

AT_ONCE = 3
FREE_GB = 4.5
"""Disk that must stay free."""


class JobFailed(RuntimeError):
    pass


class DiskLow(RuntimeError):
    pass


def disk(path, need_gb=0.0):
    s = os.statvfs(path)
    free = s.f_bavail * s.f_frsize / 1e9
    if free - need_gb < FREE_GB:
        raise DiskLow("%.1f GB free, %.1f needed beside the %.1f that stay free" % (free, need_gb, FREE_GB))
    return free


def run(jobs, at_once=AT_ONCE, look=0.2):
    """``jobs``: [(name, function, args)]. Functions are module-level: a job starts as a fresh interpreter."""
    ctx = mp.get_context("spawn")
    left, going = list(jobs), {}
    try:
        while left or going:
            while left and len(going) < at_once:
                name, f, args = left.pop(0)
                p = ctx.Process(target=f, args=args, name=name)
                p.start()
                going[name] = p
            time.sleep(look)
            for name, p in list(going.items()):
                if p.exitcode is not None:
                    p.join()
                    del going[name]
                    if p.exitcode:
                        raise JobFailed("%s ended with exit code %s" % (name, p.exitcode))
    finally:
        for p in going.values():
            p.terminate()
        for p in going.values():
            p.join()
