"""Runs jobs in processes of their own, at most `AT_ONCE` side by side. The first that fails stops the rest, and the run.

Two runs never work in one folder, however the first one ended. The run holds `run.lock`; every process it starts shares `jobs.lock` and ends itself when the process that started it is gone. A new run needs the first
lock, and waits until nobody has the second."""

from __future__ import annotations

import fcntl
import multiprocessing as mp
import os
import shutil
import signal
import sys
import threading
import time

AT_ONCE = 3
FREE_GB = 4.5
"""Disk that must stay free."""
DISK_S = 5.0
"""Seconds between two looks at the disk while jobs run."""


class JobFailed(RuntimeError):
    pass


class DiskLow(RuntimeError):
    pass


class Busy(RuntimeError):
    pass


_shared = None  # the path of jobs.lock, in the run and in every process under it
_kept = []  # open locks: closing one gives it up


def _open(path):
    return os.open(path, os.O_RDWR | os.O_CREAT, 0o644)


def _take(fd, wait_s):
    end = time.time() + wait_s
    while True:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except BlockingIOError:
            if time.time() > end:
                return False
            time.sleep(0.1)


def claim(work, wait_s=60.0):
    """Makes this process the only run in ``work``, once every process of an earlier one has ended. Returns what gives it up again."""
    global _shared
    os.makedirs(work, exist_ok=True)
    fd = _open(os.path.join(work, "run.lock"))
    if not _take(fd, 5.0):  # a run that was just told to stop needs a moment
        os.close(fd)
        raise Busy("another run is at work in %s" % work)
    path = os.path.join(work, "jobs.lock")
    jobs_fd = _open(path)
    free = _take(jobs_fd, wait_s)
    os.close(jobs_fd)
    if not free:
        os.close(fd)
        raise Busy("processes of an earlier run are still at work in %s" % work)
    before, _shared = _shared, path

    def give_up():
        global _shared
        _shared = before
        os.close(fd)

    return give_up


def begin(work, leaves, resume, smoke):
    """Claims ``work`` and says whether a run may start there, before it touches anything. ``leaves``: the folders a run makes. Old results need ``resume``; a smoke without it starts over."""
    claim(work)
    left = [w for w in leaves if os.path.exists(os.path.join(work, w))]
    if left and not resume:
        if not smoke:
            sys.exit("%s has results of an earlier run (%s): --resume goes on with them, or move them away" % (work, ", ".join(left)))
        for w in left:
            shutil.rmtree(os.path.join(work, w))


def stop_on_term():
    """SIGTERM ends this process the way an error does, so `run` ends its jobs."""

    def stop(*_):
        sys.exit(128 + signal.SIGTERM)

    signal.signal(signal.SIGTERM, stop)


def _watched(parent, shared, f, args):
    global _shared
    _shared = shared
    if shared:
        fd = _open(shared)
        _kept.append(fd)
        fcntl.flock(fd, fcntl.LOCK_SH)

    def watch():
        while os.getppid() == parent:
            time.sleep(0.3)
        os._exit(3)

    if os.getppid() != parent:  # an orphan that got the lock only after a new run had started
        os._exit(3)
    threading.Thread(target=watch, daemon=True).start()
    f(*args)


def process(ctx, f, args, **more):
    """A process that ends when this one is gone, even if it was killed."""
    return ctx.Process(target=_watched, args=(os.getpid(), _shared, f, args), **more)


def disk(path, need_gb=0.0):
    s = os.statvfs(path)
    free = s.f_bavail * s.f_frsize / 1e9
    if free - need_gb < FREE_GB:
        raise DiskLow("%.1f GB free, %.1f needed beside the %.1f that stay free" % (free, need_gb, FREE_GB))
    return free


def run(jobs, at_once=AT_ONCE, look=0.2):
    """``jobs``: [(name, function, args)]. Functions are module-level: a job starts as a fresh interpreter."""
    ctx = mp.get_context("spawn")
    left, going, looked = list(jobs), {}, 0.0
    try:
        while left or going:
            while left and len(going) < at_once:
                name, f, args = left.pop(0)
                p = process(ctx, f, args, name=name)
                p.start()
                going[name] = p
            time.sleep(look)
            if _shared and time.time() - looked > DISK_S:
                disk(os.path.dirname(_shared))
                looked = time.time()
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
