"""The order of the steps with made-up readings, to each end that plan.md has; the memory check; when a step that dies is begun again; the news."""

import dataclasses
import json
import os
import sys
import tempfile
import time

KIND = "hand-worked, planted fault"
WHAT = "the order of the steps to every end of the plan, with made-up readings; the memory drawn on; a step that dies goes on while it gets further and ends the run when it doesn't; other pictures in one start; the expected end; the news, an end and a silence reach whoever waits"


def made_up(plan, lead, *, trial=None, peaks=((10, 3.0), (100, 6.5), (200, 6.51), (300, 6.52), (500, 6.54)), other=None):
    """(the steps done, `do`): Gunhed 0.80 with today's network, and ``lead``(start) more with the transformer."""
    done = []

    def do(step, later_s):
        done.append((step.name, [n for n, _, _ in step.learners], [r for _, _, r in step.learners], later_s))
        nets = {}
        for label, n, r in step.learners:
            x = {"gunbird": 0.8, "gunhed": 0.8 + 0.01 * (step.start % 2), "batsugunsp": 0.9}
            if step.trial:
                x["gunhed"] = (trial or {}).get((n, r), 0.7)
            elif n == plan.C:
                x["gunhed"] += lead(step.start)
            elif n == plan.T1:
                x["gunhed"] = 0.9
            nets[label] = {"closed": None if x["gunhed"] is None else {g: x[g] for g in plan.NETWORKS[n].games}}
        order = {g: "%d" % step.start for g in step.games}
        if other == step.name:
            order["gunhed"] = "others"
        return {"start": step.start, "networks": nets, "order": order, "wrong_token": {plan.C: {"both": {"gunhed": {"gunbird": 0.7}}}} if step.name.startswith("start") else {}, "peaks": list(peaks)}

    return done, do


def ends(plan, chain, marks):
    def go(lead, **kw):
        said = {}
        done, do = made_up(plan, lead, **kw)
        return chain.whole(plan.FULL, do, lambda n, t: said.update({n: t}), 7.5), said, done

    begin = ["memory", "trial-today", "trial-squares"]
    names = lambda done: [d[0] for d in done]  # noqa: E731
    out, said, done = go(lambda k: 0.05)
    assert names(done) == begin + ["start-%d" % k for k in range(1, 7)] and out["read"]["outcome"] == marks.GAIN and set(said) == {"memory", "trial", *("start-%d" % k for k in range(1, 7))}
    assert [d[1] for d in done[3:]] == [["T", "C", "T1"]] + [["T", "C"]] * 5 and done[-1][3] == 0 and all(a[3] > b[3] for a, b in zip(done, done[1:]))
    assert done[1][1:3] == (["0.0001", "0.0003", "0.001"], list(plan.RATES)) and "used" in said["start-1"] and "Batsugun 0.900" in said["start-1"]
    back = chain.loads(json.loads(json.dumps(chain.dumps(out))))
    assert back["starts"] == out["starts"]
    for lead, n in ((lambda k: 0.0, 1), (lambda k: 0.02 if k == 1 else -0.01, 2), (lambda k: 0.03 if k < 3 else -0.02, 3)):
        out, said, done = go(lead)
        assert names(done) == begin + ["start-%d" % k for k in range(1, n + 1)] and out["read"]["outcome"] == marks.STOP_EARLY and "stops early" in said["start-%d" % n]
    out, _, done = go(lambda k: 0.05, trial={("B1", 1e-3): 0.75, ("B1", 3e-3): 0.8, ("T1", 1e-4): 0.76})
    assert names(done)[3] == "trial-beyond" and done[3][2] == [3e-3] and done[4][2] == [1e-4, 3e-3, 1e-4]
    out, said, done = go(lambda k: 0.05, trial={("B1", r): x for r, x in ((1e-4, 0.5), (3e-4, 0.55), (1e-3, None))})
    assert names(done) == begin and out["read"]["outcome"] == marks.STOP_TRIAL and "not finite" in said["trial"] and out["starts"] == {}

    def refused(word, f):
        try:
            f()
        except chain.Over as e:
            assert word in str(e) and not e.by_hand, e
            return
        raise AssertionError("went on, though: %s" % word)

    quiet = lambda n, t: None  # noqa: E731
    refused("memory", lambda: chain.whole(plan.FULL, made_up(plan, lambda k: 0.05, peaks=((100, 6.5), (200, 6.55), (300, 6.6), (400, 6.65), (500, 6.7)))[1], quiet, 7.5))
    refused("other pictures", lambda: chain.further(plan.FULL, go(lambda k: 0.05)[0], ("B",), [1, 2], made_up(plan, lambda k: 0.0, other="B-2")[1], quiet))
    out, _, _ = go(lambda k: 0.05)
    done, do = made_up(plan, None)
    more = chain.further(plan.FULL, out, ("B",), [1, 2, 3], do, quiet)
    assert names(done) == ["B-1", "B-2", "B-3"] and more["read"]["outcome"] == marks.TOKEN and "shared one" in chain.told_read(more["read"])
    again = chain.with_further(plan.FULL, chain.whole(plan.FULL, made_up(plan, lambda k: 0.05)[1], quiet, 7.5), json.loads(json.dumps(chain.dumps(more))), made_up(plan, None)[1], quiet)
    assert set(again["starts"]) == {"T", "C", "T1", "B"} and again["read"] == more["read"] and again["further"] == more["further"] == [[["B"], [1, 2, 3]]]  # the plain command after it
    # The one more rate, or all of a trial's, without finite numbers.
    out, said, done = go(lambda k: 0.05, trial={("B1", 1e-3): 0.75, ("B1", 3e-3): None})
    assert names(done)[3] == "trial-beyond" and done[4][2] == [3e-4, 1e-3, 3e-4] and "0.003: not finite" in said["trial"]
    refused("no learning rate", lambda: go(lambda k: 0.05, trial={("T1", r): None for r in plan.RATES}))
    refused("no learning rate", lambda: go(lambda k: 0.05, trial={("B1", r): None for r in plan.RATES}))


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
    return "9 ends, 6 ways to die"
