"""The smoke: the scoring on the made-up game of `scoring.toy`, and every way a run can stop. No
emulator, ROM or stored game, so CI runs it. What that hides is in `STUBS`."""

from __future__ import annotations

import dataclasses
import os
import shutil

import numpy as np

from scoring import sets, stages
from scoring import steps as S

from hold import measures, replays, report, rule

STUBS = [
    "`scoring.toy` stands in for the emulator, the ROM, the stored agents and the people: that the real recordings replay without a desync, that the stored games repeat exactly, and the real RAM offsets show only in trial.py and the full run.",
    "The harness and the old training code are not built: `Stages.harness` and `Stages.old_code` run only in trial.py and the full run.",
    "The toy's recordings have no pinned list: `pins.pinned` runs on made-up ids in `check_pins`, on the real files only in trial.py and the full run.",
    "The toy's boss never leaves, no bomb holds its stage, and killing it pays no 10,000 points. One pass plants the kill's points in the tables after the replay. Stops without a boss, long ones, and the limit of two minutes come only in the checks' hand-made tables.",
    "The toy has no continues within a recording, and its boss always raises the boss byte. A credit that begins in the middle of a stop comes only in `check_stops`, a stage without the byte (Gunbird's sixth) only in trial.py and the full run.",
    "Free disk, memory and time are made-up numbers where a limit is tripped.",
]


def _raises(kind, words, fn):
    try:
        fn()
    except kind as e:
        if words not in str(e):
            raise AssertionError("expected %r, got: %s" % (words, e))
        return
    raise AssertionError("expected %s: %s" % (kind.__name__, words))


def _replays(work, src, lib, *, beat=lambda: None, **limits):
    os.makedirs(work, exist_ok=True)
    limits = {"free": lambda _: 100.0, "memory": stages.memory_gb, "spent": lambda: 0.0, "limit_s": 3600, **limits}
    st = stages.Stages(work, stages.Watchdog(work, **limits), beat=beat, workers=2)
    side = ([src, lib], {"audio": False})
    return replays.Replays(st, sets.toy(os.path.join(work, "recordings")), play=side, read=side, play_threads=0)


def _times(folder):
    return {n: os.stat(os.path.join(folder, n)).st_mtime_ns for n in os.listdir(folder) if n.endswith(".json")} if os.path.isdir(folder) else {}


def run(entry_run, src, lib):
    """(the finished run, its analysis)."""
    stages.POLL_S = 0.2
    if os.name == "nt":
        print("smoke: the scoring's limits are skipped on Windows: they kill a process group, and the scoring runs on the Mac only", flush=True)
    else:
        _limits(entry_run.work, src, lib)

    # Killed in every stage in turn, and resumed: what was done isn't done again.
    e = _replays(entry_run.work, src, lib, beat=entry_run.invocations.beat)
    victims = {"exact": e.sets.exact[0]["id"], "record": "random-random-105", "replay": "human-304"}
    before = {}
    for stage, victim in victims.items():
        _raises(stages.StageFailed, "stage %s ended" % stage, lambda: e.run(die_on={stage: victim}))
        for s, files in before.items():
            now = _times(e.stages.done_dir(s))
            assert files and all(now[n] == t for n, t in files.items()), "%s was run again after a kill in %s" % (s, stage)
        before = {s: _times(e.stages.done_dir(s)) for s in victims if s != stage and _times(e.stages.done_dir(s))}
        assert victim + ".json" not in _times(e.stages.done_dir(stage))
    e.run()
    print("smoke: killed in %d stages and resumed" % len(victims), flush=True)
    a = measures.everything(e)
    assert a["wins"] and a["losses"] and a["stops"] and not a["wins_marked"] and a["outcome"] in (rule.ASK, rule.REJECTED), (a["outcome"], a["why"])
    _marked(e, a)
    _desync(e, src, lib)
    print("smoke: stubs\n" + "\n".join("  - " + s for s in STUBS), flush=True)
    return e, a


def _marked(e, before):
    """The same games with the kill's points planted on the step before each first boss's scene."""
    planted = 0
    games = []
    for c in e.credits:
        t, at = c["table"], None
        for f in measures.stops.fights(t, c["credit"]):
            if f.won and f.stage == measures.FIRST_STAGE:
                at = f.begin + 1 + int(np.flatnonzero(t["playing"][f.begin + 1 : f.end + 1] == 0)[0])
        if at is not None:
            rows = t.rows.copy()
            rows[at:, t.columns.index("score")] += measures.stops.KILL_POINTS
            t = S.Table(t.columns, rows, t.frames, t.buttons, t.start)
            planted += 1
        games.append({**c, "table": t})
    q = dataclasses.make_dataclass("Planted", ["game", "ranked", "credits", "stages"])(e.game, e.ranked, games, e.stages)
    b = measures.everything(q)
    assert planted == b["wins"] == b["wins_marked"] and not b["losses_marked"] and not any(w.startswith("A5") for w in b["why"]), b["why"]
    assert any(w.startswith("A5") for w in before["why"]) or before["outcome"] == rule.REJECTED
    report.sections(b, q), report.extra(b, q), report.opening(b)
    print("smoke: %d kills planted and found" % planted, flush=True)


def _limits(work, src, lib):
    """Too little disk at the start and on the way, too much memory, and too much time."""
    folder = os.path.join(work, "limits")
    shutil.rmtree(folder, ignore_errors=True)
    e = _replays(folder, src, lib, free=lambda _: 3.9)
    _raises(stages.Stopped, "needs 4.0 to start", e.stages.watchdog.before_start)
    for words, limits in (("stops at 4.0", {"free": lambda _: 3.9}), ("of memory in use", {"memory": lambda: 16.5}), ("twice its share", {"spent": lambda: 4000.0})):
        # Each from nothing, and looked at faster than a process starts, so the limit always trips first.
        shutil.rmtree(folder)
        poll, stages.POLL_S = stages.POLL_S, 0.01
        try:
            _raises(stages.Stopped, words, _replays(folder, src, lib, **limits).run)
        finally:
            stages.POLL_S = poll
    shutil.rmtree(folder)
    print("smoke: disk, memory and time limits stop the run", flush=True)


def _desync(e, src, lib):
    """A recording that doesn't play as it was made stops the replay stage."""
    folder = os.path.join(e.stages.work, "desync")
    shutil.rmtree(folder, ignore_errors=True)
    bad = _replays(folder, src, lib)
    path = os.path.join(bad.sets.recordings[0]["path"], "toy.npz")
    with np.load(path, allow_pickle=False) as z:
        parts = {k: z[k] for k in z.files}
    parts["masks"] = np.where(np.arange(len(parts["masks"])) > 40, 0, parts["masks"])
    with open(path, "wb") as f:
        np.savez(f, **parts)
    _raises(stages.StageFailed, "stage replay ended with exit code 1", bad.run)
    assert not os.path.exists(os.path.join(bad.stages.done_dir("replay"), bad.sets.recordings[0]["id"] + ".json"))
    shutil.rmtree(folder)
    print("smoke: a desync stops the run", flush=True)
