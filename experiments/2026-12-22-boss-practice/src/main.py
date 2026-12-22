"""The entry point behind run.sh for the experiment in plan.md, scaffolded by
`kb.py new experiment` (docs/experiments.md, "Starting an experiment").

The frame comes from lib/gthrun (`gthrun.entry`): the options (`--smoke`, `--resume`,
`--exploratory`, plus the experiment's own), the checks in src/checks/, seeding, the
invocations ledger, provenance and the `inputs` fingerprint, the environment record, and
results.json and results.md. Write the experiment in `measure` and `verdicts` (and modules of
its own in src/), then set SCAFFOLD = False: until then only the smoke runs.
"""

# lib/gthrun bootstrap: before importing torch, gthrun or anything from src/
import os
import sys

if not os.environ.get("CUBLAS_WORKSPACE_CONFIG"):  # unset or empty
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"  # gthrun.resume.CUBLAS_WORKSPACE
_SRC = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [_SRC, os.path.normpath(os.path.join(_SRC, "..", "..", "..", "lib"))]

from gthrun import entry  # noqa: E402
from gthrun import results as RES  # noqa: E402

SCAFFOLD = True  # False once measure() and verdicts() implement plan.md
SEEDS = [0]  # every seed the run uses (results.json `seeds`)
DEVICE = "cpu"  # "cuda" or "mps" when plan.md says gpu: yes (results.json `env.gpu`)
EXPECTED_WALL_S = 60  # the full run's wall clock, for results.md's Reproduce section
# Why no correctness check applies, when src/checks/ has none (results.md `- none (<why>)`); a
# full run without checks refuses while this is the placeholder.
NO_CHECKS_WHY = "<why no correctness check applies>"


def measure(run, args):
    """The experiment: returns the metrics by name, as results.json records them
    (`RES.metric(value, unit, n, ci=None)`), named as plan.md's criteria name them. A smoke
    (`run.smoke`) does the same work on a small, synthetic, CPU-only input. Scratch, caches and
    checkpoints go under `run.work`."""
    return {"scaffold_seeds": RES.metric(len(SEEDS), "1", len(SEEDS))}


def verdicts(run, metrics):
    """Each claim's verdict as plan.md's criterion maps the metrics:
    {claim: {"verdict": "supports" | "contradicts" | "inconclusive", "evidence": "<metric> <value>, criterion <...>"}}."""
    return {c: {"verdict": "inconclusive", "evidence": "the scaffold measures nothing yet"} for c in run.claims}


def main():
    p = entry.parser("The experiment in plan.md (run.sh's header lists the modes).")
    args = p.parse_args()
    if SCAFFOLD and not args.smoke:
        sys.exit("src/main.py is still the scaffold: implement measure() and verdicts(), then set SCAFFOLD = False")
    run = entry.Run(__file__, args)
    checks = entry.run_checks(run)
    if not checks:
        if NO_CHECKS_WHY.startswith("<") and not run.smoke:
            sys.exit("src/checks/ has no checks: add them, or say in NO_CHECKS_WHY why none applies")
        checks = ["- none (%s)" % NO_CHECKS_WHY]
    entry.seed_all(SEEDS[0])
    metrics = measure(run, args)
    res = run.write(verdicts=verdicts(run, metrics), metrics=metrics, seeds=SEEDS, device=DEVICE, checks=checks, expected_wall_s=EXPECTED_WALL_S)
    print("%s: results in %s (%.1f s over %d invocation(s))" % (run.id, run.out_dir, res["wall_clock_s"], len(res["invocations"])))


if __name__ == "__main__":
    main()
