#!/usr/bin/env python3
"""This run's chain: `python3 check_family_chain.py <watch.py's path>`. The first run's own check, each alarm on a case where it must speak and one where it mustn't, runs in its experiment
(2026-12-28-batsugun-alone/chain/check_chain.py); here is what this chain adds: the 24 steps in their order, a look that reads neither, an early yes that is noted, the stops with their message, the break
after 10M, going on from the kept states to 20M and to a later end, the two ends that nobody starts again, and the watch job's own passes. The PC is a folder here; the watch job's file and the processes are
real. Under a minute."""

import os
import shutil
import subprocess
import sys
import tempfile
import time

import family_chain as F
import check_chain as K  # noqa: E402  the first run's helpers

C, M, MIN = F.chain, K.M, K.MIN


class Case:
    """A chain with its PC, a folder."""

    def __init__(self, root, watch):
        self.root = tempfile.mkdtemp(dir=root)
        p = self.p = lambda *x: os.path.join(self.root, *x)  # noqa: E731
        K.script(p("ssh"), 'shift\n[ "$1" = certutil ] && { echo "SHA256 hash of $3:"; shasum -a 256 "$3" | cut -d" " -f1; echo "CertUtil: done"; exit; }\nexec "$@"\n')
        K.put(p("launch.json"), {"jobs": [{"id": JOB, "status": "running"}]})
        K.put(p("config.json"), {"dir": p("chain"), "host": "pc", "runs": p("pc"), "ssh": [p("ssh")], "job": None, "launch": ["cat", p("launch.json")], "watch": watch, "watch_file": p("watches.json"), "awake": ["sleep", "600"], "games": p("games")})
        self.c, self.t0 = F.Family(p("config.json")), time.time()
        self.c.now = lambda: self.t0

    def status(self, pair, frames, stage="training", done=False, job="running", halted=None):
        names = C.settings.PAIRS[pair].names
        rows = [{"run": r, "frames": frames, "until": None, "t": self.t0, "sps": 850.0, "running": stage == "training", "done": done, "halted": halted} for r in names]
        K.put(self.p("pc", "state-" + pair, "status.json"), {"t": self.t0, "pair": pair, "stage": stage, "paused": None, "worked_min": 5, "gpu_gb": 6.0, "runs": rows})
        K.put(self.p("launch.json"), {"jobs": [{"id": JOB, "status": job}]})
        return list(names)

    def networks(self, pair, marks):
        for r in C.settings.PAIRS[pair].names:
            for m in marks:
                K.put(self.p("pc", "state-" + pair, "runs", r, "snapshots", m + ".json"), {"file": m + ".pt", "snapshot_id": m})
                with open(self.p("pc", "state-" + pair, "runs", r, "snapshots", m + ".pt"), "wb") as f:
                    f.write(os.urandom(5000))

    def ends(self, pair, end):
        """The pair trains to the pass's end on the PC, and is copied."""
        self.status(pair, F.reach(end), "done", True)
        self.networks(pair, [C.settings.mark_name(m) for m in C.settings.FULL.marks(0, F.reach(end))])
        self.c.copy()

    def decides(self, end, **found):
        K.put(self.p("pc", F.DECIDED % end), {"end": end, "stop": None, "note": None, **found})

    def after(self, minutes):
        self.c.now = lambda: self.t0 + minutes * MIN
        one = self.c.due_pair()
        return one.wrong() if one else None

    def said(self):
        """The messages that went out, by their key."""
        folder = self.c.at("alarms")
        return {f.split("-alarm-")[1].rsplit("-", 1)[0]: C.read(os.path.join(folder, f)) for f in sorted(os.listdir(folder))} if os.path.isdir(folder) else {}


JOB = "20261231T010000Z-family-psikyo-train-aaaaaaaa"
FIVE, TEN, TWENTY = F.FIRST, F.BREAK, F.LAST


def at(a):
    one = a.c.due_pair()
    return (one.end, one.pair) if one else None


def order(new):
    """The 24 steps, a look that reads neither, the break, and on to 20M and past it."""
    a = new()
    a.c.send = lambda key, text: bool(K.put(a.c.at("alarms", "x-alarm-%s-1.txt" % key), text) or True)
    assert a.c.end() == TEN and a.c.steps() == [(e, p) for e in (FIVE, TEN) for p in F.ORDER] and at(a) == (FIVE, "pair1")
    for k, pair in enumerate(F.ORDER):
        assert at(a) == (FIVE, pair)
        names = a.status(pair, 3_100_000)
        a.c.copy()
        assert at(a) == (FIVE, pair) and a.c.due_pair().runs == names and not a.after(40), a.after(40)
        a.status(pair, F.reach(FIVE), "done", True)  # at the pass's end, and its network hasn't come
        a.c.copy()
        assert at(a) == (FIVE, pair), "a pair without its network counted as at the pass's end"
        a.ends(pair, FIVE)
        assert at(a) == ((FIVE, F.ORDER[k + 1]) if k < 7 else (TEN, "pair1")) and a.c.decided(FIVE) is None
        assert os.path.exists(a.c.at(pair, "trained", "runs", names[0], "snapshots", "5M.pt")) and not os.path.exists(a.c.at("trained")), "the pairs' files aren't apart"
    a.decides(FIVE)  # neither: no message, and the chain is at the second pass
    a.c.fetch_decided()
    a.c.tell()
    assert a.c.decided(FIVE) == {"end": FIVE, "stop": None, "note": None} and a.said() == {} and at(a) == (TEN, "pair1")
    try:
        a.c.go(TWENTY)
        raise AssertionError("it went on to 20M before every pair was at 10M")
    except SystemExit as e:
        assert "not every pair is at 10000000 frames" in str(e)
    for pair in F.ORDER:
        assert at(a) == (TEN, pair)
        a.status(pair, 7_100_000)  # training again, past the first pass
        a.c.copy()
        got = a.after(40)
        assert at(a) == (TEN, pair) and not got, (at(a), pair, got)
        a.ends(pair, TEN)
    assert at(a) is None and a.after(600) is None, "after 10M the chain waits for Zoey's decision, without an alarm"
    a.decides(TEN, note="the break for Zoey's decision: made up. By the plan's marks: unclear. The advice, fixed before any number: go on.")
    for _ in range(2):
        a.c.fetch_decided()
        a.c.tell()
    said = a.said()
    assert list(said) == ["decided-%d" % TEN] and "Every pair is at 10M frames" in said["decided-%d" % TEN] and "The advice, fixed before any number: go on." in said["decided-%d" % TEN] and "Zoey decides" in said["decided-%d" % TEN], said
    # On, to 20M and then to a later end: from the kept states, by the same steps, with no other setting.
    for bad in (TEN, 7 * M, 12 * M, 85 * M):
        try:
            a.c.go(bad)
            raise AssertionError("it went on to %d" % bad)
        except SystemExit:
            pass
    for end, before in ((TWENTY, TEN), (40 * M, TWENTY)):
        assert a.c.go(end) == 0 and a.c.end() == end and F.passes(end) == (FIVE, TEN, end) and at(a) == (end, "pair1")
        one = a.c.due_pair()
        assert one.scale.ends_at == end and one.scale.marks(F.reach(before), end) == list(range(before + 5 * M, end + 1, 5 * M)), "the states kept on the way don't follow from the end"
        for pair in F.ORDER:
            assert at(a) == (end, pair)
            a.status(pair, F.reach(end), "done", True)
            a.networks(pair, [C.settings.mark_name(m) for m in C.settings.FULL.marks(0, F.reach(end) - 5 * M)])  # the last one hasn't come
            a.c.copy()
            assert at(a) == (end, pair)
            a.ends(pair, end)
        assert at(a) is None
        a.decides(end)
        a.c.fetch_decided()
        a.c.tell()
        assert "Every pair is at %dM frames" % (end // M) in a.said()["decided-%d" % end]
    assert len(a.said()) == 3
    # Another pair's folder under this pair's name is refused.
    a = new()
    a.status("pair2", 409_600)
    os.rename(a.p("pc", "state-pair2"), a.p("pc", "state-pair1"))
    try:
        a.c.copy()
        raise AssertionError("another pair's folder was copied")
    except RuntimeError as e:
        assert "is of pair pair2, not pair1" in str(e), e


def decisions(new):
    """After the first pass: an early yes is noted and the chain goes on; an early harm and a failed game check stop it with a message, the states stay, and it can go on later."""
    for found, key_words, goes_on in (
        ({"note": "an early yes, which stops nothing: at 3M to 5M frames the sources lose 20% fewer ships"}, "an early yes, which stops nothing", True),
        ({"stop": "an early harm: at 3M to 5M frames the sources lose -20% fewer ships"}, "has stopped itself after the pass to 5M frames: an early harm", False),
        ({"stop": "the agents from nothing aren't learning the game: they lose 4.00 ships a minute"}, "has stopped itself after the pass to 5M frames: the agents from nothing aren't learning", False),
    ):
        a = new()
        a.c.send = lambda key, text, a=a: bool(K.put(a.c.at("alarms", "x-alarm-%s-1.txt" % key), text) or True)
        for pair in F.ORDER:
            a.ends(pair, FIVE)
        a.decides(FIVE, **found)
        K.put(a.p("launch.json"), {"jobs": [{"id": JOB, "status": "running" if goes_on else "failed"}]})
        for _ in range(2):
            a.c.fetch_decided()
            a.c.tell()
        said = a.said()
        assert list(said) == ["decided-%d" % FIVE] and key_words in said["decided-%d" % FIVE], said
        if goes_on:
            assert at(a) == (TEN, "pair1") and "The job goes on." in said["decided-%d" % FIVE]
        else:
            assert at(a) is None and a.after(600) is None and "Every state is kept" in said["decided-%d" % FIVE], "a job that stopped itself is alarmed about, or followed further"
            assert all(os.path.exists(a.c.at(p, "trained", "runs", C.settings.PAIRS[p].names[0], "snapshots", "5M.pt")) for p in F.ORDER)
            assert a.c.go(TEN, dry=True) == 0 and at(a) is None and not os.path.exists(a.c.at(F.WENT_ON)), "asking whether it could go on wrote something"
            for bad in (TWENTY, FIVE):  # a later decision to go on: only to the break, and the stop stays on record
                try:
                    a.c.go(bad)
                    raise AssertionError("after a stop the chain went on to %d" % bad)
                except SystemExit as e:
                    assert "only `go 10M`" in str(e), e
            assert at(a) is None and a.c.go(TEN) == 0 and at(a) == (TEN, "pair1") and a.c.stopped() is None and a.c.end() == TEN and a.c.decided(FIVE)["stop"] == found["stop"]
            a.c.tell()
            assert list(a.said()) == ["decided-%d" % FIVE], "the stop was told again after going on"
            try:
                a.c.go(TEN)
                raise AssertionError("`go 10M` was taken twice")
            except SystemExit:
                pass


def began_otherwise(new):
    """After the stop "a run didn't begin as the plan has it" nothing goes on: the job on the PC and the chain both refuse, by the words that `boss.answer` writes."""
    here = os.path.dirname(os.path.abspath(__file__))
    answer = open(os.path.join(os.path.dirname(here), "src", "boss", "answer.py"), encoding="utf-8").read()
    job = open(os.path.join(here, "pc", "job.sh.in"), encoding="utf-8").read()
    assert 'BEGAN = "%s"' % F.BEGAN in answer and '"%s: %s" % (BEGAN' in answer and F.BEGAN in job, "the stop's words differ between the answer, the chain and the job"
    a = new()
    a.c.send = lambda key, text, a=a: bool(K.put(a.c.at("alarms", "x-alarm-%s-1.txt" % key), text) or True)
    for pair in F.ORDER:
        a.ends(pair, FIVE)
    a.decides(FIVE, stop=F.BEGAN + ": four-seed11 began from nothing")
    a.c.fetch_decided()
    for end, dry in ((TEN, True), (TEN, False), (TWENTY, False)):
        try:
            a.c.go(end, dry=dry)
            raise AssertionError("the chain went on after a start that wasn't the plan's")
        except SystemExit as e:
            assert "no pass gets over that" in str(e), e
    assert at(a) is None and not os.path.exists(a.c.at(F.WENT_ON))


def ends(new):
    """The time limit and a hung run: one message, and no call to start it again; any other end of the job is the first chain's alarm."""
    for stage, words in (("stopped (hours)", "The time limit has ended the pair pair1"), ("stopped (silence)", "A run that hung has ended the pair pair1")):
        a = new()
        a.status("pair1", 7_100_000, stage, job="failed")
        a.c.copy()
        got = a.after(40)
        assert words in got["ended"] and "four-seed11 at 7.1M frames" in got["ended"] and "the pairs after it don't train" in got["ended"] and not {"job", "no-data", "no-copy"} & set(got), got
        assert not {"job", "no-data", "no-copy"} & set(a.after(600)) and a.c.due_pair().pair == "pair1", "an alarm of a pair that has ended, or the chain went on past it"
    a = new()
    a.status("pair1", 7_100_000, "stopped (memory)", job="failed")
    a.c.copy()
    got = a.after(40)
    assert "ended" not in got and "won't start again by itself" in got["job"], got
    a = new()  # the job ended well and a pair never began
    K.put(a.p("launch.json"), {"jobs": [{"id": JOB, "status": "succeeded"}]})
    K.put(a.p("pc", "state-pair1", "status.json"), {"t": a.t0, "pair": "pair1", "stage": "training", "paused": None, "runs": []})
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
    names = C.settings.SCALES["measure-pair1"].names
    K.put(a.p("measured", "status.json"), {"t": a.t0, "pair": "pair1", "stage": "done", "paused": None, "runs": [{"run": r, "frames": 245_760, "t": a.t0, "running": False, "done": True, "halted": None} for r in names]})
    trial = lambda: subprocess.run([*me, "trial", a.p("measured")], capture_output=True, text=True)  # noqa: E731
    for before in (None, trial):  # a folder without an alarm counts for nothing
        assert before is None or before().returncode == 1
        p = subprocess.run([*me, "start"], capture_output=True, text=True)
        assert p.returncode and "no alarm has been tried in the last 12 hours" in p.stderr, p
    K.put(a.p("measured", "alarms.jsonl"), [{"t": 1, "text": "four-seed11 died (exit code -9)"}], lines=True)
    p = trial()
    assert p.returncode == 0 and "1 alarms were sent" in p.stdout, p
    turn()
    assert open(messages).read().count("four-seed11 died (exit code -9)") == 1
    tried = C.read(a.c.at("trial.json"))
    C.write(a.c.at("trial.json"), {**tried, "t": tried["t"] - 13 * 3600})
    assert subprocess.run([*me, "start"], capture_output=True).returncode, "an old trial counts"
    C.write(a.c.at("trial.json"), tried)
    for pair in F.ORDER:  # the first pass is over, its look read neither, and the first pair trains again
        a.ends(pair, FIVE)
    a.decides(FIVE)
    a.status("pair1", 7_100_000)
    K.put(a.p("pc", "state-pair1", "alarms.jsonl"), [{"t": 2, "text": "four-seed21 trains and has written nothing for 10 min"}], lines=True)
    subprocess.run([*me, "start"], check=True, capture_output=True)
    try:
        one = a.c.of("pair1", TEN)
        turn()
        end = time.time() + 40
        while not (one.job("copy") and one.job("copy")["ended"]):
            assert time.time() < end, open(one.at("chain.log")).read()
            time.sleep(0.2)
        assert one.job("copy")["code"] == 0 and one.sidecar("four-seed21", "5M") and a.c.decided(FIVE) is not None, open(one.at("copy.log")).read()
        assert not os.path.exists(one.at("page")) and one.job("along") is None and one.job("publish") is None
        turn()
        turn()
        assert open(messages).read().count("has written nothing for 10 min") == 1, "the PC's alarm of the pair that trains didn't come, or came twice"
        listed = subprocess.run([*a.c.watcher(), "list"], capture_output=True, text=True).stdout
        assert "research-exp-family-psikyo-chain-stale" in listed and "batsugun" not in listed, listed
        for pair in F.ORDER:
            a.ends(pair, TEN)
        a.decides(TEN, note="made up.")
        for _ in range(3):
            subprocess.run([*me, "tick"], capture_output=True)
            turn()
        assert open(messages).read().count("Every pair is at 10M frames") == 1, open(messages).read()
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
    assert F.ORDER == tuple(C.settings.PAIRS) and len(F.ORDER) * len(C.settings.PASSES) == 24 and (FIVE, TEN, TWENTY) == (5 * M, 10 * M, 20 * M)
    with open(os.path.join(F.HERE, "pc", "job.sh.in"), encoding="utf-8") as f:
        job = f.read()
    with open(os.path.join(os.path.dirname(F.HERE), "src", "boss", "answer.py"), encoding="utf-8") as f:
        answer = f.read()
    assert 'PAIRS="%s"' % " ".join(F.ORDER) in job and "pass %d; S=$?" % FIVE in job and "pass %d; S=$?" % TEN in job and '[ "$S" = 31 ]' in job and "STOP_EXIT, BREAK_EXIT = 30, 31" in answer, "the job on the PC has another order, or other exit codes"
    assert "decided-$1.json" not in job and 'decided-%d.json' % TEN in job and F.DECIDED == "decided-%d.json" and '"decided-%d.json" % args.end' in open(os.path.join(os.path.dirname(F.HERE), "src", "main.py"), encoding="utf-8").read()
    from boss import start

    assert all('take %s "$' % k in job and "/runs/%s/snapshots/%s" % (n.run, n.file) in job for k, n in start.SOURCES.items()) and job.count("\ntake ") == 8, "the job doesn't take the eight sources' files"
    ours = C.TRAINS
    assert C.re.match(ours, "20261231T010000Z-family-psikyo-train-b7fe6353") and C.re.match(ours, "20261231T010000Z-family-psikyo-on-b7fe6353") and not any(C.re.match(ours, "20261231T010000Z-" + x) for x in ("far-rung-train-b7fe6353", "family-psikyo-measure-b7fe6353"))
    folder = os.path.join(F.HERE, "pc")
    assert not K.buttons(folder, own="2026-12-31-family-psikyo") and K.buttons(folder, own="2026-12-28-batsugun-alone"), K.buttons(folder, own="2026-12-31-family-psikyo")
    root = tempfile.mkdtemp(prefix="family-chain-")
    new = lambda: Case(root, watch)  # noqa: E731
    try:
        order(new)
        print("the 24 steps in their order, each pair's files apart; a look that reads neither says nothing; the break after 10M, once; on to 20M and to a later end from the kept states; another pair's folder refused")
        decisions(new)
        began_otherwise(new)
        print("an early yes is noted and the chain goes on; an early harm and agents that aren't learning stop it with one message, the states stay, and it can go on later")
        ends(new)
        print("the time limit and a hung run are one message each, and no call to start again; another end is the job's alarm")
        through_the_watch_job(new)
        print("through watch.py itself: no start before an alarm was tried; the due pair's logs, a network and the PC's alarm come; one message at the break after 10M")
    finally:
        shutil.rmtree(root)


if __name__ == "__main__":
    main(os.path.abspath(os.path.expanduser(sys.argv[1])))
