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
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True

import chain as C  # noqa: E402
import page_data  # noqa: E402

MIN = 60
RUNS = ("C-seed1-long", "GLR-seed3-long")
SUMS = [100.0, 0.0, 6400.0, 0.0, 640.0]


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

    def __init__(self, root, watch):
        self.root = tempfile.mkdtemp(dir=root)
        p = lambda *x: os.path.join(self.root, *x)  # noqa: E731
        self.p = p
        script(p("ssh"), 'shift\n[ -e "%s" ] && exit 255\nexec "$@"\n' % p("down"))
        script(p("claude"), 'if [ "$1" = agents ]; then cat "%s"; else printf "%%s\\n" "$@" >> "%s"; fi\n' % (p("agents.json"), p("claude.txt")))
        put(p("agents.json"), [])
        put(p("launch.json"), {"jobs": [{"id": "the-job-2", "status": "failed"}, {"id": "the-job", "status": "running"}]})
        put(p("config.json"), {
            "dir": p("chain"), "host": "pc", "remote": p("pc"), "ssh": [p("ssh")], "claude": p("claude"), "job": "the-job", "launch": ["cat", p("launch.json")], "watch": watch, "watch_file": p("watches.json"), "along": ["sh", p("along.sh")], "awake": ["sleep", "300"],
            "games": p("games"), "slug": "page", "version": "v0"})
        script(p("along.sh"), "exit 0\n")
        self.c = C.Chain(p("config.json"))
        self.t0 = time.time()
        put(self.c.at("started.json"), {"t": self.t0})
        self.runs(0)

    def runs(self, step, t=None, stage="training", paused=None, **one):
        t = self.t0 if t is None else t
        rows = [{"run": r, "step": step, "of": 200_001_536, "t": t, "sps": 850.0, "critic_only": False, "done": False, "halted": None} for r in RUNS]
        rows[0].update(one)
        self.status = {"t": t, "stage": stage, "paused": paused, "worked_min": 5, "budget_min": 3890, "gpu_gb": 6.0, "runs": rows}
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
        out.setdefault(name.split("-C-seed")[0].split("-GLR-seed")[0], set()).add(there)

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
    b.runs(1e6, b.t0 + 60 * MIN)
    b.copied(60)
    expect("no-data", b, 100, False)
    expect("no-data", b, 106, True, "C-seed1-long and GLR-seed3-long")
    b.status["runs"][0]["t"] = b.t0 + 100 * MIN  # one goes on, the other stands still
    put(b.p("pc", "status.json"), b.status)
    b.copied(106)
    expect("no-data", b, 106, True, "of GLR-seed3-long for")
    b.status["runs"][1]["halted"] = {"t": b.t0 + 100 * MIN, "why": "nan", "text": "not finite"}  # stopped by itself: the PC's own alarm says that, and after an hour ours
    put(b.p("pc", "status.json"), b.status)
    b.copied(106)
    expect("no-data", b, 107, False)
    expect("halted-GLR-seed3-long", b, 159, False)
    expect("halted-GLR-seed3-long", b, 161, True, "not finite")

    c = new()
    c.runs(1e6, c.t0, paused={"why": "user", "text": "", "t": c.t0})
    c.copied(5)
    expect("no-data", c, 300, False)
    expect("no-copy", c, 49, False)
    expect("no-copy", c, 51, True, "paused")
    expect("paused", c, 23 * 60, False)
    expect("paused", c, 25 * 60, True, "asked")
    for why in ("card", "disk", "memory", "time"):
        c.runs(1e6, c.t0, paused={"why": why, "text": "over 9 GB", "t": c.t0})
        c.copied(5)
        expect("paused", c, 59, False)
        expect("paused", c, 61, True, "by a fault (%s): over 9 GB" % why)
        expect("paused", c, 50 * 60, True)
    c.runs(2e8, c.t0, stage="done")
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

    e = new()
    e.runs(5.1e6, e.t0 + 10 * MIN)
    e.snapshots(RUNS[0], ("2M", "3M", "4M", "5M"))
    e.snapshots(RUNS[1], ("2M", "3M", "4M"))
    e.copied(10)
    expect("snapshot-C-seed1-long-5M", e, 200, False)
    expect("snapshot-GLR-seed3-long-5M", e, 200, False)  # first missed now
    expect("snapshot-GLR-seed3-long-5M", e, 321, True)
    for m in ("2M", "3M", "4M", "5M"):
        os.utime(e.c.at("trained", "runs", RUNS[0], "snapshots", m + ".json"), (e.t0, e.t0))
    expect("games-C-seed1-long-5M", e, 219, False)
    expect("games-C-seed1-long-5M", e, 221, True)
    put(e.p("games", "stages", "C-seed1-long-5M.json"), {})
    expect("games-C-seed1-long-5M", e, 400, False)
    os.remove(e.p("games", "stages", "C-seed1-long-5M.json"))

    expect("along", e, 11, False)
    script(e.p("along.sh"), "exit 14\n")
    e.c.now = time.time
    assert e.c.run("along") == 14
    expect("along", e, 12, True, "14")
    e.c.begun("along", os.getpid())
    expect("along", e, 12, True)  # tried again: not over before it has worked
    script(e.p("along.sh"), "exit 0\n")
    e.c.run("along")
    expect("along", e, 12, False)
    C.write(e.c.at("jobs", "along.json"), {"pid": 1, "born": "never", "started": 0, "ended": None, "code": 0})
    expect("along", e, 12, True)  # cut off

    # Randomness, over the last 0.5M steps alone, with a line every 0.1M.
    f = new()
    f.runs(5.1e6)
    f.copied()

    def settles(run, values, action=0.1, **more):
        put(f.c.at("trained", "runs", run, "feed.jsonl"), [{**feed(k), "step": (k - 2) * 100_000, "entropy_move_shot": x, "entropy_bomb": 0.5, "commonest_action": action, **more} for k, x in enumerate([2.3] * 3 + values)], lines=True)

    low, gone = "random-low-C-seed1-long", "random-gone-C-seed1-long"
    settles(RUNS[1], [1.5] * 20)
    for values, says in (([1.21] * 9, None), ([0.5] * 5 + [1.5] * 5, None), ([1.5] * 5 + [1.19] * 5, low), ([1.5] * 5 + [1.01] * 5, low), ([1.5] * 5 + [0.99] * 5, gone), ([0.5] * 2, None)):
        settles(RUNS[0], values)
        for name in (low, gone):
            expect(name, f, 1, name == says, "C-seed1-long")
    settles(RUNS[0], [0.5] * 9, critic_only=True)  # the policy doesn't train yet
    expect(gone, f, 1, False)
    settles(RUNS[0], [2.0] * 9, action=0.51)
    expect(gone, f, 1, True, "51%")
    settles(RUNS[0], [2.0] * 9, action=0.49)
    expect(gone, f, 1, False)
    assert not any(k.endswith(RUNS[1]) for k in f.after(1) if k.startswith("random"))
    C.write(f.c.at("raised.json"), {low: 1, gone: 1})  # already on: over only when it is well back
    for values, says in (([1.22] * 9, low), ([1.26] * 9, None), ([1.03] * 9, gone), ([1.06] * 9, low)):
        settles(RUNS[0], values)
        for name in (low, gone):
            expect(name, f, 1, name == says)
    os.remove(f.c.at("raised.json"))
    settles(RUNS[0], [0.5] * 9)
    for done in ({"stage": "done"}, {"halted": {"t": f.t0, "why": "x", "text": "x"}}):
        f.runs(5.1e6, **done)
        f.copied()
        settles(RUNS[0], [0.5] * 9)
        expect(gone, f, 1, False)

    expect("mac-disk", e, 12, False)
    e.c.free = lambda: 3.9
    expect("mac-disk", e, 12, True, "3.9")
    assert all(seen == {True, False} for seen in out.values()), out
    return sorted(out)


def copying(new):
    a = new()
    a.runs(5.1e6)
    put(a.p("pc", "runs", RUNS[0], "feed.jsonl"), [feed(k) for k in range(500)], lines=True)
    with open(a.p("pc", "runs", RUNS[0], "feed.jsonl"), "a", encoding="utf-8") as f:
        f.write('{"iteration": 9')  # cut off
    a.snapshots(RUNS[0], ("2M", "3M", "4M", "5M"))
    a.snapshots(RUNS[1], ("2M",))
    os.remove(a.p("pc", "runs", RUNS[1], "snapshots", "2M.pt"))
    a.c.copy()
    assert set(a.c.here()) == {"C-seed1-long-5M"} and a.c.sidecar(RUNS[1], "2M") is None, "a note without its snapshot counts as one"
    snap = lambda *p: open(os.path.join(*p, "runs", RUNS[0], "snapshots", "5M.pt"), "rb").read()  # noqa: E731
    assert snap(a.p("pc")) == snap(a.c.at("trained"))
    data = C.read(a.c.at("page", "data.json"))
    curve = data["runs"][RUNS[0]]["curve"]
    assert 0 < len(curve) <= page_data.POINTS and curve[-1]["step"] == 499 and abs(curve[0]["full"]["explained"] - 0.9) < 1e-9 and not data["runs"][RUNS[1]]["curve"], curve[:1]
    with open(a.c.at("page", "data.json"), encoding="utf-8") as f:
        text = f.read()
    assert not any(x in text for x in ("/", "\\\\", "pc", "ssh")), "the page's data names a folder or a machine"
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


def feed(k):
    game = {"games": 2, "return": 1.0, "length": 200, "score": 1000, "terms": {"scroll": 100, "kills": 1}}
    return {"iteration": k, "of": 50, "step": k, "t": 1000 + k, "critic_only": k < 3, "lr": 1e-4, "entropy_move_shot": 2.0, "games": {"full": game, "late": game}, "truth": {"full": SUMS, "late": SUMS}}


def ticking(new):
    """The watch job's own passes over the two watches: jobs start as processes of their own, alarms become messages, and each once."""
    a = new()
    a.runs(5.1e6, time.time())
    a.snapshots(RUNS[0], ("2M", "3M", "4M", "5M"))
    put(a.p("pc", "alarms.jsonl"), [{"t": 1, "text": "the first"}], lines=True)
    games = a.p("games", "stages", "C-seed1-long-5M.json")
    script(a.p("along.sh"), "sleep 3; mkdir -p '%s'; echo '{\"step\": 5000000, \"games\": {}}' > '%s'\n" % (os.path.dirname(games), games))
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
    until(lambda: os.path.exists(games) and a.c.job("along")["ended"] and a.c.job("publish")["ended"])
    asked = open(a.p("claude.txt")).read()
    assert "base_version v0" in asked and a.c.at("page", "data.json") in asked and asked.count("--bg") == 1
    assert "the first" not in turn() + turn() and open(a.p("claude.txt")).read().count("--bg") == 1 and a.c.job("along")["code"] == 0
    # What the session is told to run, as it is told.
    note = asked.split("If it worked, run: ")[1].split("<the new version>")[0]
    subprocess.run(["sh", "-c", note + "7-a"], check=True)
    assert subprocess.run(["sh", "-c", note + "7-a"]).returncode == 1 and subprocess.run(["sh", "-c", note + "done"]).returncode == 1  # the version that was there, and none
    fail = asked.split("If it still fails, run: ")[1].split("'<")[0]
    subprocess.run(["sh", "-c", fail + "'no; good'"], check=True)
    assert [(ok, what) for _, ok, what in a.c.publishes()] == [(True, "7-a"), (False, "the session gave no new version: 7-a"), (False, "the session gave no new version: done"), (False, "no; good")]
    # The next takes the version noted, and none starts beside one that works.
    put(a.p("agents.json"), [{"id": "one", "name": C.SESSION, "status": "busy", "startedAt": time.time() * 1000}, {"id": "other", "name": "Supervisor", "status": "idle", "startedAt": 0}])
    a.c.publish()
    assert open(a.p("claude.txt")).read().count("--bg") == 1
    put(a.p("agents.json"), [{"id": "one", "name": C.SESSION, "status": "idle", "startedAt": time.time() * 1000}, {"id": "other", "name": "Supervisor", "status": "idle", "startedAt": 0}])
    a.c.publish()
    asked = open(a.p("claude.txt")).read()
    assert asked.count("--bg") == 2 and "base_version 7-a" in asked and "stop\none\nrm\none\n" in asked and "other" not in asked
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
    # Each run's randomness too, once in `REMIND` and not at every copy.
    b, sent = new(), []
    b.c.send = lambda key, text: sent.append(key) or True
    for run in RUNS:
        put(b.c.at("trained", "runs", run, "feed.jsonl"), [{**feed(k), "step": k * 100_000, "critic_only": False, "entropy_move_shot": 0.9, "entropy_bomb": 0.5, "commonest_action": 0.1} for k in range(9)], lines=True)
    b.runs(5.1e6)
    b.copied()
    for minutes in (0, 10, 20, 30, 40, C.REMIND / MIN + 1):
        put(b.p("pc", "status.json"), b.status)
        b.c.now = lambda m=minutes: b.t0 + m * MIN
        b.c.alarms()
    assert [sum(k == "random-gone-" + r for k in sent) for r in RUNS] == [2, 2], sent


def weights():
    """The page's names and weights against the training's own, where its packages are."""
    try:
        from boss import probes, reward
    except ImportError:
        return "the page's names and weights weren't compared: no numpy here"
    assert (tuple(page_data.LAYERS), page_data.THINGS) == (probes.LAYERS, probes.TARGETS)
    w = reward.weights()
    for k, x in page_data.PAY.values():
        assert abs(w[k] - x) < 1e-12, (k, w[k], x)
    return "the page's weights and names are the training's"


def main(watch):
    root = tempfile.mkdtemp(prefix="chain-")
    new = lambda: Case(root, watch)  # noqa: E731
    try:
        print("alarms, each quiet and speaking:", ", ".join(alarms(new)))
        copying(new)
        print("copying: a snapshot's note last, a line cut off, a PC that doesn't answer")
        ticking(new)
        print("ticking: through watch.py itself, publishing never twice at once, and the dead man's watch")
        lasting(new)
        print("an alarm that lasts is sent once in 12 h; " + weights())
    finally:
        shutil.rmtree(root)


if __name__ == "__main__":
    main(os.path.abspath(os.path.expanduser(sys.argv[1])))
