"""What a torch.profiler trace and a CUDA allocator history say, as plain numbers. No torch, so the
tests feed it small hand-made traces. Times in a trace are microseconds; results are seconds.

A trace's main thread is cut into the spans `probe` marks (``speed/...``), each second counted once,
for the innermost span. Within a span the main thread's time is one of:

- ``copying``: blocked in a CUDA call while one of this process's copies runs on the GPU;
- ``waiting``: blocked in a CUDA call while none does, so waiting for kernels to finish;
- ``launching``: in any other CUDA call;
- ``own``: everything else, Python and torch's own work, and waiting for the environments where the
  span says so.

On CUDA autograd runs the backward pass on a thread of its own while the main thread waits for it, so
inside ``update: backward`` that thread's CUDA calls count as the main thread's.

The interval arithmetic and DEVICE_CATS are also in `gthrun.profiler`, which imports torch; this module is
read by `profile_run`, which must not.
"""

from __future__ import annotations

import bisect
from collections import defaultdict

PREFIX = "speed/"
DEVICE_CATS = ("kernel", "gpu_memcpy", "gpu_memset")
RUNTIME_CATS = ("cuda_runtime", "cuda_driver")
BACKWARD = "update: backward"
BLOCKING = ("Synchronize", "Memcpy", "cuStreamWait", "cudaEventQuery")
"""Parts of the names of the CUDA calls that can wait for the GPU."""


# Intervals: sorted, disjoint lists of (start, end).


def union(intervals):
    out = []
    for s, e in sorted(intervals):
        if e <= s:
            continue
        if out and s <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], e))
        else:
            out.append((s, e))
    return out


def intersect(a, b):
    """The overlap of two disjoint sorted interval lists."""
    out, i, j = [], 0, 0
    while i < len(a) and j < len(b):
        s, e = max(a[i][0], b[j][0]), min(a[i][1], b[j][1])
        if s < e:
            out.append((s, e))
        if a[i][1] < b[j][1]:
            i += 1
        else:
            j += 1
    return out


def length(intervals):
    return sum(e - s for s, e in intervals)


def exclusive(spans):
    """[(start, end, name)] of properly nested spans -> disjoint, sorted pieces of the same form,
    each carrying the innermost span's name."""
    out, stack, at = [], [], None

    def piece(until):
        if stack and until > at:
            out.append((at, until, stack[-1][1]))

    for s, e, name in sorted(spans, key=lambda x: (x[0], -x[1])):
        while stack and stack[-1][0] <= s:
            end = stack[-1][0]
            piece(end)
            stack.pop()
            at = end
        piece(s)
        stack.append((min(e, stack[-1][0]) if stack else e, name))
        at = s
    while stack:
        end = stack[-1][0]
        piece(end)
        stack.pop()
        at = end
    return out


# Traces.


class Trace:
    """One process's Chrome trace (`torch.profiler`'s export, loaded), with absolute times."""

    def __init__(self, trace):
        base = float(trace.get("baseTimeNanoseconds", 0)) / 1e3
        spans, self.device, self.copies, calls = [], [], [], []
        for e in trace.get("traceEvents", []):
            if e.get("ph") != "X":
                continue
            s = float(e["ts"]) + base
            end, cat, name = s + float(e.get("dur", 0)), e.get("cat"), str(e.get("name", ""))
            args = e.get("args") or {}
            if cat == "user_annotation" and name.startswith(PREFIX):
                spans.append((s, end, name[len(PREFIX):], e.get("tid")))
            elif cat in DEVICE_CATS:
                self.device.append((s, end))
                if cat == "gpu_memcpy":
                    self.copies.append((s, end, name, int(args.get("bytes", 0)), args.get("correlation")))
            elif cat in RUNTIME_CATS:
                calls.append((s, end, name, e.get("tid"), args.get("correlation")))
        if not spans:
            raise ValueError("the trace has no %s spans" % PREFIX)
        main = next(t for s, e, name, t in spans if name == "iteration")
        self.spans = [(s, e, n) for s, e, n, t in spans if t == main]
        backward = self.named(BACKWARD)
        starts = [s for s, _ in backward]

        def inside(s):
            i = bisect.bisect_right(starts, s) - 1
            return i >= 0 and s < backward[i][1]

        self.calls = [(s, e, n) for s, e, n, t, _ in calls if t == main or inside(s)]
        self.call_of = {c: (s, e) for s, e, _, _, c in calls if c is not None}
        self.device = union(self.device)
        its = [(s, e) for s, e, n in self.spans if n == "iteration"]
        self.window = (min(s for s, _ in its), max(e for _, e in its))

    def named(self, name):
        return union((s, e) for s, e, n in self.spans if n == name)


def trace_report(t, window=None):
    """`Trace` -> {"window_s", "iterations", "gpu_busy_share", "spans": {name: ...}, "parts": {"rollout",
    "update": ...}, "copies": [...]} over ``window`` (default: the trace's whole iterations). The GPU's
    busy time is this process's kernels, copies and memsets."""
    window = window or t.window
    clip = [window]
    pieces = [(max(s, window[0]), min(e, window[1]), n) for s, e, n in exclusive(t.spans) if e > window[0] and s < window[1]]
    blocking = union((s, e) for s, e, n in t.calls if any(b in n for b in BLOCKING))
    calls = union((s, e) for s, e, _ in t.calls)
    copying = union((s, e) for s, e, *_ in t.copies)
    covered = union((s, e) for s, e, _ in pieces)
    edges = [window[0], *(x for piece in covered for x in piece), window[1]]
    pieces = sorted(pieces + [(s, e, "between iterations") for s, e in zip(edges[::2], edges[1::2]) if e > s])
    by_name = defaultdict(list)
    for s, e, n in pieces:
        by_name[n].append((s, e))
    counts = defaultdict(int)
    for s, _, n in t.spans:
        counts[n] += window[0] <= s < window[1]
    spans = {}
    for n, where in by_name.items():
        blocked = intersect(blocking, where)
        copy = length(intersect(blocked, copying))
        called = length(intersect(calls, where))
        total = length(where)
        spans[n] = {
            "count": counts[n], "main_s": total / 1e6, "copying_s": copy / 1e6, "waiting_s": (length(blocked) - copy) / 1e6,
            "launching_s": (called - length(blocked)) / 1e6, "own_s": (total - called) / 1e6,
        }
    busy = intersect(t.device, clip)
    parts = {}
    for n in ("rollout", "update"):
        where = intersect(t.named(n), clip)
        if where:
            parts[n] = {"s": length(where) / 1e6, "gpu_busy_share": length(intersect(busy, where)) / length(where) if busy else None}
    starts = [s for s, _, _ in pieces]
    groups = defaultdict(lambda: [0, 0, 0.0, 0.0])
    for s, e, name, size, corr in t.copies:
        at, call_end = t.call_of.get(corr, (s, s))
        if not window[0] <= at < window[1]:
            continue
        i = bisect.bisect_right(starts, at) - 1
        g = groups[(pieces[i][2] if i >= 0 and at < pieces[i][1] else "elsewhere", name, size)]
        g[0] += 1
        g[1] += size
        g[2] += e - s
        g[3] += call_end - at
    copies = [{"span": k[0], "kind": k[1], "bytes_each": k[2], "count": g[0], "bytes": g[1], "copy_s": g[2] / 1e6, "call_s": g[3] / 1e6} for k, g in groups.items()]
    return {
        "window_s": (window[1] - window[0]) / 1e6, "iterations": counts["iteration"],
        "gpu_busy_share": length(busy) / (window[1] - window[0]) if t.device else None,
        "spans": dict(sorted(spans.items(), key=lambda kv: -kv[1]["main_s"])), "parts": parts,
        "copies": sorted(copies, key=lambda c: -c["copy_s"]),
    }


def together(traces):
    """How several processes' traces share the GPU, over the time all of them cover: each one's busy
    share, and ``any_share``, the share of the time some process has work on the GPU. A kernel's
    interval can include time the GPU spent on another process, so the shares may add up to more
    than 1 without the GPU doing more. None when no time is covered by all."""
    window = (max(t.window[0] for t in traces), min(t.window[1] for t in traces))
    if window[1] <= window[0]:
        return None
    span = window[1] - window[0]
    busy = [intersect(t.device, [window]) for t in traces]
    return {"window_s": span / 1e6, "each_share": [length(b) / span for b in busy], "any_share": length(union(x for b in busy for x in b)) / span}


# GPU memory.

BACKWARD_MARK = "_mark_backward"
"""The function in `probe` whose allocation says that the backward pass starts."""


def replay(initial, events):
    """The allocator's history -> (bytes live at the peak, [(address, size, event or None)] live then,
    the peak's event index). ``initial``: {address: size} live before the first event."""
    live = {a: (size, None) for a, size in initial.items()}
    now = best = sum(initial.values())
    peak = -1
    for i, e in enumerate(events):
        if e["action"] == "alloc":
            live[e["addr"]] = (e["size"], i)
            now += e["size"]
            if now > best:
                best, peak = now, i
        elif e["action"] == "free_completed" and e["addr"] in live:
            now -= live.pop(e["addr"])[0]
    live = {a: (size, None) for a, size in initial.items()}
    for i, e in enumerate(events[: peak + 1]):
        if e["action"] == "alloc":
            live[e["addr"]] = (e["size"], i)
        elif e["action"] == "free_completed":
            live.pop(e["addr"], None)
    return best, [(a, size, i) for a, (size, i) in live.items()], peak


def place(frames):
    """Where in gthrl (or else in torch) an allocation was made, innermost first: "conv.py < encoders.py:86"."""
    files = [(f.get("filename", "").replace("\\", "/").rsplit("/", 1)[-1], f.get("line"), "gthrl/" in f.get("filename", "").replace("\\", "/")) for f in frames or ()]
    ours = next((i for i, f in enumerate(files) if f[2]), None)
    if ours is None:
        return files[0][0] if files else "no Python frame"
    inner = next((f[0] for f in files[:ours] if f[0] not in ("module.py", "_tensor.py", "graph.py")), None)
    return "%s%s:%s" % (inner + " < " if inner else "", files[ours][0], files[ours][1])


def memory_report(initial, events, owners, end_owners, saved):
    """Who owns what is live at the allocated peak of one minibatch: {"peak_bytes", "owners": {label:
    bytes}, "detail": [...]}.

    Args:
        initial: {address: size} live when the history starts.
        events: the allocator's history (``torch.cuda.memory._snapshot()["device_traces"][0]``).
        owners: {address: label} of the tensors that live all along (parameters, the rollout).
        end_owners: the same at the history's end, for those made anew in it (gradients).
        saved: {address: (shape, dtype)} of what autograd saved in the forward pass.
    """
    best, live, peak = replay(initial, events)
    back = next((i for i, e in enumerate(events) if any(f.get("name") == BACKWARD_MARK for f in e.get("frames") or ())), len(events))
    last = {}  # the allocation each address ends with
    for i, e in enumerate(events):
        if e["action"] == "alloc":
            last[e["addr"]] = i
    totals, detail = defaultdict(int), defaultdict(lambda: [0, 0])
    for addr, size, i in live:
        if i is None:
            label, what = owners.get(addr, "held from before, no owner found"), ""
        elif end_owners.get(addr) and last[addr] == i:
            label, what = end_owners[addr], ""
        elif i < back and addr in saved:
            shape, dtype = saved[addr]
            label, what = "saved for backward", "%s %s at %s" % (dtype, list(shape), place(events[i].get("frames")))
        elif i < back:
            label, what = "forward, not saved", place(events[i].get("frames"))
        else:
            label, what = "backward temporaries", place(events[i].get("frames"))
        totals[label] += size
        d = detail[(label, what)]
        d[0] += size
        d[1] += 1
    return {
        "peak_bytes": best, "peak_in": "backward" if peak >= back else "forward" if peak >= 0 else "before the minibatch",
        "owners": dict(sorted(totals.items(), key=lambda kv: -kv[1])),
        "detail": [{"owner": k[0], "what": k[1], "bytes": v[0], "tensors": v[1]} for k, v in sorted(detail.items(), key=lambda kv: -kv[1][0])],
    }
