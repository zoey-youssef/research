"""The order of the steps with made-up readings, to each end that plan.md has; the memory check; when a step that dies is begun again; the news."""

import dataclasses
import json
import os
import sys
import tempfile
import time

KIND = "hand-worked, planted fault"
WHAT = "the order of the steps to every end of the plan, with made-up readings; the memory drawn on; a step that dies goes on while it gets further and ends the run when it doesn't; a trial on other pictures than the stored one; the expected end; the news, an end and a silence reach whoever waits"


def made_up(gap, *, new=0.95, peaks=((10, 3.0), (100, 6.5), (200, 6.51), (300, 6.52), (500, 6.54)), order="stored"):
    """(the steps done, `do`): Gunhed alone at 0.90, and three games ``gap``(start) behind it. ``new``: the trial's."""
    done = []

    def do(step, later_s):
        done.append((step.name, [r for _, _, r in step.learners], later_s))
        at = 0.9 + 0.01 * (step.start % 2)
        x = {"T": {"gunbird": 0.8, "gunhed": None if step.trial else at - gap(step.start), "batsugunsp": 0.93}, "T1": {"gunhed": at}, "0.003": None if new is None else {"gunhed": new}}
        return {"start": step.start, "networks": {label: {"closed": x[label]} for label, _, _ in step.learners}, "order": {g: order for g in step.games}, "peaks": list(peaks)}

    return done, do


def ends(plan, chain, marks):
    def go(gap, **kw):
        said = {}
        done, do = made_up(gap, **kw)
        return chain.whole(plan.FULL, do, lambda n, t: said.update({n: t}), 7.5, "stored"), said, done

    names = lambda done: [d[0] for d in done]  # noqa: E731
    all_of = ["memory", "trial", "start-1", "start-2", "start-3"]
    for gap, outcome in ((0.092, marks.IS_BACK), (0.06, marks.OPEN), (0.02, marks.IS_GONE)):
        out, said, done = go(lambda k, gap=gap: gap)
        assert names(done) == all_of and set(said) == set(all_of) and out["read"]["outcome"] == outcome and not out["stopped"], out
        assert [d[1] for d in done[1:]] == [[3e-3]] + [[3e-3, 3e-3]] * 3 and done[-1][2] == 0 and all(a[2] > b[2] for a, b in zip(done, done[1:]))
        assert "%.3f behind" % gap in said["start-3"] and outcome in chain.told_read(out["read"])
    assert "It goes on" in said["start-1"] and "last start" in said["start-3"] and "by start" in said["start-2"] and "by start" not in said["start-1"]
    json.dumps(chain.dumps(out))
    for new in (0.91, None):  # not better enough, and without finite numbers: the stored rate
        out, said, done = go(lambda k: 0.0, new=new)
        assert done[2][1] == [1e-3, 1e-3] and "trained at 0.001" in said["trial"] and out["trial"]["new"] == new
    for gap, outcome in ((0.17, marks.IS_BACK), (-0.04, marks.IS_GONE)):
        out, said, done = go(lambda k, gap=gap: gap)
        assert names(done) == all_of[:3] and out["stopped"] and out["read"]["outcome"] == outcome and "the run stops" in said["start-1"] and out["read"]["gap"]["low"] is None
        chain.told_read(out["read"])
    out, _, done = go(lambda k: 0.17 if k > 1 else 0.1)  # only after the first
    assert names(done) == all_of

    def refused(word, f):
        try:
            f()
        except chain.Over as e:
            assert word in str(e) and not e.by_hand, e
            return
        raise AssertionError("went on, though: %s" % word)

    refused("memory", lambda: go(lambda k: 0.05, peaks=((100, 6.5), (200, 6.55), (300, 6.6), (400, 6.65), (500, 6.7))))
    refused("other pictures", lambda: go(lambda k: 0.05, order="others"))
    assert chain.whole(plan.FULL, made_up(lambda k: 0.05, order="others")[1], lambda n, t: None, 7.5)["read"]  # a rehearsal has pictures of its own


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
import json, os, sys
job = json.load(open(sys.argv[1])); n = os.path.join(os.path.dirname(job["out"]), "n"); os.makedirs(os.path.dirname(n), exist_ok=True)
k = int(open(n).read()) if os.path.exists(n) else 0; open(n, "w").write(str(k + 1))
plan = job["plan"]
what = plan[min(k, len(plan) - 1)]
if what in ("further", "done"):
    with open(os.path.join(os.path.dirname(job["out"]), "state.pt"), "w") as f: f.write("x" * k)
    os.utime(f.name, ns=(k + 1, k + 1))
if what == "done": json.dump({"binding": job["binding"], "peaks": []}, open(job["out"], "w"))
sys.exit({"further": 3, "stuck": 1, "done": 0, "nan": 5}[what])
"""
"""A step's process that ends as the job says, the k-th time as its k-th word."""


def dies(plan, chain, folder):
    script = os.path.join(folder, "step.py")
    with open(script, "w", encoding="utf-8") as f:
        f.write(STEP)

    def go(name, words, binding=1):
        base = os.path.join(folder, name)
        os.makedirs(base, exist_ok=True)
        r = chain.Runner(base, os.path.join(base, "run"), os.path.join(base, "data"), {"binding": {"inputs": binding}, "plan": words}, [sys.executable, "-I", script], lambda m: None)
        try:
            r.do(plan.memory_step(plan.SMOKE))
            how = "done"
        except chain.Over as e:
            how = str(e)
        r.lock.close()
        with open(os.path.join(base, "run", "steps", "memory", "n")) as f:
            return how, int(f.read())

    assert go("a", ["further"] * 5 + ["stuck", "stuck", "further", "stuck", "stuck", "done"]) == ("done", 11)
    how, n = go("b", ["further", "stuck"])
    assert "without getting further" in how and n == 4, (how, n)
    how, n = go("c", ["nan"])
    assert "exit code 5" in how and n == 1
    assert go("a", ["stuck"]) == ("done", 11)  # it isn't done again
    how, n = go("a", ["stuck"], binding=2)
    assert "other code" in how and n == 11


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

    ends(plan, chain, marks)
    memory(plan, chain)
    step = plan.start_step(plan.FULL, 2, ("T", "C"), {"today": 3e-4, "squares": 3e-4})
    each = (step.seconds() - 60) / 4000
    assert abs(child.end_of(step, 1000, 2 * each, 5000, 100.0) - (100 + 3000 * 2 * each + 10000)) < 1e-6
    with tempfile.TemporaryDirectory() as folder:
        dies(plan, chain, folder)
        os.makedirs(os.path.join(folder, "news-of"))
        news(os.path.join(folder, "news-of"))
    return "8 ends, 6 ways to die"
