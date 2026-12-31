"""Gathers what the default stage of run.sh reads, out of folders that aren't in git: python3 analysis/collect.py [--chain <the chain's folder on the Mac>] [--zero <stage 0's folder, runs/<id>/zero>]
[--out <a folder; src/stored by default>]. With the experiment's own Python. Writes agents.json (the sixteen agents' logs, as `boss.answer.stored` keeps them: the rows' counters of stage 1 and a few
fields, how each run began, its starts and its encoder's drift) and zero.json (`boss.zero.found`'s numbers of stage 0's games). The files are committed before `./run.sh` reads them, so the results are of
a clean tree. A side that isn't given is left as it is."""

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
SRC = os.path.join(os.path.dirname(HERE), "src")
sys.path[:0] = [SRC, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "lib")]
sys.dont_write_bytecode = True
from boss import answer, progress, settings, zero  # noqa: E402


def write(path, found):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(found, f, separators=(",", ":"), sort_keys=True)
        f.write("\n")


def agents(chain):
    """The sixteen agents out of the chain's folder, each pair's state as it was last copied. Raises unless every pair's status is "done" and every run began as the plan has it."""
    for pair in settings.PAIRS:
        status = progress.read_json(os.path.join(chain, pair, "trained", "status.json"))
        if status["stage"] != "done" or status["pair"] != pair:
            raise SystemExit("%s isn't at a pass's end: %s" % (pair, status["stage"]))
    found = answer.gather(lambda pair: os.path.join(chain, pair, "trained"))
    wrong = answer.began_right(found)
    if wrong:
        raise SystemExit("; ".join(wrong))
    reached = {name: a["feed"][-1]["frames"] for name, a in found.items()}
    if len(set(reached.values())) != 1:
        raise SystemExit("the agents aren't at the same frame: %s" % reached)
    return answer.stored(found)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--chain")
    p.add_argument("--zero")
    p.add_argument("--out", default=os.path.join(SRC, "stored"))
    a = p.parse_args(argv)
    if a.chain:
        write(os.path.join(a.out, answer.STORED), agents(os.path.abspath(a.chain)))
    if a.zero:
        write(os.path.join(a.out, zero.FOUND), zero.found(progress.read_jsonl(os.path.join(os.path.abspath(a.zero), zero.LOG))))
    if not a.chain and not a.zero:
        p.error("nothing to gather: --chain, --zero or both")


if __name__ == "__main__":
    main()
