#!/usr/bin/env python3
"""This run's chain: `python3 check_far_chain.py <watch.py's path>`. The first run's own check, each alarm on a case where it must speak and one where it mustn't, runs in its experiment
(2026-12-28-batsugun-alone/chain/check_chain.py); here is what this chain adds: the pairs in their order, the turn from one to the next, the control's word, the two ends that nobody starts again, and the
watch job's own passes. The PC is a folder here; the watch job's file and the processes are real. Under a minute."""

import os
import shutil
import subprocess
import sys
import tempfile
import time

import far_chain as F
import check_chain as K  # noqa: E402  the first run's helpers

C, M, MIN = F.chain, K.M, K.MIN


class Case:
    """A chain with its PC, a folder."""

    def __init__(self, root, watch):
        self.root = tempfile.mkdtemp(dir=root)
        p = self.p = lambda *x: os.path.join(self.root, *x)  # noqa: E731
        K.script(p("ssh"), 'shift\n[ "$1" = certutil ] && { echo "SHA256 hash of $3:"; shasum -a 256 "$3" | cut -d" " -f1; echo "CertUtil: done"; exit; }\nexec "$@"\n')
        K.put(p("launch.json"), {"jobs": [{"id": "20261231T010000Z-far-rung-train-aaaaaaaa", "status": "running"}]})
        K.put(p("config.json"), {"dir": p("chain"), "host": "pc", "runs": p("pc"), "ssh": [p("ssh")], "job": None, "launch": ["cat", p("launch.json")], "watch": watch, "watch_file": p("watches.json"), "awake": ["sleep", "600"], "games": p("games")})
        self.c, self.t0 = F.Far(p("config.json")), time.time()
        self.c.now = lambda: self.t0

    def status(self, pair, frames, stage="training", done=False, job="running", halted=None):
        names = C.settings.SCALES["full-" + pair].names
        rows = [{"run": r, "frames": frames, "until": None, "t": self.t0, "sps": 850.0, "running": stage == "training", "done": done, "halted": halted} for r in names]
        K.put(self.p("pc", "state-" + pair, "status.json"), {"t": self.t0, "pair": pair, "stage": stage, "paused": None, "worked_min": 5, "gpu_gb": 6.0, "runs": rows})
        K.put(self.p("launch.json"), {"jobs": [{"id": "20261231T010000Z-far-rung-train-aaaaaaaa", "status": job}]})
        return names

    def networks(self, pair, marks):
        for r in C.settings.SCALES["full-" + pair].names:
            for m in marks:
                K.put(self.p("pc", "state-" + pair, "runs", r, "snapshots", m + ".json"), {"file": m + ".pt", "snapshot_id": m})
                with open(self.p("pc", "state-" + pair, "runs", r, "snapshots", m + ".pt"), "wb") as f:
                    f.write(os.urandom(5000))

    def ends(self, pair, counts=None):
        """The pair trains to its end on the PC, and is copied."""
        self.status(pair, 10_002_432 if pair != "control" else 819_200, "done", True)
        self.networks(pair, () if pair == "control" else ("5M", "10M"))
        if counts is not None:
            K.put(self.p("pc", F.CONTROL), {"counts": counts, "control_differences": 0 if counts else 3})
        self.c.copy()

    def after(self, minutes):
        self.c.now = lambda: self.t0 + minutes * MIN
        one = self.c.due_pair()
        return one.wrong() if one else None


def order(new):
    """The pairs one after the other; "again" only on the control's word; a pair whose networks aren't all here isn't over."""
    for counts, pairs in ((True, F.ORDER), (False, F.ORDER + (F.AGAIN,))):
        a = new()
        assert a.c.due_pair().pair == "control" and a.c.pairs() == F.ORDER and a.c.counts() is None
        a.status("control", 409_600)
        a.c.copy()
        assert a.c.due_pair().pair == "control" and not os.path.exists(a.c.of("control").at(F.CONTROL)), "the control's word before its end"
        a.ends("control", counts)
        assert a.c.counts() is counts and a.c.pairs() == pairs and a.c.due_pair().pair == "taught", (a.c.counts(), a.c.due_pair().pair)
        for at, pair in enumerate(pairs[1:], 1):
            assert a.c.due_pair().pair == pair
            names = a.status(pair, 5_100_000)
            a.networks(pair, ("5M",))
            a.c.copy()
            one = a.c.due_pair()
            assert one.pair == pair and all(one.sidecar(r, "5M") for r in names) and one.runs == names and not a.after(40), a.after(40)
            a.status(pair, 10_002_432, "done", True)  # at its end, and its last network hasn't come
            a.c.copy()
            assert a.c.due_pair().pair == pair, "a pair without its last network counted as over"
            a.ends(pair)
            assert (a.c.due_pair().pair if a.c.due_pair() else None) == (pairs[at + 1] if at + 1 < len(pairs) else None)
            assert os.path.exists(a.c.at(pair, "trained", "runs", names[0], "snapshots", "10M.pt")) and not os.path.exists(a.c.at("trained")), "the pairs' files aren't apart"
        assert a.after(600) is None
    # Another pair's folder under this pair's name is refused.
    a = new()
    a.status("control", 409_600)
    os.rename(a.p("pc", "state-control"), a.p("pc", "state-taught"))
    a.ends("control", True)
    try:
        a.c.copy()
        raise AssertionError("another pair's folder was copied")
    except RuntimeError as e:
        assert "is of pair control, not taught" in str(e), e


def ends(new):
    """The time limit and a hung run: one message, and no call to start it again; any other end of the job is the first chain's alarm."""
    for stage, words in (("stopped (hours)", "The time limit has ended the pair taught"), ("stopped (silence)", "A run that hung has ended the pair taught")):
        a = new()
        a.ends("control", True)
        a.status("taught", 7_100_000, stage, job="failed")
        a.c.copy()
        got = a.after(40)
        assert words in got["ended"] and "four-seed5 at 7.1M frames" in got["ended"] and "the pairs after it don't train" in got["ended"] and not {"job", "no-data", "no-copy"} & set(got), got
        assert not {"job", "no-data", "no-copy"} & set(a.after(600)) and a.c.due_pair().pair == "taught", "an alarm of a pair that has ended, or the chain went on past it"
    a = new()
    a.ends("control", True)
    a.status("taught", 7_100_000, "stopped (memory)", job="failed")
    a.c.copy()
    got = a.after(40)
    assert "ended" not in got and "won't start again by itself" in got["job"], got
    a = new()  # the job ended well and a pair never began
    a.ends("control", True)
    K.put(a.p("launch.json"), {"jobs": [{"id": "20261231T010000Z-far-rung-train-aaaaaaaa", "status": "succeeded"}]})
    K.put(a.p("pc", "state-taught", "status.json"), {"t": a.t0, "pair": "taught", "stage": "training", "paused": None, "runs": []})
    a.c.copy()
    assert "no run has begun" in a.after(40)["job"]


def through_the_watch_job(new):
    """The alarms' trial, then the watch job's own passes, which bring the due pair's logs and a network, and the last message when every pair is over."""
    a = new()
    a.c.now = time.time
    me, messages = [sys.executable, F.__file__, a.p("config.json")], a.p("messages.txt")
    K.script(a.p("deliver"), 'if [ "$1" = agents ]; then echo "[]"; else printf "%%s\\n" "$@" >> "%s"; fi\n' % messages)
    env = {**os.environ, "WATCH_CLAUDE": a.p("deliver"), "WATCH_SECURITY": "/usr/bin/false"}
    turn = lambda: subprocess.run([*a.c.watcher(), "tick"], check=True, capture_output=True, timeout=120, env=env)  # noqa: E731
    names = C.settings.SCALES["measure-taught"].names
    K.put(a.p("measured", "status.json"), {"t": a.t0, "pair": "taught", "stage": "done", "paused": None, "runs": [{"run": r, "frames": 245_760, "t": a.t0, "running": False, "done": True, "halted": None} for r in names]})
    trial = lambda: subprocess.run([*me, "trial", a.p("measured")], capture_output=True, text=True)  # noqa: E731
    for before in (None, trial):  # a folder without an alarm counts for nothing
        assert before is None or before().returncode == 1
        p = subprocess.run([*me, "start"], capture_output=True, text=True)
        assert p.returncode and "no alarm has been tried in the last 12 hours" in p.stderr, p
    K.put(a.p("measured", "alarms.jsonl"), [{"t": 1, "text": "four-seed5 died (exit code -9)"}], lines=True)
    p = trial()
    assert p.returncode == 0 and "1 alarms were sent" in p.stdout, p
    turn()
    assert open(messages).read().count("four-seed5 died (exit code -9)") == 1
    tried = C.read(a.c.at("trial.json"))
    C.write(a.c.at("trial.json"), {**tried, "t": tried["t"] - 13 * 3600})
    assert subprocess.run([*me, "start"], capture_output=True).returncode, "an old trial counts"
    C.write(a.c.at("trial.json"), tried)
    a.ends("control", True)
    a.status("taught", 5_100_000)
    a.networks("taught", ("5M",))
    K.put(a.p("pc", "state-taught", "alarms.jsonl"), [{"t": 2, "text": "four-seed6 trains and has written nothing for 10 min"}], lines=True)
    subprocess.run([*me, "start"], check=True, capture_output=True)
    try:
        one = a.c.of("taught")
        turn()
        end = time.time() + 40
        while not (one.job("copy") and one.job("copy")["ended"]):
            assert time.time() < end, open(one.at("chain.log")).read()
            time.sleep(0.2)
        assert one.job("copy")["code"] == 0 and one.sidecar("four-seed5", "5M"), open(one.at("copy.log")).read()
        assert not os.path.exists(one.at("page")) and one.job("along") is None and one.job("publish") is None
        turn()
        turn()
        assert open(messages).read().count("has written nothing for 10 min") == 1, "the PC's alarm of the pair that trains didn't come, or came twice"
        listed = subprocess.run([*a.c.watcher(), "list"], capture_output=True, text=True).stdout
        assert "research-exp-far-rung-chain-stale" in listed and "batsugun" not in listed, listed
        for pair in F.ORDER[1:]:
            a.ends(pair)
        for _ in range(3):
            subprocess.run([*me, "tick"], capture_output=True)
            turn()
        assert open(messages).read().count("Every pair is at its end") == 1, open(messages).read()
        C.write(a.c.at("tick.json"), {"t": time.time() - 21 * MIN})
        C.write(a.c.at("started.json"), {"t": time.time() - 21 * MIN})
        p = subprocess.run([*me, "stale"], capture_output=True, text=True)
        assert p.returncode == 0 and "hasn't come to its end for 21 min" in p.stdout, p
    finally:
        subprocess.run([*me, "stop"], check=True, capture_output=True)
    assert a.c.keeper() is None


def main(watch):
    with open(os.path.join(os.path.dirname(F.HERE), "src", "boss", "scheduler.py"), encoding="utf-8") as f:
        text = f.read()
    assert 'TIME_UP = "hours"' in text and '"stopped (%s)"' in text and 'raise Stop("silence"' in text and set(F.ENDED) == {"stopped (hours)", "stopped (silence)"}, "the ends have other names"
    assert set(F.ORDER) | {F.AGAIN} == set(C.settings.PAIRS) and set(F.ORDER[1:]) | {F.AGAIN} == set(C.settings.TRAINED)
    with open(os.path.join(F.HERE, "pc", "job.sh.in"), encoding="utf-8") as f:
        job = f.read()
    assert "for P in %s; do" % " ".join(F.ORDER) in job and F.AGAIN in job and F.CONTROL in job, "the job on the PC trains the pairs in another order"
    ours = C.TRAINS
    assert C.re.match(ours, "20261231T010000Z-far-rung-train-b7fe6353") and not any(C.re.match(ours, "20261231T010000Z-" + x) for x in ("batsugun-alone-train-b7fe6353", "far-rung-measure-b7fe6353"))
    folder = os.path.join(F.HERE, "pc")
    assert not K.buttons(folder, own="2026-12-31-far-rung") and K.buttons(folder, own="2026-12-28-batsugun-alone"), K.buttons(folder, own="2026-12-31-far-rung")
    root = tempfile.mkdtemp(prefix="far-chain-")
    new = lambda: Case(root, watch)  # noqa: E731
    try:
        order(new)
        print("the pairs in their order, \"again\" only on the control's word, each pair's files apart, another pair's folder refused")
        ends(new)
        print("the time limit and a hung run are one message each, and no call to start again; another end is the job's alarm")
        through_the_watch_job(new)
        print("through watch.py itself: no start before an alarm was tried; the due pair's logs, a network and the PC's alarm come; one message when every pair is over")
    finally:
        shutil.rmtree(root)


if __name__ == "__main__":
    main(os.path.abspath(os.path.expanduser(sys.argv[1])))
