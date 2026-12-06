"""`kb.py new experiment`'s scaffold end to end: the new experiment passes `kb.py check` as a
proposal, its `run.sh --smoke` runs src/main.py through lib/gthrun and writes a results.json
that `kb.py check` accepts, and the full run refuses until the scaffold is implemented. No
download: run.sh builds the venv from this Python (PYTHON_BASE) and requirements.txt is empty."""

import json
import os
import re
import shutil
import stat
import subprocess
import sys
import unittest

from kb import new

from .helpers import REAL_ROOT, RepoTest, git_free_env

SLUG = "grid-scaffold"
EXP_ID = "2026-03-04-" + SLUG
EXP_DIR = "experiments/" + EXP_ID

FILLED = {
    "title: <one line>": "title: The scaffold's smoke",
    "claims: [<paper id>#C<n>, <paper id>#C<n>]": "claims: [example2000jittered#C1, example2000jittered#C2]",
    "assumptions: [<paper id>#A<n>, <paper id>#A<n>]": "assumptions: [example2000jittered#A1]",
    "gpu: <yes | no>": "gpu: no",
    "budget_wall_min: <minutes, all runs>": "budget_wall_min: 1",
    "budget_downloads_mb: <MB>": "budget_downloads_mb: 0",
    "ci_smoke: <true | false>": "ci_smoke: false",
    "# <title>": "# The scaffold's smoke",
    "- <paper id>#C<n>: supports if <metric> <comparison>; contradicts if <metric> <comparison>; otherwise inconclusive.":
        "- example2000jittered#C1: supports if scaffold_seeds >= 1; contradicts if scaffold_seeds < 1; otherwise inconclusive.\n"
        "- example2000jittered#C2: supports if scaffold_seeds >= 1; contradicts if scaffold_seeds < 1; otherwise inconclusive.",
    "- tolerance <metric>: <number, or number%>": "- tolerance scaffold_seeds: 0",
}


def readme_bootstrap():
    with open(os.path.join(REAL_ROOT, "lib", "gthrun", "README.md"), encoding="utf-8") as f:
        text = f.read()
    return re.search(r"```python\n(# lib/gthrun bootstrap.*?)```", text, re.S).group(1)


class ScaffoldTest(RepoTest):

    def setUp(self):
        super().setUp()
        shutil.copytree(os.path.join(REAL_ROOT, "lib", "gthrun"), self.path("lib/gthrun"),
                        ignore=shutil.ignore_patterns("__pycache__", "tests", ".pytest_cache"))
        self.write(".gitignore", "runs/\n")

    def scaffold(self):
        rel = new.new_experiment(self.root, SLUG, today="2026-03-04")
        for old, filled in FILLED.items():
            self.edit(rel, old, filled)
        return rel

    def run_sh(self, *args):
        env = git_free_env(PYTHON_BASE=sys.executable)
        for k in ("UV", "PYTHONPATH", "VIRTUAL_ENV"):
            env.pop(k, None)
        return subprocess.run(["bash", self.path(EXP_DIR + "/run.sh")] + list(args), env=env, cwd=self.root,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", timeout=300)

    def test_files(self):
        self.scaffold()
        for rel in ("plan.md", "run.sh", "src/main.py", "requirements.txt"):
            self.assertTrue(os.path.isfile(self.path(EXP_DIR + "/" + rel)), rel)
        self.assertTrue(os.stat(self.path(EXP_DIR + "/run.sh")).st_mode & stat.S_IXUSR)
        self.assertIn("uses_lib: [gthrun]\n", self.read(EXP_DIR + "/plan.md"))

    def test_main_starts_with_the_readme_bootstrap(self):
        with open(os.path.join(REAL_ROOT, "templates", "experiment", "src", "main.py"), encoding="utf-8") as f:
            main = f.read()
        self.assertIn("\n" + readme_bootstrap() + "\n", main)
        self.assertLess(main.index("# lib/gthrun bootstrap"), main.index("from gthrun"))

    @unittest.skipUnless(shutil.which("bash"), "run.sh needs bash")
    def test_proposal_checks_smoke_runs_and_its_results_check(self):
        self.scaffold()
        self.index()  # the notes' Experiments blocks list the proposal
        self.assertClean()
        self.commit_all()

        p = self.run_sh()  # the full run refuses until the scaffold is implemented
        self.assertNotEqual(p.returncode, 0, p.stdout)
        self.assertIn("still the scaffold", p.stdout)

        p = self.run_sh("--smoke")
        self.assertEqual(p.returncode, 0, p.stdout)
        smoke = self.path("runs/%s/smoke" % EXP_ID)
        self.assertTrue(os.path.isfile(os.path.join(smoke, "results.json")), p.stdout)
        self.assertFalse(os.path.exists(self.path(EXP_DIR + "/results.json")))
        self.assertEqual(self.git("status", "--porcelain"), "")  # the smoke wrote nothing in the tree

        # Its results, as the experiment's own: approved plan, exploratory, all inconclusive.
        self.edit(EXP_DIR + "/plan.md", "status: proposed\n", "status: done\n")
        self.edit(EXP_DIR + "/plan.md", "approved:\n", "approved: zach-youssef 2026-03-04\n")
        for name in ("results.json", "results.md"):
            shutil.copyfile(os.path.join(smoke, name), self.path(EXP_DIR + "/" + name))
        self.index()
        self.assertClean()

    @unittest.skipUnless(shutil.which("bash"), "run.sh needs bash")
    def test_full_run_records_results_that_check(self):
        """What a real experiment ships: the scaffold implemented (SCAFFOLD = False), the plan
        approved, a full run from the clean tree, then the record `kb.py check` compares with HEAD
        (inputs, inputs.lib, env)."""
        self.scaffold()
        main = EXP_DIR + "/src/main.py"
        self.edit(main, "SCAFFOLD = True", "SCAFFOLD = False")
        self.edit(EXP_DIR + "/plan.md", "status: proposed\n", "status: approved\n")
        self.edit(EXP_DIR + "/plan.md", "approved:\n", "approved: zach-youssef 2026-03-04\n")
        self.index()
        self.commit_all()

        p = self.run_sh()  # no checks and no reason given
        self.assertNotEqual(p.returncode, 0, p.stdout)
        self.assertIn("NO_CHECKS_WHY", p.stdout)
        self.edit(main, 'NO_CHECKS_WHY = "<why no correctness check applies>"',
                  'NO_CHECKS_WHY = "the scaffold computes nothing to check"')

        p = self.run_sh()  # a dirty tree without --exploratory
        self.assertNotEqual(p.returncode, 0, p.stdout)
        self.assertIn("ProvenanceChanged", p.stdout)
        self.assertFalse(os.path.exists(self.path(EXP_DIR + "/results.json")))

        self.commit_all()
        p = self.run_sh()
        self.assertEqual(p.returncode, 0, p.stdout)
        res = json.loads(self.read(EXP_DIR + "/results.json"))
        self.assertIs(res["exploratory"], False)
        self.assertEqual(sorted(res["inputs"]["lib"]), ["gthrun"])
        self.assertIn("- none (the scaffold computes nothing to check)", self.read(EXP_DIR + "/results.md"))
        self.edit(EXP_DIR + "/plan.md", "status: approved\n", "status: done\n")
        self.index()
        self.assertClean()
        self.commit_all()
        self.assertClean(base="HEAD~1")

    def test_new_experiment_refuses_a_template_without_the_scaffold(self):
        shutil.rmtree(self.path("templates/experiment"))
        with self.assertRaises(new.NewError):
            new.new_experiment(self.root, SLUG, today="2026-03-04")
        self.assertFalse(os.path.exists(self.path(EXP_DIR)))
