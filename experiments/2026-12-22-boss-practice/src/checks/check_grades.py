"""The grades, the arms' results and the patterns, on and beside every boundary; and what lets the training begin."""

import itertools
import json
import os
import re
import subprocess
import tempfile
import types

KIND = "hand-worked, exhaustive"
WHAT = "every grade and every pattern of plan.md, on and beside each boundary; when the measure can't tell skill from none; which places and seeds the agents play; the shake-down's projection; what refuses the training, at the start and at a resume"


def grades(R):
    """With 1052 games of a run and its starting agent and 2104 untrained ones, as in the full run, and with 60, where the bars fall on whole games."""
    # 60 games: the starting agent kills in 30, an untrained network in 12 of 60 (24 of 120). The lead is 18, two thirds of it 12, so the bar is at 24.
    cases = [(24, R.KEPT), (23, R.LOST), (35, R.KEPT), (36, R.BETTER), (30, R.KEPT), (12, R.LOST), (0, R.LOST), (60, R.BETTER)]
    for now, want in cases:
        assert R.grade((now, 60), (30, 60), (24, 120)) == want, now
    # The plan's rates: 28% and 17%. The lead is 294.5 - 178.5 = 116, so the bar is at 178.5 + 77.33 = 255.8.
    big = lambda now: R.grade((now, 1052), (294, 1052), (357, 2104))  # noqa: E731
    assert (big(255), big(256), big(399), big(400)) == (R.LOST, R.KEPT, R.KEPT, R.BETTER)
    assert [float(R.skill_kept((x, 60), (30, 60), (24, 120))) for x in (12, 21, 30, 39, 3)] == [0, 0.5, 1, 1.5, -0.5]
    n = 0
    for none in range(0, 41):  # in halves of a kill, for two networks together
        for before in range(21):
            for now in range(21):
                if 2 * before <= none:
                    try:
                        R.grade((now, 20), (before, 20), (none, 40))
                    except ValueError:
                        continue
                    raise AssertionError("graded without a lead")
                want = R.BETTER if now - before >= 2 else R.KEPT if 3 * (2 * now - none) >= 2 * (2 * before - none) else R.LOST
                assert R.grade((now, 20), (before, 20), (none, 40)) == want
                n += 1
    assert R.run_passes(R.KEPT, 3) and R.run_passes(R.BETTER, 3) and not R.run_passes(R.BETTER, 2) and not R.run_passes(R.LOST, 50)
    k, lo = (R.KEPT, 3), (R.LOST, 3)
    assert [R.arm(x) for x in ([k, k], [k, lo], [lo, k], [lo, lo], [k, (R.KEPT, 2)], None)] == [R.PASSES, R.UNSETTLED, R.UNSETTLED, R.FAILS, R.UNSETTLED, R.WAITS]
    return n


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
    (first, second), (n2, n3) = S.AGENTS, S.UNTRAINED
    of = lambda x=30, y=30, u=12, v=12, lost=5: R.blind({first: (x, 60), second: (y, 60), n2: (u, 60), n3: (v, 60), S.KNOWN_LOST: (lost, 60)})  # noqa: E731
    assert of() is None and of(lost=23) is None
    assert "starts-5M" in of(lost=24) and "\"kept\" against C-seed1" in of(lost=24) and "\"better\"" in of(lost=50)
    assert "C-seed1 doesn't kill more often" in of(x=12) and "LR-seed1 doesn't kill more often" in of(y=12)
    # One network against the other's rate: 21 of 60 against 9 leaves (21 - 9) / (27 - 9) = 2/3 of the skill, 20 doesn't.
    assert of(x=27, y=27, u=20, v=9) is None and "untrained-2" in of(x=27, y=27, u=21, v=9) and "untrained-3" in of(x=27, y=27, u=9, v=21)
    assert "against LR-seed1" in of(x=40, y=27, u=21, v=9)


def places(S):
    from boss import skill, starts
    from checks.check_starts import manifest

    with tempfile.TemporaryDirectory() as d:
        s = manifest(d, (60, 100, 80))
        for i, p in enumerate(s.points):  # told apart
            p["file"] = "f%d" % i
        got, at = [skill.places(s, S.FULL, g) for g in range(3)], {p["file"]: p for p in s.points}
        assert got == [skill.places(s, S.FULL, g) for g in range(3)] and all(len(rows) == 1052 for rows in got)
        seeds = [g["seed"] for rows in got for g in rows]
        assert len(set(seeds)) == 3 * 1052 and min(seeds) >= 2_000_000
        for rows in got:
            assert [g["place"] for g in rows] == ["L%d-%03d" % (n, i) for n in (3, 4, 5, 7) for i in range(263)]
            for k, g in enumerate(rows):
                n, p = (3, 4, 5, 7)[k // 263], at[g["file"]]
                assert p["recording"] == s.wins[k % 263 % 3] and 10 + 4 * n <= p["before_clear"] <= 20 + 4 * n
        assert len({at[g["file"]]["before_clear"] for g in got[0][:263]}) == 6
        same = [sum(a["file"] == b["file"] for a, b in zip(got[x], got[y])) / 1052 for x, y in ((0, 1), (0, 2), (1, 2))]
        assert all(0.1 < x < 0.24 for x in same), same  # each draws one of six points for itself
        names = [S.reference(a) for a in (*S.AGENTS, S.KNOWN_LOST, *S.UNTRAINED)] + [S.run_name(*r) for r in S.SIX]
        assert [skill.group_of(n) for n in names] == [0, 0, 0, 1, 2] + [0] * 6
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


def imports(*names):
    """The files of boss/ that these modules come to over their imports from there, themselves included. Not the smoke's game."""
    here, seen, todo = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "boss"), set(), list(names)
    while todo:
        name = todo.pop()
        if name in seen or name == "toy":
            continue
        seen.add(name)
        with open(os.path.join(here, name + ".py"), encoding="utf-8") as f:
            for one, many in re.findall(r"^ *from \.(\w*) import (.+)$", f.read(), re.M):
                todo += [one] if one else [n.strip() for n in many.split(",")]
    return {"boss/%s.py" % n for n in seen}


def refuses(S):
    """`stage.refuse` as a whole: it lets the runs begin, and stops them when any one thing is off."""
    from boss import stage
    from hold import kill

    exp_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    trees = stage.parts_of(exp_dir, stage.SCORED)
    src = subprocess.run(["git", "rev-parse", "HEAD:./src"], cwd=exp_dir, capture_output=True, text=True, check=True).stdout.strip()
    assert trees(src) == trees(None) and len(set(trees(None))) == len(stage.SCORED)
    for parts in (stage.MEASURED, stage.TRAINED):
        assert stage.parts_of(exp_dir, parts)(src) == stage.parts_of(exp_dir, parts)(None)
    for parts, names in ((stage.MEASURED, ("skill",)), (stage.TRAINED, ("trainer", "scheduler"))):
        assert imports(*names) <= set(parts), "not compared: %s" % sorted(imports(*names) - set(parts))
    core = {"data cores/fbneo.dll": "c", "harness": "h", "starts": "s", "agent C-seed1": "a", "held back": "none"}
    found = {"passed": True, "why": [], "inputs": {"a": 1}, "machine": core}
    assert stage.shaken(found, {"a": 1}, dict(core)) is None
    for k in core:
        less = {n: v for n, v in core.items() if n != k}
        assert k in stage.shaken(found, {"a": 1}, {**core, k: "other"}) and k in stage.shaken(found, {"a": 1}, less) and k in stage.shaken({**found, "machine": less}, {"a": 1}, core)
    was = stage.RES.provenance, stage.machine, stage.parts_of, stage.context_dict
    with tempfile.TemporaryDirectory() as d:
        def go(*, dirty=False, inputs="now", core="core", src="scored", score=(), outcome=kill.PASSED, shaken=(), resume=False, begun=False, clear=True, missing=None, decision=None, measure=()):
            runs = tempfile.mkdtemp(dir=d)
            files = {"results.json": {"exploratory": False, "commits": [{"dirty": False}], "inputs": {"src": src}, "scoring": {"outcome": outcome}, **dict(score)}, stage.SHAKEDOWN: {"passed": True, "why": [], "inputs": {"src": "now", "lib": {"gthrl": "1"}}, "machine": {"core": "core"}, **dict(shaken)}, stage.MEASURE: {"levels": [3, 4, 5, 7], "each": 263, "blind": None, "inputs": {"src": "measured", "lib": {"gthrl": "1"}}, "dirty": False, **dict(measure)}}
            for name, obj in files.items():
                if name != missing:
                    with open(os.path.join(runs, name), "w", encoding="utf-8") as f:
                        json.dump(obj, f)
            if begun:
                os.mkdir(os.path.join(runs, "state"))
            stage.RES.provenance, stage.machine = (lambda _: ("sha", dirty, {"src": inputs, "lib": {"gthrl": "1"}}, [" M src/boss/settings.py"] if dirty else [])), (lambda ctx, harness: {"core": core})
            stage.parts_of, stage.context_dict = (lambda _, parts: lambda tree: ["1", "2"] if tree in (None, "scored" if parts == stage.SCORED else "measured") else ["1", "3"]), (lambda *_: {})
            try:
                return stage.refuse(types.SimpleNamespace(gates_clear=clear, user_allows_kill=decision, score=runs, measure=runs, resume=resume), exp_dir, runs, {})
            except SystemExit as e:
                return str(e)

        try:
            assert go() == [] == go(resume=True, begun=True) and go(outcome=kill.FAILED) == go(outcome=kill.FEW) == [S.KILL]
            assert go(outcome=kill.FEW, decision="yes, 2026-12-23") == go(outcome=kill.FAILED, decision="yes, 2026-12-23") == []
            assert isinstance(go(decision="yes"), str) and isinstance(go(outcome=kill.FEW, decision=" "), str)
            bad = [
                dict(dirty=True), dict(inputs="edited"), dict(core="faster"), dict(src="other"), dict(score={"commits": [{"dirty": True}]}), dict(score={"scoring": {"outcome": kill.PASSED, "smoke": True}}), dict(shaken={"passed": False, "why": ["x"]}),
                dict(clear=False), dict(missing="results.json"), dict(missing=stage.SHAKEDOWN), dict(missing=stage.MEASURE),
                dict(measure={"blind": "x"}), dict(measure={"each": 6}), dict(measure={"levels": [1, 2]}), dict(measure={"dirty": True}), dict(measure={"inputs": {"src": "other", "lib": {"gthrl": "1"}}}), dict(measure={"inputs": {"src": "measured", "lib": {"gthrl": "2"}}}),
            ]
            for how in bad:
                assert isinstance(go(**how), str) and isinstance(go(**how, resume=True, begun=True), str), how
            assert isinstance(go(begun=True), str)
        finally:
            stage.RES.provenance, stage.machine, stage.parts_of, stage.context_dict = was
    return len(bad)


def gates(S):
    """What `stage.measure`, `stage.shake` and `stage.before_grading` do with a bad test of the measure and with uncommitted code."""
    from boss import skill, stage

    names = ("provenance", "Invocations")
    was = {n: getattr(stage.RES, n) for n in names}, {n: getattr(stage, n) for n in ("machine", "context_dict", "read_score", "read_measure", "read_training", "run_main", "other_code")}, skill.before, stage.context.Context, stage.stages.Watchdog

    def stopped(what, *args, **how):
        try:
            return what(*args, **how)
        except SystemExit as e:
            return str(e)

    class Reached(Exception):
        pass

    def reached(*_, **__):
        raise Reached

    ledger = types.SimpleNamespace(total_s=lambda: 0, beat=None, end=lambda: None, records=lambda: [{"prov": {"inputs": {}, "dirty": False}}])
    ledger.start = lambda: ledger
    args = types.SimpleNamespace(resume=False, user_allows_kill=None, score="", measure="", trained="", device="cpu")
    try:
        with tempfile.TemporaryDirectory() as d:
            dirty = lambda yes: lambda _: ("sha", yes, {}, [" M x"] if yes else [])  # noqa: E731
            stage.machine, stage.context_dict, stage.read_score, stage.run_main = lambda *_: {}, lambda *_, **__: {}, lambda *_: {"scoring": {"outcome": "passed"}}, reached
            stage.RES.Invocations = lambda *_, **__: ledger
            stage.context.Context = lambda _: types.SimpleNamespace(path=lambda f: os.path.join(d, f))
            stage.stages.Watchdog = lambda *_, **__: types.SimpleNamespace(before_start=lambda: None, peak=0)
            for n, (blind_, code) in enumerate((("x", S.BLIND_EXIT), (None, 0))):
                stage.RES.provenance, skill.before = dirty(False), lambda *_, **__: {"kills": {}, "blind": blind_}  # noqa: B023
                assert stage.measure(args, d, os.path.join(d, str(n)), {}) == code != (0 if blind_ else 1)
            # Uncommitted code: refused, and no folder is left behind that would block the next start.
            stage.RES.provenance, stage.read_measure = dirty(True), lambda *_: {"machine": {}}
            for what in (stage.measure, stage.shake):
                assert "uncommitted" in stopped(what, args, d, os.path.join(d, "none"), {}) and not os.path.exists(os.path.join(d, "none"))
            assert "scoring.json" in stopped(stage.before_grading, args, d, d, {})
            # A measure that doesn't count stops the shake-down before its folder, and the grading.
            def refuse(*_):
                raise SystemExit("blind")
            stage.RES.provenance, stage.read_measure = dirty(False), refuse
            assert stopped(stage.shake, args, d, os.path.join(d, "none"), {}) == "blind" and not os.path.exists(os.path.join(d, "none"))
            assert stopped(stage.before_grading, args, d, d, {}) == "blind"
            stage.read_measure, stage.read_training = lambda *_: {"machine": {}}, lambda _: {"t": 1}
            for why in ("other code", None):
                stage.other_code = lambda *_: why  # noqa: B023
                assert stopped(stage.before_grading, args, d, d, {}) == ("the grading may not begin: other code" if why else ({"machine": {}}, {"t": 1}))
            try:
                stage.shake(args, d, os.path.join(d, "goes on"), {})
                raise AssertionError("the shake-down didn't begin")
            except Reached:
                pass
    finally:
        for obj, old in ((stage.RES, was[0]), (stage, was[1])):
            for n, v in old.items():
                setattr(obj, n, v)
        skill.before, stage.context.Context, stage.stages.Watchdog = was[2:]


def run(smoke):
    from boss import rules as R
    from boss import settings as S

    count = grades(R)
    n = patterns(R, S)
    blind(R, S)
    places(S)
    projection(S)
    gates(S)
    return "%d grades, %d patterns; %d ways to refuse the runs" % (count, n, refuses(S))
