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
KEEP_S, GRACE_S = 10.0, 120.0
"""How often the time spent is written down, and how long a step has to save itself once the time is over."""
PAUSE, STOP = "pause", "stop"
NAMES = {"gunbird": "Gunbird", "gunhed": "Gunhed", "batsugunsp": "Batsugun"}


class Over(RuntimeError):
    """The run ends here. ``by_hand``: somebody said so; ``ended``: the exit code of the step that couldn't be done."""

    def __init__(self, why, by_hand=False, ended=None):
        super().__init__(why)
        self.by_hand, self.ended = by_hand, ended


class Late(Over):
    """The time that the run may take is over."""


class Runner:
    """Does steps. ``root``: the run's folder; ``data``: the folder of the pictures aside, which runs of the same code share; ``job``: what every step's process needs (`child.work`); ``command``: how one is started,
    with the job's file after it; ``limit_s``: how long steps may run in all, over every start of the run (None: no limit). A pause doesn't count."""

    def __init__(self, base, root, data, job, command, log, limit_s=None):
        self.base, self.root, self.data, self.log, self.command = base, root, data, log, command
        self.job = {**job, "data": data, "log": self.at("log.txt"), "halt": self.halt_file, "beat": self.at("beat"), "status": self.at("status.txt")}
        self.told, self.process, self.waited, self.limit_s = False, None, lambda: None, limit_s
        os.makedirs(root, exist_ok=True)
        self.spent = progress.read_json(self.at("spent.json")) if os.path.exists(self.at("spent.json")) else 0.0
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
        last = kept = time.monotonic()
        late = None
        try:
            while True:
                try:
                    return self.process.wait(1.0)
                except subprocess.TimeoutExpired:
                    self.waited()
                finally:
                    now = time.monotonic()
                    self.spent, last = self.spent + now - last, now
                if now - kept > KEEP_S:
                    progress.write_json(self.at("spent.json"), self.spent)
                    kept = now
                if self.late() and late is None:
                    self.log("the time limit is reached: the step is told to save itself and leave")
                    self.process.terminate()
                    late = now
                elif late is not None and now - late > GRACE_S:
                    self.process.kill()
        finally:
            progress.write_json(self.at("spent.json"), self.spent)

    def late(self):
        return self.limit_s is not None and self.spent >= self.limit_s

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
            if self.late():
                raise Late("the time limit of %.3g hours of running was reached before %s was done" % (self.limit_s / 3600, name))
            before = stamp()
            child.touch(self.at("beat"))
            self.log("%s begins" % name)
            code = self.once(job_file)
            if code == child.DONE:
                return progress.read_json(out)
            if code in (child.NOT_FINITE, child.REFUSED):
                raise Over("%s ended with exit code %d; its reason is in %s" % (name, code, self.at("log.txt")))
            if code == child.HALTED or self.late():
                continue
            if code == child.GUARD and step is not None and step.anew:  # it would only begin again, and need as much
                raise Over("%s needs more memory than it may take" % name, ended=code)
            tries = 0 if stamp() != before else tries + 1
            if tries >= TRIES:
                raise Over("%s ended %d times without getting further, the last time with exit code %d" % (name, TRIES, code), ended=code)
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


def three(closed):
    return ", ".join("%s %.3f" % (NAMES[g], closed[g]) for g in plan.GAMES if g in closed)


WHAT = {plan.T: "three games in one network", plan.T1: "Gunhed alone"}


def told_start(k, scale, starts):
    """The news of a start."""
    lines = ["Start %d of %d. Distance to the teacher closed:" % (k, scale.starts)]
    lines += ["- %s at %s: %s" % (WHAT[n], plan.label(r), three(starts[plan.copy(n, r)][k])) for r in (plan.LOW, plan.HIGH) for n in (plan.T, plan.T1)]
    return "\n".join([*lines, *told_gaps(marks.read(starts)), "It goes on." if k < scale.starts else "That was the last start."])


def told_gaps(read):
    """The two gaps and their difference in words."""
    several = lambda x: "" if x["low"] is None else ", 95%% range %.3f to %.3f, by start %s" % (x["low"], x["high"], ", ".join("%.3f" % y for y in x["by_start"]))  # noqa: E731
    lines = ["At %s three games in one network are %.3f behind Gunhed alone, in Gunhed%s. They leave %.2f times as much undone." % (r, x["mean"], several(x), x["ratio"]) for r, x in read["gaps"].items()]
    return [*lines, "The gap at 0.0003 minus the gap at 0.001 is %.3f%s: above 0, it is smaller at 0.001." % (read["shrinks"]["mean"], several(read["shrinks"]))]


def fits(scale, together, do, say, cap_gb):
    """Whether a start fits into the memory; (the most it would reach, or None when the guard stopped the check; the check's reading)."""
    step = plan.memory_step(scale, together)
    try:
        reading = do(step, scale.starts * sum(s.seconds() for s in plan.start_steps(scale, 1, together)))
    except Over as e:
        if e.ended != child.GUARD:
            raise
        say(step.name, "The memory check of %s: the guard stopped it." % ("all four copies" if together else "a pair"))
        return False, None
    most, each = grown(reading["peaks"], scale), reading["seconds"] / reading["updates"]
    say(step.name, "The memory check of %s: a start would reach %.2f GB, of %.1f. %.2f s an update: about %.1f hours for the %d starts." % ("all four copies" if together else "a pair", most, cap_gb, each, each * scale.updates * scale.starts * (1 if together else 2) / 3600, scale.starts))
    return most <= cap_gb, most


def whole(scale, do, say, cap_gb, together=None, keep=lambda together: None):
    """The plan from the memory check to its outcome. ``do``: does a `plan.Step`, given the seconds that the later ones should take, and returns its reading; ``say``: gets the news, (name, text); ``together``: what an
    earlier run of it found, whether all four copies fit into the memory at once (None: not known); ``keep``: gets that. Returns
    {"starts", "together", "read", "memory_gb", "order", "late"}. When the time runs out, "late" says so, and the rest is about the starts that are finished; with none, `Late` goes on."""
    ok, most = (False, None) if together is False else fits(scale, True, do, say, cap_gb)
    together = ok
    keep(together)
    if not ok:
        ok, most = fits(scale, False, do, say, cap_gb)
        if not ok:
            raise Over("not even a pair of copies fits into %.1f GB of memory" % cap_gb)
    steps = [s for k in range(1, scale.starts + 1) for s in plan.start_steps(scale, k, together)]
    out = {"starts": {}, "together": together, "memory_gb": most, "order": {}, "late": None}
    for i, s in enumerate(steps):
        try:
            reading = do(s, sum(x.seconds() for x in steps[i + 1 :]))
        except Late as e:
            done = list(range(1, s.start))
            if not done:
                raise
            out["starts"] = {n: {k: x[k] for k in done} for n, x in out["starts"].items()}  # without half a start, of a pair alone
            out["late"] = "%s. Only %d of %d starts are finished, and the reading is of those alone: a hint, since the marks are for %d." % (str(e).capitalize(), len(done), scale.starts, scale.starts)
            break
        add(out, reading)
        if i + 1 == len(steps) or steps[i + 1].start != s.start:
            say("start-%d" % s.start, told_start(s.start, scale, out["starts"]))
    return {**out, "read": marks.read(out["starts"])}


def add(out, reading):
    """Puts a step's reading into ``out``. All copies of a start must have had the same pictures."""
    k = reading["start"]
    for name, x in reading["networks"].items():
        out["starts"].setdefault(name, {})[k] = x["closed"]
    if out["order"].setdefault(str(k), reading["order"]) != reading["order"]:
        raise Over("start %d: its copies learned from other pictures" % k)


def told_out(out):
    """The outcome in words, and first of all whether the time ran out."""
    return (out["late"] + "\n" if out["late"] else "") + told_read(out["read"], out["starts"])


def told_read(read, starts):
    signed = lambda by: ", ".join("%s %+.3f" % (NAMES[g], v) for g, v in by.items())  # noqa: E731
    lines = ["The outcome at 0.001: %s. It leads to: %s." % (read["gap_word"], read["leads_to"]), "The learning rate: %s." % read["rate_word"], *told_gaps(read)]
    if read["gaps"][plan.label(plan.LOW)]["mean"] <= marks.GONE + marks.SLACK:
        lines.append("The stored gap of 0.092 didn't come back at 0.0003 either, so there was little to shrink.")
    was = {n: {g: marks.mean(starts[plan.copy(n, plan.LOW)][k][g] for k in starts[plan.copy(n, plan.LOW)]) - v for g, v in by.items()} for n, by in plan.STORED_COPIES.items()}
    lines.append("At 0.0003 against the stored copies: %s." % "; ".join("%s: %s" % (WHAT[n], signed(by)) for n, by in was.items()))
    return "\n".join([*lines, "What the higher rate changes: %s." % "; ".join("%s: %s" % (WHAT[n], signed(by)) for n, by in read["gains"].items())])


def dumps(out):
    """``out`` as it is written: JSON has no numbers as keys."""
    return json.loads(json.dumps(out))
