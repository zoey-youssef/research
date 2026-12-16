"""Runs that share a GPU update one at a time, in the order they come (README.md, "Taking turns").

`Turns` is a line of numbered places in a file that the runs' processes agree on, each held through a lock of
the operating system. A run enters at the back and moves forward whenever the place ahead is free; place 0 is
the turn. The system frees a process's places when it ends, however it ends, so there is nothing to clean up.

A run that is alive but stuck can't stop the others for longer than ``max_turn_s``. Whoever takes a turn
leaves a stamp in the file, so those waiting can tell a long line, which moves, from a stuck run. When no turn has
begun for that long they go ahead, and don't wait again before turns are being taken again.
"""

from __future__ import annotations

import contextlib
import os
import sys
import tempfile
import time

POLL_S = 0.002
PLACES = 32
"""More runs than this only lose the order among those still outside the line."""
STAMP_AT = 4096
"""Where the stamp is: past the places, since Windows lets nobody else read a locked byte."""

if sys.platform == "win32":
    import msvcrt

    def _try(fd, place):
        os.lseek(fd, place, os.SEEK_SET)
        try:
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        except PermissionError:
            return False
        return True

    def _free(fd, place):
        os.lseek(fd, place, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
else:
    import fcntl

    def _try(fd, place):
        try:
            fcntl.lockf(fd, fcntl.LOCK_EX | fcntl.LOCK_NB, 1, place)
        except (BlockingIOError, PermissionError):
            return False
        return True

    def _free(fd, place):
        fcntl.lockf(fd, fcntl.LOCK_UN, 1, place)


def gpu_path(device):
    """The line of the GPU that the torch ``device`` is: the same file for every run of this user on it, from
    whichever experiment, and another for each GPU and each user (on Linux they share the temporary folder, and
    one can't open the other's file)."""
    import torch

    device = torch.device(device)
    name = str(torch.cuda.get_device_properties(device).uuid) if device.type == "cuda" else device.type
    user = "%d-" % os.getuid() if hasattr(os, "getuid") else ""  # Windows has a temporary folder for each
    return os.path.join(tempfile.gettempdir(), "gthrl-turns-%s%s" % (user, name))


class Turns:
    """One per process and file: on Linux and macOS a process's locks are the process's, so two on one file
    would both have the turn, and closing either would drop the other's places. Args:
    path: the line's file (`gpu_path`), on a local disk; made if missing.
    max_turn_s: how long a turn may last, far more than an update takes, before those waiting go ahead.
    log: called with a line when this run goes ahead without a turn, and when it takes turns again.
    """

    def __init__(self, path, *, max_turn_s, log):
        if not max_turn_s > 0:
            raise ValueError("max_turn_s must be over 0, not %r" % (max_turn_s,))
        self.path, self.max_turn_s, self.log = path, max_turn_s, log
        self.fd = os.open(path, os.O_RDWR | os.O_CREAT | getattr(os, "O_BINARY", 0))  # processes this one starts don't inherit it
        self.gave_up_at = None
        """The stamp when this run stopped waiting; None while it takes turns."""

    def _stamp(self):
        os.lseek(self.fd, STAMP_AT, os.SEEK_SET)
        return os.read(self.fd, 8)

    def _line_up(self):
        """Moves through the line; True at place 0, False if nobody has begun a turn for too long."""
        held = []
        try:
            return self._move_up(held)
        except BaseException:  # this process may live on, and its places with it
            for place in held:
                _free(self.fd, place)
            raise

    def _move_up(self, held):
        patience = self.max_turn_s if self.gave_up_at is None or self._stamp() != self.gave_up_at else 0.0
        stamp, since = self._stamp(), time.perf_counter()
        for place in reversed(range(PLACES)):
            while not _try(self.fd, place):
                now = self._stamp()
                if now != stamp:
                    stamp, since = now, time.perf_counter()
                elif time.perf_counter() - since >= patience:
                    if held:
                        _free(self.fd, held.pop())
                    self.gave_up_at = stamp
                    if patience:
                        self.log("no turn has begun in %g s (%s): updating without one until they go on" % (self.max_turn_s, self.path))
                    return False
                time.sleep(POLL_S)
            held.append(place)
            if len(held) > 1:
                _free(self.fd, held.pop(0))
        os.lseek(self.fd, STAMP_AT, os.SEEK_SET)
        os.write(self.fd, time.time_ns().to_bytes(8, "little"))
        if self.gave_up_at is not None:
            self.gave_up_at = None
            self.log("taking turns again (%s)" % self.path)
        return True

    @contextlib.contextmanager
    def turn(self):
        """``with turns.turn() as waited``: the block is this run's turn, or goes ahead without one; ``waited``
        in seconds."""
        t0 = time.perf_counter()
        mine = self._line_up()
        try:
            yield time.perf_counter() - t0
        finally:
            if mine:
                _free(self.fd, 0)

    def close(self):
        os.close(self.fd)
