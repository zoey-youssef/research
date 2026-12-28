"""Rates, places and the stop when a job fails or the disk runs low."""

import tempfile
import time

import numpy as np
from retriescopy import counting as C
from retriescopy import jobs

KIND = "examples"
WHAT = "points, ships and the shot on the stretch against sums by hand; the same places against a made-up case where only the place differs; a job that fails stops the rest, and too little free disk stops a stage"


def fail():
    raise SystemExit(7)


def fine():
    pass


def run(smoke):
    t = {
        "inside": np.array([1, 1, 1, 0], bool), "alive": np.array([1, 1, 0, 1], bool), "frames": np.array([4, 4, 4, 2]), "points": np.array([100, 0, 50, 900]), "ships": np.array([0, 1, 0, 1]),
        "presses": np.array([1, 0, 1, 1]), "held": np.array([1, 0, 1, 1], bool), "down": np.array([3, 1, 4, 2]), "place": np.array([0, 0, 1, 1]),
    }
    s = C.summary(t, 60.0)
    want = {"minutes": 8 / 3600, "ships": 1, "points": 150, "points_alive": 100, "decisions": 2, "held": 1, "frames": 8, "down": 4, "presses": 1}
    if any(abs(s[k] - v) > 1e-12 for k, v in want.items()) or C.summary(t, 60.0, False)["points"] != 1050:
        raise AssertionError("%s, by hand %s" % (s, want))
    r = C.rates([s, s])
    if abs(r["points_per_min"] - 150 * 450) > 1e-6 or r["shot_down_share"] != 0.5:
        raise AssertionError(r)
    # the same points a minute at every place, but plain play is mostly at the poor one; place 2 has too little of it, place 3 none
    plain = [{0: [4.5, 450], 1: [0.5, 500], 2: [0.1, 5]}] * 2
    retry = [{0: [0.5, 50], "1": [0.5, 500], 2: [1.0, 1], 3: [1.0, 7]}] * 2
    x = C.same_places(retry, plain)
    if abs(x["times"] - 1) > 1e-12 or abs(x["minutes_counted"] - 1 / 3) > 1e-12 or x["places_left_out"] != [2, 3] or max(abs(v - 1) for v in x["range"]) > 1e-9:
        raise AssertionError(x)
    try:
        jobs.run([("fails", fail, ())] + [("fine", fine, ())])
    except jobs.JobFailed as x:
        if "7" not in str(x):
            raise
    else:
        raise AssertionError("a failed job went unnoticed")
    try:
        jobs.disk("/", 1e9)
    except jobs.DiskLow:
        pass
    else:
        raise AssertionError("too little disk went unnoticed")
    # the disk is looked at while a job runs, too
    with tempfile.TemporaryDirectory() as folder:
        give_up, before = jobs.claim(folder), (jobs.FREE_GB, jobs.DISK_S)
        try:
            jobs.FREE_GB, jobs.DISK_S = 1e9, 0.0
            jobs.run([("sleeps", time.sleep, (600,))])
        except jobs.DiskLow:
            pass
        else:
            raise AssertionError("too little disk beside a job went unnoticed")
        finally:
            jobs.FREE_GB, jobs.DISK_S = before
            give_up()
    return "all equal, all stops seen"
