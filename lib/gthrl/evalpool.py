"""Spawned worker processes for evaluation games that outlive a worker's death.

`concurrent.futures.ProcessPoolExecutor` breaks for good when one of its processes dies, and
takes every waiting evaluation with it. Here a dead worker is replaced and only the task it was
on is run again, so hand out one game per task: a game's seed fixes how it plays, and a retry gives
the same game. README.md, "Evaluation", "Workers that die".

Nothing here knows about games or torch: a task is a module-level function and its argument.
"""

from __future__ import annotations

import datetime
import faulthandler
import heapq
import itertools
import json
import multiprocessing
import os
import time
import traceback
from multiprocessing import connection
from pathlib import Path

OUT_OF_MEMORY_EXIT = 77
"""A worker whose task ran out of memory leaves with this code: a fresh process may fit."""


class TaskError(RuntimeError):
    """What a task raised (``kind``: the exception's name). It would raise again, so it isn't retried."""

    def __init__(self, key, kind, text):
        super().__init__("task %r raised %s:\n%s" % (key, kind, text))
        self.key, self.kind = key, kind


def _worker(conn, log_path, out_of_memory, initializer, initargs):
    log = open(log_path, "a", encoding="utf-8")  # noqa: SIM115  open for the process's life
    faulthandler.enable(file=log, all_threads=True)
    log.write("%s worker %d started\n" % (_now(), os.getpid()))
    log.flush()
    try:
        if initializer is not None:
            initializer(*initargs)
        conn.send(("ready", None, None))
        while True:
            task = conn.recv()
            if task is None:
                return
            fn, arg = task
            try:
                reply = ("done", fn(arg), None)
            except Exception as e:
                if isinstance(e, MemoryError) or (out_of_memory is not None and out_of_memory(e)):
                    log.write("%s out of memory\n%s\n" % (_now(), traceback.format_exc()))
                    log.flush()
                    os._exit(OUT_OF_MEMORY_EXIT)
                reply = ("raised", type(e).__name__, traceback.format_exc())
            conn.send(reply)
    except (EOFError, BrokenPipeError, ConnectionResetError):  # the parent is gone
        return


def torch_out_of_memory(e):
    """Whether ``e`` is torch's CPU allocator failing, on Linux and macOS or on Windows."""
    return isinstance(e, RuntimeError) and "DefaultCPUAllocator" in str(e) and ("can't allocate memory" in str(e) or "not enough memory" in str(e))


def _now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class _Task:
    def __init__(self, key, fn, arg, priority):
        self.key, self.fn, self.arg, self.priority, self.tries = key, fn, arg, priority, 0


class _Worker:
    def __init__(self, process, conn, log_path):
        self.process, self.conn, self.log_path = process, conn, log_path
        self.ready, self.task, self.since = False, None, time.monotonic()


class EvalPool:
    """``workers`` spawned processes that run tasks by priority.

    Args:
        workers: how many processes. They start with the first `pump` that has work for them.
        initializer, initargs: run once in each new process, before its first task.
        tries: how often a task is started before it counts as failed.
        timeout_s: a worker silent on one task (or on its start) for longer is killed, which counts
            as a death.
        log_dir: each worker's `faulthandler` output, ``worker-<n>.log``, and ``deaths.jsonl``.
        out_of_memory: None, or a module's function (exception) -> whether it means the memory ran
            out, beside MemoryError. torch raises a plain RuntimeError (`torch_out_of_memory`).
        memory: () -> anything JSON holds, logged with a death (the memory in use), or None.

    Call `pump` often; it returns at once when nothing has finished. Not thread-safe.
    """

    def __init__(self, *, workers, initializer, initargs, tries, timeout_s, log_dir, memory, out_of_memory):
        if workers < 1 or tries < 1 or not timeout_s > 0:
            raise ValueError("EvalPool needs workers >= 1, tries >= 1 and timeout_s > 0 (got %r, %r, %r)" % (workers, tries, timeout_s))
        self.size, self.tries, self.timeout_s = int(workers), int(tries), float(timeout_s)
        self._init = (out_of_memory, initializer, tuple(initargs))
        self._log_dir, self._memory = Path(log_dir), memory
        self._log_dir.mkdir(parents=True, exist_ok=True)
        self._ctx = multiprocessing.get_context("spawn")
        self._queue, self._seq, self._workers = [], itertools.count(), []
        self._failed_starts, self._closed = 0, False
        self.deaths = []

    # What is asked of it.

    def submit(self, key, fn, arg, *, priority):
        """Queues ``fn(arg)``. Lower ``priority`` first, then the order of submission. ``key``
        (JSON-able and hashable) names the task in `pump`'s results and the logs, once at a time."""
        if self._closed:
            raise RuntimeError("the pool is closed")
        if key in self.pending():
            raise ValueError("task %r is already waiting or running" % (key,))
        self._push(_Task(key, fn, arg, priority))

    def pending(self):
        """The keys of the tasks waiting or running."""
        return {t.key for _, _, t in self._queue} | {w.task.key for w in self._workers if w.task}

    def pump(self, wait_s=0.0):
        """Hands out work and collects what finished, waiting up to ``wait_s`` for the first.

        Returns ``[(key, "done", result) | (key, "failed", the deaths' records) | (key, "raised",
        TaskError)]``: whether a task that raised stops everything is the caller's choice. Raises
        RuntimeError when processes keep dying before they are ready."""
        if self._closed:
            raise RuntimeError("the pool is closed")
        out, end = [], time.monotonic() + wait_s
        while True:
            self._hand_out()
            left = max(0.0, end - time.monotonic())
            busy = [w for w in self._workers if w.task or not w.ready]
            ready = connection.wait([x for w in busy for x in (w.conn, w.process.sentinel)], min(left, 1.0)) if busy else []
            for w in busy:
                # What a worker sent before it died still counts, so its pipe is read first.
                if w.conn in ready or w.process.sentinel in ready:
                    self._hear(w, out)
                elif time.monotonic() - w.since > self.timeout_s:
                    self._stop(w)
                    self._died(w, out, "silent for over %g s, killed" % self.timeout_s)
            if out or not busy or time.monotonic() >= end:
                self._hand_out()
                return out

    def worker_pids(self):
        return [w.process.pid for w in self._workers]

    def close(self):
        """Stops at once: running tasks are killed and waiting ones dropped."""
        self._closed = True
        for w in self._workers:
            if w.ready and w.task is None:
                try:
                    w.conn.send(None)
                    w.process.join(5)
                except OSError:
                    pass
            self._stop(w)
        self._workers, self._queue = [], []

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    # Inside.

    def _push(self, task):
        heapq.heappush(self._queue, (task.priority, next(self._seq), task))

    def _hand_out(self):
        for w in [w for w in self._workers if w.task is None and not w.process.is_alive()]:
            if w.ready:  # died idle: no task to blame
                self._died(w, [], "died while idle")
        idle = [w for w in self._workers if w.ready and w.task is None]
        while idle and self._queue:
            w = idle.pop()
            _, _, task = heapq.heappop(self._queue)
            task.tries += 1
            w.task, w.since = task, time.monotonic()
            try:
                w.conn.send((task.fn, task.arg))
            except OSError:  # it died just now; its sentinel says so in the next round
                pass
        starting = sum(not w.ready for w in self._workers)
        while len(self._queue) > starting and len(self._workers) < self.size:
            self._start()
            starting += 1

    def _start(self):
        n = next(self._seq)
        log_path = self._log_dir / ("worker-%d-%d.log" % (os.getpid(), n))
        here, there = self._ctx.Pipe()
        process = self._ctx.Process(target=_worker, args=(there, str(log_path), *self._init), daemon=True)
        process.start()
        there.close()
        self._workers.append(_Worker(process, here, log_path))

    def _hear(self, w, out):
        try:
            if not w.conn.poll():
                raise EOFError
            kind, value, text = w.conn.recv()
        except (EOFError, OSError):
            self._died(w, out, "died")
            return
        if kind == "ready":
            w.ready, self._failed_starts = True, 0
            return
        task, w.task = w.task, None
        if kind == "raised":
            out.append((task.key, "raised", TaskError(task.key, value, text)))
        else:
            out.append((task.key, "done", value))

    def _died(self, w, out, what):
        w.process.join(10)
        self._stop(w)
        self._workers.remove(w)
        task = w.task
        record = {
            "time": _now(), "what": what, "pid": w.process.pid, "exit_code": w.process.exitcode,
            "task": None if task is None else task.key, "try": None if task is None else task.tries,
            "memory": None if self._memory is None else self._memory(), "log": w.log_path.name,
        }
        self.deaths.append(record)
        with open(self._log_dir / "deaths.jsonl", "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(record) + "\n")
        print("evaluation worker %s: %s" % (what, json.dumps(record)), flush=True)
        if task is None:
            if not w.ready:
                self._failed_starts += 1
                if self._failed_starts >= self.tries:
                    raise RuntimeError("%d evaluation workers in a row died before they were ready; see %s" % (self._failed_starts, w.log_path))
        elif task.tries >= self.tries:
            out.append((task.key, "failed", [d for d in self.deaths if d["task"] == task.key][-self.tries :]))
        else:
            self._push(task)

    def _stop(self, w):
        if w.process.is_alive():
            w.process.kill()
            w.process.join(30)
        w.conn.close()
