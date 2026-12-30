"""Which stored agents teach, how the pull fades, and the early look (`boss.teaching`), by hand and on made-up files."""

import contextlib
import io
import json
import os
import tempfile
import types

KIND = "hand-worked, planted fault"
WHAT = "the weight at the start, half way and from the floor on, as the training is given it; both 80M agents or both 40M ones, never one of each, also when a file is cut off or missing; teachers that load, and others that don't give their outputs or come for other games; the early look on both sides of its limit; one run that fails only gives an alarm, a game that fails in both runs pauses them, once, and doesn't take over from another pause; the pull comes to its floor at 12M frames, which are 3M decisions"


def refused(f, *errors):
    try:
        f()
    except errors:
        return True
    return False


def stored(state, run, mark, teaching, settings, entry, model, seed):
    """A made-up training's snapshot, as `boss.model.save_snapshot` writes it."""
    entry.seed_all(seed)
    hwc = (48, 36, 3)
    ctx = types.SimpleNamespace(path=lambda *p: os.path.join(state, *p), scale=settings.SMOKE, picture_hwc=hwc, mask=(True,) * 8, names=["toy"])
    policy, arm, n = model.make_policy(hwc, ctx.mask, "toy"), *run.split("-seed")
    folder = os.path.join(state, "runs", run, "snapshots")
    model.save_snapshot(os.path.join(folder, mark + "-x.pt"), policy, ctx, snapshot_id=run + mark, arm=arm, frames=1, nominal=mark, device="cpu")
    with open(os.path.join(folder, mark + ".json"), "w", encoding="utf-8") as f:
        json.dump({"file": mark + "-x.pt", "snapshot_id": run + mark, "nominal": mark, "arm": arm, "seed": int(n)}, f)
    return policy


def files():
    import numpy as np
    import torch
    from boss import model, settings, stage, teaching
    from gthrun import entry

    runs, names = ["four-seed1", "four-seed2"], ["gunbird", "gunhed", "batsugunsp"]
    with tempfile.TemporaryDirectory() as folder:
        at = lambda *p: os.path.join(folder, *p)  # noqa: E731
        for k, state in enumerate(("bird", "long", "short")):
            os.makedirs(at(state))
            np.save(at(state, "probe.npy"), np.random.default_rng(k).integers(0, 255, (settings.SMOKE.probe_n + settings.PICTURES - 1, 48, 36, 3), dtype=np.uint8))
        made = {}
        for state, mark in (("bird", "80M"), ("long", "80M"), ("short", "40M")):
            for run in runs:
                made[state, run] = stored(at(state), run, mark, teaching, settings, entry, model, len(made))
        states = {"gunbird": {"80M": at("bird")}, "gunhed": {"80M": at("bird")}, "batsugunsp": {"80M": at("long"), "40M": at("short")}}
        marks = lambda: {run: {g: x["mark"] for g, x in got.items()} for run, got in teaching.choose(states, runs).items()}  # noqa: E731
        late, early = {"gunbird": "80M", "gunhed": "80M", "batsugunsp": "80M"}, {"gunbird": "80M", "gunhed": "80M", "batsugunsp": "40M"}
        assert marks() == dict.fromkeys(runs, late), marks()
        chosen = teaching.choose(states, runs)
        assert len(set(teaching.hashes(chosen).values())) == 4 + 2 and len(teaching.hashes(chosen)) == 12  # four agents, two sets of pictures
        # Each run has the agents of the other seed, and they load as what was saved.
        crossed = dict(zip(runs, reversed(runs)))
        for run in runs:
            got = teaching.load(chosen[run], names, (48, 36, 3), (True,) * 8, torch.device("cpu"))
            for policy, state, game in zip(got, ("bird", "bird", "long"), names):
                assert chosen[run][game]["of"] == crossed[run]
                assert model.digest(policy.state_dict()) == model.digest(made[state, crossed[run]].state_dict()) != model.digest(made[state, run].state_dict()) and not any(p.requires_grad for p in policy.parameters()), (run, state)
        # Its comparison on the training's device is made without TF32, which torch allows by default.
        allowed, real = [], model.logits
        model.logits = lambda *a: allowed.append(torch.backends.cudnn.allow_tf32) or real(*a)
        try:
            teaching.load(chosen[runs[0]], names, (48, 36, 3), (True,) * 8, torch.device("cpu"))
        finally:
            model.logits = real
        assert allowed == [True, False] * 3 and torch.backends.cudnn.allow_tf32, allowed
        # The command's folders: "none" is one that has no agents yet, and any other must be there.
        args = types.SimpleNamespace(teach_gunbird=at("bird"), teach_gunhed=at("bird"), teach_batsugun="none", teach_batsugun_else=at("short"))
        proven(at("runs"), stage)
        assert {x["batsugunsp"]["mark"] for x in stage.teachers(args, runs).values()} == {"40M"}
        args.teach_batsugun = at("lnog")
        assert refused(lambda: stage.teachers(args, runs), SystemExit), "a misspelt folder quietly means the other mark"
        args.teach_batsugun = at("long")
        assert refused(lambda: stage.teachers(args, runs), SystemExit), "both pairs at once: a bad file of one would quietly bring the other"
        args.teach_batsugun_else = "none"
        assert {x["batsugunsp"]["mark"] for x in stage.teachers(args, runs).values()} == {"80M"}
        # One bad file of the 80M pair: refused, and no other pair is taken for it.
        side = os.path.join(at("long"), "runs", runs[0], "snapshots", "80M.json")
        os.rename(side, side + ".away")
        assert refused(lambda: stage.teachers(args, runs), SystemExit), "half of the pair that was asked for, and something was taken"
        os.rename(side + ".away", side)
        args.teach_batsugun = "none"
        assert refused(lambda: stage.teachers(args, runs), SystemExit), "no pair for Batsugun at all"
        load = lambda x, names=tuple(names): teaching.load(x, list(names), (48, 36, 3), (True,) * 8, torch.device("cpu"))  # noqa: E731
        one = chosen[runs[0]]
        assert refused(lambda: load(one, ("gunbird",)), ValueError) and refused(lambda: load({**one, "batsugunsp": {**one["batsugunsp"], "snapshot_id": "?"}}), model.LoadCheckFailed)
        assert refused(lambda: load({**one, "batsugunsp": {**one["batsugunsp"], "probe": one["gunbird"]["probe"]}}), model.LoadCheckFailed), "a teacher with other outputs than its stored ones was taken"
        # One of the late agents is cut off, then missing: both early ones teach.
        path = chosen[runs[1]]["batsugunsp"]["path"]
        with open(path, "rb") as f:
            whole = f.read()
        with open(path, "wb") as f:
            f.write(whole[: len(whole) // 2])
        assert marks() == dict.fromkeys(runs, early), "a file that is cut off teaches: %s" % marks()
        broken = bytearray(whole)
        broken[len(whole) // 2] ^= 255
        with open(path, "wb") as f:
            f.write(broken)
        assert marks() == dict.fromkeys(runs, early), "a file with a wrong byte teaches"
        os.remove(path)
        assert marks() == dict.fromkeys(runs, early)
        states["batsugunsp"]["40M"] = None
        assert refused(marks, SystemExit), "a game without a whole pair"
        note = at("bird", "runs", runs[0], "snapshots", "80M.json")
        with open(note, encoding="utf-8") as f:
            side = json.load(f)
        with open(note, "w", encoding="utf-8") as f:
            json.dump({**side, "seed": 2}, f)
        assert refused(marks, SystemExit), "the other seed's agent"


def look():
    from boss import teaching

    rows = lambda *far, even=1.0: [{"by_game": {"a": {"pull_distance": x, "pull_even": even}, "b": {"pull_distance": 0.5, "pull_even": 1.0}}} for x in far]  # noqa: E731
    assert teaching.judge(rows(*[0.74] * 50), ["a", "b"])["passed"] and not teaching.judge(rows(*[0.76] * 50), ["a", "b"])["passed"]
    assert teaching.judge(rows(*[2.0] * 60, *[0.5] * 50), ["a", "b"])["passed"], "more than the last 50 iterations count"
    assert teaching.judge(rows(*[1.4] * 50, even=2.0), ["a", "b"])["passed"], "other pictures, on which the teacher is surer, aren't a fault"
    assert refused(lambda: teaching.judge([], ["a"]), ValueError) and refused(lambda: teaching.judge(rows(None), ["a", "b"]), ValueError)
    got = teaching.judge(rows(*[0.9] * 50), ["a", "b"])
    assert "doesn't follow them in a" in got["text"] and got["bad"] == ["a"] and got["games"]["b"]["share"] == 0.5, got


def pause():
    from boss import control, progress, scheduler, teaching

    with tempfile.TemporaryDirectory() as folder:
        s = scheduler.Scheduler.__new__(scheduler.Scheduler)
        s.ctx, said = types.SimpleNamespace(state=folder, runs=["one", "two"], run_dir=lambda n: os.path.join(folder, n), path=lambda *p: os.path.join(folder, *p)), []
        s.alarm = lambda kind, text, run=None: said.append((kind, run))
        why = lambda: (control.paused(folder) or {}).get("why")  # noqa: E731

        def found(run, *bad):
            progress.write_json(os.path.join(folder, run, teaching.FOUND), {"passed": not bad, "bad": list(bad), "games": {"a": {}, "b": {}}, "text": "made up"})
            seen = os.path.join(folder, run, teaching.SEEN)
            if os.path.exists(seen):
                os.remove(seen)

        s.follows()
        found("one", "a")  # the other run hasn't come to its look yet
        s.follows()
        s.follows()
        assert why() is None and said == [(teaching.WHY, "one")], (why(), said)
        found("two", "b")  # another game: no game fails in both
        s.follows()
        assert why() is None and said == [(teaching.WHY, "one"), (teaching.WHY, "two")], (why(), said)
        found("two", "a", "b")
        control.pause(folder)  # Zoey's own pause at that moment: this one waits
        s.follows()
        assert why() == control.USER and len(said) == 3, said
        control.go_on(folder)
        s.follows()
        assert why() == teaching.WHY and said[3:] == [(teaching.WHY, None)] and "follows its teacher in a" in control.paused(folder)["text"], (why(), said)
        control.go_on(folder)
        s.follows()
        assert why() is None and len(said) == 4, "a person's word to go on didn't last"


def proven(folder, stage):
    """What must have passed before the training: the smoke, the checks on the real games and a memory test, all of this code, each missing or of other code in turn."""
    from boss import progress

    os.makedirs(folder)
    code, other, teachers, silent = {"src": "a"}, {"src": "b"}, {"four-seed1": {"gunbird": "x"}}, contextlib.redirect_stdout(io.StringIO())
    lacks = lambda: stage.unproven(folder, code, teachers)  # noqa: E731
    assert len(lacks()) == 3
    with silent:
        stage.passed(folder, "smoke", ("sha", True, code), ("sha", True, code))
        stage.passed(folder, "smoke", ("sha", False, code), ("sha", False, other))
    assert len(lacks()) == 3, "code that wasn't committed, or that changed meanwhile, counts as passed"
    memory = lambda fits=(), way_out=(), **x: progress.write_json(os.path.join(folder, stage.MEMORY), {"parts": {"memory": {"fits": list(fits)}, "memory-128": {"fits": list(way_out)}}, "teachers": teachers, "inputs": code, **x})  # noqa: E731
    for what in ("smoke", "look"):
        stage.passed(folder, what, ("sha", False, code), ("sha", False, code))
    memory()
    assert lacks() == []
    for wrong in ({"fits": ["the card"]}, {"inputs": other}, {"teachers": {}}):
        memory(**wrong)
        assert len(lacks()) == 1, wrong
    memory(way_out=["the card"])
    assert lacks() == [], "the training doesn't need 128 pictures at once to fit"
    for what in ("smoke", "look"):
        stage.passed(folder, what, ("sha", False, other), ("sha", False, other))
        assert len(lacks()) == 1, what
        stage.passed(folder, what, ("sha", False, code), ("sha", False, code))
    assert not stage.roomless(22.5, 24.0) and stage.roomless(22.6, 24.0), "the RAM's room"


def run(smoke):
    from boss import settings, stage, teaching

    M, full = 1_000_000, settings.FULL
    assert (teaching.WEIGHT, full.fade, full.judged, teaching.LAST, teaching.UNDER) == (1.0, 3 * 8 * M, 3 * 2 * M, 50, 0.75), "not the plan's"
    line = lambda floor, *at: [teaching.weight(1.0, full.fade, floor, 3 * f * M / 2) for f in at]  # noqa: E731
    assert teaching.FLOOR == 0.25 and line(teaching.FLOOR, 0, 4, 8, 11, 12, 13, 16, 40, 80) == [1, 0.75, 0.5, 0.3125, 0.25, 0.25, 0.25, 0.25, 0.25] and line(0.0, 0, 4, 8, 13, 16, 17, 80) == [1, 0.75, 0.5, 0.1875, 0, 0, 0], "not the plan's line"
    assert teaching.MARKS == {"gunbird": ("80M",), "gunhed": ("80M",), "batsugunsp": ("80M", "40M")} and settings.MEASURE.fade == full.fade
    files()
    look()
    pause()
    given = stage.context_dict(types.SimpleNamespace(device="cpu", data_dir=None, rom_dir=None, ram_cap_gb=1), "", "full", files={"one": {}})["teach"]
    assert (given["weight"], given["floor"]) == (1.0, 0.25), "the training isn't given the plan's pull"
    ends = 18 * M // settings.FOUR.every
    pull = lambda decisions: teaching.weight(1.0, full.fade, teaching.FLOOR, decisions * settings.FOUR.every)  # noqa: E731
    assert pull(ends - 3072) > 0.25 == pull(ends) and pull(ends // 4) == 0.8125, "the line must come to the floor at 4.5M decisions; read in decisions it would at 18M"
    return "the rule with whole, cut off, spoilt and missing files; the early look on both sides; an alarm for one run, a pause when a game fails in both"
