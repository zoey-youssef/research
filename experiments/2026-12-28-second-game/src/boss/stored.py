"""Makes alone.json, beside this file, from the training logs of the agents that learned one game alone (`boss.shared` reads it):

    python src/boss/stored.py --gunbird <an agent's feed.jsonl> <the other's> --gunhed <...> <...> [--out <file>]

Gunbird's are four-seed1 and four-seed2 of 2026-12-25-color-timing, Gunhed's those of 2026-12-27-gunhed-longer, whose logs begin at the first frame. Standard library only."""

from __future__ import annotations

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(HERE))

from boss import progress, shared  # noqa: E402


def table(logs):
    """{game: [an agent's `shared.stretches`]} of {game: [an agent's feed.jsonl]}."""
    return {g: [[{**s, "ships": round(s["ships"], 4), "return": s["return"] and round(s["return"], 3)} for s in shared.stretches(progress.read_jsonl(f), shared.FPS[g])] for f in files] for g, files in logs.items()}


def main(argv):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for g in shared.MARKS:
        p.add_argument("--" + g, nargs=2, required=True, metavar="FEED")
    p.add_argument("--out", default=os.path.join(HERE, "alone.json"))
    a = p.parse_args(argv)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(json.dumps(table({g: getattr(a, g) for g in shared.MARKS}), indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
