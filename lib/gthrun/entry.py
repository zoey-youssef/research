"""The frame of an experiment's entry script (`src/main.py`, which `kb.py new experiment`
scaffolds from templates/experiment/): the arguments every run.sh passes, seeding, the plan's
claims and title, the correctness checks in src/checks/, where the run writes, its invocations
ledger, and results.json and results.md through `results.write_results`.

It imports neither torch nor numpy (it seeds them when they are installed), so a stdlib-only
experiment's venv runs it, and it works on Python 3.9 as well as the pinned 3.12.

    args = entry.parser("what the run does").parse_args()
    run = entry.Run(__file__, args)        # starts the invocations ledger
    checks = entry.run_checks(run)         # src/checks/check_*.py, before anything else
    entry.seed_all(SEED)
    ...                                    # the experiment, writing scratch under run.work
    run.write(verdicts=..., metrics=..., seeds=[SEED], device="cpu", checks=checks, expected_wall_s=...)

A smoke (`--smoke`) and a run with `--exploratory` are exploratory (docs/experiments.md,
"results.json"): they may run on a dirty tree, and `Run.write` records every verdict as
`inconclusive`, keeping the one the plan's criterion gave in the evidence. A smoke writes only
under runs/<id>/smoke/; any other run writes its results next to plan.md.
"""

from __future__ import annotations

import argparse
import importlib
import os
import random
import re
import sys

from . import results as R


def parser(description):
    """An ArgumentParser with the options every scaffolded run.sh passes through: `--smoke`,
    `--resume` and `--exploratory`. Add the experiment's own before parse_args()."""
    p = argparse.ArgumentParser(description=description)
    p.add_argument("--smoke", action="store_true", help="the whole run, small and on the CPU, writing only under runs/<id>/smoke/; exploratory")
    p.add_argument("--resume", action="store_true", help="continue the run in the invocations ledger instead of starting fresh")
    p.add_argument("--exploratory", action="store_true", help="allow a dirty tree; every verdict is recorded as inconclusive")
    return p


def seed_all(seed):
    """Seeds Python's `random`, and numpy's and torch's global generators (torch's CUDA ones
    included) when they are installed. Returns the names of the generators seeded. Generators
    the run makes itself (`numpy.random.default_rng(seed)`, a loader's) take their seeds
    directly."""
    seed = int(seed)
    random.seed(seed)
    done = ["random"]
    try:
        import numpy
    except ImportError:
        pass
    else:
        numpy.random.seed(seed)
        done.append("numpy")
    try:
        import torch
    except ImportError:
        pass
    else:
        torch.manual_seed(seed)
        done.append("torch")
    return done


_LINE_RE = re.compile(r"^([a-z_]+):\s*(.*)$")


def plan_fields(exp_dir):
    """plan.md's frontmatter as {key: raw value string} (docs/experiments.md, "plan.md")."""
    path = os.path.join(exp_dir, "plan.md")
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    if not lines or lines[0] != "---":
        raise ValueError("%s has no frontmatter" % path)
    out = {}
    for line in lines[1:]:
        if line == "---":
            return out
        m = _LINE_RE.match(line)
        if m:
            out[m.group(1)] = m.group(2).strip()
    raise ValueError("%s: the frontmatter isn't closed" % path)


def inline_list(value):
    """`[a, b]` as ["a", "b"]."""
    if not (value.startswith("[") and value.endswith("]")):
        raise ValueError("%r is not an inline list" % value)
    return [x.strip() for x in value[1:-1].split(",") if x.strip()]


class Run:
    """One invocation of the experiment whose entry script is `main_file` (resolved with
    realpath, as provenance needs). `args` is `parser(...).parse_args()`.

    Attributes: `exp_dir`, `id`, `title` and `claims` (from plan.md), `smoke`, `exploratory`,
    `runs` (runs/<id>/ in the checkout), `work` (runs/<id>/smoke/ for a smoke, else runs/<id>/:
    scratch, checkpoints and the invocations ledger), `out_dir` (where results go: `work` for a
    smoke, else the experiment directory) and `invocations` (started; a dirty tree outside an
    exploratory run, or a resume of other code, raises `results.ProvenanceChanged`)."""

    def __init__(self, main_file, args):
        self.src = os.path.dirname(os.path.realpath(main_file))
        self.exp_dir = os.path.dirname(self.src)
        self.id = os.path.basename(self.exp_dir)
        plan = plan_fields(self.exp_dir)
        self.title = plan.get("title", "")
        self.claims = inline_list(plan.get("claims", "[]"))
        self.smoke = bool(args.smoke)
        self.exploratory = bool(args.smoke or args.exploratory)
        top = R._git(self.exp_dir, "rev-parse", "--show-toplevel")
        self.runs = os.path.join(top, "runs", self.id)
        self.work = os.path.join(self.runs, "smoke") if self.smoke else self.runs
        self.out_dir = self.work if self.smoke else self.exp_dir
        os.makedirs(self.work, exist_ok=True)
        self.invocations = R.Invocations(os.path.join(self.work, "invocations.jsonl"), self.exp_dir, fresh=not args.resume, exploratory=self.exploratory).start()

    def write(self, *, verdicts, metrics, seeds, device, checks, expected_wall_s, memory=None, deviations=(), figures=(), notes=(), reproduce_extra=(), **more):
        """Ends the invocation and writes results.json and results.md to `out_dir` with
        `results.write_results`; returns the results dict.

        verdicts: {claim: {"verdict", "evidence"}} as the plan's criteria map the metrics, for
        every claim in the plan; an exploratory run records each as inconclusive, the
        criterion's verdict kept in the evidence. device: "cpu", "cuda" or "mps" (env.gpu).
        checks: `run_checks`' lines, or ["- none (<why no check applies>)"]. expected_wall_s:
        the full run's, for the Reproduce section. memory: the memory guard's summary, if the
        run has one. `more` goes to write_results (other_commits, eval_block, extra,
        sections)."""
        self.check_verdicts(verdicts)
        if self.exploratory:
            why = "smoke" if self.smoke else "--exploratory"
            verdicts = {c: {"verdict": "inconclusive", "evidence": "exploratory run (%s); by the plan: %s; %s" % (why, v["verdict"], v["evidence"])} for c, v in verdicts.items()}
        self.invocations.end()
        env = R.env_block(device, memory, R.pip_freeze(sys.executable))
        reproduce = R.reproduce_lines("./run.sh", expected_wall_s, R.tolerances(os.path.join(self.exp_dir, "plan.md")), reproduce_extra)
        return R.write_results(self.out_dir, experiment=self.id, title=self.title, exp_dir=self.exp_dir, tests=self.claims, verdicts=verdicts, metrics=metrics, seeds=seeds, invocations=self.invocations, env=env, exploratory=self.exploratory, checks=checks, deviations=deviations, figures=figures, reproduce=reproduce, notes=notes, **more)

    def check_verdicts(self, verdicts):
        """Raises ValueError unless `verdicts` has exactly the plan's claims, each with a verdict
        from `results.VERDICTS` and a non-empty evidence string. `write` calls it before an
        exploratory run rewrites the verdicts, so a smoke catches what the full run would."""
        if not isinstance(verdicts, dict) or set(verdicts) != set(self.claims):
            got = sorted(verdicts) if isinstance(verdicts, dict) else verdicts
            raise ValueError("verdicts must cover exactly the plan's claims %s; got %r" % (self.claims, got))
        for c, v in verdicts.items():
            if not isinstance(v, dict) or v.get("verdict") not in R.VERDICTS:
                raise ValueError("%s: verdict must be one of %s; got %r" % (c, ", ".join(R.VERDICTS), v))
            if not isinstance(v.get("evidence"), str) or not v["evidence"].strip():
                raise ValueError("%s: evidence must be a non-empty string; got %r" % (c, v.get("evidence")))


def run_checks(run):
    """Runs the correctness checks (docs/experiments.md, "Correctness checks"): every
    src/checks/check_<name>.py, in name order, imported as `checks.check_<name>` (src/ is on
    sys.path through the bootstrap). Each defines `KIND` (SymPy, Hypothesis, Z3, gradient, ...),
    `WHAT` (what it checks) and `run(smoke)`, which raises when the check fails and otherwise
    returns its outcome ("max relative error 3e-7, 500 examples"). A failure propagates, so the
    run stops before anything else. Returns results.md's `## Checks` lines; [] when there are
    none (then pass ["- none (<why no check applies>)"] to `Run.write`)."""
    d = os.path.join(run.src, "checks")
    if not os.path.isdir(d):
        return []
    lines = []
    for f in sorted(os.listdir(d)):
        if not (f.startswith("check_") and f.endswith(".py")):
            continue
        name = "checks." + f[:-3]
        mod = importlib.import_module(name)
        outcome = mod.run(smoke=run.smoke)
        lines.append("- %s (%s): %s; %s" % (name, mod.KIND, mod.WHAT, outcome))
        print("check %s: %s" % (name, outcome), flush=True)
    return lines
