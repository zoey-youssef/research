"""Whether the two stored fresh agents may stand beside the new ones (plan.md, "When the stored fresh agents count"). They are 2026-12-28-batsugun-alone's, seeds 1 and 2, and what that training wrote about
itself is in reference.json beside this file. The control trains the same two seeds from nothing with this experiment's code for 100 iterations; then

1. its first two log rows must be the stored ones in every field but the clock's (`CLOCK`), and its first network and random numbers the stored ones (`rows`, `started`);
2. what it stood on must be what the stored training recorded: the system, PyTorch build, card, CUDA version, driver, harness commit, the learner's settings with the kernels, the game's file and its core
   (`surroundings`); what one side didn't record isn't comparable and counts as a difference;
3. the stored training's own course up to this experiment's end must show no change of its settings and only exact resumes (`course`).

The settings, field by field, are `checks.check_longer`'s. Standard library only."""

from __future__ import annotations

import json
import os

from . import progress, settings

CLOCK = ("t", "wall_s", "sps", "gpu_peak_bytes", "rollout_s", "update_s", "turn_wait_s")
"""The fields of a log row that say when and how fast, and how much of the card was in use: every other field is compared."""
HEADER = ("system", "device", "torch", "gpu", "harness", "settings", "seed")
"""Of the header that a learner writes into times.jsonl at each start (`gthrl.timing.machine` and the learner's settings, which name the kernels)."""
AT = (50, 100)
"""The iterations of the rows: frames 409,600 and 819,200."""


def stored():
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "reference.json"), encoding="utf-8") as f:
        return json.load(f)


def differ(was, now, at=""):
    """[where two values differ], leaf by leaf. A key that one side lacks is a difference."""
    if isinstance(was, dict) and isinstance(now, dict):
        return [x for k in sorted({*was, *now}) for x in (differ(was[k], now[k], "%s.%s" % (at, k) if at else k) if k in was and k in now else ["%s.%s: on one side only" % (at, k) if at else "%s: on one side only" % k])]
    return [] if was == now else [at]


def rows(was, feed):
    """([the fields of the control's rows that differ from the stored ones], how many fields were compared). ``feed``: the rows of the control's feed.jsonl."""
    out, n = [], 0
    for want in was:
        got = [r for r in feed if r.get("iteration") == want["iteration"]]
        if len(got) != 1:
            out.append("iteration %d: %d rows" % (want["iteration"], len(got)))
            continue
        a, b = ({k: v for k, v in r.items() if k not in CLOCK} for r in (want, got[0]))
        n += len({*a, *b})
        out += ["iteration %d: %s" % (want["iteration"], x) for x in differ(a, b)]
    return out, n


def header(times):
    """The header of a run's first start, of the rows of its times.jsonl, or None."""
    return next(({k: r[k] for k in HEADER if k in r} for r in times if r.get("kind") == "header" and r.get("start_iteration") == 0), None)


def surroundings(was, now, game_files):
    """[what the control stood on that isn't what the stored training recorded]. ``was``, ``now``: {"header": `header`'s, "machine": `boss.stage.machine`'s}. ``game_files``: the names in "machine" that the game
    runs on."""
    out = ["header: not recorded"] if not was["header"] or not now["header"] else differ(was["header"], now["header"])
    for k in ("harness", *game_files):
        if was["machine"].get(k) is None or now["machine"].get(k) is None:
            out.append("%s: not recorded" % k)
        elif was["machine"][k] != now["machine"][k]:
            out.append(k)
    return out


def course(resumes, until=settings.FULL.ends_at):
    """[what in the stored training's own course, up to this experiment's end, isn't a plain run]: a resume that wasn't exact, or a change of its settings."""
    per = settings.PER
    return ["iteration %d: %s" % (r["iteration"], "not exact" if r.get("exact") is not True else "changes %s" % r["changes"]) for r in resumes if r["iteration"] * per <= until and (r.get("exact") is not True or r.get("changes"))]


def verdict(run_dir, machine, game_files, ref=None):
    """What the control found: {"control_differences": the fields of the rows and of the start that differ, "rows", "fields": what was compared, "differ": [...], "surroundings": [...], "course": [...], "counts":
    whether the stored fresh agents count}. ``run_dir``: a function from a run's name to its folder."""
    ref = ref or stored()
    found = {"differ": [], "surroundings": [], "course": [], "rows": 0, "fields": 0}
    for name in sorted(ref["runs"]):
        read = lambda f, name=name: progress.read_jsonl(os.path.join(run_dir(name), f)) if os.path.exists(os.path.join(run_dir(name), f)) else []  # noqa: E731
        bad, n = rows(ref["runs"][name], read("feed.jsonl"))
        path = os.path.join(run_dir(name), "started.json")
        began = progress.read_json(path) if os.path.exists(path) else {}
        bad += ["its start: %s" % k for k in sorted(ref["started"][name]) if began.get(k) != ref["started"][name][k]]
        found["differ"] += ["%s, %s" % (name, x) for x in bad]
        found["rows"], found["fields"] = found["rows"] + len(ref["runs"][name]), found["fields"] + n + len(ref["started"][name])
        found["surroundings"] += ["%s: %s" % (name, x) for x in surroundings({"header": ref["headers"][name], "machine": ref["machine"]}, {"header": header(read("times.jsonl")), "machine": machine}, game_files)]
        found["course"] += ["%s, %s" % (name, x) for x in course(ref["resumes"][name])]
    found["control_differences"] = len(found["differ"])
    found["counts"] = not (found["differ"] or found["surroundings"] or found["course"])
    return found
