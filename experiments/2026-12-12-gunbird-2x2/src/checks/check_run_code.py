"""results.json is the only record of the code behind each run when a later commit finishes the
experiment (plan.md, "Plan changes": lstm-kick's phase 1), so a run must not get another's."""

import os
import subprocess
import tempfile

KIND = "assertion"
WHAT = "in a scratch repository whose src/, run.sh and lib/ change between commits, each run's recorded commit and inputs are those of the commit in its own job.json, not of another run's or of HEAD, and a commit the clone lacks is an error; a lookup at HEAD is found"

FILES = ("src/main.py", "run.sh", "requirements.txt", "lib/gthrl/a.py", "lib/gthrun/a.py")


def run(smoke):
    import types

    import progress
    import report
    import settings

    with tempfile.TemporaryDirectory() as tmp:
        repo = os.path.realpath(tmp)
        exp = os.path.join(repo, "experiments", "exp")

        def git(*a):
            return subprocess.run(["git", "-C", repo, "-c", "user.name=check", "-c", "user.email=check@localhost", "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", *a], check=True, capture_output=True, text=True).stdout.strip()

        def commit(text, files):
            for f in files:
                path = os.path.join(repo if f.startswith("lib/") else exp, *f.split("/"))
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "w", encoding="utf-8") as h:
                    h.write(text)
            git("add", "experiments", "lib")
            git("commit", "-q", "-m", text)
            tree = lambda p: git("write-tree", "--prefix=%s/" % p)  # noqa: E731
            blob = lambda p: git("hash-object", os.path.join("experiments", "exp", p))  # noqa: E731
            # Read from the index and the files, not through a commit's name as `run_code` does.
            return git("rev-parse", "HEAD"), {"src": tree("experiments/exp/src"), "run.sh": blob("run.sh"), "requirements.txt": blob("requirements.txt"), "lib": {n: tree("lib/" + n) for n in ("gthrl", "gthrun")}}

        git("init", "-q")
        first = commit("one", FILES)
        second = commit("two", ("src/main.py", "lib/gthrl/a.py"))
        head = commit("three", ("src/main.py", "run.sh"))
        assert first[1]["requirements.txt"] == head[1]["requirements.txt"] and len({c[1]["src"] for c in (first, second, head)}) == 3

        runs = [("stack", 1), ("lstm", 1), ("lstm-kick", 1), ("stack", 2)]
        trained_by = [first, first, second, first]
        ctx = types.SimpleNamespace(runs=runs, run_dir=lambda name: os.path.join(repo, "state", name))
        for r, (sha, _) in zip(runs, trained_by):
            os.makedirs(ctx.run_dir(settings.run_name(*r)))
            progress.write_json(os.path.join(ctx.run_dir(settings.run_name(*r)), "job.json"), {"ctx": {"commit": sha}})
        want = {settings.run_name(*r): {"commit": sha, "inputs": inputs} for r, (sha, inputs) in zip(runs, trained_by)}
        got = report.run_code(ctx, exp)
        assert got == want, (got, want)
        assert {n: dict(v, inputs=head[1]) for n, v in got.items()} != want, "inputs looked up at HEAD weren't found"
        progress.write_json(os.path.join(ctx.run_dir("stack-seed2"), "job.json"), {"ctx": {"commit": "0" * 39 + "1"}})
        try:
            report.run_code(ctx, exp)
        except subprocess.CalledProcessError:
            pass
        else:
            raise AssertionError("a commit the clone lacks got inputs")
    return "4 runs of 2 commits under a third"
