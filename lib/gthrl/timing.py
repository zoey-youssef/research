"""Where each iteration's time goes, always on (README.md, "Where the time goes").

- **CPU**: `Times.span` charges the main thread's time to one name at a time (a span inside another takes its time out of
  the outer one's), so an iteration's spans add up to its wall time by construction.
- **GPU**, on CUDA only: `Times.gpu` puts an event before and after a phase's kernels. The time between two events
  is the GPU's own. The events are read from the second iteration after theirs on, and only once `query` says
  they are done, so nothing waits for them.

One JSON line per iteration goes to a file (`Lines`), after a header that says what the numbers belong to."""

from __future__ import annotations

import collections
import contextlib
import functools
import json
import math
import os
import platform
import subprocess
import time
import warnings

import torch

from . import smi

SCHEMA = 1
"""Goes up when a field's meaning changes; new fields don't change it."""
OTHER = "other"


def clean(x):
    """``x`` ready for JSON: floats to 6 significant digits, NaN and infinities as null."""
    if isinstance(x, dict):
        return {str(k): clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [clean(v) for v in x]
    if isinstance(x, float):
        return float("%.6g" % x) if math.isfinite(x) else None
    return x


class Lines:
    """Appends JSON lines to a file, each written out at once. When one can't be written, on a full disk say, it warns
    once and writes no more: the training goes on. A line that a kill cut short stays, on a line of its
    own; readers skip it (`gthrl.speed.times.read`)."""

    def __init__(self, path):
        self.f = open(path, "ab")  # noqa: SIM115  open while the training runs
        if self.f.tell():
            with open(path, "rb") as f:
                f.seek(-1, os.SEEK_END)
                if f.read(1) != b"\n":
                    self.f.write(b"\n")

    def write(self, row):
        if self.f is None:
            return
        try:
            self.f.write(json.dumps(clean(row), separators=(",", ":")).encode() + b"\n")
            self.f.flush()
        except OSError as e:
            warnings.warn("%s: %s; nothing more is logged there" % (self.f.name, e), stacklevel=2)
            self.close()

    def close(self):
        f, self.f = self.f, None
        if f is not None:
            with contextlib.suppress(OSError):  # it tries once more to write what is left
                f.close()


def _says(*command, cwd=None):
    try:
        out = subprocess.run(command, cwd=cwd, capture_output=True, text=True, timeout=20, check=True).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
    return out


def _commit(folder):
    """{"commit", "changed"} of the checkout around ``folder``; None outside one."""
    commit = _says("git", "rev-parse", "HEAD", cwd=folder)
    return commit and {"commit": commit, "changed": bool(_says("git", "status", "--porcelain", "--untracked-files=no", cwd=folder))}


@functools.lru_cache(maxsize=None)
def machine(device):
    """What the speed depends on outside the run: the code's commits, the machine, the card and its software."""
    import gtharness

    out = {
        "code": _commit(os.path.dirname(os.path.abspath(__file__))),
        "harness": _commit(os.path.dirname(os.path.abspath(gtharness.__file__))),
        "machine": platform.node(), "system": platform.platform(), "cpus": os.cpu_count(),
        "device": device, "torch": torch.__version__, "gpu": None,
    }
    if device == "cuda":
        p = torch.cuda.get_device_properties(torch.cuda.current_device())
        out["gpu"] = {"name": p.name, "memory_bytes": p.total_memory, "cuda": torch.version.cuda, "driver": None}
        with contextlib.suppress(OSError, subprocess.SubprocessError, IndexError):
            out["gpu"]["driver"] = smi.ask("GPU-%s" % p.uuid, "driver_version")[0]
    return out


SAMPLES = 8
"""Of a GPU phase that an iteration enters more often, about so many are timed. On Windows an event costs a launch that is
small beside one process's work and large where two share the card (README.md, "What it costs")."""


class _Span:
    def __init__(self, times, name):
        self.times, self.name = times, name

    def __enter__(self):
        self.times.enter(self.name)

    def __exit__(self, *exc):
        self.times.leave()


class _Phase:
    def __init__(self, times, name):
        self.times, self.name = times, name
        self.calls, self.timed = 1, False

    def __enter__(self):
        times, it = self.times, self.times.now
        self.timed = False
        if it is None or not times.events:
            return
        i = it.calls[self.name]
        it.calls[self.name] = i + 1
        if self.calls > times.samples and not it.keep:
            every = self.calls // times.samples | 1  # odd, so that it doesn't keep to one of two groups
            if i % every != times.begun % every:
                return
        self.timed = True
        it.phases.append([self.name, times._event(), None, []])

    def __exit__(self, failure, *_):
        if self.timed and failure is None:  # else the GPU may be what broke
            self.times.now.phases[-1][2] = self.times._event()


class _Iteration:
    def __init__(self, about, began, event, keep):
        self.about, self.began, self.ended = about, began, None
        self.cpu = collections.defaultdict(float)
        self.calls = collections.defaultdict(int)
        """How often each GPU phase was entered."""
        self.phases = []
        """[name, first event, last event, events in between] in the order they were started."""
        self.first, self.last = event, None
        self.keep = keep
        """Whether a trace wants the pieces and the workers' rows."""
        self.pieces, self.workers = [], None


class Times:
    """``device``: a torch.device. ``on``: False measures nothing, to find out what measuring costs. ``new_event``:
    what makes an event, or None where the device has none; the tests put their own there."""

    def __init__(self, device, *, on=True, new_event=None, clock=time.perf_counter):
        self.on, self.clock = on, clock
        if new_event is None and torch.device(device).type == "cuda":
            new_event = functools.partial(torch.cuda.Event, enable_timing=True)
        self.new_event, self.events = new_event, on and new_event is not None
        self.free = []
        self.now, self.stack, self.at = None, [], 0.0
        self.waiting = collections.deque()
        """Iterations that are over and whose events aren't read yet."""
        self.write, self.last = None, None
        self.trace_path, self.trace_left, self.traced = None, 0, []
        self.spans, self.gpus = {}, {}
        self.samples = SAMPLES
        self.begun = 0
        """Iterations begun, which shifts what is sampled."""

    # What the trainer's code says.

    def span(self, name):
        """``with times.span("games"):`` the main thread's time in the block goes to ``name``, less that of spans
        inside it. Does nothing outside an iteration."""
        s = self.spans.get(name)
        if s is None:
            s = self.spans[name] = _Span(self, name)
        return s

    def gpu(self, name, calls=1):
        """``with times.gpu("act"):`` the kernels started in the block are one phase. Phases don't nest. It runs from the
        block's start, or from when the GPU gets there if it is behind, to its last kernel's end. While the GPU is
        idle what the CPU does before and between the launches counts too, so open the block right before the launch;
        for a block of many kernels it is an upper bound of their time. Not inside a recording: a CUDA graph is one launch.

        ``calls``: how often an iteration enters the phase. Over `SAMPLES`, only about that many are timed, others in
        each iteration, and the phase's time is their mean times the number of calls. A `trace` times all."""
        p = self.gpus.get(name)
        if p is None:
            p = self.gpus[name] = _Phase(self, name)
        p.calls = calls
        return p

    def lap(self):
        """Splits the running GPU phase here (the update's epochs)."""
        if self.now is not None and self.events:
            self.now.phases[-1][3].append(self._event())

    def enter(self, name):
        if self.now is not None:
            self._charge()
            self.stack.append(name)

    def leave(self):
        if self.now is not None:
            self._charge()
            self.stack.pop()

    def note(self, **about):
        """More for the running iteration's line."""
        if self.now is not None:
            self.now.about.update(about)

    def set_workers(self, rows, began, ended):
        """``rows``: per group, `WorkClock.read`'s of the rollout between ``began`` and ``ended``."""
        from .workclock import summary

        if self.now is not None:
            self.now.about["workers"] = summary(rows, began, ended)
            if self.now.keep:
                self.now.workers = rows

    def trace(self, path, iterations):
        """Writes the next ``iterations`` iterations to ``path`` in Chrome's trace format (chrome://tracing, or
        ui.perfetto.dev): the main thread, the GPU and each environment's process on one time line."""
        if not self.on:
            raise ValueError("nothing is measured, so there is nothing to trace")
        if iterations < 1:
            raise ValueError("a trace needs at least one iteration, not %r" % (iterations,))
        self.trace_path, self.trace_left, self.traced = path, iterations, []

    # The iterations.

    def begin(self, **about):
        """The last iteration ends here and the next begins, ``about`` it in its line."""
        if not self.on:
            return
        now, event = self.clock(), self._event() if self.events else None
        self._end(now, event)
        self.now = _Iteration(about, now, event, self.trace_left > 0)
        self.begun += 1
        self.trace_left = max(0, self.trace_left - 1)
        self.stack, self.at = [OTHER], now
        with self.span("timing"):
            while len(self.waiting) > 1 and self._ready(self.waiting[0]):
                self._done(self.waiting.popleft())

    def finish(self, *, cut):
        """The training stops here. ``cut``: in the middle of an iteration, by an exception; its line says so. Nothing is
        measured any more, so the last events may be waited for, unless the GPU may be what broke."""
        if not self.on or self.now is None:
            return
        if cut:
            self.now.about["cut"] = True
        usable = True
        try:
            event = self._event() if self.events else None
            if event is not None and not cut:
                event.synchronize()
        except RuntimeError:  # the GPU can't be used after an assertion on it
            if not cut:
                raise
            event, usable = None, False
        self._end(self.clock(), event)
        self.now = None
        while self.waiting:
            it = self.waiting.popleft()
            try:
                read = usable and self._ready(it)
            except RuntimeError:
                read = usable = False
            self._done(it, read=read)
        if event is not None:
            self.free.append(event)
        if self.trace_path is not None and self.traced:
            self._write_trace()
        self.trace_left = 0

    def _charge(self):
        now, it = self.clock(), self.now
        it.cpu[self.stack[-1]] += now - self.at
        if it.keep and now > self.at:
            it.pieces.append((self.stack[-1], self.at, now))
        self.at = now

    def _end(self, now, event):
        it = self.now
        if it is None:
            return
        it.cpu[self.stack[-1]] += now - self.at
        if it.keep:
            it.pieces.append((self.stack[-1], self.at, now))
        it.ended, it.last = now, event
        it.about["t"] = int(time.time())
        self.waiting.append(it)

    def _event(self):
        e = self.free.pop() if self.free else self.new_event()
        e.record()
        return e

    def _ready(self, it):
        """Whether the GPU has passed the iteration's last event, and so all of them: they are on one stream."""
        return not self.events or it.last is not None and it.last.query()

    def _done(self, it, read=True):
        """The iteration's line."""
        gpu, intervals = None, []
        if self.events and read and all(p[2] is not None for p in it.phases):
            gpu, intervals = self._read(it)
        row = {"kind": "iteration", **it.about, "wall_s": it.ended - it.began, "cpu": dict(it.cpu), "gpu": gpu}
        if gpu is not None:
            timed = collections.Counter(p[0] for p in it.phases)
            sampled = {k: [n, it.calls[k]] for k, n in timed.items() if n < it.calls[k]}
            if sampled:
                row["gpu_timed"] = sampled
        if self.events and read:
            self.free += [e for p in it.phases for e in (p[1], p[2], *p[3]) if e is not None]
            self.free.append(it.first)
        self.last = row
        if self.write is not None:
            self.write(row)
        if it.keep:
            self.traced.append((it, intervals))
            if self.trace_left == 0 and not any(w.keep for w in self.waiting) and not (self.now is not None and self.now.keep):
                self._write_trace()

    def _read(self, it):
        """({phase: seconds, "idle", "span", "epochs"}, [(name, start, end)] in seconds from the iteration's first event)."""
        timed, intervals, epochs = collections.defaultdict(list), [], []
        for name, a, b, laps in it.phases:
            s = a.elapsed_time(b) / 1e3
            timed[name].append(s)
            for x, y in zip([a, *laps], laps):
                epochs.append(x.elapsed_time(y) / 1e3)
            if it.keep:
                start = it.first.elapsed_time(a) / 1e3
                intervals.append((name, start, start + s))
        out = {k: sum(v) / len(v) * it.calls[k] for k, v in timed.items()}
        span = it.first.elapsed_time(it.last) / 1e3
        return {**out, "idle": span - sum(out.values()), "span": span, "epochs": epochs}, intervals

    def _write_trace(self):
        path, t0, events = self.trace_path, self.traced[0][0].began, []

        def add(thread, name, start, end):
            events.append({"name": name, "ph": "X", "pid": 1, "tid": thread, "ts": (start - t0) * 1e6, "dur": (end - start) * 1e6})

        names = {0: "main thread", 1: "GPU"}
        for it, intervals in self.traced:
            add(0, "iteration %s" % it.about.get("iteration"), it.began, it.ended)
            for name, a, b in it.pieces:
                add(0, name, a, b)
            # The GPU has nothing left to do when an iteration begins (the update's numbers were read), so its
            # first event passes when it is recorded.
            for name, a, b in intervals:
                add(1, name, it.began + a, it.began + b)
            i = 2
            for rows in it.workers or ():
                for env in rows:
                    names[i] = "environment %d" % (i - 2)
                    for start, end, reset, _ in env.tolist():
                        add(i, "step", start, end - reset)
                        if reset:
                            add(i, "reset", end - reset, end)
                    i += 1
        events += [{"name": "thread_name", "ph": "M", "pid": 1, "tid": k, "args": {"name": v}} for k, v in names.items()]
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"traceEvents": events, "displayTimeUnit": "ms"}, f)
        except OSError as e:
            warnings.warn("no trace: %s" % e, stacklevel=2)
        self.trace_path, self.traced = None, []
