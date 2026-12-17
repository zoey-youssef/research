"""How many runs a machine takes, and each one's share of the GPU's memory, from measured needs
(`profile_run`'s needs.json). Torch-free.

Why a cap: PyTorch keeps far more GPU memory than is live (5.3 GB for 3.2 in a Gunbird run). Two runs
left to it pass the end of an RTX 3080's 10 GB, and on Windows that isn't an error: both crawl, or
stall. Under a cap each reuses its memory instead and is as fast as before. A cap just above what is live
ends a run as soon as it needs a little more, so what the machine has to spare is shared out as well.

    python lib/gthrl/speed/share.py --needs <needs.json> --margin 0.12 --gpu-free-gb 8.2 --ram-free-gb 26 \\
        --runs stack-kick*2

prints {"fits", "caps_bytes", "gpu_bytes", "ram_bytes", "why_not", "most": {cell: {"runs", "limit"}}}.

The CPU is the third limit, a soft one: more runs than it can feed still run, only slower (`cpu_feeds`).
`count_runs` starts from the three and measures."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

GB = 1e9
KEPT_FREE = 0.2e9
"""GPU memory left out of what the caps share out, if the runs fit with it: others use a little more or less from
one hour to the next. TheaterPC's desktop at rest moved between 0.78 and 0.98 GB in a morning."""


class DoesntFit(RuntimeError):
    """``limit``: "GPU memory" or "RAM", whichever ran out."""

    def __init__(self, limit, need, free):
        super().__init__("%s: the runs need %.2f GB and %.2f are free" % (limit, need / GB, free / GB))
        self.limit = limit


def parse_case(text):
    """"stack-kick*2+lstm-kick" -> ["stack-kick", "stack-kick", "lstm-kick"]."""
    cells = []
    for part in text.split("+"):
        m = re.fullmatch(r"([a-z-]+)(?:\*([1-9][0-9]*))?", part)
        if not m:
            raise ValueError("a case is cells joined by +, each with an optional *n, not %r" % text)
        cells += [m[1]] * int(m[2] or 1)
    return cells


def shares(needs, runs, *, gpu_free, ram_free, margin):
    """(each run's cap on its PyTorch's GPU memory or None, the GPU memory and the RAM they take in all), in
    bytes, for ``runs``, a list of cells, or `DoesntFit`. ``gpu_free``, ``ram_free``: what they may take.
    ``margin``: the part of a run's live peak its cap adds to it at the least, for what the allocator
    can't reuse; with less free the runs don't fit. What is left over, but for `KEPT_FREE`, is split evenly, up
    to what each takes without a cap. A run alone gets no cap, unless what it takes without one is more than is free."""
    caps, wanted, gpu, ram = [], [], 0.0, needs["shared"]["ram_bytes"]
    in_ram = needs["machine"]["gpu_memory_counts_as_ram"]
    for cell in runs:
        n = needs["cells"].get(cell)
        if n is None or n.get("gpu_live_bytes") is None:
            raise ValueError("the GPU memory of %s was never measured alone: profile it first" % cell)
        cap = n["gpu_live_bytes"] * (1 + margin)
        caps.append(cap)
        wanted.append(max(cap, n["gpu_reserved_bytes"]))
        gpu += cap + n["gpu_outside_bytes"]
        ram += n["ram_outside_gpu_bytes"] + (cap if in_ram else 0)
    for limit, need, free in (("GPU memory", gpu, gpu_free), ("RAM", ram, ram_free)):
        if need > free:
            raise DoesntFit(limit, need, free)
    spare = max(0.0, gpu_free - gpu - KEPT_FREE)
    spare = min(spare, ram_free - ram) if in_ram else spare
    for left, i in zip(range(len(runs), 0, -1), sorted(range(len(runs)), key=lambda i: wanted[i] - caps[i])):
        more = min(spare / left, wanted[i] - caps[i])
        caps[i] += more
        spare -= more
        gpu += more
        ram += more if in_ram else 0
    if len(runs) == 1 and caps[0] > wanted[0] - 1:  # a byte, for the rounding
        caps = [None]
    return caps, gpu, ram


def usable_cpus(root="/sys/fs/cgroup"):
    """The CPU threads this process may keep busy, which can be fewer than the machine has: those it is tied
    to, and in a Linux container its quota (a float; cgroup v2, then v1)."""
    if sys.platform == "win32":
        import psutil

        return float(len(psutil.Process().cpu_affinity()))
    if not sys.platform.startswith("linux"):
        return float(os.cpu_count())
    return min(float(len(os.sched_getaffinity(0))), cpu_quota(root))


def cpu_quota(root):
    """The CPU time a container may use per second, inf without a limit. A limit on a group above the
    container's own isn't seen."""
    for files in (("cpu.max",), ("cpu/cpu.cfs_quota_us", "cpu/cpu.cfs_period_us")):
        try:
            words = []
            for name in files:
                with open(os.path.join(root, name), encoding="ascii") as f:
                    words += f.read().split()
        except OSError:
            continue
        return float("inf") if words[0] in ("max", "-1") else int(words[0]) / int(words[1])
    return float("inf")


def mix(cells, n):
    """``n`` runs of ``cells`` in turn."""
    return [cells[i % len(cells)] for i in range(n)]


def cpu_feeds(needs, cells, cpus):
    """How many runs, of ``cells`` in turn, ``cpus`` threads keep at the speed each has alone."""
    n, busy = 0, needs["shared"]["busy_cores"]
    while True:
        busy += needs["cells"][cells[n % len(cells)]]["busy_cores"]
        if busy > cpus:
            return n
        n += 1


def most(needs, *cells, **machine):
    """(how many runs of ``cells``, taken in turn, fit side by side, the limit that stops one more)."""
    n = 0
    while True:
        try:
            shares(needs, mix(cells, n + 1), **machine)
        except DoesntFit as e:
            return n, e.limit
        n += 1


def main(argv=None):
    p = argparse.ArgumentParser(description="Which runs fit on a machine together, and each one's GPU memory cap (the module's docstring).")
    p.add_argument("--needs", required=True)
    p.add_argument("--runs", required=True, type=parse_case)
    p.add_argument("--gpu-free-gb", required=True, type=float)
    p.add_argument("--ram-free-gb", required=True, type=float)
    p.add_argument("--margin", required=True, type=float)
    a = p.parse_args(argv)
    with open(a.needs, encoding="utf-8") as f:
        needs = json.load(f)
    machine = {"gpu_free": a.gpu_free_gb * GB, "ram_free": a.ram_free_gb * GB, "margin": a.margin}
    out = {"fits": True, "caps_bytes": None, "gpu_bytes": None, "ram_bytes": None, "why_not": None}
    try:
        out["caps_bytes"], out["gpu_bytes"], out["ram_bytes"] = shares(needs, a.runs, **machine)
    except DoesntFit as e:
        out["fits"], out["why_not"] = False, str(e)
    out["most"] = {cell: dict(zip(("runs", "limit"), most(needs, cell, **machine))) for cell in dict.fromkeys(a.runs)}
    print(json.dumps(out))


if __name__ == "__main__":
    main()
