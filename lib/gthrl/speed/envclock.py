"""When each environment process works, on the clock every process of the machine shares
(`time.perf_counter`: one counter for all processes on Windows, macOS and Linux). Torch-free: the
environment processes import it.

`Clocked(factory, directory)` makes ``factory``'s environment and writes a row per step into a file
of its own in ``directory``: the step's start, its end (its reset's end, when the episode ended),
the seconds in that reset, and the process's CPU seconds so far. The files are numbered in the order
the environments are made, so with `gthrl.overlap.make_groups` a group's are consecutive."""

from __future__ import annotations

import os
import time

import numpy as np

ROWS = 1 << 17
"""Steps kept per environment; older ones are overwritten."""
START, END, RESET, CPU = range(4)


def path(directory, i):
    return os.path.join(directory, "env-%03d.f64" % i)


class Clocked:
    def __init__(self, factory, directory):
        self.factory, self.directory = factory, directory

    def __call__(self):
        env = self.factory()
        i = 0
        while True:
            try:
                with open(path(self.directory, i), "xb") as f:
                    f.truncate(ROWS * 4 * 8)
                break
            except FileExistsError:
                i += 1
        rows = np.memmap(path(self.directory, i), np.float64, "r+", shape=(ROWS, 4))
        step, reset, at = env.step, env.reset, [-1]

        def timed_step(action):
            start = time.perf_counter()
            out = step(action)
            at[0] += 1
            rows[at[0] % ROWS] = start, time.perf_counter(), 0.0, time.process_time()
            return out

        def timed_reset(*a, **kw):
            start = time.perf_counter()
            out = reset(*a, **kw)
            end = time.perf_counter()
            if at[0] >= 0:
                row = rows[at[0] % ROWS]
                row[RESET], row[CPU], row[END] = end - start, time.process_time(), end
            return out

        env.step, env.reset = timed_step, timed_reset
        return env


def read(directory, envs, first, last):
    """[len(envs), last - first, 4]: the rows of steps ``first`` to ``last`` (not included)."""
    at = np.arange(first, last) % ROWS
    return np.stack([np.memmap(path(directory, i), np.float64, "r", shape=(ROWS, 4))[at] for i in envs])


def stats_ms(x):
    x = np.asarray(x, np.float64) * 1e3
    return {"mean": float(x.mean()), "p50": float(np.percentile(x, 50)), "p95": float(np.percentile(x, 95)), "max": float(x.max())}


def group_report(rows, sent, asked, got):
    """How a group's environments and the main thread wait for each other, in ms per step.

    Args:
        rows: [N, K, 4], `read`'s, for the K steps below.
        sent, asked, got: [K], when the main thread had sent the actions, when it came back for the
            results and when it had them.

    ``step``: one environment's step; ``cpu``: the process's CPU time per step, its end of the pipe
    included (a step far longer than that was kept off the CPU, by more busy threads than cores).
    ``wake``: from the actions sent to the step's
    start. ``for_slowest``: how long a finished environment waits for its group's slowest.
    ``for_main``: how long the whole group, finished, waits for the main thread. ``main_waits``: how
    long the main thread waits for the slowest. ``hand_over``: from both being ready to the main
    thread having the results."""
    start, end = rows[..., START], rows[..., END]
    slowest = end.max(0)
    wall = end - start
    k = rows.shape[1]
    return {
        "steps": int(k), "envs": int(rows.shape[0]),
        "step_ms": stats_ms(wall), "cpu_ms_per_step": float((rows[:, -1, CPU] - rows[:, 0, CPU]).mean() / (k - 1) * 1e3) if k > 1 else None,
        "resets": int((rows[..., RESET] > 0).sum()), "reset_ms": stats_ms(rows[..., RESET][rows[..., RESET] > 0]) if (rows[..., RESET] > 0).any() else None,
        "wake_ms": stats_ms(start - sent), "for_slowest_ms": stats_ms(slowest - end), "slowest_over_mean": float((slowest - start.min(0)).mean() / wall.mean()),
        "for_main_ms": stats_ms(np.maximum(0.0, asked - slowest)), "main_waits_ms": stats_ms(np.maximum(0.0, slowest - asked)),
        "hand_over_ms": stats_ms(got - np.maximum(slowest, asked)),
    }
