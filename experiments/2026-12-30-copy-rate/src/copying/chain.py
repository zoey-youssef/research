"""The order of the steps (plan.md, "Steps"), each in a process of its own (`child`), which is started again as long as it gets further. This process has no torch: it waits, reads and decides."""

from __future__ import annotations

import dataclasses
import fcntl
import json
import os
import subprocess
import sys
import time

from boss import progress

from . import child, marks, plan

TRIES = 3
"""So many ends in a row of a step that got no further, and the run stops."""
PAUSE, STOP = "pause", "stop"
NAMES = {"gunbird": "Gunbird", "gunhed": "Gunhed", "batsugunsp": "Batsugun"}


class Over(RuntimeError):
    """The run ends here. ``by_hand``: somebody said so."""

    def __init__(self, why, by_hand=False):
        super().__init__(why)
        self.by_hand = by_hand


class Runner:
    """Does steps. ``root``: the run's folder; ``data``: the folder of the pictures aside, which runs of the same code share; ``job``: what every step's process needs (`child.work`); ``command``: how one is started,
    with the job's file after it."""

    def __init__(self, base, root, data, job, command, log):
        self.base, self.root, self.data, self.log, self.command = base, root, data, log, command
        self.job = {**job, "data": data, "log": self.at("log.txt"), "halt": self.halt_file, "beat": self.at("beat"), "status": self.at("status.txt")}
        self.told, self.process, self.waited = False, None, lambda: None
        os.makedirs(root, exist_ok=True)
        self.lock = open(os.path.join(base, "lock"), "w")  # noqa: SIM115: held until this process and its step's are gone
        try:
            fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise SystemExit("another run of this experiment is still there") from None
        for old in (self.at("over.json"), self.halt_file):  # whoever begins a run wants it to go, whatever was said to the one before
            if os.path.exists(old):
                os.remove(old)

    @property
    def halt_file(self):
        return os.path.join(self.base, "HALT")

    def at(self, *p):
        return os.path.join(self.root, *p)

    def listen(self):
        """A signal to this process stops the run as `STOP` does."""

        def heard(_):
            self.told = True
            if self.process is not None and self.process.poll() is None:
                self.process.terminate()

        child.listen(heard)

    def let(self):
        """Returns when the run may go on: at once, or when a pause is over. Raises `Over` when it is told to stop."""
        paused = False
        while True:
            word = None
            try:
                with open(self.halt_file, encoding="utf-8") as f:
                    word = f.read().strip()
            except FileNotFoundError:  # nobody said anything, or it was taken back just now
                pass
            if self.told or word == STOP:
                if word:
                    os.remove(self.halt_file)
                raise Over("stopped by hand; the same command goes on", by_hand=True)
            if word is None:
                if paused:
                    self.log("goes on")
                return
            if not paused:
                self.log("paused: nothing of it is on the graphics card (run.sh --go goes on)")
                progress.publish_text(self.at("status.txt"), "paused\n")
                paused = True
            child.touch(self.at("beat"))
            self.waited()
            time.sleep(0.5)

    def once(self, job_file):
        """One process of a step, to its end. The Mac doesn't fall asleep by itself meanwhile."""
        self.process = subprocess.Popen([*self.command, job_file], pass_fds=[self.lock.fileno()], stdin=subprocess.DEVNULL)
        if sys.platform == "darwin":
            subprocess.Popen(["/usr/bin/caffeinate", "-i", "-w", str(self.process.pid)], stdin=subprocess.DEVNULL)
        if self.told:  # it came while the process was being made
            self.process.terminate()
        while True:
            try:
                return self.process.wait(1.0)
            except subprocess.TimeoutExpired:
                self.waited()

    def result(self, name, out, step, later_s, **more):
        """What the step ``name`` left in the file ``out``, after doing it if it isn't done."""
        if os.path.exists(out):
            was = progress.read_json(out)
            if all(was["binding"].get(k) == v for k, v in self.job["binding"].items()):
                return was
            if step is not None:
                raise Over("%s was made by other code or data" % out)
        job_file, saved, tries = self.at("jobs", name + ".json"), os.path.join(os.path.dirname(out), "state.pt"), 0
        progress.write_json(job_file, {**self.job, "step": step and dataclasses.asdict(step), "out": out, "later_s": later_s, **more})
        stamp = lambda: os.stat(saved).st_mtime_ns if step is not None and os.path.exists(saved) else None  # noqa: E731
        while True:
            self.let()
            before = stamp()
            child.touch(self.at("beat"))
            self.log("%s begins" % name)
            code = self.once(job_file)
            if code == child.DONE:
                return progress.read_json(out)
            if code in (child.NOT_FINITE, child.REFUSED):
                raise Over("%s ended with exit code %d; its reason is in %s" % (name, code, self.at("log.txt")))
            if code == child.HALTED:
                self.let()
                continue
            tries = 0 if stamp() != before else tries + 1
            if tries >= TRIES:
                raise Over("%s ended %d times without getting further, the last time with exit code %d" % (name, TRIES, code))
            self.log("%s ended with exit code %d and is started again" % (name, code))

    def prepared(self, **more):
        out = self.result("prepare", os.path.join(self.data, "prepared.json"), None, 0, **more)
        self.job["yardstick"] = out["yardstick"]
        return out

    def do(self, step, later_s=0):
        return self.result(step.name, self.at("steps", step.name, "reading.json"), step, later_s)

    def say(self, name, text):
        """News, once: a file for whoever waits for it (`news`), and the log."""
        progress.write_text(self.at("news", name + ".txt"), text + "\n")
        self.log(text)

    def over(self, why, code):
        progress.write_json(self.at("over.json"), {"why": why, "code": code})
        progress.publish_text(self.at("status.txt"), "over: %s\n" % why)
        self.log("over: %s" % why)


def grown(peaks, scale):
    """The most memory, in GB, that a start would reach if it went on growing as in the memory check: ``peaks``, [(update, peak)]. The first fifth, in which everything is made, doesn't count, nor does
    the largest rise between two readings: a single one is something that was made late, and growth has others."""
    xs = [(u, y) for u, y in peaks if u >= scale.memory / 5]
    if len(xs) < 4 or [u for u, _ in xs] != sorted({u for u, _ in xs}):
        raise ValueError("no readings to judge the memory by: %s" % (peaks,))
    rises = sorted((b[1] - a[1]) / (b[0] - a[0]) for a, b in zip(xs, xs[1:]))[:-1]
    return xs[-1][1] + max(0.0, marks.mean(rises)) * (scale.updates - scale.memory)


def closed_of(reading, label, game=plan.JUDGE):
    x = reading["networks"][label]["closed"]
    return None if x is None else x[game]


def three(closed):
    return ", ".join("%s %.3f" % (NAMES[g], closed[g]) for g in plan.GAMES if g in closed)


def told_start(k, scale, starts, going):
    """The news of a start."""
    lines = ["Start %d of %d. Distance to the teacher closed:" % (k, scale.starts)]
    lines += ["- %s: %s" % (what, three(starts[n][k])) for n, what in ((plan.T, "three games in one network"), (plan.T1, "Gunhed alone"))]
    return "\n".join([*lines, "%s %s" % (told_gap(marks.gap(starts)), going)])


def told_gap(x):
    """The gap in words."""
    several = "" if x["low"] is None else ", 95%% range %.3f to %.3f, by start %s" % (x["low"], x["high"], ", ".join("%.3f" % y for y in x["by_start"]))
    return "In Gunhed the copy of three games is %.3f behind the one of Gunhed alone%s." % (x["behind"], several)


def whole(scale, do, say, cap_gb, order=None):
    """The plan from the memory check to its outcome. ``do``: does a `plan.Step`, given the seconds that the later ones should take, and returns its reading; ``say``: gets the news, (name, text); ``order``: the
    fingerprint that the trial's pictures must have, those of the stored trial. Returns {"trial", "starts", "read", "memory_gb"}."""
    memory, tried = plan.memory_step(scale), plan.trial_step(scale)
    left = lambda k: (scale.starts - k) * plan.start_step(scale, 1, plan.NEW_RATE).seconds()  # noqa: E731

    most = grown(do(memory, tried.seconds() + left(0))["peaks"], scale)
    say("memory", "The memory check: a start would reach %.2f GB, of %.1f." % (most, cap_gb))
    if most > cap_gb:
        raise Over("a start would reach %.2f GB of memory, over %.1f" % (most, cap_gb))

    reading = do(tried, left(0))
    new = closed_of(reading, plan.label(plan.NEW_RATE))
    if new is not None and order is not None and reading["order"] != {plan.JUDGE: order}:
        raise Over("the trial learned from other pictures than the stored one, so the two can't be compared")
    trial = marks.trial(new)
    out = {"trial": trial, "starts": {}, "memory_gb": most}
    say("trial", "The trial, Gunhed alone: %s at %g, against the stored %.3f at %g. Both copies are trained at %g." % ("no finite number" if new is None else "%.3f" % new, plan.NEW_RATE, trial["old"], plan.STORED_TRIAL["rate"], trial["rate"]))

    for k in range(1, scale.starts + 1):
        add(out, do(plan.start_step(scale, k, trial["rate"]), left(k)))
        out["stopped"] = marks.stops(out["starts"])
        say("start-%d" % k, told_start(k, scale, out["starts"], "Two more starts could hardly change the reading: the run stops." if out["stopped"] else "It goes on." if k < scale.starts else "That was the last start."))
        if out["stopped"]:
            break
    return {**out, "read": marks.read(out["starts"])}


def add(out, reading):
    """Puts a start's reading into ``out``."""
    k = reading["start"]
    for name, x in reading["networks"].items():
        out["starts"].setdefault(name, {})[k] = x["closed"]
    out.setdefault("order", {})[str(k)] = reading["order"]


def told_read(read):
    """The outcome in words."""
    beside = lambda n: ", ".join("%s %+.3f" % (NAMES[g], v) for g, v in read["beside"][n].items())  # noqa: E731
    return "\n".join([
        "The outcome: %s. It leads to: %s." % (read["outcome"], read["leads_to"]),
        told_gap(read["gap"]),
        "Beside the stored copies (0.0003, one start): three games in one network %s; Gunhed alone %s." % (beside(plan.T), beside(plan.T1)),
    ])


def dumps(out):
    """``out`` as it is written: JSON has no numbers as keys."""
    return json.loads(json.dumps(out))
