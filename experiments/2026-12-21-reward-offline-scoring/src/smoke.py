"""The smoke: every stage on the made-up game of `scoring.toy`, and every way a run can stop. No
emulator, ROM or stored game, so CI runs it."""

from __future__ import annotations

import os
import shutil

import numpy as np

from scoring import analysis, experiment, report, rules, sets, stages


def _raises(kind, words, fn):
    try:
        fn()
    except kind as e:
        if words not in str(e):
            raise AssertionError("expected %r, got: %s" % (words, e))
        return
    raise AssertionError("expected %s: %s" % (kind.__name__, words))


def _experiment(work, src, lib, *, audio=True, beat=lambda: None, **limits):
    os.makedirs(work, exist_ok=True)
    limits = {"free": lambda _: 100.0, "memory": stages.memory_gb, "spent": lambda: 0.0, "limit_s": 3600, **limits}
    st = stages.Stages(work, stages.Watchdog(work, **limits), beat=beat, workers=2)
    chosen = sets.toy(os.path.join(work, "recordings"))
    side = ([src, lib], {"audio": audio})
    return experiment.Experiment(st, chosen, play=side, read=side, clips=500, play_threads=0, fit_threads=1)


def _times(stage_dir):
    return {n: os.stat(os.path.join(stage_dir, n)).st_mtime_ns for n in os.listdir(stage_dir) if n.endswith(".json")} if os.path.isdir(stage_dir) else {}


def run(entry_run, src, lib):
    """Returns (the finished run, the CSV of other games' totals)."""
    stages.POLL_S = 0.2
    _limits(entry_run.work, src, lib)

    # Killed in every stage in turn, and resumed: what was done isn't done again.
    e = _experiment(entry_run.work, src, lib, beat=entry_run.invocations.beat)
    victims = {"record": "random-random-105", "replay": "human-304", "fit": "sound-1", "score": "human-305", "change": "s1.control.502"}
    before = {}
    for stage, victim in victims.items():
        _raises(stages.StageFailed, "stage %s ended" % stage, lambda: e.run(die_on={stage: victim}))
        for s, files in before.items():
            now = _times(e.stages.done_dir(s))
            assert all(now[n] == t for n, t in files.items()), "%s was run again after a kill in %s" % (s, stage)
        before = {s: _times(e.stages.done_dir(s)) for s in ("exact", *victims)}
        assert victim + ".json" not in before[stage]
    e.run()
    assert e.sound and e.starts > 0
    tried = e.read_back(e.sets.recordings)
    assert len(tried) == e.starts and all(set(t) == set(experiment.arms(e.game)) and t["control"]["kept"] for t in tried.values())
    print("smoke: killed in %d stages and resumed" % len(victims), flush=True)

    _no_sound(e)
    _desync(e, src, lib)
    return e, os.path.join(os.path.dirname(lib), sets.TOTALS)


def _limits(work, src, lib):
    """Too little disk at the start and on the way, too much memory, and too much time."""
    folder = os.path.join(work, "limits")
    shutil.rmtree(folder, ignore_errors=True)
    e = _experiment(folder, src, lib, free=lambda _: 3.9)
    _raises(stages.Stopped, "needs 4.0 to start", e.stages.watchdog.before_start)
    for words, limits in (("stops at 3.0", {"free": lambda _: 2.9}), ("of memory in use", {"memory": lambda: 16.5}), ("twice its share", {"spent": lambda: 4000.0})):
        _raises(stages.Stopped, words, _experiment(folder, src, lib, **limits).run)
    shutil.rmtree(folder)
    print("smoke: disk, memory and time limits stop the run", flush=True)


def _no_sound(e):
    """A harness that can't capture sound: the whole analysis, with the sound "not scored"."""
    folder = os.path.join(e.stages.work, "silent")
    shutil.rmtree(folder, ignore_errors=True)
    q = _experiment(folder, e.read[0][0], e.read[0][1], audio=False).run()
    assert not q.sound
    a = report.everything(q)
    assert a["rank"]["out+sound"]["outcome"] == rules.NOT_SCORED and report.rule_b(a)["snd"] == (None, rules.NOT_SCORED)
    assert a["rank"]["out+rnd"]["outcome"] != rules.NOT_SCORED
    report.sections(a, q)
    report.extra(a, q)
    # A value the game puts back in too many of one arm's games: only that resource is lost.
    # (The toy's idle ship is hit within a step in some games of stage 2, so an arm may fail there anyway.)
    assert report.rule_c(a, q.game)["bombs"] != rules.NOT_SCORED
    for c in q.changed:
        if (c["stage"], c["arm"]) == ("s1", "bombs-high"):
            c["kept"] = False
    b = {**a, "resources": analysis.resources(q)}
    assert set(b["resources"]["failed_arms"]) - set(a["resources"]["failed_arms"]) == {"s1 bombs-high"}
    assert report.rule_c(b, q.game) == {**report.rule_c(a, q.game), "bombs": rules.NOT_SCORED}
    names = set(report.metrics(a, q.game, lambda *v: v, 1)) - set(report.metrics(b, q.game, lambda *v: v, 1))
    assert names == {"bombs_effect_s1"}, names
    assert "s1 bombs-high" in str(report.sections(b, q)) and report.extra(b, q)["outcomes"]["resource"]["bombs"] == rules.NOT_SCORED
    # And a game whose boss health isn't known.
    import dataclasses

    r = analysis.Ranking(q.ranked, dataclasses.replace(q.game, health=None))
    assert r.measure("out+boss") is None and r.measure("out-0.1") is not None
    shutil.rmtree(folder)
    print("smoke: without sound capture, a boss address or a savestate arm, those parts are not scored", flush=True)


def _desync(e, src, lib):
    """A recording that doesn't play as it was made stops the replay stage."""
    folder = os.path.join(e.stages.work, "desync")
    shutil.rmtree(folder, ignore_errors=True)
    bad = _experiment(folder, src, lib)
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
