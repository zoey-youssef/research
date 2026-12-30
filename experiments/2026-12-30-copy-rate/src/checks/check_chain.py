"""The order of the steps with made-up readings, to each end that plan.md has; the memory check; when a step that dies is begun again; the news."""

import dataclasses
import json
import os
import sys
import tempfile
import time

KIND = "hand-worked, planted fault"
WHAT = "the order of the steps to every end of the plan, with made-up readings; the memory drawn on; a step that dies goes on while it gets further and ends the run when it doesn't; four copies that don't fit into the memory, trained in pairs; copies on different pictures; the time limit, which fires, holds over a restart and doesn't count a pause; the expected end; the news, an end and a silence reach whoever waits"


FITS = ((10, 3.0), (100, 6.5), (200, 6.51), (300, 6.52), (500, 6.54))
TOO_MUCH = ((100, 6.5), (200, 6.55), (300, 6.6), (400, 6.65), (500, 6.7))


def made_up(chain, child, peaks, order=lambda step: "same"):
    """(the steps done, `do`). Gunhed alone closes 0.89 at 0.0003 and 0.95 at 0.001, three games 0.80 and 0.94. ``peaks``: {a memory step: its memory's course, or None: the guard stops it}."""
    done = []

    def do(step, later_s):
        done.append((step.name, [x[0] for x in step.learners], later_s))
        if step.anew and peaks.get(step.name, FITS) is None:
            raise chain.Over("stopped", ended=child.GUARD)
        alone, shared = {3e-4: 0.89, 1e-3: 0.95}, {3e-4: 0.80, 1e-3: 0.94}
        closed = {k: {"gunhed": alone[r]} if n == "T1" else {"gunbird": 0.8 + 100 * r, "gunhed": shared[r] + 0.001 * step.start, "batsugunsp": 0.93} for k, n, r in step.learners}
        return {"start": step.start, "networks": {k: {"closed": x} for k, x in closed.items()}, "order": {g: order(step) for g in step.games}, "peaks": list(peaks.get(step.name, FITS)), "seconds": 860.0, "updates": step.updates}

    return done, do


def ends(plan, chain, child, marks):
    def go(peaks={}, together=None, **kw):  # noqa: B006
        said, kept = {}, []
        done, do = made_up(chain, child, peaks, **kw)
        return chain.whole(plan.FULL, do, lambda n, t: said.update({n: t}), 7.5, together, kept.append), said, done, kept

    names = lambda done: [d[0] for d in done]  # noqa: E731
    news = ["start-1", "start-2", "start-3"]
    out, said, done, kept = go()
    assert names(done) == ["memory", *news] == list(said) and kept == [True] and out["together"]
    assert all(d[1] == ["T-0.0003", "T1-0.0003", "T-0.001", "T1-0.001"] for d in done) and done[-1][2] == 0 and all(a[2] > b[2] for a, b in zip(done, done[1:]))
    assert (out["read"]["gap_word"], out["read"]["rate_word"]) == (marks.IS_GONE, marks.DOES)
    assert "It goes on" in said["start-1"] and "last start" in said["start-3"] and "by start 0.009, 0.008" in said["start-2"] and "by start" not in said["start-1"]
    assert "1.72 s an update: about 5.7 hours" in said["memory"] and "would reach %.2f GB, of 7.5" % out["memory_gb"] in said["memory"] and 6.54 < out["memory_gb"] < 7.5
    told = chain.told_read(out["read"], out["starts"])
    assert marks.IS_GONE in told and marks.DOES in told and "minus the gap at 0.001 is 0.080, 95% range" in told and "At 0.0003 against the stored copies" in told, told
    json.dumps(chain.dumps(out))

    pairs = ["memory-pairs"] + ["start-%d-%s" % (k, r) for k in (1, 2, 3) for r in ("0.0003", "0.001")]
    for peaks in ({"memory": TOO_MUCH}, {"memory": None}):  # it grows over the limit, or the guard stops it: the same in pairs
        half, said, done, kept = go(peaks)
        assert names(done) == ["memory", *pairs] and list(said) == ["memory", "memory-pairs", *news] and kept == [False] and not half["together"]
        assert half["read"] == out["read"] and half["starts"] == out["starts"] and done[-1][2] == 0
    assert "the guard stopped it" in said["memory"] and "about 11.5 hours" in said["memory-pairs"]
    assert names(go(together=False)[2]) == pairs and names(go(together=True)[2])[:2] == ["memory", "start-1"]  # after a restart

    def late(at, peaks={}):  # noqa: B006
        done, do = made_up(chain, child, peaks)

        def until(step, later_s):
            if step.name == at:
                raise chain.Late("the time is over")
            return do(step, later_s)

        return chain.whole(plan.FULL, until, lambda n, t: None, 7.5)

    for at, peaks, n in (("start-3", {}, 2), ("start-2", {}, 1), ("start-3-0.001", {"memory": None}, 2)):  # the last: half a start doesn't count
        cut = late(at, peaks)
        assert all(sorted(x) == list(range(1, n + 1)) for x in cut["starts"].values()) and len(cut["starts"]) == 4
        assert "The time is over. Only %d of 3 starts are finished" % n in chain.told_out(cut) and cut["read"]["gap_word"] == marks.IS_GONE
    assert out["late"] is None and "Only" not in chain.told_out(out)

    def refused(word, f):
        try:
            f()
        except chain.Over as e:
            assert word in str(e) and not e.by_hand, e
            return
        raise AssertionError("went on, though: %s" % word)

    refused("not even a pair", lambda: go({"memory": None, "memory-pairs": TOO_MUCH}))
    refused("not even a pair", lambda: go({"memory": TOO_MUCH, "memory-pairs": None}))
    refused("other pictures", lambda: go({"memory": None}, order=lambda step: step.name))

    def crashes(step, later_s):
        raise chain.Over("crashed", ended=1)

    refused("time is over", lambda: late("start-1"))
    refused("time is over", lambda: late("start-1-0.001", {"memory": None}))
    refused("time is over", lambda: late("memory"))
    refused("crashed", lambda: chain.whole(plan.FULL, crashes, lambda n, t: None, 7.5))  # a crash isn't a lack of memory


def memory(plan, chain):
    """What the memory check says of made-up and real readings, against the guard's 7.5 GB."""
    looks = range(0, 501, 50)
    say = lambda f: chain.grown([(u, f(u)) for u in looks], plan.FULL)  # noqa: E731
    near = lambda a, b: abs(a - b) < 1e-9  # noqa: E731
    assert near(say(lambda u: 2.7 if u < 50 else 6.7), 6.7)
    for at in looks[3:]:  # one rise, whenever it comes, is not drawn on
        assert near(say(lambda u, at=at: 6.74 + 0.1 * (u >= at)), 6.84), at
    assert near(say(lambda u: 6.5 + 0.0005 * u), 6.75 + 0.0005 * 3500) and say(lambda u: 6.7 + 0.00021 * u) > 7.5  # steady growth is, in full
    assert say(lambda u: 6.7 + 0.00005 * u) < 7.5 and say(lambda u: 6.5 + 0.1 * (u // 100)) > 7.5  # slow growth; and in steps
    assert say(lambda u: 7.6) > 7.5
    small = dataclasses.replace(plan.FULL, updates=24, memory=10)  # the rehearsal of 2026-12-30 on the Mac, and its speed test
    assert 6.9 < chain.grown([(0, 2.748), (2, 6.371), (4, 6.536), (6, 6.625), (8, 6.675), (10, 6.675)], small) < 7.1
    for bad in ([(100, 6.0), (500, 6.1)], [(u, 6.0) for u in (100, 200, 300, 200, 300)]):
        try:
            chain.grown(bad, plan.FULL)
        except ValueError:
            continue
        raise AssertionError("judged by %s" % bad)


STEP = """
import json, os, signal, sys, time
job = json.load(open(sys.argv[1])); n = os.path.join(os.path.dirname(job["out"]), "n"); os.makedirs(os.path.dirname(n), exist_ok=True)
k = int(open(n).read()) if os.path.exists(n) else 0; open(n, "w").write(str(k + 1))
plan = job["plan"]
what = plan[min(k, len(plan) - 1)]
if what in ("further", "done"):
    with open(os.path.join(os.path.dirname(job["out"]), "state.pt"), "w") as f: f.write("x" * k)
    os.utime(f.name, ns=(k + 1, k + 1))
if what == "done": json.dump({"binding": job["binding"], "peaks": []}, open(job["out"], "w"))
if what in ("late", "deaf"):  # it runs until it is told to leave; the deaf one doesn't hear it
    signal.signal(signal.SIGTERM, (lambda *a: sys.exit(10)) if what == "late" else signal.SIG_IGN)
    open(os.path.join(os.path.dirname(n), "ready"), "w").close()
    while True: time.sleep(0.05)
sys.exit({"further": 3, "full": 3, "stuck": 1, "done": 0, "nan": 5}[what])
"""
"""A step's process that ends as the job says, the k-th time as its k-th word."""


def dies(plan, chain, folder):
    script = os.path.join(folder, "step.py")
    with open(script, "w", encoding="utf-8") as f:
        f.write(STEP)

    (start, *_), check = plan.start_steps(plan.SMOKE, 1), plan.memory_step(plan.SMOKE)

    def runner(name, words, binding=1, **kw):
        base = os.path.join(folder, name)
        os.makedirs(base, exist_ok=True)
        return chain.Runner(base, os.path.join(base, "run"), os.path.join(base, "data"), {"binding": {"inputs": binding}, "plan": words}, [sys.executable, "-I", script], lambda m: None, **kw)

    def go(name, words, binding=1, step=start, r=None):
        r = r or runner(name, words, binding)
        try:
            r.do(step)
            how = "done"
        except chain.Over as e:
            how = "%s (%s)" % (e, type(e).__name__ if e.ended is None else e.ended)
        r.lock.close()
        try:
            with open(r.at("steps", step.name, "n")) as f:
                return how, int(f.read())
        except FileNotFoundError:
            return how, 0

    assert go("a", ["further"] * 5 + ["stuck", "stuck", "further", "stuck", "stuck", "done"]) == ("done", 11)
    how, n = go("b", ["further", "stuck"])
    assert "without getting further" in how and n == 4, (how, n)
    how, n = go("d", ["full"])
    assert how.endswith("(3)") and n == 3
    how, n = go("e", ["full"], step=check)
    assert how.endswith("(3)") and n == 1  # the memory check isn't tried again: `chain.fits` goes over to pairs
    how, n = go("c", ["nan"])
    assert "exit code 5" in how and n == 1
    assert go("a", ["stuck"]) == ("done", 11)  # it isn't done again
    how, n = go("a", ["stuck"], binding=2)
    assert "other code" in how and n == 11
    limits(chain, runner, go, start)


def limits(chain, runner, go, start):
    """The time limit, with real processes: it fires, also on one that doesn't hear; it holds over a restart; a pause doesn't count."""
    r = runner("late", ["late"], limit_s=1.5)
    how, n = go("late", None, r=r)
    assert "time limit" in how and how.endswith("(Late)") and n == 1 and 1.5 <= r.spent < 20, (how, n, r.spent)
    r = runner("late", ["done"], limit_s=1.5)  # the same command again
    assert r.spent >= 1.5 and "time limit" in go("late", None, r=r)[0]
    assert go("late", None, r=runner("late", ["done", "done"], limit_s=60.0)) == ("done", 2)
    assert go("late", None, r=runner("late", ["done"], limit_s=0.001)) == ("done", 2)  # what is finished counts, whatever the time
    was, chain.GRACE_S = chain.GRACE_S, 1.0
    try:
        how, n = go("deaf", None, r=runner("deaf", ["deaf"], limit_s=1.5))
    finally:
        chain.GRACE_S = was
    assert "time limit" in how and n == 1, (how, n)

    r, began = runner("paused", ["done"], limit_s=1.5), time.monotonic()
    with open(r.halt_file, "w") as f:
        f.write(chain.PAUSE)
    r.waited = lambda: os.path.exists(r.halt_file) and time.monotonic() - began > 2.5 and os.remove(r.halt_file)
    assert go("paused", None, r=r) == ("done", 1) and time.monotonic() - began > 2.5 and r.spent < 1.5, r.spent


def news(folder):
    from copying import news as N

    at = lambda *p: os.path.join(folder, *p)  # noqa: E731
    os.makedirs(at("news"))
    assert N.news(folder, "start-1") is None
    open(at("beat"), "w").close()
    now = time.time()
    assert N.news(folder, "end", now + 60 * 19) is None and "ALARM" in N.news(folder, "end", now + 60 * 21) and N.news(folder, "start-1", now + 60 * 21) is None
    with open(at("over.json"), "w") as f:
        json.dump({"why": "x"}, f)
    assert "over: x" in N.news(folder, "end", now + 60 * 21) and N.news(folder, "start-1") is None
    with open(at("news", "start-1.txt"), "w") as f:
        f.write("0.8\n")
    assert N.news(folder, "start-1") == "0.8"


def run(smoke):
    from copying import chain, child, marks, plan

    ends(plan, chain, child, marks)
    memory(plan, chain)
    (step,) = plan.start_steps(plan.FULL, 2)
    each = (step.seconds() - 60) / 4000
    assert abs(child.end_of(step, 1000, 2 * each, 5000, 100.0) - (100 + 3000 * 2 * each + 10000)) < 1e-6
    with tempfile.TemporaryDirectory() as folder:
        dies(plan, chain, folder)
        os.makedirs(os.path.join(folder, "news-of"))
        news(os.path.join(folder, "news-of"))
    return "15 ends, 8 ways to die, the time limit"
