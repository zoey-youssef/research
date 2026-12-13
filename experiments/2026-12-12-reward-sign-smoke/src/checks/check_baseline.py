"""plan.md, "Correctness checks": the baselines stop the run when a game, a file or the imported
code isn't the recorded one."""

import os
import subprocess
import tempfile
import types

KIND = "assertion"
WHAT = "the continuation's games.csv gives random play's 100 games and plan.md's means; a changed field, a missing game and a short record are each reported and equal games aren't; a pilot file that is missing or has another hash is refused and nothing is installed, a good one is copied and a resume needs no source; another games.csv is refused; imported code that was edited, added to or committed differently is refused"


def refused(fn, *args):
    import pipeline

    try:
        fn(*args)
    except (pipeline.StartCheckFailed, SystemExit) as e:
        return str(e)
    raise AssertionError("%s accepted %r" % (fn.__name__, args))


def run(smoke):
    import progress
    import shared
    import stages

    sc = stages.SCALES["full"]
    assert sc.full_seeds == tuple(range(1000, 1100)) and sc.eval5_seeds == (1000, 1001, 1002, 1003, 1004) and sc.random_seeds == tuple(range(5000, 5100)), sc
    rnd = stages.recorded_random(shared.GAMES_CSV, shared.GAMES_CSV_SHA256)
    means = [round(sum(g[k] for g in rnd) / 100) for k in ("score", "frames")]
    assert [g["seed"] for g in rnd] == list(sc.random_seeds) and means == [20_846, 4_438], means
    diff = lambda played, recorded=rnd: stages.differences("x", played, recorded, sc.random_seeds, stages.RANDOM_FIELDS)  # noqa: E731
    assert diff(rnd) == [] and diff(rnd + [dict(rnd[0], seed=1)]) == []
    for k in stages.RANDOM_FIELDS:
        changed = [dict(g, **{k: g[k] + 1}) if g["seed"] == 5050 else g for g in rnd]
        got = diff(changed)
        assert len(got) == 1 and "5050" in got[0] and k in got[0], (k, got)
    assert any("wasn't played" in d for d in diff(rnd[:-1])) and any("99 games" in d for d in diff(rnd, rnd[:-1])) and diff(rnd, [])

    with tempfile.TemporaryDirectory() as tmp:
        tmp = os.path.realpath(tmp)
        src, state = os.path.join(tmp, "src"), os.path.join(tmp, "state")
        os.makedirs(os.path.join(src, "r"))
        for f in ("a", "b"):
            with open(os.path.join(src, "r", f), "w") as h:
                h.write(f)
        want = {"r/" + f: progress.sha256(os.path.join(src, "r", f)) for f in ("a", "b")}
        ctx = types.SimpleNamespace(d={"pilot_dir": src, "pilot_sha256": dict(want, **{"r/a": "0" * 64})}, path=lambda *p: os.path.join(state, *p))
        assert "SHA-256" in refused(stages.install_pilot, ctx) and not os.path.exists(ctx.path("pilot", "r", "a"))
        ctx.d["pilot_sha256"] = dict(want, **{"r/c": "0" * 64})
        assert "has no" in refused(stages.install_pilot, ctx)
        ctx.d.update(pilot_sha256=want)
        stages.install_pilot(ctx)
        ctx.d["pilot_dir"] = os.path.join(tmp, "gone")
        stages.install_pilot(ctx)
        assert {f: progress.sha256(ctx.path("pilot", *f.split("/"))) for f in want} == want
        with open(shared.GAMES_CSV, "rb") as f:
            data = f.read().replace(b"\r\n", b"\n")
        for name, text, ok in (("crlf", data.replace(b"\n", b"\r\n"), True), ("bad", data.replace(b"19700", b"19701", 1), False)):
            p = os.path.join(tmp, name)
            with open(p, "wb") as f:
                f.write(text)
            if ok:
                assert stages.recorded_random(p, shared.GAMES_CSV_SHA256) == rnd
            else:
                assert "SHA-256" in refused(stages.recorded_random, p, shared.GAMES_CSV_SHA256)

        # The imported code, on a scratch repository.
        repo, code = os.path.join(tmp, "repo"), os.path.join(tmp, "repo", "exp", "src")
        os.makedirs(code)
        git = lambda *a: subprocess.run(["git", "-C", repo, "-c", "user.name=check", "-c", "user.email=check@localhost", "-c", "commit.gpgsign=false", *a], check=True, capture_output=True, text=True).stdout.strip()  # noqa: E731

        def put(name, text):
            with open(os.path.join(code, name), "w") as h:
                h.write(text)

        put("m.py", "1\n")
        git("init", "-q")
        git("add", "-A")
        git("commit", "-q", "-m", "a")
        tree = git("rev-parse", "HEAD:exp/src")
        shared.verify(code, tree)
        put("m.py", "2\n")
        refused(shared.verify, code, tree)
        git("add", "-A")
        git("commit", "-q", "-m", "b")
        refused(shared.verify, code, tree)
        put("m.py", "1\n")
        git("add", "-A")
        git("commit", "-q", "-m", "c")
        shared.verify(code, tree)
        put("new.py", "")
        refused(shared.verify, code, tree)
    return "100 recorded games, 5 changed fields, missing and short records, 2 bad pilot files, another games.csv, 3 changes to the imported code"
