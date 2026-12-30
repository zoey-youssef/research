#!/usr/bin/env python3
"""The taught run's chain: `python3 check_three_chain.py <watch.py's path>`. First the untaught chain's whole check on it, each alarm on a case where it must speak and one where it mustn't; then what
is its own. The PC is a folder here; the watch job's file and the processes are real. About a minute."""

import dataclasses
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

import three_chain as T

T.shared.AT = {}  # the old check loads the page's builder, which names it; this run has no page
import check_chain as K  # noqa: E402  the untaught run's, on this chain

C, M, MIN = T.chain, K.M, K.MIN
OLD = dataclasses.replace(C.settings.FULL, check=80 * M, runs=C.settings.pair("four"), early=tuple(k * 10 * M for k in range(1, 8)), tests=(40 * M,))
"""What the untaught chain's cases are written for: the runs' names, the marks, and test games from 40M on."""
FAILED = {"passed": False, "bad": ["gunhed"], "games": {}, "text": "the distance to the teachers is gunhed 2.100 (even buttons 2.200): the network doesn't follow them in gunhed"}


def plain(new):
    """A case with the config as it will be: without a page and test games."""
    a = new()
    for k in ("slug", "along", "version", "claude"):
        del a.c.c[k]
    return a


def early_look(new):
    a, sent = plain(new), []
    a.c.send = lambda key, text: sent.append((key, text)) or True
    a.runs(4 * M)
    for run in K.RUNS:
        K.put(a.p("pc", "runs", run, "taught.json"), FAILED)
        K.put(a.p("pc", "runs", run, "job.json"), {"ctx": run})
    K.put(a.p("pc", "alarms.jsonl"), [{"t": 1, "text": "four-seed1: only a word"}], lines=True)
    a.copied(1)
    a.c.alarms()
    assert [k for k, _ in sent] == ["pc"], sent  # one run's failure: the PC's own word, and no more
    assert C.read(a.c.at("trained", "runs", K.RUNS[1], "job.json")) == {"ctx": K.RUNS[1]}
    for why in ("user", "card", C.USED):  # another pause
        a.runs(4 * M, paused={"why": why, "text": "x", "t": a.t0 + 2 * MIN})
        a.copied(3)
        assert T.STOPPED not in a.after(200), why
    a.runs(4 * M, paused={"why": T.control.BLIND, "text": "no report", "t": a.t0 + 2 * MIN})
    a.copied(3)
    assert "paused" not in a.after(30) and "They go on by themselves" in a.after(200)["paused"] and "fault" not in a.after(200)["paused"]
    sent.clear()
    a.runs(4 * M, paused={"why": "teaching", "text": "no agent follows its teacher in gunhed", "t": a.t0 + 2 * MIN})
    for m in range(3, 135, 3):
        a.copied(m)
        a.c.alarms()
    assert [k for k, _ in sent] == [T.STOPPED] * 4, [k for k, _ in sent]
    assert "no agent follows its teacher in gunhed" in sent[0][1] and "four-seed2: the distance" in sent[0][1], sent[0]
    a.runs(5 * M, t=a.t0 + 135 * MIN)  # a person let them go on
    a.copied(135)
    assert T.STOPPED not in a.after(136)


def through_the_watch_job(new):
    """The watch job's own passes bring the logs, and the early look's stop becomes one message."""
    a = plain(new)
    a.c.c["scale"], names = "full", C.settings.FULL.names  # processes of their own read it: this plan's marks, not the old cases'
    K.put(a.p("config.json"), a.c.c)
    K.RUNS = tuple(names)
    a.runs(30 * M + 5000, time.time(), train=names, paused={"why": "teaching", "text": "no agent follows its teacher in gunhed", "t": time.time()})
    a.snapshots(K.RUNS[0], ("30M",))
    me, messages = [sys.executable, T.__file__, a.p("config.json")], a.p("messages.txt")
    K.script(a.p("deliver"), 'if [ "$1" = agents ]; then echo "[]"; else printf "%%s\\n" "$@" >> "%s"; fi\n' % messages)
    env = {**os.environ, "WATCH_CLAUDE": a.p("deliver"), "WATCH_SECURITY": "/usr/bin/false"}
    turn = lambda: subprocess.run([*a.c.watcher(), "tick"], check=True, capture_output=True, timeout=120, env=env)  # noqa: E731
    # The trial, on a speed test's folder: without an alarm there it counts for nothing, and the chain doesn't start.
    K.put(a.p("measured", "status.json"), {**a.status, "paused": None})
    trial = lambda: subprocess.run([*me, "trial", a.p("measured")], capture_output=True, text=True)  # noqa: E731
    for before in (None, trial):
        assert before is None or before().returncode == 1
        p = subprocess.run([*me, "start"], capture_output=True, text=True)
        assert p.returncode and "no alarm has been tried in the last 12 hours" in p.stderr, p
    K.put(a.p("measured", "alarms.jsonl"), [{"t": 1, "text": "four-seed1 died (exit code -9)"}], lines=True)
    p = trial()
    assert p.returncode == 0 and "1 alarms were sent" in p.stdout, p
    turn()
    said = open(messages).read()
    assert said.count("four-seed1 died (exit code -9)") == 1 and "The early look" not in said, said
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
        assert a.c.job("copy")["code"] == 0 and a.c.sidecar(K.RUNS[0], "30M"), open(a.c.at("copy.log")).read()
        for _ in range(3):
            turn()
        said = open(messages).read()
        assert "three-game training" in said and "two-game training" not in said, said
        assert said.count("The early look has stopped both runs") == 1 and "research-exp-three-games-alarm-" in said, said
        assert not os.path.exists(a.c.at("page")) and a.c.job("along") is None and a.c.job("publish") is None
        listed = subprocess.run([*a.c.watcher(), "list"], capture_output=True, text=True).stdout
        assert "research-exp-three-games-chain-stale" in listed and "research-exp-two-games-chain" not in listed, listed
        C.write(a.c.at("tick.json"), {"t": time.time() - 21 * MIN})
        C.write(a.c.at("started.json"), {"t": time.time() - 21 * MIN})
        p = subprocess.run([*me, "stale"], capture_output=True, text=True)
        assert p.returncode == 0 and "hasn't come to its end for 21 min" in p.stdout and "three-game training (research-exp-three-games)" in p.stdout and "two-game" not in p.stdout, p
    finally:
        subprocess.run([*me, "stop"], check=True, capture_output=True)
    assert a.c.keeper() is None


def last_networks(new):
    """The training is over by its status while a network that counts is still on the PC: one alarm with its name after one more copy, the time limit's included; quiet once they are whole."""
    a, names, end = plain(new), C.settings.FULL.names, 60_002_304
    a.c.scale, a.c.runs = C.settings.FULL, names

    def put(run, mark, text="network"):
        path = a.p("pc", "runs", run, "snapshots", mark)
        K.put(path + ".json", {"file": mark + ".pt", "snapshot_id": mark, "sha256": T.chain.hashlib.sha256(b"network").hexdigest()})
        with open(path + ".pt", "w") as f:
            f.write(text)

    def now(stage, frames, minutes):
        K.put(a.p("pc", "status.json"), {"t": a.t0, "stage": stage, "paused": None, "runs": [{"run": r, "frames": f, "t": a.t0, "running": False, "done": True, "halted": None} for r, f in zip(names, frames)]})
        a.copied(minutes)
        return a.after(minutes)

    marks = [C.settings.mark_name(m) for m in C.settings.FULL.tests]
    for r in names:
        for m in marks:
            put(r, m)
    os.remove(a.p("pc", "runs", names[1], "snapshots", "60M.json"))
    assert "last-networks" not in now(T.marks.OVER[0], [end] * 2, 1) and "last-networks" not in a.after(15)
    text = a.after(17)["last-networks"]
    assert "four-seed2-60M" in text and "four-seed1" not in text and "no early end" in text, text
    put(names[1], "60M", "netw")  # the PC's own file is cut off: its hash there is right, but it isn't what the trainer wrote down
    assert "four-seed2-60M" in now(T.marks.OVER[0], [end] * 2, 20)["last-networks"]
    put(names[1], "60M")
    os.remove(a.c.at("trained", "runs", names[1], "snapshots", "60M.json"))
    assert "last-networks" not in now(T.marks.OVER[0], [end] * 2, 30)
    # A time limit that ends it early, and the early stop, which has no other end: what both have passed counts, and comes.
    for stage, frames, count in ((T.marks.OVER[1], [57_500_000, 57_200_000], marks[:2]), (T.marks.OVER[0], [30_007_296] * 2, marks[:1])):
        a = plain(new)
        a.c.scale, a.c.runs = C.settings.FULL, names
        for r in names:
            for m in count:
                put(r, m)
        found = now(stage, frames, 1)
        assert all(a.c.sidecar(r, m) for r in names for m in count) and ("hours" in found) == (stage == T.marks.OVER[1]), found
        os.remove(a.c.at("trained", "runs", names[1], "snapshots", count[-1] + ".pt"))
        a.after(2)
        assert "last-networks" in a.after(40), a.after(40)


def minutes():
    """What counts in the 9.75 hours: every job of this experiment, whatever its commit and end, but this commit's training."""
    job = lambda id, start, end, **more: {"id": id, "started": start, "ended": end, **more}  # noqa: E731
    jobs = [
        job("20261229T200000Z-three-games-made-up-aaaaaaaa", "2026-12-29T20:01:00Z", "2026-12-29T20:10:00Z", status="failed"),
        job("20261229T210000Z-three-games-measure-aaaaaaaa", "2026-12-29T21:00:00Z", "2026-12-29T21:04:30Z"),
        job("20261229T220000Z-three-games-train-aaaaaaaa", "2026-12-29T23:30:00Z", "2026-12-29T23:40:00Z", resumes=1),  # from when it was queued: 100 min
        job("20261230T010000Z-three-games-train-bbbbbbbb", "2026-12-30T01:00:00Z", "2026-12-30T03:00:00Z"),  # this commit's: its folder has its own clock
        job("20261230T000000Z-three-games-measure-bbbbbbbb", "2026-12-30T03:00:00Z", None),  # still running
        job("20261230T000000Z-three-games-measure-cccccccc", None, None),
        job("20261228T000000Z-two-games-pull-stays-train-bbbbbbbb", "2026-12-28T00:00:00Z", "2026-12-28T05:00:00Z"),
    ]
    jobs.append(job("20261230T020000Z-three-games-memory-aaaaaaaa", "2026-12-30T02:00:00Z", "2026-12-30T02:06:00Z"))
    now = T.calendar.timegm((2026, 12, 30, 3, 5, 0))
    assert T.spent(jobs, "bbbbbbbb", now) == 125 and T.spent([], "bbbbbbbb", now) == 0, T.spent(jobs, "bbbbbbbb", now)  # 9 + 4.5 + 100 + 5 + 6, rounded up


def this_plan(new):
    """This plan's own runs: which networks come, and its three ends."""
    a, names = plain(new), C.settings.FULL.names
    a.c.scale, a.c.runs = C.settings.FULL, names
    row = lambda r, f, done, running=False: {"run": r, "frames": f, "t": a.t0, "running": running, "done": done, "halted": None}  # noqa: E731

    def now(stage, frames, done, job):
        K.put(a.p("pc", "status.json"), {"t": a.t0, "stage": stage, "paused": None, "runs": [row(r, f, d) for r, f, d in zip(names, frames, done)]})
        K.put(a.p("launch.json"), {"jobs": [{"id": "the-job", "status": job}]})
        a.copied(1)
        return a.after(40)

    a.snapshots(names[0], ("15M", "30M", "45M", "57M"))
    a.snapshots(names[1], ("15M", "30M"))
    now("training", (57_010_000, 44_000_000), (False, False), "running")
    assert [[m for m in ("15M", "30M", "45M", "57M") if a.c.sidecar(r, m)] for r in names] == [["30M", "57M"], ["30M"]], "not just the networks of the test games"
    limit = now(T.marks.OVER[1], (60_000_000, 56_000_000), (True, False), "failed")
    assert "four-seed2 at 56.0M frames" in limit["hours"] and not {"job", "no-data", "no-copy"} & set(limit), limit
    assert not {"job", "no-data", "no-copy"} & set(a.after(600)), "an alarm of a run that has ended"
    done = now(T.marks.OVER[0], (60_000_000,) * 2, (True,) * 2, "succeeded")
    assert "hours" not in done and "job" not in done, done
    broken = now("stopped (memory)", (60_000_000, 56_000_000), (True, False), "failed")
    assert "hours" not in broken and "Start it again with --resume" in broken["job"], broken


def rule():
    """Batsugun's teachers by the plan's rule, on both sides of its mark, and what isn't the 80M pair's test games."""
    import batsugun_teachers as B

    def of(*ships, **other):
        sets = {r: {"run": r, "game": "batsugunsp", "mark": "80M", "games": 100, "kind": "measured", "snapshot_id": r, "ships_per_min": x, **other} for r, x in zip(B.RUNS, ships)}
        return B.choose(sets, {r: {"snapshot_id": r, "sha256": "0"} for r in B.RUNS})

    assert of(2.2, 2.0)["teachers"] == 80 and of(2.3, 2.1)["teachers"] == 40 and of(2.11, 2.11)["teachers"] == 40
    for wrong in ({"mark": "40M"}, {"games": 99}, {"game": "gunbird"}, {"snapshot_id": "?"}, {"kind": "blind"}):
        try:
            of(2.0, 2.0, **wrong)
        except ValueError:
            continue
        raise AssertionError(wrong)


def main(watch):
    ours, theirs = C.TRAINS, "20261227T010000Z-two-games-train-1ca2665f"
    assert ours.match("20261227T010000Z-three-games-train-b7fe6353") and not ours.match(theirs) and not ours.match("20261227T010000Z-three-games-measure-b7fe6353")
    assert not K.buttons(os.path.join(T.HERE, "pc")), K.buttons(os.path.join(T.HERE, "pc"))
    root = tempfile.mkdtemp(prefix="taught-chain-")
    new = lambda: K.Case(root, watch)  # noqa: E731
    C.settings.SCALES["full-4"] = OLD
    try:
        assert isinstance(new().c, T.Taught)
        # And its job's name and its limit for the disk. Not its page.
        three, C.settings.GAMES = C.settings.GAMES, C.settings.GAMES[:2]
        C.TRAINS, C.LEAST_GB = re.compile(r"\d{8}T\d{6}Z-two-games-train-"), 4.0
        T.Taught.data, K.page = lambda self: None, lambda a: None
        print("alarms, each quiet and speaking:", ", ".join(K.alarms(new)))
        K.copying(new)
        K.lasting(new)
        C.TRAINS, C.LEAST_GB, C.settings.GAMES = ours, 3.5, three
        del T.Taught.data
        print("the untaught chain's cases of copying and of alarms that last pass")
        early_look(new)
        this_plan(new)
        last_networks(new)
        minutes()
        rule()
        print("Batsugun's 80M agents teach only under 2.11 ships a minute in the mean")
        print("a last network that hasn't come whole is one alarm with its name, and no early end; the minutes of every earlier job")
        print("only the networks of the test games come; the end by the time limit is one message, and no call to start it again")
        print("the early look's stop: said at once and every half hour, not for one run's failure or another pause")
        through_the_watch_job(new)
        print("through watch.py itself: logs and a snapshot come, the stop is one message, no page and no test games")
    finally:
        shutil.rmtree(root)


if __name__ == "__main__":
    main(os.path.abspath(os.path.expanduser(sys.argv[1])))
