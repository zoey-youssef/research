#!/usr/bin/env python3
"""Every link of the chain, each alarm on a case where it must say yes and one where it mustn't: `python3 check_chain.py <watch.py's path>`. The PC is a folder here, and `ssh`, `claude` and the launcher
are stand-ins; the watch job's own file, the processes and the clock's distances are real. About 20 s."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "..", "lib")]
sys.dont_write_bytecode = True

import chain as C  # noqa: E402
import page_data  # noqa: E402

MIN = 60
RUNS = ("four-seed1", "four-seed2")
GAMES = {"b": "gunbird", "a": "gunhed"}
"""{a pair: the game it learns}."""
M = 1_000_000


def put(path, obj, lines=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("".join(json.dumps(x) + "\n" for x in obj) if lines else json.dumps(obj))


def script(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write("#!/bin/sh\n" + text)
    os.chmod(path, 0o755)


class Case:
    """A chain with its PC, set to `at` minutes after its start."""

    def __init__(self, root, watch, pair):
        self.root = tempfile.mkdtemp(dir=root)
        p = lambda *x: os.path.join(self.root, *x)  # noqa: E731
        self.p = p
        script(p("ssh"), 'shift\n[ -e "%s" ] && exit 255\n[ "$1" = certutil ] && { [ -e "%s" ] && exit 1; echo "SHA256 hash of $3:"; shasum -a 256 "$3" | cut -d" " -f1; echo "CertUtil: done"; exit; }\nexec "$@"\n' % (p("down"), p("nohash")))
        script(p("claude"), 'if [ "$1" = agents ]; then cat "%s"; else printf "%%s\\n" "$@" >> "%s"; fi\n' % (p("agents.json"), p("claude.txt")))
        put(p("agents.json"), [])
        put(p("launch.json"), {"jobs": [{"id": "the-job-2", "status": "failed"}, {"id": "the-job", "status": "running"}]})
        put(p("config.json"), {
            "pair": pair,             "dir": p("chain"), "host": "pc", "remote": p("pc"), "ssh": [p("ssh")], "claude": p("claude"), "job": "the-job", "launch": ["cat", p("launch.json")], "watch": watch, "watch_file": p("watches.json"), "along": ["sh", p("along.sh")], "awake": ["sleep", "300"],
            "games": p("games"), "slug": "page", "version": "v0", "scale": "full-4"})

        script(p("along.sh"), "exit 0\n")
        self.c = C.Chain(p("config.json"))
        self.t0 = time.time()
        put(self.c.at("started.json"), {"t": self.t0})
        self.runs(0)

    def runs(self, frames, t=None, stage="training", paused=None, train=RUNS[:2], **one):
        t = self.t0 if t is None else t
        rows = [{"run": r, "frames": frames if r in train else None, "until": None, "t": t if r in train else None, "sps": 850.0, "running": r in train, "done": False, "halted": None} for r in RUNS]
        rows[0].update(one)
        self.status = {"t": t, "pair": self.c.pair, "stage": stage, "paused": paused, "worked_min": 5, "gpu_gb": 6.0, "runs": rows}
        put(self.p("pc", "status.json"), self.status)

    def snapshots(self, run, marks):
        for m in marks:
            put(self.p("pc", "runs", run, "snapshots", m + ".json"), {"file": m + ".pt", "snapshot_id": m})
            with open(self.p("pc", "runs", run, "snapshots", m + ".pt"), "wb") as f:
                f.write(os.urandom(5000))

    def after(self, minutes):
        self.c.now = lambda: self.t0 + minutes * MIN
        return self.c.wrong()

    def copied(self, minutes=0):
        self.c.now = lambda: self.t0 + minutes * MIN
        self.c.copy()

    def published(self, minutes, ok=True, what="v1"):
        self.c.now = lambda: self.t0 + minutes * MIN
        self.c.note(ok, what)


def alarms(new):
    """{alarm: (as it must be quiet, as it must speak)}."""
    out = {}

    def expect(name, case, minutes, there, words=""):
        got = case.after(minutes)
        assert (name in got) == there and (not there or words in got[name]), (name, minutes, there, got)
        out.setdefault(name.split("-four")[0], set()).add(there)

    a = new()
    expect("no-data", a, 44, False)
    expect("no-data", a, 46, True, "nothing was ever copied")
    expect("no-page", a, 149, False)
    expect("no-page", a, 151, True, "no note")
    a.copied()
    a.published(100)
    expect("no-page", a, 240, False)
    a.published(200, False, "a conflict")
    expect("no-page", a, 260, True, "a conflict")

    b = new()
    b.runs(M, b.t0 + 60 * MIN)
    b.copied(60)
    b.after(60)  # ticks come every 3 minutes: the runs are seen training
    expect("no-data", b, 100, False)
    expect("no-data", b, 106, True, "four-seed1 and four-seed2")
    b.status["runs"][0]["t"] = b.t0 + 100 * MIN  # one goes on, the other stands still
    put(b.p("pc", "status.json"), b.status)
    b.copied(106)
    expect("no-data", b, 106, True, "of four-seed2 for")
    b.status["runs"][1]["running"] = False
    b.status["runs"][1]["halted"] = {"t": b.t0 + 100 * MIN, "why": "nan", "text": "not finite"}  # stopped by itself: the PC's own alarm says that, and after an hour ours
    put(b.p("pc", "status.json"), b.status)
    b.copied(106)
    expect("no-data", b, 107, False)
    expect("halted-four-seed2", b, 129, False)
    expect("halted-four-seed2", b, 131, True, "not finite")
    expect("halted-four-seed2", b, 131, True, "delete runs/<run>/halted.json")

    c = new()
    c.runs(M, c.t0, paused={"why": "user", "text": "", "t": c.t0})
    c.copied(5)
    expect("no-data", c, 300, False)
    expect("no-copy", c, 49, False)
    expect("no-copy", c, 51, True, "paused")
    expect("paused", c, 23 * 60, False)
    expect("paused", c, 25 * 60, True, "asked")
    for why in ("card", "disk", "memory", "time"):
        c.runs(M, c.t0, paused={"why": why, "text": "over 9 GB", "t": c.t0})
        c.copied(5)
        expect("paused", c, 59, False)
        expect("paused", c, 61, True, "by a fault (%s): over 9 GB" % why)
        expect("paused", c, 50 * 60, True)
    c.runs(M, c.t0, paused={"why": C.USED, "text": "fullscreen: firefox.exe", "t": c.t0})
    c.copied(5)
    expect("paused", c, 23 * 60, False)
    expect("paused", c, 25 * 60, True, "the PC is in use (fullscreen: firefox.exe). They go on by themselves")
    c.runs(M, c.t0, paused={"why": C.control.BLIND, "text": "the PC's watcher has given no usable report", "t": c.t0})
    c.copied(5)
    expect("paused", c, 59, False)
    expect("paused", c, 61, True, "no usable report. They go on by themselves once it reports again")
    c.runs(15 * M, c.t0, stage="done")
    for r in c.status["runs"]:
        r["done"] = True
    put(c.p("pc", "status.json"), c.status)
    c.copied(60)
    for name in ("no-copy", "no-data", "job", "paused"):
        expect(name, c, 900, False)
    expect("no-copy", c, 900, False)

    d = new()
    d.copied(1)
    expect("job", d, 2, False)
    put(d.p("launch.json"), {"jobs": [{"id": "the-job", "status": "failed"}]})
    d.copied(3)
    expect("job", d, 4, True, "failed")
    put(d.p("launch.json"), {"jobs": []})
    d.copied(5)
    expect("job", d, 6, True, "not listed")

    # The scheduler ends "done", with exit 0, also when it has given runs up: over only if every run is at its end.
    h = new()
    h.runs(20 * M, h.t0, stage="done", train=())
    for r in h.status["runs"]:
        r.update(done=True, frames=20 * M, t=h.t0)
    put(h.p("pc", "status.json"), h.status)
    put(h.p("launch.json"), {"jobs": [{"id": "the-job", "status": "succeeded"}]})
    h.copied(1)
    assert not [k for k in h.after(40) if k == "job" or k.startswith("halted")], h.after(40)
    h.status["runs"][1]["halted"] = {"t": h.t0, "why": "died again and again", "text": "4 deaths in a row"}  # given up, and then told to stop there: nobody waits for it
    for stage, job in (("done", "succeeded"), ("training", "running")):
        h.status["stage"] = stage
        put(h.p("pc", "status.json"), h.status)
        put(h.p("launch.json"), {"jobs": [{"id": "the-job", "status": job}]})
        h.copied(1)
        assert not [k for k in h.after(40) if k == "job" or k.startswith("halted")], (stage, h.after(40))
    h.status["stage"] = "done"
    put(h.p("launch.json"), {"jobs": [{"id": "the-job", "status": "succeeded"}]})
    h.status["runs"][1].update(done=False, frames=12 * M, halted={"t": h.t0, "why": "died again and again", "text": "4 deaths in a row"})
    put(h.p("pc", "status.json"), h.status)
    h.copied(1)
    expect("job", h, 1, True, "ended (succeeded), and the training isn't over: four-seed2 at 12.0M frames (stopped: 4 deaths in a row)")
    expect("job", h, 1, True, "start it again with --resume")
    expect("halted-four-seed2", h, 40, False)  # one message, not two
    h.c.c["leave"] = ["four-seed2"]  # meant to stay stopped, whether the job goes on or has ended
    expect("job", h, 40, False)
    h.status["stage"] = "training"
    put(h.p("pc", "status.json"), h.status)
    put(h.p("launch.json"), {"jobs": [{"id": "the-job", "status": "running"}]})
    h.copied(1)
    expect("halted-four-seed2", h, 40, False)
    h.c.c["leave"] = ["four-seed1"]  # another one
    expect("halted-four-seed2", h, 40, True, "next free place")
    h.status["runs"][1]["halted"] = None  # one that isn't stopped is waited for, whatever "leave" says
    put(h.p("pc", "status.json"), h.status)
    put(h.p("launch.json"), {"jobs": [{"id": "the-job", "status": "failed"}]})
    h.c.c["leave"] = ["four-seed2"]
    h.copied(1)
    expect("job", h, 40, True, "four-seed2")
    old, new_ = "20261226T010000Z-second-game-b-train-1ca2665f", "20261227T010000Z-second-game-b-train-1ca2665f"
    h.c.c["job"] = old  # started again: the newest training job counts, not the config's and not another kind
    h.status["stage"] = "training"
    h.status["runs"][1]["halted"] = None
    put(h.p("pc", "status.json"), h.status)
    put(h.p("launch.json"), {"jobs": [{"id": old, "status": "succeeded"}, {"id": new_, "status": "running"}, {"id": "20261228T010000Z-second-game-b-smoke-1ca2665f", "status": "failed"}, {"id": "20261228T010000Z-second-game-a-train-1ca2665f", "status": "failed"}]})
    h.copied(1)
    expect("job", h, 40, False)
    put(h.p("launch.json"), {"jobs": [{"id": old, "status": "running"}, {"id": new_, "status": "failed"}]})
    h.copied(1)
    expect("job", h, 40, True, "failed")
    h.c.c["job"] = "the-job"
    put(h.p("launch.json"), {"jobs": [{"id": "the-job", "status": "succeeded"}]})
    # Copied while the job ended: the status is from before, and is copied again.
    h.runs(19 * M, h.t0, train=RUNS)
    late = {**h.status, "stage": "done", "runs": [{**r, "done": True, "running": False} for r in h.status["runs"]]}
    put(h.p("late.json"), late)
    script(h.p("launch.sh"), 'cp "%s" "%s"; cat "%s"\n' % (h.p("late.json"), h.p("pc", "status.json"), h.p("launch.json")))
    h.c.c["launch"] = [h.p("launch.sh")]
    h.copied(2)
    expect("job", h, 2, False)

    # A run that gets its turn long after its last line has time to begin; one that never had a line too.
    t = new()
    t.runs(20 * M, t.t0, train=RUNS)
    t.copied(300)
    expect("no-data", t, 300, False)
    expect("no-data", t, 344, False)
    expect("no-data", t, 346, True, "four-seed1 and four-seed2")
    t.runs(20 * M, t.t0, train=())  # none trains, and nothing says why
    t.copied(346)
    expect("no-data", t, 346, True, "any run")

    e = new()
    e.runs(10 * M, e.t0 + 10 * MIN)
    e.snapshots(RUNS[0], ("10M",))
    e.copied(10)
    expect("snapshot-four-seed1-10M", e, 200, False)
    expect("snapshot-four-seed2-10M", e, 200, False)  # first missed now
    expect("snapshot-four-seed2-10M", e, 321, True)
    os.utime(e.c.at("trained", "runs", RUNS[0], "snapshots", "10M.json"), (e.t0, e.t0))
    expect("games-four-seed1-10M", e, 219, False)
    expect("games-four-seed1-10M", e, 221, True)
    put(e.p("games", "gunbird", "measured", "four-seed1-10M.json"), {})
    expect("games-four-seed1-10M", e, 400, False)
    os.remove(e.p("games", "gunbird", "measured", "four-seed1-10M.json"))
    e.runs(20 * M, e.t0 + 10 * MIN, train=RUNS[:1])
    put(e.c.at("trained", "status.json"), e.status)
    assert [e.c.tested(r) for r in RUNS] == [["10M", "20M"], []]
    e.runs(10 * M, e.t0 + 10 * MIN)
    e.copied(10)

    expect("along", e, 11, False)
    script(e.p("along.sh"), "exit 14\n")
    with open(e.c.at("along.log"), "w") as f:
        f.write("gunhed at 10M: the reading waits: 1 and 0 games went otherwise\nplayed\n")
    e.c.now = time.time
    assert e.c.run("along") == 14
    expect("along", e, 12, True, "14")
    expect("along", e, 12, True, "1 and 0 games went otherwise")
    e.c.begun("along", os.getpid())
    expect("along", e, 12, True)  # tried again: not over before it has worked
    script(e.p("along.sh"), "exit 0\n")
    e.c.run("along")
    expect("along", e, 12, False)
    C.write(e.c.at("jobs", "along.json"), {"pid": 1, "born": "never", "started": 0, "ended": None, "code": 0})
    expect("along", e, 12, True)  # cut off

    # Randomness, over the last 2M frames alone, with a line every 0.4M.
    f = new()
    f.runs(10 * M)
    f.copied()

    def settles(run, values, action=0.1, **more):
        put(f.c.at("trained", "runs", run, "feed.jsonl"), [feed(k, frames=k * 400_000, entropy_move_shot=x, entropy_bomb=0.5, commonest_action=action, **more) for k, x in enumerate([2.3] + values)], lines=True)

    low, gone = "random-low-four-seed1-gunbird", "random-gone-four-seed1-gunbird"
    settles(RUNS[1], [1.5] * 20)
    for values, says in (([1.21] * 9, None), ([0.5] * 5 + [1.5] * 5, None), ([1.5] * 5 + [1.19] * 5, low), ([1.5] * 5 + [1.01] * 5, low), ([1.5] * 5 + [0.99] * 5, gone), ([0.5] * 2, None)):
        settles(RUNS[0], values)
        for name in (low, gone):
            expect(name, f, 1, name == says, "four-seed1 in Gunbird")
    settles(RUNS[0], [2.0] * 9, action=0.51)
    expect(gone, f, 1, True, "51%")
    settles(RUNS[0], [2.0] * 9, action=0.49)
    expect(gone, f, 1, False)
    assert not any(k.startswith("random") for k in f.after(1)), "another run or game is said to have settled"
    C.write(f.c.at("raised.json"), {low: 1, gone: 1})  # already on: over only when it is well back
    for values, says in (([1.22] * 9, low), ([1.26] * 9, None), ([1.03] * 9, gone), ([1.06] * 9, low)):
        settles(RUNS[0], values)
        for name in (low, gone):
            expect(name, f, 1, name == says)
    os.remove(f.c.at("raised.json"))
    hides, bird = "hides-four-seed1", f
    f = new("a")
    f.runs(10 * M)
    f.copied()
    for at_mini, earlier, says in ((0.34, 0.0, True), (0.33, 0.9, False), (0.9, 0.9, True)):  # over the last 2M frames alone
        count = lambda x: {"counted": {"frames_before": 600, "frames_at": 400, "frames_after": 0, "frames_mini": round(1000 * x)}}  # noqa: E731
        put(f.c.at("trained", "runs", RUNS[0], "feed.jsonl"), [feed(k, "gunhed", **{**CALM, "frames": k * 400_000, **count(at_mini if k > 4 else earlier)}) for k in range(1, 10)], lines=True)
        expect(hides, f, 1, says, "of Gunhed it spent")
    f = bird
    put(f.c.at("trained", "runs", RUNS[0], "feed.jsonl"), [feed(k, **{**CALM, "frames": k * 400_000, **count(0.9)}) for k in range(1, 10)], lines=True)
    assert hides not in f.after(1), "Gunbird has no mini-boss to hide at"
    settles(RUNS[0], [0.5] * 9)
    for done in ({"stage": "done"}, {"running": False, "halted": {"t": f.t0, "why": "x", "text": "x"}}, {"train": RUNS[1:]}):
        f.runs(10 * M, **done)
        f.copied()
        settles(RUNS[0], [0.5] * 9)
        expect(gone, f, 1, False)

    good, e.c.data = e.c.data, lambda: 1 / 0  # the page's builder fails: the copy counts, and the chat hears of it
    expect("page-data", e, 12, False)
    e.copied(12)
    e.copied(22)
    expect("page-data", e, 32, True, "for 20 min (ZeroDivisionError)")
    expect("no-copy", e, 32, False)
    e.c.data = good
    e.copied(32)
    expect("page-data", e, 33, False)

    expect("swapped", e, 12, False)
    before = open(e.c.at("trained", "status.json")).read()
    for other in ("a", None):  # the other pair's folder, or that of an older experiment
        put(e.p("pc", "status.json"), {**e.status, "pair": other})
        try:
            e.copied(12)
        except RuntimeError as x:
            assert "nothing is copied" in str(x)
        else:
            raise AssertionError("the other pair's files were copied")
        expect("swapped", e, 12, True, "of pair %s, not b" % other)
    assert open(e.c.at("trained", "status.json")).read() == before
    put(e.p("pc", "status.json"), e.status)
    e.copied(12)
    expect("swapped", e, 12, False)
    put(e.c.at("trained", "status.json"), {**e.status, "pair": "a"})
    try:
        e.c.data()
    except ValueError:
        pass
    else:
        raise AssertionError("the page shows the other pair's numbers as this one's")
    put(e.c.at("trained", "status.json"), e.status)
    expect("mac-disk", e, 12, False)
    e.c.free = lambda: 3.9
    expect("mac-disk", e, 12, True, "3.9")
    assert all(seen == {True, False} for seen in out.values()), out
    return sorted(out)


def copying(new):
    a = new()
    a.runs(10 * M)
    put(a.p("pc", "runs", RUNS[0], "feed.jsonl"), [feed(k) for k in range(500)], lines=True)
    with open(a.p("pc", "runs", RUNS[0], "feed.jsonl"), "a", encoding="utf-8") as f:
        f.write('{"iteration": 9')  # cut off
    a.snapshots(RUNS[0], ("10M",))
    a.snapshots(RUNS[1], ("10M",))
    os.remove(a.p("pc", "runs", RUNS[1], "snapshots", "10M.pt"))
    a.c.copy()
    assert set(a.c.here()) == {"four-seed1-10M"} and a.c.sidecar(RUNS[1], "10M") is None, "a note without its snapshot counts as one"
    snap = lambda *p: open(os.path.join(*p, "runs", RUNS[0], "snapshots", "10M.pt"), "rb").read()  # noqa: E731
    assert snap(a.p("pc")) == snap(a.c.at("trained")) and len(C.rows(a.c.at("trained", "runs", RUNS[0], "feed.jsonl"))) == 500
    was = a.c.fetch

    def broken(names, into="trained"):  # a byte changes on the way
        came = was(names, into)
        for n in came:
            if n.endswith(".pt"):
                with open(a.c.at(into, *n.split("/")), "r+b") as f:
                    f.write(b"no")
        return came

    a.snapshots(RUNS[1], ("10M",))
    a.c.fetch = broken
    a.c.copy()
    assert a.c.sidecar(RUNS[1], "10M") is None, "a broken copy counts"
    a.c.fetch = was
    put(a.p("nohash"), 1)
    a.c.copy()
    assert a.c.sidecar(RUNS[1], "10M") is None, "a copy counts though the PC gave no hash"
    os.remove(a.p("nohash"))
    a.c.copy()
    assert a.c.sidecar(RUNS[1], "10M")
    page(new)
    told = [{"t": 0, "what": "pause", "why": "card"}, {"t": 30, "what": "becomes", "why": C.USED}, {"t": 4000, "what": "go on", "why": C.USED}, {"t": 5000, "what": "pause", "why": C.USED}]
    assert page_data.pauses(told) == [[0, 4000], [5000, None]], page_data.pauses(told)
    before = C.read(a.c.at("copied.json"))
    with open(a.p("down"), "w"):
        pass
    try:
        a.c.copy()
    except RuntimeError as e:
        assert "no answer" in str(e)
    else:
        raise AssertionError("a PC that doesn't answer was copied")
    assert C.read(a.c.at("copied.json")) == before
    try:
        a.c.fetch(["x; rm y"])
    except ValueError:
        return
    raise AssertionError("an odd name was sent to a shell")


def page(new):
    """The page's data over the copied logs and summaries of test games, by hand, of both pairs."""
    fps = page_data.FPS["gunhed"]
    summed = {"run": RUNS[0], "snapshot_id": "one", "mark": "10M", "frames": 10 * M, "games": 100, "ships": 400, "ships_per_min": 2.0, "stage1_ships_per_min": 1.5, "by": {"before": {"ships_per_min": 1.2}, "at": {"ships_per_min": None}}, "distance": 1900.4, "distance_again": 700.2, "score": 1, "past_stage1": 3, "reached_boss": 4, "bombs_per_game": 4.0,
        "reached_mini": 60, "past_mini": 5, "share_mini": 0.4, "truncated": 11, "in_place": 50, "weapons": {"0": {"1": 300}, "3": {"5": 100}}, "presses_per_s": {"before": 3.0, "at": 2.0, "after": None},
        "strength": {"lost_at": 1200.6, "level_before": 1.25, "level_entrance": None, "level_stage1": 0.5, "level_at": 0.1, "share_taken": 0.25, "bombs": {"pressed_usable": 0.1, "pressed_waiting": 0.6, "pressed_none": 0.55, "first_kept_s": None}, "ps": {"before": {"appeared": 40}}},
        "lives": {"before": {"2": {"frames": round(300 * fps), "lost": 10}, "0": {"frames": round(100 * fps), "lost": 5}, "3": {"frames": 900, "lost": 4}}}}
    older = {k: v for k, v in summed.items() if k not in ("strength", "lives", "weapons", "distance_again", "reached_mini", "past_mini", "share_mini", "in_place", "reached_boss")}  # as Gunbird's first ones
    a, b = new("a"), new("b")
    for c, game in ((a, "gunhed"), (b, "gunbird")):
        c.runs(10 * M, train=RUNS)
        put(c.p("pc", "status.json"), {**c.status, "unheard_min": 7.5 if c is a else None})
        put(c.p("pc", "runs", RUNS[0], "feed.jsonl"), [feed(k, game) for k in range(500)], lines=True)
        c.copied()
    told = {"own_frames": 10 * M, "mark": "10M", "game": "gunhed", "ships": [1.3, 1.31], "stored_ships": [1.52, 1.48], "reading": "helps", "parked": [[0.1, 50.0], [0.2, 40.0]], "held": [[0.9, 0.9], [1.0, 1.0]]}
    ranges = {"5.5%": {"from": 6 * M, "to": 20 * M, "none": True}, "11%": {"from": 6 * M, "to": None, "none": True}}
    told["levels"] = [{"to": 10 * M, "ships": [1.2, 1.1], "alone": [1.47, 1.58], "price": ranges, "by_luck": ranges}]
    put(a.p("games", "gunhed", "measured", "four-seed1-10M.json"), {**summed, "with_shot": 0.7, "parking": {"still": 0.1678, "places": 55.8}})
    older["by"] = {"before": {"ships_per_min": 1.2, "frames": 200_000}, "at": {"ships_per_min": None, "frames": 9_000}, "after": {"ships_per_min": None, "frames": 30_600}}
    put(b.p("games", "gunbird", "measured", "four-seed1-10M.json"), {**older, "ships_per_min": 3.0})
    put(a.p("games", "gunhed", "told.jsonl"), [{"t": 5.5, "text": "said"}], lines=True)
    put(a.p("games", "gunhed", "videos", "four-seed1-10M.mp4"), {})
    put(a.p("games", "gunhed", "read", "four-10M.json"), told)
    for folder, ships in ((("held",), 0.9), (("stored", "held"), 1.0)):
        put(a.p("games", "gunhed", *folder, "four-seed1-10M.json"), {"mark": "10M", "run": RUNS[0], "ships_per_min": ships, "chose_shot": 0.75})
    for c, name in ((a, "data-a.json"), (b, "data-b.json")):
        c.c.data()
        assert os.listdir(c.c.at("page")) == [name], "a video is for the chat only, and a pair writes its own file: %s" % os.listdir(c.c.at("page"))
    hed, bird = C.read(a.c.at("page", "data-a.json")), C.read(b.c.at("page", "data-b.json"))
    one, other, curve = hed["runs"][RUNS[0]], hed["runs"][RUNS[1]], hed["runs"][RUNS[0]]["curve"]
    assert 0 < len(curve) <= page_data.POINTS and curve[-1]["x"] == 499 and not other["curve"] and not other["pace"] and (one["seed"], other["seed"], one["every"]) == (1, 2, 4) and (one["running"], other["running"]) == (True, True), one
    assert (hed["unwatched_min"], bird["unwatched_min"]) == (7.5, None)
    p = one["pace"]
    assert p[-1]["x"] == 499 and (p[0]["sps"], p[0]["lr"], p[0]["ent_coef"], p[0]["rollout_s"], p[0]["update_s"], p[0]["turn_wait_s"]) == (400, 1e-4, 0.01, 2.0, 3.0, 0.5), p[0]
    p = curve[0]
    assert (p["entropy"], p["shot_share"], p["bomb_share"]) == (3.4, 0.6, 0.2), p
    assert abs(p["ships"] - 2) < 0.01 and abs(p["presses"]["before"] - 2) < 0.01 and p["presses"]["at"] is None and abs(p["explained"] - 0.9) < 1e-9, p
    assert abs(p["length_s"] - 800 / fps) < 0.01 and p["score"] == 1000 and p["returned"] == 14.5 and p["bombs"] == 2.5 and p["pay"]["distance"] == 15 and p["pay"]["lost ships"] == -3, p
    assert p["level"] == 1.5 and abs(p["hidden"] - 0.5) < 1e-3 and p["weapons"] == [0.5, 0, 0.5, 0] and (p["paid"], p["unpaid"], p["in_place"], p["reached"], p["passed"]) == (1500, 250, 0.5, 1, 0.5), p
    assert abs(p["explained_new"] - 0.95) < 1e-9 and abs(p["explained_covered"] - 0.85) < 1e-9, p
    assert abs(bird["runs"][RUNS[0]]["curve"][0]["ships"] - 5) < 0.02 and [bird["runs"][RUNS[0]]["curve"][0][k] for k in ("grad_norm", "adv_std")] == [3.0, 0.2] and p["grad_norm"] == 9.0, "a game's numbers went to the other"
    s = hed["runs"][RUNS[0]]["tests"][0]
    assert (s["x"], s["ships"], s["distance"], s["past1"], s["boss"], s["level"], s["level_in"], s["share"], s["of"], s["level_at"], s["bomb"], s["first_bomb_s"], s["life"]) == (10 * M, 2.0, 1900, 3, {"before": 1.2, "at": None}, 1.25, None, 0.25, 40, 0.1, {"usable": 0.1, "waiting": 0.6, "none": 0.55}, None, {"before": [[0, 20.0, 5], [2, 30.0, 10]], "at": []}) and s["band"] == [1.804, 2.196] and hed["told"] == [{"t": 6, "text": "said"}], s
    assert (s["lost_at"], s["again"], s["at_boss"], s["reached"], s["past"], s["hidden"], s["cut"], s["in_place"], s["weapons"]) == (1201.0, 700, 4, 60, 5, 0.4, 11, 0.5, [0.75, 0, 0, 0.25]), s
    s = bird["runs"][RUNS[0]]["tests"][0]
    assert (s["distance"], hed["runs"][RUNS[0]]["tests"][0]["distance"]) == (2306, 1900), "the older games' distance is another measure than the new ones'"
    assert s["ships"] == 3.0 and s["level"] is s["reached"] is s["weapons"] is s["in_place"] is s["bomb"]["usable"] is None and not bird["told"] and bird["refs"] is None, s
    s = hed["runs"][RUNS[0]]["tests"][0]
    assert (s["still"], s["places"], s["shot"]) == (0.1678, 55.8, 0.7) and hed["held"] == [["10M", RUNS[0], 0.9, 0.75]] and hed["held_stored"] == [["10M", RUNS[0], 1.0, 0.75]] and bird["held"] == bird["held_stored"] == [], hed["held"]
    assert [(r["own"], r["ships"], r["reading"]) for r in hed["read"]] == [(10 * M, [1.3, 1.31], "helps")] and "which shows no saving" in hed["read"][0]["text"] and not bird["read"], hed["read"]
    assert (hed["refs"]["random"]["return"], hed["refs"]["still"]["distance"], hed["marks"], bird["marks"], hed["check"], hed["at"]) == (21.3, 7297, {"helps": 1.3, "hurts": 1.75}, {"helps": 2.15, "hurts": 2.91}, 20 * M, 10 * M), hed
    assert (hed["game"], hed["knows"], bird["game"], bird["knows"]) == ("gunhed", "gunbird", "gunbird", "gunhed")
    # The stored agents: up to 20M frames.
    put(a.p("alone.jsonl"), [{**line(k, "gunbird"), "frames": k * M} for k in range(1, 80)], lines=True)
    put(a.p("older.json"), older)
    a.c.c["alone"] = {"gunbird": {"feeds": [a.p("alone.jsonl")], "tests": [[a.p("older.json")]]}}
    a.c.alone()
    got = C.read(a.c.at("page", "alone.json"))["gunbird"][0]
    assert got["curve"][-1]["x"] == 20 * M and abs(got["curve"][0]["ships"] - 5) < 0.02 and got["tests"][0]["x"] == 10 * M, got
    # Gunhed's stored summaries, with the power-ups counted anew; those of other games are refused.
    ps = lambda n: {"ps": {"before": {"appeared": n, "taken": 1}}, "share_taken": 1 / n}  # noqa: E731
    put(a.p("hed.json"), {**summed, "strength": {**summed["strength"], **ps(4)}})
    a.c.c["alone"] = {"gunhed": {"feeds": [a.p("alone.jsonl")], "tests": [[a.p("hed.json")]], "corrections": a.p("fixed.json")}, **a.c.c["alone"]}
    for stored in (5, 4):
        put(a.p("fixed.json"), {RUNS[0] + "-10M": {"stored": ps(stored), "corrected": ps(2)}})
        try:
            a.c.alone()
        except ValueError:
            assert stored == 5
            continue
        assert stored == 4, "corrections of other games were taken"
    s = C.read(a.c.at("page", "alone.json"))["gunhed"][0]["tests"][0]
    assert (s["share"], s["of"], s["level"]) == (0.5, 2, 1.25), s
    for name in ("data-a.json", "alone.json"):
        with open(a.c.at("page", name), encoding="utf-8") as f:
            text = f.read().replace("policy/", "").replace("all/", "").replace("critic/", "")
        assert not any(x in text for x in ("/", "\\\\", "pc", "ssh")), "the page's data names a folder or a machine"
    os.remove(a.c.at("page", "alone.json"))


CALM = {"entropy_move_shot": 1.5, "entropy_bomb": 0.5, "commonest_action": 0.1}


def line(k, game):
    """A line of one game: in Gunhed 2 ships lost a minute, in Gunbird 5."""
    minute, lost = round(60 * page_data.FPS[game]), 2 if game == "gunhed" else 5
    counted = {"frames_before": minute, "frames_stage1": minute, "ships_before": lost, "ships_stage1": lost, "presses_before": 120, "ship_frames:own:0:before": 100, "ship_frames:own:3:before": 100, "frames_mini": minute // 2 if game == "gunhed" else 0, "weapon_frames:0:0": 100, "weapon_frames:2:3": 100}
    return {"iteration": k, "of": 50, "frames": k, "t": 1000 + k, "lr": 1e-4, "sps": 100, "entropy_move_shot": 2.0, "grad_norm": 9.0 if game == "gunhed" else 3.0, "adv_std": 1.0 if game == "gunhed" else 0.2, "counted": counted, "truth": [100.0, 0.0, 6400.0, 0.0, 640.0], "truth_covered": [50.0, 0.0, 3200.0, 0.0, 480.0], "games": {"games": 2, "return": 29.0, "length": 400, "score": 2000, "terms": {"scroll": 3000, "lost": 6, "bombs_used": 5, "scroll_again": 500, "in_place": 1, "minis_reached": 2, "minis_passed": 1}}}


def feed(k, game="gunbird", **changed):
    """A line of a run. ``changed``: what is different in it."""
    return {**line(k, game), "ent_coef": 0.01, "rollout_s": 2.0, "update_s": 3.0, "turn_wait_s": 0.5, "entropy": 3.4, "shot_share": 0.6, "bomb_share": 0.2, **changed}


def ticking(new):
    """The watch job's own passes over the two watches: jobs start as processes of their own, alarms become messages, and each once."""
    a = new()
    a.runs(10 * M, time.time())
    a.snapshots(RUNS[0], ("10M",))
    put(a.p("pc", "alarms.jsonl"), [{"t": 1, "text": "the first"}], lines=True)
    games = [a.p("games", "gunbird", "measured", "four-seed1-10M.json")]
    script(a.p("along.sh"), "sleep 3\n%s\n" % "\n".join("mkdir -p '%s'; echo '%s' > '%s'; echo '{\"t\": 1, \"text\": \"%s ships lost a minute\"}' >> '%s'" % (os.path.dirname(f), '{}', f, n, a.p("games", "gunbird", "told.jsonl")) for f, n in zip(games, ("2.10",))))
    a.c.now = time.time
    a.c.start()
    watcher, keeper = a.c.watcher(), a.c.keeper()
    assert keeper is not None, "nothing keeps the Mac awake"
    os.kill(keeper, 15)  # as after a restart: the next tick starts another
    os.waitpid(keeper, 0)
    assert a.c.keeper() is None

    messages = a.p("messages.txt")
    script(a.p("deliver"), 'if [ "$1" = agents ]; then echo "[]"; else printf "%%s\\n" "$@" >> "%s"; fi\n' % messages)
    env = {**os.environ, "WATCH_CLAUDE": a.p("deliver"), "WATCH_SECURITY": "/usr/bin/false"}

    def turn():
        """What the launchd job runs every 3 minutes, and what it sent this time."""
        p = subprocess.run([*watcher, "tick"], capture_output=True, text=True, timeout=120, env=env)
        assert p.returncode == 0, p.stderr
        out = open(messages).read() if os.path.exists(messages) else ""
        open(messages, "w").close()
        return out

    def until(what, most=40):
        end = time.time() + most
        while not what():
            assert time.time() < end, (open(a.c.at("chain.log")).read(), os.listdir(a.c.at()))
            time.sleep(0.2)

    turn()
    until(lambda: a.c.job("copy") and a.c.job("copy")["ended"])
    assert a.c.job("copy")["code"] == 0, open(a.c.at("copy.log")).read()
    t = time.time()
    said = turn()  # `along` and `publish` start, the PC's alarm is added
    assert time.time() - t < 5, "a tick waits for its jobs"
    assert a.c.job("along")["alive"], a.c.job("along")
    said += turn()
    assert "the first" in said, said
    until(lambda: all(map(os.path.exists, games)) and a.c.job("along")["ended"] and a.c.job("publish")["ended"])
    asked = open(a.p("claude.txt")).read()
    assert "base_version v0" in asked and a.c.at("page", "data-b.json") in asked and asked.count("--bg") == 1
    later = turn() + turn() + turn()
    assert later.count("2.10 ships lost a minute") == 1, later
    assert "the first" not in later and open(a.p("claude.txt")).read().count("--bg") == 1 and a.c.job("along")["code"] == 0
    # What the session is told to run, as it is told.
    note = asked.split("If it worked, run: ")[1].split("<the new version>")[0]
    subprocess.run(["sh", "-c", note + "7-a"], check=True)
    for version, code, says in (("7-a", 0, "nothing changed. You are done"), ("done", 1, "no version: 'done'")):  # the version that was there, and none: it ends, or knows what to do
        p = subprocess.run(["sh", "-c", note + version], capture_output=True, text=True)
        assert p.returncode == code and says in p.stdout, (version, p)
    fail = asked.split("If it still fails, run: ")[1].split("'<")[0]
    subprocess.run(["sh", "-c", fail + "'no; good'"], check=True)
    assert [(ok, what) for _, ok, what in a.c.publishes()] == [(True, "7-a"), (False, "the session gave no new version: 7-a"), (False, "the session gave no new version: done"), (False, "no; good")]
    # The next takes the version noted, and none starts beside one that works.
    put(a.p("agents.json"), [{"id": "one", "name": a.c.session, "status": "busy", "startedAt": time.time() * 1000}, {"id": "other", "name": "Supervisor", "status": "idle", "startedAt": 0}])
    a.c.publish()
    assert open(a.p("claude.txt")).read().count("--bg") == 1
    put(a.p("agents.json"), [{"id": "one", "name": a.c.session, "status": "idle", "startedAt": time.time() * 1000}, {"id": "other", "name": "Supervisor", "status": "idle", "startedAt": 0}])
    a.c.publish()
    asked = open(a.p("claude.txt")).read()
    assert asked.count("--bg") == 2 and "base_version 7-a" in asked and "stop\none\nrm\none\n" in asked and "other" not in asked
    # Everything is played, but the last start was cut off: another one looks for a note that is missing. After a good one none starts.
    for code, starts in ((1, True), (0, False)):
        C.write(a.c.at("jobs", "along.json"), {"pid": 1, "born": "never", "started": 0, "ended": 1, "code": code})
        a.c.awake, a.c.spawn, began = lambda: None, lambda name: began.append(name), []
        a.c.tick()
        assert ("along" in began) == starts and not set(a.c.here()) - a.c.measured(), (code, began)
        del a.c.awake, a.c.spawn
    # The dead man's watch: quiet while the ticks come, one message when they don't.
    assert "hasn't come to its end" not in turn()
    C.write(a.c.at("tick.json"), {"t": time.time() - 21 * MIN})
    C.write(a.c.at("started.json"), {"t": time.time() - 21 * MIN})
    p = subprocess.run([sys.executable, os.path.join(HERE, "chain.py"), a.p("config.json"), "stale"], capture_output=True, text=True)
    assert p.returncode == 0 and "hasn't come to its end for 21 min" in p.stdout, p
    keeper = a.c.keeper()
    assert keeper is not None
    a.c.stop()
    time.sleep(0.5)
    assert a.c.keeper() is None and C.born(keeper) is None, "the chain is stopped, and still keeps the Mac awake"
    assert "chain" not in "".join(k for k in subprocess.run([*watcher, "list"], capture_output=True, text=True).stdout.split() if "alarm" not in k and "cmd" not in k and "/" not in k)
    # A watch that can't be added is tried again at the next tick.
    a.c.c = {**a.c.c, "watch": a.p("none.py")}
    put(a.c.at("trained", "alarms.jsonl"), [{"t": 1, "text": "the first"}, {"t": 2, "text": "the second"}], lines=True)
    a.c.alarms()
    assert C.read(a.c.at("told.json")) == 1
    # More than fit in one message: how many are left out is said.
    told = []
    a.c.send = lambda key, text: told.append(text) or True
    put(a.c.at("trained", "alarms.jsonl"), [{"t": 1, "text": "number %d;" % i} for i in range(1 + C.TOLD_MOST + 3)], lines=True)
    a.c.alarms()
    text = next(t for t in told if "number" in t)
    assert "3 earlier ones are left out" in text and "number 3;" not in text and "number 4;" in text and C.read(a.c.at("told.json")) == 14, text


def lasting(new):
    """An alarm that lasts is sent once in `REMIND`, and again after it was over."""
    a, sent = new(), []
    a.c.send = lambda key, text: sent.append(key) or True
    for minutes in range(0, 400, 3):
        a.c.now = lambda m=minutes: a.t0 + m * MIN
        a.c.alarms()
    assert sent == ["no-data", "no-page"], sent
    a.published(400)
    a.c.alarms()
    a.c.now = lambda: a.t0 + 551 * MIN
    a.c.alarms()
    assert sent == ["no-data", "no-page", "no-page"], sent
    a.c.now = lambda: a.t0 + 46 * MIN + C.REMIND + 5 * MIN
    a.c.alarms()
    assert sent.count("no-data") == 2
    # A run that has stopped for good, and then a job that ended with exit 0 without it: every half hour, until it is brought back.
    h, sent = new(), []
    h.c.send = lambda key, text: sent.append((key, round((h.c.now() - h.t0) / MIN))) or True
    h.runs(10 * M)
    h.status["runs"][1].update(running=False, halted={"t": h.t0, "why": "died again and again", "text": "4 deaths in a row"})

    def go(since, until):
        for m in range(since, until, 3):
            h.status["runs"][0]["t"] = h.t0 + m * MIN
            put(h.p("pc", "status.json"), h.status)
            h.copied(m)
            h.published(m)
            h.c.alarms()
        got = [x for x in sent if x[0] in ("job", "halted-four-seed2")]
        sent.clear()
        return got

    got = go(0, 135)
    assert [k for k, _ in got] == ["halted-four-seed2"] * 4 and all(30 <= y - x <= 33 for (_, x), (_, y) in zip(got, got[1:])), got
    h.status["stage"] = "done"
    put(h.p("launch.json"), {"jobs": [{"id": "the-job", "status": "succeeded"}]})
    got = go(135, 240)
    assert [k for k, _ in got] == ["job"] * 4 and got[0][1] == 135 and all(30 <= y - x <= 33 for (_, x), (_, y) in zip(got, got[1:])), got
    h.status["stage"] = "training"
    h.status["runs"][1]["halted"] = None
    put(h.p("launch.json"), {"jobs": [{"id": "the-job", "status": "running"}]})
    assert go(240, 300) == [], "still said after it was brought back"
    # Each run's randomness too, once in `REMIND` and not at every copy.
    b, sent = new(), []
    b.c.send = lambda key, text: sent.append(key) or True
    for run in RUNS:
        put(b.c.at("trained", "runs", run, "feed.jsonl"), [feed(k, **{**CALM, "frames": k * 400_000, "entropy_move_shot": 0.9}) for k in range(9)], lines=True)
    b.runs(10 * M)
    b.copied()
    for minutes in (0, 10, 20, 30, 40, C.REMIND / MIN + 1):
        put(b.p("pc", "status.json"), b.status)
        b.c.now = lambda m=minutes: b.t0 + m * MIN
        b.c.alarms()
    assert [sum(k == "random-gone-%s-gunbird" % r for k in sent) for r in RUNS] == [2] * 2, sent


def weights():
    """The page's own copies of the game's speed and the reward's weights, where the training's packages are."""
    try:
        from boss import reward
        from scoring import game
        from gthrun import pcuse
    except ImportError as e:
        if e.name != "numpy":
            raise
        return "the page's weights weren't compared: no numpy here"
    assert C.USED == pcuse.REASON
    w = reward.weights()
    assert page_data.FPS == {g: game.GAMES[g].fps for g in GAMES.values()} and {k: x for k, x in page_data.PAY.values()} == {k: w[k] for k, _ in page_data.PAY.values()} and len(w) == len(page_data.PAY), w
    return "the page's weights and speed are the training's"


def buttons(folder=os.path.join(HERE, "pc"), planted=False):
    """The two .cmd files have Windows line endings: the PC's clone changes none."""
    files = [f for f in sorted(os.listdir(folder)) if f.endswith(".cmd")]
    for f in files:
        with open(os.path.join(folder, f), "rb") as x:
            text = x.read()
        text = text.replace(b"\r\n", b"\n") if planted else text
        if not text.count(b"\n") or text.count(b"\n") != text.count(b"\r\n"):
            return "%s has a line without a Windows line ending" % f
    return "" if files == ["go-on.cmd", "pause.cmd"] else "not the two buttons: %s" % files


def main(watch):
    assert not buttons() and buttons(planted=True), buttons()
    root = tempfile.mkdtemp(prefix="chain-")
    new = lambda pair="b": Case(root, watch, pair)  # noqa: E731
    try:
        print("alarms, each quiet and speaking:", ", ".join(alarms(new)))
        copying(new)
        print("copying: a snapshot's note last, a line cut off, a PC that doesn't answer")
        ticking(new)
        print("ticking: through watch.py itself, publishing never twice at once, and the dead man's watch")
        lasting(new)
        print("an alarm that lasts is sent once in 12 h, one of a run or a job that has stopped every half hour; " + weights())
    finally:
        shutil.rmtree(root)


if __name__ == "__main__":
    main(os.path.abspath(os.path.expanduser(sys.argv[1])))
