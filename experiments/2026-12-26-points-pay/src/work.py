"""Runs jobs in at most three processes, one while Zoey plays by hand or another experiment's games run (the Mac is shared). A job writes its own file, so a second call does only what is missing."""

from __future__ import annotations

import concurrent.futures
import multiprocessing
import os
import subprocess
import time

MOST = 3
BUSY = ("gth-play", "color-timing")


def allowed():
    shown = subprocess.run(["ps", "-axo", "command"], capture_output=True, text=True).stdout.splitlines()
    shown = [line for line in shown if "python" in line.lower() or BUSY[0] in line]
    ours = sum("first.py" in line for line in shown)  # this experiment's own, in the color agents' environment
    busy = any(b in line for line in shown if "first.py" not in line for b in BUSY)
    return max(1, (1 if busy else MOST) - ours)


def _nicely():
    os.nice(10)


def require(jobs):
    """Raises if a job's file (``out``) isn't there: answers from part of the games look like answers."""
    gone = [j["id"] for j in jobs if not os.path.exists(j["out"])]
    if gone:
        raise RuntimeError("%d of %d games are missing, the first %s; run without --stored to make them" % (len(gone), len(jobs), gone[0]))


def run_all(jobs, do, *, until=None):
    """Calls ``do(job)`` for every job whose file (``out``) isn't there, in order. ``until``: a time after which no job is started. Raises what a job raises. Returns how many are missing."""
    todo = [j for j in jobs if not os.path.exists(j["out"])]
    rest, waiting, done = iter(todo), {}, 0
    with concurrent.futures.ProcessPoolExecutor(MOST, mp_context=multiprocessing.get_context("spawn"), initializer=_nicely) as pool:
        try:
            more = True
            while more or waiting:
                while more and len(waiting) < allowed():
                    j = next(rest, None)
                    if j is None or until is not None and time.time() > until:
                        more = False
                        break
                    waiting[pool.submit(do, j)] = j
                if not waiting:
                    break
                over, _ = concurrent.futures.wait(waiting, return_when=concurrent.futures.FIRST_COMPLETED)
                for f in over:
                    waiting.pop(f)
                    print("%s %s" % (do.__module__, f.result()), flush=True)
                    done += 1
        except BaseException:
            pool.shutdown(wait=False, cancel_futures=True)
            raise
    return len(todo) - done
