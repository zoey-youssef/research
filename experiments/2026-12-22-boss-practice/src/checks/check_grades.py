"""The grades, the arms' results and the patterns, on and beside every boundary; and what lets the training begin."""

import itertools
import json
import os
import subprocess
import tempfile
import types

KIND = "hand-worked, exhaustive"
WHAT = "every grade and every pattern of plan.md, on and beside each boundary; when the measure is blind; which places and seeds the agents play; the shake-down's projection; what refuses the training, at the start and at a resume"


def grades(R):
    cases = [(100, 300, 100, 300, R.KEPT), (75, 300, 100, 300, R.KEPT), (74, 300, 100, 300, R.LOST), (129, 300, 100, 300, R.KEPT), (130, 300, 100, 300, R.BETTER), (0, 300, 1, 300, R.LOST), (31, 300, 1, 300, R.BETTER), (30, 300, 1, 300, R.KEPT), (3, 12, 4, 12, R.KEPT)]
    for now, n, before, m, want in cases:
        assert R.grade(now, n, before, m) == want, (now, before)
    for before in range(1, 301):  # "better" comes first, and nothing falls between the grades
        for now in range(301):
            want = R.BETTER if 10 * (now - before) >= 300 else R.KEPT if 4 * now >= 3 * before else R.LOST
            assert R.grade(now, 300, before, 300) == want
    try:
        R.grade(5, 300, 0, 300)
    except ValueError:
        pass
    else:
        raise AssertionError("graded against no kills")
    assert R.run_passes(R.KEPT, 3) and R.run_passes(R.BETTER, 3) and not R.run_passes(R.BETTER, 2) and not R.run_passes(R.LOST, 50)
    k, lo = (R.KEPT, 3), (R.LOST, 3)
    assert [R.arm(x) for x in ([k, k], [k, lo], [lo, k], [lo, lo], [k, (R.KEPT, 2)], None)] == [R.PASSES, R.UNSETTLED, R.UNSETTLED, R.FAILS, R.UNSETTLED, R.WAITS]
    return len(cases)


def patterns(R, S):
    a, b, c = S.CONTROL, S.KILL, S.PULLED
    kept, better, lost = [R.KEPT] * 2, [R.BETTER] * 2, [R.LOST] * 2
    grade = {R.PASSES: kept, R.UNSETTLED: [R.KEPT, R.LOST], R.FAILS: lost, R.WAITS: []}
    table = {(1, 0, 0): a, (1, 1, 0): a, (1, 0, 1): a, (1, 1, 1): a, (0, 1, 0): b, (0, 0, 1): c, (0, 1, 1): c, (0, 0, 0): None}
    n = 0
    for x, y, z in itertools.product((R.PASSES, R.UNSETTLED, R.FAILS), (R.PASSES, R.UNSETTLED, R.FAILS, R.WAITS), (R.PASSES, R.UNSETTLED, R.FAILS)):
        got = R.pattern({a: x, b: y, c: z}, {a: grade[x], b: grade[y], c: grade[z]})
        chosen, notes = table[tuple(int(v == R.PASSES) for v in (x, y, z))], " ".join(got["notes"])
        assert got["chosen"] == chosen and (("Take `%s`" % chosen) in got["text"] if chosen else "Stop" in got["text"]), (x, y, z, got)
        open_ = [arm for arm, v in ((a, x), (b, y), (c, z)) if v == R.UNSETTLED]
        assert ("Not settled" in notes) == bool(open_) and all("`%s`" % arm in notes for arm in open_) and ("new approval" in notes) == bool(open_ and chosen is None) and ("didn't train" in notes) == (y == R.WAITS), notes
        n += 1
    passes = {a: R.PASSES, b: R.PASSES, c: R.PASSES}
    says = lambda **g: [x for x in R.pattern(passes, {a: kept, b: kept, c: kept, **{{"a": a, "b": b, "c": c}[k]: v for k, v in g.items()}})["notes"] if "the user decides" in x]  # noqa: E731
    assert says() == [] and len(says(b=better)) == 1 and len(says(b=better, c=better)) == 2 and says(a=better, b=better) == [] and says(b=[R.BETTER, R.KEPT]) == [] and len(says(a=[R.BETTER, R.KEPT], c=better)) == 1
    return n


def blind(R, S):
    first, second = S.AGENTS
    of = lambda x, y, z: R.blind({first: x, second: y, S.KNOWN_LOST: z}, 300)  # noqa: E731
    assert of(100, 90, 0) is None and of(100, 90, 74) is None and "graded \"kept\"" in of(100, 90, 75) and of(100, 90, 200) and of(0, 90, 0) and "LR-seed1" in of(100, 0, 0)


def places(S):
    from boss import starts
    from checks.check_starts import manifest

    with tempfile.TemporaryDirectory() as d:
        s = manifest(d, (60, 100, 80))
        got = starts.fixed_places(s, S.FULL)
        assert sorted(got) == [(n, i) for n in (1, 3, 5) for i in range(100)] and got == starts.fixed_places(s, S.FULL)
        for (n, i), p in got.items():
            assert p["recording"] == s.wins[i % 3] and 10 + 4 * n <= p["before_clear"] <= 20 + 4 * n
        assert len({p["before_clear"] for (n, _), p in got.items() if n == 1}) == 6
        game = lambda step, win, level, late=1: {"global_step": step, "terms": {"late": late, "late_win": win, "late_level": level}}  # noqa: E731
        rows = [game(1_500_000, 1, 1), game(1_500_001, 2, 4), game(1_600_000, 0, 0, late=0), game(2_000_896, 3, 6)]
        last = starts.last_places(s, rows, S.FULL)
        assert len(last) == 100 and {p["recording"] for p in last[:50]} == {s.wins[1]} and {p["recording"] for p in last[50:]} == {s.wins[2]}
        assert all(22 <= p["before_clear"] <= 32 for p in last[:50]) and all(30 <= p["before_clear"] <= 40 for p in last[50:])
        assert starts.last_places(s, rows[:1], S.FULL) == []


def projection(S):
    from boss import stage

    f = S.FULL
    assert stage.phases(f) == [(0, 500_000), (500_000, 1_500_000), (1_500_000, 2_000_896)]
    want = (500_000 / 1340 + 1_000_000 / 800 + 500_896 / 950) / 60
    assert abs(stage.projection_min([[1340, 800, 950], [1400, 900, 960]], f, 6) - 3 * want) < 1e-9 and abs(stage.projection_min([[1340, 900, 950], [1400, 800, 960]], f, 4) - 2 * want) < 1e-9
    assert 105 < 3 * want < 111 and stage.projection_min([[1340, 800, 950]], f, 5) == stage.projection_min([[1340, 800, 950]], f, 6)
    row = lambda step, sps: {"global_step": step, "sps_recent": sps}  # noqa: E731
    assert stage.speeds([row(500_000, 9), row(500_001, 1), row(1_500_000, 3), row(1_500_001, 5)], f) == [9, 2, 5] and stage.speeds([row(1, 9)], f) == [9, None, None]


def refuses(S):
    """`stage.refuse` as a whole: it lets the runs begin, and stops them when any one thing is off."""
    from boss import stage
    from hold import kill

    exp_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    trees = stage.scored_trees(exp_dir)
    src = subprocess.run(["git", "rev-parse", "HEAD:./src"], cwd=exp_dir, capture_output=True, text=True, check=True).stdout.strip()
    assert trees(src) == trees(None) and len(set(trees(None))) == len(stage.SCORED)
    core = {"data cores/fbneo.dll": "c", "harness": "h", "starts": "s", "agent C-seed1": "a", "held back": "none"}
    found = {"passed": True, "why": [], "inputs": {"a": 1}, "machine": core}
    assert stage.shaken(found, {"a": 1}, dict(core)) is None
    for k in core:
        less = {n: v for n, v in core.items() if n != k}
        assert k in stage.shaken(found, {"a": 1}, {**core, k: "other"}) and k in stage.shaken(found, {"a": 1}, less) and k in stage.shaken({**found, "machine": less}, {"a": 1}, core)
    was = stage.RES.provenance, stage.machine, stage.scored_trees, stage.context_dict
    with tempfile.TemporaryDirectory() as d:
        def go(*, dirty=False, inputs="now", core="core", src="scored", score=(), outcome=kill.PASSED, shaken=(), resume=False, begun=False, clear=True, missing=None, decision=None):
            runs = tempfile.mkdtemp(dir=d)
            files = {"results.json": {"exploratory": False, "commits": [{"dirty": False}], "inputs": {"src": src}, "scoring": {"outcome": outcome}, **dict(score)}, stage.SHAKEDOWN: {"passed": True, "why": [], "inputs": {"src": "now"}, "machine": {"core": "core"}, **dict(shaken)}}
            for name, obj in files.items():
                if name != missing:
                    with open(os.path.join(runs, name), "w", encoding="utf-8") as f:
                        json.dump(obj, f)
            if begun:
                os.mkdir(os.path.join(runs, "state"))
            stage.RES.provenance, stage.machine = (lambda _: ("sha", dirty, {"src": inputs}, [" M src/boss/settings.py"] if dirty else [])), (lambda ctx, harness: {"core": core})
            stage.scored_trees, stage.context_dict = (lambda _: lambda tree: ["1", "2"] if tree in (None, "scored") else ["1", "3"]), (lambda *_: {})
            try:
                return stage.refuse(types.SimpleNamespace(gates_clear=clear, user_allows_kill=decision, score=runs, resume=resume), exp_dir, runs, {})
            except SystemExit as e:
                return str(e)

        try:
            assert go() == [] == go(resume=True, begun=True) and go(outcome=kill.FAILED) == go(outcome=kill.FEW) == [S.KILL]
            assert go(outcome=kill.FEW, decision="yes, 2026-12-23") == go(outcome=kill.FAILED, decision="yes, 2026-12-23") == []
            assert isinstance(go(decision="yes"), str) and isinstance(go(outcome=kill.FEW, decision=" "), str)
            bad = [
                dict(dirty=True), dict(inputs="edited"), dict(core="faster"), dict(src="other"), dict(score={"commits": [{"dirty": True}]}), dict(score={"scoring": {"outcome": kill.PASSED, "smoke": True}}), dict(shaken={"passed": False, "why": ["x"]}),
                dict(clear=False), dict(missing="results.json"), dict(missing=stage.SHAKEDOWN),
            ]
            for how in bad:
                assert isinstance(go(**how), str) and isinstance(go(**how, resume=True, begun=True), str), how
            assert isinstance(go(begun=True), str)
        finally:
            stage.RES.provenance, stage.machine, stage.scored_trees, stage.context_dict = was
    return len(bad)


def run(smoke):
    from boss import rules as R
    from boss import settings as S

    grades(R)
    n = patterns(R, S)
    blind(R, S)
    places(S)
    projection(S)
    return "90,300 grades, %d patterns; %d ways to refuse the runs" % (n, refuses(S))
