"""The run from 40M to 80M frames: nothing that shapes the training differs from 2026-12-26-gunhed-color, the three readings, and the copy of the agents."""

import dataclasses
import json
import os
import tempfile
import time
import types

KIND = "reference, hand-worked, planted fault"
WHAT = "every setting equals 2026-12-26-gunhed-color's but the saves, the end and the test games' marks, and a changed one is noticed; the readings on both sides of each mark; the stretches of a made-up log; the copy of the agents, which refuses other frames, a fault, a second copy"

M = 1_000_000
MAY = {"early": ((10 * M, 20 * M, 40 * M), (10 * M, 20 * M, 40 * M, 50 * M, 60 * M, 70 * M)), "ends_at": (40 * M, 80 * M), "tests": ((10 * M, 20 * M, 40 * M), (60 * M, 80 * M))}
"""{a field of `Scale`: (2026-12-26-gunhed-color's, this experiment's)}: the only ones that differ."""
WAS = {
    "scale": dict(runs=(("four", 1), ("four", 2)), at_once=2, num_envs=16, env_groups=2, steps_over=1, minibatches_over=1, check=80 * M, probe_n=32, checkpoint_every=100, feed_every=50, norms_every=16, part=512, trainer_threads=0, status_every_s=60.0, stop=20 * M),
    "arm": dict(name="four", every=4, gamma=0.999, lam=0.95, steps=128, minibatches=4),
    "protocol": dict(frameskip=2, maxpool=False, sticky_prob=0.25, noop_max=30, obs_size=(160, 112), grayscale=False, interpolation="area", max_episode_frames=288_000, later_episodes="reload", credits=1),
    "rest": dict(PIECE=2, PICTURES=4, UNIT=4, REWARD="out+scored", RULES="BEFORE", REWARD_SCALE=10.0, RATE=2.5e-4, RATE_THEN=1e-4, ENTROPY=0.01, GAME="gunhed"),
}
"""Written off that experiment's settings.py at research a70fc787, which trained the agents."""


def changed(now):
    return sorted("%s.%s" % (g, k) for g in WAS for k in {*WAS[g], *now[g]} if WAS[g].get(k) != now[g].get(k))


def settings_now():
    from boss import settings

    scale = dataclasses.asdict(settings.SCALES["full-4"])
    moved = {k: scale.pop(k) for k in MAY}
    assert moved == {k: v[1] for k, v in MAY.items()}, moved
    return {"scale": scale, "arm": dataclasses.asdict(settings.FOUR), "protocol": dict(settings.PROTOCOL), "rest": {k: getattr(settings, k) for k in WAS["rest"]}}


def readings():
    from boss import longer as r

    cases = [
        ((0.95, 0.95), (1, 1), r.LEARNING), ((0.951, 0.95), (1, 1), r.SPLIT), ((0.951, 0.951), (1.149, 1.149), r.FLAT), ((0.95, 0.95), (0.851, 1), r.LEARNING), ((0.95, 0.95), (0.85, 1), r.SPLIT),
        ((1, 1), (1.15, 1.15), r.LEARNING), ((1.049, 1), (1.15, 1.15), r.LEARNING), ((1.05, 1), (1.15, 1.15), r.SPLIT), ((0.9, 1), (1, 1.2), r.SPLIT), ((1, 1), (1, 1.15), r.SPLIT), ((1.2, 1.2), (0.5, 0.5), r.FLAT),
    ]
    for ships, returns, want in cases:
        assert r.read(ships, returns) == want == r.read(ships[::-1], returns[::-1]), (ships, returns, want)
    step = 400_000
    # 2 ships a minute and 10 a game up to 40M frames, 1.5 and 20 after it.
    row = lambda k: {"frames": k * step, "counted": {"frames_before": 30 * 59.82, "frames_at": 30 * 59.82, "ships_before": 1 if k > 100 else 2, "ships_after": 0.5 if k > 100 else 0}, "games": {"games": 2, "return": 40 if k > 100 else 20}}  # noqa: E731
    feed = [row(k) for k in range(1, 201)]
    got = r.compare([feed, feed])
    assert got["reading"] == r.LEARNING and all(abs(a - b) < 1e-9 for a, b in zip(got["ships"] + got["return"], (0.75, 0.75, 2, 2))) and got["early"][0]["games"] == 40, got
    for bad in (feed[:-3], feed[120:], []):
        try:
            r.compare([feed, bad])
        except ValueError:
            continue
        raise AssertionError("a log that lacks a part was read")
    return len(cases)


def copies():
    from boss import move, progress

    refused, runs = 0, ("a", "b")
    with tempfile.TemporaryDirectory() as folder:
        old, new = os.path.join(folder, "old"), os.path.join(folder, "new")
        for n in runs:
            progress.write_json(os.path.join(old, "runs", n, "checkpoint.json"), {"frames": 40, "iteration": 5, "of": n})
        for f in (move.PROBE, "checks.json", "course.json", "PAUSE"):
            with open(os.path.join(old, f), "w", encoding="utf-8") as g:
                json.dump(f, g)
        before = {f: progress.sha256(os.path.join(old, f)) for f in move.files(old)}

        def refuses(*a):
            try:
                move.move(*a)
            except ValueError:
                return 1
            raise AssertionError("copied: %s" % (a,))

        refused += refuses(old, new, runs, 41) + refuses(old, new, ("a", "c"), 40)
        progress.write_json(os.path.join(old, "runs", "b", "halted.json"), {})
        refused += refuses(old, new, runs, 40)
        os.remove(os.path.join(old, "runs", "b", "halted.json"))
        assert not os.path.exists(new) and move.move(old, new, runs, 40) == 3
        assert move.files(new) == sorted([move.PROBE, *(os.path.join("runs", n, f) for n in runs for f in ("checkpoint.json", move.LEFT))]), move.files(new)
        refused += refuses(old, new, runs, 40)
        assert before == {f: progress.sha256(os.path.join(old, f)) for f in move.files(old)}, "the old folder has changed"
    return refused


def full_card():
    """A game fills the card before the watcher has seen it: the fault's pause becomes one for the PC's use and ends as that. Without the watcher's word, or after too long, or beside a pause that is on, it
    stays what it was. Also the button pressed at that moment, and a run that is killed as it leaves."""
    from boss import control, progress, scheduler, settings
    from gthrun import pcuse

    def made(folder, says):
        s = scheduler.Scheduler.__new__(scheduler.Scheduler)
        path = os.path.join(folder, "watcher.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write("state=%s\nreason=made up\nepoch=%d\ninterval=15\n" % (says, time.time()))
        s.ctx = types.SimpleNamespace(state=folder, d={"deadline": None, "device": "cuda"}, path=lambda *p: os.path.join(folder, *p), scale=types.SimpleNamespace(status_every_s=1e9))
        s.said, s.leaving = [], set()
        s.log, s.alarm = s.said.append, lambda kind, text, run=None: s.said.append(text)
        s.pc = pcuse.Watch(path, log=s.said.append, alarm=s.said.append, idle_s=0, every_s=0)
        s.clock, s.guard = types.SimpleNamespace(tick=lambda _: None), types.SimpleNamespace(tripped=None)
        s.trainers, s.used_fn = types.SimpleNamespace(running={"a": 1}), lambda: 9.5
        s.last_status, s.last_gpu, s.gpu_peak, s.gpu_over = time.time(), 0.0, None, settings.GPU_LOOKS - 1
        return s

    why = lambda s: (control.paused(s.ctx.state) or {}).get("why")  # noqa: E731
    with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b, tempfile.TemporaryDirectory() as c:
        s = made(a, "busy")  # the watcher first: the fault of the same beat doesn't take over
        s.tick()
        assert why(s) == pcuse.REASON and s.gpu_over == 0, why(s)
        s = made(b, "idle")  # the card first
        s.tick()
        assert why(s) == settings.CARD, why(s)
        s.tick()
        assert why(s) == settings.CARD, "a fault ended by itself"
        began, busy = control.paused(b)["t"], made(b, "busy")
        busy.tick()
        assert why(busy) == pcuse.REASON and control.paused(b)["t"] == began, control.paused(b)
        idle = made(b, "idle")
        idle.used_fn = lambda: 1.0  # the game has gone
        idle.tick()
        assert why(s) is None and [r["what"] for r in progress.read_jsonl(os.path.join(b, control.LOG))] == ["pause", "becomes", "go on"], "it didn't end by itself"
        progress.write_json(os.path.join(c, control.PAUSE), {"why": settings.CARD, "text": "", "t": time.time() - settings.CARD_WAIT_S - 1})
        s = made(c, "busy")
        s.tick()
        assert why(s) == settings.CARD, "a fault from long before became one for the PC's use"
        control.pause(c)  # keeps the fault's reason
        assert not control.becomes(c, control.USER, pcuse.REASON, "") and not control.go_on(c, only=pcuse.REASON) and why(s) == settings.CARD
        s.trainers = types.SimpleNamespace(stop=lambda _: [("a", None)])
        s.leave_card()
        assert "goes on from its last checkpoint" in s.said[-1] and not os.path.exists(os.path.join(c, "runs")), s.said


def put_off():
    """The gate before the card: a live check that somebody put off lets the runs begin and says so; one without who, when, words or what was seen doesn't, nor one that isn't there, nor a made-up check that
    was put off or is of other code."""
    import contextlib
    import io

    from boss import pausing, progress, stage

    off = {"by": "somebody", "when": "a day", "words": "later", "seen": "half of it"}
    good, late = {"passed": True, "device": "cuda", "inputs": "this"}, {"passed": False, "watcher": "live", "put_off": off}
    with tempfile.TemporaryDirectory() as folder:
        def gate(made_up, live):
            for watcher, x in (("made-up", made_up), ("live", live)):
                path = os.path.join(folder, pausing.OUT % watcher)
                if os.path.exists(path):
                    os.remove(path)
                if x is not None:
                    progress.write_json(path, x)
            said = io.StringIO()
            with contextlib.redirect_stdout(said):
                try:
                    return stage.pauses(folder, "this"), said.getvalue()
                except SystemExit as e:
                    assert "nothing may go to the card yet" in str(e), e
                    return None, said.getvalue()

        got, said = gate(good, late)
        assert got == {"passed": False, "put_off": off} and "HASN'T PASSED" in said and all(v in said for v in off.values()), (got, said)
        assert gate(good, {**good, "inputs": "other"}) == ({"passed": True}, "")
        bad = [None, {}, {"passed": False}, {**late, "put_off": None}, {**late, "put_off": {}}, {**late, "put_off": "Zoey"}, {**late, "watcher": "made-up"}, {k: v for k, v in late.items() if k != "passed"}]
        bad += [{**late, "put_off": {**off, k: v}} for k in off for v in ("", " ", None)]
        assert [gate(good, x) for x in bad] == [(None, "")] * len(bad)
        for x in (None, late, {**late, "watcher": "made-up"}, {**late, "device": "cuda", "inputs": "this"}, {**good, "inputs": "other"}, {**good, "device": "cpu"}):
            assert gate(x, late) == (None, "") and gate(x, good) == (None, ""), x


def run(smoke):
    now = settings_now()
    assert changed(now) == [], "these settings aren't 2026-12-26-gunhed-color's: %s" % changed(now)
    for group, key in (("rest", "RATE"), ("scale", "check"), ("protocol", "sticky_prob"), ("arm", "gamma")):
        assert changed({**now, group: {**now[group], key: 0.5}}) == ["%s.%s" % (group, key)], "a changed %s isn't noticed" % key
    full_card()
    put_off()
    return "0 changed settings, %d readings, %d refused copies" % (readings(), copies())
