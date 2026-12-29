"""The training's one long-lived process: it gives the runs their turns (`Scheduler.next_up`), two side by side, pauses and goes on (`boss.control`), and stops a run, or pauses all, where
plan.md says ("Order, pausing and faults"). All it knows is on disk, so `Scheduler.run` started again goes on where it was, and stays paused if it was. It plays no games: the Mac does.
Torch-free. From 2026-12-24-long-run."""

from __future__ import annotations

import itertools
import os
import subprocess
import time

from gthrl.speed import times
from gthrun import memguard, pcuse

from scoring import stages

from . import begin, context, control, course, progress, settings, shared, tail, teaching, unheard
from .trainers import Trainers, record_death

GB = 1e9
POLL_S = 0.25
DONE = "done"
TIME_UP = "hours"
"""The outcome when the work has taken the context's "work_s" seconds, pauses not counted: the runs save, and a start after it ends at once."""
LEAVE_S = settings.GUARD_GRACE_S - 20


class Stop(Exception):
    def __init__(self, outcome, code, why):
        super().__init__(why)
        self.outcome, self.code = outcome, code


NVIDIA_SMI = ["nvidia-smi"]


def gpu_used_gb():
    """The GPU memory in use by everything, as the driver says, or None when it doesn't answer."""
    try:
        out = subprocess.run([*NVIDIA_SMI, "--query-gpu=memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True, check=True, timeout=10).stdout
        return float(out.split()[0]) * 1.048576e6 / GB
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        return None


def in_a_row(deaths):
    """How many of a run's last deaths came without a new checkpoint between them. ``deaths``: the rows of its ``deaths.jsonl``."""
    n = 0
    while n < len(deaths) and deaths[-1 - n]["checkpoint"] == deaths[-1]["checkpoint"]:
        n += 1
    return n


class Scheduler:
    """``guard``: a started `memguard.MemoryGuard`. ``beat_fn()`` records this invocation's time; ``free_fn(path)``: the disk free, in GB; ``used_fn()``: `gpu_used_gb`."""

    def __init__(self, ctx, guard, *, beat_fn, free_fn=stages.free_gb, used_fn=gpu_used_gb):
        self.ctx, self.guard, self.log = ctx, guard, ctx.log
        self.beat_fn, self.free_fn, self.used_fn = beat_fn, free_fn, used_fn
        os.makedirs(ctx.path("runs"), exist_ok=True)
        self.trainers = Trainers(ctx, silence_s=ctx.d["silence_s"])
        self.clock = control.Clock(ctx.path("clock.json"))
        self.stage = "setup"
        self.last_status = self.last_gpu = 0.0
        self.gpu_now = self.gpu_peak = None
        self.gpu_over = 0
        self.asked = {}
        """{run: the frame that its trainer was last told to train to}."""
        self.leaving = set()
        """The runs that `drop` has asked to leave, until they have."""
        pc = {"path": None, **(ctx.d.get("pc") or {})}
        times = pc.pop("unheard", (unheard.ALARM_S, unheard.LEAVE_S))
        self.pc = pcuse.Watch(**pc, log=self.log, alarm=lambda text: self.why() == control.BLIND or self.alarm("watcher", text))  # its words are for a pause for the PC's use
        self.unheard = unheard.Unheard(self.pc, times)

    def run(self):
        """(outcome, exit code, why)."""
        try:
            self.ctx.make_probe()
            begin.begin(self.ctx)
            self.stage = "training"
            self.train()
            self.stage = DONE
            self.status()
            return DONE, 0, ""
        except Stop as e:
            outcome, code, why = e.outcome, e.code, str(e)
        except begin.Refused as e:
            outcome, code, why = "stored state", settings.BEGIN_EXIT, str(e)
        except memguard.MemoryCapExceeded as e:  # still too much with the runs gone
            outcome, code, why = "guard", memguard.GUARD_EXIT, str(e)
        finally:
            if self.trainers.running:  # an interrupt or an error of our own: save what trains
                self.trainers.stop(LEAVE_S)
            self.clock.save()
        self.alarm(outcome, why)
        self.stage = "stopped (%s)" % outcome
        self.status()
        return outcome, code, why

    def alarm(self, kind, text, run=None):
        """A line in ``alarms.jsonl``: the Mac's watch (`chain/taught_chain.py`) sends each one as a message."""
        self.log("ALARM (%s): %s" % (kind, text))
        progress.append(self.ctx.path("alarms.jsonl"), {"t": time.time(), "kind": kind, "run": run, "text": text})

    # What every loop looks at.

    def tick(self):
        """Whether Zoey uses the PC, the limits, each of which pauses the runs, and the status."""
        self.in_use()
        paused = control.paused(self.ctx.state)
        self.clock.tick(not paused)
        if self.guard.tripped is not None:
            self.fault("memory", self.guard.tripped)
            self.leave_card()
            self.guard.recover("the runs")
        if self.ctx.d.get("work_s") is not None and self.clock.worked >= self.ctx.d["work_s"]:
            raise Stop(TIME_UP, settings.TIME_EXIT, "%.1f hours of work are over, with what came before the training: the runs save and stop where they are" % settings.HOURS)
        if self.ctx.d["deadline"] and time.time() > self.ctx.d["deadline"]:
            raise Stop("time", settings.MEASURE_EXIT, "the time for this is up")
        if self.ctx.d["device"] == "cuda" and time.time() - self.last_gpu >= 5.0:
            self.last_gpu, self.gpu_now = time.time(), self.used_fn()
            if self.gpu_now is not None:
                self.gpu_peak = max(self.gpu_peak or 0.0, self.gpu_now)
                self.gpu_over = self.gpu_over + 1 if self.gpu_now > settings.GPU_STOP_GB and self.trainers.running and not control.paused(self.ctx.state) else 0
                if self.gpu_over >= settings.GPU_LOOKS:
                    self.gpu_over = 0
                    self.fault(settings.CARD, "%.1f GB in use on the card, over %g for %d looks" % (self.gpu_now, settings.GPU_STOP_GB, settings.GPU_LOOKS))
        if time.time() - self.last_status >= self.ctx.scale.status_every_s:
            free = self.free_fn(self.ctx.state)
            if free < settings.STOP_FREE_GB:
                self.fault("disk", "%.1f GB of disk free, under %g" % (free, settings.STOP_FREE_GB))
            self.beat_fn()
            private, resident = memguard.tree_memory(self.guard.proc)
            progress.append(self.ctx.path("memory.jsonl"), {"t": time.time(), "private_gb": round(private / GB, 3), "resident_gb": round(resident / GB, 3), "gpu_gb": self.gpu_now, "free_gb": round(free, 1), "running": sorted(self.trainers.running), "youngest_s": self.trainers.youngest()})
            self.status()

    def why(self):
        """The reason of the pause that is on, or None."""
        return (control.paused(self.ctx.state) or {}).get("why")

    def in_use(self):
        """Pauses while Zoey uses the PC, or while its watcher doesn't say whether they do, and ends those pauses, and no other, once they have left it."""
        was = self.why()
        said = self.pc.look(was in control.OWN)
        self.silence()
        if said and said[0] == pcuse.GO_ON:
            if control.go_on(self.ctx.state, only=was):
                self.log("the PC is free again (%s): the runs go on" % said[1])
        elif said and self.ctx.d["deadline"]:  # the speed test ends: it has no time to wait
            raise Stop(pcuse.REASON, settings.MEASURE_EXIT, "the PC is in use: " + said[1])
        elif said and control.pause(self.ctx.state, pcuse.REASON, said[1]):
            self.log("the PC is in use (%s): the runs pause" % said[1])
        elif said:
            was = control.paused(self.ctx.state)
            if was and was["why"] == settings.CARD and time.time() - was["t"] <= settings.CARD_WAIT_S and control.becomes(self.ctx.state, settings.CARD, pcuse.REASON, said[1]):
                self.alarm(settings.CARD, "it was the PC's use that filled the card (%s): the runs go on by themselves after it" % said[1])

    def silence(self):
        """No usable report of the watcher: says so, whatever goes on but a pause for the PC's use, where `pcuse.Watch` does; then the runs leave the card. The speed test ends at the first."""
        what = self.unheard.look()
        if what is None or self.why() == pcuse.REASON:
            return
        text = "the PC's watcher has given no usable report for %.0f min (%s), so the runs wouldn't leave when the PC is used" % (self.unheard.silent / 60, pcuse.report(self.pc.path)[2])
        if self.ctx.d["deadline"]:
            raise Stop(control.BLIND, settings.MEASURE_EXIT, text)
        if what == unheard.TELL:
            self.alarm("watcher", "%s. After %.0f min without one they save and leave the card until it is back" % (text, self.unheard.leave_s / 60))
        elif control.pause(self.ctx.state, control.BLIND, text):
            self.alarm("watcher", "the runs are paused: %s. They go on by themselves once it reports again and the PC is free for %.0f min" % (text, self.pc.idle_s / 60))

    def fault(self, why, text):
        """Pauses the runs, and says so once. The speed test, which nobody would tell to go on, ends."""
        if self.ctx.d["deadline"]:
            raise Stop(why, settings.MEASURE_EXIT, text)
        if control.pause(self.ctx.state, why, text):
            self.alarm(why, "the runs are paused: " + text)

    def leave_card(self):
        for name, code in self.trainers.stop(LEAVE_S):
            if code is None:  # it took too long, still starting perhaps: that is no fault of the run
                self.leaving.discard(name)
                self.log("%s goes on from its last checkpoint" % name)
            else:
                self.ended(name, code)

    # Training.

    def file(self, name, *p):
        return os.path.join(self.ctx.run_dir(name), *p)

    def reached(self, name):
        """The frames of the run's checkpoint."""
        path = self.file(name, "checkpoint.json")
        return progress.read_json(path)["frames"] if os.path.exists(path) else 0

    def goal(self, name):
        """The frame at which the run stops, or None: what the course says of it, else where it is for a run of a dropped arm, else the mark at which the arm that it is like was stopped, else `Scale.ends_at`."""
        until = course.read(self.ctx.state)["until"]
        if name in until:
            return until[name]
        if self.dropped(name):
            return self.reached(name)
        arm, seed = self.ctx.runs[name]
        other = settings.ARMS[arm].like if arm in settings.ARMS else None
        stop = self.dropped(settings.run_name(other, seed)) if other else None
        return min(stop.get("frames", self.ctx.scale.ends_at), self.ctx.scale.ends_at) if stop else self.ctx.scale.ends_at

    def dropped(self, name):
        """What the Mac's reading of the test games said when it stopped the run's arm (`boss.reading`), or None. A run that the course names goes by that alone."""
        path = self.ctx.path("drops", self.ctx.runs[name][0] + ".json")
        if name in course.read(self.ctx.state)["until"] or not os.path.exists(path):
            return None
        try:
            found = progress.read_json(path)
        except ValueError:  # still being written
            return None
        return found if found.get("stop") is True and found.get("arm") == self.ctx.runs[name][0] else None

    def judge(self):
        """The plan's early stop: once both runs of an arm are at one of the scale's `stops`, says in ``stop/<arm>-<mark>.json`` what their logs show, and in ``drops/<arm>.json`` when they are to end. Each mark is looked at once, in
        order, and none after a stop. An arm that only follows another (`Arm.like`) is never looked at."""
        rule = self.ctx.d.get("stops")
        for arm, at in itertools.product(dict.fromkeys(a for a, _ in self.ctx.runs.values()), self.ctx.scale.stops) if rule else ():
            if getattr(settings.ARMS.get(arm), "like", None) or os.path.exists(self.ctx.path("drops", arm + ".json")):
                continue
            mark = settings.mark_name(at)
            path, runs = self.ctx.path("stop", "%s-%s.json" % (arm, mark)), [n for n, (a, _) in self.ctx.runs.items() if a == arm]
            if os.path.exists(path) or not all(context.sidecar(self.ctx.run_dir(n), mark) for n in runs):
                continue
            found = shared.stops([progress.read_jsonl(self.file(n, "feed.jsonl")) for n in runs], at // len(self.ctx.names), **rule)
            if found is None:
                continue
            found = {"arm": arm, "mark": mark, "frames": at, "t": time.time(), **found}
            if found["stop"]:  # first: a kill between the two is made good at the next start
                progress.write_json(self.ctx.path("drops", arm + ".json"), found)
            self.alarm("mark", "the early look at %s: %s: %s" % (mark, "both runs stop" if found["stop"] else "they go on", found["why"]))
            progress.write_json(path, found)

    def compared(self):
        """Passes on, once, whether each run's network is the other side's at the last mark where both pulls are equal (`Run.compare`)."""
        for name in self.ctx.runs:
            path, seen = self.file(name, shared.SAME), self.file(name, shared.SAME + ".seen")
            if os.path.exists(path) and not os.path.exists(seen):
                x = progress.read_json(path)
                paused = "; ".join("%s was paused or cut off at %s frames, and began new games there" % (n, ", ".join("%.2fM" % (f / 1e6) for f in at)) for n, at in x["resumed_at"].items() if at)
                self.alarm("sides", "%s at %s, up to where the pulls are equal: %s" % (name, x["mark"], "every number of the network is that of %s" % x["with"] if x["same"] else "the network ISN'T that of %s, %s. The run goes on" % (x["with"], "and this says nothing, as " + paused if paused else "AND NEITHER WAS EVER PAUSED: something else than the pull differs")), name)
                open(seen, "w").close()

    def drop(self):
        """Asks the trainers of a dropped arm to save and leave. They aren't started again: the next arm gets their places."""
        for name, t in self.trainers.running.items():
            found = self.dropped(name)
            if found and name not in self.leaving:
                self.leaving.add(name)
                self.log("%s is stopped by the plan's mark at %s frames: %s" % (name, found.get("mark"), found.get("why")))
                open(os.path.join(t["rd"], "stop"), "w").close()

    def follows(self):
        """The early look at whether the runs follow their teachers (`teaching.judge`). A run that fails it in a game is an alarm, once, and goes on; a game in which every run fails pauses them all, once. Only a person ends that
        pause."""
        found = [progress.read_json(p) if os.path.exists(p) else None for p in (self.file(n, teaching.FOUND) for n in self.ctx.runs)]
        for name, x in zip(self.ctx.runs, found):
            seen = self.file(name, teaching.SEEN)
            if x and not os.path.exists(seen):
                if x["bad"]:
                    self.alarm(teaching.WHY, "%s: %s" % (name, x["text"]), name)
                open(seen, "w").close()
        bad, seen = teaching.failed(found), self.ctx.path(teaching.SEEN)
        if bad and not os.path.exists(seen):
            text = "no agent follows its teacher in %s" % " and ".join(bad)
            if control.pause(self.ctx.state, teaching.WHY, text):  # else it is paused for something else just now, and this is looked at again after that
                self.alarm(teaching.WHY, "the runs are paused, and don't go on by themselves: " + text)
                open(seen, "w").close()

    def finished(self, name):
        goal = self.goal(name)
        return goal is not None and self.reached(name) >= goal

    def halted(self, name):
        path = self.file(name, "halted.json")
        return progress.read_json(path) if os.path.exists(path) else None

    def next_up(self):
        """[(run, the frame to train it to)] of the runs that want a place and don't train, the first ones first. A turn goes to the next multiple of `Scale.check`, so runs without an end
        take turns; who has had fewer goes first, then the order of `Scale.runs`."""
        out, check = [], self.ctx.scale.check
        for i, name in enumerate(self.ctx.runs):
            if name in self.trainers.running or self.halted(name) or self.finished(name):
                continue
            turns, goal = self.reached(name) // check, self.goal(name)
            out.append((turns, i, name, (turns + 1) * check if goal is None else min(goal, (turns + 1) * check)))
        return [x[2:] for x in sorted(out)]

    def train(self):
        while True:
            self.tick()
            if len(self.trainers.running) > 1 and self.ctx.fire("trip"):
                with self.guard.test_cap(1):
                    self.guard.sample()
                continue
            if control.paused(self.ctx.state):
                if self.trainers.running:
                    self.log("pausing")
                    self.leave_card()
                if not control.is_free(self.ctx.state):
                    control.card_free(self.ctx.state, True)
                    self.log("paused (%s): nothing of ours is on the card" % (control.paused(self.ctx.state) or {}).get("why"))
                    self.status()
                time.sleep(POLL_S)
                continue
            control.card_free(self.ctx.state, False)
            self.judge()
            self.drop()
            self.follows()
            self.compared()
            for name, code in self.trainers.poll():
                self.ended(name, code)
            if control.paused(self.ctx.state):
                continue
            self.judge()  # both may have come to their end since: no turn is given to a pair that is to stop
            self.compared()
            waiting = self.next_up()
            for name, until in waiting[: self.ctx.scale.at_once - len(self.trainers.running)]:
                self.trainers.start({"name": name, "until": until, "gpu_cap_gb": settings.GPU_CAP_GB})
                self.asked[name] = until
                self.log("%s started, to frame %d" % (name, until))
            if not self.trainers.running:
                return
            time.sleep(POLL_S)

    def ended(self, name, code):
        self.leaving.discard(name)
        if code == 0 and self.reached(name) < self.asked[name]:
            code = "0, but short of frame %d" % self.asked[name]  # it would start again for ever: counted as a death, it says so and stops
        if code == 0:
            self.log("%s has had its turn: it is at frame %d" % (name, self.reached(name)))
        elif code == settings.STOPPED_EXIT:
            self.log("%s saved and left" % name)
        elif code == memguard.NONFINITE_EXIT:
            self.halt(name, "not finite", "a loss or a weight is no longer finite; the last good checkpoint is kept")
        elif code == settings.GPU_MEMORY_EXIT and self.ctx.d["deadline"]:
            self.fault("card", "%s ran out of GPU memory" % name)  # the speed test has its answer
        else:
            path = self.file(name, "checkpoint.json")
            at = progress.read_json(path)["iteration"] if os.path.exists(path) else 0
            record_death(self.ctx.run_dir(name), {"exit_code": code, "checkpoint": at})
            n = in_a_row(progress.read_jsonl(self.file(name, "deaths.jsonl")))
            self.alarm("death", "%s %s (exit code %s), %d in a row at iteration %d; %s" % (name, "ran out of GPU memory" if code == settings.GPU_MEMORY_EXIT else "died", code, n, at, "it starts again" if n < settings.DEATHS else "it stops"), name)
            if n >= settings.DEATHS:
                self.halt(name, "died again and again", "%d deaths in a row without a new checkpoint, the last with exit code %s" % (n, code))

    def halt(self, name, why, text):
        """This run doesn't go on by itself; the others do."""
        progress.write_json(self.file(name, "halted.json"), {"t": time.time(), "why": why, "text": text})
        self.alarm("halted", "%s has stopped: %s" % (name, text), name)

    def status(self):
        rows = []
        for name in self.ctx.runs:
            rows_ = tail.last_rows(self.file(name, "curve.jsonl"), 1)
            last = rows_[0] if rows_ else {}
            rows.append({
                "run": name, "iteration": last.get("iteration", 0), "frames": last.get("frames"), "until": self.goal(name), "t": last.get("t"), "sps": last.get("sps_recent"), "entropy": last.get("entropy"), "lr": last.get("lr"), "bonus": last.get("ent_coef"),
                "time": times_of(self.file(name, "times.jsonl")), "running": name in self.trainers.running, "done": self.finished(name), "dropped": self.dropped(name), "halted": self.halted(name),
            })
        progress.publish_json(self.ctx.path("status.json"), {
            "t": time.time(), "stage": self.stage, "paused": control.paused(self.ctx.state), "card_free": control.is_free(self.ctx.state), "unheard_min": round(self.unheard.silent / 60, 1) if self.unheard.told else None, "worked_min": round(self.clock.worked / 60, 1), "gpu_gb": self.gpu_now, "gpu_peak_gb": self.gpu_peak, "runs": rows,
        }, self.log)
        self.last_status = time.time()


def times_of(path, last=50):
    """`times.status` of the last iterations, without reading the whole log."""
    s = times.summary([r for r in tail.last_rows(path, last) if r.get("kind") == "iteration"])
    if s is None:
        return {}
    r = lambda x: None if x is None else round(x, 4)  # noqa: E731
    return {"iteration_s": r(s["wall_s"]), "limit": s["limit"], "limit_ahead_by": r(s["by"]), "shares": {k: r(v) for k, v in s["shares"].items()}, "gpu_idle": s["gpu_shares"] and r(s["gpu_shares"]["idle"]), "workers_busy": s["workers"] and r(s["workers"]["busy_share"])}
