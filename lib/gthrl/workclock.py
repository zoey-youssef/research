"""When each environment process works, on the clock every process of the machine shares
(`time.perf_counter`: one counter for all processes on Windows, macOS and Linux). Torch-free: the
environment processes import it.

`WorkClock` is a block of shared memory with a row per environment and step: the step's start, its end (its
reset's end, when the episode ended), the seconds in that reset, and the process's CPU seconds so far.
`gthrl.overlap.make_groups` puts one around every environment, always; the trainer reads a rollout's rows once the
rollout is over (README.md, "Where the time goes")."""

from __future__ import annotations

import struct
import time
from multiprocessing import shared_memory

import numpy as np

ROWS = 4096
"""Steps kept per environment; older ones are overwritten. A longer rollout can't be read."""
START, END, RESET, CPU = range(4)
_ROW = struct.Struct("4d")


def timed(env, put):
    """``env`` with its ``step`` and ``reset`` timed: ``put(i, start, end, reset seconds, CPU seconds)`` for step
    i, and again with the end moved when a reset follows it."""
    step, reset, at, began = env.step, env.reset, -1, 0.0

    def timed_step(action):
        nonlocal at, began
        start = time.perf_counter()
        out = step(action)
        at, began = at + 1, start
        put(at, start, time.perf_counter(), 0.0, time.process_time())
        return out

    def timed_reset(*a, **kw):
        start = time.perf_counter()
        out = reset(*a, **kw)
        end = time.perf_counter()
        if at >= 0:
            put(at, began, end, end - start, time.process_time())
        return out

    env.step, env.reset = timed_step, timed_reset
    return env


class _Clocked:
    """Environment ``i``'s factory, in its process."""

    def __init__(self, factory, name, i):
        self.factory, self.name, self.i = factory, name, i

    def __call__(self):
        env = self.factory()
        block, first = shared_memory.SharedMemory(name=self.name), self.i * ROWS

        def put(at, *row):  # no view of the block is left open, so it closes with the process
            _ROW.pack_into(block.buf, (first + at % ROWS) * _ROW.size, *row)

        return timed(env, put)


class WorkClock:
    def __init__(self, num_envs):
        self.num_envs = num_envs
        self.block = shared_memory.SharedMemory(create=True, size=num_envs * ROWS * _ROW.size)

    def around(self, factory, i):
        """``factory``, its environment's steps written to row set ``i``."""
        return _Clocked(factory, self.block.name, i)

    def read(self, envs, first, last):
        """[environments, last - first, 4]: the rows of steps ``first`` to ``last`` (not included), each environment's
        counted from its first. ``envs``: a slice."""
        if not 0 < last - first <= ROWS:
            raise ValueError("%d steps can't be read: at most %d are kept" % (last - first, ROWS))
        rows = np.ndarray((self.num_envs, ROWS, 4), np.float64, self.block.buf)
        return rows[envs][:, np.arange(first, last) % ROWS]  # a copy

    def close(self):
        if self.block is not None:
            self.block.close()
            self.block.unlink()
            self.block = None


def summary(groups, began, ended):
    """A rollout's workers in seconds, from each group's rows and when the rollout began and ended.

    ``busy_s``: in steps and resets, summed over the workers. ``idle_s``: the rest of the rollout, summed likewise;
    of it ``for_slowest_s`` is a finished worker waiting for its group's slowest. ``slowest_s``: each step's
    slowest worker's time, summed over the steps and groups. ``slowest_env``: who was slowest most often, in
    ``slowest_env_share`` of its group's steps. ``cpu_s``: the workers' CPU time; far under ``busy_s``, they
    were kept off the CPU."""
    busy = idle = slowest = for_slowest = resets_s = cpu = 0.0
    resets, worst, start = 0, (-1.0, None), 0
    for rows in groups:
        n, k = rows.shape[:2]
        took = rows[..., END] - rows[..., START]
        busy += took.sum()
        idle += n * (ended - began) - took.sum()
        slowest += took.max(0).sum()
        for_slowest += (rows[..., END].max(0) - rows[..., END]).sum()
        resets += int((rows[..., RESET] > 0).sum())
        resets_s += rows[..., RESET].sum()
        if k > 1:
            cpu += (rows[:, -1, CPU] - rows[:, 0, CPU]).sum() * k / (k - 1)
        often = np.bincount(took.argmax(0), minlength=n)
        worst = max(worst, (often.max() / k, start + int(often.argmax())))
        start += n
    return {
        "count": start, "busy_s": float(busy), "idle_s": float(idle), "for_slowest_s": float(for_slowest), "slowest_s": float(slowest),
        "slowest_env": worst[1], "slowest_env_share": float(worst[0]), "cpu_s": float(cpu), "resets": resets, "reset_s": float(resets_s),
    }
