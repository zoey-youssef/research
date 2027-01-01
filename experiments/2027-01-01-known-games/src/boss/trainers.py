"""The trainers' processes, seen from the scheduler: start, watch, ask to stop, kill. Torch-free."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time

import psutil

from . import progress

WATCHED = ("curve.jsonl", "trainer.log")


def command(path):
    return [sys.executable, "-I", "-B", "-u", "-X", "utf8", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "main.py"), "--trainer", path]


def kill_tree(process):
    """Kills a psutil process and everything below it, and waits until they are gone."""
    try:
        tree = process.children(recursive=True) + [process]
    except psutil.Error:
        tree = [process]
    for p in tree:
        try:
            p.kill()
        except psutil.Error:
            pass
    psutil.wait_procs(tree, timeout=30)


class Trainers:
    """``silence_s``: a trainer that logs nothing for longer is killed: `poll` gives None for it, and the scheduler ends its pair as a fault. ``quiet_s``: one that logs nothing for so long is told of first
    (`quiet`), once for each start. ``command`` is for the checks, which run small scripts instead of trainers."""

    def __init__(self, ctx, *, silence_s, quiet_s=None, command=command):
        self.ctx, self.silence_s, self.quiet_s, self.command = ctx, silence_s, quiet_s, command
        self.running = {}
        me = psutil.Process()
        self.me = [me.pid, me.create_time()]

    def start(self, job):
        """Starts ``job`` (`trainer.Run`'s, without "scheduler" and "asked"). A process an earlier scheduler
        left on the same run is killed first: two would write the same files."""
        name, rd = job["name"], self.ctx.run_dir(job["name"])
        os.makedirs(rd, exist_ok=True)
        self.evict(rd)
        asked = os.path.exists(os.path.join(rd, "stop"))  # the last one was, and it is still there if that one didn't get to leave
        if asked:
            os.remove(os.path.join(rd, "stop"))
        path = os.path.join(rd, "job.json")
        progress.write_json(path, {"ctx": self.ctx.d, "job": dict(job, scheduler=self.me, asked=asked)})
        with open(os.path.join(rd, "trainer.log"), "ab") as out:
            p = subprocess.Popen(self.command(path), stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT)
        ps = psutil.Process(p.pid)
        progress.write_json(os.path.join(rd, "trainer.json"), {"pid": p.pid, "created": ps.create_time()})
        self.running[name] = {"popen": p, "ps": ps, "rd": rd, "since": time.time(), "job": job}

    def evict(self, rd):
        path = os.path.join(rd, "trainer.json")
        if not os.path.exists(path):
            return
        was = progress.read_json(path)
        try:
            p = psutil.Process(was["pid"])
            if abs(p.create_time() - was["created"]) < 1.0:
                self.ctx.log("a trainer of an earlier scheduler still holds %s (pid %d): killed" % (os.path.basename(rd), was["pid"]))
                kill_tree(p)
        except psutil.Error:
            pass

    def youngest(self):
        """The seconds since the last start of one that runs, or None: until it has filled its memory, a look at the memory says little."""
        return min((time.time() - t["since"] for t in self.running.values()), default=None)

    def poll(self):
        """[(name, exit code)] of the trainers that ended since the last call; None for one killed
        because it fell silent."""
        out = []
        for name, t in list(self.running.items()):
            code = t["popen"].poll()
            if code is None and self._silent(t):
                self.ctx.log("%s has logged nothing for over %g s: killed" % (name, self.silence_s))
                kill_tree(t["ps"])
                t["popen"].wait()
            elif code is None:
                continue
            del self.running[name]
            out.append((name, code))
        return out

    def _silent(self, t, over=None):
        last = t["since"]
        for f in WATCHED:
            p = os.path.join(t["rd"], f)
            if os.path.exists(p):
                last = max(last, os.path.getmtime(p))
        return time.time() - last > (self.silence_s if over is None else over)

    def quiet(self):
        """[(name, the seconds without a line)] of the trainers that have logged nothing for over ``quiet_s`` and haven't been told of since their start. A paused pair has no trainers, so a pause is never
        counted as silence."""
        out = []
        for name, t in self.running.items():
            if self.quiet_s is not None and not t.get("told") and self._silent(t, self.quiet_s):
                t["told"] = True
                out.append((name, self.quiet_s))
        return out

    def ask_to_stop(self):
        for t in self.running.values():
            open(os.path.join(t["rd"], "stop"), "w").close()

    def stop(self, wait_s):
        """Asks every trainer to save and leave, kills those that haven't after ``wait_s``, and
        returns [(name, exit code or None)]."""
        self.ask_to_stop()
        out, end = [], time.time() + wait_s
        while self.running and time.time() < end:
            out += self.poll()
            time.sleep(0.05)
        return out + self.kill()

    def kill(self):
        out = []
        for name, t in self.running.items():
            self.ctx.log("%s didn't leave in time: killed" % name)
            kill_tree(t["ps"])
            t["popen"].wait()
            out.append((name, None))
        self.running = {}
        return out


def record_death(rd, what):
    """Adds a death to the run's record and returns how many it has had."""
    path = os.path.join(rd, "deaths.jsonl")
    with open(path, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps({"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **what}) + "\n")
    return len(progress.read_jsonl(path))
