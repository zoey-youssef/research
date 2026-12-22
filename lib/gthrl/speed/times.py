#!/usr/bin/env python3
"""Reads a run's ``times.jsonl`` (README.md, "Where the time goes"): a table over the run and what limits it.
Standard library only, so it runs beside a training, or on another machine, without its venv.

    python3 lib/gthrl/speed/times.py <run folder or times.jsonl> ... [--last 200] [--rows 10] [--json]

`status` gives an experiment's scheduler the same summary for its status.json."""

from __future__ import annotations

import argparse
import json
import os
import sys

SIDES = {
    "games": ("games",),
    "acting": ("act", "act_wait", "send", "store", "record"),
    "update": ("turn", "returns", "update", "update_wait", "details"),
}
"""Which side of an iteration each span of the main thread belongs to; the others are "rest"."""
SAID = {
    "games": "waiting for the games", "acting": "choosing actions and storing steps", "update": "the update, with the wait for its turn",
    "rest": "everything else (logging, checkpoints, the experiment's own work)",
}


def read(path):
    """(the last header or None, the iterations' lines in order) of a file, or of a run folder's ``times.jsonl``. A
    resumed run starts again from its checkpoint: what was logged past it is dropped. Cut lines are skipped."""
    if os.path.isdir(path):
        path = os.path.join(path, "times.jsonl")
    header, rows = None, {}
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if row.get("kind") == "header":
                header = row
                rows = {i: r for i, r in rows.items() if i <= row["start_iteration"]}
            elif row.get("kind") == "iteration":
                rows[row["iteration"]] = row
    return header, [rows[i] for i in sorted(rows)]


CYCLE = 33
"""Iterations after which, at 256 launches an iteration, each has been timed once (`gthrl.timing.SAMPLES`)."""


def summary(rows):
    """Means per iteration and shares over whole iterations; None without any. ``limit``: the side of the main thread's time
    that is largest, ``ahead_of`` the next one by ``by`` of the iteration."""
    rows = [r for r in rows if not r.get("cut")]
    if not rows:
        return None
    n, wall = len(rows), sum(r["wall_s"] for r in rows)

    def means(dicts):
        return {k: sum(d.get(k, 0.0) for d in dicts) / len(dicts) for k in sorted({k for d in dicts for k in d}) if isinstance(next(d[k] for d in dicts if k in d), (int, float))}

    cpu = means([r["cpu"] for r in rows])
    side_of = {span: side for side, spans in SIDES.items() for span in spans}
    sides = dict.fromkeys((*SIDES, "rest"), 0.0)
    for k, v in cpu.items():
        sides[side_of.get(k, "rest")] += v * n / wall
    first, second = sorted(sides, key=sides.get, reverse=True)[:2]
    out = {"iterations": [rows[0]["iteration"], rows[-1]["iteration"]], "wall_s": wall / n, "cpu_s": cpu, "shares": sides, "limit": first, "ahead_of": second, "by": sides[first] - sides[second], "gpu_s": None, "gpu_shares": None, "gpu_estimated": [], "workers": None}
    on_gpu = [r["gpu"] for r in rows if r.get("gpu")]
    if on_gpu:
        gpu = out["gpu_s"] = means(on_gpu)
        epochs = [r["epochs"] for r in on_gpu if r.get("epochs")]
        gpu["epochs"] = [sum(e[i] for e in epochs if len(e) > i) / sum(len(e) > i for e in epochs) for i in range(max(map(len, epochs), default=0))]
        out["gpu_shares"] = {k: v / gpu["span"] for k, v in gpu.items() if k not in ("span", "epochs")}
        out["gpu_estimated"] = sorted({k for r in rows for k in r.get("gpu_timed", ())})
    workers = [r["workers"] for r in rows if r.get("workers")]
    if workers:
        w = out["workers"] = means(workers)
        w.pop("slowest_env", None)
        w["busy_share"] = w["busy_s"] / (w["busy_s"] + w["idle_s"])
    return out


def status(path, last=50):
    """A few fields for a status.json, of the ``last`` iterations: {} while there are none."""
    try:
        s = summary(read(path)[1][-last:])
    except FileNotFoundError:
        return {}
    if s is None:
        return {}
    r = lambda x: round(x, 4)  # noqa: E731
    return {
        "iteration_s": r(s["wall_s"]), "limit": s["limit"], "limit_ahead_by": r(s["by"]), "time_shares": {k: r(v) for k, v in s["shares"].items()},
        "turn_wait_share": r(s["cpu_s"].get("turn", 0.0) / s["wall_s"]), "gpu_idle_share": s["gpu_shares"] and r(s["gpu_shares"]["idle"]), "workers_busy_share": s["workers"] and r(s["workers"]["busy_share"]),
    }


def table(rows, parts):
    """The shares over the run, in up to ``parts`` stretches of iterations. The GPU's idle share is left out where it would be
    an estimate from too few of them."""
    size = -(-len(rows) // parts)
    got = [s for s in (summary(rows[i : i + size]) for i in range(0, len(rows), size)) if s]
    lines = ["| Iterations | s each | games | acting | turn | update | rest | GPU idle | workers busy |", "|---|---|---|---|---|---|---|---|---|"]
    share = lambda x: "-" if x is None else "%.0f%%" % (100 * x)  # noqa: E731
    for s in got:
        few = s["gpu_estimated"] and s["iterations"][1] - s["iterations"][0] + 1 < CYCLE
        turn = s["cpu_s"].get("turn", 0.0) / s["wall_s"]
        lines.append("| %d-%d | %.3f | %s |" % (*s["iterations"], s["wall_s"], " | ".join(map(share, (s["shares"]["games"], s["shares"]["acting"], turn, s["shares"]["update"] - turn, s["shares"]["rest"], None if few or not s["gpu_shares"] else s["gpu_shares"]["idle"], s["workers"] and s["workers"]["busy_share"])))))
    return lines


def report(path, last, parts):
    header, rows = read(path)
    rows = rows[-last:] if last else rows
    s = summary(rows)
    if s is None:
        return ["%s: no whole iteration yet" % path]
    lines = ["%s, iterations %d to %d. Most of an iteration goes to %s: %.0f%%. Next: %s, %.0f%%." % (path, *s["iterations"], SAID[s["limit"]], 100 * s["shares"][s["limit"]], SAID[s["ahead_of"]], 100 * s["shares"][s["ahead_of"]]), ""]
    if header:
        gpu = header.get("gpu") or {}
        lines += ["%s, %s, torch %s; seed %s, %d games, %s kernels." % (header.get("machine"), gpu.get("name") or header.get("device"), header.get("torch"), header.get("seed"), header["settings"]["num_envs"], header["settings"]["encoder_kernels"]), ""]
    lines += table(rows, parts) + ["", "| Main thread | ms | share |", "|---|---|---|"]
    lines += ["| %s | %.2f | %.1f%% |" % (k, 1e3 * v, 100 * v / s["wall_s"]) for k, v in sorted(s["cpu_s"].items(), key=lambda kv: -kv[1])]
    if s["gpu_s"]:
        lines += ["", "| GPU | ms | share |", "|---|---|---|"]
        lines += ["| %s | %.2f | %.1f%% |" % (k, 1e3 * s["gpu_s"][k], 100 * v) for k, v in sorted(s["gpu_shares"].items(), key=lambda kv: -kv[1])]
        if s["gpu_estimated"]:
            n = s["iterations"][1] - s["iterations"][0] + 1
            lines += ["", "Estimated from a sample of the launches: %s, and so idle.%s" % (", ".join(s["gpu_estimated"]), " Few iterations: at least %d make a good mean." % CYCLE if n < CYCLE else "")]
        lines += ["", "The update's epochs on the GPU: %s ms." % ", ".join("%.1f" % (1e3 * x) for x in s["gpu_s"]["epochs"])]
    else:
        lines += ["", "No GPU times: they are measured on CUDA only."]
    if s["workers"]:
        w = s["workers"]
        lines += ["", "The %d environments: %.0f%% busy in the rollout; %.2f s an iteration idle in all, %.2f s of it waiting for their group's slowest; CPU time %.0f%% of the busy time." % (w["count"], 100 * w["busy_share"], w["idle_s"], w["for_slowest_s"], 100 * w["cpu_s"] / w["busy_s"])]
    return lines


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("paths", nargs="+", metavar="run")
    p.add_argument("--last", type=int, default=0, help="only the last N iterations (0: all)")
    p.add_argument("--rows", type=int, default=10, help="stretches in the table over the run")
    p.add_argument("--json", action="store_true", help="the summaries as JSON, by path")
    a = p.parse_args(argv)
    if a.last < 0 or a.rows < 1:
        p.error("--last is at least 0 and --rows at least 1")
    if a.json:
        print(json.dumps({path: summary(read(path)[1][-a.last :]) for path in a.paths}))
    else:
        print("\n\n".join("\n".join(report(path, a.last, a.rows)) for path in a.paths))
    return 0


if __name__ == "__main__":
    sys.exit(main())
