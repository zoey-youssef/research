"""A watch on memory, disk and time. The rest of the original, which ran the reward scoring, is left out."""

from __future__ import annotations

import shutil

GB = 1e9
START_FREE_GB = STOP_FREE_GB = 4.0
MEMORY_GB = 16.0


class Stopped(RuntimeError):
    """A limit was reached: nothing is wrong with what is done, and --resume goes on."""


def free_gb(path):
    return shutil.disk_usage(path).free / GB


def memory_gb():
    """The private memory of this process and all it started."""
    import psutil
    from gthrun import memguard

    return memguard.tree_memory(psutil.Process())[0] / GB


class Watchdog:
    """``limit_s``: the most the run may take over all its invocations. ``free`` and ``memory``
    are replaced by the smoke."""

    def __init__(self, folder, *, spent, limit_s, free=free_gb, memory=memory_gb):
        self.folder, self.spent, self.limit_s, self.free, self.memory = folder, spent, limit_s, free, memory
        self.peak = 0.0

    def before_start(self):
        free = self.free(self.folder)
        if free < START_FREE_GB:
            raise Stopped("%.1f GB of disk free: the run needs %.1f to start" % (free, START_FREE_GB))

    def look(self):
        free, used = self.free(self.folder), self.memory()
        self.peak = max(self.peak, used)
        if free < STOP_FREE_GB:
            raise Stopped("%.1f GB of disk free: the run stops at %.1f" % (free, STOP_FREE_GB))
        if used > MEMORY_GB:
            raise Stopped("%.1f GB of memory in use: the run stops at %.0f" % (used, MEMORY_GB))
        if self.spent() > self.limit_s:
            raise Stopped("the run has taken %.0f min, twice its share of the budget" % (self.spent() / 60))
