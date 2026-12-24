"""Pause, go on, and the clock that a pause stops (`boss.control`)."""

import os
import subprocess
import sys
import tempfile
import threading
import time

KIND = "hand-worked, processes"
WHAT = "a pause keeps its first reason and stays through restarts; an empty or broken file is a pause; going on twice does nothing; the clock counts work and not pauses, over restarts, and loses at most what it says; the buttons, run as files of their own, say yes only once the card is free, no when it isn't, and refuse a folder that isn't there; every beginning and end is logged; deaths in a row count only without a new checkpoint"


def run(smoke):
    from boss import control, progress, scheduler

    quiet = lambda *_: None  # noqa: E731
    with tempfile.TemporaryDirectory() as d:
        assert control.paused(d) is None and control.go_on(d) is None
        assert control.pause(d, "disk", "full") and not control.pause(d) and control.paused(d)["why"] == "disk"
        assert control.go_on(d)["text"] == "full" and control.paused(d) is None and control.go_on(d) is None
        for broken in ("", "{", "[]", '{"why": 1}'):
            with open(os.path.join(d, control.PAUSE), "w") as f:
                f.write(broken)
            assert control.paused(d)["why"] == control.USER and control.go_on(d)
        assert [r["what"] for r in progress.read_jsonl(os.path.join(d, control.LOG))] == ["pause", "go on"] + ["go on"] * 4

        now, path = [100.0], os.path.join(d, "clock.json")
        clock = control.Clock(path, now=lambda: now[0])
        for working, s in ((True, 6), (False, 1000), (True, 6), (True, 3)):
            now[0] += s
            clock.tick(working)
        assert clock.worked == 15 and control.Clock(path, now=lambda: 0.0).worked == 12  # what was saved
        clock.lift()
        again = control.Clock(path, now=lambda: 7.0)
        again.tick(True)
        assert (again.worked, again.lifted) == (15, 1)

        # The buttons, as the PC runs them.
        file = control.__file__
        press = lambda *a: subprocess.run([sys.executable, "-I", file, *a], capture_output=True, text=True, timeout=90)  # noqa: E731
        assert press("status", d).stdout.startswith("Not paused") and press("pause", os.path.join(d, "no")).returncode == 2 and press("stop", d).returncode == 2 and press().returncode == 2
        threading.Timer(1.0, lambda: control.card_free(d, True)).start()
        t0, got = time.time(), press("pause", d)
        assert got.returncode == 0 and "is free" in got.stdout and time.time() - t0 > 0.9, got
        assert press("pause", d).returncode == 0 and "card is free" in press("status", d).stdout
        got = press("go-on", d)
        assert got.returncode == 0 and "goes on" in got.stdout and control.paused(d) is None and "wasn't" in press("go-on", d).stdout
        control.card_free(d, False)
        assert control.button("pause", d, wait_s=0.5, say=quiet) == 1 and control.paused(d)
    row = lambda *at: [{"checkpoint": a} for a in at]  # noqa: E731
    assert [scheduler.in_a_row(row(*x)) for x in ((), (0,), (0, 0, 0), (0, 0, 100), (100, 200, 200, 200), (5, 5, 6, 5))] == [0, 1, 3, 1, 3, 1]
    return "a pause in %.1f s" % (time.time() - t0)
