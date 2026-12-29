#!/usr/bin/env python3
"""The buttons' trial (`pc/buttons.py`) with real trainers on the made-up game: buttons that work, do nothing or act on another folder; a PC that is used in the middle; and trials that break, after each of which
nothing may live that the trial started. `check_buttons.py`, with the experiment's own Python. Minutes."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time

import psutil

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(HERE), "src")
LIB = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "lib")
TRAIN = """
import os, sys
sys.path[:0] = [%r, %r]
sys.dont_write_bytecode = True
from boss import settings, stage
if __name__ == "__main__":
    watcher = sys.argv[1] + "/watcher.txt"
    d = {"scale": "smoke-drop", "device": "cpu", "state": sys.argv[1] + "/state", "spec": dict(game="toy-back", protocol=settings.TOY_PROTOCOL), "ram_cap_gb": 8.0, "silence_s": 120.0, "deadline": None, "hooks": {}}
    if os.path.exists(watcher):
        d["pc"] = {"path": watcher, "idle_s": 3.0, "every_s": 0.2}
    sys.exit(stage.schedule(d, lambda: None, free_fn=lambda _: 500.0)[2])
""" % (SRC, LIB)
STUBBORN = """
import os, signal, subprocess, sys, time
signal.signal(signal.SIGTERM, signal.SIG_IGN)
if sys.argv[2:] == ["state"]:
    os.makedirs(sys.argv[1] + "/state")
if sys.argv[2:] != ["last"]:  # one between them that ends at once: the last one's line of parents is broken
    subprocess.Popen([sys.executable, "-c", "import subprocess, sys; subprocess.Popen([sys.executable, *sys.argv[1:]])", sys.argv[0], sys.argv[1], "last"])
time.sleep(600)
"""
"""A training that reads nothing and doesn't leave when asked to."""
QUICK = """
import builtins, sys
sys.path.insert(0, %r)
import buttons as b
b.NAMES, b.ARMS, b.FROM = ("four-seed1", "four-seed2"), ("four", "two"), 3  # a second pair waits here too
b.HOLD_S, b.START_S, b.LEAVE_S, b.READ_S = 3.0, float(sys.argv[2]), 20.0, 2.0
refuse, real, n = sys.argv[1], builtins.open, [0]
def opened(path, *a, **k):
    if refuse != "none" and str(path).endswith("curve.jsonl"):
        n[0] += 1
        if refuse == "always" or n[0] %% 3:
            raise PermissionError(13, "made up", str(path))
    return real(path, *a, **k)
b.open = opened
sys.exit(b.main(*sys.argv[3:]))
""" % os.path.join(HERE, "pc")


def living(runs):
    """What still names this case's folder on its command line."""
    out = []
    for p in psutil.process_iter():
        try:
            if p.pid != os.getpid() and any(runs in x for x in p.cmdline()) and p.status() != psutil.STATUS_ZOMBIE:
                out.append(p.pid)
        except psutil.Error:
            pass
    return out


class Used(threading.Thread):
    """The PC's watcher: the PC is in use as the training begins, and again as soon as "go on" was pressed the first time."""

    def __init__(self, runs):
        super().__init__(daemon=True)
        self.runs, self.over, self.t0, self.again = runs, False, time.time(), None
        self.write()

    def busy(self):
        path = os.path.join(self.runs, "state", "pauses.jsonl")
        if self.again is None and os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                if any(r["what"] == "go on" and r["why"] == "user" for r in map(json.loads, f.read().split("\n")[:-1])):
                    self.again = time.time()
        return time.time() - self.t0 < 12 or self.again is not None and time.time() - self.again < 8

    def write(self):
        path = os.path.join(self.runs, "watcher.txt")
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            f.write("state=%s\nreason=made up\nepoch=%d\ninterval=15\n" % ("busy" if self.busy() else "idle", time.time()))
        os.replace(path + ".tmp", path)

    def run(self):
        while not self.over:
            self.write()
            time.sleep(0.1)


def main():
    sys.path[:0] = [SRC, LIB, os.path.join(HERE, "pc")]
    sys.dont_write_bytecode = True
    import buttons
    from boss import settings

    full = settings.FULL
    assert list(buttons.NAMES) == full.names[: full.at_once] and set(buttons.ARMS) == {a for a, _ in full.runs} and buttons.FROM == settings.START // settings.PER
    root = tempfile.mkdtemp(prefix="buttons-")
    for name, text in (("train.py", TRAIN), ("stubborn.py", STUBBORN)):
        with open(os.path.join(root, name), "w", encoding="utf-8") as f:
            f.write(text)
    work, other = ["train.py"], "elsewhere"
    try:
        for k, (what, pause, go_on, train, refuse, start_s, want) in enumerate((
            ("both work", "pause", "go-on", work, "none", 60, None),
            ("the PC is used before and in the middle", "pause", "go-on", work, "none", 60, None),
            ("a log is refused now and then", "pause", "go-on", work, "often", 60, None),
            ("pause does nothing", None, "go-on", work, "none", 60, "the card isn't free"),
            ("pause acts on another folder", other, "go-on", work, "none", 60, "the button \"pause\" says 2"),
            ("go on does nothing, and the paused training has to be killed", "pause", None, work, "none", 15, "both runs go on"),
            ("a log is always refused", "pause", "go-on", work, "always", 60, "PermissionError"),
            ("a start without a folder that takes too long", "pause", "go-on", ["stubborn.py"], "none", 3, "both runs train"),
            ("a training that reads nothing and doesn't leave", "pause", "go-on", ["stubborn.py", "state"], "none", 3, "both runs train"),
        )):
            runs = os.path.join(root, str(k))
            os.makedirs(runs)
            watcher = Used(runs) if "PC is used" in what else None
            if watcher:
                watcher.start()
            press = lambda x, runs=runs: json.dumps([sys.executable, "-c", "pass"] if x is None else [sys.executable, "-I", "-B", os.path.join(SRC, "boss", "control.py"), "pause" if x == other else x, runs + ("/other" if x == other else "/state")])  # noqa: E731
            p = subprocess.run([sys.executable, "-B", "-c", QUICK, refuse, str(start_s), runs, press(pause), press(go_on), sys.executable, "-B", os.path.join(root, train[0]), runs, *train[1:]], capture_output=True, text=True, timeout=300)
            left = living(runs)
            if watcher:
                watcher.over = True
            assert not left, "%s: left running: %s; %s" % (what, left, p.stdout[-1500:])
            second = [n for d, _, f in os.walk(runs) for n in f if n == "curve.jsonl" and "two-seed" in d]
            assert not second, "%s: the second pair began" % what
            aside = [n for n in os.listdir(runs) if n.startswith("state-buttons-tried-")] and os.path.exists(os.path.join(runs, "buttons-tried.json")) and not os.path.exists(os.path.join(runs, "state"))
            assert (p.returncode == 0) == bool(aside) == (want is None) and (want is None or want in p.stdout), (what, p.returncode, p.stdout[-1500:], p.stderr[-1500:])
            if watcher:
                with open(os.path.join(runs, "buttons-tried.json"), encoding="utf-8") as f:
                    assert json.load(f)["tries"] == 2, "the PC's use in the middle wasn't noticed"
            print("%s: %s" % (what, p.stdout.strip().split("\n")[-1]), flush=True)
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    main()
