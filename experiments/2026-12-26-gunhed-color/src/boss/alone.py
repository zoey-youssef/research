"""One process at a time over a state folder: a file that names who is at it, by process id and start time. Torch-free."""

from __future__ import annotations

import os
import time

import psutil

from . import progress


class Busy(Exception):
    pass


def alive(pid, created):
    """Whether that process still runs: a pid that is used again has another start time."""
    try:
        p = psutil.Process(pid)
        return abs(p.create_time() - created) < 1.0 and p.status() != psutil.STATUS_ZOMBIE
    except psutil.Error:
        return False


def end(pid, created, leave_s):
    """Kills that process alone. What it had started sees that it is gone, saves and leaves; what is still there after ``leave_s`` is killed. Returns how many had to be."""
    if not alive(pid, created):
        return 0
    p, below = psutil.Process(pid), []
    try:
        p.suspend()  # so that it starts nothing between the look and the kill
        below = p.children(recursive=True)
    except psutil.Error:
        pass
    try:
        p.kill()
        p.wait(30)
    except psutil.NoSuchProcess:
        pass
    _, left = psutil.wait_procs(below, timeout=leave_s)
    for q in left:
        try:
            q.kill()
        except psutil.Error:
            pass
    psutil.wait_procs(left, timeout=30)
    return len(left)


class Alone:
    """Holds the file at ``path``. One left by a process that died is taken over. If its process lives, that is `Busy`; or, with ``replace`` (its arguments: the pid and the
    start time), it is ended by that function first."""

    def __init__(self, path, replace=None):
        self.path, self.replace = path, replace

    def __enter__(self):
        me = psutil.Process()
        self.me = {"pid": me.pid, "created": me.create_time()}
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        for _ in range(100):
            try:
                with open(self.path, "x", encoding="utf-8") as f:
                    f.write('{"pid": %d, "created": %r}\n' % (self.me["pid"], self.me["created"]))
                return self
            except FileExistsError:
                pass
            except PermissionError:  # Windows, while it is being removed
                time.sleep(0.1)
                continue
            try:
                was = progress.read_json(self.path)
                if alive(was["pid"], was["created"]):
                    if self.replace is None:
                        raise Busy("process %d is at it" % was["pid"])
                    self.replace(was["pid"], was["created"])
                os.remove(self.path)
            except FileNotFoundError:
                pass
            except PermissionError:
                time.sleep(0.1)
            except ValueError:  # being written, or cut off by a crash
                try:
                    if time.time() - os.path.getmtime(self.path) >= (5 if self.replace else 60):
                        os.remove(self.path)
                    elif self.replace is None:
                        raise Busy("another process has just begun") from None
                except FileNotFoundError:
                    pass
                time.sleep(0.1)
        raise Busy("the lock can't be had")

    def __exit__(self, *_):
        try:
            if progress.read_json(self.path) == self.me:
                os.remove(self.path)
        except (FileNotFoundError, ValueError):
            pass
