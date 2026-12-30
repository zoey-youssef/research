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


def told_start(k, scale, starts, wrong, going):
    """The news of a start."""
    lines = ["Start %d of %d. Distance to the teacher closed:" % (k, scale.starts)]
    lines += ["- %s: %s" % (what, three(starts[n][k])) for n, what in ((plan.T, "today's network"), (plan.C, "the transformer"), (plan.T1, "today's on Gunhed alone")) if k in starts.get(n, {})]
    x = marks.against(plan.C, plan.T, starts)
    lines += ["The transformer's lead in Gunhed so far: %.3f%s. %s" % (x["lead"], "" if x["low"] is None else " (%.3f to %.3f)" % (x["low"], x["high"]), going)]
    lines += ["A wrong token costs at most %s." % ", ".join("%.3f through %s%s" % (w["worst"], way, " (used)" if w["used"] else "") for way, w in wrong.items())]
    return "\n".join(lines)


def whole(scale, do, say, cap_gb):
    """The plan from the memory check to its outcome. ``do``: does a `plan.Step`, given the seconds that the later ones should take, and returns its reading; ``say``: gets the news, (name, text). Returns
    {"trial", "starts", "wrong", "read", "memory_gb"}."""
    begin = [plan.memory_step(scale), plan.trial_step(scale, plan.T1), plan.trial_step(scale, plan.B1)]
    rates = {"today": plan.RATE, "squares": plan.RATE}
    names = lambda k: (plan.T, plan.C) + ((plan.T1,) if k == 1 else ())  # noqa: E731
    left = lambda k: sum(plan.start_step(scale, i, names(i), rates).seconds() for i in range(k + 1, scale.starts + 1))  # noqa: E731
    later = lambda i: sum(s.seconds() for s in begin[i + 1 :]) + left(0)  # noqa: E731

    most = grown(do(begin[0], later(0))["peaks"], scale)
    say("memory", "The memory check: a start would reach %.2f GB, of %.1f." % (most, cap_gb))
    if most > cap_gb:
        raise Over("a start would reach %.2f GB of memory, over %.1f" % (most, cap_gb))

    readings = [do(s, later(i)) for i, s in enumerate(begin) if i]
    today, squares = ({r: closed_of(x, plan.label(r)) for r in plan.RATES} for x in readings)
    for what, found in (("today's network", today), ("the transformer", squares)):
        if all(x is None for x in found.values()):
            raise Over("the trial: no learning rate gave finite numbers for %s" % what)
    more = marks.beyond(squares)
    if more is not None:
        squares[more] = closed_of(do(plan.trial_step(scale, plan.B1, (more,), "trial-beyond"), left(0)), plan.label(more))
    trial = {**marks.trial(today, squares), "found": {k: {plan.label(r): x for r, x in v.items()} for k, v in (("today", today), ("squares", squares))}}
    rates.update(trial["rates"])
    out = {"trial": trial, "starts": {}, "wrong": {}, "memory_gb": most}
    each = lambda v: ", ".join("%s: %s" % (r, "not finite" if x is None else "%.3f" % x) for r, x in v.items())  # noqa: E731
    say("trial", "The trial, Gunhed alone. Today's network: %s; it takes %g. The transformer: %s; it takes %g, and is %.3f behind.%s" % (each(trial["found"]["today"]), rates["today"], each(trial["found"]["squares"]), rates["squares"], trial["behind"], " That is too far: the run stops." if trial["stop"] else ""))
    if trial["stop"]:
        return {**out, "read": marks.read({}, trial_stop=True)}

    early = False
    for k in range(1, scale.starts + 1):
        add(out, do(plan.start_step(scale, k, names(k), rates), left(k)))
        early = marks.stops(out["starts"])
        say("start-%d" % k, told_start(k, scale, out["starts"], out["wrong"][str(k)], "That is too little: the run stops early." if early else "It goes on." if k < scale.starts else "That was the last start."))
        if early:
            break
    return {**out, "read": marks.read(out["starts"], early=early)}


def add(out, reading):
    """Puts a start's reading into ``out``. All networks of a start must have had the same pictures."""
    k = reading["start"]
    for name, x in reading["networks"].items():
        out["starts"].setdefault(name, {})[k] = x["closed"]
        seen = out.setdefault("order", {}).setdefault(str(k), {})
        for g, order in reading["order"].items():
            if seen.setdefault(g, order) != order:
                raise Over("start %d: %s learned from other pictures of %s than the networks before it" % (k, name, g))
    for name, ways in reading["wrong_token"].items():
        out["wrong"][str(k)] = marks.used(reading["networks"][name]["closed"], ways)


def further(scale, out, names, starts, do, say):
    """More starts after the run's end, on Zoey's word (plan.md, "Outcomes"): B, B1 or more of T1. ``out``: `whole`'s. What was asked for is kept in "further"."""
    steps = [plan.start_step(scale, k, names, out["trial"]["rates"], "+".join(names)) for k in starts]
    for i, s in enumerate(steps):
        reading = do(s, sum(x.seconds() for x in steps[i + 1 :]))
        add(out, reading)
        say(s.name, "%s. Distance closed: %s" % (s.name, "; ".join("%s %s" % (n, three(x["closed"])) for n, x in reading["networks"].items())))
    early, asked = out["read"]["outcome"] == marks.STOP_EARLY, [list(names), list(starts)]
    return {**out, "further": [x for x in out.get("further", []) if x != asked] + [asked], "read": marks.read(out["starts"], early=early)}


def with_further(scale, out, was, do, say):
    """``out``, `whole`'s, with the further starts of ``was``, what a run before it found: their readings are there and are only taken in again."""
    for names, starts in was.get("further", []):
        out = further(scale, out, names, starts, do, say)
    return out


def told_read(read):
    """The outcome in words."""
    lines = ["The outcome: %s. It leads to: %s." % (read["outcome"], read["leads_to"])]
    if "main" in read:
        x = read["main"]
        lines.append("The transformer against today's network in Gunhed: %+.3f%s, %s." % (x["lead"], "" if x["low"] is None else " (%.3f to %.3f)" % (x["low"], x["high"]), x["word"]))
        lines.append("In the other games: %s." % ", ".join("%s %+.3f" % (NAMES[g], -w) for g, w in x["worse"].items()))
    if "gap" in read:
        lines.append("Today's network of three games is %.3f behind the one of Gunhed alone: %s." % (read["gap"]["behind"], read["gap"]["word"]))
    if "helps" in read:
        lines.append("The game's own vector against a shared one: %+.3f, %s." % (read["helps"]["lead"], read["helps"]["word"]))
    return "\n".join(lines)


def dumps(out):
    """``out`` as it is written: JSON has no numbers as keys."""
    return json.loads(json.dumps(out))


def loads(out):
    return {**out, "starts": {n: {int(k): x for k, x in v.items()} for n, v in out["starts"].items()}}
