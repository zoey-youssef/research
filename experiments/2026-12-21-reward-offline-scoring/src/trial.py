"""A trial of the full run on a few of the real games: the builds, the old code, the emulator and
every stage, which the smoke's made-up game can't show; and whether a changed value lasts a step at
every second-stage start of the full run. For the Mac, not CI. Writes only under
runs/<id>/trial/, no results, and says how long each stage took.

    runs/<id>/.venv/bin/python -I -B -u src/trial.py

It goes on where a stopped trial left off; delete runs/<id>/trial/ (all but builds/) to start again."""

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import main as M  # noqa: E402

from gthrun import results as RES  # noqa: E402
from gthrun.jsonio import save_json  # noqa: E402

from scoring import report  # noqa: E402

HUMAN = ("-88658-", "-90068-", "-90491-", "-5263-", "-89507-", "-88401-")
"""Three that beat the first boss, one that loses to it, one that quits, one with no play."""


everyone = []
"""Every human recording, for the read-back at each second-stage start."""


def cut(s):
    everyone[:] = [r for r in s.recordings if r["kind"] == "human"]
    most = {"1500000": 1, "10000000": 3, "24999936": 3, "random": 3}
    seen, plays = {}, []
    for p in s.plays:
        seen[p["group"]] = seen.get(p["group"], 0) + 1
        if seen[p["group"]] <= most.get(p["group"], 1):
            plays.append(p)
    kept = {p["id"] for p in plays}
    s.plays = plays
    s.exact = [s.exact[0], s.exact[-1]]
    human = [r for r in s.recordings if r["kind"] == "human" and any(h in r["id"] for h in HUMAN)]
    early = [r for r in s.recordings if r["kind"] == "early"][-9:-6]
    s.recordings = [r for r in s.recordings if r["kind"] == "agent"][:2] + human + early
    s.train = [n for n in s.train if n in kept]
    s.clips = [n for n in s.clips if n in kept]
    s.norm = sum(n.startswith("random") for n in s.train)
    s.change_early, s.change_late = s.change_early[:3], s.change_late[:1]
    return s


def main():
    root = os.path.normpath(os.path.join(M._LIB, ".."))
    work = os.path.join(root, "runs", os.path.basename(os.path.dirname(M._SRC)), "trial")
    os.makedirs(work, exist_ok=True)
    t0 = time.time()
    out, totals = M.full(work, spent=lambda: time.time() - t0, beat=lambda: None, cut=cut)
    tried = out.read_back(everyone)
    a = report.everything(out, totals=totals)
    metrics = report.metrics(a, out.game, RES.metric, sum(g["kind"] == "agent" for g in out.ranked))
    save_json(os.path.join(work, "trial.json"), {"metrics": metrics, "read_back": tried, **report.extra(a, out)})
    print("\n".join("\n## %s\n\n%s" % (h, "\n".join(lines)) for h, lines in report.sections(a, out)))
    gone = {s: {arm: t["after"] for arm, t in by.items() if not t["kept"]} for s, by in tried.items()}
    print("\nread-back: each value set once at %d second-stage starts; not there a step later: %s" % (len(tried), {s: g for s, g in gone.items() if g} or "none"))
    print("seconds:", out.stages.seconds, "in all %.0f, peak memory %.1f GB" % (time.time() - t0, out.stages.watchdog.peak))


if __name__ == "__main__":
    main()
