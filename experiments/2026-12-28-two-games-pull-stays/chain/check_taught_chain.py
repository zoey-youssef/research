#!/usr/bin/env python3
"""The taught run's chain: `python3 check_taught_chain.py <watch.py's path>`. First the untaught chain's whole check on it, each alarm on a case where it must speak and one where it mustn't; then what
is its own. The PC is a folder here; the watch job's file and the processes are real. About a minute."""

import dataclasses
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

import taught_chain as T

import check_chain as K  # the untaught run's, on this chain

C, M, MIN = T.chain, K.M, K.MIN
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
    K.put(a.p("config.json"), a.c.c)
    a.runs(10 * M, time.time(), paused={"why": "teaching", "text": "no agent follows its teacher in gunhed", "t": time.time()})
    a.snapshots(K.RUNS[0], ("10M",))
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
        assert a.c.job("copy")["code"] == 0 and a.c.sidecar(K.RUNS[0], "10M"), open(a.c.at("copy.log")).read()
        for _ in range(3):
            turn()
        said = open(messages).read()
        assert said.count("The early look has stopped both runs") == 1 and "research-exp-two-games-pull-stays-alarm-" in said, said
        assert not os.path.exists(a.c.at("page")) and a.c.job("along") is None and a.c.job("publish") is None
        listed = subprocess.run([*a.c.watcher(), "list"], capture_output=True, text=True).stdout
        assert "research-exp-two-games-pull-stays-chain-stale" in listed and "research-exp-two-games-chain" not in listed, listed
        C.write(a.c.at("tick.json"), {"t": time.time() - 21 * MIN})
        C.write(a.c.at("started.json"), {"t": time.time() - 21 * MIN})
        p = subprocess.run([*me, "stale"], capture_output=True, text=True)
        assert p.returncode == 0 and "hasn't come to its end for 21 min" in p.stdout, p
    finally:
        subprocess.run([*me, "stop"], check=True, capture_output=True)
    assert a.c.keeper() is None


def main(watch):
    ours, theirs = C.TRAINS, "20261227T010000Z-two-games-train-1ca2665f"
    assert ours.match("20261227T010000Z-two-games-pull-stays-train-b7fe6353") and not ours.match(theirs) and not ours.match("20261227T010000Z-two-games-pull-stays-measure-b7fe6353")
    assert not K.buttons(os.path.join(T.HERE, "pc")), K.buttons(os.path.join(T.HERE, "pc"))
    root = tempfile.mkdtemp(prefix="taught-chain-")
    new = lambda: K.Case(root, watch)  # noqa: E731
    try:
        assert isinstance(new().c, T.Taught)
        # What the untaught chain's cases are written for: its job's name, its limit for the disk, and test games from 40M on. Not its page.
        full = C.settings.SCALES["full-4"]
        C.settings.SCALES["full-4"], C.TRAINS, C.LEAST_GB = dataclasses.replace(full, tests=(40 * M,)), re.compile(r"\d{8}T\d{6}Z-two-games-train-"), 4.0
        T.Taught.data, K.page = lambda self: None, lambda a: None
        print("alarms, each quiet and speaking:", ", ".join(K.alarms(new)))
        K.copying(new)
        K.lasting(new)
        C.settings.SCALES["full-4"], C.TRAINS, C.LEAST_GB = full, ours, 3.5
        del T.Taught.data
        print("the untaught chain's cases of copying and of alarms that last pass")
        early_look(new)
        print("the early look's stop: said at once and every half hour, not for one run's failure or another pause")
        through_the_watch_job(new)
        print("through watch.py itself: logs and a snapshot come, the stop is one message, no page and no test games")
    finally:
        shutil.rmtree(root)


if __name__ == "__main__":
    main(os.path.abspath(os.path.expanduser(sys.argv[1])))
