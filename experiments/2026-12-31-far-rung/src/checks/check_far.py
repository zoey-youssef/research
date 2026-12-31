"""The control against the stored fresh agents' own records (`boss.reference`), on those records with faults planted."""

import copy
import json
import os
import tempfile
import time

KIND = "reference, planted fault"
WHAT = "a control that wrote the stored agents' own rows, start and header counts them, and doesn't with one changed number in a row, a missing or doubled row, another first network, another driver, PyTorch build, kernel setting, harness or game file, something that wasn't recorded, or a stored course with an inexact resume or a change; the clock's fields are left out and nothing else is"


def run(smoke):
    from boss import progress, reference, settings

    ref = reference.stored()
    names = ["four-seed1", "four-seed2"]
    assert sorted(ref["runs"]) == names == [settings.run_name(*r) for r in settings.CONTROL.runs] and all([r["iteration"] for r in ref["runs"][n]] == list(reference.AT) for n in names)
    assert all(r["frames"] == r["iteration"] * settings.PER for n in names for r in ref["runs"][n]) and settings.CONTROL.ends_at == reference.AT[-1] * settings.PER
    assert all(h["settings"]["encoder_kernels"] == "fused" == settings.kernels("cuda") and h["torch"] and h["gpu"]["driver"] and h["gpu"]["cuda"] and h["harness"]["commit"] for h in ref["headers"].values())
    files = ["rom of batsugunsp", "data cores/fbneo_libretro.dll"]
    assert all(len(ref["machine"][k]) == 64 for k in files)
    cases = 0
    with tempfile.TemporaryDirectory() as tmp:

        def found(change=None, ref2=None, machine=None):
            """The verdict on a control that wrote the stored records, with ``change`` applied to (rows, started, header) of the first run."""
            at = os.path.join(tmp, str(len(os.listdir(tmp))))
            for n in names:
                feed, began, head = copy.deepcopy(ref["runs"][n]), dict(ref["started"][n], t=1.0), {"kind": "header", "start_iteration": 0, **copy.deepcopy(ref["headers"][n])}
                for r in feed:  # another clock, card memory and speed
                    r.update({k: 7.5 for k in reference.CLOCK})
                if change and n == names[0]:
                    feed, began, head = change(feed, began, head)
                os.makedirs(os.path.join(at, n))
                progress.append(os.path.join(at, n, "feed.jsonl"), *feed)
                progress.append(os.path.join(at, n, "times.jsonl"), {"kind": "iteration", "iteration": 1}, *([head] if head else []), {"kind": "header", "start_iteration": 16, **ref["headers"][n], "torch": "later"})
                if began:
                    progress.write_json(os.path.join(at, n, "started.json"), began)
            return reference.verdict(lambda n: os.path.join(at, n), machine or dict(ref["machine"]), files, ref2)

        good = found()
        assert good["counts"] and good["control_differences"] == 0 and good["rows"] == 4 and good["fields"] > 4 * 30 and not good["surroundings"] and not good["course"], good

        def put(path, value):
            def change(feed, began, head):
                x = {"feed": feed, "began": began, "head": head}
                for k in path[:-1]:
                    x = x[k]
                x[path[-1]] = value(x[path[-1]]) if callable(value) else value
                return feed, began, head

            return change

        next_up = lambda x: float.fromhex((x).hex()) + abs(x) * 2.0**-52  # noqa: E731  one bit of a float
        # In the rows and the start: `control_differences`.
        for change, n in (
            (put(("feed", 0, "pg_loss"), next_up), 1), (put(("feed", 1, "counted", "lost"), lambda x: x + 1), 1), (put(("feed", 1, "truth"), lambda x: x[:-1] + [x[-1] + 1]), 1), (put(("feed", 0, "lr"), 0.00025), 1),
            (put(("feed", 0, "value_off_clear"), 0.0), 1), (put(("feed", 0, "games", "games"), lambda x: x + 1), 1), (put(("began", "weights"), "0" * 64), 1), (put(("began", "random"), "0" * 64), 1),
            (lambda f, b, h: (f[:1], b, h), 1), (lambda f, b, h: (f + f[1:], b, h), 1), (lambda f, b, h: (f, None, h), 3), (lambda f, b, h: ([{**r, "new": 1} for r in f], b, h), 2), (lambda f, b, h: ([{k: v for k, v in r.items() if k != "entropy"} for r in f], b, h), 2),
        ):
            got = found(change)
            assert not got["counts"] and got["control_differences"] == n and not got["surroundings"] and all(x.startswith(names[0]) for x in got["differ"]), got["differ"]
            cases += 1
        assert all(k in ref["runs"][names[0]][0] for k in reference.CLOCK), "a clock field that the rows don't have"
        # In what it stood on.
        for change in (
            put(("head", "gpu", "driver"), "999.99"), put(("head", "torch"), "2.10.1+cu128"), put(("head", "gpu", "cuda"), "12.9"), put(("head", "settings", "encoder_kernels"), "torch"), put(("head", "settings", "conv_tf32"), True),
            put(("head", "settings", "ppo", "gamma"), 0.99), put(("head", "harness", "commit"), "0" * 40), put(("head", "harness", "changed"), True), put(("head", "system"), "Windows-12"), put(("head", "seed"), 3),
            lambda f, b, h: (f, b, {k: v for k, v in h.items() if k != "gpu"}),
        ):
            got = found(change)
            assert not got["counts"] and got["control_differences"] == 0 and len(got["surroundings"]) == 1, got["surroundings"]
            cases += 1
        got = found(lambda f, b, h: (f, b, None))  # the header of a later start isn't the first's
        assert not got["counts"] and got["control_differences"] == 0 and got["surroundings"] == [names[0] + ": header: not recorded"], got["surroundings"]
        for k in ("harness", *files):
            for machine in ({**ref["machine"], k: "0" * 64}, {x: v for x, v in ref["machine"].items() if x != k}):
                got = found(machine=machine)
                assert not got["counts"] and len(got["surroundings"]) == 2 and all(k in x for x in got["surroundings"]), got["surroundings"]
                cases += 1
        other = next(k for k in ref["machine"] if k.startswith("data ") and k not in files)
        assert found(machine={**ref["machine"], other: "0" * 64})["counts"], "another game's core counts"
        old = copy.deepcopy(ref)
        del old["machine"]["harness"]
        assert not found(ref2=old)["counts"], "what the stored training didn't record was taken as equal"
        # In the stored training's own course.
        per = settings.PER
        for row, bad in (({"iteration": 1200, "exact": False, "changes": []}, True), ({"iteration": 1200, "exact": True, "changes": [{"lr": 1}]}, True), ({"iteration": 1200, "exact": None, "changes": []}, True), ({"iteration": 1300, "exact": False, "changes": []}, False)):
            late = copy.deepcopy(ref)
            late["resumes"][names[1]].append(row)
            got = found(ref2=late)
            assert got["counts"] != bad and len(got["course"]) == bad and (row["iteration"] * per <= settings.FULL.ends_at) == bad, got
            cases += 1
        assert all(r["exact"] is True and not r["changes"] for n in names for r in ref["resumes"][n]) and json.dumps(good)
    # What goes to the card alone leaves it when the PC is used: the process is ended with all it started, and says why.
    import psutil
    from boss import stage

    t0 = time.time()
    try:
        stage.run_main("--checks", os.path.join(tempfile.gettempdir(), "never.json"), "--smoke", used=lambda: time.time() - t0 > 1.0)
        raise AssertionError("it went on while the PC was in use")
    except SystemExit as e:
        assert str(e) == stage.USED and time.time() - t0 < 30 and not [p for p in psutil.Process().children(recursive=True) if p.is_running() and p.status() != psutil.STATUS_ZOMBIE], e
    return "the stored agents' own records count them; %d planted faults don't; a check on the card ends when the PC is used" % cases
