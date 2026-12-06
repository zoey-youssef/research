"""gthrun.entry, the frame of a scaffolded entry script: the shared options, seeding, the plan's
claims and title, where a smoke and a full run write, exploratory verdicts, the checks in
src/checks/, and importing it without torch or numpy (a stdlib-only experiment's venv)."""

import json
import os
import random
import subprocess
import sys

import pytest

from gthrun import entry
from gthrun import results as RS

EXP_ID = "2026-12-05-x"
PLAN = """---
id: %s
title: A tiny run
claims: [p2000x#C1, p2000x#C2]
assumptions: []
status: approved
gpu: no
budget_wall_min: 1
budget_downloads_mb: 0
ci_smoke: true
approved: t 2026-12-05
---

# A tiny run

- tolerance score: 0.1
""" % EXP_ID

LIB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # lib/


def git(repo, *a):
    return subprocess.check_output(["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@t"] + list(a), text=True).strip()


def put(base, rel, text):
    p = os.path.join(base, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


@pytest.fixture
def exp(tmp_path):
    """A committed experiment in a fresh repo: plan.md, src/main.py, run.sh, requirements.txt."""
    repo = str(tmp_path / "research")
    e = os.path.join(repo, "experiments", EXP_ID)
    for rel, text in (("plan.md", PLAN), ("src/main.py", "pass\n"), ("run.sh", "#!/bin/sh\n"), ("requirements.txt", "")):
        put(e, rel, text)
    put(repo, ".gitignore", "runs/\n")
    git(str(tmp_path), "init", "-q", repo)
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "x")
    return e


def args(*argv):
    return entry.parser("test").parse_args(list(argv))


VERDICTS = {"p2000x#C1": {"verdict": "supports", "evidence": "score 0.9, criterion >= 0.8"}, "p2000x#C2": {"verdict": "contradicts", "evidence": "score 0.9, criterion < 0.5"}}


def write(run, **k):
    a = dict(verdicts=VERDICTS, metrics={"score": RS.metric(0.9, "1", 3)}, seeds=[0], device="cpu", checks=["- none (nothing to check)"], expected_wall_s=30)
    a.update(k)
    return run.write(**a)


def test_parser_options():
    a = args()
    assert (a.smoke, a.resume, a.exploratory) == (False, False, False)
    a = args("--smoke", "--resume", "--exploratory")
    assert (a.smoke, a.resume, a.exploratory) == (True, True, True)
    p = entry.parser("x")
    p.add_argument("--steps", type=int, default=3)  # the experiment's own
    assert p.parse_args(["--smoke"]).steps == 3


def test_seed_all_repeats():
    names = entry.seed_all(7)
    assert names[0] == "random"
    a = random.random()
    entry.seed_all(7)
    assert random.random() == a
    for name in names[1:]:
        assert name in ("numpy", "torch")


def test_plan_fields(exp):
    f = entry.plan_fields(exp)
    assert f["title"] == "A tiny run" and f["approved"] == "t 2026-12-05"
    assert entry.inline_list(f["claims"]) == ["p2000x#C1", "p2000x#C2"]
    assert entry.inline_list(f["assumptions"]) == []
    with pytest.raises(ValueError):
        entry.inline_list("p2000x#C1")


def test_smoke_writes_only_under_runs(exp):
    run = entry.Run(os.path.join(exp, "src", "main.py"), args("--smoke"))
    repo = os.path.dirname(os.path.dirname(exp))
    assert run.id == EXP_ID and run.claims == ["p2000x#C1", "p2000x#C2"] and run.title == "A tiny run"
    assert run.exploratory and run.out_dir == run.work == os.path.join(os.path.realpath(repo), "runs", EXP_ID, "smoke")
    res = write(run)
    assert not os.path.exists(os.path.join(exp, "results.json"))
    with open(os.path.join(run.work, "results.json"), encoding="utf-8") as f:
        assert json.load(f) == res
    assert res["exploratory"] is True and res["experiment"] == EXP_ID and res["tests"] == run.claims
    assert res["verdicts"]["p2000x#C1"] == {"verdict": "inconclusive", "evidence": "exploratory run (smoke); by the plan: supports; score 0.9, criterion >= 0.8"}
    assert res["verdicts"]["p2000x#C2"]["verdict"] == "inconclusive"
    assert res["env"]["gpu"] is None and res["env"]["python"] and isinstance(res["env"]["packages"], list)
    assert len(res["invocations"]) == 1 and res["commits"][0]["dirty"] is False
    with open(os.path.join(run.work, "results.md"), encoding="utf-8") as f:
        md = f.read()
    assert "```sh\n./run.sh\n```" in md and "`score: 0.1`" in md


def test_full_run_writes_next_to_the_plan(exp):
    run = entry.Run(os.path.join(exp, "src", "main.py"), args())
    assert not run.exploratory and run.out_dir == os.path.realpath(exp)
    assert run.work == os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(exp))), "runs", EXP_ID)
    res = write(run)
    assert res["exploratory"] is False and res["verdicts"] == VERDICTS
    assert os.path.exists(os.path.join(exp, "results.json")) and os.path.exists(os.path.join(exp, "results.md"))


def test_dirty_tree_needs_exploratory(exp):
    put(exp, "src/main.py", "changed\n")
    with pytest.raises(RS.ProvenanceChanged):
        entry.Run(os.path.join(exp, "src", "main.py"), args())
    run = entry.Run(os.path.join(exp, "src", "main.py"), args("--exploratory"))
    res = write(run)
    assert res["exploratory"] is True and res["commits"][0]["dirty"] is True
    assert res["verdicts"]["p2000x#C1"]["evidence"].startswith("exploratory run (--exploratory); by the plan: supports;")
    entry.Run(os.path.join(exp, "src", "main.py"), args("--smoke"))  # a smoke runs on a dirty tree


def test_resume_continues_the_ledger(exp):
    main = os.path.join(exp, "src", "main.py")
    entry.Run(main, args("--smoke")).invocations.end()
    run = entry.Run(main, args("--smoke", "--resume"))
    assert len(write(run)["invocations"]) == 2
    with pytest.raises(RS.ProvenanceChanged):  # nothing to resume
        entry.Run(main, args("--resume"))


@pytest.mark.parametrize("verdicts", [
    {"p2000x#C1": VERDICTS["p2000x#C1"]},  # a claim missing
    dict(VERDICTS, **{"p2000x#C3": VERDICTS["p2000x#C1"]}),  # a claim the plan doesn't test
    dict(VERDICTS, **{"p2000x#C1": {"verdict": "supported", "evidence": "score 0.9"}}),
    dict(VERDICTS, **{"p2000x#C1": {"verdict": None, "evidence": "score 0.9"}}),
    dict(VERDICTS, **{"p2000x#C1": {"verdict": "supports", "evidence": " "}}),
    dict(VERDICTS, **{"p2000x#C1": "supports"}),
])
def test_bad_verdicts_are_refused_even_in_a_smoke(exp, verdicts):
    """The smoke rewrites every verdict to inconclusive, so it validates them first: otherwise a
    bad verdict would surface only when the full run writes its results."""
    run = entry.Run(os.path.join(exp, "src", "main.py"), args("--smoke"))
    with pytest.raises(ValueError):
        write(run, verdicts=verdicts)
    assert not os.path.exists(os.path.join(run.work, "results.json"))


CHECK = '''KIND = "known answer"
WHAT = "%s"


def run(smoke):
    assert %s, "the check failed"
    return "ok (smoke %%s)" %% smoke
'''


def test_run_checks(exp, monkeypatch):
    run = entry.Run(os.path.join(exp, "src", "main.py"), args("--smoke"))
    assert entry.run_checks(run) == []
    put(exp, "src/checks/check_b.py", CHECK % ("two is two", "2 == 2"))
    put(exp, "src/checks/check_a.py", CHECK % ("one is one", "1 == 1"))
    put(exp, "src/checks/helper.py", "raise RuntimeError('not a check')\n")
    monkeypatch.syspath_prepend(run.src)  # what the bootstrap does
    for m in [m for m in sys.modules if m == "checks" or m.startswith("checks.")]:
        monkeypatch.delitem(sys.modules, m)
    assert entry.run_checks(run) == ["- checks.check_a (known answer): one is one; ok (smoke True)", "- checks.check_b (known answer): two is two; ok (smoke True)"]
    put(exp, "src/checks/check_c.py", CHECK % ("a failure", "1 == 2"))
    with pytest.raises(AssertionError):
        entry.run_checks(run)


def test_imports_without_torch_or_numpy():
    """A stdlib-only experiment's venv has neither: entry, results and jsonio must import there."""
    code = "import sys\nsys.modules['torch'] = None\nsys.modules['numpy'] = None\nsys.path.insert(0, sys.argv[1])\nfrom gthrun import entry, jsonio, results\nprint(entry.seed_all(1))\n"
    p = subprocess.run([sys.executable, "-I", "-c", code, LIB], capture_output=True, text=True, timeout=60)
    assert p.returncode == 0, p.stderr
    assert p.stdout.strip() == "['random']"
