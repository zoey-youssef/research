#!/usr/bin/env python3
"""This run's chain: `python3 check_longer_chain.py <watch.py's path>`. First the first run's whole check on it, each alarm on a case where it must speak and one where it mustn't; then what is its own. The PC
is a folder here; the watch job's file and the processes are real. About a minute."""

import dataclasses
import os
import shutil
import subprocess
import sys
import tempfile
import time

import longer_chain as L
import check_chain as K  # noqa: E402  the first run's, on this chain

C, M, MIN = L.chain, K.M, K.MIN
EACH = tuple(k * 10 * M for k in (1, 2, 3, 4))
OLD = dataclasses.replace(C.settings.FULL, early=EACH, ends_at=40 * M, tests=EACH, keep=EACH, stop=20 * M, start=0)
"""What the first chain's cases are written for."""


def plain(new):
    """A case with the config as it will be: without a page and test games."""
    a = new()
    for k in ("slug", "along", "version", "claude"):
        del a.c.c[k]
    return a


def no_page(self):
    """In place of the page's builder, which this run hasn't: only its refusal of another pair's numbers."""
    if self.status().get("pair") != self.pair:
        raise ValueError("another pair")


def ends(new):
    """The networks that come, and the ends: 80M, the time limit, a fault."""
    a = plain(new)
    a.c.scale = C.settings.FULL
    row = lambda r, f, done: {"run": r, "frames": f, "t": a.t0, "running": False, "done": done, "halted": None}  # noqa: E731

    def now(stage, frames, done, job):
        K.put(a.p("pc", "status.json"), {"t": a.t0, "pair": a.c.pair, "stage": stage, "paused": None, "runs": [row(r, f, d) for r, f, d in zip(K.RUNS, frames, done)]})
        K.put(a.p("launch.json"), {"jobs": [{"id": "the-job", "status": job}]})
        a.copied(1)
        return a.after(40)

    marks = ("45M", "50M", "55M", "60M", "65M", "70M", "75M", "79500000", "80M")
    for r in K.RUNS:
        a.snapshots(r, marks)
    limit = now(L.HOURS, (71_000_000, 69_900_000), (False, False), "failed")
    assert "four-seed2 at 69.9M frames" in limit["hours"] and not {"job", "no-data", "no-copy"} & set(limit), limit
    assert not {"job", "no-data", "no-copy"} & set(a.after(600)), "an alarm of a run that has ended"
    assert [m for m in marks if a.c.sidecar(K.RUNS[0], m)] == list(marks[:6]) and [m for m in marks if a.c.sidecar(K.RUNS[1], m)] == list(marks[:5])
    done = now("done", (80_003_072,) * 2, (True,) * 2, "succeeded")
    assert not {"hours", "job"} & set(done) and all(a.c.sidecar(r, m) for r in K.RUNS for m in marks), done
    broken = now("stopped (memory)", (71_000_000, 69_900_000), (False, False), "failed")
    assert "hours" not in broken and "won't start again by itself" in broken["job"], broken


def minutes():
    """What counts in the 5 hours: every job of this experiment, whatever its commit and end, but this commit's training."""
    job = lambda id, start, end, **more: {"id": id, "started": start, "ended": end, **more}  # noqa: E731
    jobs = [
        job("20261229T200000Z-batsugun-longer-made-up-aaaaaaaa", "2026-12-29T20:01:00Z", "2026-12-29T20:10:00Z", status="failed"),
        job("20261229T210000Z-batsugun-longer-measure-aaaaaaaa", "2026-12-29T21:00:00Z", "2026-12-29T21:04:30Z"),
        job("20261229T220000Z-batsugun-longer-train-aaaaaaaa", "2026-12-29T23:30:00Z", "2026-12-29T23:40:00Z", resumes=1),  # from when it was queued: 100 min
        job("20261230T010000Z-batsugun-longer-train-bbbbbbbb", "2026-12-30T01:00:00Z", "2026-12-30T03:00:00Z"),  # this commit's: its folder has its own clock
        job("20261230T000000Z-batsugun-longer-measure-bbbbbbbb", "2026-12-30T03:00:00Z", None),  # still running
        job("20261230T000000Z-batsugun-longer-measure-cccccccc", None, None),
        job("20261228T000000Z-batsugun-alone-train-bbbbbbbb", "2026-12-28T00:00:00Z", "2026-12-28T05:00:00Z"),
    ]
    now = L.calendar.timegm((2026, 12, 30, 3, 5, 0))
    assert L.spent(jobs, "bbbbbbbb", now) == 119 and L.spent([], "bbbbbbbb", now) == 0, L.spent(jobs, "bbbbbbbb", now)  # 9 + 4.5 + 100 + 5, rounded up


def through_the_watch_job(new):
    """The alarms' trial, then the watch job's own passes, which bring the logs and a network."""
    a = plain(new)
    K.put(a.p("config.json"), a.c.c)
    a.runs(45 * M + 5000, time.time())
    a.snapshots(K.RUNS[0], ("45M",))
    me, messages = [sys.executable, L.__file__, a.p("config.json")], a.p("messages.txt")
    K.script(a.p("deliver"), 'if [ "$1" = agents ]; then echo "[]"; else printf "%%s\\n" "$@" >> "%s"; fi\n' % messages)
    env = {**os.environ, "WATCH_CLAUDE": a.p("deliver"), "WATCH_SECURITY": "/usr/bin/false"}
    turn = lambda: subprocess.run([*a.c.watcher(), "tick"], check=True, capture_output=True, timeout=120, env=env)  # noqa: E731
    K.put(a.p("measured", "status.json"), a.status)
    trial = lambda: subprocess.run([*me, "trial", a.p("measured")], capture_output=True, text=True)  # noqa: E731
    for before in (None, trial):  # a folder without an alarm counts for nothing
        assert before is None or before().returncode == 1
        p = subprocess.run([*me, "start"], capture_output=True, text=True)
        assert p.returncode and "no alarm has been tried in the last 12 hours" in p.stderr, p
    K.put(a.p("measured", "alarms.jsonl"), [{"t": 1, "text": "four-seed1 died (exit code -9)"}], lines=True)
    p = trial()
    assert p.returncode == 0 and "1 alarms were sent" in p.stdout, p
    turn()
    assert open(messages).read().count("four-seed1 died (exit code -9)") == 1
    tried = C.read(a.c.at("trial.json"))
    C.write(a.c.at("trial.json"), {**tried, "t": tried["t"] - 13 * 3600})
    assert subprocess.run([*me, "start"], capture_output=True).returncode, "an old trial counts"
    C.write(a.c.at("trial.json"), tried)
    subprocess.run([*me, "start"], check=True, capture_output=True)
    try:
        turn()
        end = time.time() + 40
        while not (a.c.job("copy") and a.c.job("copy")["ended"]):
            assert time.time() < end, open(a.c.at("chain.log")).read()
            time.sleep(0.2)
        assert a.c.job("copy")["code"] == 0 and a.c.sidecar(K.RUNS[0], "45M"), open(a.c.at("copy.log")).read()
        assert not os.path.exists(a.c.at("page")) and a.c.job("along") is None and a.c.job("publish") is None
        listed = subprocess.run([*a.c.watcher(), "list"], capture_output=True, text=True).stdout
        assert "research-exp-batsugun-longer-chain-stale" in listed and "batsugun-alone" not in listed, listed
        C.write(a.c.at("tick.json"), {"t": time.time() - 21 * MIN})
        C.write(a.c.at("started.json"), {"t": time.time() - 21 * MIN})
        p = subprocess.run([*me, "stale"], capture_output=True, text=True)
        assert p.returncode == 0 and "hasn't come to its end for 21 min" in p.stdout, p
    finally:
        subprocess.run([*me, "stop"], check=True, capture_output=True)
    assert a.c.keeper() is None


def main(watch):
    with open(os.path.join(os.path.dirname(L.HERE), "src", "boss", "scheduler.py"), encoding="utf-8") as f:
        text = f.read()
    assert 'TIME_UP = "hours"' in text and '"stopped (%s)"' in text, "the time limit has another name"
    ours = C.TRAINS
    assert C.re.match(ours, "20261227T010000Z-batsugun-longer-train-b7fe6353") and not any(C.re.match(ours, "20261227T010000Z-" + x) for x in ("batsugun-alone-train-b7fe6353", "batsugun-longer-measure-b7fe6353"))
    folder = os.path.join(L.HERE, "pc")
    assert not K.buttons(folder, own="2026-12-29-batsugun-longer") and K.buttons(folder, own="2026-12-28-batsugun-alone"), K.buttons(folder, own="2026-12-29-batsugun-longer")
    root = tempfile.mkdtemp(prefix="longer-chain-")
    new = lambda: K.Case(root, watch)  # noqa: E731
    full = C.settings.SCALES["full-4"]
    try:
        assert isinstance(new().c, L.Longer)
        L.Longer.data, K.page = no_page, lambda a: None
        C.settings.SCALES["full-4"], C.TRAINS, C.LEAST_GB = OLD, r"\d{8}T\d{6}Z-batsugun-alone-train-", 4.5
        print("alarms, each quiet and speaking:", ", ".join(K.alarms(new)))
        K.copying(new)
        K.lasting(new)
        print("the first chain's cases of alarms, of copying and of alarms that last pass")
        C.settings.SCALES["full-4"], C.TRAINS, C.LEAST_GB = full, ours, 3.5
        del L.Longer.data
        ends(new)
        minutes()
        print("the networks from 45M on; the end by the time limit is one message, and no call to start it again; the minutes of every earlier job")
        through_the_watch_job(new)
        print("through watch.py itself: no start before an alarm was tried; logs and a network come; no page and no test games")
    finally:
        shutil.rmtree(root)


if __name__ == "__main__":
    main(os.path.abspath(os.path.expanduser(sys.argv[1])))
