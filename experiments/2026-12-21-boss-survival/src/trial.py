"""A trial of stage A on a few of the real games: the build, the old code, the emulator, the real
recordings and the whole report, which the smoke's made-up game can't show. For the Mac, not CI.
Writes only under runs/<id>/trial/, and prints no metric and no outcome: those stay unseen until the
full run.

    runs/<id>/.venv/bin/python -I -B -u src/trial.py

It goes on where a stopped trial left off; delete runs/<id>/trial/ (all but builds/) to start again."""

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import main as M  # noqa: E402

from gthrun import results as RES  # noqa: E402
from gthrun.jsonio import save_json  # noqa: E402

from hold import measures, report  # noqa: E402

HUMAN = ("-88658-", "-90068-", "-90491-", "-5263-", "-89507-", "-88401-")
"""The scoring experiment's trial had the same: wins, a loss, one that quits, one with no play."""


def cut(s):
    most, seen, plays = {"1500000": 1, "10000000": 2, "24999936": 2, "random": 2}, {}, []
    for p in s.plays:
        seen[p["group"]] = seen.get(p["group"], 0) + 1
        if seen[p["group"]] <= most.get(p["group"], 0):
            plays.append(p)
    s.plays, s.exact = plays, [s.exact[0], s.exact[-1]]
    s.recordings = [r for r in s.recordings if r["kind"] == "agent"][:2] + [r for r in s.recordings if r["kind"] == "human" and any(h in r["id"] for h in HUMAN)] + [r for r in s.recordings if r["kind"] == "early"][-9:-6]
    return s


def main():
    root = os.path.normpath(os.path.join(M._LIB, ".."))
    work = os.path.join(root, "runs", os.path.basename(os.path.dirname(M._SRC)), "trial")
    os.makedirs(work, exist_ok=True)
    t0 = time.time()
    out = M.stage_a(work, spent=lambda: time.time() - t0, beat=lambda: None, cut=cut)
    a = measures.everything(out)
    metrics, sections = report.metrics(a, RES.metric), report.sections(a, out)
    save_json(os.path.join(work, "trial.json"), {"metrics": metrics, "opening": report.opening(a), "sections": sections, **report.extra(a, out)})
    print("trial: %d games again exactly, %d recordings replayed, %d credits; %d metrics and %d sections written" % (len(out.exact), len(out.read_out), len(out.credits), len(metrics), len(sections)))
    print("seconds:", out.stages.seconds, "in all %.0f, peak memory %.1f GB" % (time.time() - t0, out.stages.watchdog.peak))


if __name__ == "__main__":
    main()
